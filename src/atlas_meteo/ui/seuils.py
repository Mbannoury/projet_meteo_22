"""Configurer les seuils et consulter les dépassements."""

import streamlit as st

from ..alerts import copier_seuils_defaut, formater_seuils, valider_seuils
from ..lecture import quantite
from ..services import (
    filtrer_alertes,
)
from . import components as c


def alertes(etat, a):
    s = st.session_state
    st.caption(
        "Les seuils s’appliquent à toutes les villes de la session. Ces alertes personnelles n’ont pas de valeur officielle."
    )
    reglage, apercu = st.columns([1.4, 1], gap="medium")
    with apercu, st.container(key="seuils"):
        st.html(c.etat_seuils(a, s.seuils))
    with reglage, st.form("reglages"):
        col1, col2 = st.columns(2)
        proposition = {}
        for colonne, champ, titre in [
            (col1, "temp_max", "Chaleur au-dessus de (°C)"),
            (col2, "temp_min", "Froid en dessous de (°C)"),
            (col1, "vent_max", "Vent au-dessus de (km/h)"),
            (col2, "precipitation_max", "Pluie au-dessus de (mm)"),
        ]:
            proposition[champ] = colonne.number_input(
                titre, value=float(s.seuils[champ]), step=1.0, key=f"{champ}_{s.get('edition', 0)}"
            )
        save, reset = st.columns(2)
        appliquer = save.form_submit_button("Appliquer les seuils", type="primary", width="stretch")
        defaut = reset.form_submit_button("Réinitialiser", width="stretch")
    if appliquer or defaut:
        if defaut:
            proposition = copier_seuils_defaut()
        try:
            valider_seuils(proposition)
            s.seuils = proposition
            s.edition = s.get("edition", 0) + 1
            st.rerun()
        except ValueError as exc:
            st.error(str(exc) + " Les seuils actifs sont conservés.")
    if not a["observations"]:
        st.caption("Seuils actifs · " + formater_seuils(s.seuils))
    st.subheader("Historique et estimations du lendemain")
    filtre = st.radio(
        "Afficher",
        ["Toutes", "Observations", "Prévisions J+1", "ÉLEVÉE uniquement", "MODÉRÉE uniquement"],
        horizontal=True,
        label_visibility="collapsed",
    )
    lignes = filtrer_alertes(a["alertes_obs"], a["alertes_prev"], filtre)
    st.caption(quantite(len(lignes), "alerte") + f" sur {len(a['toutes_alertes'])}")
    if not lignes:
        st.info("Aucune alerte ne correspond à cette sélection.")
    else:
        recentes = list(reversed(lignes))
        if len(recentes) > 8:
            page = st.selectbox(
                "Page de l’historique",
                range(1, (len(recentes) + 7) // 8 + 1),
                key=f"alertes_{s.version}_{a['ville']}_{filtre}",
            )
            recentes = recentes[(page - 1) * 8 : page * 8]
        st.html("".join(c.construire_html_alerte(x) for x in recentes))
