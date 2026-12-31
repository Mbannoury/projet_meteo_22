# Mesures de performance

Le 31 décembre 2026, les deux versions ont été chronométrées sur la même machine Linux avec le même environnement Python 3.14.11. Les durées ci-dessous sont des médianes locales, hors démarrage du navigateur. Le processus de la version 2 a été lancé avant celui de la version 3. La charge de la machine et les caches du système peuvent faire varier les temps.

| Opération | Version 2 | Version 3 | Baisse du temps médian |
|---|---:|---:|---:|
| Charger et valider 10 000 lignes | 294,50 ms | 184,06 ms | 37,5 % |
| Calculer la série d’estimations et les erreurs | 143,33 ms | 24,71 ms | 82,8 % |
| Analyser la ville, y compris statistiques et alertes | 161,03 ms | 43,23 ms | 73,2 % |
| Générer les fichiers de Mohammedia et leur ZIP | 2 861,32 ms | 1 418,62 ms | 50,4 % |

Les lignes sont indépendantes. L’analyse inclut le calcul des estimations. L’export est mesuré sur la démonstration fournie, avec ses 30 relevés pour Mohammedia.

## Protocole

Le script [mesures.py](../tests/mesures.py) génère le même CSV en mémoire pour chaque version. Il simule 10 000 journées consécutives à Agadir, à partir du 1er janvier 1996. L’entrée est préparée avant le chronométrage. Chaque opération est exécutée une première fois pour initialiser ses dépendances, puis mesurée sept fois pour les traitements et trois fois pour l’export. Les fichiers de mesure sont dans un dossier temporaire. Les appels à Open-Meteo sont désactivés dans ces parcours.

Le détail de chaque essai est disponible dans [mesures_v2.json](../tests/mesures_v2.json) et [mesures_v3.json](../tests/mesures_v3.json). Pour refaire la mesure sur l’application extraite, lancer `python tests/mesures.py` depuis le dossier du projet avec son environnement activé. Le premier nombre est la médiane en millisecondes. La liste suivante contient les durées individuelles.

## Points vérifiés

- La fenêtre avance selon les dates du calendrier. Une journée manquante reste absente, même si une mesure plus ancienne existe. Les tests comparent ce parcours à un recalcul indépendant pour chaque date sur une série mélangée avec des lacunes.
- L’interface conserve l’analyse courante dans la session de l’utilisateur. Un changement de ville, de fichier, de seuil ou de prévision externe invalide le résultat précédent. La modification du titre du bulletin n’oblige donc pas à recalculer l’historique.
- Le terminal transmet au ZIP les octets déjà produits pour le disque. Un test vérifie les treize fichiers un par un et compte les appels au générateur de graphiques.
- La navigation dans les graphiques dispose de son propre cycle de rendu. Les tableaux d’importation et les graphiques secondaires sont construits à l’ouverture. Ces ajustements visuels ne sont pas comptés dans les durées du tableau.

