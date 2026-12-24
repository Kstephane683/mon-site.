"""Liste les articles du blog qui n'ont pas encore leurs contenus réseaux de la fabrique.

python3 blog/_moteur/fabrique/en_attente.py            articles à préparer, du plus urgent au moins urgent
python3 blog/_moteur/fabrique/en_attente.py <slug>     texte complet de l'article, pour l'écrire
Aucune dépendance : lit seulement les fichiers du dépôt.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

FABRIQUE = Path(__file__).resolve().parent
BLOG = FABRIQUE.parent.parent
FILE = BLOG / "_a-paraitre"
MOTIF_FILE = re.compile(r"^(\d{4}-\d{2}-\d{2})-([a-z0-9-]+)$")
# Pages du blog qui ne sont pas des articles
HORS_ARTICLE = {"index"}


def a_un_contenu(slug: str) -> bool:
    return any((FABRIQUE / "contenus" / f"{slug}.{ext}").exists() for ext in ("json", "mjs"))


def version_paquet(dossier: Path) -> int:
    manifeste = dossier / "reseaux" / "manifest.json"
    if not manifeste.exists():
        return 0
    return int(json.loads(manifeste.read_text(encoding="utf-8")).get("version", 1))


def en_file() -> list[tuple[str, str, Path]]:
    trouves = []
    for dossier in sorted(FILE.iterdir()) if FILE.exists() else []:
        motif = MOTIF_FILE.match(dossier.name)
        if motif and (dossier / "page.html").exists():
            trouves.append((motif[1], motif[2], dossier / "page.html"))
    return trouves


def publies() -> list[tuple[str, str, Path]]:
    pages = [p for p in BLOG.glob("*.html") if p.stem not in HORS_ARTICLE]
    pages += [p for p in BLOG.glob("*/index.html") if not p.parent.name.startswith("_")]
    trouves = []
    for page in pages:
        source = page.read_text(encoding="utf-8")
        date = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', source)
        slug = page.parent.name if page.name == "index.html" else page.stem
        if date and re.search(r'"(?:Blog)?(?:Posting|Article)"', source):
            trouves.append((date[1], slug, page))
    return sorted(trouves)


def a_preparer() -> list[dict]:
    file_attente = [
        {"slug": slug, "date": date, "etat": "en attente", "page": str(page)}
        for date, slug, page in en_file()
        if not a_un_contenu(slug) or version_paquet(page.parent) != 2
    ]
    deja = [
        {"slug": slug, "date": date, "etat": "publié", "page": str(page)}
        for date, slug, page in publies()
        if not a_un_contenu(slug)
    ]
    return deja + file_attente


def texte(slug: str) -> str:
    for _, trouve, page in [*en_file(), *publies()]:
        if trouve == slug:
            source = page.read_text(encoding="utf-8")
            corps = re.search(r"<article.*?</article>", source, re.S) or re.search(r"<main.*?</main>", source, re.S)
            brut = re.sub(r"<(script|style|svg|nav)\b.*?</\1>", " ", corps[0] if corps else source, flags=re.S)
            brut = re.sub(r"</(p|h\d|li|tr|div|section)>", "\n", brut)
            brut = html.unescape(re.sub(r"<[^>]+>", " ", brut))
            return "\n".join(l for l in (re.sub(r"\s+", " ", x).strip() for x in brut.splitlines()) if l)
    raise SystemExit(f"Article introuvable : {slug}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(texte(sys.argv[1]))
    else:
        liste = a_preparer()
        print(json.dumps(liste, ensure_ascii=False, indent=1) if liste else "Rien à préparer.")
