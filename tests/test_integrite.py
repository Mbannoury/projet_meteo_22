"""Régressions du projet 22. Aucun accès réseau requis."""

import csv
import json
import zipfile
from datetime import date, timedelta
from email import policy
from email.parser import BytesParser
from io import BytesIO, StringIO

import pytest
import requests

from atlas_meteo.alerts import copier_seuils_defaut, valider_seuils
from atlas_meteo.config import FICHIER_DEMO_CSV, FICHIER_DEMO_JSON, aujourd_hui
from atlas_meteo.export import construire_csv_donnees_normalisees
from atlas_meteo.forecasting import (
    evaluer_modele_7_jours,
    prevoir_moyenne_mobile,
    prevoir_persistance,
)
from atlas_meteo.io_loader import CHAMPS_API
from atlas_meteo.services import (
    analyser_ville,
    charger_et_valider_fichier,
    charger_et_valider_octets,
    preparer_pack_exports_ville,
    recuperer_previsions_api_ville,
)
from atlas_meteo.validation import valider_et_normaliser_donnees


def obs(jour, temperature, ville="Rabat"):
    return {"ville": ville, "date": f"2024-03-{jour:02}", "temperature_c": temperature}


def test_calendrier():
    serie = [obs(1, 55), obs(6, 12), obs(8, 24)]
    m = prevoir_moyenne_mobile(serie, "2024-03-10")
    assert (m["valeur"], m["n_valides"], m["n_manquants"], m["statut"]) == (24, 1, 2, "Partielle")
    p = prevoir_persistance(serie, "2024-03-10")
    assert p["veille_manquante"] and p["date_reference"] == "2024-03-08"
    assert prevoir_moyenne_mobile(serie, "2024-03-12")["valeur"] is None


def test_jours_communs():
    r = evaluer_modele_7_jours([obs(1, 2), obs(7, 10), obs(8, 12)])
    assert [l["date"] for l in r["lignes_evaluation"]] == [obs(j, 0)["date"] for j in range(2, 9)]
    assert r["lignes_evaluation"][0]["motif"] == "Date absente"
    assert r["lignes_evaluation"][-2]["ae_persistance"] == 8
    assert not r["lignes_evaluation"][-2]["commune"]
    assert r["nb_jours_evalues"] == 1
    assert r["mae_moyenne_mobile"] == r["mae_persistance"] == {"mae": 2, "n": 1, "message": "OK"}
    assert "Égalité" in r["meilleure_methode"]


def test_pas_de_paire_commune():
    r = evaluer_modele_7_jours([obs(1, 12), obs(9, 27)])
    assert r["mae_persistance"]["mae"] is None and r["mae_moyenne_mobile"]["n"] == 0
    assert "Non calculable" in r["meilleure_methode"]


def test_reference_et_futur():
    serie = [obs(1, 4), obs(2, 6), obs(3, 40), obs(4, 50)]
    cible = "2024-03-05"
    ref = "2024-03-02"
    avant = evaluer_modele_7_jours(serie, date_reference=ref)
    serie[2]["temperature_c"] = -40
    serie[3]["temperature_c"] = -80
    assert avant == evaluer_modele_7_jours(serie, date_reference=ref)
    assert prevoir_moyenne_mobile(serie, cible, date_reference=ref)["valeur"] == 6
    assert prevoir_persistance(serie, cible, ref)["valeur"] == 6
    brute = {"ville": "A", "date": "2024-03-03", "temperature": "12", "unite_temperature": "C"}
    future = (date.fromisoformat(aujourd_hui()) + timedelta(days=1)).isoformat()
    for ligne, limite in [(brute, ref), (dict(brute, date=future), None)]:
        rej = valider_et_normaliser_donnees([ligne], limite)["rejets"]
        assert "future" in rej[0]["motif"]


def test_villes_et_sources():
    serie = [obs(1, 12), obs(2, 13, "Fès"), dict(obs(2, 55), source="api_meteo")]
    with pytest.raises(ValueError):
        prevoir_persistance(serie, "2024-03-03")
    assert prevoir_moyenne_mobile(serie, "2024-03-03", ville="Rabat")["valeur"] == 12
    r = evaluer_modele_7_jours(
        [dict(obs(1, 16), prevision_api_temp_c=14), obs(2, None)],
        previsions_api=[dict(obs(2, 43), source="api_meteo")],
    )
    assert r["serie_complete"][-1]["observe"] is None
    assert r["mae_api"]["mae"] is None and not r["source_api_presente"]


def test_non_finis_et_unites():
    base = {"ville": "Test", "date": "2024-03-01", "unite_temperature": "°C"}
    lignes = [dict(base, temperature=t) for t in ["nan", "-inf", "1e999", "froid", True]]
    lignes += [dict(base, temperature="", unite_temperature="°X")]
    r = valider_et_normaliser_donnees(lignes)
    assert len(r["rejets"]) == 6 and "inconnue" in r["rejets"][-1]["motif"]
    assert not r["observations_par_ville"]


def test_structure():
    for nom, contenu in [
        ("x.csv", b'ville,date,temperature\n"Paris,2024-02-01,20'),
        ("x.csv", b"ville,temperature\nA,1"),
        ("x.json", b'[{"date":"2024-02-01"}]'),
        ("x.csv", b"ville,date,date\nA,B,C"),
        ("x.csv", b"\xff"),
        ("x.txt", b"A"),
        ("x.json", b'{"observations":"a"}'),
        ("x.json", b'[{"ville":"A","ville":"B"}]'),
    ]:
        etat, err = charger_et_valider_octets(nom, contenu)
        assert etat is None and err
    csv_test = b"ville,date,temperature,unite_temperature\n\nA,2024-01-01,5\nA,2024-01-02,6,C,x\n"
    etat, err = charger_et_valider_octets("x.csv", csv_test)
    assert not err and [r["numero_ligne"] for r in etat["rejets"]] == [3, 4]


def test_seuils():
    for valeurs in [
        {"temp_max": 8},
        {"temp_min": 42},
        {"vent_max": -1},
        {"precipitation_max": -5},
        {"temp_max": float("nan")},
    ]:
        with pytest.raises(ValueError):
            valider_seuils(dict(copier_seuils_defaut(), **valeurs))


def test_api_indisponible(monkeypatch):
    for erreur in (requests.Timeout(), requests.ConnectionError(), requests.HTTPError()):

        def indisponible(*args, erreur=erreur, **kwargs):
            assert kwargs["timeout"] > 0
            raise erreur

        monkeypatch.setattr(requests, "get", indisponible)
        res = recuperer_previsions_api_ville("Marrakech")
        assert not res["ok"] and not res["previsions"] and "local" in res["erreur"]


def test_reponse_api(monkeypatch):
    # Réponses de test uniquement, aucun appel réseau.
    class Reponse:
        def raise_for_status(self):
            pass

        def json(self):
            return charge

    monkeypatch.setattr(requests, "get", lambda *args, **kw: Reponse())
    for charge in [None, {}, {"daily": []}, {"daily": {}, "daily_units": {}}]:
        assert not recuperer_previsions_api_ville("Casablanca", 1)["ok"]
    charge = {
        "daily": {"time": [aujourd_hui()], **{k: [18] for k in CHAMPS_API}},
        "daily_units": {k: u for k, (_, u) in CHAMPS_API.items()},
    }
    res = recuperer_previsions_api_ville("Casablanca", 1)
    assert res["ok"] and res["previsions"][0]["recupere_le"]
    for v in [[], [None], [True], [float("inf")], [120]]:
        charge["daily"]["temperature_2m_mean"] = v
        assert not recuperer_previsions_api_ville("Casablanca", 1)["ok"]
    charge["daily"]["temperature_2m_mean"] = [14]
    charge["daily_units"]["temperature_2m_mean"] = "°F"
    assert not recuperer_previsions_api_ville("Casablanca", 1)["ok"]


def test_relecture():
    avant = FICHIER_DEMO_CSV.read_bytes()
    etat, _ = charger_et_valider_fichier(FICHIER_DEMO_CSV)
    autre, _ = charger_et_valider_fichier(FICHIER_DEMO_JSON)
    assert etat["fictive"] and etat["resume"]["lignes_incompletes"] == 6
    for ville, observations in etat["observations_par_ville"].items():
        csv_norm = construire_csv_donnees_normalisees(observations)
        relu, err = charger_et_valider_octets("n.csv", csv_norm)
        assert not err and relu["fictive"]
        for liste in (
            relu["observations_par_ville"][ville],
            autre["observations_par_ville"][ville],
        ):
            for champ in ("temperature_c", "vent_kmh", "precipitation_mm", "humidite_pct"):
                assert [o[champ] for o in observations] == [o[champ] for o in liste]
    assert FICHIER_DEMO_CSV.read_bytes() == avant


def test_pack_hors_ligne(monkeypatch):
    def interdit(*args, **kw):
        pytest.fail("Appel réseau inattendu")

    monkeypatch.setattr(requests, "get", interdit)
    etat, _ = charger_et_valider_fichier(FICHIER_DEMO_CSV)
    a = analyser_ville(etat, "Mohammedia", copier_seuils_defaut())
    assert a["evaluation"]["prevision_lendemain"]["moyenne_mobile"]["valeur"] == 70 / 3
    pack = preparer_pack_exports_ville(
        etat,
        "Mohammedia",
        copier_seuils_defaut(),
        options={"auteur": "Essai", "titre": "Bulletin test", "destinataire": "test@example.org"},
    )
    with zipfile.ZipFile(BytesIO(pack["zip"])) as z:
        assert z.testzip() is None
        assert all(z.read(n).startswith(b"\x89PNG") for n in z.namelist() if n.endswith(".png"))
        assert len(pack["pngs"]) == 3
        pdf = z.read("bulletin_mohammedia.pdf")
        assert pdf.startswith(b"%PDF")
        msg = BytesParser(policy=policy.default).parsebytes(z.read("email_bulletin_mohammedia.eml"))
        assert (
            msg["To"] == "test@example.org"
            and next(msg.iter_attachments()).get_payload(decode=True) == pdf
        )
        d = json.loads(z.read("bulletin_mohammedia.json"))
        assert (
            d["titre"] == "Bulletin test"
            and d["origine"] == "Observations fictives"
            and not d["externes"]
        )
        assert d["mae"]["moyenne_mobile_3j"]["mae"] == pytest.approx(4 / 3)
        lignes = list(csv.DictReader(StringIO(z.read("bulletin_mohammedia.csv").decode())))
        assert len(lignes) == 8 and float(lignes[-1]["moyenne_mobile_c"]) == 70 / 3


def test_precision_et_ligne_brute():
    brut = b"ville,date,temperature,unite_temperature\nRabat,2024-01-01,71.6,F\n"
    etat, err = charger_et_valider_octets("f.csv", brut)
    assert not err
    assert etat["originales"][0]["temperature"] == "71.6"
    assert etat["observations_par_ville"]["Rabat"][0]["temperature_c"] == 22.0
    seuils = dict(copier_seuils_defaut(), temp_min=22.0)
    assert analyser_ville(etat, "Rabat", seuils)["toutes_alertes"] == []
