"""Des explications communes au terminal, aux écrans et aux bulletins."""

from datetime import date

MOIS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


def jour(iso, long=False):
    if not iso:
        return "—"
    d = date.fromisoformat(iso)
    numero = "1er" if d.day == 1 else str(d.day)
    s = f"{numero} {MOIS[d.month - 1]} {d.year}"
    return JOURS[d.weekday()] + " " + s if long else s


def nombre(x, n=1):
    if x is None:
        return "—"
    return f"{x:.{n}f}".replace(".", ",")


def temperature(valeur):
    return nombre(valeur, 2) + " °C" if valeur is not None else "—"


def quantite(n, singulier, pluriel=None):
    return f"{n} {singulier if n <= 1 else (pluriel or singulier + 's')}"


def resume_prevision(prevision):
    """L'écart entre les méthodes n'est pas un intervalle de confiance."""
    p, m = prevision["persistance"], prevision["moyenne_mobile"]
    if p["valeur"] is None:
        return "Il manque une première température pour estimer la suite."
    if not m["n_valides"]:
        return (
            f"La dernière température remonte au {jour(p['date_reference'])}. "
            "Aucune mesure ne permet de calculer la moyenne des trois jours précédents."
        )
    if m["n_valides"] == 1:
        return "Une seule température est disponible sur trois jours. Les deux méthodes reprennent donc la même mesure."
    difference = m["valeur"] - p["valeur"]
    precision = " sur deux jours" if m["n_valides"] == 2 else ""
    if abs(difference) < 1e-9:
        return f"La moyenne{precision} coïncide avec la dernière température mesurée."
    ecart = "moins de 0,01 °C" if abs(difference) < 0.005 else temperature(abs(difference))
    position = "au-dessus" if difference > 0 else "en dessous"
    return f"La moyenne{precision} se situe {ecart} {position} de la dernière mesure."


def conclusion(evaluation):
    n = evaluation["nb_jours_evalues"]
    if not n:
        return "Aucune journée ne réunit une température mesurée et les deux estimations. La comparaison reste impossible."
    p = evaluation["mae_persistance"]["mae"]
    m = evaluation["mae_moyenne_mobile"]["mae"]
    periode = "Sur la seule journée comparable" if n == 1 else f"Sur les {n} jours comparables"
    if abs(p - m) < 1e-9:
        return f"{periode}, les deux méthodes ont la même erreur moyenne de {temperature(m)}."
    if nombre(p, 2) == nombre(m, 2):
        return f"{periode}, les erreurs moyennes diffèrent de moins de 0,01 °C."
    premiere, seconde = (
        ("la moyenne mobile", "la persistance")
        if m < p
        else ("la persistance", "la moyenne mobile")
    )
    return (
        f"{periode}, {premiere} s’est écartée des mesures de {temperature(min(p, m))} en moyenne, "
        f"contre {temperature(max(p, m))} pour {seconde}."
    )


def bilan_qualite(manques, rejets):
    return (
        quantite(manques, "mesure manquante", "mesures manquantes")
        + " dans cette ville · "
        + quantite(rejets, "ligne rejetée", "lignes rejetées")
        + " dans le fichier"
    )
