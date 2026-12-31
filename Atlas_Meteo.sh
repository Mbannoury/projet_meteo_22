#!/bin/sh
cd "$(dirname "$0")" || exit 1
if [ -x .venv/bin/python ]; then
    exec .venv/bin/python lancer.py --ouvrir
fi
echo "Première utilisation. Installer les dépendances dans le dossier .venv ?"
printf "Cette installation utilise Internet. Continuer [o/N] "
read -r reponse
case "$reponse" in
  o|O|oui|Oui) exec python3 lancer.py --installer --ouvrir ;;
  *) exit 0 ;;
esac
