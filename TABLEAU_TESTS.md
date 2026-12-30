# Tableau Formel des Tests — Projet #22

**Suite exécutée :** `pytest -v tests/test_meteo.py`  
**Environnement :** Python 3.12.3, pytest 7.4.4, matplotlib 3.6.3  
**Bilan global :** **12 tests réussis / 12 (100 % PASS)** — 4 cas normaux, 4 cas limites, 4 cas d'erreur.

| ID | Type | Entrée / Scénario testé | Résultat attendu | Résultat obtenu | Statut |
|---|---|---|---|---|---|
| **T-N1** | Normal | Chargement de `data/meteo_demo.csv` (90 lignes = 30 j × 3 villes) + conversions `77 °F`, `300.15 K`, `10 m/s`, `1.5 cm`, `1 in` | 90 lignes valides, 0 rejet, 3 villes de 30 j ; conversions exactes : `25.0 °C`, `27.0 °C`, `36.0 km/h`, `15.0 mm`, `25.4 mm` | 90 valides, 0 rejet, toutes les conversions exactes | **RÉUSSI** |
| **T-N2** | Normal | Chargement de `data/meteo_demo.json` (version JSON hors-ligne) | 90 enregistrements valides, 0 rejet, cohérence complète avec le CSV | 90 enregistrements valides, 0 rejet | **RÉUSSI** |
| **T-N3** | Normal | Série déterministe de Mohammedia (`2026-12-21` à `2026-12-30`), évaluation sur les 7 derniers jours | Pour le `24/12` : Persist = `20.0`, MM 3j = `20.0`, AE = `2.0` ; `MAE Persist = 11/7 = 1.5714`, `MAE MM 3j = 9.34/7 = 1.3343` | Valeurs identiques au calcul manuel (`1.5714` et `1.3343`), meilleure méthode = Moyenne mobile 3j | **RÉUSSI** |
| **T-N4** | Normal | Observations déclenchant chaleur (`38 °C`), froid (`6 °C`), vent (`45 km/h`), pluie (`25 mm`) + export complet | 4 types d'alertes détectés + alerte prévue ; 3 graphiques PNG + TXT, MD, CSV, JSON, e-mail et journal des rejets créés | Tous les types d'alertes déclenchés et tous les fichiers générés avec libellés explicites | **RÉUSSI** |
| **T-L1** | Limite | Ville sans aucun historique (`observations = []`) | Message explicite `"Aucun historique"`, MAE à `None`, aucun plantage | `statut="Aucun historique"`, MAE=`None`, `detecter_alertes([]) == []` | **RÉUSSI** |
| **T-L2** | Limite | Test anti-fuite temporelle : modification radicale des dates `>= 2026-12-04` (`59.0 °C` et `-40.0 °C`) | Les prévisions pour `2026-12-04` restent rigoureusement inchangées | Persistance = `22.0 °C` et MM 3j = `20.0 °C` avant et après modification | **RÉUSSI** |
| **T-L3** | Limite | Fenêtre de 3 jours contenant `[20.0, None, 24.0]` + appel `calculer_mae([None, None])` | MM 3j = `(20+24)/2 = 22.0` (et non `14.67`), `n_valides=2`, Persist=`24.0` ; MAE=`None`, `"Non calculable (aucune paire valide)"` | MM 3j = `22.0`, `n_valides=2`, Persist=`24.0` ; garde division par zéro validée | **RÉUSSI** |
| **T-L4** | Limite | Sélection de plage de dates vide (`2027-01-01` à `2027-01-10`) + série composée uniquement de `None` | Liste vide sans exception ; prévision et MAE retournées à `None` (`"Non calculable"`) | Retour `[]`, `valeur=None`, `statut="Non calculable"`, MAE=`None` | **RÉUSSI** |
| **T-E1** | Erreur | Unités inconnues (`degX`, `bar`, `litre`, `ratio`) dans `data/meteo_anomalies.csv` | Rejet explicite de chaque unité inconnue avec motif dans `rejets` ; conservation des 3 lignes valides | 3 valides conservées, 13 rejets journalisés contenant explicitement `degX`, `bar`, `litre` et `ratio` | **RÉUSSI** |
| **T-E2** | Erreur | Fichier CSV inexistant, fichier CSV vide et fichier JSON syntaxiquement invalide | Retour `ok=False` avec message clair en français, aucune exception levée | `ok=False` avec messages `"introuvable"`, `"vide"` et `"invalide"` | **RÉUSSI** |
| **T-E3** | Erreur | Dates impossibles ou mal formées (`2026-02-30`, `2026-13-01`, `15/12/2026`, `2026-02-29`) vs dates valides (`2026-12-30`, `2024-02-29`) | Rejet des dates invalides et acceptation des dates valides (y compris bissextile 2024) | Validation strictement conforme sur les 6 cas testés | **RÉUSSI** |
| **T-E4** | Erreur | Doublon `(Casablanca, 2026-12-01)`, humidité `125 %` et précipitation `-5 mm` | 1re ligne valide conservée (`20.0 °C`), doublon compté et rejeté, 2 valeurs hors bornes rejetées | 1 valide (`20.0 °C`), `total_doublons=1`, `total_rejetees=3` | **RÉUSSI** |
