"""
Module de prévision météorologique locale et d'évaluation anti-fuite temporelle.

Algorithmes implémentés en Python standard (sans boîte noire) :
1. Persistance : ŷ_t = y_(t-1) (dernière observation valide strictement < t).
2. Moyenne mobile sur 3 jours : moyenne arithmétique des observations valides
   parmi les 3 dernières journées disponibles strictement antérieures à t.
3. Erreur absolue journalière AE_t = |y_t - ŷ_t| et erreur absolue moyenne MAE.

Règle stricte d'intégrité temporelle : aucune donnée de date >= t n'est jamais
transmise ni utilisée pour calculer la prévision du jour t.
"""

from config import (
    FENETRE_MOYENNE_MOBILE,
    LABEL_MOYENNE_MOBILE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
    NB_JOURS_EVALUATION,
)
from validation import jours_dans_mois, valider_date_iso


def ajouter_un_jour(date_iso):
    """Calcule la date ISO du lendemain (AAAA-MM-JJ) en arithmétique pure."""
    ok, date_propre = valider_date_iso(date_iso)
    if not ok:
        return None

    annee, mois, jour = [int(morceau) for morceau in date_propre.split("-")]
    jour += 1
    if jour > jours_dans_mois(annee, mois):
        jour = 1
        mois += 1
        if mois > 12:
            mois = 1
            annee += 1
    return f"{annee:04d}-{mois:02d}-{jour:02d}"


def filtrer_historique_strict(observations, date_cible):
    """
    Ne conserve QUE les observations strictement antérieures à `date_cible`.

    Cette barrière garantit l'absence totale de fuite temporelle (data leakage).
    """
    if not observations:
        return []
    passe = []
    for obs in observations:
        if obs.get("date", "") < date_cible:
            passe.append(obs)
    passe.sort(key=lambda item: item["date"])
    return passe


def filtrer_par_periode(observations, date_debut=None, date_fin=None):
    """
    Filtre une liste d'observations selon une plage de dates inclusive.

    Gère proprement les sélections vides sans déclencher d'erreur.
    """
    if not observations:
        return []

    resultat = []
    for obs in observations:
        date_obs = obs.get("date", "")
        if date_debut and date_obs < date_debut:
            continue
        if date_fin and date_obs > date_fin:
            continue
        resultat.append(obs)
    resultat.sort(key=lambda item: item["date"])
    return resultat


def prevoir_persistance(observations, date_cible):
    """
    Prévision locale par persistance : ŷ_t = y_(t-1).

    Utilise l'observation valide (non nulle) la plus récente strictement
    antérieure à `date_cible`. Signale explicitement si la veille immédiate
    était manquante ou si aucun historique valide n'existe.
    """
    historique = filtrer_historique_strict(observations, date_cible)
    if not historique:
        return {
            "methode": LABEL_PERSISTANCE,
            "date_cible": date_cible,
            "valeur": None,
            "date_reference": None,
            "n_valides": 0,
            "veille_manquante": True,
            "statut": "Non calculable",
            "message": "Aucun historique antérieur disponible pour la persistance.",
        }

    derniere_obs = historique[-1]
    veille_manquante = derniere_obs.get("temperature_c") is None

    # Recherche à rebours de la dernière observation de température valide
    for index in range(len(historique) - 1, -1, -1):
        obs = historique[index]
        temp = obs.get("temperature_c")
        if temp is not None:
            if veille_manquante:
                msg = (
                    f"Observation du {derniere_obs['date']} manquante ; "
                    f"persistance appuyée sur le dernier jour valide ({obs['date']})."
                )
            else:
                msg = f"Basée sur l'observation du {obs['date']}."
            return {
                "methode": LABEL_PERSISTANCE,
                "date_cible": date_cible,
                "valeur": round(temp, 2),
                "date_reference": obs["date"],
                "n_valides": 1,
                "veille_manquante": veille_manquante,
                "statut": "OK",
                "message": msg,
            }

    return {
        "methode": LABEL_PERSISTANCE,
        "date_cible": date_cible,
        "valeur": None,
        "date_reference": None,
        "n_valides": 0,
        "veille_manquante": True,
        "statut": "Non calculable",
        "message": "Toutes les observations antérieures de température sont manquantes.",
    }


def prevoir_moyenne_mobile(observations, date_cible, fenetre=FENETRE_MOYENNE_MOBILE):
    """
    Prévision locale par moyenne mobile sur `fenetre` jours (défaut : 3 jours).

    Règle documentée pour les valeurs manquantes dans la fenêtre {t-1, t-2, t-3} :
    - Les valeurs manquantes (`None`) ne sont JAMAIS remplacées par 0.
    - La moyenne est calculée sur les `n_valides` observations disponibles dans
      la fenêtre des `fenetre` derniers enregistrements strictement antérieurs.
    - Si `n_valides == 0`, la prévision est retournée à `None` ("Non calculable").
    """
    if fenetre <= 0:
        return {
            "methode": LABEL_MOYENNE_MOBILE,
            "date_cible": date_cible,
            "valeur": None,
            "dates_utilisees": [],
            "valeurs_utilisees": [],
            "n_valides": 0,
            "n_manquants": 0,
            "statut": "Non calculable",
            "message": "Taille de fenêtre invalide (doit être > 0).",
        }

    historique = filtrer_historique_strict(observations, date_cible)
    if not historique:
        return {
            "methode": LABEL_MOYENNE_MOBILE,
            "date_cible": date_cible,
            "valeur": None,
            "dates_utilisees": [],
            "valeurs_utilisees": [],
            "n_valides": 0,
            "n_manquants": fenetre,
            "statut": "Non calculable",
            "message": "Aucun historique antérieur disponible pour la moyenne mobile.",
        }

    sous_fenetre = historique[-fenetre:]
    valeurs_valides = []
    dates_utilisees = []
    n_manquants = 0

    for obs in sous_fenetre:
        temp = obs.get("temperature_c")
        if temp is None:
            n_manquants += 1
        else:
            valeurs_valides.append(temp)
            dates_utilisees.append(obs["date"])

    n_valides = len(valeurs_valides)
    if n_valides == 0:
        return {
            "methode": LABEL_MOYENNE_MOBILE,
            "date_cible": date_cible,
            "valeur": None,
            "dates_utilisees": [],
            "valeurs_utilisees": [],
            "n_valides": 0,
            "n_manquants": n_manquants,
            "statut": "Non calculable",
            "message": (
                f"Aucune valeur valide dans la fenêtre de {fenetre} jours "
                f"strictement antérieurs au {date_cible}."
            ),
        }

    somme = 0.0
    for val in valeurs_valides:
        somme += val
    moyenne = somme / n_valides

    if n_manquants > 0 or len(sous_fenetre) < fenetre:
        msg = (
            f"Moyenne calculée sur {n_valides} jour(s) valide(s) "
            f"({n_manquants} valeur(s) manquante(s) ignorée(s), jamais mise(s) à 0)."
        )
    else:
        msg = f"Moyenne exacte sur {n_valides} jours consécutifs."

    return {
        "methode": LABEL_MOYENNE_MOBILE,
        "date_cible": date_cible,
        "valeur": round(moyenne, 2),
        "dates_utilisees": dates_utilisees,
        "valeurs_utilisees": [round(v, 2) for v in valeurs_valides],
        "n_valides": n_valides,
        "n_manquants": n_manquants,
        "statut": "OK",
        "message": msg,
    }


def calculer_erreur_absolue(observe, predit):
    """Calcule AE_t = |y_t - ŷ_t| ou retourne None si une valeur manque."""
    if observe is None or predit is None:
        return None
    return round(abs(observe - predit), 4)


def calculer_mae(erreurs_absolues):
    """
    Calcule la MAE = somme(|y_t - ŷ_t|) / n en protégeant contre la division par 0.

    Retourne un dictionnaire contenant `mae`, `n` et un message explicite.
    """
    somme = 0.0
    compteur = 0
    for err in erreurs_absolues:
        if err is not None:
            somme += err
            compteur += 1

    if compteur == 0:
        return {
            "mae": None,
            "n": 0,
            "message": "Non calculable (aucune paire valide)",
        }

    return {
        "mae": round(somme / compteur, 4),
        "n": compteur,
        "message": "OK",
    }


def _construire_index_api(observations, previsions_api=None):
    """Associe à chaque date la prévision API externe (si disponible)."""
    index_api = {}
    for obs in observations:
        if obs.get("prevision_api_temp_c") is not None:
            index_api[obs["date"]] = obs["prevision_api_temp_c"]

    if previsions_api:
        for prev in previsions_api:
            val = prev.get("prevision_api_temp_c")
            if val is None:
                val = prev.get("temperature_c")
            if val is not None:
                index_api[prev["date"]] = val
    return index_api


def determiner_meilleure_methode(mae_persistance, mae_moyenne_mobile):
    """Compare les MAE des deux méthodes locales de prévision."""
    val_p = mae_persistance.get("mae")
    val_m = mae_moyenne_mobile.get("mae")

    if val_p is None and val_m is None:
        return "Non calculable (aucune paire valide)"
    if val_p is None:
        return LABEL_MOYENNE_MOBILE
    if val_m is None:
        return LABEL_PERSISTANCE

    if abs(val_p - val_m) < 1e-9:
        return "Égalité entre Persistance et Moyenne mobile 3j"
    if val_p < val_m:
        return LABEL_PERSISTANCE
    return LABEL_MOYENNE_MOBILE


def evaluer_modele_7_jours(
    observations,
    nb_jours=NB_JOURS_EVALUATION,
    fenetre=FENETRE_MOYENNE_MOBILE,
    previsions_api=None,
):
    """
    Évalue strictement sans fuite temporelle les deux méthodes locales sur les
    `nb_jours` derniers jours disponibles d'une ville.

    Calcule également les prévisions pour la journée suivante (`derniere_date + 1 jour`).
    """
    if not observations:
        return {
            "statut": "Aucun historique",
            "message": "Aucun historique disponible pour cette ville.",
            "nb_jours_demandes": nb_jours,
            "nb_jours_evalues": 0,
            "lignes_evaluation": [],
            "serie_complete": [],
            "mae_persistance": {
                "mae": None,
                "n": 0,
                "message": "Non calculable (aucune paire valide)",
            },
            "mae_moyenne_mobile": {
                "mae": None,
                "n": 0,
                "message": "Non calculable (aucune paire valide)",
            },
            "mae_api": {
                "mae": None,
                "n": 0,
                "message": "Aucune prévision externe disponible",
            },
            "meilleure_methode": "Non calculable",
            "prevision_lendemain": None,
            "derniere_date": None,
            "source_api_presente": False,
        }

    # Copie triée chronologiquement pour éviter tout effet de bord
    obs_triees = sorted(observations, key=lambda item: item["date"])
    index_api = _construire_index_api(obs_triees, previsions_api)

    # Série complète (pour la visualisation) — toujours strictement anti-fuite
    serie_complete = []
    for obs in obs_triees:
        date_t = obs["date"]
        historique_strict = filtrer_historique_strict(obs_triees, date_t)
        prev_p = prevoir_persistance(historique_strict, date_t)
        prev_mm = prevoir_moyenne_mobile(historique_strict, date_t, fenetre=fenetre)
        val_api = index_api.get(date_t)

        serie_complete.append(
            {
                "date": date_t,
                "observe": obs.get("temperature_c"),
                "persistance": prev_p["valeur"],
                "moyenne_mobile": prev_mm["valeur"],
                "prevision_api": val_api,
                "vent_kmh": obs.get("vent_kmh"),
                "precipitation_mm": obs.get("precipitation_mm"),
                "humidite_pct": obs.get("humidite_pct"),
            }
        )

    # Évaluation ciblée sur les derniers `nb_jours` disponibles
    cibles = obs_triees[-nb_jours:] if nb_jours > 0 else []
    lignes_evaluation = []
    erreurs_p = []
    erreurs_mm = []
    erreurs_api = []
    source_api_presente = len(index_api) > 0

    for obs in cibles:
        date_t = obs["date"]
        # Double sécurité anti-fuite : on ne passe QUE les lignes strictement < date_t
        historique_strict = filtrer_historique_strict(obs_triees, date_t)
        prev_p = prevoir_persistance(historique_strict, date_t)
        prev_mm = prevoir_moyenne_mobile(historique_strict, date_t, fenetre=fenetre)
        val_obs = obs.get("temperature_c")
        val_api = index_api.get(date_t)

        ae_p = calculer_erreur_absolue(val_obs, prev_p["valeur"])
        ae_mm = calculer_erreur_absolue(val_obs, prev_mm["valeur"])
        ae_api = calculer_erreur_absolue(val_obs, val_api)

        erreurs_p.append(ae_p)
        erreurs_mm.append(ae_mm)
        if val_api is not None:
            erreurs_api.append(ae_api)

        lignes_evaluation.append(
            {
                "date": date_t,
                "observe_c": val_obs,
                "persistance_c": prev_p["valeur"],
                "persistance_date_ref": prev_p["date_reference"],
                "persistance_detail": prev_p["message"],
                "moyenne_mobile_c": prev_mm["valeur"],
                "mm_n_valides": prev_mm["n_valides"],
                "mm_n_manquants": prev_mm["n_manquants"],
                "mm_dates_utilisees": prev_mm["dates_utilisees"],
                "mm_detail": prev_mm["message"],
                "prevision_api_c": val_api,
                "ae_persistance": ae_p,
                "ae_moyenne_mobile": ae_mm,
                "ae_api": ae_api,
            }
        )

    mae_p = calculer_mae(erreurs_p)
    mae_mm = calculer_mae(erreurs_mm)
    mae_api = (
        calculer_mae(erreurs_api)
        if source_api_presente
        else {
            "mae": None,
            "n": 0,
            "message": "Aucune prévision externe disponible",
        }
    )

    meilleure = determiner_meilleure_methode(mae_p, mae_mm)

    # Prévision pour le lendemain de la dernière observation disponible
    derniere_date = obs_triees[-1]["date"]
    date_lendemain = ajouter_un_jour(derniere_date)
    prev_lendemain_p = prevoir_persistance(obs_triees, date_lendemain)
    prev_lendemain_mm = prevoir_moyenne_mobile(obs_triees, date_lendemain, fenetre=fenetre)
    prev_lendemain_api = index_api.get(date_lendemain)

    prevision_lendemain = {
        "date_cible": date_lendemain,
        "persistance": prev_lendemain_p,
        "moyenne_mobile": prev_lendemain_mm,
        "prevision_api": {
            "methode": LABEL_PREVISION_API,
            "date_cible": date_lendemain,
            "valeur": prev_lendemain_api,
            "statut": "OK" if prev_lendemain_api is not None else "Indisponible",
        },
    }

    return {
        "statut": "OK",
        "message": f"Évaluation anti-fuite réalisée sur {len(lignes_evaluation)} jour(s).",
        "nb_jours_demandes": nb_jours,
        "nb_jours_evalues": len(lignes_evaluation),
        "lignes_evaluation": lignes_evaluation,
        "serie_complete": serie_complete,
        "mae_persistance": mae_p,
        "mae_moyenne_mobile": mae_mm,
        "mae_api": mae_api,
        "meilleure_methode": meilleure,
        "prevision_lendemain": prevision_lendemain,
        "derniere_date": derniere_date,
        "source_api_presente": source_api_presente,
    }
