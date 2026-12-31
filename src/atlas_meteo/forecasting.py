"""Deux estimateurs explicites et comparaison sur des dates communes."""

from datetime import date, timedelta

from .config import (
    FENETRE_MOYENNE_MOBILE,
    LABEL_MOYENNE_MOBILE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
    NB_JOURS_EVALUATION,
    SOURCE_OBSERVATION_LOCALE,
    reference,
)
from .validation import valider_date_iso


def decaler(jour, delta):
    return (date.fromisoformat(jour) + timedelta(days=delta)).isoformat()


def ajouter_un_jour(date_iso):
    return decaler(date_iso, 1) if valider_date_iso(date_iso)[0] else None


def filtrer_par_periode(observations, date_debut=None, date_fin=None):
    selection = [
        o
        for o in observations or []
        if (not date_debut or o["date"] >= date_debut) and (not date_fin or o["date"] <= date_fin)
    ]
    return sorted(selection, key=lambda o: o["date"])


def admissibles(observations, date_reference=None, ville=None):
    """Les appels directs au moteur sont protégés comme les imports."""
    limite = reference(date_reference)
    par_date = {}
    villes = set()
    for ligne in observations or []:
        if (
            ligne["date"] > limite
            or ligne.get("source", SOURCE_OBSERVATION_LOCALE) != SOURCE_OBSERVATION_LOCALE
        ):
            continue
        if ville is not None and ligne.get("ville") != ville:
            continue
        villes.add(ligne.get("ville"))
        if len(villes) > 1:
            raise ValueError("Sélectionnez une seule ville pour cette estimation.")
        par_date.setdefault(ligne["date"], ligne)
    return [par_date[j] for j in sorted(par_date)]


def filtrer_historique_strict(observations, date_cible, date_reference=None, ville=None):
    passe = [o for o in observations or [] if o["date"] < date_cible]
    return admissibles(passe, date_reference, ville)


def _persistance(derniere, cible):
    jour = derniere["date"] if derniere else None
    valeur = derniere["temperature_c"] if derniere else None
    absent = jour != decaler(cible, -1)
    message = "Estimation non calculable"
    if jour:
        message = ("Veille manquante. " if absent else "") + f"Relevé du {jour}."
    return {
        "methode": LABEL_PERSISTANCE,
        "date_cible": cible,
        "valeur": valeur,
        "date_reference": jour,
        "n_valides": int(jour is not None),
        "veille_manquante": absent,
        "statut": "OK" if jour else "Non calculable",
        "message": message,
    }


def prevoir_persistance(observations, date_cible, date_reference=None, ville=None):
    historique = filtrer_historique_strict(observations, date_cible, date_reference, ville)
    for ligne in reversed(historique):
        if ligne.get("temperature_c") is not None:
            return _persistance(ligne, date_cible)
    return _persistance(None, date_cible)


def _moyenne(index, cible, fenetre):
    """Parcours des dates du calendrier, même si une ligne entière manque."""
    jours, valeurs = [], []
    for recul in range(fenetre, 0, -1):
        jour = decaler(cible, -recul)
        valeur = index.get(jour, {}).get("temperature_c")
        if valeur is not None:
            jours.append(jour)
            valeurs.append(valeur)
    return _detail_moyenne(cible, fenetre, jours, valeurs)


def _detail_moyenne(cible, fenetre, jours, valeurs):
    n = len(valeurs)
    statut = "Non calculable" if not n else ("Partielle" if n < fenetre else "OK")
    message = "Estimation non calculable"
    if n:
        message = (
            ("Estimation partielle · " if n < fenetre else "")
            + f"{n}/{fenetre} jours · "
            + ", ".join(jours)
        )
    return {
        "methode": LABEL_MOYENNE_MOBILE,
        "date_cible": cible,
        "valeur": sum(valeurs) / n if n else None,
        "dates_utilisees": jours,
        "valeurs_utilisees": valeurs,
        "n_valides": n,
        "n_manquants": max(0, fenetre - n),
        "statut": statut,
        "message": message,
    }


def prevoir_moyenne_mobile(
    observations, date_cible, fenetre=FENETRE_MOYENNE_MOBILE, date_reference=None, ville=None
):
    passe = filtrer_historique_strict(observations, date_cible, date_reference, ville)
    return _moyenne({o["date"]: o for o in passe}, date_cible, fenetre)


def calculer_erreur_absolue(observe, predit):
    return None if observe is None or predit is None else abs(observe - predit)


def calculer_mae(erreurs_absolues):
    valides = [e for e in erreurs_absolues if e is not None]
    n = len(valides)
    return {
        "mae": sum(valides) / n if n else None,
        "n": n,
        "message": "OK" if n else "Non calculable (aucune paire valide)",
    }


def determiner_meilleure_methode(mae_persistance, mae_moyenne_mobile):
    p, m = mae_persistance["mae"], mae_moyenne_mobile["mae"]
    if p is None or m is None:
        return "Non calculable (aucune paire valide)"
    if abs(p - m) < 1e-9:
        return "Égalité entre les deux méthodes"
    return LABEL_PERSISTANCE if p < m else LABEL_MOYENNE_MOBILE


def evaluer_modele_7_jours(
    observations,
    nb_jours=NB_JOURS_EVALUATION,
    fenetre=FENETRE_MOYENNE_MOBILE,
    previsions_api=None,
    date_reference=None,
    ville=None,
):
    """Avancer chronologiquement. Le relevé de J entre dans le passé après son estimation."""
    obs = admissibles(observations, date_reference, ville)
    return evaluer_historique(obs, nb_jours, fenetre, previsions_api)


def evaluer_historique(
    obs, nb_jours=NB_JOURS_EVALUATION, fenetre=FENETRE_MOYENNE_MOBILE, previsions_api=None
):
    """Une passe sur la série déjà filtrée et triée par admissibles()."""
    fin = obs[-1]["date"] if obs else None
    if obs:
        ville = obs[0].get("ville")
    # Seules les réponses directes validées ont une provenance et un horodatage.
    externes = [
        p
        for p in previsions_api or []
        if p.get("ville") == ville and p.get("origine") == "Open-Meteo" and p.get("recupere_le")
    ]
    api = {p["date"]: p.get("temperature_c") for p in externes}
    cibles = [decaler(fin, -i) for i in reversed(range(nb_jours))] if fin else []
    index = {o["date"]: o for o in obs}
    recente, derniere = [], None
    lignes, serie = [], []
    # L’index est déjà trié. Seuls les jours manquants des sept derniers jours
    # et la cible finale sont à insérer pour le calcul.
    calendrier = list(index)
    if fin:
        calendrier.extend(j for j in cibles if j not in index)
        calendrier.sort()
        calendrier.append(decaler(fin, 1))
    demain = None
    for jour in calendrier:
        numero = date.fromisoformat(jour).toordinal()
        # Les numéros de jours tiennent compte des trous et des années bissextiles.
        recente = [r for r in recente if r[0] >= numero - fenetre]
        valeurs = [r[2] for r in recente]
        valeur_p = derniere["temperature_c"] if derniere else None
        valeur_m = sum(valeurs) / len(valeurs) if valeurs else None
        ligne = index.get(jour)
        mesure = ligne.get("temperature_c") if ligne else None
        if jour in cibles or jour > fin:
            p = _persistance(derniere, jour)
            m = _detail_moyenne(jour, fenetre, [r[1] for r in recente], valeurs)
            if jour > fin:
                demain = {
                    "date_cible": jour,
                    "persistance": p,
                    "moyenne_mobile": m,
                    "prevision_api": {
                        "methode": LABEL_PREVISION_API,
                        "date_cible": jour,
                        "valeur": api.get(jour),
                        "statut": "OK" if api.get(jour) is not None else "Indisponible",
                    },
                }
                break
            ep = calculer_erreur_absolue(mesure, p["valeur"])
            em = calculer_erreur_absolue(mesure, m["valeur"])
            lignes.append(
                {
                    "date": jour,
                    "observe_c": mesure,
                    "persistance_c": p["valeur"],
                    "persistance_date_ref": p["date_reference"],
                    "persistance_detail": p["message"],
                    "moyenne_mobile_c": m["valeur"],
                    "mm_n_valides": m["n_valides"],
                    "mm_n_manquants": m["n_manquants"],
                    "mm_dates_utilisees": m["dates_utilisees"],
                    "mm_detail": m["message"],
                    "prevision_api_c": None,
                    "ae_api": None,
                    "ae_persistance": ep,
                    "ae_moyenne_mobile": em,
                    "commune": ep is not None and em is not None,
                    "motif": "Date absente"
                    if not ligne
                    else "Température absente"
                    if mesure is None
                    else "Historique insuffisant"
                    if em is None
                    else "Évaluée",
                }
            )
        if ligne:
            serie.append(
                {
                    "date": jour,
                    "observe": mesure,
                    "persistance": valeur_p,
                    "moyenne_mobile": valeur_m,
                    "prevision_api": api.get(jour),
                    "vent_kmh": ligne.get("vent_kmh"),
                    "precipitation_mm": ligne.get("precipitation_mm"),
                    "humidite_pct": ligne.get("humidite_pct"),
                }
            )
            # La mesure de J devient disponible seulement après la prévision de J.
            if mesure is not None:
                recente.append((numero, jour, mesure))
                derniere = ligne

    communes = [l for l in lignes if l["commune"]]
    mp = calculer_mae(l["ae_persistance"] for l in communes)
    mm = calculer_mae(l["ae_moyenne_mobile"] for l in communes)
    return {
        "statut": "OK" if fin else "Aucun historique",
        "message": f"{len(communes)}/{nb_jours} jours communs"
        if fin
        else "Aucun historique disponible pour cette ville.",
        "nb_jours_demandes": nb_jours,
        "nb_jours_evalues": len(communes),
        "lignes_evaluation": lignes,
        "serie_complete": serie,
        "mae_persistance": mp,
        "mae_moyenne_mobile": mm,
        "mae_api": {"mae": None, "n": 0, "message": "Aucune archive antérieure vérifiée"},
        "meilleure_methode": determiner_meilleure_methode(mp, mm),
        "prevision_lendemain": demain,
        "derniere_date": fin,
        "source_api_presente": bool(externes),
        "externes": externes,
    }


def rejouer_journee(observations, cible, date_reference=None, ville=None):
    """Isoler ce qu’on savait avant J, puis retrouver la mesure de J pour le contrôle."""
    lignes = admissibles(observations, date_reference, ville)
    avant = {o["date"]: o for o in lignes if o["date"] < cible}
    derniere = next(
        (o for o in reversed(avant.values()) if o.get("temperature_c") is not None), None
    )
    persistance = _persistance(derniere, cible)
    moyenne = _moyenne(avant, cible, 3)
    jours = [decaler(cible, i) for i in (-3, -2, -1)]
    mesure = next((o.get("temperature_c") for o in lignes if o["date"] == cible), None)
    return {
        "date_cible": cible,
        "jours": [
            {"date": j, "present": j in avant, "valeur": avant.get(j, {}).get("temperature_c")}
            for j in jours
        ],
        "persistance": persistance,
        "moyenne_mobile": moyenne,
        "mesure": mesure,
        "erreur_p": calculer_erreur_absolue(mesure, persistance["valeur"]),
        "erreur_m": calculer_erreur_absolue(mesure, moyenne["valeur"]),
    }
