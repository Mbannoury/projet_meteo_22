# Vérification Manuelle Pas à Pas — Mohammedia (7 derniers jours)

Ce document compare un **calcul entièrement réalisé à la main** sur les 7 dernières journées de la ville de **Mohammedia** (`2026-12-24` à `2026-12-30`, issues de `data/meteo_demo.csv`) avec la sortie exacte du programme Python (`main.py --demo` et `bulletin_mohammedia.json`).

---

## 1. Données d'entrée utilisées (observations locales en °C)

Aucune valeur manquante ni conversion d'unité n'intervient sur cette fenêtre (`J21` à `J30`), ce qui permet une lecture directe et une vérification transparente à l'oral.

| Date | Température observée `y_t` (°C) | Rôle |
|---|---:|---|
| `2026-12-21` | `21.00` | Contexte historique pour MM 3j (`24/12`) |
| `2026-12-22` | `19.00` | Contexte historique pour MM 3j (`24/12`, `25/12`) |
| `2026-12-23` | `20.00` | Contexte historique pour Persist. et MM 3j |
| `2026-12-24` | `22.00` | Jour évalué #1 |
| `2026-12-25` | `21.00` | Jour évalué #2 |
| `2026-12-26` | `23.00` | Jour évalué #3 |
| `2026-12-27` | `24.00` | Jour évalué #4 |
| `2026-12-28` | `22.00` | Jour évalué #5 |
| `2026-12-29` | `23.00` | Jour évalué #6 |
| `2026-12-30` | `25.00` | Jour évalué #7 |

---

## 2. Règles et formules appliquées (anti-fuite stricte)

Pour chaque jour cible `t`, **seules les observations de date strictement inférieure à `t`** sont utilisées :

1. **Persistance :** `ŷ_t = y_(t-1)`
2. **Moyenne mobile sur 3 jours :** `ŷ_t = (y_(t-1) + y_(t-2) + y_(t-3)) / 3` (arrondie à 2 décimales comme `round(moyenne, 2)` dans `forecasting.py`)
3. **Erreur absolue journalière :** `AE_t = |y_t - ŷ_t|`
4. **Erreur absolue moyenne (MAE) :** `MAE = (somme des AE_t) / n` (ici `n = 7`)

---

## 3. Détail des calculs à la main jour par jour

### Jour #1 — `2026-12-24` (`y = 22.00 °C`)
- **Persistance :** `y(23/12) = 20.00 °C` → `|22.00 - 20.00| = 2.00 °C`
- **MM 3j :** `(21.00 + 19.00 + 20.00) / 3 = 60.00 / 3 = 20.00 °C` → `|22.00 - 20.00| = 2.00 °C`

### Jour #2 — `2026-12-25` (`y = 21.00 °C`)
- **Persistance :** `y(24/12) = 22.00 °C` → `|21.00 - 22.00| = 1.00 °C`
- **MM 3j :** `(19.00 + 20.00 + 22.00) / 3 = 61.00 / 3 = 20.3333... ≈ 20.33 °C` → `|21.00 - 20.33| = 0.67 °C`

### Jour #3 — `2026-12-26` (`y = 23.00 °C`)
- **Persistance :** `y(25/12) = 21.00 °C` → `|23.00 - 21.00| = 2.00 °C`
- **MM 3j :** `(20.00 + 22.00 + 21.00) / 3 = 63.00 / 3 = 21.00 °C` → `|23.00 - 21.00| = 2.00 °C`

### Jour #4 — `2026-12-27` (`y = 24.00 °C`)
- **Persistance :** `y(26/12) = 23.00 °C` → `|24.00 - 23.00| = 1.00 °C`
- **MM 3j :** `(22.00 + 21.00 + 23.00) / 3 = 66.00 / 3 = 22.00 °C` → `|24.00 - 22.00| = 2.00 °C`

### Jour #5 — `2026-12-28` (`y = 22.00 °C`)
- **Persistance :** `y(27/12) = 24.00 °C` → `|22.00 - 24.00| = 2.00 °C`
- **MM 3j :** `(21.00 + 23.00 + 24.00) / 3 = 68.00 / 3 = 22.6666... ≈ 22.67 °C` → `|22.00 - 22.67| = 0.67 °C`

### Jour #6 — `2026-12-29` (`y = 23.00 °C`)
- **Persistance :** `y(28/12) = 22.00 °C` → `|23.00 - 22.00| = 1.00 °C`
- **MM 3j :** `(23.00 + 24.00 + 22.00) / 3 = 69.00 / 3 = 23.00 °C` → `|23.00 - 23.00| = 0.00 °C`

### Jour #7 — `2026-12-30` (`y = 25.00 °C`)
- **Persistance :** `y(29/12) = 23.00 °C` → `|25.00 - 23.00| = 2.00 °C`
- **MM 3j :** `(24.00 + 22.00 + 23.00) / 3 = 69.00 / 3 = 23.00 °C` → `|25.00 - 23.00| = 2.00 °C`

---

## 4. Calcul manuel des MAE sur 7 jours

- **MAE Persistance :**
  `(2.00 + 1.00 + 2.00 + 1.00 + 2.00 + 1.00 + 2.00) / 7 = 11.00 / 7 = 1.5714 °C` (affiché `1.57 °C`)
- **MAE Moyenne mobile 3j :**
  `(2.00 + 0.67 + 2.00 + 2.00 + 0.67 + 0.00 + 2.00) / 7 = 9.34 / 7 = 1.3343 °C` (affiché `1.33 °C`)

### Prévision pour le lendemain (`2026-12-31`)
- **Persistance :** `y(30/12) = 25.00 °C`
- **MM 3j :** `(22.00 + 23.00 + 25.00) / 3 = 70.00 / 3 = 23.3333... ≈ 23.33 °C`

---

## 5. Tableau comparatif : Calcul manuel vs Sortie Python

| Date | Obs. (°C) | Persist. (Manuel / Python) | MM 3j (Manuel / Python) | \|Err P\| (Manuel / Python) | \|Err MM\| (Manuel / Python) | Concordance |
|---|---:|---:|---:|---:|---:|---|
| `2026-12-24` | `22.00` | `20.00` / `20.00` | `20.00` / `20.00` | `2.00` / `2.00` | `2.00` / `2.00` | ✅ Exacte |
| `2026-12-25` | `21.00` | `22.00` / `22.00` | `20.33` / `20.33` | `1.00` / `1.00` | `0.67` / `0.67` | ✅ Exacte |
| `2026-12-26` | `23.00` | `21.00` / `21.00` | `21.00` / `21.00` | `2.00` / `2.00` | `2.00` / `2.00` | ✅ Exacte |
| `2026-12-27` | `24.00` | `23.00` / `23.00` | `22.00` / `22.00` | `1.00` / `1.00` | `2.00` / `2.00` | ✅ Exacte |
| `2026-12-28` | `22.00` | `24.00` / `24.00` | `22.67` / `22.67` | `2.00` / `2.00` | `0.67` / `0.67` | ✅ Exacte |
| `2026-12-29` | `23.00` | `22.00` / `22.00` | `23.00` / `23.00` | `1.00` / `1.00` | `0.00` / `0.00` | ✅ Exacte |
| `2026-12-30` | `25.00` | `23.00` / `23.00` | `23.00` / `23.00` | `2.00` / `2.00` | `2.00` / `2.00` | ✅ Exacte |
| **MAE (n=7)** | — | — | — | **`1.5714`** / **`1.5714`** | **`1.3343`** / **`1.3343`** | **✅ 100 % conforme** |

## 6. Conclusion de vérification

L'écart entre le calcul manuel et le programme Python est strictement égal à **`0.0000 °C`** sur les 7 journées, les deux MAE et la prévision du lendemain (`2026-12-31`). Ce résultat est également vérifié automatiquement par le test unitaire `test_tn3_previsions_et_mae_serie_connue` dans `tests/test_meteo.py`.
