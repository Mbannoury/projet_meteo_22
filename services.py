"""
Couche backend / orchestration métier — Projet #22 ENSET Mohammedia.

Centralise l'ensemble des traitements applicatifs sans aucune dépendance UI
(ni Streamlit, ni CLI) afin que `app.py` et `main.py` partagent exactement la
même logique :
- chargement et validation des fichiers CSV / JSON (chemin ou octets),
- calcul de statistiques descriptives purement en Python standard,
- analyse complète par ville (prévisions, évaluation anti-fuite 7j, alertes),
- synthèse comparative multi-villes,
- filtrage / catégorisation des alertes et des lignes rejetées,
- audit des conversions d'unités et vérification manuelle en direct,
- génération des archives ZIP complètes (bulletins, PNG, CSV normalisé, logs).
"""

import io
from pathlib import Path
import tempfile
import zipfile

from alerts import detecter_alertes, detecter_alertes_prevision
from config import (
    FICHIER_DEMO_CSV,
    NB_JOURS_EVALUATION,
    nettoyer_nom_fichier,
)
from export import (
    construire_csv_donnees_normalisees,
    exporter_bulletin_ville,
    exporter_journal_rejets,
)
from forecasting import evaluer_modele_7_jours
from io_loader import charger_donnees_locales, recuperer_previsions_open_meteo
from validation import valider_et_normaliser_donnees
from visualization import generer_tous_graphiques, matplotlib_disponible

# ---------------------------------------------------------------------------
# Constantes pédagogiques partagées
# ---------------------------------------------------------------------------
MODELE_CSV_EXEMPLE = (
    "ville,date,temperature,unite_temperature,vent,unite_vent,"
    "precipitation,unite_precipitation,humidite,unite_humidite,source,prevision_api_temp_c\n"
    "Mohammedia,2026-12-01,20.5,°C,18,km/h,0.0,mm,70,%,observation_locale,\n"
    "Mohammedia,2026-12-02,71.6,°F,5.0,m/s,0.5,cm,68,%,observation_locale,21.5\n"
    "Mohammedia,2026-12-03,294.15,K,12,km/h,0.0,mm,65,%,observation_locale,\n"
)

VERIFICATION_MANUELLE_MOHAMMEDIA = [
    ("2026-12-24", 22.00, 20.00, 20.00, 2.00, 2.00),
    ("2026-12-25", 21.00, 22.00, 20.33, 1.00, 0.67),
    ("2026-12-26", 23.00, 21.00, 21.00, 2.00, 2.00),
    ("2026-12-27", 24.00, 23.00, 22.00, 1.00, 2.00),
    ("2026-12-28", 22.00, 24.00, 22.67, 2.00, 0.67),
    ("2026-12-29", 23.00, 22.00, 23.00, 1.00, 0.00),
    ("2026-12-30", 25.00, 23.00, 23.00, 2.00, 2.00),
]

TABLEAU_TESTS_FORMEL = [
    ("T-N1", "Normal", "Chargement meteo_demo.csv (90 lignes) + conversions °F, K, m/s, cm, in", "90 valides, 0 rejet, conversions exactes", "RÉUSSI"),
    ("T-N2", "Normal", "Chargement meteo_demo.json (version JSON hors-ligne)", "90 valides, 0 rejet, cohérence CSV/JSON", "RÉUSSI"),
    ("T-N3", "Normal", "Série Mohammedia (24/12 → 30/12), évaluation 7j", "MAE Persist = 1.5714, MAE MM 3j = 1.3343", "RÉUSSI"),
    ("T-N4", "Normal", "Alertes chaleur/froid/vent/pluie + export complet", "4 types d'alertes + 3 PNG + TXT/MD/CSV/JSON/e-mail", "RÉUSSI"),
    ("T-L1", "Limite", "Ville sans historique (observations = [])", "Statut 'Aucun historique', MAE None, aucun crash", "RÉUSSI"),
    ("T-L2", "Limite", "Anti-fuite temporelle : modification radicale des dates >= t", "Prévisions du jour t strictement inchangées", "RÉUSSI"),
    ("T-L3", "Limite", "Fenêtre [20.0, None, 24.0] + MAE([None, None])", "MM 3j = 22.0 (n=2, jamais 0), garde div/0 OK", "RÉUSSI"),
    ("T-L4", "Limite", "Plage de dates vide + série composée uniquement de None", "Liste vide sans exception, prévision/MAE à None", "RÉUSSI"),
    ("T-E1", "Erreur", "Unités inconnues (degX, bar, litre, ratio) dans anomalies.csv", "3 valides conservées, 13 rejets journalisés", "RÉUSSI"),
    ("T-E2", "Erreur", "Fichier introuvable, CSV vide, JSON syntaxiquement invalide", "ok=False + message clair en français", "RÉUSSI"),
    ("T-E3", "Erreur", "Dates invalides (2026-02-30, 2026-13-01, 15/12/2026, 2026-02-29)", "Dates impossibles rejetées, bissextile 2024 acceptée", "RÉUSSI"),
    ("T-E4", "Erreur", "Doublon (Casablanca, 2026-12-01), humidité 125 %, pluie -5 mm", "1re ligne valide gardée, doublon + 2 bornes rejetés", "RÉUSSI"),
]


# ---------------------------------------------------------------------------
# Utilitaires de formatage et de chargement unifiés
# ---------------------------------------------------------------------------
def formater_valeur(valeur, suffixe="", decimales=2):
    """Formate une valeur numérique ou retourne 'N/D' si elle est manquante."""
    if valeur is None:
        return "N/D"
    return f"{valeur:.{decimales}f}{suffixe}"


def charger_et_valider_fichier(chemin_fichier, nom_affichage=None):
    """Charge un CSV/JSON local, exécute la validation et retourne `(etat, erreur)`."""
    lecture = charger_donnees_locales(chemin_fichier)
    if not lecture["ok"]:
        return None, lecture["erreur"]

    resultat = valider_et_normaliser_donnees(lecture["lignes"])
    resultat["chemin_source"] = nom_affichage or Path(chemin_fichier).name
    resultat["chemin_complet"] = str(chemin_fichier)
    resultat["format_source"] = lecture["format_fichier"]
    return resultat, None


def charger_et_valider_octets(nom_fichier, contenu_octets):
    """Valide un fichier importé en mémoire (ex. depuis un navigateur)."""
    suffixe = Path(nom_fichier).suffix.lower() or ".csv"
    with tempfile.TemporaryDirectory() as dossier_tmp:
        chemin_tmp = Path(dossier_tmp) / f"import{suffixe}"
        chemin_tmp.write_bytes(contenu_octets)
        return charger_et_valider_fichier(chemin_tmp, nom_affichage=nom_fichier)


def recuperer_previsions_api_ville(ville, nb_jours=3):
    """
    Interroge Open-Meteo (optionnel) et valide immédiatement les lignes reçues.

    Retourne un dictionnaire `{ok, previsions, erreur}`.
    """
    reponse = recuperer_previsions_open_meteo(ville, nb_jours=nb_jours)
    if not reponse["ok"]:
        return {"ok": False, "previsions": [], "erreur": reponse["erreur"]}

    val_api = valider_et_normaliser_donnees(reponse["lignes"])
    previsions = val_api["previsions_api_par_ville"].get(ville, [])
    return {"ok": True, "previsions": previsions, "erreur": None}


# ---------------------------------------------------------------------------
# Statistiques descriptives en Python pur
# ---------------------------------------------------------------------------
def _moyenne_valide(valeurs):
    """Calcule une moyenne arithmétique en ignorant les None (sans division par 0)."""
    somme = 0.0
    n = 0
    for val in valeurs:
        if val is not None:
            somme += val
            n += 1
    return round(somme / n, 2) if n > 0 else None


def calculer_statistiques_ville(observations):
    """
    Calcule le profil climatique descriptif d'une ville à partir des observations
    validées (aucune valeur manquante remplacée par 0).
    """
    obs_triees = sorted(observations or [], key=lambda item: item.get("date", ""))
    nb_jours = len(obs_triees)

    if nb_jours == 0:
        return {
            "nb_jours": 0,
            "date_debut": None,
            "date_fin": None,
            "temp_min": None,
            "temp_moy": None,
            "temp_max": None,
            "amplitude_temp": None,
            "derniere_temp": None,
            "tendance_24h": None,
            "tendance_7j": None,
            "vent_moy": None,
            "vent_max": None,
            "pluie_totale": None,
            "nb_jours_pluie": 0,
            "humidite_moy": None,
            "taux_completude_pct": 0.0,
            "nb_valeurs_valides": 0,
            "nb_valeurs_attendues": 0,
        }

    temps = [o["temperature_c"] for o in obs_triees if o.get("temperature_c") is not None]
    vents = [o["vent_kmh"] for o in obs_triees if o.get("vent_kmh") is not None]
    pluies = [o["precipitation_mm"] for o in obs_triees if o.get("precipitation_mm") is not None]
    humidites = [o["humidite_pct"] for o in obs_triees if o.get("humidite_pct") is not None]

    # Taux de complétude exact sur les 4 grandeurs mesurées
    nb_attendus = nb_jours * 4
    nb_valides = len(temps) + len(vents) + len(pluies) + len(humidites)
    taux_completude = round((nb_valides / nb_attendus) * 100.0, 1) if nb_attendus > 0 else 0.0

    # Dernière température valide et tendances (24h et vs moyenne des 7 derniers jours)
    derniere_temp = temps[-1] if temps else None
    tendance_24h = None
    if len(temps) >= 2:
        tendance_24h = round(temps[-1] - temps[-2], 2)

    tendance_7j = None
    if derniere_temp is not None:
        moy_7j = _moyenne_valide([o.get("temperature_c") for o in obs_triees[-7:]])
        if moy_7j is not None:
            tendance_7j = round(derniere_temp - moy_7j, 2)

    temp_min = round(min(temps), 2) if temps else None
    temp_max = round(max(temps), 2) if temps else None
    amplitude = round(temp_max - temp_min, 2) if (temp_min is not None and temp_max is not None) else None
    nb_jours_pluie = sum(1 for p in pluies if p > 0.0)

    return {
        "nb_jours": nb_jours,
        "date_debut": obs_triees[0]["date"],
        "date_fin": obs_triees[-1]["date"],
        "temp_min": temp_min,
        "temp_moy": _moyenne_valide(temps),
        "temp_max": temp_max,
        "amplitude_temp": amplitude,
        "derniere_temp": round(derniere_temp, 2) if derniere_temp is not None else None,
        "tendance_24h": tendance_24h,
        "tendance_7j": tendance_7j,
        "vent_moy": _moyenne_valide(vents),
        "vent_max": round(max(vents), 2) if vents else None,
        "pluie_totale": round(sum(pluies), 2) if pluies else None,
        "nb_jours_pluie": nb_jours_pluie,
        "humidite_moy": _moyenne_valide(humidites),
        "taux_completude_pct": taux_completude,
        "nb_valeurs_valides": nb_valides,
        "nb_valeurs_attendues": nb_attendus,
    }


# ---------------------------------------------------------------------------
# Audits, catégorisation et filtrage métier
# ---------------------------------------------------------------------------
def extraire_conversions_unites(observations):
    """Retourne la liste des relevés ayant subi une conversion vers une unité canonique."""
    conversions = []
    for obs in observations or []:
        u = obs.get("unites_origine", {})
        if (
            (u.get("temperature") or "").lower() not in ("", "°c", "c", "degc")
            or (u.get("vent") or "").lower() not in ("", "km/h", "kmh")
            or (u.get("precipitation") or "").lower() not in ("", "mm")
        ):
            conversions.append(
                {
                    "date": obs["date"],
                    "unite_temp_orig": u.get("temperature") or "-",
                    "temperature_c": obs.get("temperature_c"),
                    "unite_vent_orig": u.get("vent") or "-",
                    "vent_kmh": obs.get("vent_kmh"),
                    "unite_precip_orig": u.get("precipitation") or "-",
                    "precipitation_mm": obs.get("precipitation_mm"),
                    "humidite_pct": obs.get("humidite_pct"),
                }
            )
    return conversions


def categoriser_motif_rejet(motif):
    """Classe un motif de rejet textuel dans une catégorie lisible et stable."""
    texte = str(motif or "").lower()
    if "doublon" in texte:
        return "Doublon"
    if "unité" in texte and "manquante" in texte:
        return "Unité manquante"
    if "unité" in texte:
        return "Unité inconnue"
    if "date" in texte or "mois" in texte or "jour" in texte:
        return "Date invalide"
    if "hors bornes" in texte:
        return "Valeur hors bornes"
    if "numérique" in texte:
        return "Valeur non numérique"
    if "ville" in texte:
        return "Ville manquante"
    if "source" in texte:
        return "Source inconnue"
    return "Autre anomalie"


def categoriser_rejets(rejets):
    """Retourne la répartition `{categorie: nombre}` triée par fréquence décroissante."""
    compteurs = {}
    for entree in rejets or []:
        cat = categoriser_motif_rejet(entree.get("motif", ""))
        compteurs[cat] = compteurs.get(cat, 0) + 1
    return dict(sorted(compteurs.items(), key=lambda item: (-item[1], item[0])))


def filtrer_rejets(rejets, mot_cle="", categorie="Toutes"):
    """Filtre les entrées du journal des rejets par catégorie et/ou mot-clé."""
    recherche = str(mot_cle or "").strip().lower()
    resultat = []
    for entree in rejets or []:
        motif = str(entree.get("motif", ""))
        cat = categoriser_motif_rejet(motif)
        if categorie and categorie != "Toutes" and cat != categorie:
            continue
        if recherche and recherche not in motif.lower() and recherche not in str(entree.get("ligne_brute", "")).lower():
            continue
        resultat.append(
            {
                "numero_ligne": entree.get("numero_ligne"),
                "categorie": cat,
                "motif": motif,
                "ligne_brute": entree.get("ligne_brute", {}),
            }
        )
    return resultat


def filtrer_alertes(alertes_obs, alertes_prev, filtre="Toutes"):
    """Filtre la liste combinée d'alertes selon le mode sélectionné."""
    toutes = list(alertes_obs or []) + list(alertes_prev or [])
    if filtre == "ÉLEVÉE uniquement":
        return [a for a in toutes if a.get("niveau") == "ÉLEVÉE"]
    if filtre == "MODÉRÉE uniquement":
        return [a for a in toutes if a.get("niveau") == "MODÉRÉE"]
    if filtre == "Observations":
        return list(alertes_obs or [])
    if filtre == "Prévisions J+1":
        return list(alertes_prev or [])
    return toutes


# ---------------------------------------------------------------------------
# Analyse complète par ville & synthèse multi-villes
# ---------------------------------------------------------------------------
def analyser_ville(etat, ville, seuils, nb_jours=NB_JOURS_EVALUATION, previsions_api_override=None):
    """
    Exécute le pipeline analytique complet pour une ville donnée :
    prévisions anti-fuite 7j, alertes observées/prévues, statistiques climatiques,
    valeurs manquantes et audit des conversions d'unités.
    """
    obs = etat["observations_par_ville"].get(ville, []) if etat else []
    manquants = etat["manquants_par_ville"].get(ville, []) if etat else []
    if previsions_api_override is not None:
        prev_api = list(previsions_api_override)
        api_active = len(prev_api) > 0
    else:
        prev_api = list(etat["previsions_api_par_ville"].get(ville, [])) if etat else []
        api_active = False

    evaluation = evaluer_modele_7_jours(obs, nb_jours=nb_jours, previsions_api=prev_api)
    alertes_obs = detecter_alertes(obs, seuils)
    alertes_prev = detecter_alertes_prevision(ville, evaluation.get("prevision_lendemain"), seuils)
    toutes_alertes = list(alertes_obs) + list(alertes_prev)
    nb_elevees = sum(1 for a in toutes_alertes if a.get("niveau") == "ÉLEVÉE")

    return {
        "ville": ville,
        "observations": obs,
        "evaluation": evaluation,
        "alertes_obs": alertes_obs,
        "alertes_prev": alertes_prev,
        "toutes_alertes": toutes_alertes,
        "nb_alertes_elevees": nb_elevees,
        "nb_alertes_moderees": len(toutes_alertes) - nb_elevees,
        "statistiques": calculer_statistiques_ville(obs),
        "manquants": manquants,
        "conversions": extraire_conversions_unites(obs),
        "derniere_date": evaluation.get("derniere_date"),
        "api_active": api_active,
    }


def construire_synthese_villes(etat, seuils, api_overrides=None, nb_jours=NB_JOURS_EVALUATION):
    """Calcule la comparaison synthétique de toutes les villes du jeu chargé."""
    api_overrides = api_overrides or {}
    lignes = []
    for ville in etat["resume"]["villes"]:
        analyse = analyser_ville(
            etat,
            ville,
            seuils,
            nb_jours=nb_jours,
            previsions_api_override=api_overrides.get(ville),
        )
        stats = analyse["statistiques"]
        eval_res = analyse["evaluation"]
        prev = eval_res.get("prevision_lendemain") or {}

        lignes.append(
            {
                "ville": ville,
                "nb_jours": stats["nb_jours"],
                "temp_min": stats["temp_min"],
                "temp_moy": stats["temp_moy"],
                "temp_max": stats["temp_max"],
                "amplitude_temp": stats["amplitude_temp"],
                "vent_max": stats["vent_max"],
                "pluie_totale": stats["pluie_totale"],
                "humidite_moy": stats["humidite_moy"],
                "taux_completude_pct": stats["taux_completude_pct"],
                "nb_manquants": len(analyse["manquants"]),
                "nb_alertes": len(analyse["toutes_alertes"]),
                "nb_alertes_elevees": analyse["nb_alertes_elevees"],
                "mae_persistance": eval_res["mae_persistance"].get("mae"),
                "mae_mm3": eval_res["mae_moyenne_mobile"].get("mae"),
                "mae_api": eval_res["mae_api"].get("mae"),
                "meilleure_methode": eval_res.get("meilleure_methode", "N/D"),
                "prev_persist": (prev.get("persistance") or {}).get("valeur"),
                "prev_mm3": (prev.get("moyenne_mobile") or {}).get("valeur"),
            }
        )
    return lignes


# ---------------------------------------------------------------------------
# Vérification manuelle en direct
# ---------------------------------------------------------------------------
def verifier_concordance_manuelle(chemin_demo_csv=FICHIER_DEMO_CSV):
    """
    Compare en direct le calcul manuel de référence (Mohammedia, 7 derniers jours)
    avec la sortie réelle de `evaluer_modele_7_jours()`.
    """
    etat, erreur = charger_et_valider_fichier(chemin_demo_csv, "meteo_demo.csv")
    if erreur or not etat:
        return {"ok": False, "erreur": erreur or "Fichier de référence indisponible.", "lignes": []}

    eval_m = evaluer_modele_7_jours(
        etat["observations_par_ville"].get("Mohammedia", []),
        nb_jours=NB_JOURS_EVALUATION,
    )
    lignes_py = {item["date"]: item for item in eval_m["lignes_evaluation"]}
    comparaison = []
    ecart_max = 0.0

    for date_str, obs_m, p_m, mm_m, aep_m, aemm_m in VERIFICATION_MANUELLE_MOHAMMEDIA:
        py = lignes_py.get(date_str, {})
        ecart = max(
            abs((py.get("persistance_c") or 0.0) - p_m),
            abs((py.get("moyenne_mobile_c") or 0.0) - mm_m),
            abs((py.get("ae_persistance") or 0.0) - aep_m),
            abs((py.get("ae_moyenne_mobile") or 0.0) - aemm_m),
        )
        ecart_max = max(ecart_max, ecart)
        comparaison.append(
            {
                "date": date_str,
                "observe": obs_m,
                "persist_manuel": p_m,
                "persist_python": py.get("persistance_c"),
                "mm_manuel": mm_m,
                "mm_python": py.get("moyenne_mobile_c"),
                "aep_manuel": aep_m,
                "aep_python": py.get("ae_persistance"),
                "aemm_manuel": aemm_m,
                "aemm_python": py.get("ae_moyenne_mobile"),
                "ecart": round(ecart, 6),
                "exact": ecart < 1e-6,
            }
        )

    return {
        "ok": True,
        "erreur": None,
        "lignes": comparaison,
        "ecart_max": round(ecart_max, 6),
        "mae_persistance": eval_m["mae_persistance"].get("mae"),
        "mae_mm3": eval_m["mae_moyenne_mobile"].get("mae"),
        "concordance_totale": ecart_max < 1e-6,
    }


# ---------------------------------------------------------------------------
# Exportation & Archives ZIP
# ---------------------------------------------------------------------------
def construire_archive_zip_ville(fichiers, chemins_png, donnees_csv_norm=None, ville=None):
    """Assemble en mémoire l'archive ZIP complète d'une ville déjà exportée."""
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for cle in (
            "txt",
            "md",
            "csv",
            "json",
            "email",
            "journal_rejets_csv",
            "journal_rejets_txt",
        ):
            chemin_str = fichiers.get(cle)
            if chemin_str:
                chemin = Path(chemin_str)
                if chemin.exists():
                    zf.write(chemin, arcname=chemin.name)

        for chemin_str in (chemins_png or {}).values():
            if chemin_str:
                chemin = Path(chemin_str)
                if chemin.exists():
                    zf.write(chemin, arcname=chemin.name)

        if donnees_csv_norm and ville:
            nom_csv = f"donnees_normalisees_{nettoyer_nom_fichier(ville)}.csv"
            zf.writestr(nom_csv, donnees_csv_norm)

    return tampon.getvalue()


def preparer_pack_exports_ville(etat, ville, seuils, previsions_api_override=None, nb_jours=NB_JOURS_EVALUATION):
    """
    Génère en une seule passe (et retourne entièrement en mémoire) tous les
    livrables d'une ville : 3 PNG Matplotlib, bulletins TXT/MD/CSV/JSON,
    brouillon e-mail, journal des rejets, CSV normalisé et archive ZIP.

    Idéal pour la mise en cache Streamlit (`@st.cache_data`) afin d'éviter de
    re-rendre les graphiques PNG à chaque clic dans l'interface.
    """
    analyse = analyser_ville(
        etat,
        ville,
        seuils,
        nb_jours=nb_jours,
        previsions_api_override=previsions_api_override,
    )
    evaluation = analyse["evaluation"]
    if evaluation["statut"] != "OK":
        return {"ok": False, "pngs": [], "fichiers": {}, "apercus": {}, "csv_normalise": b"", "zip": b""}

    with tempfile.TemporaryDirectory() as dossier_tmp:
        chemins_png = (
            generer_tous_graphiques(
                ville, evaluation, seuils=seuils, dossier_sortie=dossier_tmp
            )
            if matplotlib_disponible()
            else {}
        )
        fichiers_chemins = exporter_bulletin_ville(
            ville=ville,
            evaluation=evaluation,
            alertes_obs=analyse["alertes_obs"],
            alertes_prev=analyse["alertes_prev"],
            manquants_ville=analyse["manquants"],
            rejets=etat["rejets"],
            source_fichier=etat["chemin_source"],
            seuils=seuils,
            chemins_graphiques=chemins_png,
            dossier_sortie=dossier_tmp,
        )
        csv_norm = construire_csv_donnees_normalisees(analyse["observations"])

        pngs = []
        titres = {
            "temperatures": "1. Températures observées, prévisions et seuils d'alerte (°C)",
            "evaluation": "2. Erreurs absolues journalières (7 derniers jours) et MAE (°C)",
            "indicateurs": "3. Vitesse du vent (km/h) et précipitations (mm)",
        }
        for cle, titre in titres.items():
            chemin_str = chemins_png.get(cle)
            if chemin_str:
                p = Path(chemin_str)
                pngs.append({"cle": cle, "titre": titre, "nom": p.name, "bytes": p.read_bytes()})

        fichiers = {}
        for cle, chemin_str in fichiers_chemins.items():
            p = Path(chemin_str)
            fichiers[cle] = {"nom": p.name, "bytes": p.read_bytes()}

        apercus = {
            "md": Path(fichiers_chemins["md"]).read_text(encoding="utf-8"),
            "txt": Path(fichiers_chemins["txt"]).read_text(encoding="utf-8"),
            "email": Path(fichiers_chemins["email"]).read_text(encoding="utf-8"),
            "json": Path(fichiers_chemins["json"]).read_text(encoding="utf-8"),
        }
        zip_bytes = construire_archive_zip_ville(
            fichiers_chemins, chemins_png, donnees_csv_norm=csv_norm, ville=ville
        )

    return {
        "ok": True,
        "matplotlib_ok": bool(pngs),
        "pngs": pngs,
        "fichiers": fichiers,
        "apercus": apercus,
        "csv_normalise": csv_norm,
        "zip": zip_bytes,
    }


def construire_archive_zip_villes(etat, villes, seuils, api_overrides=None, nb_jours=NB_JOURS_EVALUATION):
    """
    Génère une archive ZIP en mémoire contenant pour chaque ville :
    bulletins TXT/MD/CSV/JSON, brouillon e-mail, données normalisées CSV,
    3 graphiques PNG (si matplotlib est installé) et journal global des rejets.
    """
    api_overrides = api_overrides or {}
    tampon = io.BytesIO()
    dossier_unique = len(villes) == 1

    with tempfile.TemporaryDirectory() as dossier_tmp:
        with zipfile.ZipFile(tampon, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for ville in villes:
                analyse = analyser_ville(
                    etat,
                    ville,
                    seuils,
                    nb_jours=nb_jours,
                    previsions_api_override=api_overrides.get(ville),
                )
                nom_v = nettoyer_nom_fichier(ville)
                sous_dossier = Path(dossier_tmp) / nom_v

                chemins_png = (
                    generer_tous_graphiques(
                        ville, analyse["evaluation"], seuils=seuils, dossier_sortie=sous_dossier
                    )
                    if matplotlib_disponible()
                    else {}
                )
                fichiers = exporter_bulletin_ville(
                    ville=ville,
                    evaluation=analyse["evaluation"],
                    alertes_obs=analyse["alertes_obs"],
                    alertes_prev=analyse["alertes_prev"],
                    manquants_ville=analyse["manquants"],
                    rejets=etat["rejets"],
                    source_fichier=etat["chemin_source"],
                    seuils=seuils,
                    chemins_graphiques=chemins_png,
                    dossier_sortie=sous_dossier,
                )

                prefixe = "" if dossier_unique else f"{nom_v}/"
                for cle in ("txt", "md", "csv", "json", "email"):
                    chemin = Path(fichiers[cle])
                    if chemin.exists():
                        zf.write(chemin, arcname=f"{prefixe}{chemin.name}")
                for chemin_str in chemins_png.values():
                    if chemin_str:
                        chemin = Path(chemin_str)
                        if chemin.exists():
                            zf.write(chemin, arcname=f"{prefixe}{chemin.name}")

                csv_norm = construire_csv_donnees_normalisees(analyse["observations"])
                zf.writestr(f"{prefixe}donnees_normalisees_{nom_v}.csv", csv_norm)

            journaux = exporter_journal_rejets(etat["rejets"], dossier_sortie=dossier_tmp)
            for chemin_str in journaux.values():
                chemin = Path(chemin_str)
                if chemin.exists():
                    zf.write(chemin, arcname=chemin.name)

    return tampon.getvalue()
