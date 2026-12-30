from rapport_pdf import generer_rapport_pdf
from graphiques import afficher_graphiques
import csv
from pathlib import Path

# Chemin du fichier CSV, indépendant du répertoire d'exécution
BASE_DIR = Path(__file__).resolve().parent.parent
DOSSIER_DATA = BASE_DIR / "data"
FICHIER = DOSSIER_DATA / "rapport_maintenance.csv"


def lire_donnees():
    donnees = []

    if not FICHIER.exists():
        return donnees

    with open(FICHIER, "r", newline="", encoding="utf-8-sig") as fichier:
        lecteur = csv.reader(fichier)

        for ligne in lecteur:
            if len(ligne) != 7:
                continue

            try:
                donnees.append({
                    "equipement": ligne[0],
                    "fonctionnement": float(ligne[1]),
                    "pannes": int(ligne[2]),
                    "reparation": float(ligne[3]),
                    "mtbf": float(ligne[4]),
                    "mttr": float(ligne[5]),
                    "disponibilite": float(ligne[6])
                })
            except ValueError:
                # Ignore les lignes d'en-tête ou les lignes incorrectes
                continue

    return donnees


def calculer_maintenance():
    print("\n=== 1. NOUVELLE INTERVENTION ===")

    equipement = input("Nom de l'équipement : ").strip()

    if not equipement:
        print("Le nom de l'équipement est obligatoire.")
        return

    try:
        fonctionnement = float(
            input("Temps de fonctionnement (heures) : ")
        )
        pannes = int(input("Nombre de pannes : "))
        reparation = float(
            input("Temps total de réparation (heures) : ")
        )

        if fonctionnement <= 0 or pannes <= 0 or reparation < 0:
            print("Erreur : vérifiez les valeurs saisies.")
            return

    except ValueError:
        print("Erreur : veuillez saisir des nombres valides.")
        return

    mtbf = fonctionnement / pannes
    mttr = reparation / pannes
    disponibilite = mtbf / (mtbf + mttr) * 100

    DOSSIER_DATA.mkdir(parents=True, exist_ok=True)

    with open(FICHIER, "a", newline="", encoding="utf-8") as fichier:
        writer = csv.writer(fichier)
        writer.writerow([
            equipement,
            fonctionnement,
            pannes,
            reparation,
            round(mtbf, 2),
            round(mttr, 2),
            round(disponibilite, 2)
        ])

    print("\nIntervention enregistrée avec succès !")
    print(f"MTBF : {mtbf:.2f} heures")
    print(f"MTTR : {mttr:.2f} heures")
    print(f"Disponibilité : {disponibilite:.2f} %")


def afficher_historique():
    print("\n=== 2. HISTORIQUE DES INTERVENTIONS ===")

    donnees = lire_donnees()

    if not donnees:
        print("Aucune intervention enregistrée.")
        return

    print("-" * 105)
    print(
        f"{'EQUIPEMENT':<20}"
        f"{'FONCT.':<12}"
        f"{'PANNES':<10}"
        f"{'REPAR.':<12}"
        f"{'MTBF':<12}"
        f"{'MTTR':<12}"
        f"{'DISPO':<10}"
    )
    print("-" * 105)

    for d in donnees:
        print(
            f"{d['equipement']:<20}"
            f"{d['fonctionnement']:<12.2f}"
            f"{d['pannes']:<10}"
            f"{d['reparation']:<12.2f}"
            f"{d['mtbf']:<12.2f}"
            f"{d['mttr']:<12.2f}"
            f"{d['disponibilite']:<10.2f}"
        )

    print("-" * 105)


def analyser_equipements():
    print("\n=== 4. ANALYSE DES EQUIPEMENTS ===")

    donnees = lire_donnees()

    if not donnees:
        print("Aucune donnée disponible pour effectuer l'analyse.")
        return

    for d in donnees:
        disponibilite = d["disponibilite"]

        if disponibilite >= 95:
            etat = "BON"
        elif disponibilite >= 85:
            etat = "A SURVEILLER"
        else:
            etat = "CRITIQUE"

        print(
            f"\nEquipement : {d['equipement']}"
            f"\nDisponibilité : {disponibilite:.2f} %"
            f"\nEtat : {etat}"
        )



def tableau_de_bord():
    print("\n========== TABLEAU DE BORD ==========")

    donnees = lire_donnees()

    if not donnees:
        print("Aucune donnée disponible.")
        return

    # Regroupement des données par équipement
    statistiques = {}

    for d in donnees:
        nom = d["equipement"]

        if nom not in statistiques:
            statistiques[nom] = {
                "mtbf": [],
                "mttr": [],
                "disponibilite": []
            }

        statistiques[nom]["mtbf"].append(d["mtbf"])
        statistiques[nom]["mttr"].append(d["mttr"])
        statistiques[nom]["disponibilite"].append(
            d["disponibilite"]
        )

    # Calcul des moyennes générales
    total = len(donnees)

    mtbf_moyen = sum(d["mtbf"] for d in donnees) / total
    mttr_moyen = sum(d["mttr"] for d in donnees) / total
    dispo_moyenne = sum(
        d["disponibilite"] for d in donnees
    ) / total

    print(f"\nNombre d'interventions : {total}")
    print(f"Nombre d'équipements : {len(statistiques)}")
    print(f"MTBF moyen : {mtbf_moyen:.2f} heures")
    print(f"MTTR moyen : {mttr_moyen:.2f} heures")
    print(f"Disponibilité moyenne : {dispo_moyenne:.2f} %")

    # Analyse individuelle des équipements
    bons = 0
    surveillance = 0
    critiques = 0
    alertes = []

    print("\n========== ETAT DES EQUIPEMENTS ==========")

    for nom, valeurs in statistiques.items():

        mtbf = sum(valeurs["mtbf"]) / len(valeurs["mtbf"])
        mttr = sum(valeurs["mttr"]) / len(valeurs["mttr"])
        disponibilite = (
            sum(valeurs["disponibilite"])
            / len(valeurs["disponibilite"])
        )

        if disponibilite >= 95:
            etat = "BON"
            bons += 1

        elif disponibilite >= 85:
            etat = "A SURVEILLER"
            surveillance += 1

        else:
            etat = "CRITIQUE"
            critiques += 1

        print(f"\nEquipement : {nom}")
        print(f"MTBF : {mtbf:.2f} h")
        print(f"MTTR : {mttr:.2f} h")
        print(f"Disponibilité : {disponibilite:.2f} %")
        print(f"Etat : {etat}")

        # Génération des alertes
        if disponibilite < 85:
            alertes.append(
                f"CRITIQUE : {nom} - disponibilité très faible."
            )

        elif disponibilite < 95:
            alertes.append(
                f"ATTENTION : {nom} - disponibilité à surveiller."
            )

        if mttr > mttr_moyen:
            alertes.append(
                f"MTTR élevé : {nom} - {mttr:.2f} h "
                f"(moyenne du parc : {mttr_moyen:.2f} h)."
            )

    print("\n========== SYNTHESE DU PARC ==========")
    print(f"Equipements en bon état : {bons}")
    print(f"Equipements à surveiller : {surveillance}")
    print(f"Equipements critiques : {critiques}")

    print("\n========== ALERTES DE MAINTENANCE ==========")

    if alertes:
        for i, alerte in enumerate(alertes, start=1):
            print(f"{i}. {alerte}")
    else:
        print("Aucune alerte. Tous les indicateurs sont satisfaisants.")

    print("\n===========================================")



def menu():
    actions = {
        "1": calculer_maintenance,
        "2": afficher_historique,
        "4": analyser_equipements,
        "5": tableau_de_bord,
        "6": afficher_graphiques,
        "7": generer_rapport_pdf
    }

    while True:
        print("\n" + "=" * 40)
        print("       GESTION DE MAINTENANCE")
        print("=" * 40)
        print("1 - Enregistrer une intervention")
        print("2 - Afficher l'historique")
        print("3 - Quitter")
        print("4 - Analyser les équipements")
        print("5 - Tableau de bord")
        print("6 - Afficher les graphiques de maintenance")
        print("7 - Générer un rapport PDF")
        print("=" * 40)

        choix = input("Votre choix (1 à 7) : ").strip()

        if choix == "3":
            print("Fermeture du programme.")
            break

        action = actions.get(choix)

        if action is None:
            print("\nChoix invalide ! Entrez un chiffre entre 1 et 5.")
            continue

        try:
            action()
        except (OSError, csv.Error) as erreur:
            print(f"Erreur lors de la lecture ou écriture du fichier : {erreur}")
        except Exception as erreur:
            print(f"Une erreur est survenue : {erreur}")

        input("\nAppuyez sur Entrée pour revenir au menu...")


if __name__ == "__main__":
    menu()
