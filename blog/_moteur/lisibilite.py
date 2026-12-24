#!/usr/bin/env python3
"""Relecture d'un article avant les 10 contrôles : se lit-il sans effort sur un téléphone ?

Usage : python3 blog/_moteur/lisibilite.py blog/_sources/<slug>.md
Ne bloque jamais la publication (code 0). Chaque ligne « À revoir » se corrige avant la mise en file.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PHRASE_MOYENNE_MAX = 19
PHRASE_LONGUE = 30
PHRASES_LONGUES_MAX = 3
PARAGRAPHE_MAX = 65
LIENS_INTERNES_MIN = 3
CONCURRENTS_MIN = 4
MOTS_MIN = 1100
# Mot lourd -> façon de le dire à un commerçant
MOTS_LOURDS = {
    r"assaini\w*": "remettre en ordre", r"bruité\w*": "faussé", r"réaffect\w*": "remettre, déplacer",
    r"enveloppe": "budget", r"consolid\w*": "regrouper", r"optimis\w*": "améliorer, régler",
    r"arbitr\w*": "choisir", r"granular\w*": "détail", r"levier\w*": "moyen", r"pérenn\w*": "qui dure",
    r"mécanisme\w*": "ce qui se passe", r"disparate\w*": "différent", r"allou\w*": "mettre, donner",
    r"récurren\w*": "qui revient", r"structurel\w*": "de fond", r"signaux": "informations",
    r"sereinement": "sans crainte", r"statistiquement": "", r"en amont": "avant", r"impact\w*": "effet, toucher",
    r"dans cette configuration": "dans ce cas", r"il convient de": "il faut", r"afin d[e']": "pour",
}
TITRES_VIDES = re.compile(r"^(introduction|conclusion|contexte|analyse|présentation|définition|les bases|en résumé)\b", re.I)


def lire(source: Path) -> tuple[dict, str]:
    trouve = re.match(r"---json\s*\n(.*?)\n---\s*\n(.*)", source.read_text(encoding="utf-8"), re.S)
    if not trouve:
        raise SystemExit(f"{source} : en-tête ---json introuvable")
    return json.loads(trouve[1]), trouve[2]


def paragraphes(corps: str) -> list[str]:
    texte = re.sub(r":::(?:figure|tableau).*?\n:::", "", corps, flags=re.S)
    texte = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texte)
    lignes = [re.sub(r"^[-?*]\s*|\*+", "", x).strip() for x in texte.splitlines()]
    return [x for x in lignes if x and not x.startswith((":::", "#", "|"))]


def relire(source: Path) -> list[str]:
    meta, corps = lire(source)
    blocs = paragraphes(corps)
    phrases = [p for b in blocs for p in re.split(r"(?<=[.!?])\s+", b) if len(p.split()) > 2]
    tailles = [len(p.split()) for p in phrases]
    texte = " ".join(blocs)
    avis = []
    moyenne = sum(tailles) / max(1, len(tailles))
    if moyenne > PHRASE_MOYENNE_MAX:
        avis.append(f"Phrases trop longues : {moyenne:.0f} mots en moyenne, vise {PHRASE_MOYENNE_MAX} au plus.")
    longues = [p for p in phrases if len(p.split()) > PHRASE_LONGUE]
    if len(longues) > PHRASES_LONGUES_MAX:
        avis.append(f"{len(longues)} phrases de plus de {PHRASE_LONGUE} mots, à couper. Exemples :")
        avis += [f"   « {p[:140]}… »" for p in longues[:3]]
    lourds = {m.group(0).lower(): simple for motif, simple in MOTS_LOURDS.items() for m in [re.search(rf"\b{motif}", texte, re.I)] if m}
    if lourds:
        avis.append("Mots lourds : " + " ; ".join(f"{a} → {b or 'à enlever'}" for a, b in lourds.items()))
    paves = [b for b in blocs if len(b.split()) > PARAGRAPHE_MAX]
    if paves:
        avis.append(f"{len(paves)} paragraphe(s) de plus de {PARAGRAPHE_MAX} mots, à couper en deux.")
    if len(texte.split()) < MOTS_MIN:
        avis.append(f"{len(texte.split())} mots : sous {MOTS_MIN}, vérifie que la réponse est complète.")
    liens = set(re.findall(r"\]\((/blog/[a-z0-9-]+)\)", corps))
    if len(liens) < LIENS_INTERNES_MIN:
        avis.append(f"{len(liens)} lien(s) vers d'autres articles, il en faut {LIENS_INTERNES_MIN}.")
    vides = [t for t in re.findall(r"^#{2,3} (.+)$", corps, re.M) if TITRES_VIDES.match(t)]
    if vides:
        avis.append("Titres qui ne disent rien : " + ", ".join(vides))
    concurrents = [u for u in meta.get("serp_top10", []) if "facebook.com/business/help" not in u]
    if len(concurrents) < CONCURRENTS_MIN + 2:
        avis.append(f"{len(concurrents)} vrais concurrents dans serp_top10 : note les articles réellement en première page, pas l'aide Meta.")
    if not re.search(r"\b(vérifié|constaté|relevé)\w* (?:le|en) ", corps, re.I):
        avis.append("Aucun écran ni réglage daté (« vérifié le… ») : ouvre le Gestionnaire et date ce que tu décris.")
    return avis


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    for chemin in sys.argv[1:]:
        avis = relire(Path(chemin))
        print(f"{Path(chemin).stem} : " + ("se lit bien." if not avis else "à revoir"))
        for ligne in avis:
            print(f"  - {ligne}" if not ligne.startswith("   ") else ligne)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
