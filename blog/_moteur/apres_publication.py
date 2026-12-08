#!/usr/bin/env python3
"""Après la mise en ligne d'un article : IndexNow et redirections de l'ancien blog (consignes blog 2 §5.3, blog 3 §1).

Usage :
    python3 blog/_moteur/apres_publication.py <slug> [--attendre 300]

1. Attend que la page réponde 200 en ligne (GitHub Pages met 1 à 3 minutes à republier).
2. IndexNow : signale l'article, /blog/ et le sitemap (Bing et les moteurs qui s'appuient sur lui).
3. Cloudflare : pour chaque ancienne adresse de blog.eperformance.pro (champ « anciennes_adresses » de la source),
   ajoute une règle 301 vers l'article AVANT la règle générale (qui renvoie vers /blog/).
   Jeton : CLOUDFLARE_API_TOKEN (environnement ou secret GitHub). Sans jeton, l'étape est sautée et signalée.
L'API Google Indexing n'est pas utilisée (réservée aux offres d'emploi et aux vidéos en direct).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from file_attente import notifier  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
MOTEUR = RACINE / "blog" / "_moteur"
SITE = "https://eperformance.pro"
ZONE = "eperformance.pro"
ZONE_ID = "feb9042444cacc93535dc3230d7b3d28"  # identifiant public de la zone : le jeton n'a besoin que du droit « Single Redirect »
HOTE_ANCIEN = "blog.eperformance.pro"
API_CF = "https://api.cloudflare.com/client/v4"


def requete(url: str, methode: str = "GET", corps: dict | None = None, entetes: dict | None = None) -> tuple[int, dict]:
    donnees = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(url, data=donnees, method=methode,
                                 headers={"Content-Type": "application/json", "User-Agent": "eperformance-blog/1.0",
                                          **(entetes or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            brut = r.read().decode() or "{}"
            return r.status, json.loads(brut) if brut.strip().startswith(("{", "[")) else {}
    except urllib.error.HTTPError as e:
        return e.code, {}


def attendre_en_ligne(url: str, secondes: int) -> bool:
    fin = time.time() + secondes
    while time.time() < fin:
        if requete(url)[0] == 200:
            return True
        time.sleep(15)
    return False


def indexnow(slug: str) -> int:
    cle = json.loads((MOTEUR / "reglages.json").read_text(encoding="utf-8"))["indexnow_cle"]
    corps = {"host": ZONE, "key": cle, "keyLocation": f"{SITE}/{cle}.txt",
             "urlList": [f"{SITE}/blog/{slug}", f"{SITE}/blog/", f"{SITE}/sitemap.xml"]}
    code, _ = requete("https://api.indexnow.org/indexnow", "POST", corps)
    print(f"IndexNow : HTTP {code}")
    return code


def anciennes_adresses(slug: str) -> list[str]:
    src = (RACINE / "blog" / "_sources" / f"{slug}.md").read_text(encoding="utf-8")
    meta = json.loads(re.match(r"---json\n(.*?)\n---\n", src, re.S).group(1))
    chemins = []
    for c in meta.get("anciennes_adresses", []):
        base = c.rstrip("/") + "/"
        chemins += [base, base + "index.html", base.rstrip("/")]
    return chemins


def redirections(slug: str) -> str:
    chemins = anciennes_adresses(slug)
    if not chemins:
        return "aucune ancienne adresse"
    jeton = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not jeton:
        return "jeton Cloudflare absent : règle non posée"
    h = {"Authorization": f"Bearer {jeton}"}
    point = f"{API_CF}/zones/{ZONE_ID}/rulesets/phases/http_request_dynamic_redirect/entrypoint"
    code, jeu = requete(point, entetes=h)
    if code != 200:
        return f"lecture des règles refusée (HTTP {code}) : vérifier le jeton « Single Redirect »"
    regles = [r for r in jeu["result"]["rules"] if r.get("description", "").split(" ")[0] != f"article:{slug}"]
    liste = " ".join(f'"{c}"' for c in chemins)
    nouvelle = {"description": f"article:{slug} — anciennes adresses vers /blog/{slug}",
                "expression": f'(http.host eq "{HOTE_ANCIEN}" and http.request.uri.path in {{{liste}}})',
                "action": "redirect", "enabled": True,
                "action_parameters": {"from_value": {"status_code": 301, "preserve_query_string": False,
                                                     "target_url": {"value": f"{SITE}/blog/{slug}"}}}}
    garder = [{k: r[k] for k in ("description", "expression", "action", "action_parameters", "enabled") if k in r}
              for r in regles]
    code, _ = requete(point, "PUT", {"rules": [nouvelle, *garder]}, h)
    return f"règle 301 posée ({len(chemins)} chemins), HTTP {code}"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("slug")
    p.add_argument("--attendre", type=int, default=300, help="secondes d'attente de la mise en ligne")
    args = p.parse_args()
    url = f"{SITE}/blog/{args.slug}"
    if not attendre_en_ligne(url, args.attendre):
        notifier(f"Article publié dans le dépôt mais pas encore en ligne après {args.attendre} s : {url}")
        return 1
    code = indexnow(args.slug)
    redir = redirections(args.slug)
    print(f"Redirections : {redir}")
    notifier(f"Article publié : {url}\nIndexNow : HTTP {code} ; redirections : {redir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
