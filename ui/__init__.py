"""Interface Streamlit. Les écrans sont rassemblés dans ui.views."""

from ui.charts import (
    ALTAIR_DISPONIBLE,
    creer_graphique_comparaison_mae_altair,
    creer_graphique_comparaison_temp_altair,
    creer_graphique_erreurs_altair,
    creer_graphique_humidite_altair,
    creer_graphique_mae_altair,
    creer_graphique_precip_altair,
    creer_graphique_rejets_altair,
    creer_graphique_temperatures_altair,
    creer_graphique_vent_altair,
)
from ui.components import (
    construire_html_alerte,
    construire_html_footer,
    construire_html_gagnant,
    construire_html_hero,
    construire_html_kpis,
    construire_html_pipeline,
    construire_html_previsions_lendemain,
    construire_html_profil_climatique,
    construire_html_section,
)
from ui.styles import CSS_APPLICATION

__all__ = [
    "ALTAIR_DISPONIBLE",
    "CSS_APPLICATION",
    "construire_html_alerte",
    "construire_html_footer",
    "construire_html_gagnant",
    "construire_html_hero",
    "construire_html_kpis",
    "construire_html_pipeline",
    "construire_html_previsions_lendemain",
    "construire_html_profil_climatique",
    "construire_html_section",
    "creer_graphique_comparaison_mae_altair",
    "creer_graphique_comparaison_temp_altair",
    "creer_graphique_erreurs_altair",
    "creer_graphique_humidite_altair",
    "creer_graphique_mae_altair",
    "creer_graphique_precip_altair",
    "creer_graphique_rejets_altair",
    "creer_graphique_temperatures_altair",
    "creer_graphique_vent_altair",
]
