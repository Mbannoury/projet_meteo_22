# Audit initial et couverture du projet 22

L’archive de départ, `projet_meteo_22-main.zip`, porte la référence `23314ceced3e14f730cb1b12ebc91f38240cb15c`. L’analyse a porté sur les modules Python, les deux interfaces, les fichiers de configuration, les données CSV et JSON, les tests, la vérification manuelle, les documents et les exemples d’export. L’archive source est restée intacte. Ses 18 tests ont réussi avant modification. Le tableau et le script vidéo en annonçaient seulement 12.

## Écarts qui changeaient les résultats

| Point contrôlé | Constat initial | Décision et vérification |
|---|---|---|
| Persistance | La veille était considérée présente si la dernière ligne disponible avait une valeur, même ancienne. | Comparer sa date à J−1 et indiquer la vraie date. Cas calendrier et fichier d’anomalies. |
| Moyenne | Les trois dernières lignes pouvaient remonter au-delà de J−3. | Rechercher uniquement les trois dates, indiquer les absences, la fraction et le statut partiel. |
| Intégrité temporelle | La barrière stricte avant J existait déjà. L’import autorisait des observations futures. | Conserver la barrière et ajouter la référence civile à l’import et au moteur. L’appel direct refuse les séries multivilles sans ville sélectionnée. |
| Évaluation | Sept lignes disponibles, comptage des lignes au lieu des paires, deux dénominateurs potentiellement différents. | Construire sept dates consécutives, afficher chaque erreur calculable, calculer les deux MAE sur l’intersection seulement. |
| Précision | Arrondis à chaque conversion, moyenne puis erreur. Deux tests et le calcul manuel attendaient une somme de 9,34 au lieu de 28/3. | Conversions décimales puis calcul sans arrondi intermédiaire. Références exactes dans T-N3 et T-S4. Le test T-S1 ne confond plus un écart de 48 h avec une tendance de 24 h. |
| Provenance | La démo fournissait 21 chiffres de référence non datés à l’émission, utilisés comme prévisions API. Les exemples publiaient un score externe. | Retirer cette colonne des copies distribuées. Ajouter la mention fictive à chaque ligne. Les données historiques importées ne certifient aucune prévision. Tous les exports ont été régénérés. |
| Contrôle qualité | En-têtes peu contrôlés, NaN assimilé à une absence, colonnes manquantes mal distinguées, origine non consultable. | Contrôler structure, ligne physique, source, unités et finitude. Afficher le brut et différencier les lignes incomplètes du nombre de cellules vides. |
| Alertes | L’interface signalait une incohérence mais appliquait les seuils. La totalité du passé comptait comme active. | Valider en bloc avant affectation, présenter à part l’historique et les alertes du dernier relevé et de J+1. |
| Interface et exports | Cinq onglets, contrôles dupliqués, résultats de tests affichés en dur, tous les ZIP calculés au démarrage. | Six vues chargées à la demande, sélection commune, édition personnalisée, PDF paginé, brouillon EML et exports individuels. Les statuts de test sont dans le rapport daté. |
| Graphiques | Certaines absences étaient rendues comme des barres de hauteur zéro, et l’espacement suivait les numéros de ligne. | Dates réelles, coupures visibles et absence indiquée. Graphiques interactifs et PNG distincts, mêmes données. |

## Révision de l’application

Le code applicatif est regroupé dans `src/atlas_meteo/`. Le moteur, les services, le CLI et les modules de configuration sont dans le paquet; les écrans Streamlit, composants, graphiques et styles sont dans `src/atlas_meteo/ui/`. Les ressources visuelles sont dans `static/` à la racine pour respecter le chemin de service statique de Streamlit. Les lanceurs `app.py` et `main.py` restent à la racine pour préserver les commandes existantes. Les données, exports, tests et documents restent séparés du code.

`atlas_meteo.app.analyse_session` mémorise uniquement la dernière analyse pour une ville, une version de fichier, les seuils et les prévisions demandées. `atlas_meteo.forecasting.evaluer_historique` conserve les températures des derniers jours du calendrier. L’observation courante entre dans la fenêtre après le calcul. Les colonnes dont les unités se contredisent sont rejetées avant conversion.

`atlas_meteo.services.exporter_analyse` produit les livrables à partir des calculs visibles. `assembler_archive` range les mêmes fichiers dans le ZIP, sans reproduire les graphiques. Le [protocole de mesure](PERFORMANCES.md) décrit les gains et leurs limites.

## Correspondance avec le cahier des charges

| Exigences | Où les vérifier | Fonctions principales |
|---|---|---|
| 1 et 2 · existant et parcours | Cet audit, README et captures | `atlas_meteo.app.main` et `atlas_meteo.cli.boucle_interactive` utilisent la même orchestration. |
| 3 · sources et modèle | Données et importation, Prévisions et historique, dossier data | `atlas_meteo.io_loader.lire_octets` reconnaît CSV et JSON. `atlas_meteo.services.charger_et_valider_fichier` et `charger_et_valider_octets` partagent la validation. |
| 4 · qualité | Original, Normalisé, Rejets, Conversions et lacunes | `atlas_meteo.validation.valider_date_iso`, `normaliser_unite` et `valider_et_normaliser_donnees` produisent de nouveaux enregistrements, un bilan et le journal. |
| 5 et 6 · calculs locaux | Rejouer une journée et tests de modification du futur | `atlas_meteo.forecasting.admissibles`, `filtrer_historique_strict`, `prevoir_persistance` et `prevoir_moyenne_mobile` protègent les appels directs. `rejouer_journee` utilise les mêmes fonctions que l’évaluation et distingue une date absente d’une ligne sans température. |
| 7 · erreurs | Détail et synthèse multiville | `evaluer_modele_7_jours` parcourt les dates dans l’ordre. Il calcule les deux estimations avant d’ajouter le relevé du jour à l’historique. `calculer_mae` traite un effectif nul. `construire_synthese_villes` conserve les effectifs. |
| 8 · API facultative | Prévisions et historique | `recuperer_previsions_open_meteo` vérifie HTTP, structure, dates, unités et mesures. Seul `recuperer_previsions_api_ville` attribue la provenance directe et l’horodatage. |
| 9 · seuils | Alertes et configuration | `valider_seuils`, `detecter_alertes` et `detecter_alertes_prevision` séparent observation et estimation. Les seuils sont stricts. |
| 10 et 11 · navigation et tracés | Six modules reliés par `src/atlas_meteo/ui/views.py`, PNG dans exports | `src/atlas_meteo/ui/components.py`, `styles.py` et `paysage.py` assurent le rendu. Les illustrations sont embarquées. Les valeurs au survol viennent des dates et des relevés réels du fichier. `src/atlas_meteo/ui/charts.py` et `src/atlas_meteo/visualization.py` produisent les tracés. Le lanceur `web_ui.py` garde les anciens imports. |
| 12 · bulletin et téléchargements | Bulletins | `atlas_meteo.export.exporter_bulletin_ville` assemble les informations. `atlas_meteo.lecture` formule les explications partagées avec le terminal et les vues. `atlas_meteo.export.brouillon` prépare le texte du courriel. `atlas_meteo.bulletin_pdf.generer_pdf` réalise le PDF. `preparer_pack_exports_ville` et `construire_archive_zip_villes` préparent les fichiers. |
| 13 · niveau et architecture | Paquet `src/atlas_meteo/` | Boucles, listes, dates et dictionnaires pour les calculs. Aucun apprentissage, service distant obligatoire ou stockage en base. |
| 14 à 16 · validation et livraison | `docs/TABLEAU_TESTS.md`, tests, `docs/RESULTATS_ET_LIMITES.md`, `docs/SCRIPT_DEMO.md`, README, exports | Contrôles unitaires, terminal, six vues Streamlit, essais Chromium et calcul manuel indépendant. |
