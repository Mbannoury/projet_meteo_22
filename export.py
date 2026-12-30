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
import json
from pathlib import Path

from alerts import formater_seuils
from config import (
    EMAIL_DESTINATAIRE,
    EMAIL_EXPEDITEUR,
    EXPORTS_DIR,
    LABEL_MOYENNE_MOBILE,
    LABEL_OBSERVATION_LOCALE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
    SEUILS_ALERTES_DEFAUT,
    nettoyer_nom_fichier,
)


def _fmt(valeur, suffixe=""):
    """Formate une valeur numérique ou indique explicitement qu'elle manque."""
    if valeur is None:
        return "N/D"
    return f"{valeur:.2f}{suffixe}"


def exporter_journal_rejets(rejets, dossier_sortie=EXPORTS_DIR):
    """Exporte le journal détaillé des lignes rejetées en CSV et TXT."""
    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    chemin_csv = dossier / "journal_rejets.csv"
    chemin_txt = dossier / "journal_rejets.txt"

    with chemin_csv.open("w", encoding="utf-8", newline="") as fichier:
        ecrivain = csv.writer(fichier)
        ecrivain.writerow(["numero_ligne", "motif_rejet", "ligne_brute"])
        for entree in rejets:
            ligne_str = json.dumps(entree.get("ligne_brute", {}), ensure_ascii=False)
            ecrivain.writerow([entree.get("numero_ligne"), entree.get("motif"), ligne_str])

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


def _construire_texte_bulletin(
    ville,
    evaluation,
    alertes_obs,
    alertes_prev,
    manquants_ville,
    rejets,
    source_fichier,
    seuils,
    chemins_graphiques=None,
):
    """Construit le texte complet du bulletin météorologique en français."""
    date_gen = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    derniere_date = evaluation.get("derniere_date") or "Aucune donnée"
    a_api = evaluation.get("source_api_presente", False)
    description_sources = (
        f"{LABEL_OBSERVATION_LOCALE} (fichier : {source_fichier}) + {LABEL_PREVISION_API}"
        if a_api
        else f"{LABEL_OBSERVATION_LOCALE} (fichier : {source_fichier}) — mode 100 % hors-ligne"
    )

    lignes = [
        "=" * 74,
        f"BULLETIN MÉTÉOROLOGIQUE PERSONNALISÉ — {ville.upper()}",
        "=" * 74,
        f"Ville                     : {ville}",
        f"Date de génération        : {date_gen}",
        f"Dernière donnée utilisée  : {derniere_date}",
        f"Source des données        : {description_sources}",
        f"Seuils d'alerte actifs    : {formater_seuils(seuils)}",
        "",
        "1. SYNTHÈSE DE QUALITÉ DES DONNÉES",
        "-" * 74,
        f"Valeurs manquantes pour {ville} : {len(manquants_ville)}",
    ]

    if manquants_ville:
        for item in manquants_ville:
            lignes.append(f"  - {item['date']} : champ '{item['champ']}' (conservé à None, jamais 0)")
    else:
        lignes.append("  - Aucune valeur manquante.")

    lignes.append(f"Lignes rejetées (global import) : {len(rejets)}")
    if rejets:
        for entree in rejets[:10]:
            lignes.append(f"  - Ligne {entree['numero_ligne']} : {entree['motif']}")
        if len(rejets) > 10:
            lignes.append(f"  - ... ({len(rejets) - 10} autre(s) rejet(s) dans journal_rejets.csv)")
    else:
        lignes.append("  - Aucune ligne rejetée.")

    lignes.extend(["", "2. PRÉVISIONS POUR LA JOURNÉE SUIVANTE", "-" * 74])
    prev = evaluation.get("prevision_lendemain")
    if prev:
        p_pers = prev["persistance"]
        p_mm = prev["moyenne_mobile"]
        p_api = prev["prevision_api"]
        lignes.append(f"Date cible : {prev['date_cible']}")
        lignes.append(
            f"  • {LABEL_PERSISTANCE} : {_fmt(p_pers['valeur'], ' °C')} "
            f"[{p_pers['statut']}] — {p_pers['message']}"
        )
        lignes.append(
            f"  • {LABEL_MOYENNE_MOBILE} : {_fmt(p_mm['valeur'], ' °C')} "
            f"[{p_mm['statut']}] — {p_mm['message']}"
        )
        lignes.append(
            f"  • {LABEL_PREVISION_API} : {_fmt(p_api['valeur'], ' °C')} "
            f"[{p_api['statut']}]"
        )
    else:
        lignes.append("  Aucune prévision calculable (aucun historique disponible).")

    lignes.extend(
        [
            "",
            "3. ÉVALUATION ANTI-FUITE SUR LES 7 DERNIERS JOURS DISPONIBLES",
            "-" * 74,
            f"Statut : {evaluation.get('message', '')}",
            "",
            f"{'Date':<12} {'Obs (°C)':>9} {'Persist.':>9} {'MM 3j':>9} {'API ext.':>9} {'|Err P|':>9} {'|Err MM|':>9}",
            "-" * 74,
        ]
    )

    for row in evaluation.get("lignes_evaluation", []):
        lignes.append(
            f"{row['date']:<12} "
            f"{_fmt(row['observe_c']):>9} "
            f"{_fmt(row['persistance_c']):>9} "
            f"{_fmt(row['moyenne_mobile_c']):>9} "
            f"{_fmt(row['prevision_api_c']):>9} "
            f"{_fmt(row['ae_persistance']):>9} "
            f"{_fmt(row['ae_moyenne_mobile']):>9}"
        )

    mae_p = evaluation.get("mae_persistance", {})
    mae_m = evaluation.get("mae_moyenne_mobile", {})
    mae_api = evaluation.get("mae_api", {})
    lignes.extend(
        [
            "-" * 74,
            f"MAE — {LABEL_PERSISTANCE} : {_fmt(mae_p.get('mae'), ' °C')} "
            f"(n = {mae_p.get('n', 0)}) — {mae_p.get('message', '')}",
            f"MAE — {LABEL_MOYENNE_MOBILE} : {_fmt(mae_m.get('mae'), ' °C')} "
            f"(n = {mae_m.get('n', 0)}) — {mae_m.get('message', '')}",
        ]
    )
    if a_api:
        lignes.append(
            f"MAE — {LABEL_PREVISION_API} : {_fmt(mae_api.get('mae'), ' °C')} "
            f"(n = {mae_api.get('n', 0)}) — {mae_api.get('message', '')}"
        )
    lignes.append(f"Meilleure méthode locale : {evaluation.get('meilleure_methode', 'N/D')}")

    lignes.extend(["", "4. ALERTES MÉTÉOROLOGIQUES DÉCLENCHÉES", "-" * 74])
    toutes_alertes = list(alertes_obs) + list(alertes_prev)
    if toutes_alertes:
        for al in toutes_alertes:
            lignes.append(
                f"  [{al['niveau']}] {al['date']} — {al['type_alerte']} ({al['source']})"
            )
            lignes.append(f"      Justification : {al['justification']}")
    else:
        lignes.append("  Aucune alerte déclenchée selon les seuils configurés.")

    if chemins_graphiques:
        lignes.extend(["", "5. GRAPHIQUES GÉNÉRÉS", "-" * 74])
        for nom, chemin in chemins_graphiques.items():
            if chemin:
                lignes.append(f"  - {nom} : {Path(chemin).name}")

    lignes.append("=" * 74)
    return "\n".join(lignes) + "\n"


def _construire_markdown_bulletin(
    ville,
    evaluation,
    alertes_obs,
    alertes_prev,
    manquants_ville,
    rejets,
    source_fichier,
    seuils,
    chemins_graphiques=None,
):
    """Construit une version Markdown soignée du bulletin météorologique."""
    date_gen = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    derniere_date = evaluation.get("derniere_date") or "Aucune donnée"
    a_api = evaluation.get("source_api_presente", False)
    description_sources = (
        f"{LABEL_OBSERVATION_LOCALE} (`{source_fichier}`) + {LABEL_PREVISION_API}"
        if a_api
        else f"{LABEL_OBSERVATION_LOCALE} (`{source_fichier}`) — hors-ligne"
    )

    lignes = [
        f"# Bulletin Météorologique Personnalisé — {ville}",
        "",
        f"- **Ville :** {ville}",
        f"- **Date de génération :** {date_gen}",
        f"- **Dernière donnée utilisée :** {derniere_date}",
        f"- **Source des données :** {description_sources}",
        f"- **Seuils actifs :** {formater_seuils(seuils)}",
        "",
        "## 1. Qualité des données",
        "",
        f"- **Valeurs manquantes pour {ville} :** {len(manquants_ville)}",
    ]
    if manquants_ville:
        for item in manquants_ville:
            lignes.append(f"  - `{item['date']}` — `{item['champ']}` (conservé à `None`)")
    lignes.append(f"- **Lignes rejetées (total fichier) :** {len(rejets)}")

    lignes.extend(["", "## 2. Prévisions pour le lendemain", ""])
    prev = evaluation.get("prevision_lendemain")
    if prev:
        p_pers = prev["persistance"]
        p_mm = prev["moyenne_mobile"]
        p_api = prev["prevision_api"]
        lignes.extend(
            [
                f"Date cible : **`{prev['date_cible']}`**",
                "",
                "| Méthode / Source | Température prévue (°C) | Statut | Détail |",
                "|---|---:|---|---|",
                f"| {LABEL_PERSISTANCE} | {_fmt(p_pers['valeur'])} | {p_pers['statut']} | {p_pers['message']} |",
                f"| {LABEL_MOYENNE_MOBILE} | {_fmt(p_mm['valeur'])} | {p_mm['statut']} | {p_mm['message']} |",
                f"| {LABEL_PREVISION_API} | {_fmt(p_api['valeur'])} | {p_api['statut']} | Source externe distincte |",
            ]
        )
    else:
        lignes.append("Aucune prévision calculable (aucun historique disponible).")

    lignes.extend(
        [
            "",
            "## 3. Évaluation anti-fuite sur les 7 derniers jours",
            "",
            "| Date | Observé (°C) | Persistance (°C) | Moy. mobile 3j (°C) | API ext. (°C) | |Err. Persist.| | |Err. MM 3j| |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in evaluation.get("lignes_evaluation", []):
        lignes.append(
            f"| {row['date']} | {_fmt(row['observe_c'])} | {_fmt(row['persistance_c'])} | "
            f"{_fmt(row['moyenne_mobile_c'])} | {_fmt(row['prevision_api_c'])} | "
            f"{_fmt(row['ae_persistance'])} | {_fmt(row['ae_moyenne_mobile'])} |"
        )

    mae_p = evaluation.get("mae_persistance", {})
    mae_m = evaluation.get("mae_moyenne_mobile", {})
    lignes.extend(
        [
            "",
            f"- **MAE — {LABEL_PERSISTANCE} :** {_fmt(mae_p.get('mae'), ' °C')} (n = {mae_p.get('n', 0)}) — {mae_p.get('message', '')}",
            f"- **MAE — {LABEL_MOYENNE_MOBILE} :** {_fmt(mae_m.get('mae'), ' °C')} (n = {mae_m.get('n', 0)}) — {mae_m.get('message', '')}",
            f"- **Meilleure méthode locale :** **{evaluation.get('meilleure_methode', 'N/D')}**",
            "",
            "## 4. Alertes déclenchées",
            "",
        ]
    )
    toutes_alertes = list(alertes_obs) + list(alertes_prev)
    if toutes_alertes:
        for al in toutes_alertes:
            lignes.append(
                f"- **[{al['niveau']}] {al['date']} — {al['type_alerte']}** ({al['source']}) : {al['justification']}"
            )
    else:
        lignes.append("Aucune alerte déclenchée.")

    if chemins_graphiques:
        lignes.extend(["", "## 5. Graphiques générés", ""])
        for nom, chemin in chemins_graphiques.items():
            if chemin:
                lignes.append(f"- {nom} : `{Path(chemin).name}`")

    return "\n".join(lignes) + "\n"


def exporter_email_brouillon(
    ville,
    evaluation,
    alertes_obs,
    alertes_prev,
    manquants_ville,
    rejets,
    source_fichier,
    chemins_graphiques=None,
    dossier_sortie=EXPORTS_DIR,
):
    """Génère un brouillon d'e-mail prêt à envoyer (`exports/email_bulletin_<ville>.txt`)."""
    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    nom_ville = nettoyer_nom_fichier(ville)
    chemin = dossier / f"email_bulletin_{nom_ville}.txt"
    date_gen = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    derniere_date = evaluation.get("derniere_date") or "Aucune donnée"
    toutes_alertes = list(alertes_obs) + list(alertes_prev)

    mae_p = evaluation.get("mae_persistance", {})
    mae_m = evaluation.get("mae_moyenne_mobile", {})
    prev = evaluation.get("prevision_lendemain")

    corps = [
        f"De      : {EMAIL_EXPEDITEUR}",
        f"À       : {EMAIL_DESTINATAIRE}",
        f"Date    : {date_gen}",
        f"Objet   : Bulletin météo personnalisé — {ville} (dernière donnée : {derniere_date})",
        "",
        "Bonjour,",
        "",
        f"Veuillez trouver ci-dessous la synthèse du bulletin météorologique personnalisé pour {ville}.",
        "",
        f"- Dernière observation utilisée : {derniere_date}",
        f"- Source principale             : {LABEL_OBSERVATION_LOCALE} ({source_fichier})",
        f"- Valeurs manquantes (ville)    : {len(manquants_ville)}",
        f"- Lignes rejetées (import)      : {len(rejets)}",
        "",
    ]

    if prev:
        corps.extend(
            [
                f"Prévisions locales pour le {prev['date_cible']} :",
                f"  • {LABEL_PERSISTANCE} : {_fmt(prev['persistance']['valeur'], ' °C')}",
                f"  • {LABEL_MOYENNE_MOBILE} : {_fmt(prev['moyenne_mobile']['valeur'], ' °C')}",
                f"  • {LABEL_PREVISION_API} : {_fmt(prev['prevision_api']['valeur'], ' °C')}",
                "",
            ]
        )

    corps.extend(
        [
            "Évaluation sur les 7 derniers jours (MAE) :",
            f"  • Persistance      : {_fmt(mae_p.get('mae'), ' °C')} (n = {mae_p.get('n', 0)})",
            f"  • Moyenne mobile 3j: {_fmt(mae_m.get('mae'), ' °C')} (n = {mae_m.get('n', 0)})",
            f"  • Meilleure méthode: {evaluation.get('meilleure_methode', 'N/D')}",
            "",
            f"Alertes actives ({len(toutes_alertes)}) :",
        ]
    )
    if toutes_alertes:
        for al in toutes_alertes[:5]:
            corps.append(f"  - [{al['niveau']}] {al['date']} — {al['type_alerte']} : {al['justification']}")
        if len(toutes_alertes) > 5:
            corps.append(f"  - ... ({len(toutes_alertes) - 5} autre(s) alerte(s) dans le bulletin complet)")
    else:
        corps.append("  - Aucune alerte déclenchée.")

    corps.extend(["", "Pièces jointes suggérées :"])
    corps.append(f"  - bulletin_{nom_ville}.txt / bulletin_{nom_ville}.md")
    corps.append(f"  - bulletin_{nom_ville}.csv / bulletin_{nom_ville}.json")
    corps.append("  - journal_rejets.csv")
    if chemins_graphiques:
        for chemin_png in chemins_graphiques.values():
            if chemin_png:
                corps.append(f"  - {Path(chemin_png).name}")

    corps.extend(
        [
            "",
            "Cordialement,",
            "Équipe Projet #22 — ENSET Mohammedia",
            "(Module : Compétences Numériques et Informatique)",
        ]
    )

    chemin.write_text("\n".join(corps) + "\n", encoding="utf-8")
    return str(chemin)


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
):
    """
    Exporte le bulletin d'une ville aux formats TXT, Markdown, CSV, JSON
    ainsi que le brouillon d'e-mail prêt à l'envoi et le journal des rejets.
    """
    actifs = seuils if seuils is not None else SEUILS_ALERTES_DEFAUT
    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    nom_ville = nettoyer_nom_fichier(ville)
    date_gen = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. TXT
    chemin_txt = dossier / f"bulletin_{nom_ville}.txt"
    chemin_txt.write_text(
        _construire_texte_bulletin(
            ville,
            evaluation,
            alertes_obs,
            alertes_prev,
            manquants_ville,
            rejets,
            source_fichier,
            actifs,
            chemins_graphiques,
        ),
        encoding="utf-8",
    )

    # 2. Markdown
    chemin_md = dossier / f"bulletin_{nom_ville}.md"
    chemin_md.write_text(
        _construire_markdown_bulletin(
            ville,
            evaluation,
            alertes_obs,
            alertes_prev,
            manquants_ville,
            rejets,
            source_fichier,
            actifs,
            chemins_graphiques,
        ),
        encoding="utf-8",
    )

    # 3. CSV
    chemin_csv = dossier / f"bulletin_{nom_ville}.csv"
    with chemin_csv.open("w", encoding="utf-8", newline="") as fichier:
        ecrivain = csv.writer(fichier)
        ecrivain.writerow(
            [
                "ville",
                "date",
                "type_ligne",
                "source_observation",
                "observe_c",
                "persistance_locale_c",
                "moyenne_mobile_3j_locale_c",
                "prevision_api_externe_c",
                "ae_persistance_c",
                "ae_moyenne_mobile_c",
                "ae_api_c",
                "n_valides_mm3",
            ]
        )
        for row in evaluation.get("lignes_evaluation", []):
            ecrivain.writerow(
                [
                    ville,
                    row["date"],
                    "evaluation_7j",
                    LABEL_OBSERVATION_LOCALE,
                    "" if row["observe_c"] is None else row["observe_c"],
                    "" if row["persistance_c"] is None else row["persistance_c"],
                    "" if row["moyenne_mobile_c"] is None else row["moyenne_mobile_c"],
                    "" if row["prevision_api_c"] is None else row["prevision_api_c"],
                    "" if row["ae_persistance"] is None else row["ae_persistance"],
                    "" if row["ae_moyenne_mobile"] is None else row["ae_moyenne_mobile"],
                    "" if row["ae_api"] is None else row["ae_api"],
                    row["mm_n_valides"],
                ]
            )
        prev = evaluation.get("prevision_lendemain")
        if prev:
            ecrivain.writerow(
                [
                    ville,
                    prev["date_cible"],
                    "prevision_lendemain",
                    "Estimation locale / API externe",
                    "",
                    "" if prev["persistance"]["valeur"] is None else prev["persistance"]["valeur"],
                    "" if prev["moyenne_mobile"]["valeur"] is None else prev["moyenne_mobile"]["valeur"],
                    "" if prev["prevision_api"]["valeur"] is None else prev["prevision_api"]["valeur"],
                    "",
                    "",
                    "",
                    prev["moyenne_mobile"]["n_valides"],
                ]
            )

    # 4. JSON
    chemin_json = dossier / f"bulletin_{nom_ville}.json"
    charge_json = {
        "ville": ville,
        "date_generation": date_gen,
        "derniere_date_utilisee": evaluation.get("derniere_date"),
        "source_fichier": source_fichier,
        "source_api_presente": evaluation.get("source_api_presente", False),
        "libelles_sources": {
            "observation": LABEL_OBSERVATION_LOCALE,
            "persistance": LABEL_PERSISTANCE,
            "moyenne_mobile": LABEL_MOYENNE_MOBILE,
            "api_externe": LABEL_PREVISION_API,
        },
        "seuils_alertes": actifs,
        "nombre_valeurs_manquantes": len(manquants_ville),
        "valeurs_manquantes": manquants_ville,
        "nombre_lignes_rejetees_global": len(rejets),
        "prevision_lendemain": evaluation.get("prevision_lendemain"),
        "evaluation_7_jours": evaluation.get("lignes_evaluation", []),
        "mae": {
            "persistance": evaluation.get("mae_persistance"),
            "moyenne_mobile_3j": evaluation.get("mae_moyenne_mobile"),
            "api_externe": evaluation.get("mae_api"),
            "meilleure_methode": evaluation.get("meilleure_methode"),
        },
        "alertes_observations": alertes_obs,
        "alertes_previsions": alertes_prev,
        "graphiques": chemins_graphiques or {},
    }
    chemin_json.write_text(
        json.dumps(charge_json, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 5. Journal des rejets et brouillon d'e-mail
    journaux = exporter_journal_rejets(rejets, dossier_sortie=dossier)
    chemin_email = exporter_email_brouillon(
        ville,
        evaluation,
        alertes_obs,
        alertes_prev,
        manquants_ville,
        rejets,
        source_fichier,
        chemins_graphiques=chemins_graphiques,
        dossier_sortie=dossier,
    )

    return {
        "txt": str(chemin_txt),
        "md": str(chemin_md),
        "csv": str(chemin_csv),
        "json": str(chemin_json),
        "email": str(chemin_email),
        "journal_rejets_csv": journaux["csv"],
        "journal_rejets_txt": journaux["txt"],
    }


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
        ]
    )
    for obs in sorted(observations or [], key=lambda item: (item.get("ville", ""), item.get("date", ""))):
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
            ]
        )
    return tampon.getvalue().encode("utf-8")
