"""Lanceur CLI conservé à la racine du projet."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from atlas_meteo.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
