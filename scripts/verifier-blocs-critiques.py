#!/usr/bin/env python3
"""Vérifie que chaque page publiée respecte les blocs critiques v5.1 et exclut les héritages GA4/v4.

Contrôle exécuté sur les fichiers publiés avant commit et en CI GitHub Actions.
Les gabarits v5.1 du blog (blog/_templates/ et blog/_moteur/construire.py) sont
contrôlés en parallèle des pages générées.

Usage :
    python3 scripts/verifier-blocs-critiques.py          # contrôle
    python3 scripts/verifier-blocs-critiques.py --strict # code de sortie 1 si échec
"""
import argparse
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

# Blocs critiques v5.1 exigés sur chaque page HTML publiée
BLOCS = [
    ("Feuille de style v5.1",
     r"assets/css/(eperf-v5|accueil)\.css",
     "sans elle la page ne suit pas le design system v5.1"),
    ("Script v5.1 (thème, consentement, Umami)",
     r"assets/js/eperf-v5\.js",
     "sans lui ni thème ni mesure ni consentement ne fonctionnent"),
    ("Bannière de consentement v5.1",
     r'id=["\']cookieBanner["\']',
     "sans elle le visiteur ne peut pas gérer Clarity ni Meta Pixel"),
]

# Éléments strictement bannis en v5.1 (GA4 + anciennes feuilles/scripts v4)
INTERDITS = [
    ("Traceur GA4 interdit", r"G-Z7QW8BCYQ1", "GA4 a été supprimé au profit d'Umami"),
    ("Feuille héritée eperf.css", r"assets/css/eperf\.css", "remplacée par assets/css/eperf-v5.css"),
    ("Script hérité consent.js", r"assets/js/consent\.js", "remplacé par assets/js/eperf-v5.js"),
    ("Script hérité tracking.js", r"assets/js/tracking\.js", "remplacé par assets/js/eperf-v5.js"),
    ("Script hérité eperf.js", r"assets/js/eperf\.js", "remplacé par assets/js/eperf-v5.js"),
]

MARQUEURS = re.compile(
    r"\[À COMPLÉTER|\[A COMPLETER|\[TODO|\[XXX|\[PLACEHOLDER"
    r"|Document à compléter|doivent être renseignées par l.éditeur"
    r"|legal-warning|legal-todo"
)


def pages_publiees():
    """Toutes les pages HTML publiées à la racine et dans contact/, blog/ (hors dossiers internes)."""
    ignorees = {"preview", "_build", "_content", "_templates", "_moteur", "_sources", "_a-paraitre",
                "_site", "_cloudflare", "scripts", "docs", "assets", "node_modules", "application", ".git", ".github"}
    pages = []
    for f in sorted(RACINE.rglob("*.html")):
        rel = f.relative_to(RACINE)
        if any(part in ignorees or part.startswith("_") for part in rel.parts[:-1]) or rel.name.startswith("_"):
            continue
        texte = f.read_text(encoding="utf-8")
        if len(texte) < 1200 and 'http-equiv="refresh"' in texte:
            continue
        pages.append(f)
    return pages


def controler():
    pages = pages_publiees()
    if not pages:
        return ["aucune page trouvée"], [], []

    SANS_BANNIERE = {"404.html", "cookies.html"}
    manquants, interdits, marqueurs = [], [], []
    for f in pages:
        nom_page = str(f.relative_to(RACINE))
        s = f.read_text(encoding="utf-8")
        for nom, motif, raison in BLOCS:
            if nom == "Bannière de consentement v5.1" and nom_page in SANS_BANNIERE:
                continue
            if not re.search(motif, s):
                manquants.append((nom_page, nom, raison))
        for nom, motif, raison in INTERDITS:
            if re.search(motif, s):
                interdits.append((nom_page, nom, raison))
        for m in MARQUEURS.finditer(s):
            marqueurs.append((nom_page, m.group(0)))
    return manquants, interdits, marqueurs


def controler_generateur():
    """Vérifie que les gabarits blog/_templates/* et blog/_moteur/construire.py émettent bien v5.1."""
    absents = []
    for gabarit in ("article.html", "index.html", "auteur.html"):
        p = RACINE / "blog" / "_templates" / gabarit
        if not p.exists():
            absents.append(f"gabarit manquant : {gabarit}")
            continue
        s = p.read_text(encoding="utf-8")
        for nom, motif, _ in BLOCS[:2]:
            if not re.search(motif, s):
                absents.append(f"{gabarit} sans {nom}")
        if "{{CONSENT}}" not in s:
            absents.append(f"{gabarit} sans {{{{CONSENT}}}}")
        for nom, motif, _ in INTERDITS:
            if re.search(motif, s):
                absents.append(f"{gabarit} contient {nom}")
    cons = RACINE / "blog" / "_moteur" / "construire.py"
    if not cons.exists() or "cookieBanner" not in cons.read_text(encoding="utf-8"):
        absents.append("construire.py ne référence pas #cookieBanner")
    return absents


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--strict", action="store_true",
                    help="code de sortie 1 si un bloc manque ou qu'un traceur interdit subsiste")
    args = ap.parse_args()

    manquants, interdits, marqueurs = controler()
    gen = controler_generateur()
    pages = pages_publiees()

    print(f"  {len(pages)} page(s) publiée(s) contrôlée(s)")

    if gen:
        print(f"  ✗ GÉNÉRATEUR : {', '.join(gen)}")
    else:
        print("  ✓ générateur blog v5.1 : conforme")

    if manquants:
        print(f"  ✗ {len(manquants)} bloc(s) v5.1 manquant(s) :")
        for nom_page, bloc, raison in manquants:
            print(f"      {nom_page} : {bloc} — {raison}")
    else:
        print(f"  ✓ pages : les {len(BLOCS)} blocs v5.1 sont présents partout")

    if interdits:
        print(f"  ✗ {len(interdits)} élément(s) banni(s) présent(s) :")
        for nom_page, elt, raison in interdits:
            print(f"      {nom_page} : {elt} — {raison}")
    else:
        print("  ✓ aucun traceur GA4 ni ancien actif v4 présent")

    if marqueurs:
        print(f"  ✗ {len(marqueurs)} marqueur(s) de gabarit dans les pages publiées :")
        for nom, motif in marqueurs[:8]:
            print(f"      {nom} : {motif}")

    echec = bool(manquants or interdits or gen or marqueurs)
    return 1 if (echec and args.strict) else 0


if __name__ == "__main__":
    sys.exit(main())
