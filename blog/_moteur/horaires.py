"""L'ordre et les heures de publication d'un paquet réseaux (heures d'Abidjan, UTC).

Un seul endroit à changer quand les statistiques de K. Stéphane montreront de meilleures heures.
"""
from __future__ import annotations

import datetime as dt

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
# Début du titre d'un envoi -> heure à laquelle on le publie. L'ordre de la liste est l'ordre des envois.
ORDRE = [("LINKEDIN", "10 h"), ("FICHE GOOGLE", "10 h"), ("VIDÉO VERTICALE", "12 h 30"), ("FACEBOOK", "18 h 30"), ("TIKTOK", "20 h")]
# Début du titre d'un texte -> (heure, ligne du plan). L'ordre de la liste est l'ordre du plan.
GESTES = [
    ("LINKEDIN · texte du post", "10 h", "LinkedIn : le document PDF, puis le premier commentaire"),
    ("LINKEDIN · texte de la vidéo", "10 h", "LinkedIn : la vidéo, puis le premier commentaire"),
    ("FICHE GOOGLE · texte", "10 h", "Fiche Google : l'image, le texte et le bouton"),
    ("TIKTOK · texte de la vidéo", "12 h 30", "TikTok : la vidéo"),
    ("INSTAGRAM · légende", "12 h 30", "Instagram : la même vidéo, en réel"),
    ("RÉEL FACEBOOK · légende", "12 h 30", "Facebook : la même vidéo, en réel"),
    ("SNAPCHAT · titre", "12 h 30", "Snapchat : la même vidéo"),
    ("FACEBOOK · texte du post", "18 h 30", "Facebook : l'image, puis le premier commentaire"),
    ("STATUT WHATSAPP · texte", "18 h 30", "Statut WhatsApp : la même vidéo et son texte"),
    ("TIKTOK · texte du carrousel", "20 h", "TikTok : le carrousel de photos, avec un son à faible volume"),
]
CONSEIL = ("Reste 20 à 30 minutes après chaque publication pour répondre aux commentaires.\n"
           "En retard ? Décale tout, garde le même ordre. Ne publie jamais deux vidéos à la fois sur le même réseau.")


def _rang(titre: str) -> int:
    return next((i for i, (debut, _) in enumerate(ORDRE) if titre.startswith(debut)), len(ORDRE))


def _heure(envoi: dict) -> str:
    if any(t[0].startswith("LINKEDIN · texte de la vidéo") for t in envoi.get("textes", [])):
        return "dès 10 h"
    rang = _rang(envoi["titre"])
    return ORDRE[rang][1] if rang < len(ORDRE) else ""


def ranger(envois: list[dict]) -> list[dict]:
    """Les envois dans l'ordre de publication, chacun avec son heure ; un envoi inconnu passe à la fin, sans heure."""
    return [{**e, "heure": _heure(e)} for e in sorted(envois, key=lambda e: _rang(e["titre"]))]


def nom_du_jour(jour: dt.date) -> str:
    return f"{JOURS[jour.weekday()]} {jour.day}{'er' if jour.day == 1 else ''} {MOIS[jour.month - 1]}"


def plan(manifeste: dict, jour: dt.date | None = None) -> str:
    """Le premier message : quoi publier, où, dans quel ordre et à quelle heure."""
    presents = [t[0] for e in manifeste["envois"] for t in e.get("textes", [])]
    lignes = [f"À PUBLIER {nom_du_jour(jour).upper()}" if jour else "À PUBLIER AUJOURD'HUI", manifeste["title"], "Heures d'Abidjan"]
    heure = numero = None
    for debut, h, geste in GESTES:
        if not any(t.startswith(debut) for t in presents):
            continue
        if h != heure:
            lignes += ["", h]
            heure = h
        numero = (numero or 0) + 1
        lignes.append(f"{numero}. {geste}")
    return "\n".join([*lignes, "", CONSEIL])
