
import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import date, timedelta
import calendar


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

FICHIER_EQUIPEMENTS = BASE_DIR / "data" / "equipement.csv"
FICHIER_PREVENTIF = BASE_DIR / "data" / "maintenance_preventive.csv"

COLONNES = [
    "nom_equipement",
    "periodicite_heures",
    "periodicite_jours",
    "heures_derniere_maintenance",
    "date_derniere_maintenance"
]


# ==================================================
# INITIALISATION ET FICHIERS
# ==================================================

def initialiser_fichier():

    FICHIER_PREVENTIF.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not FICHIER_PREVENTIF.exists():

        pd.DataFrame(
            columns=COLONNES
        ).to_csv(
            FICHIER_PREVENTIF,
            index=False,
            encoding="utf-8"
        )


def charger_equipements():

    if not FICHIER_EQUIPEMENTS.exists():
        return pd.DataFrame()

    df = pd.read_csv(
        FICHIER_EQUIPEMENTS,
        encoding="utf-8-sig"
    )

    df.columns = df.columns.str.strip()

    colonnes_requises = [
        "nom_equipement",
        "heures_fonctionnement"
    ]

    for colonne in colonnes_requises:

        if colonne not in df.columns:
            raise ValueError(
                f"Colonne manquante : {colonne}"
            )

    df["heures_fonctionnement"] = pd.to_numeric(
        df["heures_fonctionnement"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "nom_equipement",
            "heures_fonctionnement"
        ]
    )

    return df.reset_index(drop=True)


def charger_plans():

    initialiser_fichier()

    df = pd.read_csv(
        FICHIER_PREVENTIF,
        encoding="utf-8-sig"
    )

    for colonne in COLONNES:

        if colonne not in df.columns:
            df[colonne] = None

    return df[COLONNES].copy()


def sauvegarder_plans(df):

    df.to_csv(
        FICHIER_PREVENTIF,
        index=False,
        encoding="utf-8"
    )


# ==================================================
# ANALYSE DES PLANS
# ==================================================

def analyser_plan(plan, equipements):

    nom = plan["nom_equipement"]

    correspondance = equipements[
        equipements["nom_equipement"] == nom
    ]

    heures_actuelles = 0

    if not correspondance.empty:

        heures_actuelles = float(
            correspondance.iloc[0]["heures_fonctionnement"]
        )

    periodicite_heures = pd.to_numeric(
        plan["periodicite_heures"],
        errors="coerce"
    )

    periodicite_jours = pd.to_numeric(
        plan["periodicite_jours"],
        errors="coerce"
    )

    derniere_heure = pd.to_numeric(
        plan["heures_derniere_maintenance"],
        errors="coerce"
    )

    date_derniere = pd.to_datetime(
        plan["date_derniere_maintenance"],
        errors="coerce"
    )

    details = []
    alertes = []

    prochaine_heure = None
    prochaine_date = None

    # Critère des heures

    if (
        pd.notna(periodicite_heures)
        and periodicite_heures > 0
    ):

        if pd.notna(derniere_heure):

            prochaine_heure = (
                float(derniere_heure)
                + float(periodicite_heures)
            )

            heures_restantes = (
                prochaine_heure - heures_actuelles
            )

            details.append(
                f"Échéance compteur : {prochaine_heure:.0f} h"
            )

            if heures_restantes <= 0:

                alertes.append("En retard")

            elif heures_restantes <= periodicite_heures * 0.10:

                alertes.append("À prévoir")

        else:

            details.append(
                "Compteur de dernière maintenance manquant"
            )

    # Critère des jours

    if (
        pd.notna(periodicite_jours)
        and periodicite_jours > 0
    ):

        if pd.notna(date_derniere):

            prochaine_date = (
                date_derniere.date()
                + timedelta(days=int(periodicite_jours))
            )

            details.append(
                "Échéance date : "
                + prochaine_date.strftime("%d/%m/%Y")
            )

            if prochaine_date < date.today():

                alertes.append("En retard")

            elif prochaine_date <= date.today() + timedelta(days=7):

                alertes.append("À prévoir")

        else:

            details.append(
                "Date de dernière maintenance manquante"
            )

    # Détermination du statut

    if "En retard" in alertes:

        statut = "En retard"

    elif "À prévoir" in alertes:

        statut = "À prévoir"

    else:

        statut = "Planifiée"

    return {
        "heures_actuelles": heures_actuelles,
        "prochaine_heure": prochaine_heure,
        "prochaine_date": prochaine_date,
        "details": " | ".join(details),
        "statut": statut
    }


# ==================================================
# AFFICHAGE DE LA MAINTENANCE PRÉVENTIVE
# ==================================================

def afficher_maintenance_preventive():

    st.title("Maintenance préventive")

    st.write(
        "Planification et suivi des interventions "
        "selon les heures de fonctionnement et les jours."
    )

    try:

        equipements = charger_equipements()
        plans = charger_plans()

    except Exception as erreur:

        st.error(
            f"Erreur de chargement des données : {erreur}"
        )

        return

    if equipements.empty:

        st.warning(
            "Aucun équipement trouvé. Ajoutez d'abord "
            "des équipements dans le tableau de bord."
        )

        return

    noms = (
        equipements["nom_equipement"]
        .dropna()
        .astype(str)
        .tolist()
    )

    # ==================================================
    # 1. PROGRAMMER UNE MAINTENANCE
    # ==================================================

    st.header("1. Programmer une maintenance")

    with st.form("form_plan_preventif"):

        equipement = st.selectbox(
            "Équipement",
            noms
        )

        col1, col2 = st.columns(2)

        with col1:

            periodicite_heures = st.number_input(
                "Périodicité en heures (0 = désactivée)",
                min_value=0,
                value=500,
                step=50
            )

            heures_derniere = st.number_input(
                "Compteur d'heures lors de la dernière maintenance",
                min_value=0,
                value=0,
                step=10
            )

        with col2:

            periodicite_jours = st.number_input(
                "Périodicité en jours (0 = désactivée)",
                min_value=0,
                value=30,
                step=5
            )

            date_derniere = st.date_input(
                "Date de la dernière maintenance",
                value=date.today()
            )

        enregistrer = st.form_submit_button(
            "Enregistrer le plan"
        )

        if enregistrer:

            compteur = float(
                equipements.loc[
                    equipements["nom_equipement"] == equipement,
                    "heures_fonctionnement"
                ].iloc[0]
            )

            if (
                periodicite_heures == 0
                and periodicite_jours == 0
            ):

                st.error(
                    "Activez au moins une périodicité."
                )

            elif heures_derniere > compteur:

                st.error(
                    "Le compteur de la dernière maintenance "
                    "ne peut pas dépasser le compteur actuel."
                )

            elif equipement in plans["nom_equipement"].values:

                st.error(
                    "Un plan existe déjà pour cet équipement. "
                    "Modifiez le plan existant."
                )

            else:

                nouveau_plan = pd.DataFrame([{
                    "nom_equipement": equipement,
                    "periodicite_heures": periodicite_heures,
                    "periodicite_jours": periodicite_jours,
                    "heures_derniere_maintenance": heures_derniere,
                    "date_derniere_maintenance": date_derniere.isoformat()
                }])

                plans = pd.concat(
                    [plans, nouveau_plan],
                    ignore_index=True
                )

                sauvegarder_plans(plans)

                st.success(
                    "Plan de maintenance enregistré."
                )

                st.rerun()

    # ==================================================
    # 2. TABLEAU DE SUIVI
    # ==================================================

    st.divider()

    st.header("2. Tableau de suivi")

    if plans.empty:

        st.info(
            "Aucun plan de maintenance préventive enregistré."
        )

        return

    resultats = []

    for _, plan in plans.iterrows():

        analyse = analyser_plan(
            plan,
            equipements
        )

        resultats.append({
            "Équipement": plan["nom_equipement"],
            "Heures actuelles": analyse["heures_actuelles"],
            "Périodicité heures": plan["periodicite_heures"],
            "Périodicité jours": plan["periodicite_jours"],
            "Prochaine échéance": analyse["details"],
            "Statut": analyse["statut"]
        })

    tableau = pd.DataFrame(resultats)

    st.dataframe(
        tableau,
        use_container_width=True,
        hide_index=True
    )

    # ==================================================
    # 3. INDICATEURS
    # ==================================================

    st.subheader("Indicateurs de maintenance")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Plans programmés",
        len(plans)
    )

    col2.metric(
        "À prévoir",
        int(
            (tableau["Statut"] == "À prévoir").sum()
        )
    )

    col3.metric(
        "En retard",
        int(
            (tableau["Statut"] == "En retard").sum()
        )
    )

    # ==================================================
    # 4. CALENDRIER DES MAINTENANCES
    # ==================================================

    st.divider()

    st.header("4. Calendrier de maintenance")

    st.write(
        "Consultez les maintenances prévues selon "
        "leur date d'échéance."
    )

    aujourd_hui = date.today()

    mois_options = []

    for i in range(12):

        annee = (
            aujourd_hui.year
            + (aujourd_hui.month - 1 + i) // 12
        )

        mois = (
            (aujourd_hui.month - 1 + i) % 12
        ) + 1

        mois_options.append(
            (annee, mois)
        )

    noms_mois = [
        f"{calendar.month_name[mois]} {annee}"
        for annee, mois in mois_options
    ]

    mois_choisi = st.selectbox(
        "Choisir le mois",
        range(len(mois_options)),
        format_func=lambda x: noms_mois[x]
    )

    annee, mois = mois_options[mois_choisi]

    evenements = []

    for _, plan in plans.iterrows():

        analyse = analyser_plan(
            plan,
            equipements
        )

        prochaine_date = analyse["prochaine_date"]

        if prochaine_date is not None:

            if (
                prochaine_date.year == annee
                and prochaine_date.month == mois
            ):

                evenements.append({
                    "Date": prochaine_date.strftime("%d/%m/%Y"),
                    "Équipement": plan["nom_equipement"],
                    "Type": "Maintenance périodique",
                    "Statut": analyse["statut"]
                })

    if evenements:

        calendrier = pd.DataFrame(evenements)

        calendrier["Date_tri"] = pd.to_datetime(
            calendrier["Date"],
            format="%d/%m/%Y"
        )

        calendrier = calendrier.sort_values(
            "Date_tri"
        ).drop(
            columns=["Date_tri"]
        )

        st.dataframe(
            calendrier,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Aucune maintenance prévue par date pour ce mois."
        )

    st.caption(
        "Remarque : les échéances en heures sont suivies "
        "dans le tableau de suivi. Leur date réelle dépend "
        "du rythme d'utilisation de chaque équipement."
    )

    # ==================================================
    # 5. ENREGISTRER UNE MAINTENANCE RÉALISÉE
    # ==================================================

    st.divider()

    st.header("5. Enregistrer une maintenance réalisée")

    equipement_termine = st.selectbox(
        "Choisir l'équipement concerné",
        plans["nom_equipement"].tolist(),
        key="equipement_termine"
    )

    plan_selectionne = plans[
        plans["nom_equipement"] == equipement_termine
    ].iloc[0]

    ligne_equipement = equipements[
        equipements["nom_equipement"] == equipement_termine
    ]

    if ligne_equipement.empty:

        st.warning(
            "Cet équipement n'existe plus dans le parc."
        )

    else:

        compteur_actuel = float(
            ligne_equipement.iloc[0]["heures_fonctionnement"]
        )

        st.write(
            f"Compteur actuel : **{compteur_actuel:.0f} heures**"
        )

        if st.button(
            "Confirmer la maintenance réalisée"
        ):

            index = plans[
                plans["nom_equipement"] == equipement_termine
            ].index[0]

            plans.loc[
                index,
                "heures_derniere_maintenance"
            ] = compteur_actuel

            plans.loc[
                index,
                "date_derniere_maintenance"
            ] = date.today().isoformat()

            sauvegarder_plans(plans)

            st.success(
                "Maintenance réalisée et prochaines échéances actualisées."
            )

            st.rerun()

    # ==================================================
    # 6. SUPPRIMER UN PLAN
    # ==================================================

    st.divider()

    st.header("6. Supprimer un plan")

    equipement_supprimer = st.selectbox(
        "Plan à supprimer",
        plans["nom_equipement"].tolist(),
        key="supprimer_plan"
    )

    confirmation = st.checkbox(
        "Je confirme la suppression de ce plan.",
        key="confirmation_suppression_plan"
    )

    if st.button(
        "Supprimer le plan",
        type="secondary"
    ):

        if confirmation:

            plans = plans[
                plans["nom_equipement"] != equipement_supprimer
            ]

            sauvegarder_plans(plans)

            st.success(
                "Plan supprimé."
            )

            st.rerun()

        else:

            st.error(
                "Veuillez confirmer la suppression."
            )
