"""
Module de visualisation graphique (Matplotlib, backend non interactif).

L'import de `matplotlib` est volontairement paresseux (effectué uniquement lors
du rendu d'un graphique) afin que le reste de l'application (validation,
prévisions, alertes, export TXT/MD/CSV/JSON) reste utilisable même si
`matplotlib` n'est pas encore installé dans l'environnement actif.

Génère 3 graphiques PNG clairs en français :
1. Série temporelle des températures (°C) : observé, persistance, moyenne mobile 3j,
   prévision externe API (si présente) et seuils d'alerte chaleur/froid.
2. Comparaison des erreurs absolues journalières (°C) sur les 7 derniers jours
   et synthèse des MAE (Persistance vs Moyenne mobile 3j).
3. Indicateurs complémentaires : vent (km/h) et précipitations (mm) avec seuils.
"""

import itertools
import os
import tempfile
from pathlib import Path

from .config import (
    EXPORTS_DIR,
    SEUILS_ALERTES_DEFAUT,
    nettoyer_nom_fichier,  # Ré-exporté pour compatibilité ascendante
)

__all__ = [
    "generer_graphique_evaluation",
    "generer_graphique_indicateurs",
    "generer_graphique_temperatures",
    "generer_tous_graphiques",
    "matplotlib_disponible",
    "nettoyer_nom_fichier",
]


def _charger_pyplot():
    """Importe matplotlib.pyplot avec un dossier de cache inscriptible et backend Agg."""
    if "MPLCONFIGDIR" not in os.environ:
        cache_dir = Path(tempfile.gettempdir()) / "matplotlib_projet_meteo_22"
        try:
            cache_dir.mkdir(parents=True, exist_ok=True)
            os.environ["MPLCONFIGDIR"] = str(cache_dir)
        except OSError:
            pass

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        return plt
    except ImportError:
        return None


def matplotlib_disponible():
    """Indique si la bibliothèque matplotlib est importable dans l'environnement."""
    return _charger_pyplot() is not None


def _valeur_pour_plot(valeur):
    """Convertit None en NaN pour laisser une coupure visible sur la courbe."""
    return float("nan") if valeur is None else float(valeur)


COULEURS = {
    "Observation": "#175bc2",
    "Persistance": "#078e87",
    "Moyenne mobile": "#8462cf",
    "Open-Meteo": "#45576e",
}


def serie_tracee(evaluation, debut=None, fin=None):
    """Utilise les vraies dates. Insère une coupure à chaque discontinuité."""
    from .forecasting import decaler

    serie = {
        o["date"]: dict(o)
        for o in evaluation["serie_complete"]
        if (not debut or o["date"] >= debut) and (not fin or o["date"] <= fin)
    }
    p = evaluation["prevision_lendemain"]
    if p and (not fin or p["date_cible"] <= fin) and (not debut or p["date_cible"] >= debut):
        serie[p["date_cible"]] = {
            "date": p["date_cible"],
            "persistance": p["persistance"]["valeur"],
            "moyenne_mobile": p["moyenne_mobile"]["valeur"],
        }
    for o in evaluation["externes"]:
        j = o["date"]
        if (not debut or j >= debut) and (not fin or j <= fin):
            serie.setdefault(j, {"date": j})["prevision_api"] = o["temperature_c"]
    jours = sorted(serie)
    for j, suiv in itertools.pairwise(jours):
        lendemain = decaler(j, 1)
        if lendemain != suiv:
            serie[lendemain] = {"date": lendemain}
    return [serie[j] for j in sorted(serie)]


def _sauver(plt, fig, dossier, ville, nom, titre, evaluation):
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    fichier = dossier / f"graphique_{nom}_{nettoyer_nom_fichier(ville)}.png"
    nature = "observations fictives" if evaluation.get("fictive") else "observations locales"
    fig.suptitle(
        f"{titre}   /   {ville} · {nature}",
        fontsize=13,
        color="#123660",
        weight="bold",
        parse_math=False,
        wrap=True,
    )
    for ax in fig.axes:
        ax.spines[["right", "top", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#c4cfdf")
        ax.grid(axis="y", color="#dee7f1")
        ax.set_axisbelow(True)
        ax.tick_params(colors="#345372", length=0, pad=8)
        ax.legend(
            loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3, frameon=False, fontsize=9
        )
    fig.tight_layout(pad=1.6)
    fig.savefig(fichier, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return str(fichier)


def _dates(ax, serie):
    from datetime import date

    import matplotlib.dates as mdates

    dates = [date.fromisoformat(o["date"]) for o in serie]
    pas = max(1, (len(dates) + 9) // 10)
    ax.set_xticks(dates[::pas])
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m/%y"))
    ax.set_xlabel("Date", labelpad=6)
    return dates


def generer_graphique_temperatures(ville, evaluation, seuils=None, dossier_sortie=EXPORTS_DIR):
    plt = _charger_pyplot()
    if not plt or not evaluation["serie_complete"]:
        return None
    fig, ax = plt.subplots(figsize=(11, 5))
    serie = serie_tracee(evaluation)
    x = _dates(ax, serie)
    for champ, nom, style in (
        ("observe", "Observation", "-"),
        ("persistance", "Persistance", "--"),
        ("moyenne_mobile", "Moyenne mobile", "-."),
        ("prevision_api", "Open-Meteo", ":"),
    ):
        if champ == "prevision_api" and not evaluation["externes"]:
            continue
        y = [_valeur_pour_plot(row.get(champ)) for row in serie]
        ax.plot(x, y, style, color=COULEURS[nom], label=nom, linewidth=2, marker="o", markersize=3)
    for cle, libelle in (("temp_max", "Chaleur"), ("temp_min", "Froid")):
        valeur = (seuils or SEUILS_ALERTES_DEFAUT)[cle]
        if ax.get_ylim()[0] <= valeur <= ax.get_ylim()[1]:
            ax.axhline(valeur, linestyle=":", color="#c45714", label=f"{libelle} {valeur:g} °C")
    ax.set_ylabel("Température (°C)")
    return _sauver(
        plt, fig, dossier_sortie, ville, "temperatures", "Températures et estimations", evaluation
    )


def generer_graphique_evaluation(ville, evaluation, dossier_sortie=EXPORTS_DIR):
    plt = _charger_pyplot()
    lignes = evaluation["lignes_evaluation"]
    if not plt or not lignes:
        return None
    fig, ax = plt.subplots(figsize=(11, 5))
    for decalage, cle, nom in [
        (-0.19, "persistance", "Persistance"),
        (0.19, "moyenne_mobile", "Moyenne mobile"),
    ]:
        y = [_valeur_pour_plot(r["ae_" + cle]) for r in lignes]
        x = [i + decalage for i in range(len(y))]
        m = evaluation["mae_" + cle]
        mae = f"{m['mae']:.2f} °C" if m["n"] else "N/D"
        barres = ax.bar(x, y, 0.35, color=COULEURS[nom], label=f"{nom} · MAE {mae} (n={m['n']})")
        ax.bar_label(barres, fmt="%.2f", padding=4, fontsize=9)
        for i, r in enumerate(lignes):
            if r["ae_" + cle] is None:
                ax.text(x[i], 0, "N/D", fontsize=8, ha="center", va="bottom")
    ax.set_ylim(0, max(0.1, ax.get_ylim()[1] * 1.15))
    ax.set_xticks(range(len(lignes)), [r["date"][8:] + "/" + r["date"][5:7] for r in lignes])
    ax.set_xlabel("Date évaluée (JJ/MM)")
    ax.set_ylabel("Erreur absolue (°C)")
    return _sauver(
        plt, fig, dossier_sortie, ville, "evaluation", "Erreurs absolues par jour", evaluation
    )


def generer_graphique_indicateurs(ville, evaluation, seuils=None, dossier_sortie=EXPORTS_DIR):
    plt = _charger_pyplot()
    if not plt or not evaluation["serie_complete"]:
        return None
    actifs = seuils or SEUILS_ALERTES_DEFAUT
    fig, axes = plt.subplots(2, 1, figsize=(11, 7))
    serie = serie_tracee(evaluation, fin=evaluation["derniere_date"])
    for ax, champ, nom, cle, unite in [
        (axes[0], "vent_kmh", "Vent", "vent_max", "km/h"),
        (axes[1], "precipitation_mm", "Précipitations", "precipitation_max", "mm"),
    ]:
        x = _dates(ax, serie)
        y = [_valeur_pour_plot(r.get(champ)) for r in serie]
        if champ == "vent_kmh":
            ax.plot(x, y, "o-", markersize=3, color="#078e87", label=nom)
        else:
            ax.bar(x, y, color="#175bc2", label=nom)
        ax.axhline(
            actifs[cle], linestyle=":", color="#bc5016", label=f"Seuil {actifs[cle]:g} {unite}"
        )
        ax.set_ylabel(f"{nom} ({unite})")
    return _sauver(
        plt, fig, dossier_sortie, ville, "indicateurs", "Vent et précipitations", evaluation
    )


def generer_tous_graphiques(ville, evaluation, seuils=None, dossier_sortie=EXPORTS_DIR):
    return {
        "temperatures": generer_graphique_temperatures(ville, evaluation, seuils, dossier_sortie),
        "evaluation": generer_graphique_evaluation(ville, evaluation, dossier_sortie),
        "indicateurs": generer_graphique_indicateurs(ville, evaluation, seuils, dossier_sortie),
    }
