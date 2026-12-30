
import streamlit as st
import pandas as pd
from pathlib import Path


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER_EQUIPEMENTS = BASE_DIR / "data" / "equipement.csv"


# ==================================================
# CHARGEMENT DES DONNÉES
# ==================================================

def charger_donnees():

    if not FICHIER_EQUIPEMENTS.exists():
        return pd.DataFrame()

    df = pd.read_csv(
        FICHIER_EQUIPEMENTS,
        encoding="utf-8-sig"
    )

    colonnes = [
        "nom_equipement",
        "heures_fonctionnement",
        "nombre_pannes",
        "durees_reparation"
    ]

    if not all(c in df.columns for c in colonnes):
        return pd.DataFrame()

    return df


# ==================================================
# CALCUL DES INDICATEURS
# ==================================================

def calculer_indicateurs(df):

    resultats = []

    for _, ligne in df.iterrows():

        try:

            heures = float(ligne["heures_fonctionnement"])
            pannes = int(ligne["nombre_pannes"])

            durees = [
                float(x.strip())
                for x in str(ligne["durees_reparation"]).split(";")
                if x.strip()
            ]

            if heures <= 0 or pannes <= 0:
                continue

            if len(durees) != pannes or any(x < 0 for x in durees):
                continue

            mtbf = heures / pannes
            mttr = sum(durees) / pannes

            disponibilite = (
                mtbf / (mtbf + mttr) * 100
                if mtbf + mttr > 0
                else 0
            )

            resultats.append({
                "Équipement": ligne["nom_equipement"],
                "MTBF (h)": mtbf,
                "MTTR (h)": mttr,
                "Disponibilité (%)": disponibilite
            })

        except (ValueError, TypeError):
            continue

    return pd.DataFrame(resultats)


# ==================================================
# DIAGNOSTIC AUTOMATIQUE
# ==================================================

def determiner_risque(ligne):

    score = 0
    raisons = []
    actions = []

    disponibilite = ligne["Disponibilité (%)"]
    mtbf = ligne["MTBF (h)"]
    mttr = ligne["MTTR (h)"]

    if disponibilite < 85:
        score += 3
        raisons.append("Disponibilité très faible")
        actions.append("Réaliser un diagnostic technique approfondi")

    elif disponibilite < 95:
        score += 2
        raisons.append("Disponibilité à surveiller")
        actions.append("Renforcer le suivi de fonctionnement")

    if mtbf < 100:
        score += 3
        raisons.append("Fréquence de panne élevée")
        actions.append("Rechercher les causes récurrentes des pannes")

    elif mtbf < 200:
        score += 2
        raisons.append("MTBF relativement faible")
        actions.append("Contrôler les composants sensibles")

    if mttr > 5:
        score += 2
        raisons.append("Temps de réparation élevé")
        actions.append("Améliorer les méthodes de réparation")

    elif mttr > 3:
        score += 1
        raisons.append("Temps de réparation à surveiller")
        actions.append("Vérifier la disponibilité des pièces de rechange")

    if score >= 5:
        niveau = "ÉLEVÉ"
    elif score >= 2:
        niveau = "MOYEN"
    else:
        niveau = "FAIBLE"

    if not raisons:
        raisons.append("Aucune anomalie détectée selon les seuils définis")

    if not actions:
        actions.append("Maintenir le programme de maintenance actuel")

    return niveau, score, raisons, actions


# ==================================================
# AFFICHAGE DU DIAGNOSTIC
# ==================================================

def afficher_diagnostic():

    st.title("Diagnostic intelligent des équipements")

    st.caption(
        "Évaluation automatique des risques à partir des indicateurs de maintenance."
    )

    df = charger_donnees()

    if df.empty:
        st.warning("Aucune donnée exploitable dans equipement.csv.")
        return

    resultats = calculer_indicateurs(df)

    if resultats.empty:
        st.warning("Impossible de calculer les indicateurs. Vérifie les données.")
        return

    diagnostics = []

    for _, ligne in resultats.iterrows():

        niveau, score, raisons, actions = determiner_risque(ligne)

        diagnostics.append({
            "Équipement": ligne["Équipement"],
            "MTBF (h)": ligne["MTBF (h)"],
            "MTTR (h)": ligne["MTTR (h)"],
            "Disponibilité (%)": ligne["Disponibilité (%)"],
            "Score de risque": score,
            "Niveau de risque": niveau,
            "Causes à examiner": " ; ".join(raisons),
            "Actions proposées": " ; ".join(actions)
        })

    diagnostic = pd.DataFrame(diagnostics)

    st.subheader("Indicateurs de risque")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Risque élevé",
        int((diagnostic["Niveau de risque"] == "ÉLEVÉ").sum())
    )

    col2.metric(
        "Risque moyen",
        int((diagnostic["Niveau de risque"] == "MOYEN").sum())
    )

    col3.metric(
        "Risque faible",
        int((diagnostic["Niveau de risque"] == "FAIBLE").sum())
    )

    st.divider()

    st.subheader("Résultats du diagnostic")

    st.dataframe(
        diagnostic.round(2),
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Détail par équipement")

    for _, ligne in diagnostic.iterrows():

        niveau = ligne["Niveau de risque"]

        with st.expander(
            f"{ligne['Équipement']} — Risque {niveau}"
        ):

            st.write("**Causes à examiner :**")
            st.write(ligne["Causes à examiner"])

            st.write("**Actions proposées :**")
            st.write(ligne["Actions proposées"])

            st.write(
                f"Score de risque : {ligne['Score de risque']}"
            )

    st.download_button(
        "Télécharger le diagnostic CSV",
        data=diagnostic.to_csv(index=False).encode("utf-8-sig"),
        file_name="diagnostic_equipements.csv",
        mime="text/csv"
    )
