"""Dernier relevé et lecture des séries."""

import streamlit as st

from ..config import (
    aujourd_hui,
)
from ..forecasting import decaler
from . import charts as graph
from . import components as c
from .commun import graphique, ouvrir, table
from ..visualization import serie_tracee

PARAMETRES = {
    "Température": ("observe", "°C"),
    "Vent": ("vent_kmh", "km/h"),
    "Pluie": ("precipitation_mm", "mm"),
    "Humidité": ("humidite_pct", "%"),
}


@st.fragment
def evolution(a):
    """Changer de courbe ne relance ni l’analyse ni le reste de la page."""
    e = a["evaluation"]
    with st.container(key="courbe"):
        t, f = st.columns([2.1, 1], vertical_alignment="center")
        grandeur = t.segmented_control(
            "Indicateur",
            list(PARAMETRES),
            default="Température",
            label_visibility="collapsed",
            required=True,
            width="stretch",
            key="indicateur",
        )
        periode = f.segmented_control(
            "Fenêtre du graphique",
            ["7 j", "14 j", "Tout"],
            default="14 j",
            label_visibility="collapsed",
            width="stretch",
            required=True,
            key="periode",
        )
        debut = (
            decaler(e["derniere_date"], 1 - int(periode.split()[0])) if periode != "Tout" else None
        )
        fin = None if grandeur == "Température" else a["derniere_date"]
        serie = serie_tracee(e, debut, fin)
        champ, unite = PARAMETRES[grandeur]
        mesures = [o[champ] for o in serie if o.get(champ) is not None]
        if grandeur == "Température":
            st.html(c.legende(serie))
            graphique(graph.creer_graphique_temperatures_altair(serie))
        else:
            seuils = st.session_state.seuils
            seuil = {"Pluie": seuils["precipitation_max"], "Vent": seuils["vent_max"]}.get(grandeur)
            st.html(c.legende_indicateur(grandeur, unite, seuil))
            graphique(graph.indicateur(serie, champ, grandeur, unite, seuil))
        if mesures:
            st.html(c.resume_serie(mesures, champ, unite))


def tableau(etat, a):
    e = a["evaluation"]
    st.html(c.observation(a))
    if e["prevision_lendemain"]["date_cible"] < aujourd_hui():
        st.caption(
            "Période passée. Les estimations portent sur le lendemain du dernier relevé de ce fichier."
        )
    gauche, droite = st.columns([2.08, 1], gap="small")
    with gauche:
        evolution(a)
    with droite, st.container(key="lendemain"):
        st.html(c.construire_html_previsions_lendemain(e["prevision_lendemain"]))
        st.button(
            "Voir le calcul",
            icon=":material/arrow_forward:",
            icon_position="right",
            on_click=ouvrir,
            args=(2,),
            key="vers_calcul",
        )
        actives = [al for al in a["toutes_alertes"] if al["date"] >= a["derniere_date"]]
        if actives:
            st.html("".join(c.construire_html_alerte(al) for al in actives))
            st.caption("Seuils personnels du dernier relevé et du lendemain.")
        else:
            absent = any(
                a["observations"][-1][cle] is None
                for cle in ("temperature_c", "vent_kmh", "precipitation_mm")
            )
            note = (
                "Contrôle partiel, certaines mesures manquent."
                if absent
                else "Dernier relevé et estimations du lendemain"
            )
            st.html(
                f'<div class="calme">{c.icone("ok", 21)}<div>Aucun seuil dépassé<small>{note}</small></div></div>'
            )
        st.button(
            "Préparer le bulletin",
            type="primary",
            icon=":material/description:",
            width="stretch",
            on_click=ouvrir,
            args=(5,),
            key="vers_bulletin",
        )
    with st.container(key="stations"):
        st.html(
            '<div class="titre">Derniers relevés par ville</div><small class="note-vent">Les barres indiquent le vent sur sept jours, à l’échelle de chaque ville.</small>'
        )
        lignes = etat["observations_par_ville"]
        if len(lignes) > 6:
            table(
                [
                    {
                        "Ville": v,
                        "Date": s[-1]["date"],
                        "Température °C": s[-1]["temperature_c"],
                        "Vent km/h": s[-1]["vent_kmh"],
                        "Pluie mm": s[-1]["precipitation_mm"],
                        "Humidité %": s[-1]["humidite_pct"],
                    }
                    for v, s in sorted(lignes.items())
                ]
            )
        else:
            for ville, observations in sorted(lignes.items()):
                with st.container(
                    key="station_" + str(observations[-1]["numero_ligne"]),
                    horizontal=True,
                    vertical_alignment="center",
                ):
                    st.button(
                        ville,
                        key=f"ouvrir_{ville}",
                        disabled=ville == a["ville"],
                        on_click=changer_ville,
                        args=(ville,),
                    )
                    st.html(c.station(observations))


def changer_ville(ville):
    s = st.session_state
    s[f"ville{s.version}"] = ville
