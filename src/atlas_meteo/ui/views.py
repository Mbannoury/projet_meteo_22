"""Les entrées des six écrans et leur navigation."""

from .accueil import tableau
from .bulletins import rapports
from .commun import ouvrir
from .comparaison import comparaison
from .donnees import donnees
from .previsions import historique
from .seuils import alertes

__all__ = ["tableau", "donnees", "historique", "comparaison", "alertes", "rapports", "ouvrir"]
