import csv

def calculer_mtbf(heures_fonctionnement, nombre_pannes):
    if nombre_pannes == 0:
        return None
    return heures_fonctionnement / nombre_pannes


def calculer_mttr(durees_reparation):
    if len(durees_reparation) == 0:
        return None
    return sum(durees_reparation) / len(durees_reparation)


def calculer_disponibilite(mtbf, mttr):
    if mtbf is None or mttr is None:
        return None
    return (mtbf / (mtbf + mttr)) * 100


rapports = []

with open("data/equipements.csv", "r", encoding="utf-8") as fichier:

    lecteur = csv.DictReader(fichier)

    for ligne in lecteur:

        nom = ligne["nom_equipement"]
        heures = float(ligne["heures_fonctionnement"])
        pannes = int(ligne["nombre_pannes"])

        durees = [
            float(duree)
            for duree in ligne["durees_reparation"].split(";")
        ]

        mtbf = calculer_mtbf(heures, pannes)
        mttr = calculer_mttr(durees)
        disponibilite = calculer_disponibilite(mtbf, mttr)

        rapport = {
            "equipement": nom,
            "MTBF": round(mtbf, 2) if mtbf is not None else "",
            "MTTR": round(mttr, 2) if mttr is not None else "",
            "Disponibilite": round(disponibilite, 2)
            if disponibilite is not None else ""
        }

        rapports.append(rapport)

        print("\n===== RAPPORT DE MAINTENANCE =====")
        print("Equipement :", nom)
        print("MTBF :", rapport["MTBF"], "heures")
        print("MTTR :", rapport["MTTR"], "heures")
        print("Disponibilite :", rapport["Disponibilite"], "%")


# Enregistrement des rapports

with open("data/rapports_maintenance.csv", "w",
          newline="", encoding="utf-8") as fichier:

    colonnes = ["equipement", "MTBF", "MTTR", "Disponibilite"]

    redacteur = csv.DictWriter(fichier, fieldnames=colonnes)

    redacteur.writeheader()
    redacteur.writerows(rapports)

print("\nLes rapports ont ete enregistres avec succes !")