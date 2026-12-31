"""Rédiger une édition et récupérer les fichiers produits."""

from html import escape

import streamlit as st

from ..config import (
    nettoyer_nom_fichier,
)
from ..lecture import conclusion, jour, resume_prevision, temperature
from ..services import (
    construire_archive_zip_villes,
    exporter_analyse,
)
from .commun import chiffres, telecharger


def editer_bulletin(a):
    s = st.session_state
    ville = a["ville"]
    memoire = s.get("redaction", {})
    prevision = a["evaluation"]["prevision_lendemain"]
    gauche, droite = st.columns([1.1, 1], gap="medium")
    options = {}
    with gauche:
        st.subheader("Personnaliser le bulletin")
        options["titre"] = st.text_input(
            "Titre du bulletin",
            value=memoire.get("titre", "Bulletin météorologique"),
            max_chars=80,
            key="champ_titre",
        )
        options["auteur"] = st.text_input(
            "Signature",
            value=memoire.get("auteur", ""),
            placeholder="Votre nom ou celui de l’équipe",
            max_chars=70,
            key="champ_auteur",
        )
        options["destinataire"] = st.text_input(
            "Destinataire du brouillon (facultatif)",
            value=memoire.get("destinataire", ""),
            placeholder="nom@exemple.ma",
            max_chars=150,
            key="champ_dest",
        )
        options["note"] = st.text_area(
            "Note personnalisée",
            value=memoire.get("note", ""),
            placeholder="Un détail à signaler à la personne qui lira le bulletin ?",
            height=78,
            max_chars=500,
            key="champ_note",
        )
        generer = st.button(
            "Générer les fichiers", type="primary", icon=":material/description:", width="stretch"
        )
    s.redaction = options
    with droite, st.container(key="apercu"):
        titre = options["titre"].strip() or "Bulletin météorologique"
        origine = " · Données fictives" if a["evaluation"]["fictive"] else ""
        st.html(
            f'<span class="mention">Aperçu{origine}</span><div class="titre">{escape(titre)}</div><small>{escape(ville)} · {jour(prevision["date_cible"], True)}</small>'
        )
        chiffres(
            [
                ("Persistance", temperature(prevision["persistance"]["valeur"])),
                ("Moyenne mobile", temperature(prevision["moyenne_mobile"]["valeur"])),
            ]
        )
        st.write(resume_prevision(prevision))
        st.caption(conclusion(a["evaluation"]))
        if options["note"].strip():
            st.html('<div style="white-space:pre-wrap">' + escape(options["note"]) + "</div>")
        if options["auteur"].strip():
            st.html("<strong>" + escape(options["auteur"]) + "</strong>")
    st.caption(
        "Le bulletin reprend l’historique complet, même si vous avez filtré la courbe. Le brouillon reste sur votre ordinateur."
    )
    return options, generer


def rapports(etat, a):
    s = st.session_state
    ville = a["ville"]
    slug = nettoyer_nom_fichier(ville)
    options, generer = editer_bulletin(a)
    identite = (s.version, ville, s.seuils, repr(s.api), options)
    if s.get("cle_pack") != identite:
        s.pop("pack", None)
        s.pop("archive", None)
    if generer and not s.get("pack"):
        with st.spinner("Préparation du bulletin et des graphiques…"):
            try:
                s.pack = exporter_analyse(etat, a, s.seuils, options)
                s.cle_pack = identite
            except ValueError as exc:
                st.error(str(exc))
    if not s.get("pack"):
        if not generer and "cle_pack" in s:
            st.caption(
                "Le contenu a changé. Générez les fichiers pour obtenir la nouvelle édition."
            )
        return
    pack = s.pack
    st.html(f'<div class="titre">Fichiers générés · {escape(ville)}</div>')
    fichiers = pack["fichiers"]

    def bouton(col, cle, titre, mime):
        if cle in fichiers:
            with col:
                telecharger(titre, fichiers[cle]["bytes"], fichiers[cle]["nom"], mime)

    colonnes = st.columns(3)
    bouton(colonnes[0], "pdf", "Bulletin PDF", "application/pdf")
    bouton(colonnes[1], "eml", "Brouillon EML", "message/rfc822")
    with colonnes[2]:
        telecharger("Dossier ZIP", pack["zip"], f"exports_{slug}.zip", "application/zip")
    if etat["rejets"]:
        st.caption(
            "Le ZIP inclut le journal des rejets avec les lignes d’origine de toutes les villes. Relisez-le avant de partager le dossier."
        )
    with st.expander("Données, graphiques et autres formats"):
        colonnes = st.columns(3)
        bouton(colonnes[0], "txt", "Bulletin TXT", "text/plain")
        bouton(colonnes[1], "md", "Bulletin Markdown", "text/markdown")
        bouton(colonnes[2], "email", "E-mail TXT", "text/plain")
        bouton(colonnes[0], "csv", "Évaluation CSV", "text/csv")
        bouton(colonnes[1], "json", "Résultats JSON", "application/json")
        with colonnes[2]:
            telecharger(
                "Données normalisées",
                pack["csv_normalise"],
                f"donnees_normalisees_{slug}.csv",
                "text/csv",
            )
        for col, im, label in zip(
            colonnes, pack["pngs"], ["Températures PNG", "Erreurs PNG", "Vent et pluie PNG"]
        ):
            with col:
                telecharger(label, im["bytes"], im["nom"], "image/png")
        bouton(colonnes[0], "journal_rejets_csv", "Rejets CSV", "text/csv")
        bouton(colonnes[1], "journal_rejets_txt", "Rejets TXT", "text/plain")
    with st.expander("Aperçu du bulletin et du brouillon"):
        st.code(pack["apercus"]["email"], language=None, wrap_lines=True)
        st.code(pack["apercus"]["txt"], language=None)
    villes = list(etat["observations_par_ville"])
    if len(villes) > 1:
        st.caption(
            "La même note, la même signature et le même destinataire seront utilisés pour chaque ville."
        )
        if st.button("Préparer le ZIP de toutes les villes"):
            with st.spinner("Préparation des dossiers…"):
                s.archive = construire_archive_zip_villes(
                    etat,
                    villes,
                    s.seuils,
                    s.api,
                    options=options,
                    editions_existantes={ville: pack},
                )
        if s.get("archive"):
            telecharger("Toutes les villes ZIP", s.archive, "atlas_meteo.zip", "application/zip")
