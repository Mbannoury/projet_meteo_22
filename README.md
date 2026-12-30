# Projet #22 — Outil de Prévision Météorologique Personnalisée avec Visualisation et Exportation

**Établissement :** ENSET Mohammedia  
**Module :** Compétences Numériques et Informatique  
**Langage :** Python 3.10+ (testé avec Python 3.12.3)

---

## 1. Présentation du projet

Cette application fonctionne **100 % hors-ligne** à partir de fichiers locaux CSV ou JSON et implémente **sans boîte noire** l'ensemble de la logique métier : contrôle strict des dates ISO, normalisation explicite des unités, suppression des doublons, prévisions par persistance et moyenne mobile sur 3 jours, évaluation anti-fuite temporelle sur 7 jours (AE et MAE), détection d'alertes configurables, visualisations Matplotlib et exportation de bulletins (TXT, Markdown, CSV, JSON) accompagnés d'un brouillon d'e-mail prêt à l'envoi.

Une extension optionnelle permet d'interroger **Open-Meteo** (sans clé API) avec repli automatique et propre vers les fichiers locaux en cas d'absence de réseau.

---

## 2. Flux de données (architecture en couches)

```text
Saisie (io_loader.py)
   → Validation & Normalisation (validation.py)
      → Calculs de prévision, MAE & alertes (forecasting.py, alerts.py)
         → Affichage CLI & Graphiques PNG (main.py, visualization.py)
            → Sauvegarde bulletins, logs & brouillon e-mail (export.py)
```

---

## 3. Structure du dossier

```text
projet_meteo_22/
├── config.py               # Seuils, unités supportées, bornes physiques, chemins, libellés
├── io_loader.py            # Lecture CSV/JSON locale + extension Open-Meteo avec repli hors-ligne
├── validation.py           # Dates ISO, unités, bornes, valeurs manquantes, doublons, rejets
├── forecasting.py          # Persistance, moyenne mobile 3j, évaluation anti-fuite 7j, MAE
├── alerts.py               # Détection d'alertes configurables (chaleur, froid, vent, pluie)
├── visualization.py        # 3 graphiques Matplotlib (PNG) avec titres, axes, légendes et unités
├── export.py               # Export TXT, MD, CSV, JSON, journal des rejets, brouillon e-mail
├── main.py                 # Menu CLI interactif en français (+ mode --demo)
├── app.py                  # Interface web Streamlit complète (5 onglets, import CSV/JSON)
├── web_ui.py               # Composants visuels HTML/CSS, graphiques interactifs Altair et ZIP
├── .streamlit/
│   └── config.toml         # Configuration du thème et du serveur Streamlit
├── .gitignore              # Fichiers temporaires exclus de Git
├── requirements.txt        # Dépendances Python
├── DEPLOIEMENT_STREAMLIT.md # Guide d'hébergement gratuit sur Streamlit Community Cloud
├── data/
│   ├── meteo_demo.csv      # 30 jours × 3 villes (Mohammedia, Casablanca, Marrakech)
│   ├── meteo_demo.json     # Version JSON hors-ligne équivalente
│   └── meteo_anomalies.csv # Jeu de test dédié aux erreurs, doublons et unités inconnues
├── exports/                # Graphiques PNG, bulletins, journal des rejets, brouillons e-mail
├── tests/
│   ├── test_meteo.py       # Suite automatisée (12 cas : 4 normaux, 4 limites, 4 erreurs)
│   └── verification_manuelle.md # Vérification pas à pas à la main vs Python
├── README.md               # Guide d'utilisation et architecture
├── RESULTATS_ET_LIMITES.md # Méthodologie, formules, résultats, limites, local vs API
├── TABLEAU_TESTS.md        # Tableau formel des 12 cas de test
└── SCRIPT_DEMO.md          # Script de démonstration vidéo (2 à 4 minutes)
```

---

## 4. Dépendances et installation

### Bibliothèque requise pour les graphiques
- `matplotlib` (seule dépendance externe indispensable pour la génération des fichiers `.png`)

### Bibliothèques strictement optionnelles
- `requests` (uniquement pour l'extension optionnelle Open-Meteo en direct ; sans elle, le programme bascule proprement en mode hors-ligne)
- `pytest` (uniquement pour exécuter automatiquement la suite de tests)

```bash
pip install -r requirements.txt
```

---

## 5. Guide de lancement

### Mode menu interactif (recommandé pour la soutenance)
```bash
cd projet_meteo_22
python3 main.py
```

Options proposées dans le menu :
1. Charger un fichier local (`.csv` ou `.json`)
2. Afficher la synthèse des données, valeurs manquantes et lignes rejetées
3. Analyser une ville (prévisions + évaluation anti-fuite 7 jours + MAE + alertes)
4. Modifier les seuils d'alerte personnalisés à l'exécution
5. Générer les 3 graphiques PNG et exporter les bulletins (+ brouillon e-mail)
6. *[Optionnel]* Récupérer les prévisions externes via Open-Meteo (repli hors-ligne)
7. Lancer la démonstration complète sur toutes les villes
8. Quitter

### Mode démonstration directe (génère tous les exports des 3 villes)
```bash
python3 main.py --demo
```

### Charger un fichier spécifique (ex. JSON ou fichier d'anomalies)
```bash
python3 main.py --fichier data/meteo_demo.json
python3 main.py --fichier data/meteo_anomalies.csv
```

### Mode interface web (Streamlit — local ou hébergé en ligne)
```bash
streamlit run app.py
```
Voir le guide complet d'hébergement gratuit via GitHub dans `DEPLOIEMENT_STREAMLIT.md`.

### Lancer les tests automatisés
```bash
pytest -v tests/test_meteo.py
```

---

## 6. Règles strictes de qualité des données

| Règle | Comportement implémenté |
|---|---|
| Unités supportées | Température (`°C`/`C`, `°F`/`F`, `K` → `°C`), Vent (`km/h`, `m/s`, `mph` → `km/h`), Précipitation (`mm`, `cm`, `in` → `mm`), Humidité (`%`) |
| Unité inconnue ou absente | **Rejet explicite** de la ligne (aucune conversion devinée) + inscription dans `journal_rejets.csv` et `journal_rejets.txt` |
| Dates | Format ISO strict `AAAA-MM-JJ` avec contrôle des mois et années bissextiles ; tri chronologique par ville |
| Valeurs manquantes | Conservées à `None` (**jamais remplacées par `0`**), recensées exactement par ville et date |
| Doublons `(ville, date, source)` | Première occurrence **valide** conservée ; occurrences suivantes rejetées et journalisées |
| Bornes physiques | Température `[-90, 60] °C`, Vent `[0, 450] km/h`, Précipitation `[0, 2000] mm`, Humidité `[0, 100] %` |
| Anti-fuite temporelle | Pour prévoir `t`, seules les observations strictement `< t` sont transmises aux algorithmes |
