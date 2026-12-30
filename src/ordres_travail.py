
import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import date

# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
FICHIER_OT = BASE_DIR / "data" / "ordres_travail.csv"
FICHIER_EQUIPEMENTS = BASE_DIR / "data" / "equipement.csv"

COLONNES = [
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


# ==================================================
# INITIALISATION ET GESTION DES FICHIERS
# ==================================================

def initialiser_fichier():
    FICHIER_OT.parent.mkdir(parents=True, exist_ok=True)

    if not FICHIER_OT.exists():
        pd.DataFrame(columns=COLONNES).to_csv(
            FICHIER_OT,
            index=False,
            encoding="utf-8-sig"
        )


def charger_ordres():
    initialiser_fichier()

    try:
        df = pd.read_csv(FICHIER_OT, encoding="utf-8-sig")
    except pd.errors.EmptyDataError:
        df = pd.DataFrame(columns=COLONNES)

    for colonne in COLONNES:
        if colonne not in df.columns:
            df[colonne] = ""

    return df[COLONNES].fillna("")


def sauvegarder_ordres(df):
    df[COLONNES].to_csv(
        FICHIER_OT,
        index=False,
        encoding="utf-8-sig"
    )


def charger_noms_equipements():
    if not FICHIER_EQUIPEMENTS.exists():
        return []

    try:
        df = pd.read_csv(FICHIER_EQUIPEMENTS, encoding="utf-8-sig")

        if "nom_equipement" in df.columns:
            return (
                df["nom_equipement"]
                .dropna()
                .astype(str)
                .unique()
                .tolist()
            )

    except Exception:
        return []

    return []


def generer_numero_ot(df):
    annee = date.today().year
    prefixe = f"OT-{annee}-"

    numeros = []

    for numero in df["numero_ot"].astype(str):
        if numero.startswith(prefixe):
            try:
                numeros.append(
                    int(numero.replace(prefixe, ""))
                )
            except ValueError:
                pass

    prochain = max(numeros, default=0) + 1

    return f"{prefixe}{prochain:04d}"


# ==================================================
# ANALYSE DES DELAIS
# ==================================================

def analyser_delai(ligne):
    statut = str(ligne["statut"])
    date_prevue = pd.to_datetime(
        ligne["date_prevue"],
        errors="coerce"
    )

    date_realisation = pd.to_datetime(
        ligne["date_realisation"],
        errors="coerce"
    )

    aujourd_hui = pd.Timestamp(date.today())

    if pd.isna(date_prevue):
        return "Date non renseignée", 0

    if statut == "Terminé":

        if pd.isna(date_realisation):
            return "Date de réalisation manquante", 0

        retard = max(
            0,
            (date_realisation.normalize() - date_prevue.normalize()).days
        )

        if retard > 0:
            return "Terminé en retard", retard

        return "Terminé dans les délais", 0

    if aujourd_hui.normalize() > date_prevue.normalize():
        retard = (
            aujourd_hui.normalize() - date_prevue.normalize()
        ).days

        return "En retard", retard

    return "Dans les délais", 0


def ajouter_analyse_delais(df):
    resultats = df.apply(
        analyser_delai,
        axis=1,
        result_type="expand"
    )

    df["suivi_delai"] = resultats[0]
    df["jours_retard"] = resultats[1]

    return df


# ==================================================
# AFFICHAGE DU MODULE
# ==================================================

def afficher_ordres_travail():

    st.title("📋 Gestion des ordres de travail")

    st.write(
        "Création, planification et suivi des interventions de maintenance."
    )

    df = charger_ordres()
    equipements = charger_noms_equipements()

    df_analyse = ajouter_analyse_delais(df.copy())

    # ==================================================
    # INDICATEURS
    # ==================================================

    st.subheader("Indicateurs de maintenance")

    total = len(df)

    en_attente = (
        df["statut"] == "En attente"
    ).sum()

    en_cours = (
        df["statut"] == "En cours"
    ).sum()

    termines = (
        df["statut"] == "Terminé"
    ).sum()

    en_retard = (
        df_analyse["suivi_delai"] == "En retard"
    ).sum()

    termines_retard = (
        df_analyse["suivi_delai"] == "Terminé en retard"
    ).sum()

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total des OT", total)
    c2.metric("En attente", int(en_attente))
    c3.metric("En cours", int(en_cours))
    c4.metric("Terminés", int(termines))
    c5.metric("OT en retard", int(en_retard))

    if total > 0:
        taux_realisation = termines / total * 100
    else:
        taux_realisation = 0

    st.metric(
        "Taux de réalisation",
        f"{taux_realisation:.1f} %"
    )

    st.divider()

    # ==================================================
    # CREATION D'UN ORDRE DE TRAVAIL
    # ==================================================

    st.subheader("➕ Créer un ordre de travail")

    if not equipements:

        st.warning(
            "Aucun équipement trouvé. Ajoute d'abord un équipement "
            "dans le tableau de bord."
        )

    else:

        with st.form(
            "formulaire_creation_ot",
            clear_on_submit=True
        ):

            col1, col2 = st.columns(2)

            with col1:

                equipement = st.selectbox(
                    "Équipement concerné",
                    equipements
                )

                type_maintenance = st.selectbox(
                    "Type de maintenance",
                    ["Préventive", "Corrective"]
                )

                technicien = st.text_input(
                    "Technicien responsable"
                )

            with col2:

                date_prevue = st.date_input(
                    "Date prévue",
                    value=date.today()
                )

                priorite = st.selectbox(
                    "Priorité",
                    ["Basse", "Moyenne", "Haute"]
                )

                statut = st.selectbox(
                    "Statut initial",
                    ["En attente", "En cours"]
                )

            description = st.text_area(
                "Description des travaux à réaliser"
            )

            enregistrer = st.form_submit_button(
                "Enregistrer l'ordre de travail",
                use_container_width=True
            )

            if enregistrer:

                if not technicien.strip():
                    st.error(
                        "Veuillez renseigner le technicien responsable."
                    )

                elif not description.strip():
                    st.error(
                        "Veuillez décrire les travaux à réaliser."
                    )

                else:

                    numero = generer_numero_ot(df)

                    nouvel_ot = {
                        "numero_ot": numero,
                        "nom_equipement": equipement,
                        "type_maintenance": type_maintenance,
                        "description": description.strip(),
                        "technicien": technicien.strip(),
                        "date_prevue": date_prevue.isoformat(),
                        "priorite": priorite,
                        "statut": statut,
                        "date_realisation": ""
                    }

                    df = pd.concat(
                        [
                            df,
                            pd.DataFrame([nouvel_ot])
                        ],
                        ignore_index=True
                    )

                    sauvegarder_ordres(df)

                    st.success(
                        f"Ordre de travail {numero} enregistré."
                    )

                    st.rerun()

    st.divider()

    # ==================================================
    # LISTE ET SUIVI DES ORDRES
    # ==================================================

    st.subheader("📑 Liste et suivi des ordres de travail")

    if df.empty:

        st.info(
            "Aucun ordre de travail enregistré pour le moment."
        )

    else:

        filtre_statut = st.selectbox(
            "Filtrer par statut",
            [
                "Tous",
                "En attente",
                "En cours",
                "Terminé"
            ],
            key="filtre_statut_ot"
        )

        df_affiche = df_analyse.copy()

        if filtre_statut != "Tous":

            df_affiche = df_affiche[
                df_affiche["statut"] == filtre_statut
            ]

        colonnes_affichage = [
            "numero_ot",
            "nom_equipement",
            "type_maintenance",
            "technicien",
            "date_prevue",
            "date_realisation",
            "priorite",
            "statut",
            "suivi_delai",
            "jours_retard"
        ]

        st.dataframe(
            df_affiche[colonnes_affichage],
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Télécharger les ordres de travail (CSV)",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name="ordres_travail.csv",
            mime="text/csv"
        )

    st.divider()

    # ==================================================
    # MODIFICATION DU STATUT ET DATE DE REALISATION
    # ==================================================

    st.subheader("🔄 Mise à jour d'un ordre de travail")

    if df.empty:

        st.info("Aucun ordre de travail à modifier.")

    else:

        numeros = df["numero_ot"].astype(str).tolist()

        numero_selectionne = st.selectbox(
            "Sélectionner un ordre de travail",
            numeros,
            key="selection_ot_statut"
        )

        index_ligne = df.index[
            df["numero_ot"] == numero_selectionne
        ][0]

        ligne = df.loc[index_ligne]

        st.write(
            f"**Équipement :** {ligne['nom_equipement']}"
        )

        st.write(
            f"**Technicien :** {ligne['technicien']}"
        )

        st.write(
            f"**Travaux :** {ligne['description']}"
        )

        statuts = [
            "En attente",
            "En cours",
            "Terminé"
        ]

        statut_actuel = ligne["statut"]

        if statut_actuel not in statuts:
            statut_actuel = "En attente"

        nouveau_statut = st.selectbox(
            "Nouveau statut",
            statuts,
            index=statuts.index(statut_actuel),
            key="nouveau_statut_ot"
        )

        date_realisation = st.date_input(
            "Date réelle de réalisation",
            value=date.today(),
            key="date_realisation_ot"
        )

        if st.button(
            "Mettre à jour l'ordre de travail",
            key="bouton_update_ot"
        ):

            masque = (
                df["numero_ot"] == numero_selectionne
            )

            df.loc[masque, "statut"] = nouveau_statut

            if nouveau_statut == "Terminé":

                df.loc[
                    masque,
                    "date_realisation"
                ] = date_realisation.isoformat()

            else:

                df.loc[
                    masque,
                    "date_realisation"
                ] = ""

            sauvegarder_ordres(df)

            st.success(
                "Ordre de travail mis à jour."
            )

            st.rerun()

    st.divider()

    # ==================================================
    # ANALYSE DES RETARDS
    # ==================================================

    st.subheader("⏱️ Analyse des délais")

    if df.empty:

        st.info("Aucune donnée disponible pour l'analyse.")

    else:

        df_analyse = ajouter_analyse_delais(df.copy())

        retards = df_analyse[
            df_analyse["suivi_delai"].isin(
                ["En retard", "Terminé en retard"]
            )
        ]

        dans_delais = df_analyse[
            df_analyse["suivi_delai"].isin(
                ["Dans les délais", "Terminé dans les délais"]
            )
        ]

        c1, c2 = st.columns(2)

        c1.metric(
            "OT en retard ou terminés en retard",
            len(retards)
        )

        c2.metric(
            "OT dans les délais",
            len(dans_delais)
        )

        if not retards.empty:

            st.warning(
                "Des ordres de travail présentent un retard."
            )

            st.dataframe(
                retards[
                    [
                        "numero_ot",
                        "nom_equipement",
                        "technicien",
                        "date_prevue",
                        "date_realisation",
                        "suivi_delai",
                        "jours_retard"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

        else:

            st.success(
                "Aucun retard détecté dans les ordres de travail."
            )

    st.divider()

    # ==================================================
    # SUPPRESSION D'UN ORDRE DE TRAVAIL
    # ==================================================

    st.subheader("🗑️ Supprimer un ordre de travail")

    if not df.empty:

        numero_suppression = st.selectbox(
            "Ordre de travail à supprimer",
            df["numero_ot"].astype(str).tolist(),
            key="suppression_ot"
        )

        confirmation = st.checkbox(
            "Je confirme vouloir supprimer cet ordre de travail.",
            key="confirmation_suppression_ot"
        )

        if st.button(
            "Supprimer l'ordre de travail",
            key="bouton_suppression_ot"
        ):

            if confirmation:

                df = df[
                    df["numero_ot"] != numero_suppression
                ]

                sauvegarder_ordres(df)

                st.success(
                    "Ordre de travail supprimé."
                )

                st.rerun()

            else:

                st.warning(
                    "Veuillez confirmer la suppression."
                )
