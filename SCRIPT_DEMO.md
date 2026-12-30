# Script de Démonstration Vidéo (2 à 4 minutes) — Projet #22

**Durée cible :** 3 min 15 s  
**Objectif :** Montrer en direct le fonctionnement hors-ligne, la clarté de l'architecture, le cas normal (Mohammedia/Casablanca/Marrakech), la robustesse sur les anomalies et les tests automatisés.

---

## [0:00 – 0:25] Introduction & architecture
- **À l'écran :** Arborescence du dossier `projet_meteo_22/`.
- **Discours :**
  > « Bonjour, je vous présente notre projet #22 du module Compétences Numériques et Informatique à l'ENSET Mohammedia : un outil de prévision météorologique personnalisée avec visualisation et exportation. Il fonctionne 100 % hors-ligne, sans boîte noire pour les calculs, et sépare clairement la saisie, la validation, le calcul, l'affichage et l'exportation. »

---

## [0:25 – 1:15] Cas normal — Lancement CLI & analyse de Mohammedia
- **Action :** Lancer `python3 main.py`, choisir l'option `2` (synthèse), puis l'option `3` et sélectionner `Mohammedia`.
- **À montrer :**
  - 90 lignes valides (30 jours × 3 villes), 6 valeurs manquantes conservées à `None` (jamais remplacées par `0`).
  - Tableau d'évaluation anti-fuite sur 7 jours avec distinction claire :
    - `Estimation locale — Persistance` (`MAE = 1.57 °C`)
    - `Estimation locale — Moyenne mobile 3j` (`MAE = 1.33 °C`)
    - `Prévision externe — Service météo (API)` (`MAE = 0.44 °C` sur la colonne de référence)
- **Discours :**
  > « Pour chaque jour `t`, l'algorithme ne reçoit strictement que les données antérieures à `t` : aucune fuite temporelle n'est possible. Sur Mohammedia, la moyenne mobile 3 jours obtient une MAE de 1.33 °C contre 1.57 °C pour la persistance — des résultats vérifiés à la main au centième près dans `tests/verification_manuelle.md`. »

---

## [1:15 – 1:55] Alertes personnalisées, graphiques & exports
- **Action :** Choisir l'option `4` pour montrer la modification des seuils (ex. abaisser le seuil de vent ou conserver les défauts), puis l'option `5` (ou lancer `python3 main.py --demo`). Ouvrir :
  - `exports/graphique_temperatures_casablanca.png` (montrer la coupure du `27/12` liée à la valeur manquante)
  - `exports/graphique_evaluation_mohammedia.png`
  - `exports/graphique_indicateurs_casablanca.png`
  - `exports/bulletin_mohammedia.md` et `exports/email_bulletin_mohammedia.txt`
- **Discours :**
  > « Chaque export rappelle la ville, la date de génération, la dernière observation utilisée, le décompte exact des valeurs manquantes, la comparaison MAE et les alertes justifiées. Un brouillon d'e-mail prêt à l'envoi est généré localement sans serveur SMTP. »

---

## [1:55 – 2:40] Cas d'erreur & cas limites — Robustesse
- **Action :** Revenir au menu, option `1`, charger `data/meteo_anomalies.csv`.
- **À montrer :**
  - 16 lignes lues → 3 lignes valides conservées, **13 lignes rejetées** avec numéro de ligne et motif explicite (`degX`, `bar`, `litre`, `ratio`, date `2026-02-30`, doublon, humidité `125 %`, précipitation `-4.5 mm`, etc.).
- **Discours :**
  > « Aucune unité inconnue n'est devinée : chaque anomalie est rejetée proprement et journalisée dans `journal_rejets.csv`. De plus, une ligne avec des valeurs vides mais une date et des unités valides est conservée avec `None`, jamais remplacée par zéro. »

---

## [2:40 – 3:15] Tests automatisés & conclusion
- **Action :** Exécuter `pytest -v tests/test_meteo.py`.
- **À montrer :** Les **12 tests réussis (`12 passed`)** incluant la ville sans historique (`T-L1`), la preuve anti-fuite temporelle (`T-L2`), la garde division par zéro de la MAE (`T-L3`) et les unités inconnues (`T-E1`).
- **Discours :**
  > « Nos 12 tests automatisés couvrent les cas normaux, limites et d'erreur. L'extension Open-Meteo reste strictement optionnelle avec repli automatique hors-ligne. Merci pour votre attention ! »
