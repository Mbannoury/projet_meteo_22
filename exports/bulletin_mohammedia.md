# Bulletin Météorologique Personnalisé — Mohammedia

- **Ville :** Mohammedia
- **Date de génération :** 2026-12-30 17:26:08
- **Dernière donnée utilisée :** 2026-12-30
- **Source des données :** Observation locale (`meteo_demo.csv`) + Prévision externe — Service météo (API)
- **Seuils actifs :** Chaleur forte > 35.0 °C | Froid < 8.0 °C | Vent fort > 40.0 km/h | Pluie abondante > 20.0 mm

## 1. Qualité des données

- **Valeurs manquantes pour Mohammedia :** 2
  - `2026-12-08` — `precipitation_mm` (conservé à `None`)
  - `2026-12-14` — `humidite_pct` (conservé à `None`)
- **Lignes rejetées (total fichier) :** 0

## 2. Prévisions pour le lendemain

Date cible : **`2026-12-31`**

| Méthode / Source | Température prévue (°C) | Statut | Détail |
|---|---:|---|---|
| Estimation locale — Persistance | 25.00 | OK | Basée sur l'observation du 2026-12-30. |
| Estimation locale — Moyenne mobile 3j | 23.33 | OK | Moyenne exacte sur 3 jours consécutifs. |
| Prévision externe — Service météo (API) | N/D | Indisponible | Source externe distincte |

## 3. Évaluation anti-fuite sur les 7 derniers jours

| Date | Observé (°C) | Persistance (°C) | Moy. mobile 3j (°C) | API ext. (°C) | |Err. Persist.| | |Err. MM 3j| |
|---|---:|---:|---:|---:|---:|---:|
| 2026-12-24 | 22.00 | 20.00 | 20.00 | 21.50 | 2.00 | 2.00 |
| 2026-12-25 | 21.00 | 22.00 | 20.33 | 21.80 | 1.00 | 0.67 |
| 2026-12-26 | 23.00 | 21.00 | 21.00 | 22.70 | 2.00 | 2.00 |
| 2026-12-27 | 24.00 | 23.00 | 22.00 | 23.60 | 1.00 | 2.00 |
| 2026-12-28 | 22.00 | 24.00 | 22.67 | 22.40 | 2.00 | 0.67 |
| 2026-12-29 | 23.00 | 22.00 | 23.00 | 22.80 | 1.00 | 0.00 |
| 2026-12-30 | 25.00 | 23.00 | 23.00 | 24.50 | 2.00 | 2.00 |

- **MAE — Estimation locale — Persistance :** 1.57 °C (n = 7) — OK
- **MAE — Estimation locale — Moyenne mobile 3j :** 1.33 °C (n = 7) — OK
- **Meilleure méthode locale :** **Estimation locale — Moyenne mobile 3j**

## 4. Alertes déclenchées

- **[MODÉRÉE] 2026-12-12 — Vent fort** (Observation locale) : Vitesse du vent de 44.00 km/h supérieure au seuil configuré de 40.0 km/h (+4.00 km/h).
- **[MODÉRÉE] 2026-12-12 — Pluie abondante** (Observation locale) : Cumul de précipitations de 24.50 mm supérieur au seuil configuré de 20.0 mm (+4.50 mm).

## 5. Graphiques générés

- temperatures : `graphique_temperatures_mohammedia.png`
- evaluation : `graphique_evaluation_mohammedia.png`
- indicateurs : `graphique_indicateurs_mohammedia.png`
