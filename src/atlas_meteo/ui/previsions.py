"""Calendrier de relecture et historique de la ville."""

from datetime import date

import streamlit as st

from ..config import (
    aujourd_hui,
)
from ..forecasting import decaler, filtrer_par_periode, rejouer_journee
from ..lecture import jour, quantite, temperature
from ..services import (
    recuperer_previsions_api_ville,
)
from . import charts as graph
from . import components as c
from .commun import chiffres, graphique, table


def deplacer_date(cle, pas):
    valeur = st.session_state[cle]
    if valeur:
        st.session_state[cle] = date.fromisoformat(decaler(valeur.isoformat(), pas))


def atelier(a):
    """Examiner un jour passé sans exposer la réponse avant le calcul."""
    dernier = a["derniere_date"]
    lendemain = decaler(dernier, 1)
    with st.container(key="atelier"):
        gauche, droite = st.columns([1.8, 1], vertical_alignment="center")
        gauche.html(
            '<div class="titre">Rejouer une journée</div><small>Choisissez une date pour retrouver ce qu’on pouvait prévoir la veille.</small>'
        )
        cle = f"cible_{st.session_state.version}_{a['ville']}"
        debut = date.fromisoformat(a["observations"][0]["date"])
        fin = date.fromisoformat(lendemain)
        if cle not in st.session_state:
            st.session_state[cle] = fin
        selection = st.session_state[cle] or fin
        with droite, st.container(horizontal=True, key="calendrier", vertical_alignment="center"):
            st.button(
                "Jour précédent",
                icon=":material/chevron_left:",
                key="recul",
                disabled=selection <= debut,
                on_click=deplacer_date,
                args=(cle, -1),
            )
            choix = st.date_input(
                "Jour à estimer",
                min_value=debut,
                max_value=fin,
                format="DD/MM/YYYY",
                label_visibility="collapsed",
                key=cle,
            )
            st.button(
                "Jour suivant",
                icon=":material/chevron_right:",
                key="avance",
                disabled=selection >= fin,
                on_click=deplacer_date,
                args=(cle, 1),
            )
        if not choix:
            st.info("Sélectionnez une date du calendrier.")
            return
        cible = choix.isoformat()
        calcul = rejouer_journee(a["observations"], cible)
        m = calcul["moyenne_mobile"]
        mesures = []
        for j in calcul["jours"]:
            valeur = temperature(j["valeur"])
            if j["valeur"] is None:
                valeur = "Sans mesure" if j["present"] else "Jour absent"
            mesures.append((jour(j["date"]), valeur))
        historique, prevision = st.columns([1.15, 1], gap="medium")
        prevision.html(c.construire_html_previsions_lendemain(calcul))
        with historique:
            st.html('<div class="mention">Températures des trois jours précédents</div>')
            chiffres(mesures)
        if m["n_valides"]:
            termes = " + ".join(
                f"({c.nombre(x, 2)})" if x < 0 else c.nombre(x, 2) for x in m["valeurs_utilisees"]
            )
            historique.html(
                f'<div class="formule">({termes}) ÷ {m["n_valides"]} ≈ <b>{temperature(m["valeur"])}</b></div>'
            )
            historique.caption(
                "Seules les mesures disponibles entrent dans la moyenne. L’arrondi sert à l’affichage."
            )
        if cible == lendemain:
            st.caption(
                "Pour vérifier ces estimations, choisissez une journée déjà mesurée dans le calendrier."
            )
        elif calcul["mesure"] is None:
            st.info(
                "Cette date n’a pas de température observée. On peut examiner le calcul, mais pas mesurer son erreur."
            )
        elif st.toggle(
            "Révéler la mesure et les erreurs",
            key=f"reveler_{st.session_state.version}_{a['ville']}_{cible}",
        ):
            chiffres(
                [
                    ("Observation", temperature(calcul["mesure"])),
                    ("Erreur de persistance", temperature(calcul["erreur_p"])),
                    ("Erreur de moyenne mobile", temperature(calcul["erreur_m"])),
                ]
            )
            st.caption(
                "L’erreur est la distance entre l’estimation et la mesure. Un tiret indique qu’il manque une estimation."
            )


def historique(etat, a):
    ville = a["ville"]
    s = st.session_state
    e = a["evaluation"]
    if a["observations"]:
        atelier(a)
    else:
        st.warning("Aucun historique local pour cette sélection.")
    with st.container(key="panneau"):
        st.html('<div class="titre">Open-Meteo · Prévisions externes</div>')
        st.caption(
            "Sur demande uniquement. Ces prévisions ne complètent jamais les observations et ne participent pas à la MAE."
        )
        if ville:
            col1, col2 = st.columns(2)
            if col1.button("Actualiser Open-Meteo", icon=":material/cloud_download:"):
                with st.spinner("Connexion à Open-Meteo…"):
                    reponse = recuperer_previsions_api_ville(ville)
                s.api.pop(ville, None)
                if reponse["ok"]:
                    s.api[ville] = reponse["previsions"]
                    s.jour_api = aujourd_hui()
                else:
                    st.warning(reponse["erreur"])
            if ville in s.api:
                col2.button("Retirer les prévisions", on_click=s.api.pop, args=(ville, None))
                st.caption(
                    "Récupération "
                    + s.api[ville][0]["recupere_le"]
                    + " · Données [Open-Meteo](https://open-meteo.com/)"
                )
                table(
                    [
                        {
                            "Validité": o["date"],
                            "Moyenne (°C)": o["temperature_c"],
                            "Vent max. (km/h)": o["vent_kmh"],
                            "Pluie (mm)": o["precipitation_mm"],
                            "Humidité (%)": o["humidite_pct"],
                        }
                        for o in s.api[ville]
                    ]
                )
    if not a["observations"]:
        return
    st.subheader("Retrouver un relevé")
    dates = [o["date"] for o in a["observations"]]
    col1, col2 = st.columns(2)
    debut = col1.selectbox("Début de l’affichage", dates)
    fin = col2.selectbox("Fin de l’affichage", dates, index=len(dates) - 1)
    serie = filtrer_par_periode(e["serie_complete"], debut, fin)
    if debut > fin:
        st.warning("La fin précède le début. Choisissez une date de fin plus récente.")
        return
    st.caption(quantite(len(serie), "relevé affiché", "relevés affichés"))
    table(
        [
            {
                "Date": o["date"],
                "Observation °C": o["observe"],
                "Persistance °C": o["persistance"],
                "MM 3 j °C": o["moyenne_mobile"],
                "Vent km/h": o["vent_kmh"],
                "Pluie mm": o["precipitation_mm"],
                "Humidité %": o["humidite_pct"],
            }
            for o in reversed(serie)
        ]
    )
    if serie:
        st.caption(
            "La période filtre l’affichage. Les estimations conservent leur historique antérieur."
        )
        with st.expander(
            "Vent, précipitations et humidité", key="courbes_secondaires", on_change="rerun"
        ) as autres:
            if not autres.open:
                return
            for titre, obj in [
                ("Vent et seuil de vent fort", graph.creer_graphique_vent_altair(serie, s.seuils)),
                (
                    "Pluie et seuil de précipitations",
                    graph.creer_graphique_precip_altair(serie, s.seuils),
                ),
                ("Humidité relative", graph.creer_graphique_humidite_altair(serie)),
            ]:
                st.subheader(titre)
                graphique(obj)
