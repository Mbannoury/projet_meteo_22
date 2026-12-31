"""
Module de configuration centralisée — Projet #22 ENSET Mohammedia.

Contient les chemins de fichiers, les unités cibles et conversions supportées,
les bornes physiques de validation, les seuils d'alertes configurables, les
paramètres de prévision ainsi que les libellés officiels des sources de données.
"""

import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Chemins de l'application (résolus relativement à ce fichier)
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
EXPORTS_DIR = BASE_DIR / "exports"

FICHIER_DEMO_CSV = DATA_DIR / "meteo_demo.csv"
FICHIER_DEMO_JSON = DATA_DIR / "meteo_demo.json"
FICHIER_ANOMALIES_CSV = DATA_DIR / "meteo_anomalies.csv"

# ---------------------------------------------------------------------------
# Libellés explicites (distinction stricte local vs service externe)
# ---------------------------------------------------------------------------
SOURCE_OBSERVATION_LOCALE = "observation_locale"
SOURCE_API_METEO = "api_meteo"
SOURCES_AUTORISEES = {SOURCE_OBSERVATION_LOCALE, SOURCE_API_METEO}

LABEL_OBSERVATION_LOCALE = "Observation locale"
LABEL_PREVISION_API = "Prévision externe — Open-Meteo"
LABEL_PERSISTANCE = "Estimation locale — Persistance"
LABEL_MOYENNE_MOBILE = "Estimation locale — Moyenne mobile 3j"

# ---------------------------------------------------------------------------
# Colonnes attendues dans les fichiers CSV / JSON
# ---------------------------------------------------------------------------
COLONNES_OBLIGATOIRES = ["ville", "date"]

# ---------------------------------------------------------------------------
# Unités canoniques et correspondances explicites (aucune conversion devinée)
# ---------------------------------------------------------------------------
UNITES_CIBLES = {
    "temperature": "°C",
    "vent": "km/h",
    "precipitation": "mm",
    "humidite": "%",
}

# Les clés sont comparées après suppression des espaces et passage en minuscules.
UNITES_TEMPERATURE_ALIAS = {
    "°c": "C",
    "c": "C",
    "degc": "C",
    "°f": "F",
    "f": "F",
    "degf": "F",
    "k": "K",
}

UNITES_VENT_ALIAS = {
    "km/h": "km/h",
    "kmh": "km/h",
    "m/s": "m/s",
    "ms": "m/s",
    "mph": "mph",
}

UNITES_PRECIPITATION_ALIAS = {
    "mm": "mm",
    "cm": "cm",
    "in": "in",
}

UNITES_HUMIDITE_ALIAS = {
    "%": "%",
    "pct": "%",
}

# Facteurs linéaires pour les grandeurs purement multiplicatives
FACTEURS_VENT_VERS_KMH = {
    "km/h": 1.0,
    "m/s": 3.6,
    "mph": 1.609344,
}

FACTEURS_PRECIPITATION_VERS_MM = {
    "mm": 1.0,
    "cm": 10.0,
    "in": 25.4,
}

# ---------------------------------------------------------------------------
# Bornes physiques réalistes (après conversion vers l'unité canonique)
# ---------------------------------------------------------------------------
BORNES_PHYSIQUES = {
    "temperature": (-90.0, 60.0),  # °C
    "vent": (0.0, 450.0),  # km/h
    "precipitation": (0.0, 2000.0),  # mm
    "humidite": (0.0, 100.0),  # %
}

# ---------------------------------------------------------------------------
# Valeurs représentant une donnée manquante (jamais remplacées par 0)
# ---------------------------------------------------------------------------
MARQUEURS_MANQUANTS = {"", "na", "n/a", "null", "none", "-"}

# ---------------------------------------------------------------------------
# Seuils d'alertes météorologiques par défaut (modifiables à l'exécution)
# ---------------------------------------------------------------------------
SEUILS_ALERTES_DEFAUT = {
    "temp_max": 35.0,  # Alerte chaleur forte si température > 35 °C
    "temp_min": 8.0,  # Alerte froid si température < 8 °C
    "vent_max": 40.0,  # Alerte vent fort si vent > 40 km/h
    "precipitation_max": 20.0,  # Alerte pluie abondante si précipitation > 20 mm
}

# ---------------------------------------------------------------------------
# Paramètres de prévision et d'évaluation temporelle
# ---------------------------------------------------------------------------
FENETRE_MOYENNE_MOBILE = 3
NB_JOURS_EVALUATION = 7

# ---------------------------------------------------------------------------
# Extension optionnelle Open-Meteo (sans clé API, repli hors-ligne automatique)
# ---------------------------------------------------------------------------
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_TIMEOUT_SECONDES = 5

COORDONNEES_VILLES = {
    "Mohammedia": {"latitude": 33.6861, "longitude": -7.3829},
    "Casablanca": {"latitude": 33.5731, "longitude": -7.5898},
    "Marrakech": {"latitude": 31.6295, "longitude": -7.9811},
}

# ---------------------------------------------------------------------------
# Paramètres d'exportation et d'e-mail (brouillon local)
# ---------------------------------------------------------------------------


def nettoyer_nom_fichier(texte):
    """Transforme un nom de ville en identifiant de fichier sûr (sans dépendance externe)."""
    propre = str(texte).strip().lower()
    remplacements = {
        "é": "e",
        "è": "e",
        "ê": "e",
        "ë": "e",
        "à": "a",
        "â": "a",
        "î": "i",
        "ï": "i",
        "ô": "o",
        "ù": "u",
        "û": "u",
        "ç": "c",
    }
    for ancien, nouveau in remplacements.items():
        propre = propre.replace(ancien, nouveau)
    propre = re.sub(r"[^a-z0-9]+", "_", propre).strip("_")
    return propre[:72] or "ville"


def aujourd_hui():
    """Même jour civil que les prévisions Open-Meteo des villes marocaines."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    return datetime.now(ZoneInfo("Africa/Casablanca")).date().isoformat()


def reference(valeur=None):
    """Une simulation passée est possible, une référence future est plafonnée."""
    from datetime import date

    jour = aujourd_hui()
    return min(jour, date.fromisoformat(str(valeur)).isoformat()) if valeur else jour
