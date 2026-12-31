"""Mise en page du bulletin A4. Les chiffres proviennent du même dossier que le CSV."""

from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .lecture import jour, nombre, temperature

BLEU = "#123454"
ACCENT = "#145caf"
GRIS = "#415e76"
VERT = "#046863"
VIOLET = "#6846ad"
LARGEUR = A4[0] - 80


def polices():
    # Les polices livrées avec ReportLab couvrent les caractères français.
    dossier = Path(reportlab.__file__).parent / "fonts"
    if all((dossier / f).is_file() for f in ["Vera.ttf", "VeraBd.ttf"]):
        for nom, fichier in [("Atlas", "Vera.ttf"), ("AtlasB", "VeraBd.ttf")]:
            if nom not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(nom, str(dossier / fichier)))
        return "Atlas", "AtlasB"
    return "Helvetica", "Helvetica-Bold"


def generer_pdf(chemin, d, sections, tableau, serie):
    normal, gras = polices()
    p = d["prevision_lendemain"]
    largeur, hauteur = A4

    def cadre(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(colors.HexColor(BLEU))
        canvas.rect(0, hauteur - 50, largeur, 50, fill=1, stroke=0)
        canvas.setStrokeColor(colors.HexColor("#a3deff"))
        canvas.setLineWidth(1.4)
        canvas.circle(49, hauteur - 24, 5, fill=0, stroke=1)
        for dy in (0, 4, 8):
            canvas.line(39 + dy, hauteur - 30 - dy, 59 - dy, hauteur - 30 - dy)
        canvas.setFillColor(colors.white)
        canvas.setFont(gras, 14)
        canvas.drawString(71, hauteur - 31, "Atlas Météo")
        canvas.setFont(normal, 8.4)
        canvas.drawRightString(
            largeur - 40,
            hauteur - 29,
            d["origine"].upper() + "    /    " + d["date_generation"][:16].replace("T", "  "),
        )
        canvas.setStrokeColor(colors.HexColor("#c4d4e7"))
        canvas.setLineWidth(0.75)
        canvas.line(40, 37, largeur - 40, 37)
        canvas.setFillColor(colors.HexColor(GRIS))
        canvas.setFont(normal, 8)
        canvas.drawString(40, 22, "ENSET Mohammedia    /    Projet 22     ·     Atlas Météo")
        canvas.drawRightString(largeur - 40, 22, "PAGE   " + str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(chemin),
        pagesize=A4,
        topMargin=58,
        bottomMargin=40,
        leftMargin=34,
        rightMargin=34,
        title=d["titre"],
        author=d["auteur"] or "Atlas Météo",
    )
    story = []

    def texte(s, taille=9, police=normal, couleur=BLEU, avant=0, lier=False):
        style = ParagraphStyle(
            "atlas",
            fontName=police,
            fontSize=taille,
            leading=taille + 3.2,
            textColor=colors.HexColor(couleur),
            spaceBefore=avant,
            keepWithNext=lier,
        )
        return Paragraph(escape(s).replace("\n", "<br/>"), style)

    def titre(s):
        story.append(texte(s, 11.6, gras, BLEU, 13, True))
        story.append(Spacer(1, 5))

    story.append(texte(d["titre"], 10, gras, ACCENT))
    story.append(texte(d["ville"] + "   /   " + jour(p["date_cible"]), 19, gras, avant=3))
    story.append(
        texte(
            f"{d['source_fichier']}  ·  Du {jour(d['debut'])} au {jour(d['derniere_date_utilisee'])}, date du dernier relevé.",
            8.4,
            normal,
            GRIS,
            4,
        )
    )
    if d["note"]:
        story.append(texte(d["note"], 9, avant=6))
    if d["auteur"]:
        story.append(texte(d["auteur"], 9, gras, GRIS, 3))

    def estimation(cle, methode, couleur, detail):
        return [
            texte(methode, 9, gras, couleur),
            texte(temperature(p[cle]["valeur"]), 16, gras, couleur, 1),
            texte(detail, 8, normal, GRIS, 1),
        ]

    ref = p["persistance"]["date_reference"]
    pers = "Relevé du " + jour(ref) if ref else "Aucune température antérieure"
    if ref and p["persistance"]["veille_manquante"]:
        pers = "Veille absente · " + pers
    dates = p["moyenne_mobile"]["dates_utilisees"]
    moyenne = f"{len(dates)}/3 jours" + (
        " · " + ", ".join(date.fromisoformat(j).strftime("%d/%m") for j in dates)
        if dates
        else " · Calcul impossible"
    )
    valeurs = Table(
        [
            [
                estimation("persistance", "Persistance", VERT, pers),
                "",
                estimation("moyenne_mobile", "Moyenne mobile", VIOLET, moyenne),
            ]
        ],
        colWidths=[(LARGEUR - 10) / 2, 10, (LARGEUR - 10) / 2],
    )
    valeurs.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#e5f6f3")),
                ("BACKGROUND", (2, 0), (2, 0), colors.HexColor("#f1eefc")),
                ("LEFTPADDING", (0, 0), (-1, 0), 12),
                ("TOPPADDING", (0, 0), (-1, 0), 7),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    dernier = serie[-1]
    mesures = []
    for libelle, champ, unite in [
        ("Température", "observe", "°C"),
        ("Vent", "vent_kmh", "km/h"),
        ("Humidité", "humidite_pct", "%"),
        ("Pluie", "precipitation_mm", "mm"),
    ]:
        x = dernier.get(champ)
        mesures.append(libelle + " " + (nombre(x, 1) + " " + unite if x is not None else "N/D"))
    story.append(texte("Dernier relevé    /    " + "     ·     ".join(mesures), 9, normal, BLEU, 6))
    story.extend([Spacer(1, 12), valeurs, texte(d["lecture"]["prevision"], 9.5, avant=7)])

    dessin = courbe(serie)
    if dessin:
        titre("Températures observées en °C sur les 30 derniers jours")
        story.append(dessin)

    titre("Erreurs absolues et MAE en °C")
    grille = [["Date", "Mesure", "Pers.", "MM 3 j", "Jours", "Err. P", "Err. MM", "Comparaison"]]
    for ligne in tableau[1:]:
        grille.append([ligne[0]] + [x.replace(".", ",") for x in ligne[1:]])
    table = Table(grille, colWidths=[70, 52, 49, 50, 42, 45, 50, LARGEUR - 358], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(BLEU)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), gras),
                ("FONTNAME", (0, 1), (-1, -1), normal),
                ("FONTSIZE", (0, 0), (-1, -1), 8.7),
                ("LEADING", (0, 0), (-1, -1), 12),
                ("ALIGN", (1, 0), (-2, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#eff5fb"), colors.white]),
                ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor(BLEU)),
                ("TEXTCOLOR", (5, 1), (5, -1), colors.HexColor(VERT)),
                ("TEXTCOLOR", (6, 1), (6, -1), colors.HexColor(VIOLET)),
                ("TOPPADDING", (0, 0), (-1, -1), 2.9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.9),
            ]
        )
    )
    story.append(table)
    n = d["mae"]["persistance"]["n"]
    story.append(
        texte(
            f"Jours communs pour les deux MAE · {n}/{len(tableau) - 1}     /     P = persistance     /     MM = moyenne mobile",
            8.1,
            normal,
            GRIS,
            3,
        )
    )
    story.append(texte(d["lecture"]["evaluation"].replace(" °C", "\u00a0°C"), 9.6, avant=5))
    for rubrique, contenu in sections:
        if rubrique.startswith("Prévisions externes"):
            titre(rubrique)
            for ligne in contenu:
                story.append(texte(ligne, 8.5))
        elif rubrique.startswith("Alertes"):
            titre(rubrique)
            story.append(texte(contenu[0].replace(".", ","), 8.3, normal, GRIS))
            groupes = {}
            for al in d["alertes_observations"] + d["alertes_previsions"]:
                cle = (al["date"], al["nature"], al["source"])
                groupes.setdefault(cle, []).append(
                    f"{al['type_alerte']} · {nombre(al['valeur'], 2)} {al['unite']}"
                )
            if not groupes:
                story.append(
                    texte("Aucun dépassement parmi les valeurs disponibles.", 8.7, avant=3)
                )
            for (j, nature, source), details in groupes.items():
                texte_source = "Observé" if nature == "Observée" else source
                story.append(
                    texte(
                        f"{jour(j)}   /   {texte_source}   /   " + "    ·    ".join(details),
                        8.5,
                        avant=2,
                    )
                )
        elif rubrique.startswith("Qualité"):
            titre(rubrique)
            for ligne in contenu:
                story.append(texte(ligne, 8.8, normal, GRIS, 2))
    doc.build(story, onFirstPage=cadre, onLaterPages=cadre)


def courbe(serie):
    """Tracé vectoriel compact. Une date absente interrompt le trait."""
    from datetime import date
    from math import ceil, floor

    from reportlab.graphics.shapes import Circle, Drawing, Line, String

    fin = date.fromisoformat(serie[-1]["date"])
    points = [
        (date.fromisoformat(o["date"]), o["observe"])
        for o in serie[-30:]
        if o["observe"] is not None
    ]
    points = [(j, v) for j, v in points if (fin - j).days < 30]
    if len(points) < 2:
        return None
    bas = floor(min(v for j, v in points)) - 1
    haut = ceil(max(v for j, v in points)) + 1
    debut = points[0][0]
    dessin = Drawing(490, 98)
    bleu = colors.HexColor(ACCENT)
    gris = colors.HexColor("#49617e")

    def y(v):
        return 21 + 69 * (v - bas) / (haut - bas)

    for v in (bas, (bas + haut) / 2, haut):
        dessin.add(
            Line(29, y(v), 487, y(v), strokeColor=colors.HexColor("#d8e5f0"), strokeWidth=0.6)
        )
        dessin.add(String(1, y(v) - 3, f"{v:g}".replace(".", ","), fontSize=8, fillColor=gris))
    dernier = None
    xp = yp = 0
    for j, v in points:
        x = 29 + 458 * (j - debut).days / (fin - debut).days
        if dernier is not None and (j - dernier).days == 1:
            dessin.add(Line(xp, yp, x, y(v), strokeColor=bleu, strokeWidth=1.6))
        dessin.add(Circle(x, y(v), 2.4, fillColor=bleu, strokeColor=colors.white, strokeWidth=0.6))
        xp, yp, dernier = x, y(v), j
    from datetime import timedelta

    duree = (fin - debut).days
    for i in sorted({round(k * duree / 5) for k in range(6)}):
        x = 29 + 458 * i / duree
        dessin.add(
            String(
                x,
                5,
                (debut + timedelta(days=i)).strftime("%d/%m"),
                textAnchor="middle",
                fontSize=8,
                fillColor=gris,
            )
        )
    return dessin
