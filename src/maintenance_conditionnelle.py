
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

from pathlib import Path
from datetime import date


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

FICHIER_MESURES = BASE_DIR / "data" / "mesures_conditionnelles.csv"
FICHIER_EQUIPEMENTS = BASE_DIR / "data" / "equipement.csv"

COLONNES = [
    "date",
    "equipement",
    "temperature",
    "vibration",
    "bruit"
]


# ==================================================
# INITIALISATION
# ==================================================

def initialiser_fichier():

    FICHIER_MESURES.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not FICHIER_MESURES.exists():

        pd.DataFrame(
            columns=COLONNES
        ).to_csv(
            FICHIER_MESURES,
            index=False,
            encoding="utf-8"
        )


# ==================================================
# CHARGEMENT DES DONNÉES
# ==================================================

def charger_equipements():

    if not FICHIER_EQUIPEMENTS.exists():
        return []

    df = pd.read_csv(
        FICHIER_EQUIPEMENTS,
        encoding="utf-8-sig"
    )

    if "nom_equipement" not in df.columns:
        return []

    return (
        df["nom_equipement"]
        .dropna()
        .astype(str)
        .tolist()
    )


def charger_mesures():

    initialiser_fichier()

    df = pd.read_csv(
        FICHIER_MESURES,
        encoding="utf-8-sig"
    )

    for colonne in COLONNES:

        if colonne not in df.columns:
            df[colonne] = None

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

    for colonne in ["temperature", "vibration", "bruit"]:

        df[colonne] = pd.to_numeric(
            df[colonne],
            errors="coerce"
        )

    return df[COLONNES].dropna(
        subset=["date", "equipement"]
    ).reset_index(drop=True)


# ==================================================
# SAUVEGARDE
# ==================================================

def sauvegarder_mesures(df):

    df.to_csv(
        FICHIER_MESURES,
        index=False,
        encoding="utf-8"
    )


# ==================================================
# ANALYSE DES MESURES
# ==================================================

def analyser_mesures(ligne, seuils):

    alertes = []

    if ligne["temperature"] > seuils["temperature"]:
        alertes.append("Température supérieure au seuil")

    if ligne["vibration"] > seuils["vibration"]:
        alertes.append("Vibrations supérieures au seuil")

    if ligne["bruit"] > seuils["bruit"]:
        alertes.append("Bruit supérieur au seuil")

    if len(alertes) >= 2:
        niveau = "ÉLEVÉ"

    elif len(alertes) == 1:
        niveau = "À SURVEILLER"

    else:
        niveau = "NORMAL"

    return niveau, alertes


# ==================================================
# INTERFACE PRINCIPALE
# ==================================================

def afficher_maintenance_conditionnelle():

    st.title("Maintenance conditionnelle")

    st.caption(
        "Surveillance des paramètres physiques des équipements."
    )

    equipements = charger_equipements()

    if not equipements:

        st.warning(
            "Ajoute d'abord des équipements dans le tableau de bord."
        )

        return

    df = charger_mesures()

    # --------------------------------------------------
    # SEUILS
    # --------------------------------------------------

    st.subheader("1. Configuration des seuils")

    st.info(
        "Les seuils doivent être définis selon les spécifications "
        "du constructeur et les conditions réelles de fonctionnement."
    )

    with st.expander("Modifier les seuils de surveillance"):

        col1, col2, col3 = st.columns(3)

        with col1:

            seuil_temperature = st.number_input(
                "Température maximale (°C)",
                min_value=0.0,
                value=80.0,
                step=1.0
            )

        with col2:

            seuil_vibration = st.number_input(
                "Vibration maximale (mm/s)",
                min_value=0.0,
                value=7.1,
                step=0.1
            )

        with col3:

            seuil_bruit = st.number_input(
                "Bruit maximal (dB)",
                min_value=0.0,
                value=85.0,
                step=1.0
            )

    seuils = {
        "temperature": seuil_temperature,
        "vibration": seuil_vibration,
        "bruit": seuil_bruit
    }

    st.divider()

    # --------------------------------------------------
    # ENREGISTREMENT
    # --------------------------------------------------

    st.subheader("2. Enregistrer une mesure")

    with st.form("form_mesure_conditionnelle"):

        equipement = st.selectbox(
            "Équipement",
            equipements
        )

        date_mesure = st.date_input(
            "Date de mesure",
            value=date.today()
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            temperature = st.number_input(
                "Température (°C)",
                min_value=0.0,
                value=30.0,
                step=0.5
            )

        with col2:

            vibration = st.number_input(
                "Vibration (mm/s)",
                min_value=0.0,
                value=1.0,
                step=0.1
            )

        with col3:

            bruit = st.number_input(
                "Bruit (dB)",
                min_value=0.0,
                value=50.0,
                step=1.0
            )

        enregistrer = st.form_submit_button(
            "Enregistrer la mesure"
        )

        if enregistrer:

            nouvelle_mesure = pd.DataFrame([{
                "date": date_mesure,
                "equipement": equipement,
                "temperature": temperature,
                "vibration": vibration,
                "bruit": bruit
            }])

            df = pd.concat(
                [df, nouvelle_mesure],
                ignore_index=True
            )

            sauvegarder_mesures(df)

            st.success("Mesure enregistrée.")

            st.rerun()

    st.divider()

    # --------------------------------------------------
    # ANALYSE
    # --------------------------------------------------

    st.subheader("3. Analyse des équipements")

    if df.empty:

        st.info(
            "Aucune mesure enregistrée. Ajoute une première mesure."
        )

        return

    dernieres_mesures = (
        df.sort_values("date")
        .groupby("equipement")
        .tail(1)
        .copy()
    )

    resultats = []

    for _, ligne in dernieres_mesures.iterrows():

        niveau, alertes = analyser_mesures(
            ligne,
            seuils
        )

        resultats.append({
            "Équipement": ligne["equipement"],
            "Date": ligne["date"].date(),
            "Température (°C)": ligne["temperature"],
            "Vibration (mm/s)": ligne["vibration"],
            "Bruit (dB)": ligne["bruit"],
            "État": niveau,
            "Anomalies": " ; ".join(alertes) if alertes else "Aucune"
        })

    analyse = pd.DataFrame(resultats)

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Équipements surveillés",
        len(analyse)
    )

    col2.metric(
        "Alertes élevées",
        int((analyse["État"] == "ÉLEVÉ").sum())
    )

    col3.metric(
        "À surveiller",
        int((analyse["État"] == "À SURVEILLER").sum())
    )

    st.dataframe(
        analyse,
        use_container_width=True,
        hide_index=True
    )

    # --------------------------------------------------
    # DÉTAIL DES ALERTES
    # --------------------------------------------------

    st.subheader("4. Alertes et recommandations")

    for _, ligne in analyse.iterrows():

        if ligne["État"] == "ÉLEVÉ":

            st.error(
                f"{ligne['Équipement']} : {ligne['Anomalies']}. "
                "Une inspection technique est recommandée."
            )

        elif ligne["État"] == "À SURVEILLER":

            st.warning(
                f"{ligne['Équipement']} : {ligne['Anomalies']}. "
                "Contrôler le paramètre concerné."
            )

        else:

            st.success(
                f"{ligne['Équipement']} : paramètres dans les seuils définis."
            )

    st.divider()

    # --------------------------------------------------
    # HISTORIQUE ET GRAPHIQUES
    # --------------------------------------------------

    st.subheader("5. Évolution des paramètres")

    choix = st.selectbox(
        "Choisir un équipement",
        equipements,
        key="historique_conditionnel"
    )

    historique = df[
        df["equipement"] == choix
    ].sort_values("date")

    if not historique.empty:

        st.line_chart(
            historique.set_index("date")[
                ["temperature"]
            ],
            y_label="Température (°C)"
        )

        st.line_chart(
            historique.set_index("date")[
                ["vibration"]
            ],
            y_label="Vibration (mm/s)"
        )

        st.line_chart(
            historique.set_index("date")[
                ["bruit"]
            ],
            y_label="Bruit (dB)"
        )

        st.subheader("Historique des mesures")

        st.dataframe(
            historique,
            use_container_width=True,
            hide_index=True
        )

    # --------------------------------------------------
    # EXPORT
    # --------------------------------------------------

    st.download_button(
        "Télécharger les mesures CSV",
        data=df.to_csv(index=False).encode("utf-8-sig"),
        file_name="mesures_conditionnelles.csv",
        mime="text/csv"
    )
