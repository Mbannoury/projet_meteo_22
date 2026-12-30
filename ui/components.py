"""
Composants HTML sécurisés réutilisables — Projet #22 ENSET Mohammedia.

Toutes les valeurs dynamiques sont systématiquement échappées via `html.escape`.
"""

import html

from config import (
    LABEL_MOYENNE_MOBILE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
)
from services import formater_valeur

# Palette partagée avec ui/charts.py et visualization.py
COULEUR_OBSERVE = "#1f4e79"
COULEUR_PERSISTANCE = "#e67e22"
COULEUR_MM3 = "#2e8b57"
COULEUR_API = "#8e44ad"


def _esc(texte):
    """Échappe proprement une chaîne pour insertion sécurisée en HTML."""
    return html.escape(str(texte), quote=True)


def _badge_delta(valeur_prevue, valeur_ref, date_ref):
    """Génère un indicateur visuel d'écart entre J+1 prévu et la dernière obs."""
    if valeur_prevue is None or valeur_ref is None:
        return ""
    ecart = round(valeur_prevue - valeur_ref, 2)
    if ecart > 0.01:
        cls = "forecast-delta delta-up"
        symbole = "↗ +"
    elif ecart < -0.01:
        cls = "forecast-delta delta-down"
        symbole = "↘ "
    else:
        cls = "forecast-delta delta-flat"
        symbole = "→ "
    date_courte = date_ref[5:] if date_ref and len(date_ref) >= 10 else (date_ref or "")
    return f'<span class="{cls}">{symbole}{ecart:.2f} °C vs { _esc(date_courte) }</span>'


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
        "Plateforme modulaire transparente (sans boîte noire) : "
        "validation stricte des dates ISO et unités, prévisions locales par persistance et moyenne mobile 3 jours, "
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
        couleur = _esc(carte.get("couleur", COULEUR_OBSERVE))
        blocs.append(
            f'<div class="kpi-card" style="border-top-color: {couleur};">'
            f'<div class="kpi-label">{_esc(carte["label"])}</div>'
            f'<div class="kpi-value">{_esc(carte["valeur"])}</div>'
            f'<div class="kpi-sub">{_esc(carte["sous_texte"])}</div>'
            "</div>"
        )
    return '<div class="kpi-grid">' + "".join(blocs) + "</div>"


def construire_html_profil_climatique(stats):
    """Construit le bandeau compact des 6 indicateurs climatiques de la ville."""
    if not stats or stats.get("nb_jours", 0) == 0:
        return ""

    tendance = stats.get("tendance_24h")
    if tendance is None:
        tend_txt = "N/D"
    elif tendance > 0:
        tend_txt = f"↗ +{tendance:.2f} °C"
    elif tendance < 0:
        tend_txt = f"↘ {tendance:.2f} °C"
    else:
        tend_txt = "→ 0.00 °C"

    chips = [
        (
            "Temp. moyenne",
            formater_valeur(stats.get("temp_moy"), " °C"),
            f"Min {formater_valeur(stats.get('temp_min'))} / Max {formater_valeur(stats.get('temp_max'))} °C",
        ),
        (
            "Amplitude thermique",
            formater_valeur(stats.get("amplitude_temp"), " °C"),
            f"Sur {stats['nb_jours']} jour(s) d'historique",
        ),
        (
            "Tendance 24 h",
            tend_txt,
            f"Dernière : {formater_valeur(stats.get('derniere_temp'), ' °C')}",
        ),
        (
            "Vent maximal",
            formater_valeur(stats.get("vent_max"), " km/h"),
            f"Moyenne : {formater_valeur(stats.get('vent_moy'), ' km/h')}",
        ),
        (
            "Précipitations",
            formater_valeur(stats.get("pluie_totale"), " mm"),
            f"{stats.get('nb_jours_pluie', 0)} jour(s) de pluie",
        ),
        (
            "Humidité & Qualité",
            formater_valeur(stats.get("humidite_moy"), " %", decimales=1),
            f"Complétude : {stats.get('taux_completude_pct', 0.0):.1f} %",
        ),
    ]
    blocs = [
        '<div class="climate-chip">'
        f'<div class="climate-chip-label">{_esc(label)}</div>'
        f'<div class="climate-chip-value">{_esc(valeur)}</div>'
        f'<div class="climate-chip-sub">{_esc(sous)}</div>'
        "</div>"
        for label, valeur, sous in chips
    ]
    return '<div class="climate-grid">' + "".join(blocs) + "</div>"


def construire_html_section(titre, sous_titre=""):
    """Construit un titre de section élégant avec sous-titre optionnel."""
    html_str = f'<div class="section-heading">{_esc(titre)}</div>'
    if sous_titre:
        html_str += f'<div class="section-caption">{_esc(sous_titre)}</div>'
    return html_str


def construire_html_previsions_lendemain(prev, alertes_prev=None, derniere_temp=None, derniere_date=None):
    """Construit les 3 cartes de prévision pour le lendemain avec écart vs dernière obs."""
    alertes_par_source = {}
    for al in alertes_prev or []:
        alertes_par_source.setdefault(al.get("source", ""), []).append(al)

    def _bloc(badge_cls, badge_txt, couleur_bord, titre, valeur, note, source_label):
        val_txt = formater_valeur(valeur, " °C")
        delta_html = _badge_delta(valeur, derniere_temp, derniere_date)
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
            f'<div class="forecast-temp-row">'
            f'<span class="forecast-temp">{_esc(val_txt)}</span>'
            f"{delta_html}"
            "</div>"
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
            "badge-local-p",
            "Calcul local",
            COULEUR_PERSISTANCE,
            LABEL_PERSISTANCE,
            bloc_p["valeur"],
            bloc_p["message"],
            bloc_p.get("methode", LABEL_PERSISTANCE),
        )
        + _bloc(
            "badge-local-mm",
            "Calcul local",
            COULEUR_MM3,
            LABEL_MOYENNE_MOBILE,
            bloc_mm["valeur"],
            bloc_mm["message"],
            bloc_mm.get("methode", LABEL_MOYENNE_MOBILE),
        )
        + _bloc(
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
    """Construit le schéma horizontal de l'architecture modulaire en 6 briques."""
    etapes = [
        (
            "Couche 1",
            "Saisie & I/O",
            "io_loader.py",
            "Lecture locale CSV / JSON (UTF-8) et extension Open-Meteo optionnelle avec repli hors-ligne.",
        ),
        (
            "Couche 2",
            "Validation stricte",
            "validation.py",
            "Dates ISO, unités (°C/°F/K, km/h, m/s, mph, mm/cm/in), bornes physiques, doublons et rejets.",
        ),
        (
            "Couche 3",
            "Calculs métier",
            "forecasting.py / alerts.py",
            "Persistance, moyenne mobile 3j, anti-fuite (date < t), AE/MAE et détection d'alertes configurables.",
        ),
        (
            "Couche 4",
            "Orchestration backend",
            "services.py",
            "API interne unifiée (Python pur) : stats climatiques, audits, filtres, synthèse multi-villes et ZIP.",
        ),
        (
            "Couche 5",
            "Présentation",
            "ui/* & visualization.py",
            "Interface web Streamlit modulaire (Altair) et 3 graphiques officiels Matplotlib (PNG).",
        ),
        (
            "Couche 6",
            "Exportation",
            "export.py",
            "Bulletins TXT/MD/CSV/JSON, données normalisées CSV, brouillon d'e-mail et journal des rejets.",
        ),
    ]
    blocs = [
        '<div class="pipeline-step">'
        f'<div class="pipeline-num">{_esc(num)}</div>'
        f'<div class="pipeline-title">{_esc(titre)}</div>'
        f'<div class="pipeline-file">{_esc(fichier)}</div>'
        f'<div class="pipeline-desc">{_esc(desc)}</div>'
        "</div>"
        for num, titre, fichier, desc in etapes
    ]
    return '<div class="pipeline-row">' + "".join(blocs) + "</div>"


def construire_html_footer():
    """Construit le pied de page académique."""
    return (
        '<div class="app-footer">'
        "<span><strong>ENSET Mohammedia</strong> — Module Compétences Numériques et Informatique (Projet #22)</span>"
        "<span>Architecture modulaire (services.py + ui/*) • Sans boîte noire • CLI &amp; Web hors-ligne</span>"
        "</div>"
    )
