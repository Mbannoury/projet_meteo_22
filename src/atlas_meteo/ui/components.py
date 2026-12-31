"""Fragments HTML autonomes. Échapper toutes les chaînes venant des imports."""

import base64
from html import escape

from ..forecasting import decaler
from ..lecture import jour, nombre, resume_prevision
from .paysage import VILLES
from ..visualization import COULEURS

ICONES = {
    "atlas": "M2 14h20M3 17q2 -1 4 0t5 0t5 0t4 0M5 20q2 -1 4 0t5 0t5 0M6 13a6 6 0 0 1 12 0M12 2v2M3.5 5l1.6 1.6M20.5 5l-1.6 1.6M1 10l2 .5M23 10l-2 .5",
    "monte": "M5 19L19 5M7 5h12v12",
    "descend": "M5 5l14 14M7 19h12V7",
    "vent": "M3 8h10a3 3 0 1 0-3-3M2 12h17a3 3 0 1 0-3-3M5 16h10a3 3 0 1 1-3 3",
    "pluie": "M6 15a5 5 0 0 1 0-10a6 6 0 0 1 11 3a4 4 0 0 1 1 8M10 14l-2 5m7-4-2 6",
    "eau": "M12 2Q4 12 4 15a8 8 0 0 0 16 0Q20 12 12 2ZM8 15q0 3 3 3",
    "lieu": "M12 22Q4 14 4 10a8 8 0 0 1 16 0q0 4-8 12ZM9 10a3 3 0 1 0 6 0a3 3 0 1 0-6 0",
    "logo": "M8 4v-2M2 10h2M3 5l2 2M12 6l2-2M6 12a4 4 0 1 1 7-3M7 19a4 4 0 0 1 0-8a6 6 0 0 1 11 2a3 3 0 1 1 0 6H7Z",
    "cloche": "M4 17h16l-2-3V9a6 6 0 0 0-12 0v5ZM10 21h4",
    "cal": "M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM7 3v4M17 3v4M3 10h18M8 15h2",
    "source": "M3 6a9 3.5 0 1 0 18 0a9 3.5 0 1 0-18 0M3 6v12a9 3.5 0 0 0 18 0V6M3 12a9 3.5 0 0 0 18 0",
    "ok": "M2 12a10 10 0 1 1 20 0a10 10 0 1 1-20 0M7 12l3 3 7-7",
    "temp": "M9 13V5a3 3 0 0 1 6 0v8a5 5 0 1 1-6 0ZM12 9v9M18 6h3M18 10h2",
}


def icone(nom, taille=19):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{taille}" height="{taille}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="{ICONES[nom]}"/></svg>'

    url = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    return f'<span aria-hidden="true" style="flex:none;display:inline-block;width:{taille}px;height:{taille}px;background:currentColor;mask:url({url}) center / contain no-repeat"></span>'


def construire_html_hero(source_nom, ville, derniere_date, nb_villes, api_active=False):
    return (
        f'<div class="hero-card"><span class="tag">{icone("source", 16)} Source locale</span>'
        f"<strong>{escape(source_nom)}</strong><small>{nb_villes} {'villes disponibles' if nb_villes != 1 else 'ville disponible'}</small></div>"
    )


def mini_serie(observations, cle, unite):
    """Sept barres à échelle locale. Un emplacement vide indique une date sans valeur."""
    fin = observations[-1]["date"]
    valeurs = {o["date"]: o[cle] for o in observations[-7:]}
    jours = [decaler(fin, i) for i in range(-6, 1)]
    connues = [valeurs[j] for j in jours if valeurs.get(j) is not None]
    if len(connues) < 2:
        return ""
    echelle = max(connues) or 1
    barres = ""
    for j in jours:
        v = valeurs.get(j)
        haut = round(26 * v / echelle) + 2 if v is not None else 0
        texte = nombre(v) + " " + unite if v is not None else "sans mesure"
        barres += f'<span style="height:{haut}px" title="{jour(j)} · {texte}"></span>'
    return f'<div class="mini" aria-label="Sept derniers jours">{barres}</div>'


def observation(analyse):
    """La peinture est statique. Seuls les chiffres du fichier renseignent sur le temps."""
    o = analyse["observations"][-1]
    ville, t = o["ville"], o["temperature_c"]
    nom = ville.casefold()
    decor = nom if nom in VILLES else "neutre"
    delta = analyse["statistiques"]["tendance_24h"]
    tendance = ""
    if delta is not None:
        sens = "monte" if delta > 0 else "descend"
        comparaison = (
            "Stable depuis la veille"
            if delta == 0
            else (
                f"{icone(sens, 18)} {'+' if delta > 0 else ''}{nombre(delta)} °C depuis la veille"
            )
        )
        tendance = f'<span class="delta">{comparaison}</span>'
    temperature = (
        f"{nombre(t)}<sup>°C</sup>"
        if t is not None
        else '<span class="absente">Température indisponible</span>'
    )
    infos = ""
    for symbole, legende, cle, unite in [
        ("vent", "Vent", "vent_kmh", "km/h"),
        ("eau", "Humidité", "humidite_pct", "%"),
        ("pluie", "Pluie", "precipitation_mm", "mm"),
    ]:
        valeur = nombre(
            o[cle], 0 if cle == "humidite_pct" and o[cle] is not None and o[cle] % 1 == 0 else 1
        )
        etiquette = unite if o[cle] is not None else ""
        infos += f'<div class="mesure">{icone(symbole, 24)}<div><small>{legende}</small><b>{valeur} <em>{etiquette}</em></b></div></div>'
    nature = "Données fictives" if analyse["evaluation"]["fictive"] else "Relevés locaux"
    return f"""<section class="panorama {decor}">
      <div class="quand">Relevé du {jour(o["date"], True).lower()} <span>·</span> {nature}</div>
      <div class="ville" role="heading" aria-level="1">{escape(ville)}</div>
      <div class="temperature">{temperature}{tendance}</div>
      <div class="mesures">{infos}</div>
    </section>"""


def legende(serie):
    lignes = ""
    for cle, nom in zip(("observe", "persistance", "moyenne_mobile", "prevision_api"), COULEURS):
        if cle == "prevision_api" and not any(o.get(cle) is not None for o in serie):
            continue
        trait = {
            "observe": "solid",
            "persistance": "dashed",
            "moyenne_mobile": "dotted",
            "prevision_api": "dashed",
        }[cle]
        lignes += f'<span><i style="border-top:3px {trait} {COULEURS[nom]}"></i>{nom}{" · 3 j" if cle == "moyenne_mobile" else ""}</span>'
    return f'<div class="legende">{lignes}</div>'


def construire_html_previsions_lendemain(
    prev, alertes_prev=None, derniere_temp=None, derniere_date=None
):
    p, m = prev["persistance"], prev["moyenne_mobile"]
    details = [
        (
            "Persistance",
            p,
            ("Veille absente · " if p["veille_manquante"] else "")
            + "Relevé du "
            + jour(p["date_reference"]),
        ),
        (
            "Moyenne mobile",
            m,
            ("Partielle · " if m["n_valides"] < 3 else "")
            + f"{m['n_valides']} {'mesure' if m['n_valides'] == 1 else 'mesures'} sur 3 jours",
        ),
    ]
    lignes = ""
    for nom, bloc, detail in details:
        val = bloc["valeur"]
        if val is None:
            detail = "Estimation non calculable"
        valeur = nombre(val, 2) + (" °C" if val is not None else "")
        lignes += f'<div class="prev"><div><strong><i style="background:{COULEURS[nom]}"></i>{nom}</strong><small>{detail}</small></div><b>{valeur}</b></div>'
    return f'<div class="boite"><div class="titre">Estimations locales</div><div class="dateprev">{icone("cal", 16)} {jour(prev["date_cible"], True)}</div>{lignes}<div class="lecture">{resume_prevision(prev)}</div></div>'


def construire_html_alerte(a):
    classe = "haute" if a["niveau"] == "ÉLEVÉE" else ""
    return (
        f'<div class="avert {classe}"><strong>{escape(a["ville"])} · {jour(a["date"])} · {escape(a["type_alerte"])}</strong>'
        f"<div>{nombre(a['valeur'], 2)} {a['unite']} · Seuil de {a['seuil']:g} {a['unite']}</div>"
        f"<small>{a['niveau'].capitalize()} · {a['nature']} · {escape(a['source'])}</small></div>"
    )


def construire_html_section(titre, sous_titre=""):
    return f'<div class="titre">{escape(titre)}</div><small>{escape(sous_titre)}</small>'


def construire_html_gagnant(evaluation):
    return construire_html_section("Comparaison", evaluation["meilleure_methode"])


def construire_html_kpis(cartes):
    blocs = "".join(
        f"<div><small>{escape(c['label'])}</small><b>{escape(str(c['valeur']))}</b></div>"
        for c in cartes
    )
    return f'<div class="chiffres">{blocs}</div>'


def construire_html_profil_climatique(stats):
    return construire_html_kpis(
        [
            {"label": t, "valeur": nombre(stats[c]) + " °C"}
            for t, c in [("Minimum", "temp_min"), ("Moyenne", "temp_moy"), ("Maximum", "temp_max")]
        ]
    )


def construire_html_pipeline():
    return "Importation → Validation → Estimations locales → Évaluation → Bulletin"


def construire_html_footer():
    return '<div class="pied">ENSET Mohammedia &nbsp; / &nbsp; Projet 22</div>'


def station(observations):
    o = observations[-1]

    def valeur(cle, unite):
        return nombre(o[cle]) + " " + unite if o.get(cle) is not None else "—"

    mesures = ""
    for cle, unite, symbole in [
        ("vent_kmh", "km/h", "vent"),
        ("humidite_pct", "%", "eau"),
        ("precipitation_mm", "mm", "pluie"),
    ]:
        mesures += f'<span class="station-mesure">{icone(symbole, 16)} {valeur(cle, unite)}</span>'
    return f'<div class="station"><small>{jour(o["date"])}</small><strong>{valeur("temperature_c", "°C")}</strong>{mesures}{mini_serie(observations, "vent_kmh", "km/h")}</div>'


def resume_serie(valeurs, champ, unite):
    info = [
        ("Minimum", min(valeurs)),
        ("Moyenne", sum(valeurs) / len(valeurs)),
        ("Maximum", max(valeurs)),
    ]
    if champ == "precipitation_mm":
        info[0] = ("Cumul", sum(valeurs))
    mesures = "".join(
        f"<div><small>{libelle}</small><b>{nombre(v)} <em>{unite}</em></b></div>"
        for libelle, v in info
    )
    return f'<div class="resume-serie">{mesures}<div><small>Mesures</small><b>{len(valeurs)}</b></div></div>'


def legende_indicateur(grandeur, unite, seuil):
    texte = f'<span><i style="border-top:3px solid #155d91"></i>{grandeur} ({unite})</span>'
    if seuil is not None:
        texte += f'<span><i style="border-top:3px dashed #b55724"></i>Seuil personnel · {nombre(seuil)} {unite}</span>'
    return f'<div class="legende">{texte}</div>'


def etat_seuils(a, seuils):
    """Afficher les seuils actifs en regard du dernier relevé, même incomplet."""
    if not a["observations"]:
        return '<div class="titre">Aucun relevé disponible</div>'
    o = a["observations"][-1]
    texte = f'<div class="titre">Relevé du {jour(o["date"])}</div>'
    for nom, champ, unite, cle, signe in [
        ("Chaleur", "temperature_c", "°C", "temp_max", ">"),
        ("Froid", "temperature_c", "°C", "temp_min", "<"),
        ("Vent", "vent_kmh", "km/h", "vent_max", ">"),
        ("Pluie", "precipitation_mm", "mm", "precipitation_max", ">"),
    ]:
        v, limite = o[champ], seuils[cle]
        seuil = f"{escape(signe)} {nombre(limite)} {unite}"
        alerte = v is not None and (v < limite if signe == "<" else v > limite)
        mesure = f"{nombre(v, 2)} {unite}" if v is not None else "—"
        classe = "alerte" if alerte else ""
        signal = icone("cloche", 16) if alerte else ""
        texte += f'<div class="regle {classe}"><b>{nom}</b><small>{seuil}</small><span>{signal} {mesure}</span></div>'
    return texte + "<small>Une valeur égale au seuil ne déclenche rien.</small>"
