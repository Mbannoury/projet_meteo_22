"""Les entrées des six écrans et leur navigation."""

from ui.accueil import tableau
from ui.bulletins import rapports
from ui.commun import ouvrir
from ui.comparaison import comparaison
from ui.donnees import donnees
from ui.previsions import historique
from ui.seuils import alertes

__all__ = ["tableau", "donnees", "historique", "comparaison", "alertes", "rapports", "ouvrir"]
