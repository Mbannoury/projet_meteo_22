# Résultats et limites

## Démonstration fictive du 1er au 30 décembre 2026

Les fichiers CSV et JSON décrivent les mêmes 90 lignes, 30 par ville. Les 90 sont acceptées. Six lignes ont chacune une mesure absente. Les alertes ci-dessous utilisent les valeurs par défaut de config.py.

| Ville | Persistance du 31 (°C) | Moyenne mobile du 31 (°C) | Jours communs du 24 au 30 | MAE persistance (°C) | MAE moyenne (°C) | Alertes observées sur 30 jours |
|---|---:|---:|---:|---:|---:|---:|
| Mohammedia | 25,00 | 23,33 | 7 | 1,5714 | 1,3333 | 2 |
| Casablanca | 21,80 | 21,07 | 6 | 1,0167 | 1,1667 | 6 |
| Marrakech | 24,00 | 22,17 | 7 | 2,0000 | 2,3333 | 3 |

La moyenne mobile donne la plus petite erreur moyenne à Mohammedia. La persistance obtient le meilleur résultat des deux sur les dates comparables de Casablanca et Marrakech. Le 27 décembre à Casablanca, la température est inconnue. Les deux estimations sont visibles, mais la journée ne participe à aucune MAE. Les fenêtres des 28, 29 et 30 utilisent deux valeurs sur trois.

Pour une cible J, la persistance prend le dernier relevé de température valide avant J. La moyenne utilise la somme des températures valides de J−3, J−2 et J−1 divisée par leur nombre. Si ce nombre vaut zéro, le résultat est indisponible. L’erreur absolue est la valeur absolue de la différence entre mesure et estimation. Pour les deux méthodes, la MAE est la somme des erreurs sur les mêmes dates divisée par le nombre de dates communes. Aucun classement sans paire. Un écart inférieur à 10⁻⁹ °C est traité comme une égalité.

## Contrôle du fichier d’anomalies

16 lignes lues, 3 acceptées dont une incomplète, 2 mesures manquantes et 13 rejets. Le journal distingue 4 unités inconnues, 1 unité manquante, 2 dates invalides, 1 doublon, 2 mesures hors bornes, 1 mesure non numérique, 1 ville absente et 1 source inconnue. Pour le 14 décembre, la persistance reprend les 22 °C du 2. La moyenne n’utilise aucune valeur du 11 au 13. Les sept journées du 7 au 13 ne fournissent aucune paire commune.

## Portée des résultats

- La date cible suit le dernier relevé admissible, même ancien. Elle peut donc être passée. La tendance sur 24 h demande une mesure la veille exacte. Les moyennes mobiles ne complètent aucune date artificiellement.
- Les deux méthodes reposent uniquement sur la température. Ni le vent, ni l’humidité, ni la pluie n’entrent dans ces estimations. Une semaine ne garantit aucune précision future. Il n’y a pas d’intervalle de confiance.
- Seuils par défaut strictement au-dessus de 35 °C, sous 8 °C, au-dessus de 40 km/h ou au-dessus de 20 mm. Les alertes observées portent sur les trois grandeurs. Les alertes du lendemain portent sur les températures estimées, y compris la prévision externe si sa date concorde. Une mesure absente peut empêcher une détection. Les niveaux sont des conventions internes.
- L’extension [Open-Meteo](https://open-meteo.com/en/docs) est limitée aux coordonnées des trois villes configurées. Elle demande trois jours à partir du jour courant, en heure civile du Maroc, avec un délai réseau de 5 secondes pour la connexion et la lecture. Les autres villes restent analysables localement. L’heure de récupération ne prouve pas l’heure d’émission. Aucune MAE externe n’est calculée. Une comparaison externe nécessiterait des prévisions archivées, datées avant la cible et traçables.
- Les données et réglages Web sont liés à la session. Sauvegarder les exports avant de fermer l’onglet. Le projet vise de petits fichiers journaliers, chargés en mémoire. Les fichiers fournis utilisent des noms latins. Le PDF intègre les polices latines Vera de ReportLab lorsqu’elles sont disponibles, le JSON UTF-8 est préférable pour des écritures non latines.
