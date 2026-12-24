#!/usr/bin/env python3
"""Construit un article du blog à partir de sa source (blog/_sources/<slug>.md).

Usage :
    python3 blog/_moteur/construire.py blog/_sources/prix-publicite-facebook.md --apercu
    python3 blog/_moteur/construire.py blog/_sources/prix-publicite-facebook.md

--apercu : page en « noindex » (prévisualisation, porte B). Sans ce drapeau, la page
est indexable ; la publication (sitemap, index du blog) est faite par publier.py.

L'en-tête et le pied de page sont repris du gabarit existant (blog/_article-template.html),
la bannière de consentement de index.html : ces fichiers communs ne sont pas modifiés.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from bs4 import BeautifulSoup

RACINE = Path(__file__).resolve().parents[2]
BLOG = RACINE / "blog"
MOTEUR = BLOG / "_moteur"
GABARITS = BLOG / "_templates"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


def lire_source(chemin: Path) -> tuple[dict, str]:
    texte = chemin.read_text(encoding="utf-8")
    m = re.match(r"---json\n(.*?)\n---\n(.*)", texte, re.S)
    if not m:
        raise ValueError(f"{chemin} : en-tête ---json manquant")
    return json.loads(m.group(1)), m.group(2)


def reglages() -> dict:
    return json.loads((MOTEUR / "reglages.json").read_text(encoding="utf-8"))


def ancre(texte: str) -> str:
    t = re.sub(r"[^\w\s-]", "", texte.lower(), flags=re.U)
    return re.sub(r"\s+", "-", t.strip())[:60].strip("-")


def en_ligne(texte: str) -> str:
    t = html.escape(texte, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)\*", r"<em>\1</em>", t)

    def lien(m: re.Match) -> str:
        url = m.group(2)
        externe = url.startswith("http")
        attrs = ' rel="noopener" target="_blank"' if externe else ""
        return f'<a href="{html.escape(url)}"{attrs}>{m.group(1)}</a>'

    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lien, t)


def url_cta(cfg: dict, slug: str, position: str) -> str:
    params = urlencode({"utm_source": "blog", "utm_medium": "article",
                        "utm_campaign": slug, "utm_content": position})
    return f"{cfg['blog_cta_url']}?{params}"


def bloc_cta(cfg: dict, meta: dict, position: str) -> str:
    """Un seul bouton, une seule destination par article (3 positions).

    Mode « suivant » (avant l'ouverture d'academy) : lien interne vers l'article le plus proche.
    Mode « url » : blog_cta_url (https://academy.eperformance.pro/essai) avec UTM. Jamais de lien WhatsApp.
    """
    if cfg["cta_mode"] == "suivant":
        suivant = meta["suivant"]
        cible, libelle = suivant["url"], cfg["cta_label_suivant"]
        texte = f"<p>À lire ensuite : {html.escape(suivant['titre'])}</p>"
    else:
        cible, libelle = url_cta(cfg, meta["slug"], position), cfg["cta_label"]
        texte = f"<p>{html.escape(cfg['cta_texte'])}</p>"
    if position == "haut":
        texte = ""
    return (f'<div class="cta-bloc cta-{position}">{texte}'
            f'<a class="btn btn-primary" data-blog-cta="{position}" href="{html.escape(cible)}" '
            f'rel="noopener" target="_blank">{html.escape(libelle)}</a></div>')


def tableau(lignes: list[str]) -> str:
    rangs = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lignes if l.strip()]
    tete = "".join(f"<th scope=\"col\">{en_ligne(c)}</th>" for c in rangs[0])
    corps = "".join("<tr>" + "".join(f"<td>{en_ligne(c)}</td>" for c in r) + "</tr>" for r in rangs[1:])
    return (f'<div class="article-table-wrap"><table class="article-table"><thead><tr>{tete}</tr></thead>'
            f"<tbody>{corps}</tbody></table></div>")


def faq(lignes: list[str]) -> tuple[str, list[tuple[str, str]]]:
    paires, q = [], None
    for l in lignes:
        if l.startswith("? "):
            q = l[2:].strip()
        elif l.strip() and q:
            paires.append((q, l.strip()))
            q = None
    items = "".join(f"<details><summary>{en_ligne(q)}</summary><p>{en_ligne(r)}</p></details>" for q, r in paires)
    return f'<section class="faq"><h2 id="questions">Vos questions</h2>{items}</section>', paires


def convertir(corps: str, meta: dict, cfg: dict) -> tuple[str, list[tuple[str, str]], list[tuple[str, str]]]:
    """Renvoie (html, titres H2 [(ancre, texte)], faq [(question, réponse)])."""
    sortie, h2s, paires = [], [], []
    lignes = corps.splitlines()
    i = 0
    paragraphe: list[str] = []

    def vider() -> None:
        if paragraphe:
            texte = " ".join(paragraphe)
            if texte.startswith("*") and texte.endswith("*") and not texte.startswith("**"):
                sortie.append(f'<p class="note-exemple">{en_ligne(texte)}</p>')
            else:
                sortie.append(f"<p>{en_ligne(texte)}</p>")
            paragraphe.clear()

    while i < len(lignes):
        l = lignes[i]
        if l.startswith(":::"):
            vider()
            nom, *arg = l[3:].split()
            contenu = []
            i += 1
            while i < len(lignes) and lignes[i].strip() != ":::":
                contenu.append(lignes[i])
                i += 1
            if nom == "verdict":
                sortie.append(f'<div class="verdict"><span class="verdict-label">La réponse courte</span>'
                              f'<p>{en_ligne(" ".join(contenu))}</p></div>')
            elif nom == "cta":
                sortie.append(bloc_cta(cfg, meta, arg[0] if arg else "fin"))
            elif nom == "sommaire":
                sortie.append("{{SOMMAIRE}}")
            elif nom == "tableau":
                sortie.append(tableau(contenu))
            elif nom == "formule":
                sortie.append(f'<p class="formule">{en_ligne(" ".join(contenu))}</p>')
            elif nom == "illustration":
                sortie.append((GABARITS / "illustrations" / f"{meta['illustration']}.html").read_text(encoding="utf-8"))
            elif nom == "figure":
                parts = [p.strip() for p in " ".join(contenu).split("|")]
                src_img = parts[0]
                alt_img = parts[1] if len(parts) > 1 else meta.get("h1", "")
                cap_img = parts[2] if len(parts) > 2 else ""
                w_img = parts[3] if len(parts) > 3 else "1200"
                h_img = parts[4] if len(parts) > 4 else "675"
                cap_tag = f"<figcaption>{en_ligne(cap_img)}</figcaption>" if cap_img else ""
                sortie.append(
                    f'<figure class="article-figure"><img src="{html.escape(src_img)}" '
                    f'alt="{html.escape(alt_img, quote=True)}" width="{html.escape(w_img)}" '
                    f'height="{html.escape(h_img)}" loading="lazy" decoding="async" fetchpriority="low"/>{cap_tag}</figure>'
                )
            elif nom == "faq":
                bloc, paires = faq(contenu)
                h2s.append(("questions", "Vos questions"))
                sortie.append(bloc)
            elif nom == "retenir":
                items = "".join(f"<li>{en_ligne(x[2:])}</li>" for x in contenu if x.startswith("- "))
                sortie.append(f'<aside class="retenir"><h2>À retenir</h2><ul>{items}</ul></aside>')
            else:
                raise ValueError(f"bloc inconnu : {nom}")
        elif l.startswith("## "):
            vider()
            titre = l[3:].strip()
            a = ancre(titre)
            h2s.append((a, titre))
            sortie.append(f'<h2 id="{a}">{en_ligne(titre)}</h2>')
        elif l.startswith("- "):
            vider()
            items = []
            while i < len(lignes) and lignes[i].startswith("- "):
                items.append(f"<li>{en_ligne(lignes[i][2:])}</li>")
                i += 1
            sortie.append(f"<ul>{''.join(items)}</ul>")
            continue
        elif not l.strip():
            vider()
        else:
            paragraphe.append(l.strip())
        i += 1
    vider()

    sommaire = "".join(f'<li><a href="#{a}">{en_ligne(t)}</a></li>' for a, t in h2s)
    html_corps = "\n".join(sortie).replace(
        "{{SOMMAIRE}}", f'<nav class="sommaire" aria-label="Sommaire"><h2>Dans cet article</h2><ol>{sommaire}</ol></nav>')
    sources = "".join(f'<li><a href="{html.escape(s["url"])}" rel="noopener" target="_blank">{html.escape(s["titre"])}</a></li>'
                      for s in meta.get("sources", []))
    if sources:
        html_corps += f'\n<section class="sources"><h2>Sources</h2><ul>{sources}</ul></section>'
    return html_corps, h2s, paires


def jsonld(meta: dict, cfg: dict, paires: list[tuple[str, str]], canonique: str, image: str) -> str:
    auteur = {"@type": "Person", "name": cfg["auteur"]["nom"], "url": cfg["auteur"]["url"],
              "sameAs": [cfg["auteur"]["linkedin"]]}
    sans_liens = lambda t: re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t).replace("**", "")
    graphe = [
        {"@type": "BlogPosting", "headline": meta["h1"], "description": meta["description"],
         "image": image, "datePublished": meta["date_publication"], "dateModified": meta["date_modification"],
         "author": auteur, "publisher": {"@type": "Organization", "name": cfg["marque"], "url": cfg["site"]},
         "mainEntityOfPage": canonique, "inLanguage": "fr", "keywords": [meta["mot_cle"], *meta.get("mots_cles_secondaires", [])]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": cfg["site"] + "/"},
            {"@type": "ListItem", "position": 2, "name": "Journal", "item": cfg["site"] + "/blog/"},
            {"@type": "ListItem", "position": 3, "name": meta["h1"], "item": canonique}]},
        auteur,
    ]
    if paires:
        graphe.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": sans_liens(r)}}
            for q, r in paires]})
    return json.dumps({"@context": "https://schema.org", "@graph": graphe}, ensure_ascii=False).replace("</", "<\\/")


def banniere_consentement() -> str:
    """Bannière de consentement v5.1 reprise de index.html (#cookieBanner)."""
    accueil = BeautifulSoup((RACINE / "index.html").read_text(encoding="utf-8"), "html.parser")
    consent = accueil.find("aside", id="cookieBanner") or accueil.find("div", id="cookieBanner") or accueil.find("div", id="consent-banner")
    if consent is None:
        raise ValueError("bannière #cookieBanner introuvable dans index.html")
    consent.name = "div"  # role="dialog" interdit sur <aside> par ARIA/axe
    for a in consent.find_all("a", href=True):
        if not a["href"].startswith(("/", "http", "#", "mailto:")):
            a["href"] = "/" + a["href"]
    return str(consent)


def habillage() -> dict:
    """En-tête et pied propres au blog (sans « Diagnostic gratuit », sans WhatsApp)."""
    return {"HEADER": (GABARITS / "entete.html").read_text(encoding="utf-8").strip(),
            "FOOTER": (GABARITS / "pied.html").read_text(encoding="utf-8").strip(),
            "CONSENT": banniere_consentement()}


def construire(source: Path, apercu: bool, destination: Path | None = None) -> Path:
    """Construit la page ; `destination` remplace blog/<slug>.html (file d'attente)."""
    meta, corps = lire_source(source)
    cfg = reglages()
    slug = meta["slug"]
    canonique = cfg["site"] + meta.get("adresse", f"/blog/{slug}")  # « adresse » : refonte à une adresse conservée
    image = f"{cfg['site']}/blog/assets/og/{slug}.jpg"
    corps_html, _, paires = convertir(corps, meta, cfg)
    d = date.fromisoformat(meta["date_publication"])
    valeurs = {
        "TITLE": meta["title"], "DESCRIPTION": meta["description"], "CANONICAL": canonique,
        "ROBOTS": "noindex,nofollow" if apercu else "index,follow,max-image-preview:large",
        "AUTHOR": cfg["auteur"]["nom"], "AUTHOR_URL": cfg["auteur"]["url"],
        "AUTHOR_PATH": "/blog/auteur/k-stephane", "OG_TITLE": meta["h1"], "OG_IMAGE": image,
        "OG_IMAGE_ALT": f"{meta['og_kicker']} : {meta['og_titre']}", "DATE_PUB": meta["date_publication"],
        "DATE_MOD": meta["date_modification"], "DATE_FR": f"{d.day} {MOIS[d.month - 1]} {d.year}",
        "SLUG": slug, "INTENTION": meta["intention"], "CATEGORY": meta["categorie"], "H1": meta["h1"],
        "READING": meta["lecture"],
    }
    page = (GABARITS / "article.html").read_text(encoding="utf-8")
    for cle, val in valeurs.items():
        page = page.replace("{{" + cle + "}}", html.escape(val, quote=True))
    for cle, val in {**habillage(), "BODY": corps_html,
                     "JSONLD": jsonld(meta, cfg, paires, canonique, image)}.items():
        page = page.replace("{{" + cle + "}}", val)
    if apercu:  # pas de mesure sur les aperçus : les contrôles locaux ne doivent pas compter de fausses vues
        page = page.replace('<html lang="fr" data-theme="light">', '<html lang="fr" data-theme="light" data-no-analytics="1">', 1)
        page = re.sub(r'<script[^>]*analytics\.eperformance\.pro[^>]*></script>\n?', "", page)
    reste = re.findall(r"\{\{[A-Z_]+\}\}", page)
    if reste:
        raise ValueError(f"espaces réservés non remplis : {reste}")
    sortie = destination or BLOG / f"{slug}.html"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(page, encoding="utf-8")
    return sortie


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("source", type=Path)
    p.add_argument("--apercu", action="store_true", help="page en noindex (prévisualisation)")
    args = p.parse_args()
    try:
        print(construire(args.source.resolve(), args.apercu).relative_to(RACINE))
    except (ValueError, FileNotFoundError, KeyError) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
