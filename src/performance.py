
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import date

# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER_OT = BASE_DIR / "data" / "ordres_travail.csv"


# ==================================================
# CHARGEMENT DES DONNEES
# ==================================================

def charger_donnees():

    colonnes = [
        "numero_ot",
        "nom_equipement",
        "type_maintenance",
        "description",
        "technicien",
        "date_prevue",
        "priorite",
        "statut",
        "date_realisation"
    ]

    if not FICHIER_OT.exists():
        return pd.DataFrame(columns=colonnes)

    try:
        df = pd.read_csv(
            FICHIER_OT,
            encoding="utf-8-sig"
        )

        for colonne in colonnes:
            if colonne not in df.columns:
                df[colonne] = ""

        return df[colonnes].fillna("")

    except Exception as erreur:
        st.error(f"Erreur de lecture du fichier : {erreur}")
        return pd.DataFrame(columns=colonnes)


# ==================================================
# PREPARATION DES DONNEES
# ==================================================

def preparer_donnees(df):

    df = df.copy()

    df["date_prevue"] = pd.to_datetime(
        df["date_prevue"],
        errors="coerce"
    )

    df["date_realisation"] = pd.to_datetime(
        df["date_realisation"],
        errors="coerce"
    )

    df["statut"] = df["statut"].astype(str).str.strip()
    df["type_maintenance"] = (
        df["type_maintenance"].astype(str).str.strip()
    )

    df["jours_retard"] = 0

    # OT terminés : retard calculé avec la date réelle
    termines = (
        (df["statut"] == "Terminé")
        & df["date_prevue"].notna()
        & df["date_realisation"].notna()
    )

    df.loc[termines, "jours_retard"] = (
        (
            df.loc[termines, "date_realisation"].dt.normalize()
            - df.loc[termines, "date_prevue"].dt.normalize()
        ).dt.days.clip(lower=0)
    )

    # OT non terminés : retard calculé par rapport à aujourd'hui
    non_termines = (
        (df["statut"] != "Terminé")
        & df["date_prevue"].notna()
    )

    aujourd_hui = pd.Timestamp(date.today())

    df.loc[non_termines, "jours_retard"] = (
        (
            aujourd_hui
            - df.loc[non_termines, "date_prevue"].dt.normalize()
        ).dt.days.clip(lower=0)
    )

    df["est_en_retard"] = (
        df["jours_retard"] > 0
    )

    return df


# ==================================================
# AFFICHAGE DU TABLEAU DE BORD
# ==================================================

def afficher_performance():

    st.title("📊 Pilotage de la performance maintenance")

    st.write(
        "Analyse des interventions, des délais et de la performance "
        "des activités de maintenance."
    )

    df = charger_donnees()

    if df.empty:
        st.warning(
            "Aucun ordre de travail disponible. "
            "Crée d'abord des OT dans le module Ordres de travail."
        )
        return

    df = preparer_donnees(df)

    # ==================================================
    # FILTRES
    # ==================================================

    st.subheader("Filtres d'analyse")

    col1, col2 = st.columns(2)

    equipements = [
        "Tous"
    ] + sorted(
        df["nom_equipement"].dropna().astype(str).unique().tolist()
    )

    techniciens = [
        "Tous"
    ] + sorted(
        df["technicien"].dropna().astype(str).unique().tolist()
    )

    with col1:
        filtre_equipement = st.selectbox(
            "Équipement",
            equipements
        )

    with col2:
        filtre_technicien = st.selectbox(
            "Technicien",
            techniciens
        )

    df_filtre = df.copy()

    if filtre_equipement != "Tous":
        df_filtre = df_filtre[
            df_filtre["nom_equipement"] == filtre_equipement
        ]

    if filtre_technicien != "Tous":
        df_filtre = df_filtre[
            df_filtre["technicien"] == filtre_technicien
        ]

    if df_filtre.empty:
        st.warning("Aucun résultat pour les filtres sélectionnés.")
        return

    st.divider()

    # ==================================================
    # INDICATEURS PRINCIPAUX
    # ==================================================

    total = len(df_filtre)

    termines = (
        df_filtre["statut"] == "Terminé"
    ).sum()

    en_attente = (
        df_filtre["statut"] == "En attente"
    ).sum()

    en_cours = (
        df_filtre["statut"] == "En cours"
    ).sum()

    ot_en_retard = (
        df_filtre["est_en_retard"]
        & (df_filtre["statut"] != "Terminé")
    ).sum()

    taux_realisation = (
        termines / total * 100
        if total > 0 else 0
    )

    st.subheader("Indicateurs clés de performance (KPI)")

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total OT", total)
    c2.metric("Terminés", int(termines))
    c3.metric("En attente", int(en_attente))
    c4.metric("En cours", int(en_cours))
    c5.metric("En retard", int(ot_en_retard))

    st.metric(
        "Taux de réalisation",
        f"{taux_realisation:.2f} %"
    )

    # ==================================================
    # RESPECT DES DELAIS
    # ==================================================

    st.divider()
    st.subheader("Respect des délais")

    ot_termines = df_filtre[
        df_filtre["statut"] == "Terminé"
    ]

    ot_termines_analysables = ot_termines[
        ot_termines["date_prevue"].notna()
        & ot_termines["date_realisation"].notna()
    ]

    total_analysable = len(ot_termines_analysables)

    if total_analysable > 0:

        dans_delais = (
            ot_termines_analysables["jours_retard"] == 0
        ).sum()

        taux_respect = (
            dans_delais / total_analysable * 100
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "OT terminés analysables",
            total_analysable
        )

        col2.metric(
            "Terminés dans les délais",
            int(dans_delais)
        )

        col3.metric(
            "Taux de respect des délais",
            f"{taux_respect:.2f} %"
        )

    else:

        st.info(
            "Les dates de réalisation sont nécessaires pour calculer "
            "le taux de respect des délais."
        )

    # ==================================================
    # GRAPHIQUE : STATUT DES OT
    # ==================================================

    st.divider()
    st.subheader("Répartition des ordres de travail par statut")

    statuts = df_filtre["statut"].value_counts()

    fig, ax = plt.subplots(figsize=(8, 4))

    statuts.plot(
        kind="bar",
        ax=ax
    )

    ax.set_title("Répartition des OT par statut")
    ax.set_xlabel("Statut")
    ax.set_ylabel("Nombre d'ordres de travail")
    ax.tick_params(axis="x", rotation=0)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    # ==================================================
    # GRAPHIQUE : PREVENTIF ET CORRECTIF
    # ==================================================

    st.divider()
    st.subheader("Maintenance préventive et corrective")

    types = df_filtre["type_maintenance"].value_counts()

    fig, ax = plt.subplots(figsize=(7, 4))

    types.plot(
        kind="pie",
        autopct="%1.1f%%",
        ax=ax
    )

    ax.set_ylabel("")
    ax.set_title("Répartition par type de maintenance")

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    # ==================================================
    # INTERVENTIONS PAR EQUIPEMENT
    # ==================================================

    st.divider()
    st.subheader("Nombre d'interventions par équipement")

    par_equipement = (
        df_filtre["nom_equipement"]
        .value_counts()
    )

    fig, ax = plt.subplots(figsize=(9, 4))

    par_equipement.plot(
        kind="bar",
        ax=ax
    )

    ax.set_title("Interventions par équipement")
    ax.set_xlabel("Équipement")
    ax.set_ylabel("Nombre d'OT")
    ax.tick_params(axis="x", rotation=30)

    plt.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    # ==================================================
    # RETARDS PAR TECHNICIEN
    # ==================================================

    st.divider()
    st.subheader("Analyse des retards par technicien")

    retards = df_filtre[
        (df_filtre["est_en_retard"])
        & (df_filtre["statut"] != "Terminé")
    ]

    if not retards.empty:

        retards_technicien = (
            retards["technicien"]
            .value_counts()
        )

        fig, ax = plt.subplots(figsize=(8, 4))

        retards_technicien.plot(
            kind="bar",
            ax=ax
        )

        ax.set_title("OT en retard par technicien")
        ax.set_xlabel("Technicien")
        ax.set_ylabel("Nombre d'OT en retard")
        ax.tick_params(axis="x", rotation=25)

        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    else:

        st.success("Aucun OT en retard.")

    # ==================================================
    # EVOLUTION MENSUELLE
    # ==================================================

    st.divider()
    st.subheader("Évolution mensuelle des interventions")

    df_mois = df_filtre[
        df_filtre["date_prevue"].notna()
    ].copy()

    if not df_mois.empty:

        df_mois["mois"] = (
            df_mois["date_prevue"].dt.to_period("M").astype(str)
        )

        evolution = (
            df_mois.groupby("mois")
            .size()
            .sort_index()
        )

        fig, ax = plt.subplots(figsize=(9, 4))

        evolution.plot(
            kind="line",
            marker="o",
            ax=ax
        )

        ax.set_title("Nombre d'OT planifiés par mois")
        ax.set_xlabel("Mois")
        ax.set_ylabel("Nombre d'OT")
        ax.tick_params(axis="x", rotation=30)

        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    else:

        st.info("Aucune date prévue exploitable.")

    # ==================================================
    # TABLEAU DETAILLE
    # ==================================================

    st.divider()
    st.subheader("Tableau détaillé des performances")

    colonnes = [
        "numero_ot",
        "nom_equipement",
        "technicien",
        "type_maintenance",
        "date_prevue",
        "date_realisation",
        "statut",
        "jours_retard"
    ]

    st.dataframe(
        df_filtre[colonnes],
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Télécharger le rapport de performance (CSV)",
        data=df_filtre[colonnes].to_csv(
            index=False
        ).encode("utf-8-sig"),
        file_name="rapport_performance_maintenance.csv",
        mime="text/csv"
    )
