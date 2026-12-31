"""Charger, contrôler et télécharger les relevés."""

import json
from html import escape

import streamlit as st

from ..config import (
    FICHIER_ANOMALIES_CSV,
    FICHIER_DEMO_CSV,
    FICHIER_DEMO_JSON,
)
from ..export import construire_csv_donnees_normalisees, construire_journal_csv
from ..lecture import jour, quantite
from ..services import (
    MODELE_CSV_EXEMPLE,
    categoriser_motif_rejet,
    categoriser_rejets,
    charger_et_valider_fichier,
    charger_et_valider_octets,
    filtrer_rejets,
)
from .commun import chiffres, table, telecharger


def _changer(etat):
    s = st.session_state
    s.etat = etat
    s.api = {}
    s.version += 1
    s.confirmation = "Fichier chargé. " + bilan_import(etat["resume"])
    s.pop("pack", None)
    s.pop("archive", None)
    st.rerun()


def conseil_rejet(rejet):
    conseils = {
        "Colonnes incompatibles": "Gardez une seule colonne par mesure. Si son nom contient déjà une unité, vérifiez que les valeurs sont dans cette unité.",
        "Doublon": "Comparez les deux relevés. Le premier relevé valide a été conservé.",
        "Date invalide": "Vérifiez le calendrier et écrivez la date sous la forme 2024-02-29.",
        "Unité inconnue": "Vérifiez l’unité du capteur avant de la modifier. Le motif indique les unités acceptées.",
        "Unité manquante": "Renseignez l’unité de cette mesure ou laissez la valeur vide si elle est inconnue.",
        "Valeur non numérique": "Saisissez un nombre sans unité dans la cellule de mesure.",
        "Valeur hors bornes": "Contrôlez la valeur et son unité sur le relevé d’origine.",
        "Ville manquante": "Vérifiez le nom de la ville. Il doit commencer par une lettre.",
        "Source inconnue": "Utilisez observation_locale pour un relevé effectué sur place.",
    }
    aide = conseils.get(
        categoriser_motif_rejet(rejet["motif"]), "Vérifiez cette ligne dans le fichier d’origine."
    )
    return f"Ligne {rejet['numero_ligne']} · {aide}"


def bilan_import(res):
    return (
        quantite(res["total_valides"], "ligne acceptée", "lignes acceptées")
        + " sur "
        + str(res["total_lues"])
        + "."
    )


def donnees(etat, a):
    with st.container(key="panneau"):
        st.html('<div class="titre">Choisir un fichier</div>')
        source = st.radio(
            "Source des observations",
            [
                "Démonstration CSV",
                "Démonstration JSON",
                "Fichier d’anomalies",
                "Importer CSV / JSON",
            ],
            horizontal=True,
            key="source_choisie",
            label_visibility="collapsed",
        )
        importer = source.startswith("Importer")
        if importer:
            st.caption(
                "CSV ou JSON en UTF-8. Pour Excel, le point-virgule et la virgule décimale sont acceptés. Les dates suivent le format AAAA-MM-JJ."
            )
            upload = st.file_uploader(
                "Choisir un fichier local encodé en UTF-8", type=["csv", "json"]
            )
        else:
            st.caption(
                "Jeu de contrôle fictif avec erreurs volontaires."
                if source.startswith("Fichier")
                else "90 relevés fictifs sur 30 jours à Mohammedia, Casablanca et Marrakech."
            )
        gauche, droite = st.columns(2)
        charger = gauche.button(
            "Charger et vérifier",
            icon=":material/upload_file:",
            type="primary",
            width="stretch",
            disabled=importer and upload is None,
        )
        with droite:
            telecharger(
                "Modèle CSV",
                lambda: MODELE_CSV_EXEMPLE.encode("utf-8-sig"),
                "modele_meteo.csv",
                "text/csv",
            )
        if charger:
            if importer:
                nouveau, erreur = charger_et_valider_octets(upload.name, upload.getvalue())
            else:
                chemin = {
                    "Démonstration CSV": FICHIER_DEMO_CSV,
                    "Démonstration JSON": FICHIER_DEMO_JSON,
                    "Fichier d’anomalies": FICHIER_ANOMALIES_CSV,
                }[source]
                nouveau, erreur = charger_et_valider_fichier(chemin)
            if erreur:
                st.error(erreur + " La sélection active reste inchangée.")
            else:
                _changer(nouveau)
        st.caption(
            "Le fichier d’origine reste intact. Chaque chargement remplace la sélection de cette session."
        )
    if not etat:
        return
    res = etat["resume"]
    if st.session_state.get("confirmation"):
        st.toast(st.session_state.pop("confirmation"))
    st.html(f'<div class="titre">Fichier actif · {escape(etat["chemin_source"])}</div>')
    chiffres(
        [
            ("Lues", res["total_lues"]),
            ("Acceptées", res["total_valides"]),
            ("Rejetées", res["total_rejetees"]),
            ("Dont doublons", res["total_doublons"]),
            ("Acceptées incomplètes", res["lignes_incompletes"]),
        ]
    )
    st.caption(
        quantite(res["total_manquants"], "mesure manquante", "mesures manquantes")
        + f" dans les relevés acceptés. Les observations après le {jour(etat['date_reference'])} sont écartées."
    )
    if not res["nb_observations_locales"]:
        st.warning("Aucune observation locale admissible.")
    if res["nb_previsions_api"]:
        st.info(
            "Les prévisions déclarées dans le fichier restent isolées. Leur provenance n’est pas certifiée."
        )
    original, normalise, erreurs, conversions = st.tabs(
        ["Original", "Normalisé", f"Rejets ({res['total_rejetees']})", "Conversions et lacunes"],
        key=f"apercu_import_{st.session_state.version}",
        on_change="rerun",
    )
    if original.open:
        with original:
            table(
                [
                    {k: "" if v is None else str(v) for k, v in ligne.items()}
                    for ligne in etat["originales"]
                ]
            )
    if normalise.open:
        with normalise:
            if res["nb_observations_locales"]:
                telecharger(
                    "Exporter les observations de toutes les villes",
                    lambda: construire_csv_donnees_normalisees(
                        [o for serie in etat["observations_par_ville"].values() for o in serie]
                    ),
                    "observations_normalisees.csv",
                    "text/csv",
                    key=f"normalise_{st.session_state.version}",
                )
            table(
                [
                    {
                        "Ligne": o["numero_ligne"],
                        "Ville": v,
                        "Date": o["date"],
                        "°C": o["temperature_c"],
                        "km/h": o["vent_kmh"],
                        "mm": o["precipitation_mm"],
                        "%": o["humidite_pct"],
                        "Source": o["source"],
                    }
                    for groupe in ("observations_par_ville", "previsions_api_par_ville")
                    for v, lignes in etat[groupe].items()
                    for o in lignes
                ]
            )
    if erreurs.open:
        with erreurs:
            rejets = etat["rejets"]
            if rejets:
                col1, col2 = st.columns(2)
                cat = col1.selectbox("Catégorie", ["Toutes", *categoriser_rejets(rejets)])
                mot = col2.text_input("Rechercher dans les motifs ou les données")
                filtres = filtrer_rejets(rejets, mot, cat)
                st.caption(
                    quantite(len(filtres), "ligne")
                    + f" sur {len(rejets)}. Corrigez le fichier d’origine, puis rechargez-le."
                )
                if filtres:
                    st.info(conseil_rejet(filtres[0]))
                table(
                    [
                        {
                            "Ligne": r["numero_ligne"],
                            "Ville": str(r["ligne_brute"].get("ville") or "—"),
                            "Date": str(r["ligne_brute"].get("date") or "—"),
                            "Motif": r["motif"],
                            "Données": json.dumps(r["ligne_brute"], ensure_ascii=False),
                        }
                        for r in filtres
                    ]
                )
                telecharger(
                    "Journal complet des rejets",
                    lambda: construire_journal_csv(rejets),
                    "journal_rejets.csv",
                    "text/csv",
                    key=f"journal_{st.session_state.version}",
                )
            else:
                st.caption("Aucun rejet dans ce fichier.")
    if conversions.open:
        with conversions:
            st.subheader("Conversions dans la ville sélectionnée")
            if a["conversions"]:
                table(
                    [
                        {
                            "Date": o["date"],
                            "Unité temp.": o["unite_temp_orig"],
                            "Temp. °C": o["temperature_c"],
                            "Unité vent": o["unite_vent_orig"],
                            "Vent km/h": o["vent_kmh"],
                            "Unité pluie": o["unite_precip_orig"],
                            "Pluie mm": o["precipitation_mm"],
                        }
                        for o in a["conversions"]
                    ]
                )
            else:
                st.caption("Aucune conversion nécessaire.")
            st.subheader("Mesures manquantes")
            if a["manquants"]:
                noms = {
                    "temperature_c": "Température",
                    "vent_kmh": "Vent",
                    "precipitation_mm": "Précipitations",
                    "humidite_pct": "Humidité",
                }
                table(
                    [
                        {"Date": o["date"], "Mesure": noms.get(o["champ"], o["champ"])}
                        for o in a["manquants"]
                    ]
                )
            else:
                st.caption("Aucun champ manquant.")
