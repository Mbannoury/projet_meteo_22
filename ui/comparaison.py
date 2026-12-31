"""Comparer les méthodes sur leurs jours communs."""

import streamlit as st

from lecture import conclusion, temperature
from services import (
    construire_synthese_villes,
)
from ui import charts as graph
from ui import components as c
from ui.commun import chiffres, graphique, table


def comparaison(etat, a):
    e = a["evaluation"]
    chiffres(
        [
            ("MAE · Persistance", temperature(e["mae_persistance"]["mae"])),
            ("MAE · Moyenne mobile", temperature(e["mae_moyenne_mobile"]["mae"])),
            ("Jours communs", f"{e['nb_jours_evalues']} / 7"),
        ]
    )
    if e["nb_jours_evalues"]:
        st.write(conclusion(e))
    else:
        st.warning(conclusion(e))
    st.caption(
        "La MAE est la moyenne des écarts en valeur absolue. Plus elle est petite, plus les estimations se rapprochent des mesures sur cette période. Le classement peut changer la semaine suivante."
    )
    if any(l["ae_persistance"] is not None for l in e["lignes_evaluation"]):
        with st.container(key="panneau"):
            st.subheader("Erreurs absolues par jour")
            graphique(graph.creer_graphique_erreurs_altair(e["lignes_evaluation"]))
    st.subheader("Détail des sept jours calendaires")
    st.caption(
        "Températures et erreurs en °C. Les jours sans paire commune restent visibles et sont exclus des deux moyennes."
    )
    table(
        [
            {
                "Date": l["date"],
                "Mesure": c.nombre(l["observe_c"], 2),
                "Persistance": c.nombre(l["persistance_c"], 2),
                "Moyenne": c.nombre(l["moyenne_mobile_c"], 2),
                "n / 3": f"{l['mm_n_valides']} / 3",
                "Erreur P": c.nombre(l["ae_persistance"], 2),
                "Erreur MM": c.nombre(l["ae_moyenne_mobile"], 2),
                "Comparaison": l["motif"],
            }
            for l in e["lignes_evaluation"]
        ]
    )
    with st.expander("Quelles dates ont servi au calcul ?"):
        table(
            [
                {
                    "Jour estimé": l["date"],
                    "Persistance": l["persistance_date_ref"] or "—",
                    "Moyenne mobile": ", ".join(l["mm_dates_utilisees"]) or "—",
                }
                for l in e["lignes_evaluation"]
            ]
        )
    st.subheader("Comparaison des villes")
    synthese = construire_synthese_villes(etat, st.session_state.seuils)
    table(
        [
            {
                "Ville": v["ville"],
                "Fin": v["fin"],
                "Jours communs": v["n"],
                "MAE persistance °C": c.nombre(v["mae_persistance"], 2),
                "MAE MM °C": c.nombre(v["mae_mm3"], 2),
                "MAE la plus faible": v["meilleure_methode"].replace("Estimation locale — ", ""),
                "Min °C": v["temp_min"],
                "Max °C": v["temp_max"],
                "Complétude %": c.nombre(v["taux_completude_pct"]),
            }
            for v in synthese
        ]
    )
    if len(synthese) > 1:
        st.subheader("MAE des méthodes locales par ville")
        graphique(graph.creer_graphique_comparaison_mae_altair(synthese))
