"""Cas que l’on peut rejouer soi-même dans l’application."""

from email import policy
from email.parser import BytesParser
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from atlas_meteo.export import exporter_bulletin_ville
from atlas_meteo.forecasting import evaluer_modele_7_jours, rejouer_journee
from atlas_meteo.lecture import conclusion, resume_prevision
from atlas_meteo.services import charger_et_valider_octets
from atlas_meteo.ui.components import construire_html_previsions_lendemain
from atlas_meteo.ui.paysage import paysage


def releve(jour, temp):
    return {"ville": "Agadir", "date": f"2024-02-{jour:02}", "temperature_c": temp}


def test_calendrier_bissextile():
    lignes = [releve(26, 21), releve(27, None), releve(29, 20)]
    r = rejouer_journee(lignes, "2024-03-01")
    assert r["jours"] == [
        {"date": "2024-02-27", "present": True, "valeur": None},
        {"date": "2024-02-28", "present": False, "valeur": None},
        {"date": "2024-02-29", "present": True, "valeur": 20},
    ]
    assert r["moyenne_mobile"]["valeur"] == 20
    assert "Une seule température" in resume_prevision(r)


def test_relecture_sans_fuite():
    obs = [releve(25, 11), releve(26, 13), releve(27, 15), releve(28, 16), releve(29, 45)]
    r = rejouer_journee(obs, "2024-02-28")
    assert r["erreur_p"] == 1 and r["erreur_m"] == 3
    obs[3]["temperature_c"] = 10
    obs[4]["temperature_c"] = -12
    apres = rejouer_journee(obs, "2024-02-28")
    assert apres["erreur_p"] == 5
    for cle in ("persistance", "moyenne_mobile", "jours"):
        assert r[cle] == apres[cle]


def test_relecture_meme_moteur():
    obs = [releve(1, 18), releve(3, 10), releve(4, None), releve(6, 12), releve(7, 16)]
    for ligne in evaluer_modele_7_jours(obs)["lignes_evaluation"]:
        r = rejouer_journee(obs, ligne["date"])
        assert r["erreur_m"] == ligne["ae_moyenne_mobile"]
        assert r["erreur_p"] == ligne["ae_persistance"]
        assert r["moyenne_mobile"]["dates_utilisees"] == ligne["mm_dates_utilisees"]


def test_relecture_sources_et_reference():
    obs = [releve(1, 17), dict(releve(2, 11), source="api_meteo"), releve(3, 44)]
    r = rejouer_journee(obs, "2024-02-03", date_reference="2024-02-02")
    assert r["mesure"] is None and r["erreur_m"] is None
    assert r["persistance"]["valeur"] == 17 and r["persistance"]["veille_manquante"]


def test_lecture_lacunes():
    r = rejouer_journee([releve(1, 16)], "2024-02-08")
    assert "1er février" in resume_prevision(r)
    assert "Aucune mesure" in resume_prevision(r)
    assert "Estimation non calculable" in construire_html_previsions_lendemain(r)
    assert "Aucune journée" in conclusion(evaluer_modele_7_jours([releve(1, 16)]))
    vide = rejouer_journee([], "2024-02-08")
    assert "première température" in resume_prevision(vide)


def test_lecture_egalite():
    e = evaluer_modele_7_jours([releve(5, 20), releve(6, 20)])
    assert "même erreur" in conclusion(e)
    assert "coïncide" in resume_prevision(e["prevision_lendemain"])


def test_csv_francais():
    brut = "ville;date;temperature;unite_temperature;vent;unite_vent\r\nAgadir;2024-02-29;71,6;°F;2,5;m/s\r\n"
    e, err = charger_et_valider_octets("essai.csv", brut.encode("utf-8-sig"))
    assert not err and e["resume"]["total_valides"] == 1
    o = e["observations_par_ville"]["Agadir"][0]
    assert o["temperature_c"] == pytest.approx(22) and o["vent_kmh"] == 9
    assert e["originales"][0]["temperature"] == "71,6"


def test_csv_virgule_ambigue():
    brut = b'ville,date,temperature,unite_temperature\nFes,2024-02-08,"23,2",C\nFes,2024-02-09,23,2,C\nFes,2024-02-10,"1.2,0",C\n'
    e, err = charger_et_valider_octets("t.csv", brut)
    assert not err and e["resume"]["total_valides"] == 1
    assert e["observations_par_ville"]["Fes"][0]["temperature_c"] == 23.2
    assert [l["numero_ligne"] for l in e["rejets"]] == [3, 4]


def test_illustrations_embarquees():
    images = {paysage(v) for v in ["Mohammedia", "Casablanca", "Marrakech"]}
    assert len(images) == 3 and all(i.startswith("data:image/webp;base64,") for i in images)
    assert not paysage("Agadir") and not paysage("../mohammedia")


def test_courriel_personnalise(tmp_path):
    e = evaluer_modele_7_jours([releve(5, 12), releve(6, 14)])
    e["fictive"] = True
    f = exporter_bulletin_ville(
        "Agadir",
        e,
        [],
        [],
        [],
        [],
        dossier_sortie=tmp_path,
        options={"auteur": "Salma", "note": "Relevés du groupe A."},
    )
    message = BytesParser(policy=policy.default).parsebytes(Path(f["eml"]).read_bytes())
    corps = message.get_body().get_content()
    assert "fictifs" in corps and "14,00 °C" in corps and "13,00 °C" in corps
    assert "Relevés du groupe A." in corps and corps.strip().endswith("Salma")
    assert "PDF joint" in corps and "Err. MM" not in corps
    assert message["X-Unsent"] == "1" and not message["To"]


def test_navigation_et_memoire():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=40
    ).run()
    next(b for b in app.button if b.label == "Voir le calcul").click().run()
    assert app.session_state["page"] == 2
    import datetime

    app.date_input[0].set_value(datetime.date(2026, 12, 29)).run()
    app.toggle[0].set_value(True).run()
    assert not app.exception and app.toggle[0].value
    app.button(key="nav5").click().run()
    app.text_input(key="champ_auteur").set_value("Salma").run()
    app.button(key="nav0").click().run()
    next(b for b in app.button if b.label == "Préparer le bulletin").click().run()
    assert not app.exception and app.text_input(key="champ_auteur").value == "Salma"
