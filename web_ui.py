"""
Composants visuels, graphiques interactifs Altair et utilitaires web — Projet #22.

Ce module isole strictement la présentation web (CSS, cartes HTML échappées,
graphiques interactifs Altair, archive ZIP, synthèse multi-villes) sans dupliquer
aucune logique métier : tous les calculs proviennent des modules locaux existants
(`validation.py`, `forecasting.py`, `alerts.py`, `visualization.py`, `export.py`).
"""

import html
import io
from pathlib import Path
import tempfile
import zipfile

try:
    import altair as alt
    import pandas as pd

    ALTAIR_DISPONIBLE = True
except ImportError:  # pragma: no cover - dépendance fournie avec streamlit
    alt = None
    pd = None
    ALTAIR_DISPONIBLE = False

from alerts import detecter_alertes, detecter_alertes_prevision
from config import (
    LABEL_MOYENNE_MOBILE,
    LABEL_OBSERVATION_LOCALE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
    NB_JOURS_EVALUATION,
    nettoyer_nom_fichier,
)
from export import exporter_bulletin_ville, exporter_journal_rejets
from forecasting import evaluer_modele_7_jours
from visualization import generer_tous_graphiques, matplotlib_disponible

# ---------------------------------------------------------------------------
# Palette cohérente avec visualization.py (Matplotlib) et .streamlit/config.toml
# ---------------------------------------------------------------------------
COULEUR_OBSERVE = "#1f4e79"
COULEUR_PERSISTANCE = "#e67e22"
COULEUR_MM3 = "#2e8b57"
COULEUR_API = "#8e44ad"
COULEUR_CHALEUR = "#c0392b"
COULEUR_FROID = "#0284c7"
COULEUR_VENT = "#0d9488"
COULEUR_PLUIE = "#2563eb"
COULEUR_HUMIDITE = "#0ea5e9"

MODELE_CSV_EXEMPLE = (
    "ville,date,temperature,unite_temperature,vent,unite_vent,"
    "precipitation,unite_precipitation,humidite,unite_humidite,source,prevision_api_temp_c\n"
    "Mohammedia,2026-12-01,20.5,°C,18,km/h,0.0,mm,70,%,observation_locale,\n"
    "Mohammedia,2026-12-02,71.6,°F,5.0,m/s,0.5,cm,68,%,observation_locale,21.5\n"
    "Mohammedia,2026-12-03,294.15,K,12,km/h,0.0,mm,65,%,observation_locale,\n"
)

# ---------------------------------------------------------------------------
# Feuille de style CSS moderne, sobre et académique
# ---------------------------------------------------------------------------
CSS_APPLICATION = """
<style>
    /* Conteneur global et fond doux */
    .stApp {
        background: linear-gradient(180deg, #eef4fb 0%, #f7f9fc 220px, #f7f9fc 100%);
    }
    .block-container {
        padding-top: 1.4rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1280px !important;
    }

    /* Barre latérale */
    section[data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid #dbe4ef;
    }
    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.2rem !important;
    }
    .sidebar-brand {
        background: linear-gradient(135deg, #0f3557 0%, #1f4e79 100%);
        color: #ffffff;
        padding: 0.9rem 1rem;
        border-radius: 12px;
        margin-bottom: 1rem;
    }
    .sidebar-brand-title {
        font-size: 0.95rem;
        font-weight: 700;
        letter-spacing: 0.01em;
        margin: 0;
    }
    .sidebar-brand-sub {
        font-size: 0.74rem;
        color: rgba(255, 255, 255, 0.82);
        margin: 0.2rem 0 0 0;
    }

    /* Bannière Hero */
    .hero-card {
        position: relative;
        overflow: hidden;
        background: linear-gradient(130deg, #0d2f4f 0%, #1f4e79 58%, #0284c7 100%);
        color: #ffffff;
        border-radius: 18px;
        padding: 1.7rem 2rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 12px 30px rgba(15, 53, 87, 0.16);
    }
    .hero-card::after {
        content: "";
        position: absolute;
        top: -60px;
        right: -40px;
        width: 260px;
        height: 260px;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(255, 255, 255, 0.16) 0%, rgba(255, 255, 255, 0) 70%);
        pointer-events: none;
    }
    .hero-eyebrow {
        display: inline-block;
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.26);
        color: #e0f2fe;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        padding: 0.24rem 0.7rem;
        border-radius: 999px;
        margin-bottom: 0.65rem;
    }
    .hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        line-height: 1.18;
        margin: 0 0 0.45rem 0;
        color: #ffffff;
    }
    .hero-subtitle {
        font-size: 0.96rem;
        line-height: 1.48;
        color: rgba(240, 249, 255, 0.92);
        max-width: 820px;
        margin: 0 0 1rem 0;
    }
    .hero-pills {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .hero-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        background: rgba(255, 255, 255, 0.14);
        border: 1px solid rgba(255, 255, 255, 0.22);
        color: #ffffff;
        padding: 0.28rem 0.72rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .hero-pill-offline {
        background: rgba(16, 185, 129, 0.26);
        border-color: rgba(167, 243, 208, 0.55);
        color: #ecfdf5;
    }
    .hero-pill-api {
        background: rgba(196, 181, 253, 0.28);
        border-color: rgba(221, 214, 254, 0.65);
        color: #f5f3ff;
    }

    /* Onglets modernisés */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.35rem;
        background: #ffffff;
        padding: 0.38rem;
        border-radius: 14px;
        border: 1px solid #dbe4ef;
        box-shadow: 0 2px 8px rgba(15, 53, 87, 0.04);
        margin-bottom: 1.15rem;
    }
    .stTabs [data-baseweb="tab"] {
        height: 2.55rem;
        padding: 0 1rem;
        border-radius: 10px;
        font-weight: 600;
        font-size: 0.88rem;
        color: #334155;
        background: transparent;
    }
    .stTabs [aria-selected="true"] {
        background: #1f4e79 !important;
        color: #ffffff !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none !important;
    }

    /* Cartes KPI */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.9rem;
        margin-bottom: 1.15rem;
    }
    .kpi-card {
        background: #ffffff;
        border: 1px solid #dbe4ef;
        border-top: 4px solid #1f4e79;
        border-radius: 14px;
        padding: 1rem 1.1rem;
        box-shadow: 0 4px 14px rgba(15, 53, 87, 0.045);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 22px rgba(15, 53, 87, 0.08);
    }
    .kpi-label {
        font-size: 0.76rem;
        font-weight: 700;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.5rem;
        font-weight: 800;
        color: #0f172a;
        font-variant-numeric: tabular-nums;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #475569;
        margin-top: 0.32rem;
    }

    /* Cartes de prévision du lendemain */
    .forecast-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.95rem;
        margin: 0.5rem 0 1.2rem 0;
    }
    .forecast-card {
        background: #ffffff;
        border: 1px solid #dbe4ef;
        border-left: 5px solid #1f4e79;
        border-radius: 14px;
        padding: 1.15rem 1.25rem;
        box-shadow: 0 4px 14px rgba(15, 53, 87, 0.05);
    }
    .forecast-badge {
        display: inline-block;
        font-size: 0.68rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        padding: 0.2rem 0.55rem;
        border-radius: 999px;
        margin-bottom: 0.5rem;
    }
    .badge-local-p {
        background: #ffedd5;
        color: #9a3412;
    }
    .badge-local-mm {
        background: #d1fae5;
        color: #065f46;
    }
    .badge-api {
        background: #ede9fe;
        color: #5b21b6;
    }
    .forecast-title {
        font-size: 0.92rem;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 0.35rem;
    }
    .forecast-temp {
        font-size: 2.05rem;
        font-weight: 800;
        color: #0f172a;
        font-variant-numeric: tabular-nums;
        line-height: 1.15;
    }
    .forecast-note {
        font-size: 0.79rem;
        color: #475569;
        margin-top: 0.45rem;
        line-height: 1.4;
    }
    .forecast-alert-tag {
        display: inline-block;
        margin-top: 0.5rem;
        background: #fef2f2;
        color: #b91c1c;
        border: 1px solid #fecaca;
        font-size: 0.74rem;
        font-weight: 700;
        padding: 0.16rem 0.5rem;
        border-radius: 6px;
    }

    /* En-tête de section */
    .section-heading {
        font-size: 1.16rem;
        font-weight: 800;
        color: #0f3557;
        margin: 1.1rem 0 0.2rem 0;
        padding-bottom: 0.3rem;
        border-bottom: 2px solid #dbe4ef;
    }
    .section-caption {
        font-size: 0.84rem;
        color: #64748b;
        margin: 0.2rem 0 0.85rem 0;
    }

    /* Bandeau résultat MAE / meilleure méthode */
    .winner-banner {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        background: linear-gradient(90deg, #ecfdf5 0%, #f0f9ff 100%);
        border: 1px solid #a7f3d0;
        border-left: 5px solid #059669;
        border-radius: 12px;
        padding: 0.85rem 1.15rem;
        margin: 0.75rem 0 1rem 0;
    }
    .winner-banner-text {
        font-size: 0.92rem;
        color: #064e3b;
        font-weight: 600;
    }
    .winner-pill {
        background: #059669;
        color: #ffffff;
        font-size: 0.78rem;
        font-weight: 700;
        padding: 0.28rem 0.75rem;
        border-radius: 999px;
    }

    /* Bandeau anti-fuite / info */
    .info-banner {
        background: #eff6ff;
        border: 1px solid #bfdbfe;
        border-left: 4px solid #0284c7;
        border-radius: 10px;
        padding: 0.75rem 1rem;
        font-size: 0.86rem;
        color: #1e3a5f;
        margin: 0.5rem 0 0.9rem 0;
    }

    /* Cartes d'alerte */
    .alert-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-left: 5px solid #d97706;
        border-radius: 12px;
        padding: 0.85rem 1.05rem;
        margin-bottom: 0.65rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }
    .alert-card-high {
        border-left-color: #dc2626;
        background: #fffafb;
    }
    .alert-card-header {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.45rem;
        margin-bottom: 0.3rem;
    }
    .alert-badge {
        font-size: 0.68rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        padding: 0.16rem 0.52rem;
        border-radius: 999px;
        text-transform: uppercase;
    }
    .alert-badge-high {
        background: #fee2e2;
        color: #991b1b;
    }
    .alert-badge-mod {
        background: #fef3c7;
        color: #92400e;
    }
    .alert-source-pill {
        background: #f1f5f9;
        color: #334155;
        font-size: 0.7rem;
        font-weight: 600;
        padding: 0.15rem 0.5rem;
        border-radius: 999px;
    }
    .alert-title {
        font-size: 0.92rem;
        font-weight: 700;
        color: #0f172a;
    }
    .alert-body {
        font-size: 0.84rem;
        color: #334155;
        line-height: 1.42;
    }

    /* Schéma pipeline architecture */
    .pipeline-row {
        display: flex;
        flex-wrap: wrap;
        align-items: stretch;
        gap: 0.5rem;
        margin: 0.8rem 0 1.2rem 0;
    }
    .pipeline-step {
        flex: 1 1 160px;
        background: #ffffff;
        border: 1px solid #dbe4ef;
        border-top: 4px solid #1f4e79;
        border-radius: 12px;
        padding: 0.85rem 0.9rem;
        box-shadow: 0 3px 10px rgba(15, 53, 87, 0.04);
    }
    .pipeline-num {
        font-size: 0.68rem;
        font-weight: 800;
        color: #0284c7;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    .pipeline-title {
        font-size: 0.9rem;
        font-weight: 700;
        color: #0f172a;
        margin: 0.2rem 0;
    }
    .pipeline-file {
        display: inline-block;
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 0.73rem;
        background: #f1f5f9;
        color: #1f4e79;
        padding: 0.12rem 0.4rem;
        border-radius: 5px;
        margin-bottom: 0.28rem;
    }
    .pipeline-desc {
        font-size: 0.77rem;
        color: #475569;
        line-height: 1.38;
    }

    /* Cartes formules */
    .formula-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.85rem;
        margin: 0.7rem 0 1rem 0;
    }
    .formula-card {
        background: #ffffff;
        border: 1px solid #dbe4ef;
        border-radius: 12px;
        padding: 0.95rem 1.05rem;
    }
    .formula-card-title {
        font-size: 0.88rem;
        font-weight: 700;
        color: #0f3557;
        margin-bottom: 0.4rem;
    }
    .formula-card p {
        font-size: 0.82rem;
        color: #334155;
        margin: 0.2rem 0;
        line-height: 1.45;
    }
    .formula-code {
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        font-size: 0.79rem;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 0.32rem 0.55rem;
        color: #0f3557;
        margin: 0.3rem 0;
        display: block;
    }

    /* Pied de page */
    .app-footer {
        margin-top: 2.2rem;
        padding: 1rem 1.2rem;
        border-top: 1px solid #dbe4ef;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 0.5rem;
        font-size: 0.79rem;
        color: #64748b;
    }

    @media (max-width: 900px) {
        .kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .forecast-grid {
            grid-template-columns: 1fr;
        }
        .formula-grid {
            grid-template-columns: 1fr;
        }
        .hero-title {
            font-size: 1.45rem;
        }
    }
</style>
"""


def _esc(texte):
    """Échappe proprement une chaîne pour insertion sécurisée en HTML."""
    return html.escape(str(texte), quote=True)


def _fmt_val(valeur, suffixe="", decimales=2):
    """Formate une valeur numérique ou retourne 'N/D'."""
    if valeur is None:
        return "N/D"
    return f"{valeur:.{decimales}f}{suffixe}"


# ---------------------------------------------------------------------------
# Composants HTML sécurisés
# ---------------------------------------------------------------------------
def construire_html_hero(source_nom, ville, derniere_date, nb_villes, api_active=False):
    """Construit la bannière d'en-tête principale."""
    if api_active:
        mode_cls = "hero-pill hero-pill-api"
        mode_txt = "API Open-Meteo active (réf. externe)"
    else:
        mode_cls = "hero-pill hero-pill-offline"
        mode_txt = "100 % hors-ligne (calculs locaux)"

    ville_txt = ville or "Aucune ville"
    date_txt = derniere_date or "Aucune date"

    return (
        '<div class="hero-card">'
        '<div class="hero-eyebrow">Projet #22 &bull; ENSET Mohammedia &bull; Compétences Numériques &amp; Informatique</div>'
        '<h1 class="hero-title">🌦️ Prévision Météorologique Personnalisée</h1>'
        '<p class="hero-subtitle">'
        "Plateforme d'analyse météorologique transparente (sans boîte noire) : "
        "validation stricte des dates ISO et unités, prévisions par persistance et moyenne mobile 3 jours, "
        "évaluation anti-fuite temporelle sur 7 jours, alertes configurables et exportation complète."
        "</p>"
        '<div class="hero-pills">'
        f'<span class="{mode_cls}">&#9679; {_esc(mode_txt)}</span>'
        f'<span class="hero-pill">📄 Source : {_esc(source_nom)}</span>'
        f'<span class="hero-pill">📍 Ville : {_esc(ville_txt)} ({nb_villes} dispo.)</span>'
        f'<span class="hero-pill">🗓️ Dernière obs. : {_esc(date_txt)}</span>'
        "</div>"
        "</div>"
    )


def construire_html_kpis(cartes):
    """Construit une grille de 4 cartes KPI."""
    blocs = []
    for carte in cartes:
        couleur = _esc(carte.get("couleur", "#1f4e79"))
        blocs.append(
            f'<div class="kpi-card" style="border-top-color: {couleur};">'
            f'<div class="kpi-label">{_esc(carte["label"])}</div>'
            f'<div class="kpi-value">{_esc(carte["valeur"])}</div>'
            f'<div class="kpi-sub">{_esc(carte["sous_texte"])}</div>'
            "</div>"
        )
    return '<div class="kpi-grid">' + "".join(blocs) + "</div>"


def construire_html_section(titre, sous_titre=""):
    """Construit un titre de section élégant avec sous-titre optionnel."""
    html_str = f'<div class="section-heading">{_esc(titre)}</div>'
    if sous_titre:
        html_str += f'<div class="section-caption">{_esc(sous_titre)}</div>'
    return html_str


def construire_html_previsions_lendemain(prev, alertes_prev=None):
    """Construit les 3 cartes de prévision pour le lendemain."""
    alertes_par_source = {}
    for al in alertes_prev or []:
        alertes_par_source.setdefault(al.get("source", ""), []).append(al)

    def _bloc(cle, badge_cls, badge_txt, couleur_bord, titre, valeur, note, source_label):
        val_txt = _fmt_val(valeur, " °C")
        tag_alerte = ""
        if source_label in alertes_par_source:
            al = alertes_par_source[source_label][0]
            tag_alerte = (
                f'<div class="forecast-alert-tag">'
                f'⚠️ {_esc(al["type_alerte"])} (seuil {al["seuil"]:.1f} °C)'
                "</div>"
            )
        return (
            f'<div class="forecast-card" style="border-left-color: {couleur_bord};">'
            f'<span class="forecast-badge {badge_cls}">{_esc(badge_txt)}</span>'
            f'<div class="forecast-title">{_esc(titre)}</div>'
            f'<div class="forecast-temp">{_esc(val_txt)}</div>'
            f'<div class="forecast-note">{_esc(note)}</div>'
            f"{tag_alerte}"
            "</div>"
        )

    bloc_p = prev["persistance"]
    bloc_mm = prev["moyenne_mobile"]
    bloc_api = prev["prevision_api"]

    note_api = (
        "Prévision issue d'un service météo externe (clairement distincte du calcul local)."
        if bloc_api["valeur"] is not None
        else "Indisponible en mode hors-ligne (utilisez le bouton Open-Meteo optionnel)."
    )

    return (
        '<div class="forecast-grid">'
        + _bloc(
            "persistance",
            "badge-local-p",
            "Calcul local",
            COULEUR_PERSISTANCE,
            LABEL_PERSISTANCE,
            bloc_p["valeur"],
            bloc_p["message"],
            bloc_p.get("methode", LABEL_PERSISTANCE),
        )
        + _bloc(
            "moyenne_mobile",
            "badge-local-mm",
            "Calcul local",
            COULEUR_MM3,
            LABEL_MOYENNE_MOBILE,
            bloc_mm["valeur"],
            bloc_mm["message"],
            bloc_mm.get("methode", LABEL_MOYENNE_MOBILE),
        )
        + _bloc(
            "api",
            "badge-api",
            "Service externe",
            COULEUR_API,
            LABEL_PREVISION_API,
            bloc_api["valeur"],
            note_api,
            bloc_api.get("methode", LABEL_PREVISION_API),
        )
        + "</div>"
    )


def construire_html_gagnant(evaluation):
    """Construit le bandeau mettant en avant la meilleure méthode locale."""
    mae_p = evaluation["mae_persistance"].get("mae")
    mae_m = evaluation["mae_moyenne_mobile"].get("mae")
    meilleure = evaluation.get("meilleure_methode", "Non calculable")

    detail = ""
    if mae_p is not None and mae_m is not None:
        ecart = abs(mae_p - mae_m)
        if ecart > 1e-9:
            detail = f" (écart de MAE : {ecart:.2f} °C sur la fenêtre évaluée)"

    return (
        '<div class="winner-banner">'
        f'<div class="winner-banner-text">🏆 Meilleure méthode locale : <strong>{_esc(meilleure)}</strong>{_esc(detail)}</div>'
        '<span class="winner-pill">Évaluation anti-fuite stricte</span>'
        "</div>"
    )


def construire_html_alerte(alerte):
    """Construit une carte d'alerte stylisée selon sa gravité."""
    est_elevee = alerte.get("niveau") == "ÉLEVÉE"
    card_cls = "alert-card alert-card-high" if est_elevee else "alert-card"
    badge_cls = "alert-badge alert-badge-high" if est_elevee else "alert-badge alert-badge-mod"

    return (
        f'<div class="{card_cls}">'
        '<div class="alert-card-header">'
        f'<span class="{badge_cls}">{_esc(alerte["niveau"])}</span>'
        f'<span class="alert-title">{_esc(alerte["type_alerte"])} — {_esc(alerte["date"])}</span>'
        f'<span class="alert-source-pill">{_esc(alerte["source"])}</span>'
        "</div>"
        f'<div class="alert-body">{_esc(alerte["justification"])}</div>'
        "</div>"
    )


def construire_html_pipeline():
    """Construit le schéma horizontal de l'architecture en couches."""
    etapes = [
        (
            "Étape 1",
            "Saisie & I/O",
            "io_loader.py",
            "Lecture locale CSV / JSON (UTF-8) et extension optionnelle Open-Meteo avec repli hors-ligne.",
        ),
        (
            "Étape 2",
            "Validation stricte",
            "validation.py",
            "Dates ISO, unités (°C/°F/K, km/h, m/s, mph, mm/cm/in), bornes physiques, doublons et rejets.",
        ),
        (
            "Étape 3",
            "Modèles & Alertes",
            "forecasting.py / alerts.py",
            "Persistance, moyenne mobile 3j, anti-fuite (date < t), AE/MAE et détection d'alertes configurables.",
        ),
        (
            "Étape 4",
            "Visualisation",
            "app.py / visualization.py",
            "Tableau de bord web interactif (Altair) et génération des 3 graphiques officiels Matplotlib (PNG).",
        ),
        (
            "Étape 5",
            "Exportation",
            "export.py",
            "Bulletins TXT, Markdown, CSV, JSON, brouillon d'e-mail, journal des rejets et archive ZIP.",
        ),
    ]
    blocs = []
    for num, titre, fichier, desc in etapes:
        blocs.append(
            '<div class="pipeline-step">'
            f'<div class="pipeline-num">{_esc(num)}</div>'
            f'<div class="pipeline-title">{_esc(titre)}</div>'
            f'<div class="pipeline-file">{_esc(fichier)}</div>'
            f'<div class="pipeline-desc">{_esc(desc)}</div>'
            "</div>"
        )
    return '<div class="pipeline-row">' + "".join(blocs) + "</div>"


def construire_html_footer():
    """Construit le pied de page académique."""
    return (
        '<div class="app-footer">'
        "<span><strong>ENSET Mohammedia</strong> — Module Compétences Numériques et Informatique (Projet #22)</span>"
        "<span>Python standard • Logique métier sans boîte noire • CLI &amp; Web hors-ligne</span>"
        "</div>"
    )


# ---------------------------------------------------------------------------
# Graphiques interactifs Altair (valeurs None préservées → coupures visibles)
# ---------------------------------------------------------------------------
def _config_chart_propre(chart):
    """Applique un habillage sobre et lisible aux graphiques Altair."""
    return (
        chart.configure_axis(
            labelColor="#334155",
            titleColor="#0f3557",
            gridColor="#e2e8f0",
            domainColor="#cbd5e1",
            labelFontSize=11,
            titleFontSize=12,
        )
        .configure_legend(
            orient="bottom",
            direction="horizontal",
            columns=3,
            titleColor="#0f3557",
            labelColor="#334155",
            labelFontSize=11,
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
                # Préserve l'entrée nulle pour afficher explicitement la coupure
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
        .mark_line(point=True, strokeWidth=2.3)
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
        .mark_text(align="left", dx=6, dy=-6, fontSize=10.5, fontWeight="bold")
        .encode(
            x=alt.value(8),
            y="y:Q",
            text="Seuil:N",
            color=alt.Color("couleur:N", scale=None, legend=None),
        )
    )

    chart = (courbes + regles + etiquettes).properties(height=360).interactive()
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
        .mark_bar(size=18, cornerRadius=6, color="#93c5fd")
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
        .mark_point(size=120, filled=True, color=COULEUR_OBSERVE)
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

    compteurs = {}
    for entree in rejets:
        motif = str(entree.get("motif", "")).lower()
        if "doublon" in motif:
            cat = "Doublon"
        elif "unité" in motif and "manquante" in motif:
            cat = "Unité manquante"
        elif "unité" in motif:
            cat = "Unité inconnue"
        elif "date" in motif or "mois" in motif or "jour" in motif:
            cat = "Date invalide"
        elif "hors bornes" in motif:
            cat = "Valeur hors bornes"
        elif "numérique" in motif:
            cat = "Valeur non numérique"
        elif "ville" in motif:
            cat = "Ville manquante"
        elif "source" in motif:
            cat = "Source inconnue"
        else:
            cat = "Autre anomalie"
        compteurs[cat] = compteurs.get(cat, 0) + 1

    df = pd.DataFrame(
        [{"Catégorie": k, "Nombre": v} for k, v in sorted(compteurs.items(), key=lambda x: -x[1])]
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


# ---------------------------------------------------------------------------
# Utilitaires métier d'agrégation web (réutilisent les modules locaux)
# ---------------------------------------------------------------------------
def construire_synthese_villes(etat, seuils, api_overrides=None):
    """Calcule la comparaison synthétique de toutes les villes du jeu chargé."""
    api_overrides = api_overrides or {}
    lignes = []
    for ville in etat["resume"]["villes"]:
        obs = etat["observations_par_ville"].get(ville, [])
        prev_api = api_overrides.get(
            ville, list(etat["previsions_api_par_ville"].get(ville, []))
        )
        evaluation = evaluer_modele_7_jours(
            obs, nb_jours=NB_JOURS_EVALUATION, previsions_api=prev_api
        )
        alertes_obs = detecter_alertes(obs, seuils)
        alertes_prev = detecter_alertes_prevision(
            ville, evaluation.get("prevision_lendemain"), seuils
        )

        temps = [o["temperature_c"] for o in obs if o.get("temperature_c") is not None]
        vents = [o["vent_kmh"] for o in obs if o.get("vent_kmh") is not None]
        pluies = [o["precipitation_mm"] for o in obs if o.get("precipitation_mm") is not None]
        prev = evaluation.get("prevision_lendemain") or {}

        lignes.append(
            {
                "ville": ville,
                "nb_jours": len(obs),
                "temp_min": round(min(temps), 2) if temps else None,
                "temp_moy": round(sum(temps) / len(temps), 2) if temps else None,
                "temp_max": round(max(temps), 2) if temps else None,
                "vent_max": round(max(vents), 2) if vents else None,
                "pluie_totale": round(sum(pluies), 2) if pluies else None,
                "nb_manquants": len(etat["manquants_par_ville"].get(ville, [])),
                "nb_alertes": len(alertes_obs) + len(alertes_prev),
                "mae_persistance": evaluation["mae_persistance"].get("mae"),
                "mae_mm3": evaluation["mae_moyenne_mobile"].get("mae"),
                "mae_api": evaluation["mae_api"].get("mae"),
                "meilleure_methode": evaluation.get("meilleure_methode", "N/D"),
                "prev_persist": (prev.get("persistance") or {}).get("valeur"),
                "prev_mm3": (prev.get("moyenne_mobile") or {}).get("valeur"),
            }
        )
    return lignes


def construire_archive_zip_villes(etat, villes, seuils, api_overrides=None):
    """
    Génère une archive ZIP en mémoire contenant pour chaque ville :
    les bulletins TXT/MD/CSV/JSON, le brouillon e-mail, les 3 PNG (si matplotlib
    est installé) ainsi que le journal des rejets CSV/TXT.
    """
    api_overrides = api_overrides or {}
    tampon = io.BytesIO()
    dossier_unique = len(villes) == 1

    with tempfile.TemporaryDirectory() as dossier_tmp:
        with zipfile.ZipFile(tampon, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for ville in villes:
                obs = etat["observations_par_ville"].get(ville, [])
                prev_api = api_overrides.get(
                    ville, list(etat["previsions_api_par_ville"].get(ville, []))
                )
                evaluation = evaluer_modele_7_jours(
                    obs, nb_jours=NB_JOURS_EVALUATION, previsions_api=prev_api
                )
                alertes_obs = detecter_alertes(obs, seuils)
                alertes_prev = detecter_alertes_prevision(
                    ville, evaluation.get("prevision_lendemain"), seuils
                )
                sous_dossier = Path(dossier_tmp) / nettoyer_nom_fichier(ville)
                chemins_png = (
                    generer_tous_graphiques(
                        ville, evaluation, seuils=seuils, dossier_sortie=sous_dossier
                    )
                    if matplotlib_disponible()
                    else {}
                )
                fichiers = exporter_bulletin_ville(
                    ville=ville,
                    evaluation=evaluation,
                    alertes_obs=alertes_obs,
                    alertes_prev=alertes_prev,
                    manquants_ville=etat["manquants_par_ville"].get(ville, []),
                    rejets=etat["rejets"],
                    source_fichier=etat["chemin_source"],
                    seuils=seuils,
                    chemins_graphiques=chemins_png,
                    dossier_sortie=sous_dossier,
                )

                prefixe = "" if dossier_unique else f"{nettoyer_nom_fichier(ville)}/"
                for cle in ("txt", "md", "csv", "json", "email"):
                    chemin = Path(fichiers[cle])
                    if chemin.exists():
                        zf.write(chemin, arcname=f"{prefixe}{chemin.name}")
                for chemin_str in chemins_png.values():
                    if chemin_str:
                        chemin = Path(chemin_str)
                        if chemin.exists():
                            zf.write(chemin, arcname=f"{prefixe}{chemin.name}")

            # Journal global des rejets (une seule fois à la racine de l'archive)
            journaux = exporter_journal_rejets(etat["rejets"], dossier_sortie=dossier_tmp)
            for chemin_str in journaux.values():
                chemin = Path(chemin_str)
                if chemin.exists():
                    zf.write(chemin, arcname=chemin.name)

    return tampon.getvalue()
