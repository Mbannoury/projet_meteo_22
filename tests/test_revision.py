"""Contrôles indépendants pour la navigation, le moteur et les livrables."""

import io
import zipfile
from datetime import date, timedelta
from pathlib import Path
from random import Random

from streamlit.testing.v1 import AppTest

from atlas_meteo import app, services
from atlas_meteo.alerts import copier_seuils_defaut
from atlas_meteo.config import FICHIER_DEMO_CSV
from atlas_meteo.forecasting import (
    evaluer_modele_7_jours,
    prevoir_moyenne_mobile,
    prevoir_persistance,
)
from atlas_meteo.cli import executer_demo_complete
from atlas_meteo.services import charger_et_valider_octets
from atlas_meteo.ui import charts


def test_parcours_irregulier():
    """L’évaluation en une passe doit retrouver chaque prévision faite isolément."""
    alea = Random(22)
    origine = date(2023, 12, 20)
    for n in (1, 3, 5):
        serie = [
            {
                "date": (origine + timedelta(days=i)).isoformat(),
                "ville": "Fès",
                "temperature_c": alea.uniform(-12, 40) if alea.random() > 0.22 else None,
            }
            for i in range(120)
            if alea.random() > 0.23
        ]
        alea.shuffle(serie)
        r = evaluer_modele_7_jours(serie, fenetre=n)
        for l in r["serie_complete"]:
            assert l["persistance"] == prevoir_persistance(serie, l["date"])["valeur"]
            assert (
                l["moyenne_mobile"] == prevoir_moyenne_mobile(serie, l["date"], fenetre=n)["valeur"]
            )
        p = r["prevision_lendemain"]
        assert p["moyenne_mobile"] == prevoir_moyenne_mobile(serie, p["date_cible"], fenetre=n)


def test_unite_redondante():
    csv = "ville,date,temperature_c,unite_temperature\nTaza,2024-01-01,25,F\nTaza,2024-01-02,25,C\n"
    etat, erreur = charger_et_valider_octets("mixte.csv", csv.encode())
    assert not erreur
    assert etat["resume"]["total_rejetees"] == 1
    assert "incompatible" in etat["rejets"][0]["motif"]
    assert etat["observations_par_ville"]["Taza"][0]["temperature_c"] == 25


def test_double_colonne():
    csv = b"ville,date,vent,unite_vent,vent_kmh\nOujda,2024-01-01,3,m/s,41\n"
    etat, _ = charger_et_valider_octets("m.csv", csv)
    assert not etat["observations_par_ville"]
    assert etat["rejets"][0]["ligne_brute"]["vent_kmh"] == "41"


def test_archive_reproduit_fichiers(tmp_path, monkeypatch):
    appels = []
    generer = services.generer_tous_graphiques

    def compter(*args, **kwargs):
        appels.append(args[0])
        return generer(*args, **kwargs)

    monkeypatch.setattr(services, "generer_tous_graphiques", compter)
    assert executer_demo_complete(
        FICHIER_DEMO_CSV, dossier_sortie=tmp_path, ville_cible="Mohammedia", creer_zip=True
    )
    assert appels == ["Mohammedia"]
    with zipfile.ZipFile(tmp_path / "exports_mohammedia.zip") as z:
        assert len(z.namelist()) == 13
        for nom in z.namelist():
            assert z.read(nom) == (tmp_path / nom).read_bytes()


def test_zip_villes_homonymes(monkeypatch):
    brut = "ville,date,temperature_c\nFès,2024-01-01,21\nFes,2024-01-01,17\n"
    etat, _ = charger_et_valider_octets("deux.csv", brut.encode())
    monkeypatch.setattr(services, "matplotlib_disponible", lambda: False)
    seuils = copier_seuils_defaut()
    pack = services.preparer_pack_exports_ville(etat, "Fès", seuils)
    archive = services.construire_archive_zip_villes(
        etat, ["Fès", "Fes"], seuils, editions_existantes={"Fès": pack}
    )
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert z.namelist().count("journal_rejets.csv") == 1
        assert z.read("fes/bulletin_fes.pdf") == pack["fichiers"]["pdf"]["bytes"]
        assert z.read("fes/bulletin_fes.csv") != z.read("fes_2/bulletin_fes.csv")


class Session(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__


def test_memoire_session():
    etat, _ = services.charger_et_valider_fichier(FICHIER_DEMO_CSV)

    def session():
        return Session(etat=etat, api={}, seuils=copier_seuils_defaut(), version=1)

    s = session()
    a = app.analyse_session(s, "Mohammedia")
    assert app.analyse_session(s, "Mohammedia") is a
    assert app.analyse_session(session(), "Mohammedia") is not a
    s.seuils["temp_max"] = 24
    different = app.analyse_session(s, "Mohammedia")
    assert different is not a and different["alertes_prev"]
    s.version += 1
    assert app.analyse_session(s, "Mohammedia") is not different
    assert app.analyse_session(s, "Marrakech")["ville"] == "Marrakech"


def test_grande_serie_graphique():
    origine = date(2010, 1, 1)
    serie = [
        {
            "date": (origine + timedelta(days=i)).isoformat(),
            "observe": float(i % 20),
            "persistance": 15.0,
        }
        for i in range(5100)
    ]
    spec = charts.creer_graphique_temperatures_altair(serie).to_dict()
    assert spec["layer"]
    assert charts.indicateur(serie, "vent_kmh", "Vent", "km/h", 40) is None


def test_calendrier_et_villes():
    fenetre = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=40
    ).run()
    fenetre.button(key="ouvrir_Casablanca").click().run()
    assert fenetre.selectbox[0].value == "Casablanca"
    fenetre.button(key="nav2").click().run()
    assert fenetre.button(key="avance").disabled
    fenetre.button(key="recul").click().run()
    assert fenetre.date_input[0].value == date(2026, 12, 30)
    fenetre.button(key="avance").click().run()
    assert fenetre.date_input[0].value == date(2026, 12, 31)
    assert not fenetre.exception
