"""Illustrations locales et décoratives, indépendantes des relevés météo."""

import base64
from functools import lru_cache
from pathlib import Path

VILLES = {"casablanca", "marrakech", "mohammedia"}


@lru_cache(maxsize=3)
def _image(nom):
    fichier = Path(__file__).resolve().parents[3] / "static" / (nom + ".webp")
    if not fichier.is_file():
        return ""
    return "data:image/webp;base64," + base64.b64encode(fichier.read_bytes()).decode()


def paysage(ville):
    # Ne pas attribuer le panorama d'une ville à une autre lors d'un import.
    nom = ville.casefold()
    return _image(nom) if nom in VILLES else ""
