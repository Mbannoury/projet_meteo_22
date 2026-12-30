"""
Module de détection d'alertes météorologiques personnalisables.

Les seuils proviennent de `config.py` et peuvent être modifiés à l'exécution
depuis le menu interactif. Chaque alerte inclut une justification claire en français.
"""

from config import SEUILS_ALERTES_DEFAUT


def copier_seuils_defaut():
    """Retourne une copie indépendante des seuils d'alerte par défaut."""
    return dict(SEUILS_ALERTES_DEFAUT)


def formater_seuils(seuils):
    """Retourne une description lisible en français des seuils actifs."""
    return (
        f"Chaleur forte > {seuils['temp_max']:.1f} °C | "
        f"Froid < {seuils['temp_min']:.1f} °C | "
        f"Vent fort > {seuils['vent_max']:.1f} km/h | "
        f"Pluie abondante > {seuils['precipitation_max']:.1f} mm"
    )


def verifier_observation(obs, seuils=None):
    """Analyse une observation unique et retourne les alertes déclenchées."""
    actifs = seuils if seuils is not None else SEUILS_ALERTES_DEFAUT
    alertes = []
    ville = obs.get("ville", "Ville inconnue")
    date_obs = obs.get("date", "Date inconnue")

    temp = obs.get("temperature_c")
    if temp is not None:
        if temp > actifs["temp_max"]:
            ecart = temp - actifs["temp_max"]
            alertes.append(
                {
                    "ville": ville,
                    "date": date_obs,
                    "type_alerte": "Chaleur forte",
                    "niveau": "ÉLEVÉE" if ecart >= 3.0 else "MODÉRÉE",
                    "indicateur": "Température",
                    "valeur": temp,
                    "unite": "°C",
                    "seuil": actifs["temp_max"],
                    "source": "Observation locale",
                    "justification": (
                        f"Température observée de {temp:.2f} °C supérieure au seuil "
                        f"configuré de {actifs['temp_max']:.1f} °C (+{ecart:.2f} °C)."
                    ),
                }
            )
        elif temp < actifs["temp_min"]:
            ecart = actifs["temp_min"] - temp
            alertes.append(
                {
                    "ville": ville,
                    "date": date_obs,
                    "type_alerte": "Froid",
                    "niveau": "ÉLEVÉE" if ecart >= 3.0 else "MODÉRÉE",
                    "indicateur": "Température",
                    "valeur": temp,
                    "unite": "°C",
                    "seuil": actifs["temp_min"],
                    "source": "Observation locale",
                    "justification": (
                        f"Température observée de {temp:.2f} °C inférieure au seuil "
                        f"configuré de {actifs['temp_min']:.1f} °C (-{ecart:.2f} °C)."
                    ),
                }
            )

    vent = obs.get("vent_kmh")
    if vent is not None and vent > actifs["vent_max"]:
        ecart = vent - actifs["vent_max"]
        alertes.append(
            {
                "ville": ville,
                "date": date_obs,
                "type_alerte": "Vent fort",
                "niveau": "ÉLEVÉE" if ecart >= 15.0 else "MODÉRÉE",
                "indicateur": "Vent",
                "valeur": vent,
                "unite": "km/h",
                "seuil": actifs["vent_max"],
                "source": "Observation locale",
                "justification": (
                    f"Vitesse du vent de {vent:.2f} km/h supérieure au seuil "
                    f"configuré de {actifs['vent_max']:.1f} km/h (+{ecart:.2f} km/h)."
                ),
            }
        )

    precip = obs.get("precipitation_mm")
    if precip is not None and precip > actifs["precipitation_max"]:
        ecart = precip - actifs["precipitation_max"]
        alertes.append(
            {
                "ville": ville,
                "date": date_obs,
                "type_alerte": "Pluie abondante",
                "niveau": "ÉLEVÉE" if ecart >= 15.0 else "MODÉRÉE",
                "indicateur": "Précipitation",
                "valeur": precip,
                "unite": "mm",
                "seuil": actifs["precipitation_max"],
                "source": "Observation locale",
                "justification": (
                    f"Cumul de précipitations de {precip:.2f} mm supérieur au seuil "
                    f"configuré de {actifs['precipitation_max']:.1f} mm (+{ecart:.2f} mm)."
                ),
            }
        )

    return alertes


def detecter_alertes(observations, seuils=None):
    """Détecte toutes les alertes sur une liste d'observations (les None sont ignorés)."""
    if not observations:
        return []

    actifs = seuils if seuils is not None else SEUILS_ALERTES_DEFAUT
    toutes = []
    for obs in observations:
        toutes.extend(verifier_observation(obs, actifs))
    return toutes


def detecter_alertes_prevision(ville, prevision_lendemain, seuils=None):
    """Vérifie si la température prévue pour le lendemain franchit un seuil d'alerte."""
    if not prevision_lendemain:
        return []

    actifs = seuils if seuils is not None else SEUILS_ALERTES_DEFAUT
    alertes = []
    date_cible = prevision_lendemain.get("date_cible", "")

    for cle in ("persistance", "moyenne_mobile", "prevision_api"):
        bloc = prevision_lendemain.get(cle)
        if not bloc or bloc.get("valeur") is None:
            continue
        temp = bloc["valeur"]
        methode = bloc.get("methode", cle)

        if temp > actifs["temp_max"]:
            alertes.append(
                {
                    "ville": ville,
                    "date": date_cible,
                    "type_alerte": "Chaleur forte (prévue)",
                    "niveau": "MODÉRÉE",
                    "indicateur": "Température prévue",
                    "valeur": temp,
                    "unite": "°C",
                    "seuil": actifs["temp_max"],
                    "source": methode,
                    "justification": (
                        f"Température prévue ({methode}) de {temp:.2f} °C "
                        f"supérieure au seuil de {actifs['temp_max']:.1f} °C."
                    ),
                }
            )
        elif temp < actifs["temp_min"]:
            alertes.append(
                {
                    "ville": ville,
                    "date": date_cible,
                    "type_alerte": "Froid (prévu)",
                    "niveau": "MODÉRÉE",
                    "indicateur": "Température prévue",
                    "valeur": temp,
                    "unite": "°C",
                    "seuil": actifs["temp_min"],
                    "source": methode,
                    "justification": (
                        f"Température prévue ({methode}) de {temp:.2f} °C "
                        f"inférieure au seuil de {actifs['temp_min']:.1f} °C."
                    ),
                }
            )

    return alertes
