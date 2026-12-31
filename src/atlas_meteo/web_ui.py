"""
Façade de rétro-compatibilité pour les anciens imports `from web_ui import ...`.

L'interface web a été réorganisée proprement en :
- `services.py`       : logique backend / orchestration partagée CLI + Web
- `ui/styles.py`      : feuille de style CSS
- `ui/components.py`  : composants HTML sécurisés
- `ui/charts.py`      : graphiques interactifs Altair
- `ui/views.py`       : vues des 6 sections Streamlit
"""

from .services import (
    MODELE_CSV_EXEMPLE,
    construire_archive_zip_villes,
    construire_synthese_villes,
)
from .ui.charts import (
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
from .ui.components import (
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
from .ui.styles import CSS_APPLICATION

__all__ = [
    "ALTAIR_DISPONIBLE",
    "CSS_APPLICATION",
    "MODELE_CSV_EXEMPLE",
    "construire_archive_zip_villes",
    "construire_html_alerte",
    "construire_html_footer",
    "construire_html_gagnant",
    "construire_html_hero",
    "construire_html_kpis",
    "construire_html_pipeline",
    "construire_html_previsions_lendemain",
    "construire_html_profil_climatique",
    "construire_html_section",
    "construire_synthese_villes",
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
