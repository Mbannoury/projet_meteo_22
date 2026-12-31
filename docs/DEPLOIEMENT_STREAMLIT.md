# Lancement et dépannage

Les commandes Linux et Windows figurent dans [le guide principal](../README.md). L’option `--server.address 127.0.0.1` réserve le serveur à l’ordinateur local. Le mode terminal laisse le choix du navigateur. Les lanceurs Atlas_Meteo.cmd et Atlas_Meteo.sh ajoutent `--ouvrir` pour ouvrir automatiquement l’adresse locale. Aucun hébergement distant n’est nécessaire.

## Installation manuelle sous Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1
```

## Installation manuelle sous Windows

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

## Vérifier l’installation

- Ouvrir le terminal dans le dossier contenant app.py et .streamlit. Utiliser le même Python pour installer et lancer. Vérifier les dépendances avec `python -m pip check`.
- Si le port est occupé, lancer `python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8522` et ouvrir [le port alternatif](http://127.0.0.1:8522).
- Sous Windows, l’utilisation directe de l’exécutable de l’environnement évite d’avoir à activer un script PowerShell. Conserver tzdata pour le fuseau Africa/Casablanca.
- Si un fichier est refusé, enregistrer en UTF-8, utiliser une virgule ou un point-virgule comme séparateur et vérifier les noms du modèle. Une observation future n’est pas admise. Contrôler la date de l’ordinateur.
- Si Open-Meteo échoue, le traitement local continue. Réessayer ultérieurement, ou retirer les données externes déjà présentes avec le bouton prévu.
- Les dépendances de développement ajoutent pytest. Les essais Chromium ont été réalisés séparément, sans dépendance navigateur dans la distribution.

## Hébergement facultatif

Pour un hébergement Streamlit, conserver l’arborescence, indiquer app.py comme point d’entrée et installer requirements.txt. Un serveur distant traite les fichiers importés sur cet hôte. Ne publier que les exemples fictifs. Le projet livré a été testé en local sous Linux. Aucun déploiement public ni test Windows n’a été effectué.
