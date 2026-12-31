"""Façade de rétrocompatibilité pour les anciens imports `web_ui`."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from atlas_meteo.web_ui import *  # noqa: E402,F403
