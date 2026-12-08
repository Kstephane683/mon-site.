#!/usr/bin/env python3
"""Migration unique des anciennes pages du blog vers le gabarit neuf (consigne blog 4, §2 à §4, 8 déc. 2026).

- en-tête et pied du blog (sans « Diagnostic gratuit », sans WhatsApp) ;
- bannière de consentement + consent.js + tracking.js (contrôle verifier-blocs-critiques.py) ;
- ancien bouton « diagnostic » remplacé par « Lire l'article suivant » ;
- combien-coute-formation-meta-ads.html : plus aucun prix ni offre ePerformance (en attendant A9) ;
- articles.json, blog/index.html et sitemap (retrait de decision-avant-campagne.html).

Usage : python3 blog/_moteur/migrer_anciens.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Tag

sys.path.insert(0, str(Path(__file__).resolve().parent))
from construire import BLOG, banniere_consentement, habillage  # noqa: E402
import pages  # noqa: E402

SUIVANTS = {
    "erreurs-campagne-meta-ads": ("/blog/decision-avant-campagne-publicitaire.html", "Campagne publicitaire : six conditions, trois règles d'arrêt"),
    "decision-avant-campagne-publicitaire": ("/blog/erreurs-campagne-meta-ads.html", "Campagne Meta Ads sans résultats : 6 erreurs à vérifier"),
    "combien-coute-formation-meta-ads": ("/blog/erreurs-campagne-meta-ads.html", "Campagne Meta Ads sans résultats : 6 erreurs à vérifier"),
    "diagnostic-avant-campagne": ("/blog/decision-avant-campagne-publicitaire.html", "Campagne publicitaire : six conditions, trois règles d'arrêt"),
}
NOUVELLE_DESCRIPTION = ("Combien coûte une formation Meta Ads ? Deux calculs avec vos chiffres pour savoir "
                        "si elle sera rentable, et sept questions à poser avant de payer.")


def fragment(code: str) -> Tag:
    return BeautifulSoup(code, "html.parser").find()


def bouton_suivant(slug: str) -> str:
    url, titre = SUIVANTS[slug]
    return (f'<div class="cta-bloc cta-fin"><p>À lire ensuite : {titre}</p>'
            f'<a class="btn btn-gold" data-blog-cta="fin" href="{url}">Lire l\'article suivant</a></div>')


def habiller(soup: BeautifulSoup, slug: str | None) -> None:
    h = habillage()
    soup.find("header", class_="site-header").replace_with(fragment(h["HEADER"]))
    soup.find("footer", class_="site-footer").replace_with(fragment(h["FOOTER"]))
    if not soup.find("div", id="consent-banner"):
        soup.find("footer", class_="site-footer").insert_after(fragment(banniere_consentement()))
    tete = soup.find("head")
    if not tete.find("link", href="/blog/article-v2.css"):
        tete.find("link", href="/blog/blog.css").insert_after(fragment('<link href="/blog/article-v2.css" rel="stylesheet"/>'))
    corps = soup.find("body")
    for src in ("/assets/js/consent.js", "/assets/js/tracking.js"):
        if not soup.find("script", src=src):
            corps.append(fragment(f'<script defer="" src="{src}"></script>'))
    if slug:
        ancien = soup.find("div", class_="article-cta")
        if ancien:
            ancien.replace_with(fragment(bouton_suivant(slug)))


def neutraliser_prix(soup: BeautifulSoup) -> None:
    """Retire de l'article « formation » tout prix et toute offre ePerformance (consigne blog 4, §3)."""
    for nom in ("description", "twitter:description"):
        m = soup.find("meta", attrs={"name": nom})
        if m:
            m["content"] = NOUVELLE_DESCRIPTION
    m = soup.find("meta", property="og:description")
    if m:
        m["content"] = NOUVELLE_DESCRIPTION
    lead = soup.select_one(".article-head .lead")
    if lead:
        lead.string = NOUVELLE_DESCRIPTION
    for script in soup.find_all("script", type="application/ld+json"):
        donnees = json.loads(script.string)
        noeuds = donnees if isinstance(donnees, list) else [donnees]
        garder = [n for n in noeuds if n.get("@type") != "FAQPage"]
        for n in garder:
            if n.get("@type") == "Article":
                n["description"] = NOUVELLE_DESCRIPTION
        script.string = json.dumps(garder, ensure_ascii=False)

    corps = soup.select_one(".article-body")

    def retirer_section(titre: str) -> None:
        h2 = next(h for h in corps.find_all("h2") if h.get_text(strip=True).startswith(titre))
        suite = []
        for frere in h2.next_siblings:
            if isinstance(frere, Tag) and frere.name == "h2":
                break
            suite.append(frere)
        for el in [h2, *suite]:
            el.extract()

    retirer_section("Trois prix publics")
    retirer_section("Les trois parcours")
    retirer_section("Questions fréquentes")
    for p in corps.find_all("p"):
        if p.get_text(strip=True).startswith("!"):
            p.decompose()

    def remplacer(debut: str, nouveau: str) -> None:
        el = next(e for e in corps.find_all(["p", "li"]) if e.get_text(" ", strip=True).startswith(debut))
        el.clear()
        el.append(BeautifulSoup(nouveau, "html.parser"))

    remplacer("Le prix d'une formation Meta Ads se lit",
              "Le prix d'une formation Meta Ads varie selon le format, la durée et l'accompagnement. Savoir si elle est rentable "
              "demande deux calculs avec vos propres chiffres, et quelques questions posées avant de payer.")
    remplacer("Une formation est rentable quand",
              "Une formation est rentable quand ce qu'elle vous fait gagner dépasse son prix, sur une période fixée à l'avance. "
              "Deux façons de le calculer.")
    remplacer("La première est le seuil en ventes",
              "La première est le seuil en ventes. Divisez le prix par votre marge nette par vente : vous obtenez le nombre de "
              "ventes supplémentaires nécessaires pour rembourser la formation. Pour une formation à 100 000 FCFA "
              "(montant pris pour l'exemple) :")
    remplacer("Si votre marge est de 25 000 FCFA",
              "Si votre marge est de 25 000 FCFA et que 4 ventes en trois mois vous paraissent hors d'atteinte, la formation "
              "se planifie plus tard, une fois la marge consolidée.")
    next(e for e in corps.find_all("p") if e.get_text(" ", strip=True).startswith("La deuxième est la comparaison")).decompose()
    remplacer("La troisième est le coût de votre temps",
              "La deuxième est le coût de votre temps. Six heures de séances, plus deux à quatre heures de pratique par séance. "
              "Si votre heure vaut 15 000 FCFA, la formation de l'exemple coûte en réalité 100 000 FCFA plus une quinzaine "
              "d'heures, soit environ 325 000 FCFA de valeur mobilisée. Ce montant ne se paie pas en argent, mais il se décide.")
    remplacer("Quelles sont les conditions de report",
              "Quelles sont les conditions de report, d'annulation et de remboursement, écrites ? Faites confirmer ces délais "
              "par écrit avant de payer.")
    seuils = {"5 000 FCFA": "20", "10 000 FCFA": "10", "25 000 FCFA": "4", "50 000 FCFA": "2", "100 000 FCFA": "1"}
    for tr in corps.select("table tr"):
        cellules = tr.find_all("td")
        if len(cellules) == 2 and cellules[0].get_text(strip=True) in seuils:
            cellules[1].string = seuils[cellules[0].get_text(strip=True)]
    for p in corps.find_all("p"):
        t = p.get_text(" ", strip=True)
        if t.startswith(("Prix, durées, conditions", "Droit de rétractation", "Conditions de la gestion")):
            p.decompose()


def main() -> int:
    for slug in SUIVANTS:
        page = BLOG / f"{slug}.html"
        soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
        habiller(soup, slug)
        if slug == "combien-coute-formation-meta-ads":
            neutraliser_prix(soup)
        page.write_text(str(soup), encoding="utf-8")
        print("migré :", page.name)
    gabarit = BLOG / "_article-template.html"
    soup = BeautifulSoup(gabarit.read_text(encoding="utf-8"), "html.parser")
    habiller(soup, None)
    gabarit.write_text(str(soup), encoding="utf-8")
    print("migré :", gabarit.name)

    articles = pages.lire_articles()
    for a in articles:
        j, m, an = a["date"].split("/")
        a["date_iso"] = f"{an}-{m}-{j}"
        if a["slug"] == "combien-coute-formation-meta-ads":
            a["excerpt"] = NOUVELLE_DESCRIPTION
            a["image_alt"] = "Combien coûte une formation Meta Ads : les calculs à faire avant de payer"
            a["date_modif"] = "2026-12-08"
    pages.ecrire_articles(articles)
    pages.rendre_index()
    pages.maj_sitemap(retirer=["https://eperformance.pro/blog/decision-avant-campagne.html"])
    print("articles.json, index.html et sitemap.xml mis à jour")
    return 0


if __name__ == "__main__":
    sys.exit(main())
