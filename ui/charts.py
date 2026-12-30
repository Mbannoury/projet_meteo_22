"""
Graphiques interactifs Altair — Projet #22 ENSET Mohammedia.

Module dédié uniquement à la visualisation web interactive. Toute la logique
de calcul et de catégorisation provient de `services.py`.
"""

try:
    import altair as alt
    import pandas as pd

    ALTAIR_DISPONIBLE = True
except ImportError:  # pragma: no cover - dépendance fournie avec streamlit
    alt = None
    pd = None
    ALTAIR_DISPONIBLE = False

from config import (
    LABEL_MOYENNE_MOBILE,
    LABEL_OBSERVATION_LOCALE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
)
from services import categoriser_rejets

COULEUR_OBSERVE = "#1f4e79"
COULEUR_PERSISTANCE = "#e67e22"
COULEUR_MM3 = "#2e8b57"
COULEUR_API = "#8e44ad"
COULEUR_CHALEUR = "#c0392b"
COULEUR_FROID = "#0284c7"
COULEUR_VENT = "#0d9488"
COULEUR_PLUIE = "#2563eb"
COULEUR_HUMIDITE = "#0ea5e9"


def _config_chart_propre(chart):
    """Applique un habillage très lisible et aéré aux graphiques Altair."""
    return (
        chart.configure_axis(
            labelColor="#1e293b",
            titleColor="#0b2540",
            gridColor="#e2e8f0",
            gridDash=[3, 3],
            domainColor="#94a3b8",
            labelFontSize=12,
            titleFontSize=12.5,
            titleFontWeight="bold",
            labelPadding=6,
            titlePadding=10,
        )
        .configure_legend(
            orient="bottom",
            direction="horizontal",
            columns=3,
            titleColor="#0b2540",
            labelColor="#1e293b",
            labelFontSize=11.5,
            symbolSize=110,
            padding=10,
        )
        .configure_view(strokeWidth=0)
    )


def creer_graphique_temperatures_altair(serie, seuils):
    """Construit la série temporelle interactive des températures (°C)."""
    if not ALTAIR_DISPONIBLE or not serie:
        return None

    lignes = []
    for item in serie:
        for cle, libelle in [
            ("observe", LABEL_OBSERVATION_LOCALE),
            ("persistance", LABEL_PERSISTANCE),
            ("moyenne_mobile", LABEL_MOYENNE_MOBILE),
            ("prevision_api", LABEL_PREVISION_API),
        ]:
            val = item.get(cle)
            if val is not None:
                lignes.append(
                    {
                        "Date": item["date"],
                        "Série": libelle,
                        "Température (°C)": float(val),
                    }
                )
            elif cle == "observe":
                lignes.append(
                    {
                        "Date": item["date"],
                        "Série": libelle,
                        "Température (°C)": None,
                    }
                )

    if not lignes:
        return None

    df = pd.DataFrame(lignes)
    series_presentes = [LABEL_OBSERVATION_LOCALE, LABEL_PERSISTANCE, LABEL_MOYENNE_MOBILE]
    couleurs = [COULEUR_OBSERVE, COULEUR_PERSISTANCE, COULEUR_MM3]
    tirets = [[], [6, 4], [4, 2, 1, 2]]

    if any(item.get("prevision_api") is not None for item in serie):
        series_presentes.append(LABEL_PREVISION_API)
        couleurs.append(COULEUR_API)
        tirets.append([2, 3])

    courbes = (
        alt.Chart(df)
        .mark_line(point=alt.OverlayMarkDef(size=48, filled=True), strokeWidth=2.6)
        .encode(
            x=alt.X("Date:T", title="Date", axis=alt.Axis(format="%d/%m")),
            y=alt.Y(
                "Température (°C):Q",
                title="Température (°C)",
                scale=alt.Scale(zero=False, padding=10),
            ),
            color=alt.Color(
                "Série:N",
                title="Séries",
                scale=alt.Scale(domain=series_presentes, range=couleurs),
            ),
            strokeDash=alt.StrokeDash(
                "Série:N",
                legend=None,
                scale=alt.Scale(domain=series_presentes, range=tirets),
            ),
            tooltip=[
                alt.Tooltip("Date:T", title="Date", format="%Y-%m-%d"),
                alt.Tooltip("Série:N", title="Série"),
                alt.Tooltip("Température (°C):Q", title="Température (°C)", format=".2f"),
            ],
        )
    )

    df_seuils = pd.DataFrame(
        [
            {"Seuil": f"Seuil chaleur ({seuils['temp_max']:.1f} °C)", "y": float(seuils["temp_max"]), "couleur": COULEUR_CHALEUR},
            {"Seuil": f"Seuil froid ({seuils['temp_min']:.1f} °C)", "y": float(seuils["temp_min"]), "couleur": COULEUR_FROID},
        ]
    )

    regles = (
        alt.Chart(df_seuils)
        .mark_rule(strokeDash=[6, 4], strokeWidth=1.5, opacity=0.85)
        .encode(
            y="y:Q",
            color=alt.Color("couleur:N", scale=None, legend=None),
            tooltip=[alt.Tooltip("Seuil:N", title="Seuil d'alerte")],
        )
    )

    etiquettes = (
        alt.Chart(df_seuils)
        .mark_text(
            align="left",
            dx=6,
            dy=-8,
            fontSize=11,
            fontWeight="bold",
            stroke="#ffffff",
            strokeWidth=3,
        )
        .encode(
            x=alt.value(8),
            y="y:Q",
            text="Seuil:N",
            color=alt.Color("couleur:N", scale=None, legend=None),
        )
    )

    chart = (courbes + regles + etiquettes).properties(height=390).interactive()
    return _config_chart_propre(chart)


def creer_graphique_erreurs_altair(lignes_eval):
    """Construit l'histogramme groupé des erreurs absolues journalières."""
    if not ALTAIR_DISPONIBLE or not lignes_eval:
        return None

    donnees = []
    for row in lignes_eval:
        for cle, nom in [
            ("ae_persistance", "Persistance (locale)"),
            ("ae_moyenne_mobile", "Moy. mobile 3j (locale)"),
            ("ae_api", "API externe (réf.)"),
        ]:
            val = row.get(cle)
            if val is not None:
                donnees.append(
                    {
                        "Date": row["date"][5:],
                        "Date ISO": row["date"],
                        "Méthode": nom,
                        "AE (°C)": float(val),
                    }
                )

    if not donnees:
        return None

    df = pd.DataFrame(donnees)
    domaine = ["Persistance (locale)", "Moy. mobile 3j (locale)"]
    couleurs = [COULEUR_PERSISTANCE, COULEUR_MM3]
    if "API externe (réf.)" in df["Méthode"].values:
        domaine.append("API externe (réf.)")
        couleurs.append(COULEUR_API)

    chart = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("Date:N", title="Date évaluée (MM-JJ)", sort=None),
            xOffset=alt.XOffset("Méthode:N", sort=domaine),
            y=alt.Y("AE (°C):Q", title="Erreur absolue |y - ŷ| (°C)"),
            color=alt.Color(
                "Méthode:N",
                title="Méthode",
                scale=alt.Scale(domain=domaine, range=couleurs),
            ),
            tooltip=[
                alt.Tooltip("Date ISO:N", title="Date"),
                alt.Tooltip("Méthode:N", title="Méthode"),
                alt.Tooltip("AE (°C):Q", title="Erreur absolue (°C)", format=".2f"),
            ],
        )
        .properties(height=300)
    )
    return _config_chart_propre(chart)


def creer_graphique_mae_altair(evaluation):
    """Construit l'histogramme récapitulatif des MAE."""
    if not ALTAIR_DISPONIBLE:
        return None

    donnees = []
    p_val = evaluation["mae_persistance"].get("mae")
    m_val = evaluation["mae_moyenne_mobile"].get("mae")
    a_val = evaluation["mae_api"].get("mae")

    if p_val is not None:
        donnees.append({"Méthode": "Persistance\n(locale)", "MAE (°C)": float(p_val), "Couleur": COULEUR_PERSISTANCE})
    if m_val is not None:
        donnees.append({"Méthode": "Moy. mobile 3j\n(locale)", "MAE (°C)": float(m_val), "Couleur": COULEUR_MM3})
    if a_val is not None:
        donnees.append({"Méthode": "API externe\n(réf.)", "MAE (°C)": float(a_val), "Couleur": COULEUR_API})

    if not donnees:
        return None

    df = pd.DataFrame(donnees)
    barres = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=48)
        .encode(
            x=alt.X("Méthode:N", title=None, sort=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("MAE (°C):Q", title="MAE (°C)"),
            color=alt.Color("Couleur:N", scale=None, legend=None),
            tooltip=[
                alt.Tooltip("Méthode:N", title="Méthode"),
                alt.Tooltip("MAE (°C):Q", title="MAE (°C)", format=".4f"),
            ],
        )
    )
    textes = (
        alt.Chart(df)
        .mark_text(dy=-8, fontSize=11.5, fontWeight="bold", color="#0f172a")
        .encode(
            x=alt.X("Méthode:N", sort=None),
            y=alt.Y("MAE (°C):Q"),
            text=alt.Text("MAE (°C):Q", format=".2f"),
        )
    )
    return _config_chart_propre((barres + textes).properties(height=300))


def creer_graphique_vent_altair(serie, seuils):
    """Construit la courbe interactive du vent (km/h) avec seuil."""
    if not ALTAIR_DISPONIBLE or not serie:
        return None

    df = pd.DataFrame(
        [{"Date": item["date"], "Vent (km/h)": item.get("vent_kmh")} for item in serie]
    )
    if df["Vent (km/h)"].dropna().empty:
        return None

    courbe = (
        alt.Chart(df)
        .mark_area(
            line={"color": COULEUR_VENT, "strokeWidth": 2.2},
            point={"color": COULEUR_VENT, "size": 36},
            color=alt.Gradient(
                gradient="linear",
                stops=[
                    alt.GradientStop(color="rgba(13, 148, 136, 0.28)", offset=0),
                    alt.GradientStop(color="rgba(13, 148, 136, 0.02)", offset=1),
                ],
                x1=1,
                x2=1,
                y1=1,
                y2=0,
            ),
        )
        .encode(
            x=alt.X("Date:T", title="Date", axis=alt.Axis(format="%d/%m")),
            y=alt.Y("Vent (km/h):Q", title="Vent (km/h)"),
            tooltip=[
                alt.Tooltip("Date:T", title="Date", format="%Y-%m-%d"),
                alt.Tooltip("Vent (km/h):Q", title="Vent (km/h)", format=".2f"),
            ],
        )
    )

    seuil_line = (
        alt.Chart(pd.DataFrame([{"y": float(seuils["vent_max"]), "label": f"Seuil vent ({seuils['vent_max']:.1f} km/h)"}]))
        .mark_rule(color=COULEUR_CHALEUR, strokeDash=[5, 4], strokeWidth=1.5)
        .encode(y="y:Q", tooltip=[alt.Tooltip("label:N", title="Seuil")])
    )
    return _config_chart_propre((courbe + seuil_line).properties(height=250))


def creer_graphique_precip_altair(serie, seuils):
    """Construit l'histogramme interactif des précipitations (mm)."""
    if not ALTAIR_DISPONIBLE or not serie:
        return None

    df = pd.DataFrame(
        [
            {"Date": item["date"], "Précipitations (mm)": item.get("precipitation_mm")}
            for item in serie
            if item.get("precipitation_mm") is not None
        ]
    )
    if df.empty:
        return None

    barres = (
        alt.Chart(df)
        .mark_bar(color=COULEUR_PLUIE, opacity=0.88, cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("Date:T", title="Date", axis=alt.Axis(format="%d/%m")),
            y=alt.Y("Précipitations (mm):Q", title="Précipitations (mm)"),
            tooltip=[
                alt.Tooltip("Date:T", title="Date", format="%Y-%m-%d"),
                alt.Tooltip("Précipitations (mm):Q", title="Cumul (mm)", format=".2f"),
            ],
        )
    )
    seuil_line = (
        alt.Chart(pd.DataFrame([{"y": float(seuils["precipitation_max"]), "label": f"Seuil pluie ({seuils['precipitation_max']:.1f} mm)"}]))
        .mark_rule(color=COULEUR_API, strokeDash=[5, 4], strokeWidth=1.5)
        .encode(y="y:Q", tooltip=[alt.Tooltip("label:N", title="Seuil")])
    )
    return _config_chart_propre((barres + seuil_line).properties(height=250))


def creer_graphique_humidite_altair(serie):
    """Construit la courbe interactive de l'humidité relative (%)."""
    if not ALTAIR_DISPONIBLE or not serie:
        return None

    df = pd.DataFrame(
        [{"Date": item["date"], "Humidité (%)": item.get("humidite_pct")} for item in serie]
    )
    if df["Humidité (%)"].dropna().empty:
        return None

    courbe = (
        alt.Chart(df)
        .mark_line(color=COULEUR_HUMIDITE, point=True, strokeWidth=2.2)
        .encode(
            x=alt.X("Date:T", title="Date", axis=alt.Axis(format="%d/%m")),
            y=alt.Y("Humidité (%):Q", title="Humidité (%)", scale=alt.Scale(domain=[0, 100])),
            tooltip=[
                alt.Tooltip("Date:T", title="Date", format="%Y-%m-%d"),
                alt.Tooltip("Humidité (%):Q", title="Humidité (%)", format=".1f"),
            ],
        )
    )
    return _config_chart_propre(courbe.properties(height=220))


def creer_graphique_comparaison_mae_altair(resume_villes):
    """Compare les MAE entre toutes les villes du jeu de données."""
    if not ALTAIR_DISPONIBLE or not resume_villes:
        return None

    lignes = []
    for item in resume_villes:
        for cle, nom in [
            ("mae_persistance", "Persistance (locale)"),
            ("mae_mm3", "Moy. mobile 3j (locale)"),
            ("mae_api", "API externe (réf.)"),
        ]:
            val = item.get(cle)
            if val is not None:
                lignes.append({"Ville": item["ville"], "Méthode": nom, "MAE (°C)": float(val)})

    if not lignes:
        return None

    df = pd.DataFrame(lignes)
    domaine = ["Persistance (locale)", "Moy. mobile 3j (locale)"]
    couleurs = [COULEUR_PERSISTANCE, COULEUR_MM3]
    if "API externe (réf.)" in df["Méthode"].values:
        domaine.append("API externe (réf.)")
        couleurs.append(COULEUR_API)

    chart = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("Ville:N", title="Ville", axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("Méthode:N", sort=domaine),
            y=alt.Y("MAE (°C):Q", title="MAE sur 7 jours (°C)"),
            color=alt.Color("Méthode:N", scale=alt.Scale(domain=domaine, range=couleurs)),
            tooltip=[
                alt.Tooltip("Ville:N", title="Ville"),
                alt.Tooltip("Méthode:N", title="Méthode"),
                alt.Tooltip("MAE (°C):Q", title="MAE (°C)", format=".4f"),
            ],
        )
        .properties(height=300)
    )
    return _config_chart_propre(chart)


def creer_graphique_comparaison_temp_altair(resume_villes):
    """Compare les températures min / moyenne / max par ville."""
    if not ALTAIR_DISPONIBLE or not resume_villes:
        return None

    lignes = [
        {
            "Ville": item["ville"],
            "Min (°C)": item["temp_min"],
            "Moy. (°C)": item["temp_moy"],
            "Max (°C)": item["temp_max"],
        }
        for item in resume_villes
        if item.get("temp_min") is not None and item.get("temp_max") is not None
    ]
    if not lignes:
        return None

    df = pd.DataFrame(lignes)
    barres = (
        alt.Chart(df)
        .mark_bar(size=20, cornerRadius=6, color="#93c5fd")
        .encode(
            x=alt.X("Ville:N", title="Ville", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Min (°C):Q", title="Plage de température (°C)"),
            y2="Max (°C):Q",
            tooltip=[
                alt.Tooltip("Ville:N", title="Ville"),
                alt.Tooltip("Min (°C):Q", format=".2f"),
                alt.Tooltip("Moy. (°C):Q", format=".2f"),
                alt.Tooltip("Max (°C):Q", format=".2f"),
            ],
        )
    )
    points_moy = (
        alt.Chart(df)
        .mark_point(size=130, filled=True, color=COULEUR_OBSERVE)
        .encode(
            x=alt.X("Ville:N"),
            y=alt.Y("Moy. (°C):Q"),
            tooltip=[
                alt.Tooltip("Ville:N", title="Ville"),
                alt.Tooltip("Moy. (°C):Q", title="Temp. moyenne (°C)", format=".2f"),
            ],
        )
    )
    return _config_chart_propre((barres + points_moy).properties(height=300))


def creer_graphique_rejets_altair(rejets):
    """Construit un graphique en barres horizontales des catégories de rejets."""
    if not ALTAIR_DISPONIBLE or not rejets:
        return None

    compteurs = categoriser_rejets(rejets)
    if not compteurs:
        return None

    df = pd.DataFrame(
        [{"Catégorie": k, "Nombre": v} for k, v in compteurs.items()]
    )
    chart = (
        alt.Chart(df)
        .mark_bar(color="#dc2626", cornerRadiusTopRight=5, cornerRadiusBottomRight=5)
        .encode(
            y=alt.Y("Catégorie:N", sort="-x", title=None),
            x=alt.X("Nombre:Q", title="Lignes rejetées", axis=alt.Axis(tickMinStep=1)),
            tooltip=[
                alt.Tooltip("Catégorie:N", title="Catégorie"),
                alt.Tooltip("Nombre:Q", title="Occurrences"),
            ],
        )
        .properties(height=max(160, len(df) * 34))
    )
    return _config_chart_propre(chart)
