#!/usr/bin/env python3
"""Met un article rédigé dans la file d'attente, après ses 10 contrôles bloquants (consigne blog 4, §1.1).

Usage :
    python3 blog/_moteur/a_paraitre.py blog/_sources/prix-publicite-facebook.md [--date 2026-12-09] [--port 8842]

Sans --date : premier créneau libre (lundi, mercredi, vendredi) après aujourd'hui.
Il faut un serveur local qui sert le dépôt (python3 blog/_moteur/serveur.py --port 8842).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controles  # noqa: E402
import og  # noqa: E402
from construire import BLOG, construire, lire_source  # noqa: E402
from file_attente import FILE, HEURE_UTC, dates_prises, prochain_creneau_libre  # noqa: E402


def dater_source(source: Path, jour: str) -> None:
    texte = source.read_text(encoding="utf-8")
    texte = re.sub(r'"date_publication": "[^"]*"', f'"date_publication": "{jour}"', texte, count=1)
    texte = re.sub(r'"date_modification": "[^"]*"', f'"date_modification": "{jour}"', texte, count=1)
    source.write_text(texte, encoding="utf-8")


def mettre_en_file(source: Path, jour: str, port: int) -> Path:
    meta, _ = lire_source(source)
    slug = meta["slug"]
    publie = (BLOG / f"{slug}.html").exists() and "noindex" not in (BLOG / f"{slug}.html").read_text(encoding="utf-8")
    if publie and not meta.get("refonte"):
        raise ValueError(f"{slug} est déjà publié : une mise à jour passe par construire.py, pas par la file "
                         "(ou « refonte »: true dans la source pour remplacer l'article à la même adresse)")
    if publie:  # refonte : on garde l'ancienne version de côté le temps des contrôles
        shutil.copy2(BLOG / f"{slug}.html", FILE.parent / f"_{slug}.avant-refonte.html")
    dater_source(source, jour)
    apercu = construire(source, apercu=True)
    og.generer(slug, port)
    resultats = controles.controler(slug, True, port)
    rouges = [f"{r['numero']}. {r['nom']} : {r['statut']} — {r['detail']}" for r in resultats if r["statut"] != "OK"]
    if rouges:
        sauvegarde = FILE.parent / f"_{slug}.avant-refonte.html"
        if sauvegarde.exists():  # refonte refusée : l'article en ligne reste intact
            shutil.move(str(sauvegarde), apercu)
        raise ValueError("contrôles non verts, article non mis en file :\n  " + "\n  ".join(rouges))
    dossier = FILE / f"{jour}-{slug}"
    if dossier.exists():
        shutil.rmtree(dossier)
    construire(source, apercu=False, destination=dossier / "page.html")
    shutil.move(str(BLOG / "assets" / "og" / f"{slug}.jpg"), dossier / "og.jpg")
    a, m, j = jour.split("-")
    entree = {
        "slug": slug, "href": meta.get("adresse", f"/blog/{slug}"), "title": meta["h1"], "excerpt": meta["description"],
        "image": f"/blog/assets/og/{slug}.jpg", "image_alt": f"{meta['og_kicker']} : {meta['og_titre']}",
        "date": f"{j}/{m}/{a}", "date_iso": jour, "heure_utc": HEURE_UTC, "reading": meta["lecture"],
        "author": "K. Stéphane", "category": meta["categorie"], "fiche": meta.get("fiche"),
        "anciennes_adresses": meta.get("anciennes_adresses", []),
        "controles": resultats,
    }
    (dossier / "entree.json").write_text(json.dumps(entree, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sauvegarde = FILE.parent / f"_{slug}.avant-refonte.html"
    if sauvegarde.exists():  # refonte : l'ancienne version reste en ligne jusqu'au jour de parution
        shutil.move(str(sauvegarde), apercu)
    else:
        apercu.unlink(missing_ok=True)
    return dossier


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("source", type=Path)
    p.add_argument("--date", help="AAAA-MM-JJ (lundi, mercredi ou vendredi)")
    p.add_argument("--port", type=int, default=8842)
    args = p.parse_args()
    jour = args.date or prochain_creneau_libre(date.today()).isoformat()
    if date.fromisoformat(jour).weekday() not in (0, 2, 4):
        print("Erreur : la date doit tomber un lundi, un mercredi ou un vendredi", file=sys.stderr)
        return 1
    if jour in dates_prises():
        print(f"Erreur : le créneau {jour} est déjà pris", file=sys.stderr)
        return 1
    try:
        dossier = mettre_en_file(args.source.resolve(), jour, args.port)
    except ValueError as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 1
    print(f"en file : {dossier.relative_to(BLOG.parent)} (parution {jour} à {HEURE_UTC} UTC)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
