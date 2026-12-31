"""
Suite de tests automatisés — Projet #22 ENSET Mohammedia.

12 cas documentés (4 cas normaux, 4 cas limites, 4 cas d'erreur) :
- T-N1 : Import CSV valide (30j × 3 villes) et normalisation d'unités (°F, K, m/s, mph, cm, in)
- T-N2 : Import JSON valide cohérent avec le jeu CSV
- T-N3 : Persistance, moyenne mobile 3j, erreurs absolues et MAE sur série connue
- T-N4 : Détection d'alertes (chaleur, froid, vent, pluie) et export complet des bulletins/graphiques
- T-L1 : Ville sans historique -> message explicite, aucun plantage
- T-L2 : Intégrité anti-fuite temporelle (modifier les dates >= t ne change pas ŷ_t)
- T-L3 : Valeurs manquantes dans la fenêtre 3j (jamais 0) et garde division par zéro MAE
- T-L4 : Plage de dates vide et historique uniquement composé de valeurs manquantes
- T-E1 : Unités inconnues (degX, bar, litre, ratio) rejetées et journalisées
- T-E2 : Fichier introuvable, fichier vide et JSON invalide gérés sans plantage
- T-E3 : Dates impossibles ou mal formées (2026-02-30, 15/12/2026) rejetées
- T-E4 : Doublons (ville, date) et valeurs hors bornes rejetés proprement
"""

import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from atlas_meteo.alerts import copier_seuils_defaut, detecter_alertes, detecter_alertes_prevision
from atlas_meteo.config import FICHIER_ANOMALIES_CSV, FICHIER_DEMO_CSV, FICHIER_DEMO_JSON
from atlas_meteo.export import construire_csv_donnees_normalisees, exporter_bulletin_ville
from atlas_meteo.forecasting import (
    calculer_mae,
    evaluer_modele_7_jours,
    filtrer_par_periode,
    prevoir_moyenne_mobile,
    prevoir_persistance,
)
from atlas_meteo.io_loader import charger_donnees_csv, charger_donnees_json, charger_donnees_locales
from atlas_meteo.services import (
    analyser_ville,
    calculer_statistiques_ville,
    categoriser_rejets,
    charger_et_valider_fichier,
    construire_archive_zip_villes,
    construire_synthese_villes,
    filtrer_alertes,
    filtrer_rejets,
    formater_valeur,
    verifier_concordance_manuelle,
)
from atlas_meteo.validation import normaliser_unite, valider_date_iso, valider_et_normaliser_donnees
from atlas_meteo.visualization import generer_tous_graphiques


def _obs(date_str, temp_c, ville="TestVille", vent=10.0, precip=0.0, hum=50.0):
    """Fabrique une observation déjà normalisée pour les tests unitaires."""
    return {
        "ville": ville,
        "date": date_str,
        "temperature_c": temp_c,
        "vent_kmh": vent,
        "precipitation_mm": precip,
        "humidite_pct": hum,
        "source": "observation_locale",
        "prevision_api_temp_c": None,
    }


# ---------------------------------------------------------------------------
# CAS NORMAUX (4 tests)
# ---------------------------------------------------------------------------


def test_tn1_import_csv_et_normalisation_unites():
    """T-N1 : Import du CSV de démo (30j × 3 villes) et conversions d'unités."""
    lecture = charger_donnees_csv(FICHIER_DEMO_CSV)
    assert lecture["ok"] is True
    assert len(lecture["lignes"]) == 90

    resultat = valider_et_normaliser_donnees(lecture["lignes"])
    assert resultat["resume"]["total_valides"] == 90
    assert resultat["resume"]["total_rejetees"] == 0
    assert resultat["resume"]["villes"] == ["Casablanca", "Marrakech", "Mohammedia"]
    for ville in ("Mohammedia", "Casablanca", "Marrakech"):
        assert len(resultat["observations_par_ville"][ville]) == 30

    # Contrôle précis des formules de conversion
    ok_f, val_f, _ = normaliser_unite("77", "°F", "temperature")
    assert ok_f is True and val_f == 25.0

    ok_k, val_k, _ = normaliser_unite("300.15", "K", "temperature")
    assert ok_k is True and val_k == 27.0

    ok_ms, val_ms, _ = normaliser_unite("10", "m/s", "vent")
    assert ok_ms is True and val_ms == 36.0

    ok_cm, val_cm, _ = normaliser_unite("1.5", "cm", "precipitation")
    assert ok_cm is True and val_cm == 15.0

    ok_in, val_in, _ = normaliser_unite("1", "in", "precipitation")
    assert ok_in is True and val_in == 25.4


def test_tn2_import_json_coherent():
    """T-N2 : Import JSON hors-ligne cohérent avec le jeu de données CSV."""
    lecture_json = charger_donnees_json(FICHIER_DEMO_JSON)
    assert lecture_json["ok"] is True
    assert len(lecture_json["lignes"]) == 90

    val_json = valider_et_normaliser_donnees(lecture_json["lignes"])
    assert val_json["resume"]["total_valides"] == 90
    assert val_json["resume"]["total_rejetees"] == 0


def test_tn3_previsions_et_mae_serie_connue():
    """T-N3 : Vérification exacte de persistance, MM 3j, AE et MAE (Mohammedia J21–J30)."""
    serie = [
        _obs("2026-12-21", 21.0, "Mohammedia"),
        _obs("2026-12-22", 19.0, "Mohammedia"),
        _obs("2026-12-23", 20.0, "Mohammedia"),
        _obs("2026-12-24", 22.0, "Mohammedia"),
        _obs("2026-12-25", 21.0, "Mohammedia"),
        _obs("2026-12-26", 23.0, "Mohammedia"),
        _obs("2026-12-27", 24.0, "Mohammedia"),
        _obs("2026-12-28", 22.0, "Mohammedia"),
        _obs("2026-12-29", 23.0, "Mohammedia"),
        _obs("2026-12-30", 25.0, "Mohammedia"),
    ]
    evaluation = evaluer_modele_7_jours(serie, nb_jours=7)
    assert evaluation["statut"] == "OK"
    assert evaluation["nb_jours_evalues"] == 7

    # Vérification manuelle du 2026-12-24 : persist = 20.0, MM3 = (21+19+20)/3 = 20.0
    j24 = evaluation["lignes_evaluation"][0]
    assert j24["date"] == "2026-12-24"
    assert j24["persistance_c"] == 20.0
    assert j24["moyenne_mobile_c"] == 20.0
    assert j24["ae_persistance"] == 2.0
    assert j24["ae_moyenne_mobile"] == 2.0

    # MAE Persistance = (2 + 1 + 2 + 1 + 2 + 1 + 2) / 7 = 11 / 7 = 1.5714
    assert evaluation["mae_persistance"]["n"] == 7
    assert evaluation["mae_persistance"]["mae"] == pytest.approx(11 / 7)

    # MAE MM 3j = (2 + 2/3 + 2 + 2 + 2/3 + 0 + 2) / 7 = 4/3
    assert evaluation["mae_moyenne_mobile"]["n"] == 7
    assert evaluation["mae_moyenne_mobile"]["mae"] == pytest.approx(4 / 3)
    assert "Moyenne mobile" in evaluation["meilleure_methode"]


def test_tn4_alertes_et_exports_complets(tmp_path):
    """T-N4 : Déclenchement des 4 types d'alertes et génération de tous les exports."""
    seuils = copier_seuils_defaut()
    obs = [
        _obs("2026-12-01", 20.0, "Marrakech", vent=15.0, precip=0.0),
        _obs("2026-12-02", 38.0, "Marrakech", vent=45.0, precip=25.0),
        _obs("2026-12-03", 6.0, "Marrakech", vent=10.0, precip=0.0),
        _obs("2026-12-04", 36.5, "Marrakech", vent=12.0, precip=0.0),
    ]
    alertes = detecter_alertes(obs, seuils)
    types = {a["type_alerte"] for a in alertes}
    assert {"Chaleur forte", "Froid", "Vent fort", "Pluie abondante"}.issubset(types)

    eval_res = evaluer_modele_7_jours(obs, nb_jours=3)
    alertes_prev = detecter_alertes_prevision("Marrakech", eval_res["prevision_lendemain"], seuils)
    assert any("prévue" in a["type_alerte"] for a in alertes_prev)

    pngs = generer_tous_graphiques("Marrakech", eval_res, seuils, dossier_sortie=tmp_path)
    for chemin in pngs.values():
        assert chemin is not None and Path(chemin).exists()

    exports = exporter_bulletin_ville(
        ville="Marrakech",
        evaluation=eval_res,
        alertes_obs=alertes,
        alertes_prev=alertes_prev,
        manquants_ville=[],
        rejets=[{"numero_ligne": 9, "motif": "Test rejet", "ligne_brute": {"ville": "X"}}],
        source_fichier="test.csv",
        seuils=seuils,
        chemins_graphiques=pngs,
        dossier_sortie=tmp_path,
    )
    for chemin in exports.values():
        assert Path(chemin).exists()

    contenu_txt = Path(exports["txt"]).read_text(encoding="utf-8")
    assert "Marrakech" in contenu_txt
    assert "Estimation locale — Persistance" in contenu_txt
    assert "Estimation locale — Moyenne mobile 3j" in contenu_txt
    assert "Chaleur forte" in contenu_txt


# ---------------------------------------------------------------------------
# CAS LIMITES (4 tests)
# ---------------------------------------------------------------------------


def test_tl1_ville_sans_historique():
    """T-L1 : Ville sans aucun historique -> message explicite, aucun plantage."""
    evaluation = evaluer_modele_7_jours([], nb_jours=7)
    assert evaluation["statut"] == "Aucun historique"
    assert "Aucun historique" in evaluation["message"]
    assert evaluation["mae_persistance"]["mae"] is None
    assert evaluation["mae_moyenne_mobile"]["mae"] is None
    assert evaluation["lignes_evaluation"] == []
    assert detecter_alertes([]) == []


def test_tl2_anti_fuite_temporelle_stricte():
    """T-L2 : Modifier les observations >= t ne modifie jamais les prévisions à t."""
    base = [
        _obs("2026-12-01", 18.0),
        _obs("2026-12-02", 20.0),
        _obs("2026-12-03", 22.0),
        _obs("2026-12-04", 21.0),
        _obs("2026-12-05", 23.0),
    ]
    modifie = [
        _obs("2026-12-01", 18.0),
        _obs("2026-12-02", 20.0),
        _obs("2026-12-03", 22.0),
        _obs("2026-12-04", 59.0),  # Date == t modifiée radicalement
        _obs("2026-12-05", -40.0),  # Date > t modifiée radicalement
    ]

    p_base = prevoir_persistance(base, "2026-12-04")
    p_mod = prevoir_persistance(modifie, "2026-12-04")
    assert p_base["valeur"] == p_mod["valeur"] == 22.0

    mm_base = prevoir_moyenne_mobile(base, "2026-12-04", fenetre=3)
    mm_mod = prevoir_moyenne_mobile(modifie, "2026-12-04", fenetre=3)
    assert mm_base["valeur"] == mm_mod["valeur"] == 20.0


def test_tl3_valeurs_manquantes_fenetre_et_division_par_zero_mae():
    """T-L3 : None ignoré (jamais 0) dans MM 3j + protection division par 0 pour MAE."""
    obs = [
        _obs("2026-12-01", 20.0),
        _obs("2026-12-02", None),
        _obs("2026-12-03", 24.0),
    ]
    mm = prevoir_moyenne_mobile(obs, "2026-12-04", fenetre=3)
    # Doit valoir (20 + 24) / 2 = 22.0, et surtout PAS (20 + 0 + 24) / 3 = 14.67 !
    assert mm["valeur"] == 22.0
    assert mm["n_valides"] == 2
    assert mm["n_manquants"] == 1

    # Persistance doit remonter à 24.0
    pers = prevoir_persistance(obs, "2026-12-04")
    assert pers["valeur"] == 24.0

    # Garde division par zéro pour la MAE
    mae_vide = calculer_mae([None, None])
    assert mae_vide["mae"] is None
    assert mae_vide["n"] == 0
    assert mae_vide["message"] == "Non calculable (aucune paire valide)"


def test_tl4_periode_vide_et_temperatures_toutes_manquantes():
    """T-L4 : Sélection de période vide et série composée uniquement de None."""
    obs = [_obs("2026-12-01", None), _obs("2026-12-02", None)]
    assert filtrer_par_periode(obs, "2027-01-01", "2027-01-10") == []

    mm = prevoir_moyenne_mobile(obs, "2026-12-03", fenetre=3)
    assert mm["valeur"] is None
    assert mm["statut"] == "Non calculable"

    evaluation = evaluer_modele_7_jours(obs, nb_jours=7)
    assert evaluation["mae_persistance"]["mae"] is None
    assert evaluation["mae_moyenne_mobile"]["mae"] is None


# ---------------------------------------------------------------------------
# CAS D'ERREUR (4 tests)
# ---------------------------------------------------------------------------


def test_te1_unites_inconnues_rejetees_et_journalisees():
    """T-E1 : Unités inconnues (degX, bar, litre, ratio) rejetées avec motif explicite."""
    ok, val, motif = normaliser_unite("22", "degX", "temperature")
    assert ok is False and val is None
    assert "inconnue" in motif.lower()

    lecture = charger_donnees_csv(FICHIER_ANOMALIES_CSV)
    assert lecture["ok"] is True
    resultat = valider_et_normaliser_donnees(lecture["lignes"])

    motifs = " | ".join(r["motif"] for r in resultat["rejets"])
    assert "degX" in motifs
    assert "bar" in motifs
    assert "litre" in motifs
    assert "ratio" in motifs
    # Les 3 lignes valides du fichier d'anomalies doivent être conservées (dont 1 avec None)
    assert resultat["resume"]["total_valides"] == 3
    assert resultat["resume"]["total_rejetees"] == 13


def test_te2_fichier_absent_vide_et_json_invalide(tmp_path):
    """T-E2 : Fichier absent, vide ou JSON corrompu gérés sans exception."""
    absent = charger_donnees_locales(tmp_path / "inexistant.csv")
    assert absent["ok"] is False
    assert "introuvable" in absent["erreur"].lower()

    csv_vide = tmp_path / "vide.csv"
    csv_vide.write_text("", encoding="utf-8")
    res_vide = charger_donnees_csv(csv_vide)
    assert res_vide["ok"] is False
    assert "vide" in res_vide["erreur"].lower()

    json_casse = tmp_path / "casse.json"
    json_casse.write_text("{invalide", encoding="utf-8")
    res_json = charger_donnees_json(json_casse)
    assert res_json["ok"] is False
    assert "invalide" in res_json["erreur"].lower()


def test_te3_dates_invalides_rejetees():
    """T-E3 : Dates impossibles ou mal formées rejetées proprement."""
    assert valider_date_iso("2026-02-30")[0] is False
    assert valider_date_iso("2026-13-01")[0] is False
    assert valider_date_iso("15/12/2026")[0] is False
    assert valider_date_iso("2026-12-30")[0] is True
    # Année bissextile 2024 vs non bissextile 2026
    assert valider_date_iso("2024-02-29")[0] is True
    assert valider_date_iso("2026-02-29")[0] is False


def test_te4_doublons_et_valeurs_hors_bornes():
    """T-E4 : Doublon (ville, date) supprimé (1re valide gardée) + hors bornes rejeté."""
    lignes = [
        {
            "_numero_ligne": 2,
            "ville": "Casablanca",
            "date": "2026-12-01",
            "temperature": "20",
            "unite_temperature": "°C",
            "vent": "10",
            "unite_vent": "km/h",
            "precipitation": "0",
            "unite_precipitation": "mm",
            "humidite": "65",
            "unite_humidite": "%",
        },
        {
            "_numero_ligne": 3,
            "ville": "Casablanca",
            "date": "2026-12-01",
            "temperature": "25",
            "unite_temperature": "°C",
            "vent": "10",
            "unite_vent": "km/h",
            "precipitation": "0",
            "unite_precipitation": "mm",
            "humidite": "65",
            "unite_humidite": "%",
        },
        {
            "_numero_ligne": 4,
            "ville": "Casablanca",
            "date": "2026-12-02",
            "temperature": "20",
            "unite_temperature": "°C",
            "vent": "10",
            "unite_vent": "km/h",
            "precipitation": "0",
            "unite_precipitation": "mm",
            "humidite": "125",
            "unite_humidite": "%",
        },
        {
            "_numero_ligne": 5,
            "ville": "Casablanca",
            "date": "2026-12-03",
            "temperature": "20",
            "unite_temperature": "°C",
            "vent": "10",
            "unite_vent": "km/h",
            "precipitation": "-5",
            "unite_precipitation": "mm",
            "humidite": "50",
            "unite_humidite": "%",
        },
    ]
    res = valider_et_normaliser_donnees(lignes)
    assert res["resume"]["total_valides"] == 1
    assert res["observations_par_ville"]["Casablanca"][0]["temperature_c"] == 20.0
    assert res["resume"]["total_doublons"] == 1
    assert res["resume"]["total_rejetees"] == 3


# ---------------------------------------------------------------------------
# COUCHE BACKEND / SERVICES (6 tests supplémentaires)
# ---------------------------------------------------------------------------


def test_ts1_statistiques_climatiques_et_formatage():
    """T-S1 : Profil climatique descriptif (sans remplacer None par 0) et formatage."""
    assert formater_valeur(None, " °C") == "N/D"
    assert formater_valeur(21.5, " °C") == "21.50 °C"

    obs = [
        _obs("2026-12-01", 20.0, vent=10.0, precip=0.0, hum=60.0),
        _obs("2026-12-02", None, vent=20.0, precip=5.0, hum=70.0),
        _obs("2026-12-03", 24.0, vent=30.0, precip=15.0, hum=80.0),
    ]
    stats = calculer_statistiques_ville(obs)
    assert stats["nb_jours"] == 3
    assert stats["temp_min"] == 20.0
    assert stats["temp_max"] == 24.0
    assert stats["temp_moy"] == 22.0  # (20 + 24) / 2, pas / 3 !
    assert stats["amplitude_temp"] == 4.0
    assert stats["tendance_24h"] is None  # La veille est manquante.
    assert stats["vent_max"] == 30.0
    assert stats["pluie_totale"] == 20.0
    assert stats["nb_jours_pluie"] == 2
    assert stats["humidite_moy"] == 70.0
    assert stats["taux_completude_pct"] == round((11 / 12) * 100.0, 1)

    vide = calculer_statistiques_ville([])
    assert vide["nb_jours"] == 0 and vide["temp_moy"] is None


def test_ts2_analyser_ville_et_synthese_multi_villes():
    """T-S2 : Orchestration backend unifiée par ville et synthèse comparative."""
    etat, err = charger_et_valider_fichier(FICHIER_DEMO_CSV)
    assert err is None and etat is not None

    seuils = copier_seuils_defaut()
    analyse = analyser_ville(etat, "Mohammedia", seuils)
    assert analyse["ville"] == "Mohammedia"
    assert analyse["evaluation"]["statut"] == "OK"
    assert len(analyse["manquants"]) == 2
    assert len(analyse["conversions"]) > 0
    assert analyse["nb_alertes_elevees"] + analyse["nb_alertes_moderees"] == len(
        analyse["toutes_alertes"]
    )

    synthese = construire_synthese_villes(etat, seuils)
    assert len(synthese) == 3
    noms = {s["ville"] for s in synthese}
    assert noms == {"Casablanca", "Marrakech", "Mohammedia"}


def test_ts3_categorisation_et_filtrage_rejets_alertes():
    """T-S3 : Catégorisation / filtrage des rejets et filtrage des alertes."""
    etat, err = charger_et_valider_fichier(FICHIER_ANOMALIES_CSV)
    assert err is None
    rejets = etat["rejets"]

    cats = categoriser_rejets(rejets)
    assert cats.get("Unité inconnue") == 4
    assert cats.get("Doublon") == 1
    assert cats.get("Date invalide") == 2

    filtres_deg = filtrer_rejets(rejets, mot_cle="degX", categorie="Unité inconnue")
    assert len(filtres_deg) == 1
    assert filtres_deg[0]["categorie"] == "Unité inconnue"

    a_obs = [{"niveau": "ÉLEVÉE", "type_alerte": "Chaleur forte"}]
    a_prev = [{"niveau": "MODÉRÉE", "type_alerte": "Chaleur forte (prévue)"}]
    assert len(filtrer_alertes(a_obs, a_prev, "Toutes")) == 2
    assert len(filtrer_alertes(a_obs, a_prev, "ÉLEVÉE uniquement")) == 1
    assert len(filtrer_alertes(a_obs, a_prev, "Prévisions J+1")) == 1


def test_ts4_verification_manuelle_en_direct():
    """T-S4 : Concordance exacte en direct (0.0000 °C) sur Mohammedia 7 jours."""
    verif = verifier_concordance_manuelle(FICHIER_DEMO_CSV)
    assert verif["ok"] is True
    assert verif["concordance_totale"] is True
    assert verif["ecart_max"] == 0.0
    assert verif["mae_persistance"] == pytest.approx(11 / 7)
    assert verif["mae_mm3"] == pytest.approx(4 / 3)


def test_ts5_csv_normalise_et_archive_zip():
    """T-S5 : Export CSV normalisé UTF-8 et archive ZIP multi-villes complète."""
    import io
    import zipfile

    etat, err = charger_et_valider_fichier(FICHIER_DEMO_CSV)
    assert err is None
    obs_moh = etat["observations_par_ville"]["Mohammedia"]

    csv_bytes = construire_csv_donnees_normalisees(obs_moh)
    texte_csv = csv_bytes.decode("utf-8")
    assert "temperature_c,vent_kmh,precipitation_mm,humidite_pct" in texte_csv
    assert "Mohammedia,2026-12-30" in texte_csv

    zip_bytes = construire_archive_zip_villes(
        etat, ["Mohammedia", "Casablanca"], copier_seuils_defaut()
    )
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        noms = set(zf.namelist())
    assert "mohammedia/bulletin_mohammedia.json" in noms
    assert "mohammedia/donnees_normalisees_mohammedia.csv" in noms
    assert "casablanca/bulletin_casablanca.md" in noms
    assert "journal_rejets.csv" in noms


def test_ts6_retro_compatibilite_web_ui():
    """T-S6 : La façade web_ui.py expose bien les symboles attendus."""
    import web_ui

    assert callable(web_ui.construire_html_hero)
    assert callable(web_ui.construire_synthese_villes)
    assert callable(web_ui.construire_archive_zip_villes)
    assert callable(web_ui.creer_graphique_temperatures_altair)
    assert "hero-card" in web_ui.CSS_APPLICATION
