# Vérification manuelle à Mohammedia

Les températures fictives du 21 au 30 décembre 2026 sont, dans l’ordre, 21, 19, 20, 22, 21, 23, 24, 22, 23 et 25 °C. Le calcul suivant utilise des fractions pour ne pas arrondir les erreurs quotidiennes.

Pour le 25 décembre, la dernière température connue est celle du 24, soit 22 °C. La fenêtre contient les 22, 23 et 24 décembre. La moyenne vaut (19 + 20 + 22) / 3 = 61/3 °C. Le relevé du 25, soit 21 °C, sert seulement à l’évaluation. Les erreurs valent donc 1 et 2/3 °C.

| Jour de décembre | Mesure | Persistance | MM manuelle | MM Python affichée | Erreur P | Erreur MM exacte |
|---|---:|---:|---:|---:|---:|---:|
| 24 | 22 | 20 | 60/3 | 20,0000 | 2 | 2 |
| 25 | 21 | 22 | 61/3 | 20,3333 | 1 | 2/3 |
| 26 | 23 | 21 | 63/3 | 21,0000 | 2 | 2 |
| 27 | 24 | 23 | 66/3 | 22,0000 | 1 | 2 |
| 28 | 22 | 24 | 68/3 | 22,6667 | 2 | 2/3 |
| 29 | 23 | 22 | 69/3 | 23,0000 | 1 | 0 |
| 30 | 25 | 23 | 69/3 | 23,0000 | 2 | 2 |

Les sept cibles sont communes aux deux méthodes. Pour la persistance, (2 + 1 + 2 + 1 + 2 + 1 + 2) / 7 = 11/7, soit **1,5714 °C**. Pour la moyenne mobile, (2 + 2/3 + 2 + 2 + 2/3 + 0 + 2) / 7 = (28/3) / 7 = 4/3, soit **1,3333 °C**. Arrondir les deux tiers à 0,67 avant l’addition donnait 1,3343 °C dans l’archive.

Le 31 décembre, la persistance reprend les **25 °C** du 30. La moyenne des 28, 29 et 30 vaut (22 + 23 + 25) / 3 = **70/3 °C**, soit 23,33 °C affichés. Il n’existe aucune mesure du 31 dans le fichier et donc aucune erreur pour ce jour.

## Reproduction

Depuis la racine du projet, lancer les commandes suivantes dans l’environnement installé.

```sh
python -c "from services import verifier_concordance_manuelle as verifier; v=verifier(); print(v['mae_persistance'], v['mae_mm3'], v['ecart_max'])"
python main.py --demo --ville Mohammedia
```

La vérification Python retourne 1,5714285714285714 et 1,3333333333333337. L’écart maximal quotidien affiché à six décimales est 0,000000 °C. Le contrôle accepte un écart inférieur à 0,000001 °C pour les flottants. Le tableau de référence est réservé à cette vérification. L’application calcule les estimations à partir du fichier actif.
