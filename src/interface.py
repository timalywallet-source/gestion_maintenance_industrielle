
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import csv

from pathlib import Path
from rapport_pdf import generer_rapport_pdf
from maintenance_preventive import afficher_maintenance_preventive
from ordres_travail import afficher_ordres_travail
from performance import afficher_performance
from diagnostic import afficher_diagnostic
from maintenance_conditionnelle import afficher_maintenance_conditionnelle


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

FICHIER = BASE_DIR / "data" / "rapport_maintenance.csv"
FICHIER_EQUIPEMENTS = BASE_DIR / "data" / "equipement.csv"
DOSSIER_RAPPORTS = BASE_DIR / "rapports"

COLONNES_INTERVENTIONS = [
    "equipement",
    "fonctionnement",
    "pannes",
    "reparation",
    "mtbf",
    "mttr",
    "disponibilite"
]

COLONNES_EQUIPEMENTS = [
    "nom_equipement",
    "heures_fonctionnement",
    "nombre_pannes",
    "durees_reparation"
]

st.set_page_config(
    page_title="Gestion de maintenance",
    page_icon="⚙️",
    layout="wide"
)


# ==================================================
# NAVIGATION
# ==================================================

st.sidebar.title("⚙️ Gestion de maintenance")

page = st.sidebar.radio(
    "Navigation",
    [
        "Tableau de bord",
        "Maintenance préventive",
        "Ordres de travail",
        "Performance maintenance",
        "Diagnostic intelligent",
        "Maintenance conditionnelle"
    ]
)

if page == "Maintenance préventive":

    afficher_maintenance_preventive()

    st.stop()

if page == "Ordres de travail":
    afficher_ordres_travail()

    st.stop()

if page == "Performance maintenance":
    afficher_performance()       

    st.stop()

if page == "Diagnostic intelligent":
    afficher_diagnostic()

    st.stop()

if page == "Maintenance conditionnelle":
    afficher_maintenance_conditionnelle()

    st.stop()

# ==================================================
# CALCUL DES INDICATEURS
# ==================================================

def calculer_indicateurs(fonctionnement, pannes, reparation):

    if pannes <= 0 or fonctionnement <= 0:
        return 0, 0, 0

    mtbf = fonctionnement / pannes
    mttr = reparation / pannes

    disponibilite = (
        mtbf / (mtbf + mttr)
    ) * 100

    return mtbf, mttr, disponibilite


def determiner_etat(disponibilite):

    if disponibilite >= 95:
        return "BON"

    elif disponibilite >= 85:
        return "À SURVEILLER"

    return "CRITIQUE"


# ==================================================
# CHARGEMENT DES ÉQUIPEMENTS
# ==================================================

@st.cache_data
def charger_equipements():

    if not FICHIER_EQUIPEMENTS.exists():
        return pd.DataFrame(columns=COLONNES_EQUIPEMENTS)

    df = pd.read_csv(
        FICHIER_EQUIPEMENTS,
        encoding="utf-8-sig"
    )

    df.columns = df.columns.str.strip()

    for colonne in COLONNES_EQUIPEMENTS:

        if colonne not in df.columns:
            raise ValueError(
                f"Colonne manquante dans equipement.csv : {colonne}"
            )

    df["nom_equipement"] = df[
        "nom_equipement"
    ].astype(str).str.strip()

    df["heures_fonctionnement"] = pd.to_numeric(
        df["heures_fonctionnement"],
        errors="coerce"
    )

    df["nombre_pannes"] = pd.to_numeric(
        df["nombre_pannes"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "nom_equipement",
            "heures_fonctionnement",
            "nombre_pannes"
        ]
    )

    df = df[
        df["nom_equipement"] != ""
    ]

    return df.reset_index(drop=True)


# ==================================================
# SAUVEGARDE DES ÉQUIPEMENTS
# ==================================================

def sauvegarder_equipements(df):

    FICHIER_EQUIPEMENTS.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        FICHIER_EQUIPEMENTS,
        index=False,
        encoding="utf-8"
    )

    st.cache_data.clear()


# ==================================================
# ANALYSE DU PARC
# ==================================================

def analyser_equipements(df):

    resultats = []

    for _, ligne in df.iterrows():

        try:

            durees = [
                float(x.strip())
                for x in str(
                    ligne["durees_reparation"]
                ).split(";")
                if x.strip()
            ]

            fonctionnement = float(
                ligne["heures_fonctionnement"]
            )

            pannes = int(
                ligne["nombre_pannes"]
            )

            if pannes <= 0 or fonctionnement <= 0:
                continue

            if len(durees) != pannes or any(x < 0 for x in durees):
                continue

            reparation = sum(durees)

            mtbf, mttr, disponibilite = calculer_indicateurs(
                fonctionnement,
                pannes,
                reparation
            )

            resultats.append({
                "Équipement": ligne["nom_equipement"],
                "Fonctionnement (h)": fonctionnement,
                "Pannes": pannes,
                "Réparation totale (h)": reparation,
                "MTBF (h)": mtbf,
                "MTTR (h)": mttr,
                "Disponibilité (%)": disponibilite,
                "État": determiner_etat(disponibilite)
            })

        except (ValueError, TypeError):

            continue

    return pd.DataFrame(resultats)


# ==================================================
# CHARGEMENT DES INTERVENTIONS
# ==================================================

@st.cache_data
def charger_interventions():

    if not FICHIER.exists():
        return pd.DataFrame(columns=COLONNES_INTERVENTIONS)

    df = pd.read_csv(
        FICHIER,
        header=None,
        names=COLONNES_INTERVENTIONS,
        encoding="utf-8-sig"
    )

    for colonne in COLONNES_INTERVENTIONS[1:]:

        df[colonne] = pd.to_numeric(
            df[colonne],
            errors="coerce"
        )

    return df.dropna().reset_index(drop=True)


def sauvegarder_interventions(df):

    FICHIER.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        FICHIER,
        index=False,
        header=False,
        encoding="utf-8"
    )

    st.cache_data.clear()


# ==================================================
# EN-TÊTE
# ==================================================

st.title("⚙️ Gestion de la maintenance industrielle")

st.caption(
    "Suivi des performances et analyse des équipements"
)


# ==================================================
# DIAGNOSTIC DES FICHIERS
# ==================================================

with st.expander("Diagnostic des fichiers"):

    st.write(
        "Chemin du fichier équipements :",
        str(FICHIER_EQUIPEMENTS)
    )

    st.write(
        "Fichier équipements trouvé :",
        FICHIER_EQUIPEMENTS.exists()
    )

    st.write(
        "Chemin du fichier interventions :",
        str(FICHIER)
    )


# ==================================================
# CHARGEMENT DU PARC
# ==================================================

try:

    equipements = charger_equipements()

except Exception as erreur:

    st.error(
        f"Erreur de lecture du fichier équipements : {erreur}"
    )

    st.stop()


st.header("Gestion du parc d'équipements")

st.metric(
    "Nombre total d'équipements",
    len(equipements)
)


# ==================================================
# AFFICHAGE DES ÉQUIPEMENTS EXISTANTS
# ==================================================

st.subheader("Équipements enregistrés")

if not equipements.empty:

    analyse = analyser_equipements(equipements)

    if not analyse.empty:

        st.dataframe(
            analyse.round(2),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning(
            "Les équipements ont été chargés, mais certaines données de réparation sont incohérentes."
        )

    st.write("Données enregistrées dans equipement.csv :")

    st.dataframe(
        equipements,
        use_container_width=True,
        hide_index=True
    )

else:

    st.warning(
        "Aucun équipement trouvé dans equipement.csv."
    )


st.divider()


# ==================================================
# AJOUT D'UN ÉQUIPEMENT
# ==================================================

st.subheader("Ajouter un équipement")

with st.form("ajout_equipement"):

    nom = st.text_input(
        "Nom de l'équipement"
    )

    heures = st.number_input(
        "Heures de fonctionnement",
        min_value=0.01,
        value=100.0,
        step=10.0
    )

    nombre = st.number_input(
        "Nombre de pannes",
        min_value=1,
        value=1,
        step=1
    )

    durees = st.text_input(
        "Durées de réparation séparées par ;",
        placeholder="Exemple : 2;3;1"
    )

    ajouter = st.form_submit_button(
        "Ajouter l'équipement"
    )

    if ajouter:

        try:

            liste_durees = [
                float(x.strip())
                for x in durees.split(";")
                if x.strip()
            ]

            if not nom.strip():

                st.error("Le nom est obligatoire.")

            elif not liste_durees or any(x < 0 for x in liste_durees):

                st.error("Saisis des durées valides.")

            elif len(liste_durees) != int(nombre):

                st.error(
                    "Le nombre de durées doit correspondre au nombre de pannes."
                )

            elif (
                equipements["nom_equipement"]
                .str.lower()
                .eq(nom.strip().lower())
                .any()
            ):

                st.error("Cet équipement existe déjà.")

            else:

                nouvelle_ligne = pd.DataFrame([{
                    "nom_equipement": nom.strip(),
                    "heures_fonctionnement": heures,
                    "nombre_pannes": int(nombre),
                    "durees_reparation": ";".join(
                        str(x) for x in liste_durees
                    )
                }])

                equipements = pd.concat(
                    [equipements, nouvelle_ligne],
                    ignore_index=True
                )

                sauvegarder_equipements(equipements)

                st.success("Équipement ajouté avec succès.")

                st.rerun()

        except ValueError:

            st.error("Format des durées incorrect.")


st.divider()


# ==================================================
# MODIFICATION D'UN ÉQUIPEMENT
# ==================================================

if not equipements.empty:

    st.subheader("Modifier un équipement")

    choix = st.selectbox(
        "Sélectionner un équipement",
        equipements["nom_equipement"].tolist()
    )

    index = equipements.index[
        equipements["nom_equipement"] == choix
    ][0]

    ligne = equipements.loc[index]

    with st.form("modifier_equipement"):

        nouveau_nom = st.text_input(
            "Nom",
            value=str(ligne["nom_equipement"])
        )

        nouvelles_heures = st.number_input(
            "Heures de fonctionnement",
            min_value=0.01,
            value=float(ligne["heures_fonctionnement"]),
            step=10.0
        )

        nouvelles_pannes = st.number_input(
            "Nombre de pannes",
            min_value=1,
            value=int(ligne["nombre_pannes"]),
            step=1
        )

        nouvelles_durees = st.text_input(
            "Durées de réparation",
            value=str(ligne["durees_reparation"])
        )

        modifier = st.form_submit_button(
            "Enregistrer les modifications"
        )

        if modifier:

            try:

                liste_durees = [
                    float(x.strip())
                    for x in nouvelles_durees.split(";")
                    if x.strip()
                ]

                doublon = (
                    equipements["nom_equipement"].str.lower().eq(
                        nouveau_nom.strip().lower()
                    )
                    & (equipements.index != index)
                ).any()

                if not nouveau_nom.strip():

                    st.error("Le nom est obligatoire.")

                elif doublon:

                    st.error("Cet équipement existe déjà.")

                elif not liste_durees or any(x < 0 for x in liste_durees):

                    st.error("Durées incorrectes.")

                elif len(liste_durees) != int(nouvelles_pannes):

                    st.error(
                        "Le nombre de durées doit correspondre au nombre de pannes."
                    )

                else:

                    equipements.loc[index, "nom_equipement"] = nouveau_nom.strip()

                    equipements.loc[index, "heures_fonctionnement"] = nouvelles_heures

                    equipements.loc[index, "nombre_pannes"] = int(nouvelles_pannes)

                    equipements.loc[index, "durees_reparation"] = ";".join(
                        str(x) for x in liste_durees
                    )

                    sauvegarder_equipements(equipements)

                    st.success("Équipement modifié.")

                    st.rerun()

            except ValueError:

                st.error("Format des durées incorrect.")


# ==================================================
# SUPPRESSION D'UN ÉQUIPEMENT
# ==================================================

if not equipements.empty:

    st.subheader("Supprimer un équipement")

    with st.form("supprimer_equipement"):

        choix_suppression = st.selectbox(
            "Équipement à supprimer",
            equipements["nom_equipement"].tolist()
        )

        confirmation = st.checkbox(
            "Je confirme la suppression."
        )

        supprimer = st.form_submit_button(
            "Supprimer l'équipement"
        )

        if supprimer:

            if confirmation:

                equipements = equipements[
                    equipements["nom_equipement"] != choix_suppression
                ].reset_index(drop=True)

                sauvegarder_equipements(equipements)

                st.success("Équipement supprimé.")

                st.rerun()

            else:

                st.error("Veuillez confirmer la suppression.")


st.divider()


# ==================================================
# ENREGISTREMENT DES INTERVENTIONS
# ==================================================

st.header("Enregistrer une intervention")

noms_equipements = (
    equipements["nom_equipement"].tolist()
    if not equipements.empty
    else []
)

if noms_equipements:

    with st.form("form_intervention"):

        equipement = st.selectbox(
            "Choisir un équipement",
            noms_equipements
        )

        fonctionnement = st.number_input(
            "Temps de fonctionnement (heures)",
            min_value=0.01,
            value=1.0,
            step=1.0
        )

        pannes = st.number_input(
            "Nombre de pannes",
            min_value=1,
            value=1,
            step=1
        )

        reparation = st.number_input(
            "Temps total de réparation (heures)",
            min_value=0.0,
            value=0.0,
            step=0.5
        )

        enregistrer = st.form_submit_button(
            "Enregistrer l'intervention"
        )

        if enregistrer:

            mtbf, mttr, disponibilite = calculer_indicateurs(
                fonctionnement,
                pannes,
                reparation
            )

            df_interventions = charger_interventions()

            nouvelle_ligne = pd.DataFrame([{
                "equipement": equipement,
                "fonctionnement": fonctionnement,
                "pannes": int(pannes),
                "reparation": reparation,
                "mtbf": mtbf,
                "mttr": mttr,
                "disponibilite": disponibilite
            }])

            df_interventions = pd.concat(
                [df_interventions, nouvelle_ligne],
                ignore_index=True
            )

            sauvegarder_interventions(df_interventions)

            st.success("Intervention enregistrée.")

            st.rerun()

else:

    st.info(
        "Ajoute d'abord un équipement."
    )


st.divider()


# ==================================================
# ANALYSE DES INTERVENTIONS
# ==================================================

st.header("Analyse des interventions")

df = charger_interventions()

if not df.empty:

    par_equipement = df.groupby(
        "equipement",
        as_index=False
    ).agg({
        "mtbf": "mean",
        "mttr": "mean",
        "disponibilite": "mean"
    })

    par_equipement["etat"] = par_equipement[
        "disponibilite"
    ].apply(determiner_etat)

    st.subheader("Indicateurs clés")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Interventions", len(df))

    col2.metric(
        "Équipements suivis",
        df["equipement"].nunique()
    )

    col3.metric(
        "MTBF moyen",
        f"{df['mtbf'].mean():.2f} h"
    )

    col4.metric(
        "MTTR moyen",
        f"{df['mttr'].mean():.2f} h"
    )

    st.metric(
        "Disponibilité moyenne",
        f"{df['disponibilite'].mean():.2f} %"
    )

    st.subheader("Historique des interventions")

    st.dataframe(
        df.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Visualisation des performances")

    col1, col2 = st.columns(2)

    with col1:

        graphique = par_equipement.set_index(
            "equipement"
        )[["mtbf", "mttr"]]

        st.bar_chart(graphique)

    with col2:

        disponibilite = par_equipement.set_index(
            "equipement"
        )[["disponibilite"]]

        st.bar_chart(disponibilite)

    st.subheader("Alertes de maintenance")

    mttr_moyen = df["mttr"].mean()

    alertes = []

    for _, ligne in par_equipement.iterrows():

        nom = ligne["equipement"]
        disponibilite = ligne["disponibilite"]
        mttr = ligne["mttr"]

        if disponibilite < 85:

            alertes.append(
                f"CRITIQUE : {nom}, disponibilité {disponibilite:.2f} %."
            )

        elif disponibilite < 95:

            alertes.append(
                f"ATTENTION : {nom}, disponibilité {disponibilite:.2f} %."
            )

        if mttr > mttr_moyen:

            alertes.append(
                f"MTTR supérieur à la moyenne : {nom}, {mttr:.2f} h."
            )

    if alertes:

        for alerte in alertes:
            st.warning(alerte)

    else:

        st.success("Aucune alerte détectée.")

else:

    st.info(
        "Aucune intervention enregistrée pour le moment."
    )


st.divider()


# ==================================================
# RAPPORT PDF
# ==================================================

st.header("Rapport de maintenance")

if st.button("Générer le rapport PDF"):

    generer_rapport_pdf()

    fichiers_pdf = list(
        DOSSIER_RAPPORTS.glob(
            "rapport_maintenance_*.pdf"
        )
    )

    if fichiers_pdf:

        dernier_pdf = max(
            fichiers_pdf,
            key=lambda f: f.stat().st_mtime
        )

        with open(dernier_pdf, "rb") as fichier:

            st.download_button(
                "Télécharger le rapport PDF",
                data=fichier.read(),
                file_name=dernier_pdf.name,
                mime="application/pdf"
            )

    else:

        st.error("Rapport PDF introuvable.")


# ==================================================
# ACTUALISATION
# ==================================================

if st.button("Actualiser les données"):

    st.cache_data.clear()

    st.rerun()
