
import csv
from pathlib import Path
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER = BASE_DIR / "data" / "rapport_maintenance.csv"


def charger_donnees():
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
                    "mtbf": float(ligne[4]),
                    "mttr": float(ligne[5]),
                    "disponibilite": float(ligne[6])
                })
            except ValueError:
                continue

    return donnees


def afficher_graphiques():
    donnees = charger_donnees()

    if not donnees:
        print("Aucune donnée disponible pour les graphiques.")
        return

    # Regroupement des résultats par équipement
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
        statistiques[nom]["disponibilite"].append(d["disponibilite"])

    equipements = list(statistiques.keys())

    mtbf = [
        sum(statistiques[e]["mtbf"]) / len(statistiques[e]["mtbf"])
        for e in equipements
    ]

    mttr = [
        sum(statistiques[e]["mttr"]) / len(statistiques[e]["mttr"])
        for e in equipements
    ]

    disponibilites = [
        sum(statistiques[e]["disponibilite"])
        / len(statistiques[e]["disponibilite"])
        for e in equipements
    ]

    # Graphique 1 : MTBF et MTTR
    positions = list(range(len(equipements)))
    largeur = 0.35

    plt.figure(figsize=(10, 5))
    plt.bar(
        [p - largeur / 2 for p in positions],
        mtbf,
        largeur,
        label="MTBF"
    )
    plt.bar(
        [p + largeur / 2 for p in positions],
        mttr,
        largeur,
        label="MTTR"
    )

    plt.xticks(positions, equipements, rotation=30)
    plt.ylabel("Durée (heures)")
    plt.title("Comparaison du MTBF et du MTTR")
    plt.legend()
    plt.tight_layout()
    plt.show()

    # Graphique 2 : Disponibilité
    plt.figure(figsize=(10, 5))
    plt.bar(equipements, disponibilites)
    plt.axhline(y=95, linestyle="--", label="Seuil de 95 %")
    plt.ylabel("Disponibilité (%)")
    plt.title("Disponibilité moyenne par équipement")
    plt.ylim(0, 105)
    plt.xticks(rotation=30)
    plt.legend()
    plt.tight_layout()
    plt.show()

    # Graphique 3 : Etat des équipements
    bons = sum(1 for d in disponibilites if d >= 95)
    surveillance = sum(
        1 for d in disponibilites if 85 <= d < 95
    )
    critiques = sum(1 for d in disponibilites if d < 85)

    valeurs = [bons, surveillance, critiques]
    etiquettes = ["Bon", "À surveiller", "Critique"]

    if sum(valeurs) > 0:
        plt.figure(figsize=(7, 7))
        plt.pie(
            valeurs,
            labels=etiquettes,
            autopct="%1.1f%%",
            startangle=90
        )
        plt.title("Répartition de l'état des équipements")
        plt.tight_layout()
        plt.show()
