# Bulletin Météorologique Personnalisé — Marrakech

- **Ville :** Marrakech
- **Date de génération :** 2026-12-30 14:44:12
- **Dernière donnée utilisée :** 2026-12-30
- **Source des données :** Observation locale (`meteo_demo.csv`) + Prévision externe — Service météo (API)
- **Seuils actifs :** Chaleur forte > 35.0 °C | Froid < 8.0 °C | Vent fort > 40.0 km/h | Pluie abondante > 20.0 mm

## 1. Qualité des données

- **Valeurs manquantes pour Marrakech :** 2
  - `2026-12-11` — `vent_kmh` (conservé à `None`)
  - `2026-12-27` — `precipitation_mm` (conservé à `None`)
- **Lignes rejetées (total fichier) :** 0

## 2. Prévisions pour le lendemain

Date cible : **`2026-12-31`**

| Méthode / Source | Température prévue (°C) | Statut | Détail |
|---|---:|---|---|
| Estimation locale — Persistance | 24.00 | OK | Basée sur l'observation du 2026-12-30. |
| Estimation locale — Moyenne mobile 3j | 22.17 | OK | Moyenne exacte sur 3 jours consécutifs. |
| Prévision externe — Service météo (API) | N/D | Indisponible | Source externe distincte |

## 3. Évaluation anti-fuite sur les 7 derniers jours

| Date | Observé (°C) | Persistance (°C) | Moy. mobile 3j (°C) | API ext. (°C) | |Err. Persist.| | |Err. MM 3j| |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-24 | 17.50 | 15.00 | 16.50 | 17.20 | 2.50 | 1.00 |
| 2026-12-25 | 19.00 | 17.50 | 16.33 | 18.80 | 1.50 | 2.67 |
| 2026-12-26 | 21.50 | 19.00 | 17.17 | 21.10 | 2.50 | 4.33 |
| 2026-12-27 | 23.00 | 21.50 | 19.33 | 22.70 | 1.50 | 3.67 |
| 2026-12-28 | 22.00 | 23.00 | 21.17 | 22.30 | 1.00 | 0.83 |
| 2026-12-29 | 20.50 | 22.00 | 22.17 | 20.90 | 1.50 | 1.67 |
| 2026-12-30 | 24.00 | 20.50 | 21.83 | 23.60 | 3.50 | 2.17 |

- **MAE — Estimation locale — Persistance :** 2.00 °C (n = 7) — OK
- **MAE — Estimation locale — Moyenne mobile 3j :** 2.33 °C (n = 7) — OK
- **Meilleure méthode locale :** **Estimation locale — Persistance**

## 4. Alertes déclenchées

- **[MODÉRÉE] 2026-12-07 — Froid** (Observation locale) : Température observée de 7.20 °C inférieure au seuil configuré de 8.0 °C (-0.80 °C).
- **[MODÉRÉE] 2026-12-14 — Chaleur forte** (Observation locale) : Température observée de 36.20 °C supérieure au seuil configuré de 35.0 °C (+1.20 °C).
- **[MODÉRÉE] 2026-12-15 — Chaleur forte** (Observation locale) : Température observée de 37.50 °C supérieure au seuil configuré de 35.0 °C (+2.50 °C).

## 5. Graphiques générés

- temperatures : `graphique_temperatures_marrakech.png`
- evaluation : `graphique_evaluation_marrakech.png`
- indicateurs : `graphique_indicateurs_marrakech.png`
