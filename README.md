# Atlas Météo · Projet 22 · Version 3

**Outil de prévision météorologique personnalisée avec visualisation et exportation**  
ENSET Mohammedia · Compétences numériques et informatique

Le 28 décembre à Mohammedia, le thermomètre indique 22 °C. Pour le lendemain, faut-il garder ces 22 °C ou prendre la moyenne des trois derniers jours ? Atlas Météo permet de refaire le calcul, puis de découvrir ce qui a été relevé le 29. L’exemple utilise **90 observations fictives** du 1er au 30 décembre 2026 dans trois villes.

![Tableau de bord de Mohammedia avec les données fictives](docs/assets/apercu.png)

[Voir l’aperçu sur mobile](docs/assets/mobile.png) · [Consulter les mesures de performance](docs/PERFORMANCES.md)

## Démarrer

Décompressez tout le ZIP et ouvrez le dossier `projet_meteo_22`. Sous Windows, double-cliquez sur **Atlas_Meteo.cmd**. Sous Linux, lancez **`sh Atlas_Meteo.sh`**. Au premier démarrage, le lanceur demande votre accord pour installer les dépendances, puis ouvre l’application dans le navigateur.

Pour passer par le terminal, utilisez les commandes du tableau ci-dessous. Il faut Python 3.11 à 3.14 et un accès Internet pour la première installation. Le lanceur installe les dépendances dans un dossier local `.venv`. Après l’installation, l’importation, les estimations, les graphiques et les exports fonctionnent hors ligne.

| Système | Première installation et lancement | Lancements suivants |
|---|---|---|
| Windows | `py -3 lancer.py --installer` | `py -3 lancer.py` |
| Linux | `python3 lancer.py --installer` | `python3 lancer.py` |

Le code Python est regroupé dans `src/atlas_meteo/` : moteur et services dans le paquet, interface Streamlit dans `ui/`. Les ressources visuelles restent dans `static/` à la racine, l’emplacement servi par Streamlit. Les lanceurs `app.py` et `main.py` restent à la racine pour conserver les commandes ci-dessous. Les données de démonstration, les tests, la documentation et les exports restent dans leurs dossiers dédiés.

Ouvrez [Atlas Météo sur cet ordinateur](http://127.0.0.1:8501). Gardez le terminal ouvert pendant l’utilisation. Pour arrêter le serveur, appuyez sur Ctrl+C. Le lanceur accepte aussi `--verifier` pour contrôler les dépendances et `--port 8522` si le port habituel est occupé. Les commandes manuelles restent disponibles dans le [guide de dépannage](docs/DEPLOIEMENT_STREAMLIT.md).

## Une première enquête en une minute

1. Gardez **Mohammedia** et cliquez sur **Voir le calcul**.
2. Dans **Rejouer une journée**, reculez de deux jours avec la flèche de gauche ou sélectionnez le **29/12/2026**. Les trois températures disponibles sont 23, 24 et 22 °C. La persistance reprend les 22 °C du 28. La moyenne donne 23 °C.
3. Activez **Révéler la mesure et les erreurs**. Le relevé du 29 indique 23 °C. La moyenne tombe juste ce jour-là. La persistance s’écarte de 1 °C.
4. Passez au 30. Les deux méthodes donnent cette fois 23 °C et manquent les 25 °C observés de 2 °C. Ouvrez **Évaluation** pour examiner la semaine entière.

![Calcul du 29 décembre et comparaison avec le relevé](docs/assets/calcul.png)

## Retrouver les commandes

| Écran | Ce que vous pouvez faire |
|---|---|
| Aperçu | Choisissez la ville en haut à droite ou cliquez sur son nom dans la liste des relevés. Passez de la température au vent, à la pluie ou à l’humidité. La courbe et ses statistiques changent ensemble. Les choix 7 j, 14 j et Tout règlent le début du tracé. La synthèse des erreurs conserve sa propre fenêtre de sept jours. |
| Données | Choisissez la démo, le jeu d’anomalies ou un fichier. Cliquez sur **Charger et vérifier**. Le bilan porte sur le fichier entier. **Normalisé** permet de télécharger les observations locales de toutes les villes dans un seul CSV. L’onglet **Rejets** donne un conseil pour le premier résultat du filtre. Les conversions et lacunes concernent la ville choisie. |
| Prévisions | Consultez le calcul du lendemain ou rejouez une date. Le calendrier de relecture ne modifie ni la période d’évaluation ni les exports. Les deux dates du tableau filtrent uniquement l’historique affiché. **Actualiser Open-Meteo** interroge le service à votre demande. |
| Évaluation | Comparez les erreurs absolues et les effectifs. Dépliez **Quelles dates ont servi au calcul ?** pour contrôler les dates de référence. Vérifiez la fin de chaque fenêtre avant de comparer les villes. |
| Alertes | Réglez les quatre seuils de la session, appliquez-les ou réinitialisez-les. Filtrez par niveau ou par nature. Le journal est paginé à partir de neuf alertes. Ces règles personnelles ne diffusent aucun avis officiel. |
| Bulletins | Saisissez un titre, une signature, une note et éventuellement une adresse. Quittez le champ pour actualiser l’aperçu. Après chaque changement, cliquez sur **Générer les fichiers**. Les anciens téléchargements disparaissent. Ouvrez **Données, graphiques et autres formats** pour les fichiers individuels. |

Sur ordinateur, les barres à droite de chaque ville indiquent le vent sur les sept derniers jours. Chaque ville a sa propre échelle. Une barre très courte indique zéro, un emplacement vide une mesure absente. Survolez une barre pour lire la date et la valeur. Les illustrations de Mohammedia, Casablanca et Marrakech ont été créées avec ImageGen et sont intégrées au projet. Elles sont décoratives. Une ville importée sans illustration conserve un fond neutre.

La rédaction reste disponible quand vous changez de section dans le même onglet. Vérifiez le texte et le destinataire avant de partager les fichiers. Le ZIP multiville utilise la même personnalisation pour chaque ville. Le journal des rejets peut contenir des données brutes de tout le fichier. Aucun courriel n’est envoyé par l’application.

## Importer ses relevés

Un fichier illisible laisse la sélection en cours intacte. Un fichier lisible sans ligne valide donne accès au journal pour pouvoir le corriger. Téléchargez le **Modèle CSV** pour partir de trois lignes d’exemple. Retirez la mention `fictive` de la colonne `nature` pour de vraies observations.

Utilisez l’encodage UTF-8, avec ou sans BOM. Le CSV accepte la virgule ou le point-virgule comme séparateur. Avec la virgule, utilisez un point décimal ou placez les nombres à virgule entre guillemets. Si vous utilisez Excel en français, le fichier peut ressembler à ceci.

```csv
ville;date;temperature;unite_temperature;vent;unite_vent;precipitation;unite_precipitation;humidite;unite_humidite;source;nature
Agadir;2024-02-29;21,5;°C;3,5;m/s;;mm;62;%;observation_locale;fictive
```

Cette ligne donne 21,5 °C et 12,6 km/h après conversion. L’absence de précipitations renseignées laisse la mesure vide. Le JSON accepte une liste d’objets ou un objet contenant une liste `observations`.


- Le schéma demande `ville`, `date` et au moins une colonne de mesure. Les unités sont exigées avec les valeurs. L’humidité est exprimée en % si la colonne d’unité est absente. Les colonnes du CSV normalisé indiquent déjà leurs unités. Une ligne qui combine deux colonnes pour la même mesure ou une unité contradictoire est rejetée pour éviter une conversion erronée.
- Les dates grégoriennes suivent AAAA-MM-JJ entre 1900 et 2100. La date de référence par défaut est le jour civil au Maroc. Les dates ultérieures sont rejetées. Une référence antérieure est possible dans les fonctions Python avec `date_reference="2024-03-02"`.
- La première ligne valide pour une même ville, date et source est conservée. Une cellule vide, null, NA, N/A, None ou un tiret représente une lacune. NaN et les infinis sont refusés. Les lignes trop courtes ou trop longues sont rejetées.
- La source par défaut est `observation_locale`. Les lignes `api_meteo` importées restent dans l’aperçu normalisé et n’entrent jamais dans les observations. Une ancienne colonne `prevision_api_temp_c` ne prouve aucune provenance.
- Pour le CSV, le journal utilise le numéro de ligne physique de début. Pour le JSON, il utilise le rang de l’objet à partir de 1. Le fichier d’origine reste intact. La limite du téléversement Web est de 20 Mo.

| Mesure | Conversions programmées | Intervalle admis |
|---|---|---|
| Température | °C inchangé, (°F − 32) × 5/9, K − 273,15 | −90 à 60 °C |
| Vent | km/h inchangé, m/s × 3,6, mph × 1,609344 | 0 à 450 km/h |
| Précipitations | mm inchangé, cm × 10, in × 25,4 | 0 à 2 000 mm |
| Humidité | % ou pct | 0 à 100 % |

## Terminal, tests et fichiers générés

Si l’environnement est inactif, remplacez chaque `python` par `.venv/bin/python` sous Linux ou par `.venv\Scripts\python.exe` sous Windows.

```bash
python main.py
python main.py --demo --ville Mohammedia --zip
python main.py --demo --fichier data/meteo_demo.json --zip
python main.py --fichier data/meteo_anomalies.csv
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Le menu offre la lecture locale, la synthèse, l’analyse, les seuils, les exports et Open-Meteo. Le mode `--demo` traite le fichier sans interaction et écrit dans `exports/`. Une nouvelle exécution remplace les fichiers portant le même nom. Conserver ailleurs les éditions à archiver. L’interface Web utilise des téléchargements en mémoire et des dossiers temporaires.

Le PDF, le TXT et le Markdown sont des bulletins lisibles. Le CSV de résultats contient sept lignes d’évaluation et une ligne cible. Le JSON détaille les calculs, les alertes, les lacunes et les prévisions externes. Le CSV normalisé peut être réimporté. Les trois PNG couvrent températures, erreurs et vent/pluie. Le brouillon EML contient le PDF et s’ouvre dans un logiciel de messagerie compatible. Aucun compte ni envoi automatique. Le TXT reste disponible pour copier le courriel.

## Repères pour la soutenance

- [Analyse de l’archive, couverture du cahier des charges et fonctions](docs/ANALYSE.md)
- [Résultats et limites](docs/RESULTATS_ET_LIMITES.md) et [calcul manuel](tests/verification_manuelle.md)
- [Mesures de performance](docs/PERFORMANCES.md)
- [Tableau des tests](docs/TABLEAU_TESTS.md) et [script de démonstration](docs/SCRIPT_DEMO.md)
- [Configuration et dépannage Streamlit](docs/DEPLOIEMENT_STREAMLIT.md)
- [Exemple de bulletin](exports/examples/bulletin_mohammedia.pdf) et [exemple de journal avec rejets](exports/examples/anomalies/journal_rejets.csv)
