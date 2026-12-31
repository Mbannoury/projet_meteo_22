"""Point de départ commun à Windows et Linux. Aucune installation implicite."""

import argparse
import subprocess
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
ENV = DOSSIER / ".venv"
PYTHON_LOCAL = ENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def executer(python, *arguments):
    subprocess.run([str(python), *arguments], cwd=DOSSIER, check=True)


def main():
    parser = argparse.ArgumentParser(description="Lancer Atlas Météo sur cet ordinateur.")
    parser.add_argument(
        "--installer",
        action="store_true",
        help="Créer .venv et installer les dépendances avant le lancement.",
    )
    parser.add_argument(
        "--verifier", action="store_true", help="Contrôler l’installation sans démarrer le serveur."
    )
    parser.add_argument(
        "--ouvrir", action="store_true", help="Ouvrir l’application dans le navigateur par défaut."
    )
    parser.add_argument("--port", type=int, default=8501, help="Port local (8501 par défaut).")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Choisissez Python 3.11 ou une version plus récente.")
    if not 1 <= args.port <= 65535:
        parser.error("Le port doit être compris entre 1 et 65535.")
    try:
        if args.installer:
            if not PYTHON_LOCAL.is_file():
                executer(sys.executable, "-m", "venv", ".venv")
            executer(PYTHON_LOCAL, "-m", "pip", "install", "-r", "requirements.txt")
        python = PYTHON_LOCAL if PYTHON_LOCAL.is_file() else sys.executable
        if args.verifier:
            executer(
                python,
                "-c",
                "import streamlit, altair, pandas, matplotlib, reportlab, requests, tzdata",
            )
            executer(python, "-m", "pip", "check")
            print("Les dépendances sont disponibles. Vous pouvez lancer Atlas Météo.")
            return 0
        print(
            f"Ouvrez http://127.0.0.1:{args.port} et gardez cette fenêtre ouverte. Ctrl+C pour arrêter.",
            flush=True,
        )
        executer(
            python,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.address",
            "127.0.0.1",
            "--server.port",
            str(args.port),
            "--server.headless",
            "false" if args.ouvrir else "true",
        )
    except KeyboardInterrupt:
        return 0
    except (OSError, subprocess.CalledProcessError):
        print(
            "Le démarrage a échoué. Pour une première installation, ajoutez --installer. Si le port est occupé, essayez --port 8522.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
