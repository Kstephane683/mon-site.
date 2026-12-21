#!/usr/bin/env python3
"""Génère l'image de partage fixe (1200 × 630, JPEG < 300 Ko) d'un article.

Supporte deux modes selon les métadonnées de blog/_sources/<slug>.md :
- Mode standard (.ilx) : rend blog/_templates/og.html avec l'illustration SVG ;
- Mode documentaire Phase B (og_mode = "documentaire") : compose une image 1200 × 630
  sur fond #0B1426 avec photographie brute, dégradé scrim, filet or, Crimson Text et Inter.
"""
from __future__ import annotations

import argparse
import base64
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


def _page_documentaire(meta: dict) -> str:
    photo_rel = meta.get("photo_source", "")
    photo_path = RACINE / photo_rel.lstrip("/") if photo_rel.startswith("/") else Path(photo_rel)
    if not photo_path.exists():
        raise FileNotFoundError(f"photo_source introuvable : {photo_path}")
    b64 = base64.b64encode(photo_path.read_bytes()).decode("ascii")
    kicker = html.escape(meta.get("og_kicker", meta.get("categorie", "PUBLICITÉ META")))
    badge = html.escape(meta.get("og_badge", "DÉCRYPTAGE TERRAIN"))
    titre = html.escape(meta.get("og_titre", meta.get("h1", "")))
    sous_titre = html.escape(meta.get("og_sub", meta.get("description", "")))
    proof_k = html.escape(meta.get("og_proof_label", "EPERFORMANCE · ANALYSE"))
    proof_v = html.escape(meta.get("og_proof_value", "Chiffres vérifiés · Méthode d'exécution"))

    return f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"/>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  html,body{{width:1200px;height:630px;overflow:hidden;background:#0B1426;color:#F7F5F0;font-family:Inter,'DM Sans',system-ui,sans-serif;position:relative}}
  .bg{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center center;filter:contrast(1.04) saturate(0.98)}}
  .scrim{{position:absolute;inset:0;background:
    linear-gradient(90deg, rgba(11,20,38,.97) 0%, rgba(11,20,38,.92) 40%, rgba(11,20,38,.60) 62%, rgba(11,20,38,.12) 86%, rgba(11,20,38,0) 100%),
    linear-gradient(180deg, rgba(11,20,38,.32) 0%, rgba(11,20,38,0) 26%, rgba(11,20,38,.14) 72%, rgba(11,20,38,.74) 100%)}}
  .gold-rule{{position:absolute;top:0;left:0;right:0;height:6px;background:linear-gradient(90deg,#DFB75F 0%,#F3D78C 52%,rgba(223,183,95,.25) 100%)}}
  .wrap{{position:relative;z-index:2;width:675px;height:100%;padding:44px 40px 42px 52px;display:flex;flex-direction:column;justify-content:space-between}}
  .top-meta{{display:flex;align-items:center;gap:12px;flex-wrap:wrap}}
  .kicker{{font-size:12.5px;font-weight:800;letter-spacing:.11em;color:#DFB75F;text-transform:uppercase}}
  .badge{{padding:5px 12px;border-radius:99px;background:rgba(223,183,95,.16);border:1px solid rgba(223,183,95,.48);color:#F6DE9D;font-size:11.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase}}
  .mid{{margin:auto 0;padding:8px 0}}
  .accent-bar{{width:56px;height:3px;border-radius:2px;background:#DFB75F;margin-bottom:16px}}
  h1{{font-family:'Crimson Text','Cormorant Garamond',Georgia,serif;font-weight:700;font-size:50px;line-height:1.05;letter-spacing:-.015em;color:#FFFFFF;text-shadow:0 2px 18px rgba(0,0,0,.35);margin-bottom:14px}}
  .sub{{font-size:18.5px;line-height:1.42;font-weight:500;color:rgba(247,245,240,.9);max-width:560px}}
  .proof{{display:inline-flex;flex-direction:column;gap:4px;padding:12px 16px;border-radius:12px;background:rgba(11,20,38,.88);border:1px solid rgba(223,183,95,.45);max-width:560px}}
  .proof-k{{font-size:11px;font-weight:800;letter-spacing:.10em;text-transform:uppercase;color:#DFB75F}}
  .proof-v{{font-size:15.5px;font-weight:700;color:#FFFFFF}}
</style></head>
<body>
  <img class="bg" src="data:image/jpeg;base64,{b64}" alt=""/>
  <div class="scrim"></div>
  <div class="gold-rule"></div>
  <div class="wrap">
    <div class="top-meta"><span class="kicker">{kicker}</span><span class="badge">{badge}</span></div>
    <div class="mid"><div class="accent-bar"></div><h1>{titre}</h1><p class="sub">{sous_titre}</p></div>
    <div class="proof"><span class="proof-k">{proof_k}</span><span class="proof-v">{proof_v}</span></div>
  </div>
</body></html>"""


def generer(slug: str, port: int) -> Path:
    meta = meta_article(slug)
    if meta.get("og_mode") == "documentaire":
        page = _page_documentaire(meta)
    else:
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
