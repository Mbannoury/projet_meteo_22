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

from ..services import categoriser_rejets

COULEUR_OBSERVE = "#1f4e79"
COULEUR_PERSISTANCE = "#078e87"
COULEUR_MM3 = "#8462cf"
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
            labelColor="#4d637d",
            titleColor="#0b2540",
            gridColor="#e2e8f0",
            gridDash=[2, 3],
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
            columns=2,
            titleColor="#0b2540",
            labelColor="#4d637d",
            labelFontSize=11.5,
            symbolSize=110,
            padding=10,
        )
        .configure_view(strokeWidth=0)
        .configure(background="#ffffff")
    )


def creer_graphique_temperatures_altair(serie, seuils=None):
    """Dates UTC pour éviter les décalages du navigateur. Les ruptures séparent les tracés."""
    from ..visualization import COULEURS

    if not serie:
        return None
    lignes = []
    for champ, label in zip(
        ("observe", "persistance", "moyenne_mobile", "prevision_api"), COULEURS
    ):
        segment = 0
        for item in serie:
            v = item.get(champ)
            if v is None:
                segment += 1
                continue
            lignes.append(
                {"Jour": item["date"], "Série": label, "Température": v, "segment": segment}
            )
    if not lignes:
        return None
    labels = [k for k in COULEURS if any(l["Série"] == k for l in lignes)]
    df = alt.Data(values=lignes)
    # Une même infobulle donne les valeurs du jour, y compris les courbes superposées.
    from ..lecture import jour, temperature

    resume = {}
    for point in lignes:
        iso = point["Jour"]
        resume.setdefault(iso, {"Jour": iso, "Date": jour(iso), **{k: "—" for k in labels}})
        resume[iso][point["Série"]] = temperature(point["Température"])
    axe = alt.Axis(
        format="%d/%m" if len(serie) < 365 else "%m/%Y",
        grid=False,
        domain=False,
        ticks=False,
        tickCount=min(len(serie), 7),
        labelOverlap=True,
    )
    base = alt.Chart(df).encode(
        x=alt.X("Jour:T", scale=alt.Scale(type="utc", padding=10), title="Date", axis=axe),
        y=alt.Y(
            "Température:Q",
            title="Température (°C)",
            scale=alt.Scale(zero=False, padding=14),
            axis=alt.Axis(domain=False, ticks=False, tickCount=5),
        ),
        color=alt.Color(
            "Série:N",
            title=None,
            legend=None,
            scale=alt.Scale(domain=labels, range=[COULEURS[k] for k in labels]),
        ),
        detail="segment:N",
        tooltip=[
            alt.Tooltip("Jour:N", title="Date"),
            "Série:N",
            alt.Tooltip("Température:Q", format=".2f", title="°C"),
        ],
    )
    lignes = base.mark_line(strokeCap="round", strokeWidth=2.5).encode(
        strokeDash=alt.StrokeDash(
            "Série:N",
            legend=None,
            scale=alt.Scale(domain=list(COULEURS), range=[[1, 0], [6, 4], [2, 4], [9, 3]]),
        )
    )
    points = base.mark_point(filled=True, stroke="white", strokeWidth=1.3, opacity=1).encode(
        size=alt.condition(alt.datum["Série"] == "Observation", alt.value(70), alt.value(30))
    )
    survol = alt.selection_point(
        fields=["Jour"], nearest=True, on="pointerover", clear="pointerout", empty=False
    )
    curseur = (
        alt.Chart(alt.Data(values=list(resume.values())))
        .mark_rule(color="#647f9d")
        .encode(
            x=alt.X("Jour:T", scale=alt.Scale(type="utc", padding=10), title="Date", axis=axe),
            opacity=alt.condition(survol, alt.value(0.65), alt.value(0)),
            tooltip=[alt.Tooltip(k + ":N") for k in ["Date", *labels]],
        )
        .add_params(survol)
    )
    traces = lignes + points if len(serie) <= 180 else lignes
    return _config_chart_propre((traces + curseur).properties(height=242))


def creer_graphique_erreurs_altair(lignes_eval):
    """Construit l'histogramme groupé des erreurs absolues journalières."""
    if not ALTAIR_DISPONIBLE or not lignes_eval:
        return None

    donnees = []
    for row in lignes_eval:
        for cle, nom in [
            ("ae_persistance", "Persistance (locale)"),
            ("ae_moyenne_mobile", "Moy. mobile 3j (locale)"),
        ]:
            val = row.get(cle)
            donnees.append(
                {
                    "Date": row["date"][8:] + "/" + row["date"][5:7],
                    "Date ISO": row["date"],
                    "Méthode": nom,
                    "AE (°C)": val,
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
            x=alt.X("Date:N", title="Date évaluée (JJ/MM)", axis=alt.Axis(labelAngle=0), sort=None),
            xOffset=alt.XOffset("Méthode:N", sort=domaine),
            y=alt.Y("AE (°C):Q", title="Erreur absolue (°C)"),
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
        .properties(height=220)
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
        donnees.append(
            {
                "Méthode": "Persistance\n(locale)",
                "MAE (°C)": float(p_val),
                "Couleur": COULEUR_PERSISTANCE,
            }
        )
    if m_val is not None:
        donnees.append(
            {
                "Méthode": "Moy. mobile 3j\n(locale)",
                "MAE (°C)": float(m_val),
                "Couleur": COULEUR_MM3,
            }
        )
    if a_val is not None:
        donnees.append(
            {"Méthode": "API externe\n(réf.)", "MAE (°C)": float(a_val), "Couleur": COULEUR_API}
        )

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
    return _config_chart_propre((barres + textes).properties(height=220))


def indicateur(serie, champ, nom, unite, seuil=None):
    """Les coupures correspondent à de vrais jours manquants, y compris sans ligne."""
    from ..forecasting import decaler
    from ..lecture import jour, nombre

    valeurs, segment, precedent = [], 0, None
    for o in serie:
        valeur = o.get(champ)
        if valeur is None:
            continue
        if precedent and o["date"] != decaler(precedent, 1):
            segment += 1
        precedent = o["date"]
        valeurs.append(
            {
                "Jour": precedent,
                "Date": jour(precedent),
                "Valeur": valeur,
                "segment": segment,
                "Mesure": nombre(valeur, 2) + " " + unite,
            }
        )
    if not valeurs:
        return None
    axe = alt.Axis(
        format="%d/%m" if len(serie) < 365 else "%m/%Y",
        tickCount=min(len(serie), 7),
        labelOverlap=True,
        domain=False,
        ticks=False,
        grid=False,
    )
    base = alt.Chart(alt.Data(values=valeurs)).encode(
        x=alt.X("Jour:T", scale=alt.Scale(type="utc", padding=10), axis=axe, title="Date"),
        y=alt.Y(
            "Valeur:Q",
            title=f"{nom} ({unite})",
            scale=alt.Scale(zero=champ != "humidite_pct", padding=12),
            axis=alt.Axis(tickCount=5, domain=False, ticks=False),
        ),
        tooltip=["Date:N", alt.Tooltip("Mesure:N", title=nom)],
    )
    if champ == "precipitation_mm":
        dessin = base.mark_bar(
            color="#19689d",
            size=max(2, min(25, 380 // len(serie))),
            cornerRadiusTopLeft=3,
            cornerRadiusTopRight=3,
        )
        zeros = base.transform_filter(alt.datum.Valeur == 0).mark_point(
            filled=True, size=18, color="#19689d"
        )
        dessin += zeros
    else:
        dessin = base.mark_line(color="#155d91", strokeWidth=2.4).encode(detail="segment:N")
        if len(valeurs) < 270:
            dessin += base.mark_point(
                color="#155d91", size=53, filled=True, stroke="white", strokeWidth=1, opacity=1
            )
    if seuil is not None:
        dessin += (
            alt.Chart(alt.Data(values=[{"Seuil": seuil}]))
            .mark_rule(color="#b55724", strokeDash=[6, 4])
            .encode(y="Seuil:Q")
        )
    return _config_chart_propre(dessin.properties(height=242))


def creer_graphique_vent_altair(serie, seuils):
    return indicateur(serie, "vent_kmh", "Vent", "km/h", seuils["vent_max"])


def creer_graphique_precip_altair(serie, seuils):
    return indicateur(serie, "precipitation_mm", "Pluie", "mm", seuils["precipitation_max"])


def creer_graphique_humidite_altair(serie):
    return indicateur(serie, "humidite_pct", "Humidité", "%")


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
        .properties(height=220)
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
    return _config_chart_propre((barres + points_moy).properties(height=220))


def creer_graphique_rejets_altair(rejets):
    """Construit un graphique en barres horizontales des catégories de rejets."""
    if not ALTAIR_DISPONIBLE or not rejets:
        return None

    compteurs = categoriser_rejets(rejets)
    if not compteurs:
        return None

    df = pd.DataFrame([{"Catégorie": k, "Nombre": v} for k, v in compteurs.items()])
    chart = (
        alt.Chart(df)
        .mark_bar(color="#3267a7", cornerRadiusTopRight=5, cornerRadiusBottomRight=5)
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
