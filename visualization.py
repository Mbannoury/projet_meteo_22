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

import os
from pathlib import Path
import tempfile

from config import (
    EXPORTS_DIR,
    LABEL_MOYENNE_MOBILE,
    LABEL_OBSERVATION_LOCALE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
    SEUILS_ALERTES_DEFAUT,
    nettoyer_nom_fichier,  # Ré-exporté pour compatibilité ascendante
)

__all__ = [
    "nettoyer_nom_fichier",
    "matplotlib_disponible",
    "generer_graphique_temperatures",
    "generer_graphique_evaluation",
    "generer_graphique_indicateurs",
    "generer_tous_graphiques",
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


def _dates_courtes(dates_iso):
    """Formate AAAA-MM-JJ en JJ/MM pour une lecture aisée sur l'axe X."""
    etiquettes = []
    for date_str in dates_iso:
        morceaux = date_str.split("-")
        if len(morceaux) == 3:
            etiquettes.append(f"{morceaux[2]}/{morceaux[1]}")
        else:
            etiquettes.append(date_str)
    return etiquettes


def generer_graphique_temperatures(ville, evaluation, seuils=None, dossier_sortie=EXPORTS_DIR):
    """Génère la série temporelle des températures (°C) avec prévisions et seuils."""
    serie = evaluation.get("serie_complete", [])
    if not serie:
        return None

    plt = _charger_pyplot()
    if plt is None:
        return None

    actifs = seuils if seuils is not None else SEUILS_ALERTES_DEFAUT
    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"graphique_temperatures_{nettoyer_nom_fichier(ville)}.png"

    dates = [item["date"] for item in serie]
    indices = list(range(len(dates)))
    etiquettes = _dates_courtes(dates)

    observe = [_valeur_pour_plot(item["observe"]) for item in serie]
    persistance = [_valeur_pour_plot(item["persistance"]) for item in serie]
    moyenne_mobile = [_valeur_pour_plot(item["moyenne_mobile"]) for item in serie]
    api_vals = [_valeur_pour_plot(item["prevision_api"]) for item in serie]
    a_api = any(item["prevision_api"] is not None for item in serie)

    fig, ax = plt.subplots(figsize=(11.5, 5.5))
    ax.plot(
        indices,
        observe,
        color="#1f4e79",
        marker="o",
        markersize=4.5,
        linewidth=2.0,
        label=f"{LABEL_OBSERVATION_LOCALE} (°C)",
    )
    ax.plot(
        indices,
        persistance,
        color="#e67e22",
        linestyle="--",
        linewidth=1.6,
        label=f"{LABEL_PERSISTANCE} (°C)",
    )
    ax.plot(
        indices,
        moyenne_mobile,
        color="#2e8b57",
        linestyle="-.",
        linewidth=1.8,
        label=f"{LABEL_MOYENNE_MOBILE} (°C)",
    )

    if a_api:
        ax.plot(
            indices,
            api_vals,
            color="#8e44ad",
            linestyle=":",
            marker="s",
            markersize=4,
            linewidth=1.7,
            label=f"{LABEL_PREVISION_API} (°C)",
        )

    ax.axhline(
        actifs["temp_max"],
        color="#c0392b",
        linestyle="--",
        linewidth=1.1,
        alpha=0.8,
        label=f"Seuil chaleur ({actifs['temp_max']:.1f} °C)",
    )
    ax.axhline(
        actifs["temp_min"],
        color="#2980b9",
        linestyle="--",
        linewidth=1.1,
        alpha=0.8,
        label=f"Seuil froid ({actifs['temp_min']:.1f} °C)",
    )

    pas = max(1, len(dates) // 10)
    positions_ticks = list(range(0, len(dates), pas))
    if positions_ticks[-1] != len(dates) - 1:
        positions_ticks.append(len(dates) - 1)
    ax.set_xticks(positions_ticks)
    ax.set_xticklabels([etiquettes[i] for i in positions_ticks], rotation=35, ha="right")

    ax.set_title(
        f"Températures observées et prévisions — {ville}\n"
        "(Les coupures indiquent des valeurs manquantes non remplacées par 0)",
        fontsize=12.5,
        fontweight="bold",
        pad=12,
    )
    ax.set_xlabel("Date (JJ/MM)", fontsize=10.5)
    ax.set_ylabel("Température (°C)", fontsize=10.5)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="best", fontsize=8.5, frameon=True)

    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)
    return str(chemin)


def generer_graphique_evaluation(ville, evaluation, dossier_sortie=EXPORTS_DIR):
    """Génère le graphique d'erreurs absolues journalières (7j) et synthèse MAE."""
    lignes = evaluation.get("lignes_evaluation", [])
    if not lignes:
        return None

    plt = _charger_pyplot()
    if plt is None:
        return None

    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"graphique_evaluation_{nettoyer_nom_fichier(ville)}.png"

    dates = [item["date"] for item in lignes]
    etiquettes = _dates_courtes(dates)
    indices = list(range(len(dates)))

    ae_p = [0.0 if item["ae_persistance"] is None else item["ae_persistance"] for item in lignes]
    ae_m = [0.0 if item["ae_moyenne_mobile"] is None else item["ae_moyenne_mobile"] for item in lignes]
    mask_p = [item["ae_persistance"] is not None for item in lignes]
    mask_m = [item["ae_moyenne_mobile"] is not None for item in lignes]

    fig, (ax_jour, ax_mae) = plt.subplots(
        1, 2, figsize=(11.8, 4.9), gridspec_kw={"width_ratios": [2.2, 1.0]}
    )

    largeur = 0.36
    pos_p = [i - largeur / 2 for i in indices]
    pos_m = [i + largeur / 2 for i in indices]

    ax_jour.bar(pos_p, ae_p, width=largeur, color="#e67e22", label=LABEL_PERSISTANCE)
    ax_jour.bar(pos_m, ae_m, width=largeur, color="#2e8b57", label=LABEL_MOYENNE_MOBILE)

    for i, valide in enumerate(mask_p):
        if not valide:
            ax_jour.text(pos_p[i], 0.08, "N/D", ha="center", va="bottom", fontsize=7.5, color="#8a4b08")
        else:
            ax_jour.text(pos_p[i], ae_p[i] + 0.05, f"{ae_p[i]:.1f}", ha="center", va="bottom", fontsize=7.5)

    for i, valide in enumerate(mask_m):
        if not valide:
            ax_jour.text(pos_m[i], 0.08, "N/D", ha="center", va="bottom", fontsize=7.5, color="#195936")
        else:
            ax_jour.text(pos_m[i], ae_m[i] + 0.05, f"{ae_m[i]:.1f}", ha="center", va="bottom", fontsize=7.5)

    ax_jour.set_xticks(indices)
    ax_jour.set_xticklabels(etiquettes, rotation=25, ha="right")
    ax_jour.set_title(
        f"Erreurs absolues journalières ({len(lignes)} derniers jours) — {ville}",
        fontsize=11.0,
        fontweight="bold",
    )
    ax_jour.set_xlabel("Date évaluée (JJ/MM)", fontsize=10)
    ax_jour.set_ylabel("Erreur absolue |y - ŷ| (°C)", fontsize=10)
    ax_jour.grid(True, axis="y", linestyle="--", alpha=0.4)
    ax_jour.legend(loc="best", fontsize=8.0)

    max_ae = max(ae_p + ae_m + [1.0])
    ax_jour.set_ylim(0, max_ae * 1.25)

    mae_p_info = evaluation.get("mae_persistance", {})
    mae_m_info = evaluation.get("mae_moyenne_mobile", {})
    mae_api_info = evaluation.get("mae_api", {})

    noms_mae = ["Persistance\n(locale)", "Moy. mobile 3j\n(locale)"]
    valeurs_mae = [
        0.0 if mae_p_info.get("mae") is None else mae_p_info["mae"],
        0.0 if mae_m_info.get("mae") is None else mae_m_info["mae"],
    ]
    couleurs_mae = ["#e67e22", "#2e8b57"]
    dispo_mae = [mae_p_info.get("mae") is not None, mae_m_info.get("mae") is not None]

    if mae_api_info.get("mae") is not None:
        noms_mae.append("Service météo\n(API externe)")
        valeurs_mae.append(mae_api_info["mae"])
        couleurs_mae.append("#8e44ad")
        dispo_mae.append(True)

    pos_mae = list(range(len(noms_mae)))
    ax_mae.bar(pos_mae, valeurs_mae, width=0.55, color=couleurs_mae)
    for i, val in enumerate(valeurs_mae):
        texte = f"{val:.2f} °C" if dispo_mae[i] else "N/D"
        ax_mae.text(
            i,
            val + max(valeurs_mae + [1.0]) * 0.03,
            texte,
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
        )

    ax_mae.set_xticks(pos_mae)
    ax_mae.set_xticklabels(noms_mae, fontsize=9)
    ax_mae.set_title("Comparaison des MAE (°C)", fontsize=11.0, fontweight="bold")
    ax_mae.set_ylabel("MAE (°C)", fontsize=10)
    ax_mae.grid(True, axis="y", linestyle="--", alpha=0.4)
    ax_mae.set_ylim(0, max(valeurs_mae + [1.0]) * 1.3)

    fig.suptitle(
        f"Évaluation anti-fuite temporelle — {ville}",
        fontsize=12.5,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)
    return str(chemin)


def generer_graphique_indicateurs(ville, evaluation, seuils=None, dossier_sortie=EXPORTS_DIR):
    """Génère le graphique de vitesse du vent (km/h) et précipitations (mm)."""
    serie = evaluation.get("serie_complete", [])
    if not serie:
        return None

    plt = _charger_pyplot()
    if plt is None:
        return None

    actifs = seuils if seuils is not None else SEUILS_ALERTES_DEFAUT
    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"graphique_indicateurs_{nettoyer_nom_fichier(ville)}.png"

    dates = [item["date"] for item in serie]
    indices = list(range(len(dates)))
    etiquettes = _dates_courtes(dates)

    vents = [_valeur_pour_plot(item["vent_kmh"]) for item in serie]
    precips = [0.0 if item["precipitation_mm"] is None else item["precipitation_mm"] for item in serie]
    precips_manquants = [item["precipitation_mm"] is None for item in serie]

    fig, (ax_vent, ax_pluie) = plt.subplots(2, 1, figsize=(11.2, 6.2), sharex=True)

    ax_vent.plot(
        indices,
        vents,
        color="#16a085",
        marker="o",
        markersize=4,
        linewidth=1.8,
        label="Vent observé (km/h)",
    )
    ax_vent.axhline(
        actifs["vent_max"],
        color="#c0392b",
        linestyle="--",
        linewidth=1.2,
        label=f"Seuil vent fort ({actifs['vent_max']:.1f} km/h)",
    )
    ax_vent.set_title(
        f"Vitesse du vent et précipitations observées — {ville}",
        fontsize=12.5,
        fontweight="bold",
        pad=10,
    )
    ax_vent.set_ylabel("Vent (km/h)", fontsize=10.5)
    ax_vent.grid(True, linestyle="--", alpha=0.4)
    ax_vent.legend(loc="best", fontsize=8.5)

    ax_pluie.bar(
        indices,
        precips,
        color="#2980b9",
        alpha=0.85,
        label="Précipitations observées (mm)",
    )
    for i, est_manquant in enumerate(precips_manquants):
        if est_manquant:
            ax_pluie.text(i, 0.3, "N/D", ha="center", va="bottom", fontsize=7.0, color="#7f8c8d")

    ax_pluie.axhline(
        actifs["precipitation_max"],
        color="#8e44ad",
        linestyle="--",
        linewidth=1.2,
        label=f"Seuil pluie abondante ({actifs['precipitation_max']:.1f} mm)",
    )
    ax_pluie.set_xlabel("Date (JJ/MM)", fontsize=10.5)
    ax_pluie.set_ylabel("Précipitations (mm)", fontsize=10.5)
    ax_pluie.grid(True, axis="y", linestyle="--", alpha=0.4)
    ax_pluie.legend(loc="best", fontsize=8.5)

    pas = max(1, len(dates) // 10)
    positions_ticks = list(range(0, len(dates), pas))
    if positions_ticks[-1] != len(dates) - 1:
        positions_ticks.append(len(dates) - 1)
    ax_pluie.set_xticks(positions_ticks)
    ax_pluie.set_xticklabels([etiquettes[i] for i in positions_ticks], rotation=35, ha="right")

    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)
    return str(chemin)


def generer_tous_graphiques(ville, evaluation, seuils=None, dossier_sortie=EXPORTS_DIR):
    """Génère les 3 graphiques PNG et retourne un dictionnaire de chemins."""
    return {
        "temperatures": generer_graphique_temperatures(ville, evaluation, seuils, dossier_sortie),
        "evaluation": generer_graphique_evaluation(ville, evaluation, dossier_sortie),
        "indicateurs": generer_graphique_indicateurs(ville, evaluation, seuils, dossier_sortie),
    }
