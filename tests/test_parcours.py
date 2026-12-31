"""Parcours des six sections Streamlit et des menus du terminal."""

from pathlib import Path

import requests
from streamlit.testing.v1 import AppTest

from atlas_meteo.alerts import copier_seuils_defaut
from atlas_meteo.config import FICHIER_ANOMALIES_CSV
from atlas_meteo.cli import _modifier_seuils, executer_demo_complete


def test_six_sections_sans_reseau(monkeypatch):
    appels = []

    def indisponible(*args, **kwargs):
        appels.append(args[0])
        raise requests.ConnectionError("Mode avion")

    monkeypatch.setattr(requests, "get", indisponible)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=40)
    app.run()
    assert not app.exception
    for i in (1, 2, 3, 4, 5, 0):
        app.button(key=f"nav{i}").click().run()
        assert not app.exception and app.session_state["page"] == i
    assert appels == []
    app.button(key="nav2").click().run()
    next(b for b in app.button if "Open-Meteo" in b.label).click().run()
    assert len(appels) == 1 and "Mode local" in app.warning[0].value
    app.button(key="nav5").click().run()
    next(b for b in app.button if "Générer" in b.label).click().run()
    assert not app.exception and app.session_state["pack"]["zip"][:2] == b"PK"
    assert len(appels) == 1


def test_terminal_seuils(monkeypatch):
    actifs = copier_seuils_defaut()
    saisie = iter(["5", "8", "28", "25"])
    monkeypatch.setattr("builtins.input", lambda _: next(saisie))
    _modifier_seuils(actifs)
    assert actifs == copier_seuils_defaut()
    saisie = iter(["30", "6", "28", "25"])
    _modifier_seuils(actifs)
    assert actifs == {"temp_max": 30, "temp_min": 6, "vent_max": 28, "precipitation_max": 25}


def test_terminal_anomalies(tmp_path):
    assert executer_demo_complete(FICHIER_ANOMALIES_CSV, dossier_sortie=tmp_path)
    assert len((tmp_path / "journal_rejets.csv").read_text(encoding="utf-8").splitlines()) == 14
    assert "Estimation non calculable" in (tmp_path / "bulletin_mohammedia.txt").read_text(
        encoding="utf-8"
    )
    assert not executer_demo_complete(
        FICHIER_ANOMALIES_CSV, dossier_sortie=tmp_path, ville_cible="Agadir"
    )
