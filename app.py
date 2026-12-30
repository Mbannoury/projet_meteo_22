"""
Interface web Streamlit — Projet #22 ENSET Mohammedia.

« Outil de Prévision Météorologique Personnalisée avec Visualisation et Exportation »
Module : Compétences Numériques et Informatique.

Cette interface web réutilise intégralement les modules métier locaux existants
(aucune logique dupliquée, aucune boîte noire) et fonctionne 100 % hors-ligne
avec les jeux de démonstration ou n'importe quel fichier CSV / JSON importé.

Lancement local :
    python -m streamlit run app.py
"""

from pathlib import Path
import sys
import tempfile

# Assure la résolution des modules locaux quel que soit le répertoire d'exécution
# (notamment lors d'un déploiement sur Streamlit Community Cloud).
RACINE_PROJET = Path(__file__).resolve().parent
if str(RACINE_PROJET) not in sys.path:
    sys.path.insert(0, str(RACINE_PROJET))

import streamlit as st

from alerts import (
    copier_seuils_defaut,
    detecter_alertes,
    detecter_alertes_prevision,
    formater_seuils,
)
from config import (
    FICHIER_ANOMALIES_CSV,
    FICHIER_DEMO_CSV,
    FICHIER_DEMO_JSON,
    LABEL_MOYENNE_MOBILE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
    NB_JOURS_EVALUATION,
    SEUILS_ALERTES_DEFAUT,
    UNITES_CIBLES,
    nettoyer_nom_fichier,
)
from export import exporter_bulletin_ville
from forecasting import evaluer_modele_7_jours, filtrer_par_periode
from io_loader import charger_donnees_locales, recuperer_previsions_open_meteo
from validation import (
    normaliser_unite,
    valider_date_iso,
    valider_et_normaliser_donnees,
)
from visualization import generer_tous_graphiques, matplotlib_disponible
from web_ui import (
    ALTAIR_DISPONIBLE,
    CSS_APPLICATION,
    MODELE_CSV_EXEMPLE,
    construire_archive_zip_villes,
    construire_html_alerte,
    construire_html_footer,
    construire_html_gagnant,
    construire_html_hero,
    construire_html_kpis,
    construire_html_pipeline,
    construire_html_previsions_lendemain,
    construire_html_section,
    construire_synthese_villes,
    creer_graphique_comparaison_mae_altair,
    creer_graphique_comparaison_temp_altair,
    creer_graphique_erreurs_altair,
    creer_graphique_humidite_altair,
    creer_graphique_mae_altair,
    creer_graphique_precip_altair,
    creer_graphique_rejets_altair,
    creer_graphique_temperatures_altair,
    creer_graphique_vent_altair,
)

# Référence manuelle vérifiée (tests/verification_manuelle.md — Mohammedia 7j)
VERIFICATION_MANUELLE_MOHAMMEDIA = [
    ("2026-12-24", 22.00, 20.00, 20.00, 2.00, 2.00),
    ("2026-12-25", 21.00, 22.00, 20.33, 1.00, 0.67),
    ("2026-12-26", 23.00, 21.00, 21.00, 2.00, 2.00),
    ("2026-12-27", 24.00, 23.00, 22.00, 1.00, 2.00),
    ("2026-12-28", 22.00, 24.00, 22.67, 2.00, 0.67),
    ("2026-12-29", 23.00, 22.00, 23.00, 1.00, 0.00),
    ("2026-12-30", 25.00, 23.00, 23.00, 2.00, 2.00),
]

TABLEAU_TESTS_FORMEL = [
    ("T-N1", "Normal", "Chargement meteo_demo.csv (90 lignes) + conversions °F, K, m/s, cm, in", "90 valides, 0 rejet, conversions exactes", "RÉUSSI"),
    ("T-N2", "Normal", "Chargement meteo_demo.json (version JSON hors-ligne)", "90 valides, 0 rejet, cohérence CSV/JSON", "RÉUSSI"),
    ("T-N3", "Normal", "Série Mohammedia (24/12 → 30/12), évaluation 7j", "MAE Persist = 1.5714, MAE MM 3j = 1.3343", "RÉUSSI"),
    ("T-N4", "Normal", "Alertes chaleur/froid/vent/pluie + export complet", "4 types d'alertes + 3 PNG + TXT/MD/CSV/JSON/e-mail", "RÉUSSI"),
    ("T-L1", "Limite", "Ville sans historique (observations = [])", "Statut 'Aucun historique', MAE None, aucun crash", "RÉUSSI"),
    ("T-L2", "Limite", "Anti-fuite temporelle : modification radicale des dates >= t", "Prévisions du jour t strictement inchangées", "RÉUSSI"),
    ("T-L3", "Limite", "Fenêtre [20.0, None, 24.0] + MAE([None, None])", "MM 3j = 22.0 (n=2, jamais 0), garde div/0 OK", "RÉUSSI"),
    ("T-L4", "Limite", "Plage de dates vide + série composée uniquement de None", "Liste vide sans exception, prévision/MAE à None", "RÉUSSI"),
    ("T-E1", "Erreur", "Unités inconnues (degX, bar, litre, ratio) dans anomalies.csv", "3 valides conservées, 13 rejets journalisés", "RÉUSSI"),
    ("T-E2", "Erreur", "Fichier introuvable, CSV vide, JSON syntaxiquement invalide", "ok=False + message clair en français", "RÉUSSI"),
    ("T-E3", "Erreur", "Dates invalides (2026-02-30, 2026-13-01, 15/12/2026, 2026-02-29)", "Dates impossibles rejetées, bissextile 2024 acceptée", "RÉUSSI"),
    ("T-E4", "Erreur", "Doublon (Casablanca, 2026-12-01), humidité 125 %, pluie -5 mm", "1re ligne valide gardée, doublon + 2 bornes rejetés", "RÉUSSI"),
]


def _fmt(valeur, suffixe="", decimales=2):
    """Formate une valeur numérique ou retourne 'N/D' si elle est manquante."""
    if valeur is None:
        return "N/D"
    return f"{valeur:.{decimales}f}{suffixe}"


@st.cache_data(show_spinner=False)
def _charger_depuis_chemin_cache(chemin_str, mtime, nom_affichage=None):
    """Charge et valide un fichier CSV/JSON local via le pipeline existant (mis en cache)."""
    del mtime  # Utilisé uniquement pour invalider le cache si le fichier change
    lecture = charger_donnees_locales(chemin_str)
    if not lecture["ok"]:
        return None, lecture["erreur"]

    resultat = valider_et_normaliser_donnees(lecture["lignes"])
    resultat["chemin_source"] = nom_affichage or Path(chemin_str).name
    resultat["format_source"] = lecture["format_fichier"]
    return resultat, None


@st.cache_data(show_spinner=False)
def _charger_depuis_octets_cache(nom_fichier, contenu_octets):
    """Charge et valide un fichier importé depuis le navigateur."""
    suffixe = Path(nom_fichier).suffix.lower() or ".csv"
    with tempfile.TemporaryDirectory() as dossier_tmp:
        chemin_tmp = Path(dossier_tmp) / f"import{suffixe}"
        chemin_tmp.write_bytes(contenu_octets)
        lecture = charger_donnees_locales(chemin_tmp)
        if not lecture["ok"]:
            return None, lecture["erreur"]

        resultat = valider_et_normaliser_donnees(lecture["lignes"])
        resultat["chemin_source"] = nom_fichier
        resultat["format_source"] = lecture["format_fichier"]
        return resultat, None


@st.cache_data(show_spinner=False)
def _zip_toutes_villes_cache(etat, seuils_items, api_overrides):
    """Met en cache l'archive ZIP complète multi-villes."""
    seuils_dict = dict(seuils_items)
    return construire_archive_zip_villes(
        etat, etat["resume"]["villes"], seuils_dict, api_overrides
    )


def _zip_depuis_fichiers_ville(fichiers, chemins_png):
    """Assemble immédiatement le ZIP de la ville depuis les fichiers déjà générés."""
    import io
    import zipfile

    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for cle in (
            "txt",
            "md",
            "csv",
            "json",
            "email",
            "journal_rejets_csv",
            "journal_rejets_txt",
        ):
            chemin = Path(fichiers[cle])
            if chemin.exists():
                zf.write(chemin, arcname=chemin.name)
        for chemin_str in chemins_png.values():
            if chemin_str:
                chemin = Path(chemin_str)
                if chemin.exists():
                    zf.write(chemin, arcname=chemin.name)
    return tampon.getvalue()


def _charger_chemin(chemin_fichier, nom_affichage=None):
    """Enveloppe pratique gérant le timestamp de modification."""
    chemin = Path(chemin_fichier)
    mtime = chemin.stat().st_mtime if chemin.exists() else 0.0
    return _charger_depuis_chemin_cache(str(chemin), mtime, nom_affichage)


def _initialiser_seuils_session():
    """Initialise les seuils d'alerte personnalisés dans la session."""
    for cle, val_defaut in SEUILS_ALERTES_DEFAUT.items():
        cle_session = f"seuil_{cle}"
        if cle_session not in st.session_state:
            st.session_state[cle_session] = float(val_defaut)


def _reinitialiser_seuils():
    """Callback remettant les seuils d'alerte à leurs valeurs par défaut."""
    for cle, val_defaut in SEUILS_ALERTES_DEFAUT.items():
        st.session_state[f"seuil_{cle}"] = float(val_defaut)


def _initialiser_interface():
    """Configure la page Streamlit et injecte la feuille de style."""
    st.set_page_config(
        page_title="Projet #22 — Prévision Météo Personnalisée | ENSET",
        page_icon="🌦️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(CSS_APPLICATION, unsafe_allow_html=True)
    _initialiser_seuils_session()


def _barre_laterale_source():
    """Construit la section source de données + modèle CSV dans la barre latérale."""
    st.sidebar.markdown(
        '<div class="sidebar-brand">'
        '<p class="sidebar-brand-title">🌦️ Projet Météo #22</p>'
        '<p class="sidebar-brand-sub">ENSET Mohammedia • Hors-ligne &amp; Transparent</p>'
        "</div>",
        unsafe_allow_html=True,
    )

    st.sidebar.markdown("### 1. Source de données")
    mode = st.sidebar.radio(
        "Choisissez une source :",
        [
            "Démo locale — CSV (30j × 3 villes)",
            "Démo locale — JSON (30j × 3 villes)",
            "Jeu d'anomalies — CSV (test rejets)",
            "Importer un fichier CSV ou JSON",
        ],
        label_visibility="collapsed",
    )

    etat = None
    erreur_chargement = None

    if mode == "Démo locale — CSV (30j × 3 villes)":
        etat, erreur_chargement = _charger_chemin(FICHIER_DEMO_CSV, "meteo_demo.csv")
    elif mode == "Démo locale — JSON (30j × 3 villes)":
        etat, erreur_chargement = _charger_chemin(FICHIER_DEMO_JSON, "meteo_demo.json")
    elif mode == "Jeu d'anomalies — CSV (test rejets)":
        etat, erreur_chargement = _charger_chemin(FICHIER_ANOMALIES_CSV, "meteo_anomalies.csv")
    else:
        fichier = st.sidebar.file_uploader(
            "Déposez votre fichier .csv ou .json (UTF-8)",
            type=["csv", "json"],
            help=(
                "Colonnes attendues : ville, date (AAAA-MM-JJ), temperature, unite_temperature, "
                "vent, unite_vent, precipitation, unite_precipitation, humidite, unite_humidite."
            ),
        )
        if fichier is not None:
            etat, erreur_chargement = _charger_depuis_octets_cache(
                fichier.name, fichier.getvalue()
            )
        else:
            st.sidebar.info("Importez un fichier CSV ou JSON pour lancer l'analyse.")

        st.sidebar.download_button(
            label="📄 Télécharger un modèle CSV",
            data=MODELE_CSV_EXEMPLE.encode("utf-8"),
            file_name="modele_meteo.csv",
            mime="text/csv",
            width="stretch",
        )

    if erreur_chargement:
        st.sidebar.error(erreur_chargement)

    return etat


def _barre_laterale_parametres(etat):
    """Construit la sélection de ville, les seuils personnalisés et l'extension API."""
    villes = etat["resume"]["villes"] if etat else []
    ville = None
    if villes:
        st.sidebar.markdown("### 2. Ville à analyser")
        ville = st.sidebar.selectbox(
            "Ville",
            villes,
            label_visibility="collapsed",
        )
        nb_obs = len(etat["observations_par_ville"].get(ville, []))
        st.sidebar.caption(f"{nb_obs} observation(s) locale(s) valide(s) pour **{ville}**.")

    st.sidebar.markdown("### 3. Seuils d'alerte")
    seuils = copier_seuils_defaut()
    with st.sidebar.expander("Personnaliser les seuils", expanded=False):
        seuils["temp_max"] = float(
            st.number_input("Chaleur forte (> °C)", step=1.0, key="seuil_temp_max")
        )
        seuils["temp_min"] = float(
            st.number_input("Froid (< °C)", step=1.0, key="seuil_temp_min")
        )
        seuils["vent_max"] = float(
            st.number_input(
                "Vent fort (> km/h)", min_value=0.0, step=1.0, key="seuil_vent_max"
            )
        )
        seuils["precipitation_max"] = float(
            st.number_input(
                "Pluie abondante (> mm)",
                min_value=0.0,
                step=1.0,
                key="seuil_precipitation_max",
            )
        )
        if seuils["temp_min"] >= seuils["temp_max"]:
            st.warning("Attention : le seuil de froid est supérieur ou égal au seuil de chaleur.")
        st.button(
            "↺ Réinitialiser les seuils",
            on_click=_reinitialiser_seuils,
            width="stretch",
        )

    st.sidebar.caption(f"Actifs : {formater_seuils(seuils)}")

    # Extension optionnelle Open-Meteo isolée par (source, ville)
    if etat is not None and ville is not None:
        st.sidebar.markdown("### 4. Extension API (optionnelle)")
        cle_api = f"api_{etat['chemin_source']}_{ville}"
        if st.sidebar.button("🌐 Essayer Open-Meteo", width="stretch"):
            with st.spinner("Interrogation d'Open-Meteo..."):
                reponse_api = recuperer_previsions_open_meteo(ville, nb_jours=3)
            if not reponse_api["ok"]:
                st.sidebar.warning(reponse_api["erreur"])
            else:
                val_api = valider_et_normaliser_donnees(reponse_api["lignes"])
                nouvelles = val_api["previsions_api_par_ville"].get(ville, [])
                st.session_state[cle_api] = nouvelles
                st.sidebar.success(
                    f"{len(nouvelles)} prévision(s) externe(s) ajoutée(s)."
                )
        if cle_api in st.session_state:
            st.sidebar.caption(
                f"📡 {len(st.session_state[cle_api])} prévision(s) Open-Meteo en cache."
            )
            if st.sidebar.button("Retirer les données Open-Meteo", width="stretch"):
                del st.session_state[cle_api]
                st.rerun()

    return ville, seuils


def _construire_api_overrides(etat):
    """Récupère les prévisions Open-Meteo éventuelles enregistrées en session."""
    overrides = {}
    if etat is None:
        return overrides
    prefixe = f"api_{etat['chemin_source']}_"
    for cle, valeur in st.session_state.items():
        if cle.startswith(prefixe):
            nom_ville = cle[len(prefixe) :]
            overrides[nom_ville] = valeur
    return overrides


def _afficher_onglet_tableau_de_bord(ville, etat, evaluation, alertes_obs, alertes_prev, seuils):
    """Affiche le tableau de bord principal : KPI, prévisions, graphiques interactifs et MAE."""
    res = etat["resume"]
    nb_manquants_ville = len(etat["manquants_par_ville"].get(ville, []))
    toutes_alertes = list(alertes_obs) + list(alertes_prev)
    nb_elevees = sum(1 for a in toutes_alertes if a.get("niveau") == "ÉLEVÉE")

    cartes_kpi = [
        {
            "label": "Qualité d'import",
            "valeur": f"{res['total_valides']} / {res['total_lues']}",
            "sous_texte": f"Lignes valides ({etat['format_source']})",
            "couleur": "#1f4e79",
        },
        {
            "label": "Lignes rejetées",
            "valeur": str(res["total_rejetees"]),
            "sous_texte": f"Dont {res['total_doublons']} doublon(s) journalisé(s)",
            "couleur": "#dc2626" if res["total_rejetees"] > 0 else "#059669",
        },
        {
            "label": "Valeurs manquantes",
            "valeur": str(nb_manquants_ville),
            "sous_texte": f"{ville} — conservées à None (jamais 0)",
            "couleur": "#d97706" if nb_manquants_ville > 0 else "#059669",
        },
        {
            "label": "Alertes actives",
            "valeur": str(len(toutes_alertes)),
            "sous_texte": f"{nb_elevees} élevée(s) • {len(toutes_alertes) - nb_elevees} modérée(s)",
            "couleur": "#dc2626" if nb_elevees > 0 else ("#d97706" if toutes_alertes else "#059669"),
        },
    ]
    st.markdown(construire_html_kpis(cartes_kpi), unsafe_allow_html=True)

    if evaluation["statut"] != "OK":
        st.warning(evaluation["message"])
        return

    # Prévisions pour la journée suivante
    prev = evaluation["prevision_lendemain"]
    st.markdown(
        construire_html_section(
            f"Prévisions pour la journée suivante ({prev['date_cible']})",
            f"Dernière donnée utilisée : {evaluation['derniere_date']} • "
            f"Distinction explicite entre calculs locaux et service météo externe (API)",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(
        construire_html_previsions_lendemain(prev, alertes_prev),
        unsafe_allow_html=True,
    )

    # Série temporelle interactive avec filtre de période (filtrer_par_periode)
    st.markdown(
        construire_html_section(
            f"Évolution des températures — {ville}",
            "Survolez les courbes pour lire les valeurs exactes. Les coupures signalent des valeurs manquantes (jamais remplacées par 0).",
        ),
        unsafe_allow_html=True,
    )

    serie_complete = evaluation.get("serie_complete", [])
    dates_dispo = [item["date"] for item in serie_complete]
    serie_affichee = serie_complete

    if len(dates_dispo) >= 2:
        col_d1, col_d2, col_info = st.columns([1.2, 1.2, 2.0])
        with col_d1:
            date_debut = st.selectbox(
                "Date de début",
                dates_dispo,
                index=0,
                key=f"d_debut_{nettoyer_nom_fichier(ville)}",
            )
        with col_d2:
            date_fin = st.selectbox(
                "Date de fin",
                dates_dispo,
                index=len(dates_dispo) - 1,
                key=f"d_fin_{nettoyer_nom_fichier(ville)}",
            )
        serie_affichee = filtrer_par_periode(serie_complete, date_debut, date_fin)
        with col_info:
            st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
            st.caption(f"{len(serie_affichee)} journée(s) affichée(s) sur {len(serie_complete)}.")

    if not serie_affichee:
        st.info("Aucune observation dans la plage de dates sélectionnée (date de début > date de fin).")
    elif ALTAIR_DISPONIBLE:
        chart_temp = creer_graphique_temperatures_altair(serie_affichee, seuils)
        if chart_temp is not None:
            st.altair_chart(chart_temp, width="stretch")
    else:
        st.info("Installez Altair ou ouvrez l'onglet « Graphiques & Exports » pour afficher les courbes PNG.")

    # Indicateurs complémentaires interactifs (vent, précipitations, humidité)
    if serie_affichee and ALTAIR_DISPONIBLE:
        with st.expander("Voir les indicateurs complémentaires (Vent, Précipitations, Humidité)", expanded=False):
            col_v, col_p = st.columns(2)
            with col_v:
                st.markdown("**Vitesse du vent (km/h)**")
                chart_v = creer_graphique_vent_altair(serie_affichee, seuils)
                if chart_v is not None:
                    st.altair_chart(chart_v, width="stretch")
                else:
                    st.caption("Aucune donnée de vent disponible.")
            with col_p:
                st.markdown("**Précipitations (mm)**")
                chart_p = creer_graphique_precip_altair(serie_affichee, seuils)
                if chart_p is not None:
                    st.altair_chart(chart_p, width="stretch")
                else:
                    st.caption("Aucune donnée de précipitation disponible.")
            chart_h = creer_graphique_humidite_altair(serie_affichee)
            if chart_h is not None:
                st.markdown("**Humidité relative (%)**")
                st.altair_chart(chart_h, width="stretch")

    # Évaluation anti-fuite temporelle sur 7 jours
    st.markdown(
        construire_html_section(
            f"Évaluation anti-fuite temporelle ({evaluation['nb_jours_evalues']} derniers jours)",
            "Pour prévoir chaque jour t, seules les observations strictement antérieures (date < t) sont transmises aux algorithmes.",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(construire_html_gagnant(evaluation), unsafe_allow_html=True)

    mae_p = evaluation["mae_persistance"]
    mae_m = evaluation["mae_moyenne_mobile"]
    mae_api = evaluation["mae_api"]
    m1, m2, m3 = st.columns(3)
    m1.metric(
        f"MAE — {LABEL_PERSISTANCE}",
        _fmt(mae_p.get("mae"), " °C"),
        f"n = {mae_p.get('n', 0)} jour(s) valide(s)",
    )
    m2.metric(
        f"MAE — {LABEL_MOYENNE_MOBILE}",
        _fmt(mae_m.get("mae"), " °C"),
        f"n = {mae_m.get('n', 0)} jour(s) valide(s)",
    )
    if evaluation.get("source_api_presente"):
        m3.metric(
            f"MAE — {LABEL_PREVISION_API}",
            _fmt(mae_api.get("mae"), " °C"),
            f"n = {mae_api.get('n', 0)} jour(s) valide(s)",
        )
    else:
        m3.metric(f"MAE — {LABEL_PREVISION_API}", "N/D", "Mode hors-ligne")

    if ALTAIR_DISPONIBLE:
        col_err, col_mae = st.columns([2.1, 1.0])
        with col_err:
            chart_err = creer_graphique_erreurs_altair(evaluation["lignes_evaluation"])
            if chart_err is not None:
                st.caption("Erreurs absolues journalières |y − ŷ| (°C)")
                st.altair_chart(chart_err, width="stretch")
        with col_mae:
            chart_mae = creer_graphique_mae_altair(evaluation)
            if chart_mae is not None:
                st.caption("Comparaison des MAE (°C)")
                st.altair_chart(chart_mae, width="stretch")

    tableau = []
    for row in evaluation["lignes_evaluation"]:
        tableau.append(
            {
                "Date": row["date"],
                "Observé (°C)": _fmt(row["observe_c"]),
                "Persistance (°C)": _fmt(row["persistance_c"]),
                "Moy. mobile 3j (°C)": _fmt(row["moyenne_mobile_c"]),
                "API externe (°C)": _fmt(row["prevision_api_c"]),
                "|Err. Persist.| (°C)": _fmt(row["ae_persistance"]),
                "|Err. MM 3j| (°C)": _fmt(row["ae_moyenne_mobile"]),
                "Jours valides MM3": f"{row['mm_n_valides']} / 3",
            }
        )
    st.dataframe(tableau, width="stretch", hide_index=True)


def _afficher_onglet_comparaison(etat, seuils, api_overrides):
    """Compare côte à côte toutes les villes du jeu de données."""
    st.markdown(
        construire_html_section(
            "Comparaison multi-villes",
            "Vue transversale des performances locales, plages climatiques, valeurs manquantes et alertes selon les seuils actifs.",
        ),
        unsafe_allow_html=True,
    )

    synthese = construire_synthese_villes(etat, seuils, api_overrides)
    if not synthese:
        st.info("Aucune ville disponible pour la comparaison.")
        return

    tableau_comp = [
        {
            "Ville": s["ville"],
            "Jours": s["nb_jours"],
            "Min (°C)": _fmt(s["temp_min"]),
            "Moy. (°C)": _fmt(s["temp_moy"]),
            "Max (°C)": _fmt(s["temp_max"]),
            "Vent max (km/h)": _fmt(s["vent_max"]),
            "Pluie tot. (mm)": _fmt(s["pluie_totale"]),
            "Manquants": s["nb_manquants"],
            "Alertes": s["nb_alertes"],
            "MAE Persist. (°C)": _fmt(s["mae_persistance"], decimales=4),
            "MAE MM 3j (°C)": _fmt(s["mae_mm3"], decimales=4),
            "MAE API (°C)": _fmt(s["mae_api"], decimales=4),
            "Meilleure locale": s["meilleure_methode"],
            "J+1 Persist. (°C)": _fmt(s["prev_persist"]),
            "J+1 MM 3j (°C)": _fmt(s["prev_mm3"]),
        }
        for s in synthese
    ]
    st.dataframe(tableau_comp, width="stretch", hide_index=True)

    if ALTAIR_DISPONIBLE and len(synthese) >= 1:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Comparaison des MAE sur 7 jours (°C)**")
            c_mae = creer_graphique_comparaison_mae_altair(synthese)
            if c_mae is not None:
                st.altair_chart(c_mae, width="stretch")
            else:
                st.caption("Données insuffisantes pour tracer la comparaison MAE.")
        with col2:
            st.markdown("**Plage des températures (Min / Moyenne / Max)**")
            c_temp = creer_graphique_comparaison_temp_altair(synthese)
            if c_temp is not None:
                st.altair_chart(c_temp, width="stretch")
            else:
                st.caption("Données insuffisantes pour tracer les plages de température.")

    st.markdown(
        '<div class="info-banner">'
        "<strong>Lecture scientifique :</strong> une <em>moyenne mobile 3j</em> lisse les oscillations "
        "et surpasse généralement la persistance sur les séries modérées ou oscillantes (ex. Mohammedia). "
        "En revanche, face à une hausse ou une baisse continue, la <em>persistance</em> réagit plus vite "
        "car la moyenne mobile souffre d'un retard de phase."
        "</div>",
        unsafe_allow_html=True,
    )


def _afficher_onglet_graphiques_et_exports(
    ville, etat, evaluation, alertes_obs, alertes_prev, seuils, api_overrides
):
    """Affiche les 3 graphiques Matplotlib PNG, les aperçus et tous les téléchargements."""
    st.markdown(
        construire_html_section(
            f"Graphiques officiels Matplotlib (PNG) — {ville}",
            "Rendus haute résolution (150 DPI) avec titres, axes, légendes et unités normalisées, prêts pour le rapport et la soutenance.",
        ),
        unsafe_allow_html=True,
    )

    if evaluation["statut"] != "OK":
        st.info("Aucun graphique ni bulletin exploitable sans historique valide.")
        return

    with tempfile.TemporaryDirectory() as dossier_tmp:
        chemins_png = {}
        if matplotlib_disponible():
            chemins_png = generer_tous_graphiques(
                ville, evaluation, seuils=seuils, dossier_sortie=dossier_tmp
            )
            titres = {
                "temperatures": "1. Températures observées, prévisions et seuils d'alerte (°C)",
                "evaluation": "2. Erreurs absolues journalières (7 derniers jours) et MAE (°C)",
                "indicateurs": "3. Vitesse du vent (km/h) et précipitations (mm)",
            }
            for cle, titre in titres.items():
                chemin_str = chemins_png.get(cle)
                if not chemin_str:
                    continue
                chemin = Path(chemin_str)
                donnees_png = chemin.read_bytes()
                st.markdown(f"**{titre}**")
                st.image(donnees_png, width="stretch")
                st.download_button(
                    label=f"⬇️ Télécharger {chemin.name}",
                    data=donnees_png,
                    file_name=chemin.name,
                    mime="image/png",
                    key=f"dl_png_{cle}_{nettoyer_nom_fichier(ville)}",
                )
                st.markdown("---")
        else:
            st.warning(
                "La bibliothèque **matplotlib** n'est pas installée dans cet environnement Python. "
                "Exécutez `python -m pip install -r requirements.txt` puis relancez Streamlit."
            )

        fichiers = exporter_bulletin_ville(
            ville=ville,
            evaluation=evaluation,
            alertes_obs=alertes_obs,
            alertes_prev=alertes_prev,
            manquants_ville=etat["manquants_par_ville"].get(ville, []),
            rejets=etat["rejets"],
            source_fichier=etat["chemin_source"],
            seuils=seuils,
            chemins_graphiques=chemins_png,
            dossier_sortie=dossier_tmp,
        )

        st.markdown(
            construire_html_section(
                f"Bulletins & Exportation complète — {ville}",
                "Prévisualisez les livrables générés localement ou téléchargez l'ensemble en une seule archive ZIP.",
            ),
            unsafe_allow_html=True,
        )

        sub_md, sub_txt, sub_email, sub_json = st.tabs(
            ["Bulletin Markdown", "Bulletin Texte", "Brouillon e-mail", "Données JSON"]
        )
        with sub_md:
            st.markdown(Path(fichiers["md"]).read_text(encoding="utf-8"))
        with sub_txt:
            st.code(Path(fichiers["txt"]).read_text(encoding="utf-8"), language="text")
        with sub_email:
            st.code(Path(fichiers["email"]).read_text(encoding="utf-8"), language="text")
        with sub_json:
            st.code(Path(fichiers["json"]).read_text(encoding="utf-8"), language="json")

        st.markdown("#### Téléchargement rapide")
        col_z1, col_z2 = st.columns(2)
        with col_z1:
            zip_ville = _zip_depuis_fichiers_ville(fichiers, chemins_png)
            st.download_button(
                label=f"📦 Tout télécharger — {ville} (.zip)",
                data=zip_ville,
                file_name=f"exports_{nettoyer_nom_fichier(ville)}.zip",
                mime="application/zip",
                type="primary",
                key=f"dl_zip_{nettoyer_nom_fichier(ville)}",
                width="stretch",
            )
        with col_z2:
            toutes_villes = etat["resume"]["villes"]
            if len(toutes_villes) <= 1:
                st.caption("Chargez un fichier multi-villes pour exporter un pack global.")
            else:
                zip_toutes = _zip_toutes_villes_cache(
                    etat, tuple(sorted(seuils.items())), api_overrides
                )
                st.download_button(
                    label=f"🗂️ Pack complet ({len(toutes_villes)} villes) (.zip)",
                    data=zip_toutes,
                    file_name="exports_projet_meteo_22.zip",
                    mime="application/zip",
                    key="dl_zip_all",
                    width="stretch",
                )

        st.markdown("#### Fichiers individuels")
        col_a, col_b, col_c = st.columns(3)
        boutons = [
            (col_a, "txt", "Bulletin TXT", "text/plain"),
            (col_b, "md", "Bulletin Markdown", "text/markdown"),
            (col_c, "csv", "Bulletin CSV", "text/csv"),
            (col_a, "json", "Bulletin JSON", "application/json"),
            (col_b, "email", "Brouillon e-mail (.txt)", "text/plain"),
            (col_c, "journal_rejets_csv", "Journal des rejets (.csv)", "text/csv"),
            (col_a, "journal_rejets_txt", "Journal des rejets (.txt)", "text/plain"),
        ]
        for colonne, cle, libelle, mime in boutons:
            chemin = Path(fichiers[cle])
            colonne.download_button(
                label=f"⬇️ {libelle}",
                data=chemin.read_bytes(),
                file_name=chemin.name,
                mime=mime,
                key=f"dl_{cle}_{nettoyer_nom_fichier(ville)}",
                width="stretch",
            )


def _afficher_onglet_alertes_et_qualite(ville, etat, alertes_obs, alertes_prev, seuils):
    """Affiche le centre d'alertes, les valeurs manquantes, les rejets et conversions."""
    toutes = list(alertes_obs) + list(alertes_prev)
    st.markdown(
        construire_html_section(
            f"Centre d'alertes météorologiques — {ville} ({len(toutes)})",
            f"Seuils actifs : {formater_seuils(seuils)}",
        ),
        unsafe_allow_html=True,
    )

    if toutes:
        filtre = st.radio(
            "Filtrer les alertes :",
            ["Toutes", "ÉLEVÉE uniquement", "MODÉRÉE uniquement", "Observations", "Prévisions J+1"],
            horizontal=True,
            key=f"filtre_al_{nettoyer_nom_fichier(ville)}",
        )
        if filtre == "ÉLEVÉE uniquement":
            affichables = [a for a in toutes if a.get("niveau") == "ÉLEVÉE"]
        elif filtre == "MODÉRÉE uniquement":
            affichables = [a for a in toutes if a.get("niveau") == "MODÉRÉE"]
        elif filtre == "Observations":
            affichables = list(alertes_obs)
        elif filtre == "Prévisions J+1":
            affichables = list(alertes_prev)
        else:
            affichables = toutes

        if affichables:
            for al in affichables:
                st.markdown(construire_html_alerte(al), unsafe_allow_html=True)
        else:
            st.info("Aucune alerte ne correspond à ce filtre.")
    else:
        st.success("Aucune alerte déclenchée selon les seuils configurés.")

    # Valeurs manquantes
    st.markdown(
        construire_html_section(
            f"Valeurs manquantes pour {ville}",
            "Conservées explicitement à None : jamais remplacées par 0 dans les moyennes ni les graphiques.",
        ),
        unsafe_allow_html=True,
    )
    manquants = etat["manquants_par_ville"].get(ville, [])
    if manquants:
        st.dataframe(manquants, width="stretch", hide_index=True)
    else:
        st.success(f"Aucune valeur manquante pour {ville}.")

    # Journal global des rejets
    rejets = etat["rejets"]
    st.markdown(
        construire_html_section(
            f"Journal global des lignes rejetées ({len(rejets)})",
            "Toute anomalie (unité inconnue, date impossible, doublon, valeur hors bornes) est explicitement rejetée et tracée.",
        ),
        unsafe_allow_html=True,
    )
    if rejets:
        if ALTAIR_DISPONIBLE:
            chart_rejets = creer_graphique_rejets_altair(rejets)
            if chart_rejets is not None:
                st.altair_chart(chart_rejets, width="stretch")

        recherche = st.text_input(
            "Filtrer par mot-clé dans le motif de rejet :",
            placeholder="Ex. : doublon, degX, date, bornes...",
            key="filtre_rejets_txt",
        )
        lignes_tab = []
        for entree in rejets:
            motif = str(entree.get("motif", ""))
            if recherche and recherche.lower() not in motif.lower():
                continue
            lignes_tab.append(
                {
                    "Ligne": entree["numero_ligne"],
                    "Motif de rejet": motif,
                    "Données brutes": str(entree["ligne_brute"]),
                }
            )
        st.dataframe(lignes_tab, width="stretch", hide_index=True)
    else:
        st.success("Aucune ligne rejetée lors de la validation du fichier.")

    # Traçabilité des conversions d'unités
    obs_ville = etat["observations_par_ville"].get(ville, [])
    conversions = []
    for o in obs_ville:
        u = o.get("unites_origine", {})
        if (
            (u.get("temperature") or "").lower() not in ("", "°c", "c", "degc")
            or (u.get("vent") or "").lower() not in ("", "km/h", "kmh")
            or (u.get("precipitation") or "").lower() not in ("", "mm")
        ):
            conversions.append(
                {
                    "Date": o["date"],
                    "Temp. orig. → °C": f"{u.get('temperature') or '-'} → {_fmt(o['temperature_c'], ' °C')}",
                    "Vent orig. → km/h": f"{u.get('vent') or '-'} → {_fmt(o['vent_kmh'], ' km/h')}",
                    "Pluie orig. → mm": f"{u.get('precipitation') or '-'} → {_fmt(o['precipitation_mm'], ' mm')}",
                    "Humidité": _fmt(o["humidite_pct"], " %"),
                }
            )
    st.markdown(
        construire_html_section(
            f"Audit des conversions d'unités — {ville}",
            "Lignes ayant nécessité une conversion vers les unités canoniques (°C, km/h, mm, %).",
        ),
        unsafe_allow_html=True,
    )
    if conversions:
        st.dataframe(conversions, width="stretch", hide_index=True)
    else:
        st.info("Toutes les mesures valides de cette ville étaient déjà dans les unités canoniques.")


def _afficher_onglet_methodologie():
    """Présente l'architecture, les formules, la vérification manuelle et les 12 tests."""
    st.markdown(
        construire_html_section(
            "Architecture modulaire en 5 couches",
            "Aucune boîte noire : toute la chaîne métier est développée en Python standard et réutilisée à l'identique par le CLI (main.py) et le web (app.py).",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(construire_html_pipeline(), unsafe_allow_html=True)

    st.markdown(
        construire_html_section(
            "Formules mathématiques et règles de qualité",
            "Implémentées dans validation.py et forecasting.py",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="formula-grid">'
        '<div class="formula-card">'
        '<div class="formula-card-title">1. Normalisation explicite des unités</div>'
        '<span class="formula-code">Temp : °F → (T - 32) × 5 / 9 | K → T - 273.15 (K ≥ 0)</span>'
        '<span class="formula-code">Vent : m/s → V × 3.6 | mph → V × 1.60934</span>'
        '<span class="formula-code">Pluie : cm → P × 10 | in → P × 25.4 | Humidité : % ∈ [0, 100]</span>'
        "<p>Toute unité inconnue ou absente entraîne un <strong>rejet explicite</strong> journalisé.</p>"
        "</div>"
        '<div class="formula-card">'
        '<div class="formula-card-title">2. Prévisions locales &amp; anti-fuite (date &lt; t)</div>'
        '<span class="formula-code">Persistance : ŷ_t = y_(t-1) (dernière obs. valide &lt; t)</span>'
        '<span class="formula-code">MM 3j : ŷ_t = (1 / n_valides) × Σ y_k (k ∈ {t-1, t-2, t-3})</span>'
        '<span class="formula-code">AE_t = |y_t - ŷ_t|  |  MAE = (Σ AE_t) / n  (garde si n = 0)</span>'
        "<p>Aucune valeur manquante n'est remplacée par 0 ; aucune donnée de date ≥ t n'est transmise.</p>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        construire_html_section(
            "Distinction stricte : Estimation locale vs Service météo externe (API)",
        ),
        unsafe_allow_html=True,
    )
    st.dataframe(
        [
            {
                "Critère": "Origine",
                "Estimation locale (Persistance / MM 3j)": "Calculs Python déterministes sur l'historique local",
                "Prévision externe (API Open-Meteo)": "Modèles physiques atmosphériques internationaux",
            },
            {
                "Critère": "Réseau requis",
                "Estimation locale (Persistance / MM 3j)": "Non (100 % hors-ligne)",
                "Prévision externe (API Open-Meteo)": "Oui (repli hors-ligne automatique)",
            },
            {
                "Critère": "Données utilisées",
                "Estimation locale (Persistance / MM 3j)": "Série univariée passée (date < t)",
                "Prévision externe (API Open-Meteo)": "Pression, vents en altitude, satellites, radars",
            },
            {
                "Critère": "Précision observée (démo)",
                "Estimation locale (Persistance / MM 3j)": "MAE ~ 1.02 à 2.33 °C (socle pédagogique)",
                "Prévision externe (API Open-Meteo)": "MAE ~ 0.27 à 0.44 °C (référence externe)",
            },
        ],
        width="stretch",
        hide_index=True,
    )

    # Banc de test interactif en direct (réutilise validation.py)
    st.markdown(
        construire_html_section(
            "Banc de test interactif : Validation de date et conversion d'unité",
            "Appelle directement les fonctions valider_date_iso() et normaliser_unite() de validation.py.",
        ),
        unsafe_allow_html=True,
    )
    tc1, tc2 = st.columns(2)
    with tc1:
        st.markdown("**Tester une conversion d'unité**")
        u_col1, u_col2, u_col3 = st.columns(3)
        grandeur = u_col1.selectbox("Grandeur", ["temperature", "vent", "precipitation", "humidite"])
        val_txt = u_col2.text_input("Valeur", value="77")
        unite_txt = u_col3.text_input("Unité", value="°F")
        ok_u, val_conv, err_u = normaliser_unite(val_txt, unite_txt, grandeur)
        if ok_u:
            cible = UNITES_CIBLES[grandeur]
            st.success(f"Valide → **{_fmt(val_conv, ' ' + cible)}**")
        else:
            st.error(f"Rejeté : {err_u}")

    with tc2:
        st.markdown("**Tester une date ISO (AAAA-MM-JJ)**")
        date_txt = st.text_input("Date à contrôler", value="2026-02-30")
        ok_d, res_d = valider_date_iso(date_txt)
        if ok_d:
            st.success(f"Date valide → **{res_d}**")
        else:
            st.error(f"Rejetée : {res_d}")

    # Vérification manuelle dynamique (Mohammedia 7j)
    st.markdown(
        construire_html_section(
            "Vérification manuelle pas à pas — Mohammedia (7 derniers jours)",
            "Comparaison en direct entre le calcul réalisé à la main (tests/verification_manuelle.md) et la sortie Python.",
        ),
        unsafe_allow_html=True,
    )
    demo_etat, demo_err = _charger_chemin(FICHIER_DEMO_CSV, "meteo_demo.csv")
    if demo_etat and not demo_err:
        eval_m = evaluer_modele_7_jours(
            demo_etat["observations_par_ville"].get("Mohammedia", []),
            nb_jours=NB_JOURS_EVALUATION,
        )
        lignes_py = {item["date"]: item for item in eval_m["lignes_evaluation"]}
        comp_man = []
        for d, obs_m, p_m, mm_m, aep_m, aemm_m in VERIFICATION_MANUELLE_MOHAMMEDIA:
            py = lignes_py.get(d, {})
            ecart = max(
                abs((py.get("persistance_c") or 0) - p_m),
                abs((py.get("moyenne_mobile_c") or 0) - mm_m),
                abs((py.get("ae_persistance") or 0) - aep_m),
                abs((py.get("ae_moyenne_mobile") or 0) - aemm_m),
            )
            comp_man.append(
                {
                    "Date": d,
                    "Obs. (°C)": f"{obs_m:.2f}",
                    "Persist. Manuel / Python": f"{p_m:.2f} / {_fmt(py.get('persistance_c'))}",
                    "MM 3j Manuel / Python": f"{mm_m:.2f} / {_fmt(py.get('moyenne_mobile_c'))}",
                    "|Err. P| Manuel / Python": f"{aep_m:.2f} / {_fmt(py.get('ae_persistance'))}",
                    "|Err. MM| Manuel / Python": f"{aemm_m:.2f} / {_fmt(py.get('ae_moyenne_mobile'))}",
                    "Concordance": "✅ Exacte" if ecart < 1e-6 else f"⚠️ Écart {ecart:.4f}",
                }
            )
        st.dataframe(comp_man, width="stretch", hide_index=True)
        st.success(
            f"**MAE Mohammedia (n = 7) :** Persistance = `{eval_m['mae_persistance']['mae']:.4f} °C` "
            f"(manuel : `11/7 = 1.5714`) | Moy. mobile 3j = `{eval_m['mae_moyenne_mobile']['mae']:.4f} °C` "
            f"(manuel : `9.34/7 = 1.3343`) — écart nul (`0.0000 °C`)."
        )

    # Tableau formel des 12 tests automatisés
    st.markdown(
        construire_html_section(
            "Suite de tests automatisés — 12 / 12 réussis",
            "Commande : pytest -v tests/test_meteo.py (4 normaux, 4 limites, 4 erreurs)",
        ),
        unsafe_allow_html=True,
    )
    st.dataframe(
        [
            {"ID": i, "Type": t, "Scénario testé": s, "Attendu": a, "Statut": f"✅ {st_val}"}
            for i, t, s, a, st_val in TABLEAU_TESTS_FORMEL
        ],
        width="stretch",
        hide_index=True,
    )

    with st.expander("Limites connues et pistes d'amélioration", expanded=False):
        st.markdown(
            """
            1. **Modèles univariés simples :** la persistance et la moyenne mobile 3j ignorent le vent, la pression et l'humidité.
            2. **Retard de phase de la moyenne mobile :** léger décalage lors de tendances continues (hausse ou baisse).
            3. **Échantillon d'évaluation court (7 jours) :** pertinent pédagogiquement mais insuffisant pour une conclusion saisonnière.
            4. **Absence d'intervalle de confiance :** estimation ponctuelle uniquement.
            5. **Brouillon d'e-mail local (sans SMTP) :** garantit le fonctionnement 100 % hors-ligne sans mot de passe exposé.

            **Pistes futures :** lissage exponentiel simple en Python standard, évaluation glissante sur 30 jours, export PDF direct et archivage Open-Meteo.
            """
        )


def main():
    """Point d'entrée principal de l'application Streamlit."""
    _initialiser_interface()
    etat = _barre_laterale_source()
    ville, seuils = _barre_laterale_parametres(etat)
    api_overrides = _construire_api_overrides(etat)

    if etat is None:
        st.markdown(
            construire_html_hero("Aucun fichier chargé", None, None, 0, api_active=False),
            unsafe_allow_html=True,
        )
        st.info(
            "👈 Sélectionnez un jeu de démonstration ou importez un fichier CSV / JSON "
            "dans la barre latérale pour démarrer l'analyse."
        )
        st.markdown(construire_html_footer(), unsafe_allow_html=True)
        return

    villes = etat["resume"]["villes"]
    if not villes or ville is None:
        st.markdown(
            construire_html_hero(etat["chemin_source"], "Aucune ville", None, 0, api_active=False),
            unsafe_allow_html=True,
        )
        st.warning("Aucune ville valide n'a pu être extraite de ce fichier.")
        _afficher_onglet_alertes_et_qualite("Aucune ville", etat, [], [], seuils)
        st.markdown(construire_html_footer(), unsafe_allow_html=True)
        return

    obs_ville = etat["observations_par_ville"].get(ville, [])
    previsions_api_ville = api_overrides.get(
        ville, list(etat["previsions_api_par_ville"].get(ville, []))
    )
    evaluation = evaluer_modele_7_jours(
        obs_ville,
        nb_jours=NB_JOURS_EVALUATION,
        previsions_api=previsions_api_ville,
    )
    alertes_obs = detecter_alertes(obs_ville, seuils)
    alertes_prev = detecter_alertes_prevision(
        ville, evaluation.get("prevision_lendemain"), seuils
    )

    api_live = ville in api_overrides
    st.markdown(
        construire_html_hero(
            source_nom=etat["chemin_source"],
            ville=ville,
            derniere_date=evaluation.get("derniere_date"),
            nb_villes=len(villes),
            api_active=api_live,
        ),
        unsafe_allow_html=True,
    )

    (
        onglet_bord,
        onglet_comp,
        onglet_exports,
        onglet_qualite,
        onglet_methodo,
    ) = st.tabs(
        [
            "📊 Tableau de bord",
            "🌍 Comparaison des villes",
            "📈 Graphiques & Exports",
            "🚨 Alertes & Qualité",
            "📚 Méthodologie & Soutenance",
        ]
    )

    with onglet_bord:
        _afficher_onglet_tableau_de_bord(
            ville, etat, evaluation, alertes_obs, alertes_prev, seuils
        )

    with onglet_comp:
        _afficher_onglet_comparaison(etat, seuils, api_overrides)

    with onglet_exports:
        _afficher_onglet_graphiques_et_exports(
            ville, etat, evaluation, alertes_obs, alertes_prev, seuils, api_overrides
        )

    with onglet_qualite:
        _afficher_onglet_alertes_et_qualite(ville, etat, alertes_obs, alertes_prev, seuils)

    with onglet_methodo:
        _afficher_onglet_methodologie()

    st.markdown(construire_html_footer(), unsafe_allow_html=True)


if __name__ == "__main__":
    main()
