"""La feuille de style est incluse localement, sans chargement distant."""

from pathlib import Path

CSS_APPLICATION = (
    "<style>" + Path(__file__).with_name("atlas.css").read_text(encoding="utf-8") + "</style>"
)
