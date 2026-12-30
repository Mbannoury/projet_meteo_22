"""
Contrôleur web Streamlit — Projet #22 ENSET Mohammedia.

« Outil de Prévision Météorologique Personnalisée avec Visualisation et Exportation »
Module : Compétences Numériques et Informatique.

Architecture volontairement allégée :
- `services.py`   : couche backend / orchestration métier (100 % Python standard)
- `ui/styles.py`  : feuille de style CSS responsive
- `ui/components.py` : composants HTML sécurisés
- `ui/charts.py`  : graphiques interactifs Altair
- `ui/views.py`   : rendu des 5 onglets de l'application

Lancement local :
    python -m streamlit run app.py
"""

from pathlib import Path
import sys

# Assure la résolution des modules locaux quel que soit le répertoire d'exécution
# (notamment lors d'un déploiement sur Streamlit Community Cloud).
RACINE_PROJET = Path(__file__).resolve().parent
if str(RACINE_PROJET) not in sys.path:
    sys.path.insert(0, str(RACINE_PROJET))

import streamlit as st

from alerts import copier_seuils_defaut, formater_seuils
from config import (
    FICHIER_ANOMALIES_CSV,
    FICHIER_DEMO_CSV,
    FICHIER_DEMO_JSON,
    NB_JOURS_EVALUATION,
    SEUILS_ALERTES_DEFAUT,
)
from services import (
    MODELE_CSV_EXEMPLE,
    analyser_ville,
    charger_et_valider_fichier,
    charger_et_valider_octets,
    construire_archive_zip_villes,
    construire_synthese_villes,
    preparer_pack_exports_ville,
    recuperer_previsions_api_ville,
    verifier_concordance_manuelle,
)
from ui.components import (
    construire_html_footer,
    construire_html_hero,
)
from ui.styles import CSS_APPLICATION
from ui.views import (
    afficher_onglet_alertes_et_qualite,
    afficher_onglet_comparaison,
    afficher_onglet_graphiques_et_exports,
    afficher_onglet_methodologie,
    afficher_onglet_tableau_de_bord,
)


# ---------------------------------------------------------------------------
# Couche de cache Streamlit (délègue directement à services.py)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _charger_chemin_cache(chemin_str, mtime, nom_affichage=None):
    del mtime  # Sert uniquement à invalider le cache si le fichier local est modifié
    return charger_et_valider_fichier(chemin_str, nom_affichage=nom_affichage)


@st.cache_data(show_spinner=False)
def _charger_octets_cache(nom_fichier, contenu_octets):
    return charger_et_valider_octets(nom_fichier, contenu_octets)


@st.cache_data(show_spinner=False)
def _zip_toutes_villes_cache(etat, seuils_items, api_overrides):
    return construire_archive_zip_villes(
        etat,
        etat["resume"]["villes"],
        dict(seuils_items),
        api_overrides=api_overrides,
        nb_jours=NB_JOURS_EVALUATION,
    )


@st.cache_data(show_spinner=False)
def _synthese_villes_cache(etat, seuils_items, api_overrides):
    return construire_synthese_villes(
        etat, dict(seuils_items), api_overrides=api_overrides, nb_jours=NB_JOURS_EVALUATION
    )


@st.cache_data(show_spinner=False)
def _pack_exports_ville_cache(etat, ville, seuils_items, prev_api_override):
    return preparer_pack_exports_ville(
        etat,
        ville,
        dict(seuils_items),
        previsions_api_override=prev_api_override,
        nb_jours=NB_JOURS_EVALUATION,
    )


@st.cache_data(show_spinner=False)
def _verifier_concordance_cache(chemin_str, mtime):
    del mtime
    return verifier_concordance_manuelle(chemin_str)


def _charger_chemin(chemin_fichier, nom_affichage):
    chemin = Path(chemin_fichier)
    mtime = chemin.stat().st_mtime if chemin.exists() else 0.0
    return _charger_chemin_cache(str(chemin), mtime, nom_affichage=nom_affichage)


# ---------------------------------------------------------------------------
# État de session et barre latérale
# ---------------------------------------------------------------------------
def _initialiser_seuils_session():
    for cle, valeur in SEUILS_ALERTES_DEFAUT.items():
        cle_state = f"seuil_{cle}"
        if cle_state not in st.session_state:
            st.session_state[cle_state] = float(valeur)


def _reinitialiser_seuils():
    for cle, valeur in SEUILS_ALERTES_DEFAUT.items():
        st.session_state[f"seuil_{cle}"] = float(valeur)


def _initialiser_interface():
    st.set_page_config(
        page_title="Projet #22 — Prévision Météo Personnalisée | ENSET",
        page_icon="🌦️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(CSS_APPLICATION, unsafe_allow_html=True)
    _initialiser_seuils_session()


def _barre_laterale_source():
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
            etat, erreur_chargement = _charger_octets_cache(fichier.name, fichier.getvalue())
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
    villes = etat["resume"]["villes"] if etat else []
    ville = None
    if villes:
        st.sidebar.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)
        st.sidebar.markdown("### 2. Ville à analyser")
        ville = st.sidebar.selectbox("Ville", villes, label_visibility="collapsed")
        nb_obs = len(etat["observations_par_ville"].get(ville, []))
        st.sidebar.caption(f"{nb_obs} observation(s) locale(s) valide(s) pour **{ville}**.")

    st.sidebar.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)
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
            st.number_input("Vent fort (> km/h)", min_value=0.0, step=1.0, key="seuil_vent_max")
        )
        seuils["precipitation_max"] = float(
            st.number_input(
                "Pluie abondante (> mm)", min_value=0.0, step=1.0, key="seuil_precipitation_max"
            )
        )
        if seuils["temp_min"] >= seuils["temp_max"]:
            st.warning("Attention : le seuil de froid est supérieur ou égal au seuil de chaleur.")
        st.button("↺ Réinitialiser les seuils", on_click=_reinitialiser_seuils, width="stretch")

    st.sidebar.caption(f"Actifs : {formater_seuils(seuils)}")

    if etat is not None and ville is not None:
        st.sidebar.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)
        st.sidebar.markdown("### 4. Extension API (optionnelle)")
        cle_api = f"api_{etat['chemin_source']}_{ville}"
        if st.sidebar.button("🌐 Essayer Open-Meteo", width="stretch"):
            with st.spinner("Interrogation d'Open-Meteo..."):
                res_api = recuperer_previsions_api_ville(ville, nb_jours=3)
            if not res_api["ok"]:
                st.sidebar.warning(res_api["erreur"])
            else:
                st.session_state[cle_api] = res_api["previsions"]
                st.sidebar.success(f"{len(res_api['previsions'])} prévision(s) externe(s) ajoutée(s).")

        if cle_api in st.session_state:
            st.sidebar.caption(f"📡 {len(st.session_state[cle_api])} prévision(s) Open-Meteo en cache.")
            if st.sidebar.button("Retirer les données Open-Meteo", width="stretch"):
                del st.session_state[cle_api]
                st.rerun()

    return ville, seuils


def _construire_api_overrides(etat):
    overrides = {}
    if etat is None:
        return overrides
    prefixe = f"api_{etat['chemin_source']}_"
    for cle, valeur in st.session_state.items():
        if cle.startswith(prefixe):
            overrides[cle[len(prefixe):]] = valeur
    return overrides


# ---------------------------------------------------------------------------
# Point d'entrée principal
# ---------------------------------------------------------------------------
def main():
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
        analyse_vide = analyser_ville(etat, "Aucune ville", seuils)
        afficher_onglet_alertes_et_qualite(etat, analyse_vide, seuils)
        st.markdown(construire_html_footer(), unsafe_allow_html=True)
        return

    seuils_items = tuple(sorted(seuils.items()))
    prev_api_override = api_overrides.get(ville)

    analyse = analyser_ville(
        etat,
        ville,
        seuils,
        nb_jours=NB_JOURS_EVALUATION,
        previsions_api_override=prev_api_override,
    )
    synthese = _synthese_villes_cache(etat, seuils_items, api_overrides)
    pack_exports = _pack_exports_ville_cache(etat, ville, seuils_items, prev_api_override)
    mtime_demo = FICHIER_DEMO_CSV.stat().st_mtime if FICHIER_DEMO_CSV.exists() else 0.0
    verif_manuelle = _verifier_concordance_cache(str(FICHIER_DEMO_CSV), mtime_demo)

    st.markdown(
        construire_html_hero(
            source_nom=etat["chemin_source"],
            ville=ville,
            derniere_date=analyse["derniere_date"],
            nb_villes=len(villes),
            api_active=analyse["api_active"],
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
        afficher_onglet_tableau_de_bord(etat, analyse, seuils)

    with onglet_comp:
        afficher_onglet_comparaison(synthese)

    with onglet_exports:
        afficher_onglet_graphiques_et_exports(
            etat,
            analyse,
            pack_exports,
            lambda: _zip_toutes_villes_cache(etat, seuils_items, api_overrides),
        )

    with onglet_qualite:
        afficher_onglet_alertes_et_qualite(etat, analyse, seuils)

    with onglet_methodo:
        afficher_onglet_methodologie(verif_manuelle=verif_manuelle)

    st.markdown(construire_html_footer(), unsafe_allow_html=True)


if __name__ == "__main__":
    main()
