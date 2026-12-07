#!/usr/bin/env python3
"""Génère l'image de partage fixe (1200 × 630, JPEG < 300 Ko) d'un article.

Usage :
    python3 blog/_moteur/og.py prix-publicite-facebook [--port 8842]

Rend blog/_templates/og.html (titre + image clé de l'illustration, sans animation)
avec Chrome sans interface, puis compresse en JPEG : blog/assets/og/<slug>.jpg.
Les réseaux (Facebook, LinkedIn, WhatsApp) n'affichent pas d'animation : cette image
fixe est celle de og:image et twitter:image.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
BLOG = RACINE / "blog"
GABARITS = BLOG / "_templates"
SORTIE = BLOG / "assets" / "og"
LARGEUR, HAUTEUR, POIDS_MAX = 1200, 630, 300 * 1024


def meta_article(slug: str) -> dict:
    src = (BLOG / "_sources" / f"{slug}.md").read_text(encoding="utf-8")
    return json.loads(re.match(r"---json\n(.*?)\n---\n", src, re.S).group(1))


def generer(slug: str, port: int) -> Path:
    meta = meta_article(slug)
    page = (GABARITS / "og.html").read_text(encoding="utf-8")
    illustration = (GABARITS / "illustrations" / f"{meta['illustration']}.html").read_text(encoding="utf-8")
    page = (page.replace("{{KICKER}}", html.escape(meta["og_kicker"]))
                .replace("{{TITRE}}", html.escape(meta["og_titre"]))
                .replace("{{ILLUSTRATION}}", illustration))
    SORTIE.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=BLOG, delete=False, encoding="utf-8") as tmp:
        tmp.write(page)
    tmp_html = Path(tmp.name)
    png = SORTIE / f"{slug}.png"
    try:
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--window-size={LARGEUR},{HAUTEUR}", "--force-prefers-reduced-motion",
                        "--virtual-time-budget=4000", f"--screenshot={png}",
                        f"http://127.0.0.1:{port}/blog/{tmp_html.name}"],
                       capture_output=True, timeout=90, check=True)
    finally:
        tmp_html.unlink(missing_ok=True)
    jpg = SORTIE / f"{slug}.jpg"
    with Image.open(png) as im:
        image = im.convert("RGB")
        if image.size != (LARGEUR, HAUTEUR):
            image = image.crop((0, 0, LARGEUR, HAUTEUR))
        for qualite in (88, 82, 76, 70, 62):
            image.save(jpg, "JPEG", quality=qualite, optimize=True, progressive=True)
            if jpg.stat().st_size < POIDS_MAX:
                break
    png.unlink(missing_ok=True)
    if jpg.stat().st_size >= POIDS_MAX:
        raise ValueError(f"image OG trop lourde : {jpg.stat().st_size // 1024} Ko")
    return jpg


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("slug")
    p.add_argument("--port", type=int, default=8842, help="port du serveur local qui sert le dépôt")
    args = p.parse_args()
    try:
        jpg = generer(args.slug, args.port)
    except (subprocess.CalledProcessError, ValueError, FileNotFoundError) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 1
    with Image.open(jpg) as im:
        print(f"{jpg.relative_to(RACINE)} : {im.size[0]}×{im.size[1]}, {jpg.stat().st_size // 1024} Ko")
    return 0


if __name__ == "__main__":
    sys.exit(main())
