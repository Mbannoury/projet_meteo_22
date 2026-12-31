"""Contrôles partagés entre les six vues."""

import streamlit as st

from ui import components as c


def chiffres(paires):
    st.html(c.construire_html_kpis([{"label": t, "valeur": v} for t, v in paires]))


def table(lignes):
    if lignes:
        st.dataframe(lignes, hide_index=True, width="stretch", placeholder="—")
    else:
        st.info("Aucun résultat pour cette sélection.")


def graphique(objet):
    if objet is not None:
        st.altair_chart(objet, width="stretch", theme=None)
    else:
        st.caption("Données insuffisantes pour tracer cette série.")


def telecharger(label, data, nom, mime=None, key=None):
    st.download_button(
        label,
        data,
        file_name=nom,
        mime=mime,
        key=key or "dl_" + nom,
        icon=":material/download:",
        on_click="ignore",
        width="stretch",
    )


def ouvrir(numero):
    st.session_state.page = numero
