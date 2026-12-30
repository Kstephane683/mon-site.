"""Pages communes du blog : index (blog/index.html) et sitemap, générés depuis blog/articles.json.

articles.json : liste d'objets {slug, title, excerpt, image, image_alt, date (JJ/MM/AAAA),
date_iso (AAAA-MM-JJ), reading, author, category, href (facultatif)}. Le plus récent en premier.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from construire import BLOG, GABARITS, RACINE, habillage

SITE = "https://eperformance.pro"
ARTICLES = BLOG / "articles.json"
SITEMAP = RACINE / "sitemap.xml"


def lire_articles() -> list[dict]:
    return json.loads(ARTICLES.read_text(encoding="utf-8"))


def ecrire_articles(articles: list[dict]) -> None:
    tries = sorted(articles, key=lambda a: a.get("date_iso", ""), reverse=True)
    ARTICLES.write_text(json.dumps(tries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def href(a: dict) -> str:
    return a.get("href") or f"/blog/{a['slug']}.html"


def carte(a: dict) -> str:
    e = lambda t: html.escape(str(t), quote=True)
    return (f'<article class="post-card"><a class="post-card-media" href="{e(href(a))}"><img alt="{e(a["image_alt"])}" '
            f'height="493" loading="lazy" src="{e(a["image"])}" width="740"/></a><div class="post-card-body">'
            f'<span class="post-cat">{e(a["category"])}</span><h2 class="post-card-title"><a href="{e(href(a))}">{e(a["title"])}</a></h2>'
            f'<p class="post-card-excerpt">{e(a["excerpt"])}</p><div class="post-card-meta"><span>{e(a["date"])}</span>'
            f'<span>{e(a["reading"])}</span><span>Par {e(a["author"])}</span></div></div></article>')


def rendre_index() -> Path:
    articles = lire_articles()
    graphe = {"@context": "https://schema.org", "@type": "Blog", "name": "Journal ePerformance",
              "url": f"{SITE}/blog/", "publisher": {"@type": "Organization", "name": "ePerformance", "url": SITE},
              "blogPost": [{"@type": "BlogPosting", "headline": a["title"], "url": SITE + href(a)} for a in articles]}
    image = next((SITE + a["image"] for a in articles if a["image"].endswith(".jpg")), f"{SITE}/assets/img/og-image.jpg")
    page = (GABARITS / "index.html").read_text(encoding="utf-8")
    valeurs = {**habillage(), "CARTES": "".join(carte(a) for a in articles), "OG_IMAGE": image,
               "JSONLD": json.dumps(graphe, ensure_ascii=False).replace("</", "<\\/")}
    for cle, val in valeurs.items():
        page = page.replace("{{" + cle + "}}", val)
    sortie = BLOG / "index.html"
    sortie.write_text(page, encoding="utf-8")
    return sortie


def rendre_auteur() -> Path:
    """Page auteur /blog/auteur/k-stephane (consigne blog 5, §5), régénérée à chaque publication."""
    cfg = json.loads((BLOG / "_moteur" / "reglages.json").read_text(encoding="utf-8"))
    articles = lire_articles()
    e = lambda t: html.escape(str(t), quote=True)
    liste = "".join(f'<li><a href="{e(href(a))}"><b>{e(a["title"])}</b><time datetime="{e(a.get("date_iso", ""))}">{e(a["date"])}</time></a></li>'
                    for a in articles)
    personne = {"@type": "Person", "name": cfg["auteur"]["nom"], "url": f"{SITE}/blog/auteur/k-stephane",
                "jobTitle": cfg["auteur"]["titre"], "image": SITE + cfg["auteur"]["portrait"],
                "sameAs": [cfg["auteur"]["linkedin"], cfg["auteur"]["linkedin_entreprise"]], "worksFor": {"@type": "Organization", "name": "ePerformance", "url": SITE}}
    graphe = {"@context": "https://schema.org", "@type": "ProfilePage", "mainEntity": personne,
              "url": f"{SITE}/blog/auteur/k-stephane"}
    page = (GABARITS / "auteur.html").read_text(encoding="utf-8")
    for cle, val in {**habillage(), "ARTICLES": liste, "LINKEDIN": e(cfg["auteur"]["linkedin"]), "LINKEDIN_ENTREPRISE": e(cfg["auteur"]["linkedin_entreprise"]),
                     "JSONLD": json.dumps(graphe, ensure_ascii=False).replace("</", "<\\/")}.items():
        page = page.replace("{{" + cle + "}}", val)
    sortie = BLOG / "auteur" / "k-stephane.html"
    sortie.parent.mkdir(exist_ok=True)
    sortie.write_text(page, encoding="utf-8")
    return sortie


def _bloc(loc: str, lastmod: str) -> str:
    return (f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{lastmod}</lastmod>\n"
            f"    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>\n")


def maj_sitemap(retirer: list[str] | None = None) -> None:
    """Met chaque article de articles.json dans le sitemap (lastmod = date_modif ou date_iso) et retire `retirer`."""
    texte = SITEMAP.read_text(encoding="utf-8")
    for loc in retirer or []:
        texte = re.sub(r"\s*<url>\s*<loc>" + re.escape(loc) + r"</loc>.*?</url>", "", texte, flags=re.S)
    articles = lire_articles()
    for a in articles:
        loc = SITE + href(a)
        lastmod = a.get("date_modif") or a.get("date_iso")
        if not lastmod:
            continue
        motif = re.compile(r"<url>\s*<loc>" + re.escape(loc) + r"</loc>.*?</url>", re.S)
        if motif.search(texte):
            texte = re.sub(r"(<loc>" + re.escape(loc) + r"</loc>\s*<lastmod>)[^<]*", r"\g<1>" + lastmod, texte)
        else:
            texte = texte.replace("</urlset>", _bloc(loc, lastmod) + "</urlset>")
    recent = max((a.get("date_modif") or a.get("date_iso") or "" for a in articles), default="")
    if recent:
        texte = re.sub(r"(<loc>" + re.escape(SITE + "/blog/") + r"</loc>\s*<lastmod>)[^<]*", r"\g<1>" + recent, texte)
    SITEMAP.write_text(texte, encoding="utf-8")
