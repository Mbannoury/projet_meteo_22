"""
Module de chargement des données locales (CSV / JSON) et d'extension API optionnelle.

Le fonctionnement principal est 100 % hors-ligne. La récupération en direct
via Open-Meteo (sans clé API) est strictement optionnelle et prévoit un repli
propre vers les fichiers locaux en cas d'erreur réseau ou d'absence de `requests`.
"""

import csv
import json
from pathlib import Path

from config import (
    COORDONNEES_VILLES,
    OPEN_METEO_TIMEOUT_SECONDES,
    OPEN_METEO_URL,
    SOURCE_API_METEO,
)


def _resultat_erreur(chemin_str, format_fichier, message_erreur):
    """Construit une réponse d'erreur uniforme sans provoquer de plantage."""
    return {
        "ok": False,
        "lignes": [],
        "erreur": message_erreur,
        "format_fichier": format_fichier,
        "chemin": chemin_str,
    }


def charger_donnees_csv(chemin_fichier):
    """
    Lit un fichier CSV local encodé en UTF-8 et conserve le numéro de ligne réel.

    Les valeurs sont retournées brutes (chaînes) pour que `validation.py`
    puisse journaliser précisément toute anomalie ou unité inconnue.
    """
    chemin = Path(chemin_fichier)
    if not chemin.exists():
        return _resultat_erreur(
            str(chemin), "CSV", f"Fichier introuvable : {chemin}"
        )
    if not chemin.is_file():
        return _resultat_erreur(
            str(chemin), "CSV", f"Le chemin indiqué n'est pas un fichier : {chemin}"
        )

    try:
        contenu = chemin.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return _resultat_erreur(
            str(chemin),
            "CSV",
            "Erreur d'encodage : le fichier CSV doit être encodé en UTF-8.",
        )
    except OSError as exc:
        return _resultat_erreur(
            str(chemin), "CSV", f"Impossible de lire le fichier CSV : {exc}"
        )

    if not contenu.strip():
        return _resultat_erreur(
            str(chemin), "CSV", "Le fichier CSV est vide (aucune donnée)."
        )

    lignes = []
    try:
        lecteur = csv.DictReader(contenu.splitlines())
        if lecteur.fieldnames is None or len(lecteur.fieldnames) == 0:
            return _resultat_erreur(
                str(chemin), "CSV", "En-tête CSV manquant ou invalide."
            )

        # L'en-tête occupe la ligne 1 ; les enregistrements commencent à la ligne 2.
        for numero_ligne, ligne in enumerate(lecteur, start=2):
            copie = {"_numero_ligne": numero_ligne}
            for cle, valeur in ligne.items():
                if cle is None:
                    # Colonnes excédentaires non nommées conservées pour traçabilité
                    copie["_colonnes_extra"] = str(valeur)
                else:
                    copie[cle.strip()] = "" if valeur is None else str(valeur).strip()
            lignes.append(copie)
    except csv.Error as exc:
        return _resultat_erreur(
            str(chemin), "CSV", f"Structure CSV invalide : {exc}"
        )

    if len(lignes) == 0:
        return _resultat_erreur(
            str(chemin),
            "CSV",
            "Le fichier CSV contient un en-tête mais aucune ligne de données.",
        )

    return {
        "ok": True,
        "lignes": lignes,
        "erreur": None,
        "format_fichier": "CSV",
        "chemin": str(chemin),
    }


def charger_donnees_json(chemin_fichier):
    """
    Lit un fichier JSON local.

    Formats acceptés :
    - une liste d'objets représentant les relevés météorologiques ;
    - un dictionnaire contenant la clé `"observations"` associée à une liste.
    """
    chemin = Path(chemin_fichier)
    if not chemin.exists():
        return _resultat_erreur(
            str(chemin), "JSON", f"Fichier introuvable : {chemin}"
        )
    if not chemin.is_file():
        return _resultat_erreur(
            str(chemin), "JSON", f"Le chemin indiqué n'est pas un fichier : {chemin}"
        )

    try:
        contenu = chemin.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return _resultat_erreur(
            str(chemin),
            "JSON",
            "Erreur d'encodage : le fichier JSON doit être encodé en UTF-8.",
        )
    except OSError as exc:
        return _resultat_erreur(
            str(chemin), "JSON", f"Impossible de lire le fichier JSON : {exc}"
        )

    if not contenu.strip():
        return _resultat_erreur(
            str(chemin), "JSON", "Le fichier JSON est vide (aucune donnée)."
        )

    try:
        donnees = json.loads(contenu)
    except json.JSONDecodeError as exc:
        return _resultat_erreur(
            str(chemin), "JSON", f"Format JSON invalide : {exc}"
        )

    if isinstance(donnees, list):
        liste_brute = donnees
    elif isinstance(donnees, dict) and isinstance(donnees.get("observations"), list):
        liste_brute = donnees["observations"]
    else:
        return _resultat_erreur(
            str(chemin),
            "JSON",
            "Structure JSON non reconnue : une liste d'objets ou une clé 'observations' est attendue.",
        )

    if len(liste_brute) == 0:
        return _resultat_erreur(
            str(chemin), "JSON", "Le fichier JSON ne contient aucun enregistrement."
        )

    lignes = []
    for index, element in enumerate(liste_brute, start=1):
        if not isinstance(element, dict):
            lignes.append({"_numero_ligne": index, "_ligne_invalide": str(element)})
            continue
        copie = {"_numero_ligne": index}
        for cle, valeur in element.items():
            copie[str(cle).strip()] = "" if valeur is None else str(valeur).strip()
        lignes.append(copie)

    return {
        "ok": True,
        "lignes": lignes,
        "erreur": None,
        "format_fichier": "JSON",
        "chemin": str(chemin),
    }


def charger_donnees_locales(chemin_fichier):
    """Sélectionne automatiquement le lecteur CSV ou JSON selon l'extension."""
    chemin = Path(chemin_fichier)
    extension = chemin.suffix.lower()

    if extension == ".csv":
        return charger_donnees_csv(chemin)
    if extension == ".json":
        return charger_donnees_json(chemin)

    return _resultat_erreur(
        str(chemin),
        extension.upper() or "INCONNU",
        f"Format de fichier non supporté ('{extension}'). Utilisez un fichier .csv ou .json.",
    )


def recuperer_previsions_open_meteo(ville, nb_jours=3, timeout=OPEN_METEO_TIMEOUT_SECONDES):
    """
    Extension optionnelle : interroge l'API publique Open-Meteo (sans clé API).

    Chaque enregistrement retourné est explicitement marqué `source='api_meteo'`
    pour ne jamais être confondu avec les observations locales ou estimations
    algorithmiques. En cas d'échec (hors-ligne, délai dépassé, bibliothèque
    `requests` absente), retourne un échec propre sans bloquer l'application.
    """
    if ville not in COORDONNEES_VILLES:
        return {
            "ok": False,
            "lignes": [],
            "erreur": (
                f"Coordonnées non configurées pour '{ville}'. "
                "Repli sur les données locales."
            ),
            "source": SOURCE_API_METEO,
        }

    try:
        import requests  # Import local : l'application fonctionne sans requests
    except ImportError:
        return {
            "ok": False,
            "lignes": [],
            "erreur": (
                "La bibliothèque optionnelle 'requests' n'est pas installée. "
                "Repli automatique sur les fichiers locaux."
            ),
            "source": SOURCE_API_METEO,
        }

    coords = COORDONNEES_VILLES[ville]
    parametres = {
        "latitude": coords["latitude"],
        "longitude": coords["longitude"],
        "daily": "temperature_2m_mean,wind_speed_10m_max,precipitation_sum,relative_humidity_2m_mean",
        "forecast_days": max(1, min(int(nb_jours), 7)),
        "timezone": "Africa/Casablanca",
    }

    try:
        reponse = requests.get(OPEN_METEO_URL, params=parametres, timeout=timeout)
        reponse.raise_for_status()
        charge = reponse.json()
    except Exception as exc:
        return {
            "ok": False,
            "lignes": [],
            "erreur": (
                f"Connexion Open-Meteo impossible ({exc}). "
                "Repli automatique sur les données locales."
            ),
            "source": SOURCE_API_METEO,
        }

    bloc_jour = charge.get("daily", {})
    dates = bloc_jour.get("time", [])
    temperatures = bloc_jour.get("temperature_2m_mean", [])
    vents = bloc_jour.get("wind_speed_10m_max", [])
    precipitations = bloc_jour.get("precipitation_sum", [])
    humidites = bloc_jour.get("relative_humidity_2m_mean", [])

    lignes_api = []
    for index, date_str in enumerate(dates):
        temp = temperatures[index] if index < len(temperatures) else None
        vent = vents[index] if index < len(vents) else None
        precip = precipitations[index] if index < len(precipitations) else None
        hum = humidites[index] if index < len(humidites) else None

        lignes_api.append(
            {
                "_numero_ligne": index + 1,
                "ville": ville,
                "date": str(date_str),
                "temperature": "" if temp is None else str(temp),
                "unite_temperature": "°C",
                "vent": "" if vent is None else str(vent),
                "unite_vent": "km/h",
                "precipitation": "" if precip is None else str(precip),
                "unite_precipitation": "mm",
                "humidite": "" if hum is None else str(hum),
                "unite_humidite": "%",
                "source": SOURCE_API_METEO,
                "prevision_api_temp_c": "" if temp is None else str(temp),
            }
        )

    return {
        "ok": True,
        "lignes": lignes_api,
        "erreur": None,
        "source": SOURCE_API_METEO,
    }
