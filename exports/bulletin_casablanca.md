# Bulletin Météorologique Personnalisé — Casablanca

- **Ville :** Casablanca
- **Date de génération :** 2026-12-30 14:44:10
- **Dernière donnée utilisée :** 2026-12-30
- **Source des données :** Observation locale (`meteo_demo.csv`) + Prévision externe — Service météo (API)
- **Seuils actifs :** Chaleur forte > 35.0 °C | Froid < 8.0 °C | Vent fort > 40.0 km/h | Pluie abondante > 20.0 mm

## 1. Qualité des données

- **Valeurs manquantes pour Casablanca :** 2
  - `2026-12-25` — `humidite_pct` (conservé à `None`)
  - `2026-12-27` — `temperature_c` (conservé à `None`)
- **Lignes rejetées (total fichier) :** 0

## 2. Prévisions pour le lendemain

Date cible : **`2026-12-31`**

| Méthode / Source | Température prévue (°C) | Statut | Détail |
|---|---:|---|---|
| Estimation locale — Persistance | 21.80 | OK | Basée sur l'observation du 2026-12-30. |
| Estimation locale — Moyenne mobile 3j | 21.07 | OK | Moyenne exacte sur 3 jours consécutifs. |
| Prévision externe — Service météo (API) | N/D | Indisponible | Source externe distincte |

## 3. Évaluation anti-fuite sur les 7 derniers jours

| Date | Observé (°C) | Persistance (°C) | Moy. mobile 3j (°C) | API ext. (°C) | |Err. Persist.| | |Err. MM 3j| |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-24 | 20.50 | 18.90 | 19.70 | 20.20 | 1.60 | 0.80 |
| 2026-12-25 | 21.20 | 20.50 | 19.60 | 21.00 | 0.70 | 1.60 |
| 2026-12-26 | 22.00 | 21.20 | 20.20 | 21.80 | 0.80 | 1.80 |
| 2026-12-27 | N/D | 22.00 | 21.23 | 22.20 | N/D | N/D |
| 2026-12-28 | 21.00 | 22.00 | 21.60 | 21.20 | 1.00 | 0.60 |
| 2026-12-29 | 20.40 | 21.00 | 21.50 | 20.80 | 0.60 | 1.10 |
| 2026-12-30 | 21.80 | 20.40 | 20.70 | 21.50 | 1.40 | 1.10 |

- **MAE — Estimation locale — Persistance :** 1.02 °C (n = 6) — OK
- **MAE — Estimation locale — Moyenne mobile 3j :** 1.17 °C (n = 6) — OK
- **Meilleure méthode locale :** **Estimation locale — Persistance**

## 4. Alertes déclenchées

- **[MODÉRÉE] 2026-12-05 — Vent fort** (Observation locale) : Vitesse du vent de 45.99 km/h supérieure au seuil configuré de 40.0 km/h (+5.99 km/h).
- **[MODÉRÉE] 2026-12-05 — Pluie abondante** (Observation locale) : Cumul de précipitations de 23.00 mm supérieur au seuil configuré de 20.0 mm (+3.00 mm).
- **[MODÉRÉE] 2026-12-12 — Vent fort** (Observation locale) : Vitesse du vent de 48.00 km/h supérieure au seuil configuré de 40.0 km/h (+8.00 km/h).
- **[MODÉRÉE] 2026-12-12 — Pluie abondante** (Observation locale) : Cumul de précipitations de 28.00 mm supérieur au seuil configuré de 20.0 mm (+8.00 mm).
- **[MODÉRÉE] 2026-12-13 — Vent fort** (Observation locale) : Vitesse du vent de 42.00 km/h supérieure au seuil configuré de 40.0 km/h (+2.00 km/h).
- **[MODÉRÉE] 2026-12-23 — Vent fort** (Observation locale) : Vitesse du vent de 41.01 km/h supérieure au seuil configuré de 40.0 km/h (+1.01 km/h).

## 5. Graphiques générés

- temperatures : `graphique_temperatures_casablanca.png`
- evaluation : `graphique_evaluation_casablanca.png`
- indicateurs : `graphique_indicateurs_casablanca.png`
