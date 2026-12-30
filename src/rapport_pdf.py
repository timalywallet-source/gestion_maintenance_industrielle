
import csv
from pathlib import Path
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)

BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER = BASE_DIR / "data" / "rapport_maintenance.csv"
DOSSIER_RAPPORTS = BASE_DIR / "rapports"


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
                    "fonctionnement": float(ligne[1]),
                    "pannes": int(ligne[2]),
                    "reparation": float(ligne[3]),
                    "mtbf": float(ligne[4]),
                    "mttr": float(ligne[5]),
                    "disponibilite": float(ligne[6])
                })
            except ValueError:
                continue

    return donnees


def generer_rapport_pdf():
    donnees = charger_donnees()

    if not donnees:
        print("Aucune donnée disponible pour générer le rapport.")
        return

    DOSSIER_RAPPORTS.mkdir(parents=True, exist_ok=True)

    date = datetime.now().strftime("%Y%m%d_%H%M%S")
    chemin_pdf = DOSSIER_RAPPORTS / f"rapport_maintenance_{date}.pdf"

    document = SimpleDocTemplate(
        str(chemin_pdf),
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm
    )

    styles = getSampleStyleSheet()

    titre = ParagraphStyle(
        "Titre",
        parent=styles["Title"],
        textColor=colors.HexColor("#17324D"),
        fontSize=20,
        spaceAfter=15
    )

    elements = []

    elements.append(
        Paragraph("RAPPORT DE MAINTENANCE INDUSTRIELLE", titre)
    )

    elements.append(
        Paragraph(
            f"Date de génération : {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 20))

    total = len(donnees)
    mtbf_moyen = sum(d["mtbf"] for d in donnees) / total
    mttr_moyen = sum(d["mttr"] for d in donnees) / total
    dispo_moyenne = sum(
        d["disponibilite"] for d in donnees
    ) / total

    elements.append(Paragraph("1. Synthèse générale", styles["Heading2"]))

    synthese = [
        ["Indicateur", "Valeur"],
        ["Nombre d'interventions", str(total)],
        ["Nombre d'équipements", str(len(set(d["equipement"] for d in donnees)))],
        ["MTBF moyen", f"{mtbf_moyen:.2f} heures"],
        ["MTTR moyen", f"{mttr_moyen:.2f} heures"],
        ["Disponibilité moyenne", f"{dispo_moyenne:.2f} %"]
    ]

    tableau_synthese = Table(synthese, colWidths=[8 * cm, 7 * cm])

    tableau_synthese.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke)
    ]))

    elements.append(tableau_synthese)
    elements.append(Spacer(1, 20))

    elements.append(Paragraph("2. Analyse des équipements", styles["Heading2"]))

    tableau = [[
        "Equipement", "MTBF (h)", "MTTR (h)", "Disponibilité", "Etat"
    ]]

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

    for nom, valeurs in statistiques.items():
        mtbf = sum(valeurs["mtbf"]) / len(valeurs["mtbf"])
        mttr = sum(valeurs["mttr"]) / len(valeurs["mttr"])
        dispo = sum(valeurs["disponibilite"]) / len(valeurs["disponibilite"])

        if dispo >= 95:
            etat = "BON"
        elif dispo >= 85:
            etat = "A SURVEILLER"
        else:
            etat = "CRITIQUE"

        tableau.append([
            nom,
            f"{mtbf:.2f}",
            f"{mttr:.2f}",
            f"{dispo:.2f} %",
            etat
        ])

    tableau_equipements = Table(
        tableau,
        colWidths=[5 * cm, 2.2 * cm, 2.2 * cm, 3 * cm, 2.6 * cm],
        repeatRows=1
    )

    tableau_equipements.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
    ]))

    elements.append(tableau_equipements)
    elements.append(Spacer(1, 20))

    elements.append(Paragraph("3. Alertes de maintenance", styles["Heading2"]))

    alertes = []

    for nom, valeurs in statistiques.items():
        dispo = sum(valeurs["disponibilite"]) / len(valeurs["disponibilite"])
        mttr = sum(valeurs["mttr"]) / len(valeurs["mttr"])

        if dispo < 85:
            alertes.append(f"CRITIQUE : {nom} présente une disponibilité de {dispo:.2f} %.")
        elif dispo < 95:
            alertes.append(f"ATTENTION : {nom} présente une disponibilité de {dispo:.2f} %.")

        if mttr > mttr_moyen:
            alertes.append(f"MTTR élevé : {nom}, avec {mttr:.2f} heures.")

    if alertes:
        for alerte in alertes:
            elements.append(Paragraph(alerte, styles["Normal"]))
            elements.append(Spacer(1, 5))
    else:
        elements.append(
            Paragraph("Aucune alerte détectée.", styles["Normal"])
        )

    elements.append(Spacer(1, 20))
    elements.append(
        Paragraph(
            "Fin du rapport - Gestion de maintenance industrielle",
            styles["Italic"]
        )
    )

    document.build(elements)

    print("\nRapport PDF généré avec succès !")
    print(f"Emplacement : {chemin_pdf}")


if __name__ == "__main__":
    generer_rapport_pdf()
