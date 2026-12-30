# Résultats et Limites — Projet #22

**Titre :** Outil de Prévision Météorologique Personnalisée avec Visualisation et Exportation  
**Établissement :** ENSET Mohammedia — Module *Compétences Numériques et Informatique*

---

## 1. Méthodologie et formules implémentées

Toute la chaîne de traitement (validation des dates, normalisation des unités, suppression des doublons, prévisions, erreurs et alertes) est développée en **Python standard** sans bibliothèque statistique ou de prévision boîte noire.

### 1.1 Normalisation des unités
- **Température vers `°C`** : `°C` inchangé ; `°F → (T - 32) × 5 / 9` ; `K → T - 273.15` (avec `K ≥ 0`).
- **Vent vers `km/h`** : `km/h` inchangé ; `m/s → V × 3.6` ; `mph → V × 1.60934`.
- **Précipitations vers `mm`** : `mm` inchangé ; `cm → P × 10` ; `in → P × 25.4`.
- **Humidité** : `%` contrôlée dans `[0, 100]`.

### 1.2 Modèles locaux de prévision (anti-fuite stricte)
Pour un jour cible `t`, la fonction `filtrer_historique_strict(observations, t)` ne transmet **strictement** que les relevés de date `< t` :

- **Persistance (`Estimation locale — Persistance`) :**
  `ŷ_t = y_(t-1)` (dernière observation valide strictement antérieure à `t`). Si la veille immédiate est manquante, l'outil remonte au dernier jour valide et le signale explicitement.
- **Moyenne mobile sur 3 jours (`Estimation locale — Moyenne mobile 3j`) :**
  `ŷ_t = (1 / n_valides) × somme(y_k)` sur les observations valides parmi les 3 derniers enregistrements strictement antérieurs à `t`. Les valeurs manquantes (`None`) ne sont **jamais remplacées par 0**. Si `n_valides == 0`, la prévision vaut `None` (`"Non calculable"`).

### 1.3 Métriques d'évaluation (7 derniers jours disponibles)
- **Erreur absolue journalière :** `AE_t = |y_t - ŷ_t|`
- **Erreur absolue moyenne (MAE) :** `MAE = (somme des AE_t) / n`  
  Protection explicite contre la division par zéro : si `n == 0`, retour `None` avec le message `"Non calculable (aucune paire valide)"`.

---

## 2. Résultats clés obtenus sur `data/meteo_demo.csv`

Jeu de données : **90 enregistrements valides** (30 jours du `2026-12-01` au `2026-12-30` × 3 villes : Mohammedia, Casablanca, Marrakech), **0 ligne rejetée**, **6 valeurs manquantes** conservées à `None` (2 par ville).

### 2.1 Comparaison des erreurs absolues moyennes (MAE sur les 7 derniers jours)

| Ville | Jours valides `n` | MAE Persistance (locale) | MAE Moy. mobile 3j (locale) | MAE API externe (réf.) | Meilleure méthode locale |
|---|---:|---:|---:|---:|---|
| **Mohammedia** | `7` | `1.57 °C` (`1.5714`) | `1.33 °C` (`1.3343`) | `0.44 °C` | Moyenne mobile 3j |
| **Casablanca** | `6` *(27/12 manquant)* | `1.02 °C` (`1.0167`) | `1.17 °C` (`1.1667`) | `0.27 °C` | Persistance |
| **Marrakech** | `7` | `2.00 °C` | `2.33 °C` (`2.3343`) | `0.33 °C` | Persistance |

*Constat scientifique intéressant :*
- À **Mohammedia**, où la température oscille autour d'une tendance modérée, la **moyenne mobile 3j** lisse les variations et réduit la MAE de `0.24 °C` par rapport à la persistance.
- À **Casablanca** et **Marrakech**, où la température suit une progression marquée sur la semaine évaluée, la **persistance** réagit plus rapidement que la moyenne mobile (qui accuse un léger retard).
- Dans **Casablanca**, la valeur manquante de température du `2026-12-27` a réduit `n` à `6` pour la MAE sans jamais fausser la moyenne mobile avec un `0`.

### 2.2 Prévisions générées pour le lendemain (`2026-12-31`)

| Ville | Persistance (locale) | Moyenne mobile 3j (locale) | Prévision externe API |
|---|---:|---:|---|
| **Mohammedia** | `25.00 °C` | `23.33 °C` | Indisponible (hors-ligne) |
| **Casablanca** | `21.80 °C` | `21.07 °C` | Indisponible (hors-ligne) |
| **Marrakech** | `24.00 °C` | `22.17 °C` | Indisponible (hors-ligne) |

### 2.3 Alertes déclenchées (seuils par défaut : `> 35 °C`, `< 8 °C`, `> 40 km/h`, `> 20 mm`)

- **Mohammedia (2 alertes) :** Vent fort (`44.00 km/h`) et Pluie abondante (`24.50 mm`) le `2026-12-12`.
- **Casablanca (6 alertes) :** Vent fort les `05/12` (`45.99 km/h`), `12/12` (`48.00 km/h`), `13/12` (`42.00 km/h`) et `23/12` (`41.01 km/h`) ; Pluie abondante les `05/12` (`23.00 mm`) et `12/12` (`28.00 mm`).
- **Marrakech (3 alertes) :** Froid le `07/12` (`7.20 °C`) ; Chaleur forte les `14/12` (`36.20 °C`) et `15/12` (`37.50 °C`).

### 2.4 Validation de robustesse sur `data/meteo_anomalies.csv`
- **16 lignes lues → 3 lignes valides conservées** (dont 1 ligne contenant 2 valeurs manquantes légitimes) et **13 lignes rejetées** avec numéro de ligne et motif explicite :
  - 1 doublon `(Mohammedia, 2026-12-01)`
  - 4 unités inconnues (`degX`, `bar`, `litre`, `ratio`)
  - 2 dates invalides (`2026-02-30`, `15/12/2026`)
  - 1 valeur non numérique (`vingt-deux`)
  - 2 valeurs hors bornes physiques (`125 %`, `-4.5 mm`)
  - 1 unité manquante, 1 nom de ville manquant, 1 source inconnue.

---

## 3. Distinction essentielle : Estimations locales vs Service météo externe (API)

| Aspect | Estimation locale (`Persistance` / `Moyenne mobile 3j`) | Prévision externe (`Service météo — API`) |
|---|---|---|
| **Origine** | Calculs Python déterministes sur l'historique local | Modèles numériques physiques nationaux/internationaux (ex. Open-Meteo) |
| **Étiquette dans l'outil** | `Estimation locale — Persistance` / `Estimation locale — Moyenne mobile 3j` | `Prévision externe — Service météo (API)` |
| **Dépendance réseau** | Aucune (100 % hors-ligne) | Connexion Internet requise (repli hors-ligne automatique) |
| **Données utilisées** | Uniquement la série temporelle univariée passée (`date < t`) | Cartes atmosphériques, pression, vents en altitude, radar, satellites |
| **Précision typique** | Référence pédagogique simple (MAE ~1 à 2.3 °C sur notre jeu) | Bien plus précise (MAE ~0.3 à 0.4 °C sur les valeurs de référence du jeu) |

---

## 4. Limites connues et pistes d'amélioration

1. **Modèles univariés simples :** la persistance et la moyenne mobile 3j ignorent le vent, la pression atmosphérique, l'humidité ou les fronts pluvieux ; elles ne peuvent donc pas anticiper une rupture météorologique brutale.
2. **Retard de phase de la moyenne mobile :** en période de hausse ou de baisse continue, la moyenne mobile sous-estime ou surestime systématiquement la tendance récente.
3. **Échantillon d'évaluation court (7 jours) :** la MAE calculée sur 6 à 7 journées reflète le comportement local récent mais ne suffit pas à établir la supériorité statistique d'une méthode sur toute une saison.
4. **Absence d'intervalle de confiance :** le programme fournit une estimation ponctuelle sans borne d'incertitude.
5. **Envoi d'e-mail non automatisé :** pour rester 100 % hors-ligne et sans gestion de mots de passe SMTP, l'outil génère un brouillon prêt à l'envoi (`email_bulletin_<ville>.txt`) plutôt que d'expédier réellement le courriel.

**Pistes d'évolution :** ajout d'un lissage exponentiel simple (toujours en Python standard), évaluation glissante sur 30 jours, ajout de l'export PDF direct, et comparaison systématique avec des relevés Open-Meteo archivés.
