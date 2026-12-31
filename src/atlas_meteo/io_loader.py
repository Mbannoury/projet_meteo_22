"""Lecture locale UTF-8 indépendante du réseau. Client Open-Meteo facultatif."""

import csv
import io
import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import (
    COLONNES_OBLIGATOIRES,
    COORDONNEES_VILLES,
    OPEN_METEO_TIMEOUT_SECONDES,
    OPEN_METEO_URL,
    SOURCE_API_METEO,
)
from .validation import normaliser_unite


def _resultat_erreur(chemin_str, format_fichier, message_erreur):
    return {
        "ok": False,
        "lignes": [],
        "erreur": message_erreur,
        "format_fichier": format_fichier,
        "chemin": str(chemin_str),
    }


def _colonnes(noms):
    if not noms or any(not c or c.startswith("_") for c in noms) or len(set(noms)) != len(noms):
        raise ValueError("En-tête vide, réservé ou dupliqué.")
    absentes = [c for c in COLONNES_OBLIGATOIRES if c not in noms]
    if absentes:
        raise ValueError("Colonnes obligatoires absentes : " + ", ".join(absentes))
    if not set(noms).intersection(
        {
            "temperature",
            "vent",
            "precipitation",
            "humidite",
            "temperature_c",
            "vent_kmh",
            "precipitation_mm",
            "humidite_pct",
        }
    ):
        raise ValueError("Aucune colonne de mesure météorologique reconnue.")


def _csv(contenu):
    # Seul l'en-tête décide du séparateur, indépendamment des décimales.
    entetes = {}
    for sep in [",", ";"]:
        try:
            debut = next(csv.reader(io.StringIO(contenu), delimiter=sep, strict=True), [])
        except csv.Error:
            continue
        entetes[sep] = len(set(c.strip() for c in debut) & set(COLONNES_OBLIGATOIRES))
    sep = max(entetes, key=entetes.get, default=",")
    lecteur = csv.reader(io.StringIO(contenu, newline=""), delimiter=sep, strict=True)
    entete = [c.strip() for c in next(lecteur, [])]
    _colonnes(entete)
    lignes = []
    while True:
        numero = lecteur.line_num + 1
        champs = next(lecteur, None)
        if champs is None:
            return lignes
        if not champs:
            continue
        ligne = dict(zip(entete, champs))
        ligne["_numero_ligne"] = numero
        if len(champs) > len(entete):
            ligne["_colonnes_extra"] = champs[len(entete) :]
        if len(champs) < len(entete):
            ligne["_tronquee"] = True
        lignes.append(ligne)


def _objet(paires):
    objet = {}
    for cle, valeur in paires:
        cle = cle.strip()
        if cle in objet or cle.startswith("_") or not cle:
            raise ValueError("Clé JSON vide, réservée ou répétée.")
        objet[cle] = valeur
    return objet


def _json(contenu):
    donnees = json.loads(contenu, object_pairs_hook=_objet, parse_constant=str)
    if isinstance(donnees, dict):
        donnees = donnees.get("observations")
    if not isinstance(donnees, list):
        raise TypeError("Liste attendue, éventuellement dans la clé observations.")
    lignes, cles = [], set()
    for i, element in enumerate(donnees, 1):
        if isinstance(element, dict):
            cles.update(element)
            lignes.append(dict(element, _numero_ligne=i))
        else:
            lignes.append({"_numero_ligne": i, "_ligne_invalide": element})
    if lignes:
        _colonnes(cles)
    return lignes


def lire_octets(nom, octets):
    fmt = Path(nom).suffix[1:].upper()
    try:
        if fmt not in ("CSV", "JSON"):
            raise ValueError("Format non supporté. Utilisez .csv ou .json.")
        texte = octets.decode("utf-8-sig")
        if not texte.strip():
            raise ValueError("Fichier vide.")
        if "\x00" in texte:
            raise ValueError("Octet nul dans le fichier.")
        lignes = _csv(texte) if fmt == "CSV" else _json(texte)
        if not lignes:
            raise ValueError("Fichier vide ou sans enregistrement.")
    except (csv.Error, ValueError, TypeError, RecursionError) as exc:
        return _resultat_erreur(nom, fmt, f"Fichier {fmt} invalide (UTF-8 attendu). {exc}")
    return {"ok": True, "lignes": lignes, "erreur": None, "format_fichier": fmt, "chemin": str(nom)}


def charger_donnees_locales(chemin_fichier):
    chemin = Path(chemin_fichier)
    try:
        return lire_octets(chemin, chemin.read_bytes())
    except OSError as exc:
        return _resultat_erreur(
            chemin, chemin.suffix.upper(), f"Fichier introuvable ou illisible : {exc}"
        )


def charger_donnees_csv(chemin_fichier):
    return charger_donnees_locales(chemin_fichier)


def charger_donnees_json(chemin_fichier):
    return charger_donnees_locales(chemin_fichier)


CHAMPS_API = {
    "temperature_2m_mean": ("temperature", "°C"),
    "wind_speed_10m_max": ("vent", "km/h"),
    "precipitation_sum": ("precipitation", "mm"),
    "relative_humidity_2m_mean": ("humidite", "%"),
}


def _decoder_previsions(charge, ville, n, instant):
    if not isinstance(charge, dict) or charge.get("error"):
        raise ValueError("Réponse inattendue.")
    bloc, unites = charge.get("daily"), charge.get("daily_units")
    if not isinstance(bloc, dict) or not isinstance(unites, dict):
        raise TypeError("Bloc journalier ou unités absents.")
    for champ, (_, unite) in CHAMPS_API.items():
        if (
            not isinstance(bloc.get(champ), list)
            or len(bloc[champ]) != n
            or unites.get(champ) != unite
        ):
            raise ValueError(f"Série ou unité incorrecte pour {champ}.")
    dates = [(instant.date() + timedelta(days=i)).isoformat() for i in range(n)]
    if bloc.get("time") != dates:
        raise ValueError("Dates de validité incohérentes ou périmées.")
    lignes = []
    for i, jour in enumerate(dates):
        ligne = {
            "ville": ville,
            "date": jour,
            "source": SOURCE_API_METEO,
            "recupere_le": instant.isoformat(timespec="seconds"),
        }
        for champ, (nom, unite) in CHAMPS_API.items():
            valeur = bloc[champ][i]
            if (valeur is None and nom == "temperature") or (
                valeur is not None
                and (
                    type(valeur) not in (float, int) or not normaliser_unite(valeur, unite, nom)[0]
                )
            ):
                raise ValueError(f"Mesure {nom} invalide pour le {jour}.")
            ligne[nom], ligne["unite_" + nom] = valeur, unite
        lignes.append(ligne)
    return lignes


def recuperer_previsions_open_meteo(ville, nb_jours=3, timeout=OPEN_METEO_TIMEOUT_SECONDES):
    try:
        import requests

        if ville not in COORDONNEES_VILLES:
            raise ValueError("Coordonnées de la ville non configurées.")
        n = min(max(int(nb_jours), 1), 7)
        params = dict(
            COORDONNEES_VILLES[ville],
            daily=",".join(CHAMPS_API),
            forecast_days=n,
            timezone="Africa/Casablanca",
        )
        reponse = requests.get(OPEN_METEO_URL, params=params, timeout=timeout)
        reponse.raise_for_status()
        instant = datetime.now(ZoneInfo("Africa/Casablanca"))
        lignes = _decoder_previsions(reponse.json(), ville, n, instant)
        return {"ok": True, "lignes": lignes, "erreur": None, "source": SOURCE_API_METEO}
    except (ImportError, OSError, ValueError, TypeError, RecursionError) as exc:
        if isinstance(exc, OSError):
            exc = "Échec de la requête réseau ou HTTP."
        return {
            "ok": False,
            "lignes": [],
            "source": SOURCE_API_METEO,
            "erreur": f"Open-Meteo indisponible. Mode local conservé. {exc}",
        }
