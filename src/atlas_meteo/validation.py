"""
Module de validation des dates, normalisation des unités et journalisation des rejets.

Toute la logique critique (vérification du calendrier ISO, conversion des unités,
détection des valeurs hors bornes, gestion des valeurs manquantes et suppression
des doublons) est écrite en Python standard sans bibliothèque boîte noire.
"""

from decimal import Decimal
from math import isfinite

from .config import (
    BORNES_PHYSIQUES,
    FACTEURS_PRECIPITATION_VERS_MM,
    FACTEURS_VENT_VERS_KMH,
    MARQUEURS_MANQUANTS,
    SOURCE_API_METEO,
    SOURCE_OBSERVATION_LOCALE,
    SOURCES_AUTORISEES,
    UNITES_HUMIDITE_ALIAS,
    UNITES_PRECIPITATION_ALIAS,
    UNITES_TEMPERATURE_ALIAS,
    UNITES_VENT_ALIAS,
    reference,
)


def est_annee_bissextile(annee):
    """Détermine si une année est bissextile selon le calendrier grégorien."""
    return (annee % 4 == 0 and annee % 100 != 0) or (annee % 400 == 0)


def jours_dans_mois(annee, mois):
    """Retourne le nombre exact de jours pour un mois donné (1 à 12)."""
    if mois in (1, 3, 5, 7, 8, 10, 12):
        return 31
    if mois in (4, 6, 9, 11):
        return 30
    if mois == 2:
        return 29 if est_annee_bissextile(annee) else 28
    return 0


def valider_date_iso(chaine_date):
    """
    Valide strictement une date au format ISO `AAAA-MM-JJ`.

    Retourne un tuple `(est_valide, valeur_ou_motif)`.
    """
    if chaine_date is None:
        return False, "Date manquante."

    texte = str(chaine_date).strip()
    if len(texte) != 10 or texte[4] != "-" or texte[7] != "-":
        return False, f"Format de date invalide ('{texte}'). Format attendu : AAAA-MM-JJ."

    parties = texte.split("-")
    if len(parties) != 3:
        return False, f"Format de date invalide ('{texte}')."

    annee_txt, mois_txt, jour_txt = parties
    if not texte.isascii() or not (
        annee_txt.isdigit() and mois_txt.isdigit() and jour_txt.isdigit()
    ):
        return False, f"Date non numérique ('{texte}'). Format attendu : AAAA-MM-JJ."

    annee = int(annee_txt)
    mois = int(mois_txt)
    jour = int(jour_txt)

    if annee < 1900 or annee > 2100:
        return False, f"Année hors plage raisonnable (1900-2100) : {annee}."

    if mois < 1 or mois > 12:
        return False, f"Mois impossible ({mois}) dans la date '{texte}'."

    max_jours = jours_dans_mois(annee, mois)
    if jour < 1 or jour > max_jours:
        return False, f"Jour impossible ({jour}) pour {annee:04d}-{mois:02d} (max {max_jours})."

    return True, f"{annee:04d}-{mois:02d}-{jour:02d}"


def est_valeur_manquante(valeur_brute):
    """Vérifie si une valeur brute correspond à une donnée manquante."""
    if valeur_brute is None:
        return True
    return str(valeur_brute).strip().lower() in MARQUEURS_MANQUANTS


def _parser_nombre_flottant(valeur_brute, nom_champ):
    """Convertit une chaîne en nombre réel fini sans tolérer NaN ni Inf."""
    texte = str(valeur_brute).strip()
    try:
        nombre = float(texte.replace(",", "."))
    except ValueError:
        return False, None, f"Valeur numérique invalide pour '{nom_champ}' : '{texte}'."

    if not isfinite(nombre):
        return False, None, f"Valeur numérique non finie pour '{nom_champ}' : '{texte}'."

    return True, nombre, None


def normaliser_unite(valeur_brute, unite_brute, type_grandeur):
    """
    Valide, vérifie l'unité et convertit une mesure vers l'unité canonique.

    Règles strictes :
    - Une valeur manquante renvoie `(True, None, None)` : elle n'est JAMAIS
      remplacée par 0.
    - Une unité inconnue ou absente (lorsqu'une valeur est fournie) provoque
      le rejet explicite de la ligne.
    - Une valeur convertie hors des bornes physiques provoque un rejet explicite.
    """
    if est_valeur_manquante(valeur_brute):
        alias = {
            "temperature": UNITES_TEMPERATURE_ALIAS,
            "vent": UNITES_VENT_ALIAS,
            "precipitation": UNITES_PRECIPITATION_ALIAS,
            "humidite": UNITES_HUMIDITE_ALIAS,
        }
        unite = str(unite_brute if unite_brute is not None else "").strip().lower()
        if unite and unite not in alias.get(type_grandeur, {}):
            return False, None, f"Unité inconnue pour {type_grandeur} ({unite})."
        return True, None, None

    ok_num, nombre, err_num = _parser_nombre_flottant(valeur_brute, type_grandeur)
    if not ok_num:
        return False, None, err_num

    unite_texte = "" if unite_brute is None else str(unite_brute).strip()
    if unite_texte == "":
        return (
            False,
            None,
            f"Unité manquante pour '{type_grandeur}' (valeur : {nombre}).",
        )

    cle_unite = unite_texte.lower()

    if type_grandeur == "temperature":
        if cle_unite not in UNITES_TEMPERATURE_ALIAS:
            return (
                False,
                None,
                (
                    f"Unité de température inconnue ou non supportée : '{unite_texte}'. "
                    "Unités autorisées : °C/C, °F/F, K."
                ),
            )
        canonique = UNITES_TEMPERATURE_ALIAS[cle_unite]
        if canonique == "C":
            convertie = nombre
        elif canonique == "F":
            convertie = float((Decimal(str(nombre)) - 32) * 5 / 9)
        else:  # Kelvin
            if nombre < 0.0:
                return False, None, f"Température en Kelvin négative impossible : {nombre} K."
            convertie = float(Decimal(str(nombre)) - Decimal("273.15"))

    elif type_grandeur == "vent":
        if cle_unite not in UNITES_VENT_ALIAS:
            return (
                False,
                None,
                (
                    f"Unité de vent inconnue ou non supportée : '{unite_texte}'. "
                    "Unités autorisées : km/h, m/s, mph."
                ),
            )
        canonique = UNITES_VENT_ALIAS[cle_unite]
        convertie = (
            nombre
            if canonique == "km/h"
            else float(Decimal(str(nombre)) * Decimal(str(FACTEURS_VENT_VERS_KMH[canonique])))
        )

    elif type_grandeur == "precipitation":
        if cle_unite not in UNITES_PRECIPITATION_ALIAS:
            return (
                False,
                None,
                (
                    f"Unité de précipitation inconnue ou non supportée : '{unite_texte}'. "
                    "Unités autorisées : mm, cm, in."
                ),
            )
        canonique = UNITES_PRECIPITATION_ALIAS[cle_unite]
        convertie = (
            nombre
            if canonique == "mm"
            else float(
                Decimal(str(nombre)) * Decimal(str(FACTEURS_PRECIPITATION_VERS_MM[canonique]))
            )
        )

    elif type_grandeur == "humidite":
        if cle_unite not in UNITES_HUMIDITE_ALIAS:
            return (
                False,
                None,
                (
                    f"Unité d'humidité inconnue ou non supportée : '{unite_texte}'. "
                    "Unité autorisée : %."
                ),
            )
        convertie = nombre

    else:
        return False, None, f"Type de grandeur inconnu : '{type_grandeur}'."

    borne_min, borne_max = BORNES_PHYSIQUES[type_grandeur]
    if convertie < borne_min or convertie > borne_max:
        return (
            False,
            None,
            (
                f"Valeur hors bornes physiques pour '{type_grandeur}' : "
                f"{convertie:.2f} (plage autorisée : [{borne_min}, {borne_max}])."
            ),
        )

    return True, convertie, None


def _nettoyer_nom_ville(ville_brute):
    """Normalise la casse et les espaces d'un nom de ville."""
    if not isinstance(ville_brute, str):
        return ""
    mots = str(ville_brute).strip().split()
    return " ".join(mot.capitalize() for mot in mots)


def _enregistrer_rejet(liste_rejets, numero_ligne, motif, ligne_brute):
    """Ajoute une entrée structurée au journal des lignes rejetées."""
    copie_brute = {}
    for cle, valeur in ligne_brute.items():
        if cle != "_numero_ligne":
            copie_brute[cle] = valeur

    liste_rejets.append(
        {
            "numero_ligne": numero_ligne,
            "motif": motif,
            "ligne_brute": copie_brute,
        }
    )


COLONNES_NORMALISEES = (
    ("temperature", "temperature_c", "°C", UNITES_TEMPERATURE_ALIAS),
    ("vent", "vent_kmh", "km/h", UNITES_VENT_ALIAS),
    ("precipitation", "precipitation_mm", "mm", UNITES_PRECIPITATION_ALIAS),
    ("humidite", "humidite_pct", "%", UNITES_HUMIDITE_ALIAS),
)


def valider_et_normaliser_donnees(lignes_brutes, date_reference=None):
    """
    Contrôle chaque ligne brute, normalise les unités, supprime les doublons
    et sépare les observations locales des prévisions externes (API).

    Règle documentée pour les doublons `(ville, date, source)` :
    la première occurrence **valide** est conservée ; toute occurrence suivante
    est rejetée et inscrite dans le journal des rejets avec le numéro de ligne
    d'origine.
    """
    limite = reference(date_reference)
    nb_lignes_incompletes = 0
    observations_par_ville = {}
    previsions_api_par_ville = {}
    rejets = []
    manquants_par_ville = {}
    cles_vues = {}
    nb_doublons = 0
    nb_obs_locales = 0
    nb_prev_api = 0
    nb_manquants_total = 0

    for position, ligne in enumerate(lignes_brutes, start=1):
        if not isinstance(ligne, dict):
            ligne = {"_ligne_invalide": ligne}
        numero_ligne = ligne.get("_numero_ligne", position)

        if "_ligne_invalide" in ligne:
            _enregistrer_rejet(
                rejets,
                numero_ligne,
                "Enregistrement non structuré (objet dictionnaire attendu).",
                ligne,
            )
            continue

        if "_tronquee" in ligne:
            _enregistrer_rejet(rejets, numero_ligne, "Ligne CSV tronquée.", ligne)
            continue
        if "_colonnes_extra" in ligne:
            _enregistrer_rejet(
                rejets,
                numero_ligne,
                "Nombre de colonnes supérieur à l'en-tête attendu.",
                ligne,
            )
            continue

        # 1. Validation de la ville
        ville = _nettoyer_nom_ville(ligne.get("ville", ""))
        if not ville:
            _enregistrer_rejet(rejets, numero_ligne, "Nom de ville manquant.", ligne)
            continue

        if len(ville) > 100 or not ville[0].isalpha() or any(ord(c) < 32 for c in ville):
            _enregistrer_rejet(rejets, numero_ligne, "Nom de ville invalide.", ligne)
            continue

        # 2. Validation stricte de la date ISO AAAA-MM-JJ
        ok_date, date_ou_motif = valider_date_iso(ligne.get("date", ""))
        if not ok_date:
            _enregistrer_rejet(rejets, numero_ligne, date_ou_motif, ligne)
            continue
        date_iso = date_ou_motif

        # 3. Validation de la source (observation_locale vs api_meteo)
        source_brute = str(ligne.get("source", "")).strip().lower()
        if source_brute == "":
            source = SOURCE_OBSERVATION_LOCALE
        elif source_brute in SOURCES_AUTORISEES:
            source = source_brute
        else:
            _enregistrer_rejet(
                rejets,
                numero_ligne,
                (
                    f"Source de données inconnue : '{source_brute}'. "
                    "Sources autorisées : observation_locale, api_meteo."
                ),
                ligne,
            )
            continue

        if source == SOURCE_OBSERVATION_LOCALE and date_iso > limite:
            _enregistrer_rejet(
                rejets, numero_ligne, f"Observation future ({date_iso}) après le {limite}.", ligne
            )
            continue

        # Une colonne déjà normalisée ne peut pas être reconvertie.
        brute = ligne
        conflit = None
        for champ, cle, unite, alias in COLONNES_NORMALISEES:
            if cle not in brute:
                continue
            if champ in brute:
                conflit = (
                    f"Deux colonnes décrivent la même mesure. Conservez seulement {champ} ou {cle}."
                )
                break
            saisie = str(brute.get("unite_" + champ) or "").strip().lower()
            if saisie and alias.get(saisie) != alias[unite.lower()]:
                conflit = f"Unité incompatible avec {cle}. Utilisez {unite} ou renommez la colonne en {champ}."
                break
            if ligne is brute:
                ligne = dict(brute)
            ligne[champ] = brute[cle]
            ligne["unite_" + champ] = unite
        if conflit:
            _enregistrer_rejet(rejets, numero_ligne, conflit, brute)
            continue

        # 4. Normalisation et contrôle des grandeurs météorologiques
        ok_temp, temp_c, err_temp = normaliser_unite(
            ligne.get("temperature", ""),
            ligne.get("unite_temperature", ""),
            "temperature",
        )
        if not ok_temp:
            _enregistrer_rejet(rejets, numero_ligne, err_temp, brute)
            continue

        ok_vent, vent_kmh, err_vent = normaliser_unite(
            ligne.get("vent", ""),
            ligne.get("unite_vent", ""),
            "vent",
        )
        if not ok_vent:
            _enregistrer_rejet(rejets, numero_ligne, err_vent, brute)
            continue

        ok_precip, precip_mm, err_precip = normaliser_unite(
            ligne.get("precipitation", ""),
            ligne.get("unite_precipitation", ""),
            "precipitation",
        )
        if not ok_precip:
            _enregistrer_rejet(rejets, numero_ligne, err_precip, brute)
            continue

        ok_hum, humidite_pct, err_hum = normaliser_unite(
            ligne.get("humidite", ""),
            ligne.get("unite_humidite", "%"),
            "humidite",
        )
        if not ok_hum:
            _enregistrer_rejet(rejets, numero_ligne, err_hum, brute)
            continue

        # 5. Champ optionnel : prévision externe de référence déjà en °C
        prev_api_brute = ligne.get("prevision_api_temp_c", "")
        prevision_api_temp_c = None
        if not est_valeur_manquante(prev_api_brute):
            ok_api, val_api, err_api = _parser_nombre_flottant(
                prev_api_brute, "prevision_api_temp_c"
            )
            if not ok_api:
                _enregistrer_rejet(rejets, numero_ligne, err_api, brute)
                continue
            bmin, bmax = BORNES_PHYSIQUES["temperature"]
            if val_api < bmin or val_api > bmax:
                _enregistrer_rejet(
                    rejets,
                    numero_ligne,
                    f"Prévision API hors bornes physiques : {val_api:.2f} °C.",
                    brute,
                )
                continue
            prevision_api_temp_c = val_api if source == SOURCE_API_METEO else None

        # 6. Détection des doublons sur (ville, date, source)
        cle_unicite = (ville.lower(), date_iso, source)
        if cle_unicite in cles_vues:
            nb_doublons += 1
            ligne_originale = cles_vues[cle_unicite]
            _enregistrer_rejet(
                rejets,
                numero_ligne,
                (
                    f"Doublon détecté pour ({ville}, {date_iso}, {source}) : "
                    f"première ligne valide conservée (ligne {ligne_originale})."
                ),
                brute,
            )
            continue
        cles_vues[cle_unicite] = numero_ligne

        # 7. Construction de l'enregistrement validé
        enregistrement = {
            "ville": ville,
            "fictive": str(ligne.get("nature", "")).strip().lower() == "fictive",
            "date": date_iso,
            "temperature_c": temp_c,
            "vent_kmh": vent_kmh,
            "precipitation_mm": precip_mm,
            "humidite_pct": humidite_pct,
            "source": source,
            "prevision_api_temp_c": prevision_api_temp_c,
            "unites_origine": {
                "temperature": str(ligne.get("unite_temperature", "")).strip(),
                "vent": str(ligne.get("unite_vent", "")).strip(),
                "precipitation": str(ligne.get("unite_precipitation", "")).strip(),
                "humidite": str(ligne.get("unite_humidite", "%")).strip(),
            },
            "numero_ligne": numero_ligne,
        }

        if any(x is None for x in (temp_c, vent_kmh, precip_mm, humidite_pct)):
            nb_lignes_incompletes += 1
        if source == SOURCE_API_METEO:
            previsions_api_par_ville.setdefault(ville, []).append(enregistrement)
            nb_prev_api += 1
        else:
            observations_par_ville.setdefault(ville, []).append(enregistrement)
            nb_obs_locales += 1

            # Recensement exact des valeurs manquantes (jamais remplacées par 0)
            champs_controles = [
                ("temperature_c", temp_c),
                ("vent_kmh", vent_kmh),
                ("precipitation_mm", precip_mm),
                ("humidite_pct", humidite_pct),
            ]
            manquants_par_ville.setdefault(ville, [])
            for nom_champ, valeur_champ in champs_controles:
                if valeur_champ is None:
                    manquants_par_ville[ville].append({"date": date_iso, "champ": nom_champ})
                    nb_manquants_total += 1

    # 8. Tri chronologique strict par ville
    for serie in observations_par_ville.values():
        serie.sort(key=lambda obs: obs["date"])
    for serie in previsions_api_par_ville.values():
        serie.sort(key=lambda obs: obs["date"])

    liste_villes = sorted(
        set(list(observations_par_ville.keys()) + list(previsions_api_par_ville.keys()))
    )

    resume = {
        "total_lues": len(lignes_brutes),
        "total_valides": nb_obs_locales + nb_prev_api,
        "nb_observations_locales": nb_obs_locales,
        "nb_previsions_api": nb_prev_api,
        "total_rejetees": len(rejets),
        "total_doublons": nb_doublons,
        "lignes_incompletes": nb_lignes_incompletes,
        "total_manquants": nb_manquants_total,
        "villes": liste_villes,
    }

    return {
        "date_reference": limite,
        "originales": lignes_brutes,
        "observations_par_ville": observations_par_ville,
        "previsions_api_par_ville": previsions_api_par_ville,
        "rejets": rejets,
        "manquants_par_ville": manquants_par_ville,
        "resume": resume,
    }
