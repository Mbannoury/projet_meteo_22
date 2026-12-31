"""
Point d'entrée CLI interactif — Projet #22 ENSET Mohammedia.

« Outil de Prévision Météorologique Personnalisée avec Visualisation et Exportation »
Module : Compétences Numériques et Informatique.

Réutilise la couche backend unifiée `services.py` (identique à l'interface web `app.py`).

Utilisation :
    python3 main.py                           # Menu interactif complet
    python3 main.py --demo                    # Exécution démo sur les 3 villes
    python3 main.py --demo --ville Mohammedia # Exécution ciblée sur une ville
    python3 main.py --demo --zip              # Ajoute une archive ZIP dans exports/
    python3 main.py --fichier data/xxx.csv    # Charge un fichier précis
"""

import argparse
from pathlib import Path

from .alerts import copier_seuils_defaut, formater_seuils, valider_seuils
from .config import (
    EXPORTS_DIR,
    FICHIER_ANOMALIES_CSV,
    FICHIER_DEMO_CSV,
    FICHIER_DEMO_JSON,
    LABEL_MOYENNE_MOBILE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
    NB_JOURS_EVALUATION,
    nettoyer_nom_fichier,
)
from .export import exporter_journal_rejets
from .lecture import conclusion, resume_prevision
from .services import (
    analyser_ville,
    assembler_archive,
    charger_et_valider_fichier,
    contenu_pack,
    exporter_analyse,
    formater_valeur,
    recuperer_previsions_api_ville,
)


def charger_et_preparer(chemin_fichier):
    """Exécute Saisie -> Validation via services.py."""
    etat, erreur = charger_et_valider_fichier(chemin_fichier)
    if erreur:
        print(f"\n[ERREUR DE CHARGEMENT] {erreur}")
        return None
    return etat


def afficher_synthese_donnees(etat):
    """Affiche le bilan de validation, les valeurs manquantes et les rejets."""
    if etat is None:
        print("\nAucune donnée chargée pour le moment.")
        return

    res = etat["resume"]
    print("\n" + "=" * 74)
    print("SYNTHÈSE DU CHARGEMENT ET DE LA VALIDATION")
    print("=" * 74)
    print(
        f"Fichier source           : {etat.get('chemin_complet', etat['chemin_source'])} ({etat['format_source']})"
    )
    if etat["fictive"]:
        print("Données fictives de démonstration.")
    print(f"Lignes acceptées incomplètes : {res['lignes_incompletes']}")
    print(f"Lignes lues              : {res['total_lues']}")
    print(
        f"Lignes valides           : {res['total_valides']} "
        f"({res['nb_observations_locales']} obs. locales, {res['nb_previsions_api']} prévisions importées non certifiées)"
    )
    print(
        f"Lignes rejetées          : {res['total_rejetees']} (dont {res['total_doublons']} doublon(s))"
    )
    print(f"Valeurs manquantes (None): {res['total_manquants']} (jamais remplacées par 0)")
    print(f"Villes disponibles       : {', '.join(res['villes']) if res['villes'] else 'Aucune'}")

    print("\nDétail des valeurs manquantes par ville :")
    for ville in res["villes"]:
        manquants = etat["manquants_par_ville"].get(ville, [])
        if manquants:
            detail = ", ".join(f"{m['date']} ({m['champ']})" for m in manquants)
            print(f"  - {ville} ({len(manquants)}) : {detail}")
        else:
            print(f"  - {ville} : aucune valeur manquante")

    if etat["rejets"]:
        print("\nAperçu des lignes rejetées :")
        for rejet in etat["rejets"][:10]:
            print(f"  - Ligne {rejet['numero_ligne']} : {rejet['motif']}")
        if len(etat["rejets"]) > 10:
            print(f"  - ... ({len(etat['rejets']) - 10} autre(s) ligne(s) rejetée(s))")


def afficher_analyse_ville(analyse):
    """Affiche le profil climatique, les prévisions, la table 7j et les alertes."""
    ville = analyse["ville"]
    evaluation = analyse["evaluation"]
    stats = analyse["statistiques"]

    print("\n" + "=" * 74)
    print(f"ANALYSE MÉTÉOROLOGIQUE — {ville.upper()}")
    print("=" * 74)

    if evaluation["statut"] != "OK":
        print(f"Information : {evaluation['message']}")
        return

    print(
        f"Profil ({stats['nb_jours']} j, complétude {stats['taux_completude_pct']:.1f} %) : "
        f"Min {formater_valeur(stats['temp_min'], ' °C')} | "
        f"Moy {formater_valeur(stats['temp_moy'], ' °C')} | "
        f"Max {formater_valeur(stats['temp_max'], ' °C')} | "
        f"Vent max {formater_valeur(stats['vent_max'], ' km/h')} | "
        f"Pluie {formater_valeur(stats['pluie_totale'], ' mm')}"
    )

    prev = evaluation["prevision_lendemain"]
    if evaluation.get("fictive"):
        print("Observations fictives de démonstration.")
    for ex in evaluation["externes"]:
        print(
            f"Open-Meteo • relevé du service le {ex['recupere_le']} • valable le {ex['date']} • {ex['temperature_c']} °C"
        )
    print(f"Dernière observation utilisée : {evaluation['derniere_date']}")
    print(resume_prevision(prev))
    print(f"Prévisions pour le {prev['date_cible']} :")
    print(
        f"  • {LABEL_PERSISTANCE:<40} : {formater_valeur(prev['persistance']['valeur'], ' °C')} "
        f"({prev['persistance']['message']})"
    )
    print(
        f"  • {LABEL_MOYENNE_MOBILE:<40} : {formater_valeur(prev['moyenne_mobile']['valeur'], ' °C')} "
        f"({prev['moyenne_mobile']['message']})"
    )
    print(
        f"  • {LABEL_PREVISION_API:<40} : {formater_valeur(prev['prevision_api']['valeur'], ' °C')} "
        f"[{prev['prevision_api']['statut']}]"
    )

    print(f"\nÉvaluation sur 7 jours • {evaluation['nb_jours_evalues']} jours communs :")
    print(
        f"{'Date':<12} {'Obs':>8} {'Persist':>9} {'MM 3j':>9} {'API':>8} {'|Err P|':>9} {'|Err MM|':>9}"
    )
    print("-" * 74)
    for ligne in evaluation["lignes_evaluation"]:
        print(
            f"{ligne['date']:<12} "
            f"{formater_valeur(ligne['observe_c']):>8} "
            f"{formater_valeur(ligne['persistance_c']):>9} "
            f"{formater_valeur(ligne['moyenne_mobile_c']):>9} "
            f"{formater_valeur(ligne['prevision_api_c']):>8} "
            f"{formater_valeur(ligne['ae_persistance']):>9} "
            f"{formater_valeur(ligne['ae_moyenne_mobile']):>9}"
        )
    print("-" * 74)

    mae_p = evaluation["mae_persistance"]
    mae_m = evaluation["mae_moyenne_mobile"]
    print(
        f"MAE Persistance       : {formater_valeur(mae_p['mae'], ' °C')} (n={mae_p['n']}) — {mae_p['message']}"
    )
    print(
        f"MAE Moyenne mobile 3j : {formater_valeur(mae_m['mae'], ' °C')} (n={mae_m['n']}) — {mae_m['message']}"
    )
    if evaluation.get("source_api_presente"):
        mae_api = evaluation["mae_api"]
        print(
            f"MAE API externe       : {formater_valeur(mae_api['mae'], ' °C')} (n={mae_api['n']}) — {mae_api['message']}"
        )
    print("Résultat rétrospectif sans garantie de précision future.")
    print(conclusion(evaluation))

    toutes_alertes = analyse["toutes_alertes"]
    print(f"\nAlertes personnalisées non officielles ({len(toutes_alertes)}) :")
    if toutes_alertes:
        for al in toutes_alertes:
            print(
                f"  [{al['niveau']}] {al['ville']} {al['date']} — {al['nature']} • {al['source']} • {al['type_alerte']} : {al['justification']}"
            )
    else:
        print("  Aucune alerte déclenchée selon les seuils actuels.")


def enregistrer_ville(etat, analyse, seuils, dossier_sortie):
    ville = analyse["ville"]
    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)
    pack = exporter_analyse(etat, analyse, seuils, avec_zip=False)
    if pack["ok"]:
        print(f"\nExports de {ville} dans {dossier}")
        for nom, contenu in contenu_pack(ville, pack):
            (dossier / nom).write_bytes(contenu)
            print(f"  {nom}")
    return pack


def traiter_ville(etat, ville, seuils, exporter=False, dossier_sortie=EXPORTS_DIR):
    analyse = analyser_ville(etat, ville, seuils, nb_jours=NB_JOURS_EVALUATION)
    afficher_analyse_ville(analyse)
    if exporter:
        enregistrer_ville(etat, analyse, seuils, dossier_sortie)
    return analyse["evaluation"], analyse["alertes_obs"], analyse["alertes_prev"]


def executer_demo_complete(
    chemin_fichier=FICHIER_DEMO_CSV,
    seuils=None,
    dossier_sortie=EXPORTS_DIR,
    ville_cible=None,
    creer_zip=False,
):
    """Exécute une démonstration complète hors-ligne (toutes les villes ou une seule)."""
    actifs = seuils if seuils is not None else copier_seuils_defaut()
    etat = charger_et_preparer(chemin_fichier)
    if etat is None:
        return False

    afficher_synthese_donnees(etat)
    exporter_journal_rejets(etat["rejets"], dossier_sortie=dossier_sortie)

    villes = etat["resume"]["villes"]
    if not villes:
        print("\nAucune ville valide à analyser.")
        return False

    if ville_cible:
        correspondances = [v for v in villes if v.lower() == ville_cible.lower()]
        if not correspondances:
            print(f"\nVille '{ville_cible}' introuvable. Villes disponibles : {', '.join(villes)}")
            return False
        villes = correspondances

    def editions():
        noms_utilises = set()
        for ville in villes:
            analyse = analyser_ville(etat, ville, actifs)
            afficher_analyse_ville(analyse)
            nom = nettoyer_nom_fichier(ville)
            destination = Path(dossier_sortie)
            if nom in noms_utilises:
                while nom in noms_utilises:
                    nom += "_2"
                destination /= nom
            noms_utilises.add(nom)
            yield ville, enregistrer_ville(etat, analyse, actifs, destination)

    if creer_zip:
        dossier = Path(dossier_sortie)
        dossier.mkdir(parents=True, exist_ok=True)
        nom_zip = (
            f"exports_{nettoyer_nom_fichier(villes[0])}.zip"
            if len(villes) == 1
            else "exports_projet_meteo_22.zip"
        )
        chemin_zip = dossier / nom_zip
        chemin_zip.write_bytes(assembler_archive(editions(), len(villes) > 1))
        print(f"\nArchive ZIP générée : {chemin_zip}")
    else:
        for _ in editions():
            pass

    print("\n" + "=" * 74)
    print(f"DÉMONSTRATION TERMINÉE — Tous les fichiers sont dans : {dossier_sortie}")
    print("=" * 74)
    return True


def _choisir_ville(etat):
    villes = etat["resume"]["villes"]
    if not villes:
        print("\nAucune ville disponible.")
        return None
    print("\nVilles disponibles :")
    for idx, ville in enumerate(villes, start=1):
        nb = len(etat["observations_par_ville"].get(ville, []))
        print(f"  {idx}. {ville} ({nb} observation(s) locale(s))")
    choix = input("Choisissez le numéro de la ville (ou nom) : ").strip()
    if choix.isdigit():
        num = int(choix)
        if 1 <= num <= len(villes):
            return villes[num - 1]
    for ville in villes:
        if ville.lower() == choix.lower():
            return ville
    print(f"Ville '{choix}' absente de l'historique chargé.")
    return None


def _modifier_seuils(seuils):
    print("\nSeuils actuels :", formater_seuils(seuils))
    champs = [
        ("temp_max", "Température maximale (°C)"),
        ("temp_min", "Température minimale (°C)"),
        ("vent_max", "Vitesse du vent maximale (km/h)"),
        ("precipitation_max", "Précipitation maximale (mm)"),
    ]
    proposition = seuils.copy()
    for cle, libelle in champs:
        entree = input(f"  {libelle} [actuel {seuils[cle]:.1f}, Entrée pour garder] : ").strip()
        if entree == "":
            continue
        try:
            valeur = float(entree)
        except ValueError:
            print(f"  Valeur invalide '{entree}', ancien seuil conservé.")
            continue
        if cle in ("vent_max", "precipitation_max") and valeur < 0:
            print("  Un seuil de vent ou précipitation doit être >= 0. Ancien seuil conservé.")
            continue
        proposition[cle] = valeur
    try:
        valider_seuils(proposition)
    except ValueError as exc:
        print(f"{exc} Anciens seuils conservés.")
        return
    seuils.update(proposition)
    print("Nouveaux seuils actifs :", formater_seuils(seuils))


def boucle_interactive(fichier_initial=FICHIER_DEMO_CSV):
    """Affiche et gère le menu interactif principal en français."""
    seuils = copier_seuils_defaut()
    print("=" * 74)
    print("PROJET #22 — OUTIL DE PRÉVISION MÉTÉOROLOGIQUE PERSONNALISÉE")
    print("ENSET Mohammedia | Module : Compétences Numériques et Informatique")
    print("=" * 74)
    print("Mode hors-ligne actif par défaut. Chargement du jeu de démonstration...")
    etat = charger_et_preparer(fichier_initial)
    if etat is not None:
        print(
            f"Chargement réussi : {etat['resume']['total_valides']} ligne(s) valide(s), "
            f"{etat['resume']['total_rejetees']} rejetée(s), "
            f"villes : {', '.join(etat['resume']['villes'])}."
        )

    while True:
        print("\n--- MENU PRINCIPAL ---")
        print("1. Charger un fichier local (CSV ou JSON)")
        print("2. Afficher la synthèse des données, valeurs manquantes et rejets")
        print("3. Analyser une ville (profil + prévisions + éval. 7j + alertes)")
        print("4. Modifier les seuils d'alerte personnalisés")
        print("5. Générer les graphiques PNG et exporter les bulletins (+ e-mail)")
        print("6. [Optionnel] Récupérer les prévisions externes via Open-Meteo")
        print("7. Lancer la démonstration complète sur toutes les villes (+ ZIP)")
        print("8. Quitter")

        choix = input("Votre choix (1-8) : ").strip()

        if choix == "1":
            print("\nExemples locaux disponibles :")
            print(f"  - Démo CSV     : {FICHIER_DEMO_CSV}")
            print(f"  - Démo JSON    : {FICHIER_DEMO_JSON}")
            print(f"  - Anomalies CSV: {FICHIER_ANOMALIES_CSV}")
            chemin = input("Chemin du fichier à charger (Entrée = démo CSV) : ").strip()
            if chemin == "":
                chemin = str(FICHIER_DEMO_CSV)
            nouvel_etat = charger_et_preparer(chemin)
            if nouvel_etat is not None:
                etat = nouvel_etat
                afficher_synthese_donnees(etat)

        elif choix == "2":
            afficher_synthese_donnees(etat)

        elif choix == "3":
            if etat is None:
                print("\nVeuillez d'abord charger un fichier (option 1).")
                continue
            ville = _choisir_ville(etat)
            if ville:
                traiter_ville(etat, ville, seuils, exporter=False)

        elif choix == "4":
            _modifier_seuils(seuils)

        elif choix == "5":
            if etat is None:
                print("\nVeuillez d'abord charger un fichier (option 1).")
                continue
            ville = _choisir_ville(etat)
            if ville:
                traiter_ville(etat, ville, seuils, exporter=True)

        elif choix == "6":
            if etat is None:
                print("\nVeuillez d'abord charger un fichier (option 1).")
                continue
            ville = _choisir_ville(etat)
            if not ville:
                continue
            print(f"\nTentative de récupération Open-Meteo pour {ville} (sans clé API)...")
            res_api = recuperer_previsions_api_ville(ville, nb_jours=3)
            if not res_api["ok"]:
                etat["previsions_api_par_ville"].pop(ville, None)
                print(f"[REPLI HORS-LIGNE] {res_api['erreur']}")
            else:
                etat["previsions_api_par_ville"][ville] = res_api["previsions"]
                for ligne in res_api["previsions"]:
                    print(
                        f"Open-Meteo • reçu le {ligne['recupere_le']} • valable le {ligne['date']} • {ligne['temperature_c']} °C"
                    )
                print(
                    f"Succès : {len(res_api['previsions'])} prévision(s) externe(s) ajoutée(s) "
                    f"avec l'étiquette '{LABEL_PREVISION_API}'."
                )

        elif choix == "7":
            source = etat.get("chemin_complet", FICHIER_DEMO_CSV) if etat else FICHIER_DEMO_CSV
            executer_demo_complete(source, seuils, creer_zip=True)

        elif choix == "8":
            print("\nMerci d'avoir utilisé l'outil de prévision météorologique. Au revoir !")
            break

        else:
            print("\nChoix invalide. Veuillez saisir un chiffre entre 1 et 8.")


def analyser_arguments():
    parseur = argparse.ArgumentParser(
        description="Projet #22 — Outil de prévision météorologique personnalisée (ENSET Mohammedia)."
    )
    parseur.add_argument(
        "--demo",
        action="store_true",
        help="Exécute directement la démonstration complète.",
    )
    parseur.add_argument(
        "--fichier",
        default=str(FICHIER_DEMO_CSV),
        help="Chemin du fichier CSV ou JSON local à charger.",
    )
    parseur.add_argument(
        "--ville",
        default=None,
        help="Restreint l'exécution --demo à une ville précise.",
    )
    parseur.add_argument(
        "--zip",
        action="store_true",
        help="Génère aussi une archive ZIP dans exports/.",
    )
    return parseur.parse_args()


def main():
    args = analyser_arguments()
    if args.demo:
        succes = executer_demo_complete(args.fichier, ville_cible=args.ville, creer_zip=args.zip)
        return 0 if succes else 1
    boucle_interactive(args.fichier)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
