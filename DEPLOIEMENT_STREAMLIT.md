# Guide de Déploiement Web — Streamlit Community Cloud

Ce guide explique comment héberger gratuitement **Projet #22** en ligne avec un lien public prêt à partager pendant la soutenance à l'ENSET Mohammedia.

---

## 1. Fichiers préparés pour le déploiement

- `app.py` : interface web Streamlit en français en **5 onglets** réutilisant directement les modules métier locaux (`io_loader.py`, `validation.py`, `forecasting.py`, `alerts.py`, `visualization.py`, `export.py`) avec **importation CSV/JSON**, **comparaison multi-villes**, **banc de test interactif** et **export ZIP complet**.
- `web_ui.py` : thème CSS, cartes HTML sécurisées, graphiques interactifs Altair, synthèse multi-villes et génération d'archive ZIP.
- `.streamlit/config.toml` : thème clair académique et mode `headless` serveur.
- `requirements.txt` : dépendances installées automatiquement par Streamlit Cloud (`streamlit>=1.50.0`, `matplotlib>=3.6.0`, `requests>=2.28.0`). `pytest` est séparé dans `requirements-dev.txt`.
- `.gitignore` : exclut les fichiers temporaires Python (`__pycache__`, `.pytest_cache`).

---

## 2. Tester la version web en local

```bash
cd projet_meteo_22
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Utiliser `python -m pip` et `python -m streamlit` garantit que les deux commandes pointent vers **le même environnement Python**.

Votre navigateur s'ouvrira sur `http://localhost:8501`.

### Dépannage rapide

- **`ModuleNotFoundError: No module named 'matplotlib'`** : cela arrive lorsque `streamlit` a été installé dans un autre environnement virtuel que `matplotlib` (ou avant l'installation de `requirements.txt`).
  1. Installez `matplotlib` dans le **même** environnement que `streamlit` :
     ```bash
     python -m pip install -r requirements.txt
     python -m streamlit run app.py
     ```
  2. Désormais, même si `matplotlib` est absent, **l'application ne plante plus** : les prévisions, la MAE, les alertes, les bulletins (TXT/MD/CSV/JSON) et le contrôle qualité fonctionnent, et l'onglet Graphiques affiche un message d'aide clair.
- **Avertissement `server.enableCORS=false`** : déjà corrigé dans `.streamlit/config.toml` (`enableCORS = true`, `enableXsrfProtection = true`).
- **Dépendances de test** : `pytest` est séparé dans `requirements-dev.txt` pour garder `requirements.txt` léger et rapide sur Streamlit Community Cloud.

---

## 3. Héberger gratuitement sur Streamlit Community Cloud (via GitHub)

### Étape 1 — Créer un dépôt GitHub et envoyer le projet
Créez un dépôt vide sur GitHub (par exemple `projet-meteo-22`), puis exécutez dans `projet_meteo_22/` :

```bash
git init
git add .
git commit -m "Projet #22 ENSET : application meteo locale + interface Streamlit"
git branch -M main
git remote add origin https://github.com/<VOTRE_COMPTE>/projet-meteo-22.git
git push -u origin main
```

### Étape 2 — Déployer sur Streamlit Community Cloud
1. Rendez-vous sur https://share.streamlit.io et connectez-vous avec votre compte GitHub.
2. Cliquez sur **New app** (*Create app*).
3. Renseignez :
   - **Repository :** `<VOTRE_COMPTE>/projet-meteo-22`
   - **Branch :** `main`
   - **Main file path :** `app.py`
4. Cliquez sur **Deploy!**.

Après 1 à 2 minutes d'installation des dépendances, vous obtiendrez une URL publique de la forme :
`https://<nom-du-projet>.streamlit.app`

---

## 4. Fonctionnalités disponibles en ligne

- Bascule immédiate entre `meteo_demo.csv`, `meteo_demo.json`, `meteo_anomalies.csv` et **un fichier CSV/JSON importé depuis l'ordinateur de l'utilisateur** (+ modèle CSV téléchargeable).
- **Tableau de bord interactif** : cartes KPI, prévisions du lendemain (`Persistance`, `Moyenne mobile 3j`, `API externe`), courbes Altair zoomables avec filtre de période, indicateurs vent/pluie/humidité et évaluation anti-fuite 7 jours (MAE).
- **Comparaison multi-villes** : tableau synthétique et graphiques comparatifs des MAE et plages de températures.
- **Graphiques & Exports** : visualisation et téléchargement des **3 graphiques PNG Matplotlib**, aperçus en direct (`Markdown`, `TXT`, `Brouillon e-mail`, `JSON`), fichiers individuels et **archive ZIP complète** (par ville ou toutes les villes).
- **Alertes & Qualité** : alertes filtrables par gravité, valeurs manquantes (`None`, jamais `0`), graphique des catégories de rejets avec recherche, et audit des conversions d'unités.
- **Méthodologie & Soutenance** : architecture en 5 couches, formules, comparaison local vs API, testeur interactif de date/unité, vérification manuelle Mohammedia et tableau formel des 12 tests.
- Sélection de la ville, seuils d'alerte personnalisables avec bouton de réinitialisation, et repli automatique propre si Open-Meteo est indisponible.

> **Remarque importante pour la soutenance :** l'application CLI `main.py` reste intacte et utilisable 100 % hors-ligne en parallèle de `app.py`.
