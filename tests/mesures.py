"""Mesure locale hors réseau. Entrée construite avant chaque série de mesures."""

import contextlib
import io
import statistics
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from atlas_meteo.alerts import copier_seuils_defaut
from atlas_meteo.config import FICHIER_DEMO_CSV
from atlas_meteo.forecasting import evaluer_modele_7_jours
from atlas_meteo.cli import executer_demo_complete
from atlas_meteo.services import analyser_ville, charger_et_valider_octets

origine = date(1996, 1, 1)
donnees = "ville,date,temperature_c,vent_kmh,precipitation_mm,humidite_pct\n" + "".join(
    f"Agadir,{origine + timedelta(days=i)},{i % 22 + 10},12,0,62\n" for i in range(10000)
)
brut = donnees.encode()


def charger():
    return charger_et_valider_octets("lot.csv", brut)[0]


etat = charger()
obs = etat["observations_par_ville"]["Agadir"]
seuils = copier_seuils_defaut()


def mesurer(n, fn):
    fn()
    mesures = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        mesures.append((time.perf_counter() - t) * 1000)
    return [round(statistics.median(mesures), 2), [round(m, 2) for m in mesures]]


res = {}
for cle, fn in {
    "import": charger,
    "moteur": lambda: evaluer_modele_7_jours(obs),
    "analyse": lambda: analyser_ville(etat, "Agadir", seuils),
}.items():
    res[cle] = mesurer(7, fn)
    print(cle, res[cle], flush=True)
with TemporaryDirectory() as dossier:

    def pack():
        with contextlib.redirect_stdout(io.StringIO()):
            assert executer_demo_complete(
                FICHIER_DEMO_CSV, ville_cible="Mohammedia", creer_zip=True, dossier_sortie=dossier
            )

    res["export"] = mesurer(3, pack)
    print("export", res["export"])
