"""
Module d'exportation des bulletins météorologiques, journaux de rejets
et brouillons d'e-mail prêts à l'envoi (sans SMTP requis).

Formats générés dans `exports/` :
- Bulletin texte (`bulletin_<ville>.txt`) et Markdown (`bulletin_<ville>.md`)
- Bulletin structuré CSV (`bulletin_<ville>.csv`)
- Bulletin structuré JSON (`bulletin_<ville>.json`)
- Journal des lignes rejetées (`journal_rejets.csv` et `journal_rejets.txt`)
- Brouillon d'e-mail prêt à envoyer (`email_bulletin_<ville>.txt`)
"""

import csv
import datetime
import io
import json
from pathlib import Path

from .alerts import formater_seuils
from .config import (
    EXPORTS_DIR,
    LABEL_MOYENNE_MOBILE,
    LABEL_PERSISTANCE,
    SEUILS_ALERTES_DEFAUT,
    nettoyer_nom_fichier,
)
from .lecture import bilan_qualite, conclusion, jour, resume_prevision, temperature


def _fmt(valeur, suffixe=""):
    """Formate une valeur numérique ou indique explicitement qu'elle manque."""
    if valeur is None:
        return "N/D"
    return f"{valeur:.2f}".replace(".", ",") + suffixe


def construire_journal_csv(rejets):
    """Même contenu pour le téléchargement direct et l’archive."""
    fichier = io.StringIO(newline="")
    ecrivain = csv.writer(fichier)
    ecrivain.writerow(["numero_ligne", "motif_rejet", "ligne_brute"])
    for entree in rejets:
        ligne_str = json.dumps(entree.get("ligne_brute", {}), ensure_ascii=False)
        ecrivain.writerow([entree.get("numero_ligne"), entree.get("motif"), ligne_str])
    return fichier.getvalue().encode("utf-8")


def exporter_journal_rejets(rejets, dossier_sortie=EXPORTS_DIR):
    """Exporte le journal détaillé des lignes rejetées en CSV et TXT."""
    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    chemin_csv = dossier / "journal_rejets.csv"
    chemin_txt = dossier / "journal_rejets.txt"

    chemin_csv.write_bytes(construire_journal_csv(rejets))

    lignes_txt = [
        "=== JOURNAL DES LIGNES REJETÉES ===",
        f"Date de génération : {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Nombre total de lignes rejetées : {len(rejets)}",
        "",
    ]
    if not rejets:
        lignes_txt.append("Aucune ligne rejetée lors de la validation.")
    else:
        for entree in rejets:
            lignes_txt.append(
                f"- Ligne {entree.get('numero_ligne')} | Motif : {entree.get('motif')}"
            )
            lignes_txt.append(
                f"  Données brutes : {json.dumps(entree.get('ligne_brute', {}), ensure_ascii=False)}"
            )

    chemin_txt.write_text("\n".join(lignes_txt) + "\n", encoding="utf-8")
    return {"csv": str(chemin_csv), "txt": str(chemin_txt)}


def construire_csv_donnees_normalisees(observations):
    """
    Génère en mémoire le CSV UTF-8 des observations validées et normalisées
    (unités canoniques : °C, km/h, mm, %). Les valeurs manquantes restent vides.
    """
    import io

    tampon = io.StringIO()
    ecrivain = csv.writer(tampon)
    ecrivain.writerow(
        [
            "ville",
            "date",
            "temperature_c",
            "vent_kmh",
            "precipitation_mm",
            "humidite_pct",
            "source",
            "prevision_api_temp_c",
            "unite_temp_origine",
            "unite_vent_origine",
            "unite_precip_origine",
            "nature",
        ]
    )
    for obs in sorted(
        observations or [], key=lambda item: (item.get("ville", ""), item.get("date", ""))
    ):
        unites = obs.get("unites_origine", {})
        ecrivain.writerow(
            [
                obs.get("ville", ""),
                obs.get("date", ""),
                "" if obs.get("temperature_c") is None else obs["temperature_c"],
                "" if obs.get("vent_kmh") is None else obs["vent_kmh"],
                "" if obs.get("precipitation_mm") is None else obs["precipitation_mm"],
                "" if obs.get("humidite_pct") is None else obs["humidite_pct"],
                obs.get("source", ""),
                "" if obs.get("prevision_api_temp_c") is None else obs["prevision_api_temp_c"],
                unites.get("temperature", ""),
                unites.get("vent", ""),
                unites.get("precipitation", ""),
                "fictive" if obs.get("fictive") else "",
            ]
        )
    return tampon.getvalue().encode("utf-8")


LIMITES = (
    "Les méthodes utilisent uniquement les températures passées. La MAE porte sur les jours "
    "communs de la période évaluée et ne garantit pas la précision future. "
    "Les alertes sont personnalisées et non officielles."
)


def _texte_alerte(a):
    signe = "<" if a["type_alerte"].startswith("Froid") else ">"
    return (
        f"{a['date']} · {a['ville']} · {a['nature']} · {a['type_alerte']} · "
        f"{_fmt(a['valeur'])} {signe} {a['seuil']:g} {a['unite']} · {a['source']}"
    )


def _tableau(evaluation):
    lignes = [["Date", "Mesure", "Persist.", "MM 3 j", "n / 3", "Err. P", "Err. MM", "Comparaison"]]
    for r in evaluation["lignes_evaluation"]:
        lignes.append(
            [
                r["date"],
                _fmt(r["observe_c"]),
                _fmt(r["persistance_c"]),
                _fmt(r["moyenne_mobile_c"]),
                f"{r['mm_n_valides']} / 3",
                _fmt(r["ae_persistance"]),
                _fmt(r["ae_moyenne_mobile"]),
                r["motif"],
            ]
        )
    return lignes


def _sections(d, evaluation):
    """Contenu commun au TXT, au Markdown, au PDF et au courriel."""
    p = d["prevision_lendemain"]
    entete = [
        f"{d['ville']} · {d['source_fichier']} · {d['origine']}",
        f"Du {jour(d['debut'])} au {jour(d['derniere_date_utilisee'])}, date du dernier relevé.",
    ]
    if d["auteur"]:
        entete.append(d["auteur"])
    if d["note"]:
        entete.append(d["note"])
    sections = [("", entete)]
    valeurs = [resume_prevision(p)]
    for cle, titre in (
        ("persistance", LABEL_PERSISTANCE),
        ("moyenne_mobile", LABEL_MOYENNE_MOBILE),
    ):
        estimation = p[cle]
        valeurs.append(
            f"{titre}   {_fmt(estimation['valeur'], ' °C')}   ·   {estimation['message']}"
        )
    sections.append((f"Estimations du {jour(p['date_cible'])}", valeurs))
    if d["externes"]:
        sections.append(
            (
                "Prévisions externes Open-Meteo",
                [
                    f"Validité {ligne['date']} · {_fmt(ligne['temperature_c'])} °C · Récupération {ligne['recupere_le']}"
                    for ligne in d["externes"]
                ],
            )
        )
    scores = []
    for cle, label in (("persistance", "Persistance"), ("moyenne_mobile_3j", "Moyenne mobile")):
        m = d["mae"][cle]
        scores.append(f"{label}   {_fmt(m['mae'], ' °C')} (n = {m['n']})")
    sections.append(
        (
            "Erreurs absolues et MAE en °C",
            ["     /     ".join(scores), conclusion(evaluation)],
        )
    )
    alertes = d["alertes_observations"] + d["alertes_previsions"]
    sections.append(
        (
            "Alertes personnalisées",
            [formater_seuils(d["seuils_alertes"])]
            + ([_texte_alerte(a) for a in alertes] or ["Aucun dépassement."]),
        )
    )
    libelles = {
        "temperature_c": "température",
        "vent_kmh": "vent",
        "precipitation_mm": "précipitations",
        "humidite_pct": "humidité",
    }
    manques = [
        jour(m["date"]) + " · " + libelles.get(m["champ"], m["champ"])
        for m in d["valeurs_manquantes"]
    ]
    sections.append(
        (
            "Qualité et limites",
            [
                bilan_qualite(len(manques), d["nombre_lignes_rejetees_global"])
                + " · N/D = indisponible",
                *["  /  ".join(manques[i : i + 3]) for i in range(0, len(manques), 3)],
                LIMITES,
            ],
        )
    )
    return sections


def _bulletin(d, sections, tableau, markdown=False):
    from html import escape

    def texte(s):
        if not markdown:
            return s
        return escape(s).replace("[", "&#91;").replace("]", "&#93;")

    lignes = [("# " if markdown else "") + texte(d["titre"]), d["date_generation"]]
    for titre, contenu in sections:
        if titre:
            lignes.extend(["", ("## " if markdown else "") + titre])
        lignes.append("")
        if titre.startswith("Erreurs"):
            for i, row in enumerate(tableau):
                if markdown:
                    lignes.append("| " + " | ".join(row) + " |")
                    if not i:
                        lignes.append("|" + "---|" * len(row))
                else:
                    lignes.append("  ".join(f"{c:<10}" for c in row).rstrip())
            lignes.append("")
        lignes.extend(("- " if markdown else "") + texte(t) for t in contenu)
    return "\n".join(lignes) + "\n"


def _csv_resultats(d, chemin):
    with chemin.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "ville",
                "date",
                "origine",
                "type",
                "observe_c",
                "persistance_c",
                "moyenne_mobile_c",
                "ae_persistance",
                "ae_moyenne_mobile",
                "n_mm3",
                "date_persistance",
                "dates_mm3",
                "comparaison",
                "mae_p",
                "mae_mm",
                "n_commun",
            ]
        )
        m = d["mae"]
        for r in d["evaluation_7_jours"]:
            w.writerow(
                [
                    d["ville"],
                    r["date"],
                    d["origine"],
                    "evaluation",
                    r["observe_c"],
                    r["persistance_c"],
                    r["moyenne_mobile_c"],
                    r["ae_persistance"],
                    r["ae_moyenne_mobile"],
                    r["mm_n_valides"],
                    r["persistance_date_ref"],
                    " ".join(r["mm_dates_utilisees"]),
                    r["motif"],
                    m["persistance"]["mae"],
                    m["moyenne_mobile_3j"]["mae"],
                    m["persistance"]["n"],
                ]
            )
        p = d["prevision_lendemain"]
        mm = p["moyenne_mobile"]
        w.writerow(
            [
                d["ville"],
                p["date_cible"],
                d["origine"],
                "estimation",
                None,
                p["persistance"]["valeur"],
                mm["valeur"],
                None,
                None,
                mm["n_valides"],
                p["persistance"]["date_reference"],
                " ".join(mm["dates_utilisees"]),
                mm["statut"],
                None,
                None,
                None,
            ]
        )


def brouillon(d, evaluation, avec_pdf):
    p = d["prevision_lendemain"]
    corps = ["Bonjour,"]
    introduction = f"Voici le bulletin de {d['ville']} pour le {jour(p['date_cible'])}."
    if evaluation.get("fictive"):
        introduction += " Cet exemple utilise des relevés fictifs."
    corps.append(introduction)
    if d["note"]:
        corps.append(d["note"])
    valeurs = []
    for cle, libelle in [("persistance", "Persistance"), ("moyenne_mobile", "Moyenne mobile")]:
        t = p[cle]["valeur"]
        valeurs.append(libelle + " · " + (temperature(t) if t is not None else "indisponible"))
    corps.append("\n".join(valeurs + [resume_prevision(p)]))
    corps.append(
        conclusion(evaluation)
        + " Ces résultats passés ne garantissent pas la précision du prochain relevé."
    )
    if d["alertes_previsions"]:
        corps.append(
            "Seuils personnels franchis dans les prévisions (non officiels)\n"
            + "\n".join(_texte_alerte(a) for a in d["alertes_previsions"])
        )
    if avec_pdf:
        corps.append("Vous trouverez le détail des calculs et des alertes dans le PDF joint.")
    corps.append("Bonne journée,\n" + (d["auteur"] or "Équipe météo"))
    return "\n\n".join(corps)


def exporter_bulletin_ville(
    ville,
    evaluation,
    alertes_obs,
    alertes_prev,
    manquants_ville,
    rejets,
    source_fichier="donnees_locales",
    seuils=None,
    chemins_graphiques=None,
    dossier_sortie=EXPORTS_DIR,
    options=None,
):
    """Écrit tous les formats à partir du même dossier de résultats."""
    import re
    from email.message import EmailMessage
    from email.policy import SMTP

    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    journaux = exporter_journal_rejets(rejets, dossier)
    fichiers = {"journal_rejets_" + c: v for c, v in journaux.items()}
    if not evaluation.get("prevision_lendemain"):
        return fichiers
    nom = nettoyer_nom_fichier(ville)
    options = options or {}
    dest = options.get("destinataire", "").strip()
    if dest and not re.fullmatch(r"[^\s@<>,;]+@[^\s@<>,;]+\.[^\s@<>,;]+", dest):
        raise ValueError("Adresse e-mail invalide.")
    d = {
        "ville": ville,
        "titre": " ".join(options.get("titre", "").split()) or "Bulletin météorologique",
        "auteur": options.get("auteur", "").strip(),
        "note": options.get("note", "").strip(),
        "date_generation": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "debut": evaluation["serie_complete"][0]["date"],
        "derniere_date_utilisee": evaluation["derniere_date"],
        "origine": "Observations fictives" if evaluation.get("fictive") else "Observations locales",
        "source_fichier": str(source_fichier),
        "externes": evaluation["externes"],
        "seuils_alertes": seuils or SEUILS_ALERTES_DEFAUT,
        "valeurs_manquantes": manquants_ville,
        "nombre_valeurs_manquantes": len(manquants_ville),
        "nombre_lignes_rejetees_global": len(rejets),
        "prevision_lendemain": evaluation["prevision_lendemain"],
        "evaluation_7_jours": evaluation["lignes_evaluation"],
        "lecture": {
            "prevision": resume_prevision(evaluation["prevision_lendemain"]),
            "evaluation": conclusion(evaluation),
        },
        "mae": {
            "persistance": evaluation["mae_persistance"],
            "moyenne_mobile_3j": evaluation["mae_moyenne_mobile"],
            "meilleure_methode": evaluation["meilleure_methode"],
        },
        "alertes_observations": alertes_obs,
        "alertes_previsions": alertes_prev,
        "limites": LIMITES,
        "graphiques": {k: Path(v).name for k, v in (chemins_graphiques or {}).items() if v},
    }
    sections, tableau = _sections(d, evaluation), _tableau(evaluation)

    def fichier(cle, extension=None):
        chemin = dossier / (
            ("email_" if cle in ("email", "eml") else "") + f"bulletin_{nom}.{extension or cle}"
        )
        fichiers[cle] = str(chemin)
        return chemin

    txt = _bulletin(d, sections, tableau)
    fichier("txt").write_text(txt, encoding="utf-8")
    fichier("md").write_text(_bulletin(d, sections, tableau, True), encoding="utf-8")
    fichier("json").write_text(
        json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8"
    )
    _csv_resultats(d, fichier("csv"))
    try:
        from .bulletin_pdf import generer_pdf

        generer_pdf(fichier("pdf"), d, sections, tableau, evaluation["serie_complete"])
    except ImportError:
        fichiers.pop("pdf", None)
    mail = EmailMessage(policy=SMTP)
    mail["X-Unsent"] = "1"
    if dest:
        mail["To"] = dest
    mail["Subject"] = f"{d['titre']} · {ville} · {d['prevision_lendemain']['date_cible']}"
    corps = brouillon(d, evaluation, "pdf" in fichiers)
    mail.set_content(corps)
    if "pdf" in fichiers:
        pdf = Path(fichiers["pdf"])
        mail.add_attachment(
            pdf.read_bytes(), maintype="application", subtype="pdf", filename=pdf.name
        )
    fichier("eml").write_bytes(mail.as_bytes())
    fichier("email", "txt").write_text(
        f"À : {dest}\nObjet : {mail['Subject']}\n\n{corps}", encoding="utf-8"
    )
    return fichiers
