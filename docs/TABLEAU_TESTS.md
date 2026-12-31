# Tableau des tests • Projet 22

Exécution du 31 décembre 2026 sous Linux, Python 3.14.11, pytest 9.2.0, Streamlit 1.56.0 et Matplotlib 3.11.2. La commande `python -m pytest -v` exécute les cinq modules de tests. **53 réussites, 0 échec, 0 test ignoré**. Le [rapport JUnit](../tests/validation.xml) contient les noms complets et les durées. Les 18 premiers cas viennent de la suite initiale. Les tests de réponse API utilisent des doublures locales indépendantes du service.

| Cas | Type | Entrée | Attendu | Obtenu | Statut |
|---|---|---|---|---|---|
| tn1 | Normal | CSV démo et 77 °F, 300,15 K, 10 m/s, 1,5 cm, 1 in | 90 acceptées, unités canoniques | 90 acceptées, 0 rejet, 25 et 27 °C, 36 km/h, 15 et 25,4 mm | Réussi |
| tn2 | Normal | Démo JSON | 90 lignes valides | 90 acceptées, 0 rejet | Réussi |
| tn3 | Normal | Mohammedia du 21 au 30 | MAE de 11/7 et 4/3 | 1,5714 et 1,3333 °C, moyenne mobile gagnante | Réussi |
| tn4 | Normal | 38 °C, 6 °C, vent 45 et pluie 25 | Quatre types, alerte prévue et fichiers | Quatre types détectés, prévision signalée, exports créés | Réussi |
| tl1 | Limite | Historique vide | Aucune estimation ou MAE | Aucun historique, MAE absente | Réussi |
| tl2 | Limite | Changer J et J+1 à 59 et −40 | Estimation de J inchangée | 22 °C et 20 °C avant et après | Réussi |
| tl3 | Limite | 20, vide, 24 et erreurs absentes | Moyenne sur deux mesures, pas de division par zéro | 22 °C, n = 2, MAE indisponible | Réussi |
| tl4 | Limite | Période vide, toutes températures absentes | Aucun résultat, aucune estimation | Liste vide et valeurs None | Réussi |
| te1 | Erreur | 16 lignes, dont degX, bar, litre et ratio | Rejets explicites | 3 acceptées, 13 rejets dont 4 unités inconnues | Réussi |
| te2 | Erreur | Absent, CSV vide, JSON cassé | Refus expliqué | Trois erreurs signalées | Réussi |
| te3 | Erreur | 30 février, mois 13, format inversé, 29 février | Valider le calendrier | Quatre dates refusées, 29/02/2024 et 30/12/2026 acceptés | Réussi |
| te4 | Erreur | Doublon, humidité 125, pluie −5 | Garder la première ligne valable | 20 °C conservés, 3 rejets dont 1 doublon | Réussi |
| ts1 | Limite | 20, vide, 24 °C sur trois jours | Moyenne 22, variation 24 h indisponible | 22 °C, 11/12 mesures, aucune tendance 24 h | Réussi |
| ts2 | Normal | Analyse et synthèse de la démo | Trois villes, deux lacunes à Mohammedia | 3 villes, 2 lacunes et conversions trouvées | Réussi |
| ts3 | Normal | Filtre degX et niveaux | Isoler le rejet et distinguer les niveaux | 1 rejet correspondant, 1 alerte élevée et 1 prévue | Réussi |
| ts4 | Normal | Référence manuelle de sept dates | Écart inférieur à 10⁻⁶ °C | Écart maximal affiché 0,000000 °C | Réussi |
| ts5 | Normal | CSV normalisé et ZIP de deux villes | Dossiers et journal commun | CSV relu, deux dossiers et journal trouvés | Réussi |
| ts6 | Normal | Import web_ui | Façade accessible | Fonctions et styles attendus présents | Réussi |
| calendrier | Limite | 1er, 6 et 8 mars pour le 10 | Seulement le 8 dans la fenêtre | 24 °C, 1/3, partielle, veille absente | Réussi |
| jours_communs | Limite | Mesures aux jours 1, 7 et 8 | Sept dates, une seule commune | 2 °C de MAE chacune, égalité sur une paire | Réussi |
| pas_de_paire_commune | Limite | Mesures aux jours 1 et 9 | Pas de classement | Deux MAE indisponibles, n = 0 | Réussi |
| reference_et_futur | Limite | Référence au 2, modification des 3 et 4, observation de demain | Ignorer les mesures futures | Résultats inchangés, 6 °C pour le 5, dates futures refusées | Réussi |
| villes_et_sources | Limite | Rabat et Fès, ligne API et ancienne colonne | Aucun mélange ni score API | Appel ambigu refusé, Rabat 12 °C, lacune conservée | Réussi |
| non_finis_et_unites | Erreur | NaN, −inf, 1e999, texte, booléen, °X sans mesure | Six lignes exclues | 6 rejets dont unité inconnue | Réussi |
| structure | Erreur | Huit formats invalides, CSV tronqué et ligne en excès | Échecs sans plantage et numéros physiques | 8 fichiers refusés, lignes 3 et 4 journalisées | Réussi |
| seuils | Erreur | Seuils égaux ou inversés, vent ou pluie négatifs, NaN | Bloquer cinq propositions | 5 refus | Réussi |
| api_indisponible | Erreur | Délai, connexion, HTTP injectés | Revenir au local | 3 échecs gérés, aucune prévision ajoutée | Réussi |
| reponse_api | Normal | Réponse de test valide puis tableaux, valeurs et unités erronés | Dater le succès et refuser les incohérences | Une réponse horodatée, 10 réponses invalides rejetées | Réussi |
| relecture | Normal | CSV, JSON, CSV normalisé réimporté | Mesures et absences identiques | Trois villes identiques, fichier original intact | Réussi |
| pack_hors_ligne | Normal | Réseau interdit, titre et destinataire de test | ZIP, PDF, courriel et calculs cohérents | 3 PNG, PDF identique à la pièce jointe, 8 lignes CSV et 70/3 °C | Réussi |
| precision_et_ligne_brute | Limite | 71,6 °F et seuil froid à 22 °C | Égalité au seuil sans alerte | 22 °C, zéro alerte, brut préservé | Réussi |
| six_sections_sans_reseau | Normal | AppTest, six vues et échec imposé à la demande | Aucun appel implicite, export possible | Six vues sans exception, un appel explicite en échec, ZIP valide | Réussi |
| terminal_seuils | Erreur | Modification groupée à 5/8 puis 30/6 | Refuser puis accepter | Défauts conservés puis 30, 6, 28 et 25 appliqués | Réussi |
| terminal_anomalies | Limite | Terminal sur anomalies puis Agadir | Journal, bulletin incomplet et refus de la ville absente | 13 rejets, estimation non calculable et retour False | Réussi |
| calendrier_bissextile | Limite | J au 1er mars 2024, 27 sans température, 28 absent, 29 mesuré | Distinguer une cellule vide d’une date absente | Seul le 29 contribue, moyenne 20 °C | Réussi |
| relecture_sans_fuite | Intégrité | Valeurs de J et J+1 modifiées | Estimations inchangées | Les deux estimations et le passé restent identiques, l’erreur de persistance passe de 1 à 5 °C | Réussi |
| relecture_meme_moteur | Intégrité | Sept jours avec lacunes | Accord entre le calendrier et le tableau | Mêmes erreurs et mêmes dates contributrices | Réussi |
| relecture_sources_et_reference | Intégrité | Jour de référence antérieur à J et ligne externe | Écarter les deux mesures inéligibles | Persistance à 17 °C, mesure de J indisponible | Réussi |
| lecture_lacunes | Limite | Aucun relevé récent, puis historique vide | Expliquer le manque de mesures | Date ancienne précisée, aucun classement inventé | Réussi |
| lecture_egalite | Limite | Deux températures identiques | Ne pas départager les méthodes | Égalité signalée à l’estimation et à l’évaluation | Réussi |
| csv_francais | Normal | UTF-8 avec BOM, point-virgule, 71,6 °F et 2,5 m/s | Convertir sans réécrire le brut | 22 °C, 9 km/h, saisie originale conservée | Réussi |
| csv_virgule_ambigue | Erreur | Champ cité, colonnes en trop, deux séparateurs décimaux | Seul le premier nombre est valide | 23,2 °C accepté, lignes 3 et 4 rejetées | Réussi |
| illustrations_embarquees | Normal | Trois villes connues et noms arbitraires | Illustrations distinctes, aucun chemin importé | Trois WebP, fond neutre pour Agadir | Réussi |
| courriel_personnalise | Normal | Note et signature, destinataire vide | Brouillon lisible, aucun envoi | Températures, origine fictive et mention du PDF, indicateur X-Unsent | Réussi |
| navigation_et_memoire | Normal | Relecture du 29 puis allers-retours vers l’accueil | Conserver la signature et ne pas perdre les commandes | Calendrier et révélation accessibles, signature retrouvée | Réussi |
| parcours_irregulier | Intégrité | Quatre mois, ordre mélangé, dates absentes, températures manquantes, fenêtres de 1, 3 et 5 jours | Même résultat que le calcul isolé de chaque date | Toutes les températures estimées et le détail du lendemain concordent | Réussi |
| unite_redondante | Erreur | Colonne temperature_c, première ligne en F puis en C | Refuser la contradiction | Un rejet explicite, deuxième valeur de 25 °C retenue | Réussi |
| double_colonne | Erreur | vent et vent_kmh sur la même ligne | Ne pas choisir arbitrairement une colonne | Rejet et conservation de la ligne brute | Réussi |
| archive_reproduit_fichiers | Normal | Export terminal avec ZIP | Un seul rendu par ville, contenu identique | Un appel au générateur, 13 fichiers identiques octet par octet | Réussi |
| zip_villes_homonymes | Limite | Fès et Fes, édition de Fès déjà produite | Conserver les deux bulletins | Deux dossiers distincts, un journal commun et PDF réutilisé à l’identique | Réussi |
| memoire_session | Intégrité | Navigation, deux sessions, nouveau seuil, changement de fichier et de ville | Réutiliser seulement la même analyse | Mémoire isolée et recalcul après chaque changement pertinent | Réussi |
| grande_serie_graphique | Limite | 5 100 dates et deux séries | Construire le graphique au-delà de 5 000 lignes | Spécification du tracé produite, aucune courbe inventée pour le vent absent | Réussi |
| calendrier_et_villes | Normal | Accès direct à Casablanca, recul et avance | Respecter la borne J+1 | 31 décembre, 30 décembre, retour au 31 sans exception | Réussi |

## Vérifications complémentaires dans Chromium

| Action | Attendu | Observé | Statut |
|---|---|---|---|
| Accueil, trois villes et trois fenêtres | Courbes et chiffres adaptés | Changement de ville, fenêtres 7 j, 14 j et Tout, six dates à Casablanca | Réussi |
| Démo JSON, anomalies, dépôt vide, import sans ligne valide, JSON puis CSV local | Journal accessible, fichiers exploitables après erreur | Fichier vide signalé, un rejet consultable sur le fichier sans ville valide, retour à la démo | Réussi |
| Recherche degX après sélection des unités inconnues | Une ligne sur treize | 4 rejets d’unité puis 1 résultat, modèle et journal téléchargés | Réussi |
| Période inversée puis du 1er au 5 décembre et actualisation | Message puis cinq lignes préservées | Inversion des dates signalée et filtre de cinq jours conservé après l’appel | Réussi |
| Appel réel pour Mohammedia puis retrait | Source, horodatage et retour au mode local | Trois dates de validité reçues, série affichée et retirée | Réussi |
| Seuils inversés puis quatre seuils valides et remise à zéro | Refus, mise à jour des alertes et restauration | Quatre valeurs changées, cinq filtres parcourus, alerte J+1 et restauration des défauts | Réussi |
| Personnalisation, aperçu et 15 téléchargements | Édition cohérente et fichiers lisibles | 13 fichiers dans le ZIP individuel et 35 dans le ZIP global, PDF joint identique au téléchargement | Réussi |
| Fenêtres 1366, 1080, 390 et 320 px | Navigation et données lisibles | Navigation vérifiée sur ordinateur et écran étroit | Réussi |
| Rejouer le 29 décembre à Mohammedia | Révéler 23 °C après les calculs | Erreurs de 1,00 et 0,00 °C, dates affichées du 26 au 28 | Réussi |
| Saisir une adresse invalide, changer de section, rectifier et modifier la signature | Refus, conservation de la rédaction et suppression de l’édition périmée | Champ restauré après navigation, nouveaux fichiers masqués après modification | Réussi |
| Charger un CSV au point-virgule et revenir à la démo | 21,5 °C et 12,6 km/h à Agadir | Deux valeurs visibles, retour aux démos sans erreur de lien | Réussi |

Lors du dernier contrôle, le navigateur bloquait les accès extérieurs. Les six écrans se sont ouverts sur ordinateur et en format mobile. Le changement de ville, les quatre indicateurs, les trois périodes, la relecture et la génération du PDF ont fonctionné. Le navigateur n’a tenté aucune requête externe pendant ce parcours.

Les quinze téléchargements de l’écran Bulletins ont été vérifiés avec des clics espacés. Dans Données, le modèle, les 90 relevés normalisés et le journal des rejets ont également été téléchargés. Le ZIP permet de récupérer l’ensemble en un téléchargement. Ces vérifications concernent les contrôles applicatifs sous Chromium et Linux. Elles ne constituent pas une certification de tous les systèmes ou navigateurs.
