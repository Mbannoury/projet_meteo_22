"""Atlas Météo. La navigation et les données sont propres à chaque session."""

from html import escape

import streamlit as st

from .alerts import copier_seuils_defaut
from .config import FICHIER_DEMO_CSV, aujourd_hui
from .services import analyser_ville, charger_et_valider_fichier
from .ui import views
from .ui.components import icone
from .ui.styles import CSS_APPLICATION

PAGES = [
    ("Aperçu", "Tableau de bord", views.tableau),
    ("Données", "Données et importation", views.donnees),
    ("Prévisions", "Prévisions et historique", views.historique),
    ("Évaluation", "Évaluation des méthodes", views.comparaison),
    ("Alertes", "Alertes personnelles", views.alertes),
    ("Bulletins", "Bulletins et exports", views.rapports),
]


def navigation(s, villes):
    ville = None
    with st.container(key="entete", horizontal=True, vertical_alignment="center"):
        st.html(f'<div class="marque">{icone("atlas", 38)}Atlas Météo</div>')
        with st.container(key="navigation", horizontal=True, vertical_alignment="center"):
            for i, (nom, _, _) in enumerate(PAGES):
                st.button(
                    nom,
                    key=f"nav{i}",
                    type="primary" if s.page == i else "secondary",
                    on_click=views.ouvrir,
                    args=(i,),
                )
        with st.container(key="localite"):
            if villes:
                cle = f"ville{s.version}"
                if cle not in s:
                    s[cle] = "Mohammedia" if "Mohammedia" in villes else villes[0]
                ville = st.selectbox("Ville", villes, label_visibility="collapsed", key=cle)
            else:
                st.caption("Aucune ville disponible")
    return ville


def analyse_session(s, ville):
    # Une seule ville conservée. Les autres sessions n’accèdent jamais à cet historique.
    previsions = s.api.get(ville)
    cle = (s.version, ville, tuple(sorted(s.seuils.items())), previsions)
    if s.get("cle_analyse") != cle:
        s.analyse = analyser_ville(s.etat, ville, s.seuils, previsions_api_override=previsions)
        s.cle_analyse = cle
    return s.analyse


def main():
    st.set_page_config(page_title="Atlas Météo", layout="wide", initial_sidebar_state="collapsed")
    st.html(CSS_APPLICATION)
    s = st.session_state
    if "etat" not in s:
        s.page, s.version = 0, 0
        s.seuils = copier_seuils_defaut()
        s.api = {}
        s.etat, erreur = charger_et_valider_fichier(FICHIER_DEMO_CSV)
        if erreur:
            s.page = 1
            st.error(erreur)
    etat = s.etat
    if s.api and s.get("jour_api") != aujourd_hui():
        s.api = {}
    villes = etat["resume"]["villes"] if etat else []
    ville = navigation(s, villes)
    a = analyse_session(s, ville)
    _, titre, vue = PAGES[s.page]
    if s.page != 0:
        demo = etat and (etat["fictive"] if s.page in (1, 3) else a["evaluation"]["fictive"])
        badge = '<span class="demo">Données fictives</span>' if demo else ""
        st.html(f'<div class="page" role="heading" aria-level="1">{titre}{badge}</div>')
    if s.page in (1, 2, 4) or a["observations"]:
        vue(etat, a)
    else:
        st.info(
            "Aucun historique local valide. Vérifiez les lignes rejetées ou choisissez un autre fichier."
        )
        st.button("Ouvrir les données", on_click=views.ouvrir, args=(1,))
    if etat:
        source = escape(etat["chemin_source"])
        st.html(
            f'<footer class="pied"><span>{icone("source", 15)} {source} · {len(villes)} {"villes" if len(villes) > 1 else "ville"}</span><span>ENSET Mohammedia · Projet 22</span></footer>'
        )


if __name__ == "__main__":
    main()
