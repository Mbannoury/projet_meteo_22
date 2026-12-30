"""
Vues modulaires des 5 onglets Streamlit — Projet #22 ENSET Mohammedia.

Chaque fonction `afficher_onglet_*` s'occupe uniquement de la présentation et
délègue tous les calculs à `services.py` et aux modules métier.
"""

import streamlit as st

from alerts import formater_seuils
from config import (
    FICHIER_DEMO_CSV,
    LABEL_MOYENNE_MOBILE,
    LABEL_PERSISTANCE,
    LABEL_PREVISION_API,
    UNITES_CIBLES,
    nettoyer_nom_fichier,
)
from forecasting import filtrer_par_periode
from services import (
    TABLEAU_TESTS_FORMEL,
    categoriser_rejets,
    filtrer_alertes,
    filtrer_rejets,
    formater_valeur,
    verifier_concordance_manuelle,
)
from ui.charts import (
    ALTAIR_DISPONIBLE,
    creer_graphique_comparaison_mae_altair,
    creer_graphique_comparaison_temp_altair,
    creer_graphique_erreurs_altair,
    creer_graphique_humidite_altair,
    creer_graphique_mae_altair,
    creer_graphique_precip_altair,
    creer_graphique_rejets_altair,
    creer_graphique_temperatures_altair,
    creer_graphique_vent_altair,
)
from ui.components import (
    construire_html_alerte,
    construire_html_gagnant,
    construire_html_kpis,
    construire_html_pipeline,
    construire_html_previsions_lendemain,
    construire_html_profil_climatique,
    construire_html_section,
)
from validation import normaliser_unite, valider_date_iso


def afficher_onglet_tableau_de_bord(etat, analyse, seuils):
    """Onglet 1 : KPI, profil climatique, prévisions J+1, courbes et MAE 7j."""
    ville = analyse["ville"]
    evaluation = analyse["evaluation"]
    stats = analyse["statistiques"]
    res = etat["resume"]

    cartes_kpi = [
        {
            "label": "Qualité d'import",
            "valeur": f"{res['total_valides']} / {res['total_lues']}",
            "sous_texte": f"Lignes valides ({etat['format_source']})",
            "couleur": "#1f4e79",
        },
        {
            "label": "Lignes rejetées",
            "valeur": str(res["total_rejetees"]),
            "sous_texte": f"Dont {res['total_doublons']} doublon(s) journalisé(s)",
            "couleur": "#dc2626" if res["total_rejetees"] > 0 else "#059669",
        },
        {
            "label": "Valeurs manquantes",
            "valeur": str(len(analyse["manquants"])),
            "sous_texte": f"{ville} — conservées à None (jamais 0)",
            "couleur": "#d97706" if analyse["manquants"] else "#059669",
        },
        {
            "label": "Alertes actives",
            "valeur": str(len(analyse["toutes_alertes"])),
            "sous_texte": (
                f"{analyse['nb_alertes_elevees']} élevée(s) • "
                f"{analyse['nb_alertes_moderees']} modérée(s)"
            ),
            "couleur": (
                "#dc2626"
                if analyse["nb_alertes_elevees"] > 0
                else ("#d97706" if analyse["toutes_alertes"] else "#059669")
            ),
        },
    ]
    st.markdown(construire_html_kpis(cartes_kpi), unsafe_allow_html=True)

    if evaluation["statut"] != "OK":
        st.warning(evaluation["message"])
        return

    # Profil climatique synthétique (calculé par services.py)
    st.markdown(
        construire_html_section(
            f"Profil climatique — {ville}",
            f"Période du {stats['date_debut']} au {stats['date_fin']} ({stats['nb_jours']} jours valides)",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(construire_html_profil_climatique(stats), unsafe_allow_html=True)

    # Prévisions pour le lendemain avec delta vs dernière observation
    prev = evaluation["prevision_lendemain"]
    st.markdown(
        construire_html_section(
            f"Prévisions pour la journée suivante ({prev['date_cible']})",
            f"Dernière donnée utilisée : {evaluation['derniere_date']} • "
            "Distinction explicite entre calculs locaux et service météo externe (API)",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(
        construire_html_previsions_lendemain(
            prev,
            analyse["alertes_prev"],
            derniere_temp=stats.get("derniere_temp"),
            derniere_date=evaluation.get("derniere_date"),
        ),
        unsafe_allow_html=True,
    )

    # Série temporelle interactive avec raccourcis de période
    st.markdown(
        construire_html_section(
            f"Évolution des températures — {ville}",
            "Survolez les courbes pour lire les valeurs exactes. Les coupures signalent des valeurs manquantes (jamais remplacées par 0).",
        ),
        unsafe_allow_html=True,
    )
    serie_complete = evaluation.get("serie_complete", [])
    dates_dispo = [item["date"] for item in serie_complete]
    serie_affichee = serie_complete
    nom_slug = nettoyer_nom_fichier(ville)

    if len(dates_dispo) >= 2:
        preset = st.radio(
            "Période affichée :",
            ["Toute la période", "14 derniers jours", "7 derniers jours", "Personnalisée"],
            horizontal=True,
            key=f"preset_periode_{nom_slug}",
        )
        if preset == "14 derniers jours":
            serie_affichee = serie_complete[-14:]
        elif preset == "7 derniers jours":
            serie_affichee = serie_complete[-7:]
        elif preset == "Personnalisée":
            c_d1, c_d2, c_info = st.columns([1.2, 1.2, 2.0])
            with c_d1:
                date_debut = st.selectbox(
                    "Date de début", dates_dispo, index=0, key=f"d_debut_{nom_slug}"
                )
            with c_d2:
                date_fin = st.selectbox(
                    "Date de fin",
                    dates_dispo,
                    index=len(dates_dispo) - 1,
                    key=f"d_fin_{nom_slug}",
                )
            serie_affichee = filtrer_par_periode(serie_complete, date_debut, date_fin)
            with c_info:
                st.markdown("<div style='height: 1.65rem;'></div>", unsafe_allow_html=True)
                st.caption(f"{len(serie_affichee)} journée(s) sélectionnée(s) sur {len(serie_complete)}.")

    if not serie_affichee:
        st.info("Aucune observation dans la plage de dates sélectionnée (date de début > date de fin).")
    elif ALTAIR_DISPONIBLE:
        chart_temp = creer_graphique_temperatures_altair(serie_affichee, seuils)
        if chart_temp is not None:
            st.altair_chart(chart_temp, width="stretch")
    else:
        st.info("Installez Altair ou ouvrez l'onglet « Graphiques & Exports » pour afficher les courbes PNG.")

    if serie_affichee and ALTAIR_DISPONIBLE:
        with st.expander("Voir les indicateurs complémentaires (Vent, Précipitations, Humidité)", expanded=False):
            col_v, col_p = st.columns(2)
            with col_v:
                st.markdown("**Vitesse du vent (km/h)**")
                chart_v = creer_graphique_vent_altair(serie_affichee, seuils)
                if chart_v is not None:
                    st.altair_chart(chart_v, width="stretch")
                else:
                    st.caption("Aucune donnée de vent disponible.")
            with col_p:
                st.markdown("**Précipitations (mm)**")
                chart_p = creer_graphique_precip_altair(serie_affichee, seuils)
                if chart_p is not None:
                    st.altair_chart(chart_p, width="stretch")
                else:
                    st.caption("Aucune donnée de précipitation disponible.")
            chart_h = creer_graphique_humidite_altair(serie_affichee)
            if chart_h is not None:
                st.markdown("**Humidité relative (%)**")
                st.altair_chart(chart_h, width="stretch")

    # Évaluation anti-fuite temporelle sur 7 jours
    st.markdown(
        construire_html_section(
            f"Évaluation anti-fuite temporelle ({evaluation['nb_jours_evalues']} derniers jours)",
            "Pour prévoir chaque jour t, seules les observations strictement antérieures (date < t) sont transmises aux algorithmes.",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(construire_html_gagnant(evaluation), unsafe_allow_html=True)

    mae_p = evaluation["mae_persistance"]
    mae_m = evaluation["mae_moyenne_mobile"]
    mae_api = evaluation["mae_api"]
    m1, m2, m3 = st.columns(3)
    m1.metric(
        f"MAE — {LABEL_PERSISTANCE}",
        formater_valeur(mae_p.get("mae"), " °C"),
        f"n = {mae_p.get('n', 0)} jour(s) valide(s)",
    )
    m2.metric(
        f"MAE — {LABEL_MOYENNE_MOBILE}",
        formater_valeur(mae_m.get("mae"), " °C"),
        f"n = {mae_m.get('n', 0)} jour(s) valide(s)",
    )
    if evaluation.get("source_api_presente"):
        m3.metric(
            f"MAE — {LABEL_PREVISION_API}",
            formater_valeur(mae_api.get("mae"), " °C"),
            f"n = {mae_api.get('n', 0)} jour(s) valide(s)",
        )
    else:
        m3.metric(f"MAE — {LABEL_PREVISION_API}", "N/D", "Mode hors-ligne")

    if ALTAIR_DISPONIBLE:
        col_err, col_mae = st.columns([2.1, 1.0])
        with col_err:
            chart_err = creer_graphique_erreurs_altair(evaluation["lignes_evaluation"])
            if chart_err is not None:
                st.caption("Erreurs absolues journalières |y − ŷ| (°C)")
                st.altair_chart(chart_err, width="stretch")
        with col_mae:
            chart_mae = creer_graphique_mae_altair(evaluation)
            if chart_mae is not None:
                st.caption("Comparaison des MAE (°C)")
                st.altair_chart(chart_mae, width="stretch")

    tableau = [
        {
            "Date": row["date"],
            "Observé (°C)": formater_valeur(row["observe_c"]),
            "Persistance (°C)": formater_valeur(row["persistance_c"]),
            "Moy. mobile 3j (°C)": formater_valeur(row["moyenne_mobile_c"]),
            "API externe (°C)": formater_valeur(row["prevision_api_c"]),
            "|Err. Persist.| (°C)": formater_valeur(row["ae_persistance"]),
            "|Err. MM 3j| (°C)": formater_valeur(row["ae_moyenne_mobile"]),
            "Jours valides MM3": f"{row['mm_n_valides']} / 3",
        }
        for row in evaluation["lignes_evaluation"]
    ]
    st.dataframe(tableau, width="stretch", hide_index=True)


def afficher_onglet_comparaison(synthese):
    """Onglet 2 : comparaison transversale de toutes les villes du fichier (mise en cache)."""
    st.markdown(
        construire_html_section(
            "Comparaison multi-villes",
            "Vue transversale des performances locales, plages climatiques, complétude, valeurs manquantes et alertes selon les seuils actifs.",
        ),
        unsafe_allow_html=True,
    )

    if not synthese:
        st.info("Aucune ville disponible pour la comparaison.")
        return

    tableau_comp = [
        {
            "Ville": s["ville"],
            "Jours": s["nb_jours"],
            "Min (°C)": formater_valeur(s["temp_min"]),
            "Moy. (°C)": formater_valeur(s["temp_moy"]),
            "Max (°C)": formater_valeur(s["temp_max"]),
            "Amplitude (°C)": formater_valeur(s["amplitude_temp"]),
            "Vent max (km/h)": formater_valeur(s["vent_max"]),
            "Pluie tot. (mm)": formater_valeur(s["pluie_totale"]),
            "Complétude": f"{s['taux_completude_pct']:.1f} %",
            "Alertes": s["nb_alertes"],
            "MAE Persist. (°C)": formater_valeur(s["mae_persistance"], decimales=4),
            "MAE MM 3j (°C)": formater_valeur(s["mae_mm3"], decimales=4),
            "MAE API (°C)": formater_valeur(s["mae_api"], decimales=4),
            "Meilleure locale": s["meilleure_methode"],
            "J+1 Persist.": formater_valeur(s["prev_persist"], " °C"),
            "J+1 MM 3j": formater_valeur(s["prev_mm3"], " °C"),
        }
        for s in synthese
    ]
    st.dataframe(tableau_comp, width="stretch", hide_index=True)

    if ALTAIR_DISPONIBLE:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Comparaison des MAE sur 7 jours (°C)**")
            c_mae = creer_graphique_comparaison_mae_altair(synthese)
            if c_mae is not None:
                st.altair_chart(c_mae, width="stretch")
            else:
                st.caption("Données insuffisantes pour tracer la comparaison MAE.")
        with col2:
            st.markdown("**Plage des températures (Min / Moyenne / Max)**")
            c_temp = creer_graphique_comparaison_temp_altair(synthese)
            if c_temp is not None:
                st.altair_chart(c_temp, width="stretch")
            else:
                st.caption("Données insuffisantes pour tracer les plages de température.")

    st.markdown(
        '<div class="info-banner">'
        "<strong>Lecture scientifique :</strong> une <em>moyenne mobile 3j</em> lisse les oscillations "
        "et surpasse généralement la persistance sur les séries modérées ou oscillantes (ex. Mohammedia). "
        "En revanche, face à une hausse ou une baisse continue, la <em>persistance</em> réagit plus vite "
        "car la moyenne mobile accuse un léger retard de phase."
        "</div>",
        unsafe_allow_html=True,
    )


def afficher_onglet_graphiques_et_exports(etat, analyse, pack_exports, zip_toutes_villes_fn):
    """Onglet 3 : 3 graphiques Matplotlib PNG, aperçus et téléchargements (mis en cache)."""
    ville = analyse["ville"]
    nom_slug = nettoyer_nom_fichier(ville)

    st.markdown(
        construire_html_section(
            f"Graphiques officiels Matplotlib (PNG) — {ville}",
            "Rendus haute résolution (150 DPI) avec titres, axes, légendes et unités normalisées, prêts pour le rapport et la soutenance.",
        ),
        unsafe_allow_html=True,
    )

    if not pack_exports or not pack_exports.get("ok"):
        st.info("Aucun graphique ni bulletin exploitable sans historique valide.")
        return

    if pack_exports.get("matplotlib_ok"):
        for item in pack_exports["pngs"]:
            st.markdown(f"**{item['titre']}**")
            st.image(item["bytes"], width="stretch")
            st.download_button(
                label=f"⬇️ Télécharger {item['nom']}",
                data=item["bytes"],
                file_name=item["nom"],
                mime="image/png",
                key=f"dl_png_{item['cle']}_{nom_slug}",
            )
            st.markdown("---")
    else:
        st.warning(
            "La bibliothèque **matplotlib** n'est pas installée dans cet environnement Python. "
            "Exécutez `python -m pip install -r requirements.txt` puis relancez Streamlit."
        )

    apercus = pack_exports["apercus"]
    fichiers = pack_exports["fichiers"]
    csv_normalise = pack_exports["csv_normalise"]

    st.markdown(
        construire_html_section(
            f"Bulletins & Exportation complète — {ville}",
            "Prévisualisez les livrables générés localement ou téléchargez l'ensemble en une seule archive ZIP.",
        ),
        unsafe_allow_html=True,
    )

    sub_md, sub_txt, sub_email, sub_json = st.tabs(
        ["Bulletin Markdown", "Bulletin Texte", "Brouillon e-mail", "Données JSON"]
    )
    with sub_md:
        st.markdown(apercus["md"])
    with sub_txt:
        st.code(apercus["txt"], language="text")
    with sub_email:
        st.code(apercus["email"], language="text")
    with sub_json:
        st.code(apercus["json"], language="json")

    st.markdown("#### Téléchargement rapide")
    col_z1, col_z2 = st.columns(2)
    with col_z1:
        st.download_button(
            label=f"📦 Tout télécharger — {ville} (.zip)",
            data=pack_exports["zip"],
            file_name=f"exports_{nom_slug}.zip",
            mime="application/zip",
            type="primary",
            key=f"dl_zip_{nom_slug}",
            width="stretch",
        )
    with col_z2:
        toutes_villes = etat["resume"]["villes"]
        if len(toutes_villes) <= 1:
            st.caption("Chargez un fichier multi-villes pour exporter un pack global.")
        else:
            st.download_button(
                label=f"🗂️ Pack complet ({len(toutes_villes)} villes) (.zip)",
                data=zip_toutes_villes_fn(),
                file_name="exports_projet_meteo_22.zip",
                mime="application/zip",
                key="dl_zip_all",
                width="stretch",
            )

    st.markdown("#### Fichiers individuels")
    col_a, col_b, col_c = st.columns(3)
    boutons = [
        (col_a, "txt", "Bulletin TXT", "text/plain"),
        (col_b, "md", "Bulletin Markdown", "text/markdown"),
        (col_c, "csv", "Bulletin CSV (éval. 7j)", "text/csv"),
        (col_a, "json", "Bulletin JSON", "application/json"),
        (col_b, "email", "Brouillon e-mail (.txt)", "text/plain"),
        (col_c, "journal_rejets_csv", "Journal des rejets (.csv)", "text/csv"),
        (col_a, "journal_rejets_txt", "Journal des rejets (.txt)", "text/plain"),
    ]
    for colonne, cle, libelle, mime in boutons:
        info = fichiers[cle]
        colonne.download_button(
            label=f"⬇️ {libelle}",
            data=info["bytes"],
            file_name=info["nom"],
            mime=mime,
            key=f"dl_{cle}_{nom_slug}",
            width="stretch",
        )
    col_b.download_button(
        label="⬇️ Données normalisées (.csv)",
        data=csv_normalise,
        file_name=f"donnees_normalisees_{nom_slug}.csv",
        mime="text/csv",
        key=f"dl_norm_{nom_slug}",
        width="stretch",
    )


def afficher_onglet_alertes_et_qualite(etat, analyse, seuils):
    """Onglet 4 : centre d'alertes, valeurs manquantes, rejets et conversions."""
    ville = analyse["ville"]
    nom_slug = nettoyer_nom_fichier(ville)
    toutes = analyse["toutes_alertes"]

    st.markdown(
        construire_html_section(
            f"Centre d'alertes météorologiques — {ville} ({len(toutes)})",
            f"Seuils actifs : {formater_seuils(seuils)}",
        ),
        unsafe_allow_html=True,
    )

    if toutes:
        filtre = st.radio(
            "Filtrer les alertes :",
            ["Toutes", "ÉLEVÉE uniquement", "MODÉRÉE uniquement", "Observations", "Prévisions J+1"],
            horizontal=True,
            key=f"filtre_al_{nom_slug}",
        )
        affichables = filtrer_alertes(analyse["alertes_obs"], analyse["alertes_prev"], filtre)
        if affichables:
            st.caption(f"{len(affichables)} alerte(s) affichée(s) sur {len(toutes)}.")
            for al in affichables:
                st.markdown(construire_html_alerte(al), unsafe_allow_html=True)
        else:
            st.info("Aucune alerte ne correspond à ce filtre.")
    else:
        st.success("Aucune alerte déclenchée selon les seuils configurés.")

    # Valeurs manquantes
    st.markdown(
        construire_html_section(
            f"Valeurs manquantes pour {ville}",
            "Conservées explicitement à None : jamais remplacées par 0 dans les moyennes ni les graphiques.",
        ),
        unsafe_allow_html=True,
    )
    if analyse["manquants"]:
        st.dataframe(analyse["manquants"], width="stretch", hide_index=True)
    else:
        st.success(f"Aucune valeur manquante pour {ville}.")

    # Journal global des rejets avec filtre par catégorie ET mot-clé
    rejets = etat["rejets"]
    st.markdown(
        construire_html_section(
            f"Journal global des lignes rejetées ({len(rejets)})",
            "Toute anomalie (unité inconnue, date impossible, doublon, valeur hors bornes) est explicitement rejetée et tracée.",
        ),
        unsafe_allow_html=True,
    )
    if rejets:
        if ALTAIR_DISPONIBLE:
            chart_rejets = creer_graphique_rejets_altair(rejets)
            if chart_rejets is not None:
                st.altair_chart(chart_rejets, width="stretch")

        categories = ["Toutes"] + list(categoriser_rejets(rejets).keys())
        col_r1, col_r2 = st.columns([1.2, 2.0])
        cat_choisie = col_r1.selectbox(
            "Catégorie de rejet", categories, key="filtre_rejets_cat"
        )
        recherche = col_r2.text_input(
            "Rechercher un mot-clé (motif ou donnée brute)",
            placeholder="Ex. : doublon, degX, 2026-02-30, bornes...",
            key="filtre_rejets_txt",
        )
        rejets_filtres = filtrer_rejets(rejets, mot_cle=recherche, categorie=cat_choisie)
        st.caption(f"{len(rejets_filtres)} rejet(s) affiché(s) sur {len(rejets)}.")
        st.dataframe(
            [
                {
                    "Ligne": r["numero_ligne"],
                    "Catégorie": r["categorie"],
                    "Motif de rejet": r["motif"],
                    "Données brutes": str(r["ligne_brute"]),
                }
                for r in rejets_filtres
            ],
            width="stretch",
            hide_index=True,
        )
    else:
        st.success("Aucune ligne rejetée lors de la validation du fichier.")

    # Traçabilité des conversions d'unités (calculée par services.py)
    conversions = analyse["conversions"]
    st.markdown(
        construire_html_section(
            f"Audit des conversions d'unités — {ville}",
            "Lignes ayant nécessité une conversion vers les unités canoniques (°C, km/h, mm, %).",
        ),
        unsafe_allow_html=True,
    )
    if conversions:
        st.dataframe(
            [
                {
                    "Date": c["date"],
                    "Temp. orig. → °C": f"{c['unite_temp_orig']} → {formater_valeur(c['temperature_c'], ' °C')}",
                    "Vent orig. → km/h": f"{c['unite_vent_orig']} → {formater_valeur(c['vent_kmh'], ' km/h')}",
                    "Pluie orig. → mm": f"{c['unite_precip_orig']} → {formater_valeur(c['precipitation_mm'], ' mm')}",
                    "Humidité": formater_valeur(c["humidite_pct"], " %"),
                }
                for c in conversions
            ],
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("Toutes les mesures valides de cette ville étaient déjà dans les unités canoniques.")


def afficher_onglet_methodologie(verif_manuelle=None):
    """Onglet 5 : architecture, formules, banc de test, vérification manuelle et 12 tests."""
    st.markdown(
        construire_html_section(
            "Architecture modulaire en 6 couches",
            "Aucune boîte noire : toute la chaîne métier est développée en Python standard et partagée à l'identique par le CLI (main.py) et le web (app.py).",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(construire_html_pipeline(), unsafe_allow_html=True)

    st.markdown(
        construire_html_section(
            "Formules mathématiques et règles de qualité",
            "Implémentées dans validation.py et forecasting.py",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="formula-grid">'
        '<div class="formula-card">'
        '<div class="formula-card-title">1. Normalisation explicite des unités</div>'
        '<span class="formula-code">Temp : °F → (T - 32) × 5 / 9 | K → T - 273.15 (K ≥ 0)</span>'
        '<span class="formula-code">Vent : m/s → V × 3.6 | mph → V × 1.60934</span>'
        '<span class="formula-code">Pluie : cm → P × 10 | in → P × 25.4 | Humidité : % ∈ [0, 100]</span>'
        "<p>Toute unité inconnue ou absente entraîne un <strong>rejet explicite</strong> journalisé.</p>"
        "</div>"
        '<div class="formula-card">'
        '<div class="formula-card-title">2. Prévisions locales &amp; anti-fuite (date &lt; t)</div>'
        '<span class="formula-code">Persistance : ŷ_t = y_(t-1) (dernière obs. valide &lt; t)</span>'
        '<span class="formula-code">MM 3j : ŷ_t = (1 / n_valides) × Σ y_k (k ∈ {t-1, t-2, t-3})</span>'
        '<span class="formula-code">AE_t = |y_t - ŷ_t|  |  MAE = (Σ AE_t) / n  (garde si n = 0)</span>'
        "<p>Aucune valeur manquante n'est remplacée par 0 ; aucune donnée de date ≥ t n'est transmise.</p>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        construire_html_section(
            "Distinction stricte : Estimation locale vs Service météo externe (API)",
        ),
        unsafe_allow_html=True,
    )
    st.dataframe(
        [
            {
                "Critère": "Origine",
                "Estimation locale (Persistance / MM 3j)": "Calculs Python déterministes sur l'historique local",
                "Prévision externe (API Open-Meteo)": "Modèles physiques atmosphériques internationaux",
            },
            {
                "Critère": "Réseau requis",
                "Estimation locale (Persistance / MM 3j)": "Non (100 % hors-ligne)",
                "Prévision externe (API Open-Meteo)": "Oui (repli hors-ligne automatique)",
            },
            {
                "Critère": "Données utilisées",
                "Estimation locale (Persistance / MM 3j)": "Série univariée passée (date < t)",
                "Prévision externe (API Open-Meteo)": "Pression, vents en altitude, satellites, radars",
            },
            {
                "Critère": "Précision observée (démo)",
                "Estimation locale (Persistance / MM 3j)": "MAE ~ 1.02 à 2.33 °C (socle pédagogique)",
                "Prévision externe (API Open-Meteo)": "MAE ~ 0.27 à 0.44 °C (référence externe)",
            },
        ],
        width="stretch",
        hide_index=True,
    )

    # Banc de test interactif en direct
    st.markdown(
        construire_html_section(
            "Banc de test interactif : Validation de date et conversion d'unité",
            "Appelle directement les fonctions valider_date_iso() et normaliser_unite() de validation.py.",
        ),
        unsafe_allow_html=True,
    )
    tc1, tc2 = st.columns(2)
    with tc1:
        st.markdown("**Tester une conversion d'unité**")
        u_col1, u_col2, u_col3 = st.columns(3)
        grandeur = u_col1.selectbox("Grandeur", ["temperature", "vent", "precipitation", "humidite"])
        val_txt = u_col2.text_input("Valeur", value="77")
        unite_txt = u_col3.text_input("Unité", value="°F")
        ok_u, val_conv, err_u = normaliser_unite(val_txt, unite_txt, grandeur)
        if ok_u:
            st.success(f"Valide → **{formater_valeur(val_conv, ' ' + UNITES_CIBLES[grandeur])}**")
        else:
            st.error(f"Rejeté : {err_u}")

    with tc2:
        st.markdown("**Tester une date ISO (AAAA-MM-JJ)**")
        date_txt = st.text_input("Date à contrôler", value="2026-02-30")
        ok_d, res_d = valider_date_iso(date_txt)
        if ok_d:
            st.success(f"Date valide → **{res_d}**")
        else:
            st.error(f"Rejetée : {res_d}")

    # Vérification manuelle dynamique calculée par services.py
    st.markdown(
        construire_html_section(
            "Vérification manuelle pas à pas — Mohammedia (7 derniers jours)",
            "Comparaison en direct entre le calcul réalisé à la main (tests/verification_manuelle.md) et la sortie Python.",
        ),
        unsafe_allow_html=True,
    )
    verif = verif_manuelle if verif_manuelle is not None else verifier_concordance_manuelle(FICHIER_DEMO_CSV)
    if verif["ok"]:
        st.dataframe(
            [
                {
                    "Date": item["date"],
                    "Obs. (°C)": f"{item['observe']:.2f}",
                    "Persist. Manuel / Python": f"{item['persist_manuel']:.2f} / {formater_valeur(item['persist_python'])}",
                    "MM 3j Manuel / Python": f"{item['mm_manuel']:.2f} / {formater_valeur(item['mm_python'])}",
                    "|Err. P| Manuel / Python": f"{item['aep_manuel']:.2f} / {formater_valeur(item['aep_python'])}",
                    "|Err. MM| Manuel / Python": f"{item['aemm_manuel']:.2f} / {formater_valeur(item['aemm_python'])}",
                    "Concordance": "✅ Exacte" if item["exact"] else f"⚠️ Écart {item['ecart']:.4f}",
                }
                for item in verif["lignes"]
            ],
            width="stretch",
            hide_index=True,
        )
        st.success(
            f"**MAE Mohammedia (n = 7) :** Persistance = `{verif['mae_persistance']:.4f} °C` "
            f"(manuel : `11/7 = 1.5714`) | Moy. mobile 3j = `{verif['mae_mm3']:.4f} °C` "
            f"(manuel : `9.34/7 = 1.3343`) — écart max : `{verif['ecart_max']:.4f} °C`."
        )

    st.markdown(
        construire_html_section(
            "Suite de tests automatisés",
            "Commande : pytest -v tests/test_meteo.py (cas normaux, limites et erreurs)",
        ),
        unsafe_allow_html=True,
    )
    st.dataframe(
        [
            {"ID": i, "Type": t, "Scénario testé": s, "Attendu": a, "Statut": f"✅ {st_val}"}
            for i, t, s, a, st_val in TABLEAU_TESTS_FORMEL
        ],
        width="stretch",
        hide_index=True,
    )

    with st.expander("Limites connues et pistes d'amélioration", expanded=False):
        st.markdown(
            """
            1. **Modèles univariés simples :** la persistance et la moyenne mobile 3j ignorent le vent, la pression et l'humidité.
            2. **Retard de phase de la moyenne mobile :** léger décalage lors de tendances continues (hausse ou baisse).
            3. **Échantillon d'évaluation court (7 jours) :** pertinent pédagogiquement mais insuffisant pour une conclusion saisonnière.
            4. **Absence d'intervalle de confiance :** estimation ponctuelle uniquement.
            5. **Brouillon d'e-mail local (sans SMTP) :** garantit le fonctionnement 100 % hors-ligne sans mot de passe exposé.

            **Pistes futures :** lissage exponentiel simple en Python standard, évaluation glissante sur 30 jours, export PDF direct et archivage Open-Meteo.
            """
        )
