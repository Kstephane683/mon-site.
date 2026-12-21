#!/usr/bin/env python3
"""Publie l'article du jour depuis la file d'attente (consigne blog 4, §1.2 à §1.4).

Usage :
    python3 blog/_moteur/publier.py [--date AAAA-MM-JJ]

- BLOG_PAUSE (variable d'environnement : 1, true, oui) : arrêt immédiat, rien n'est publié.
- Verrou : un article déjà en ligne (page indexable dans blog/) n'est jamais republié ;
  le premier mécanisme qui passe (workflow GitHub ou secours local) publie, l'autre ne fait rien.
- Contrôles statiques (2, 3, 5, 6, 9) relancés : s'ils sont rouges, l'article est reporté au créneau suivant.
- Code de sortie : 0 (publié ou rien à faire), 2 (reporté), 1 (erreur).
- Écrit dans $GITHUB_OUTPUT : publie=<slug>, url=<adresse>, file=<articles restants>.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controles  # noqa: E402
import pages  # noqa: E402
from a_paraitre import dater_source  # noqa: E402
from construire import BLOG, construire  # noqa: E402
from file_attente import FILE, TAMPON_MIN_ALERTE, elements, entree, notifier, prochain_creneau_libre  # noqa: E402

CHAMPS_INDEX = ("slug", "href", "title", "excerpt", "image", "image_alt", "date", "date_iso", "reading", "author", "category")


def en_pause() -> bool:
    return os.environ.get("BLOG_PAUSE", "").strip().lower() in {"1", "true", "oui", "yes", "on"}


def sortie_github(**valeurs: str) -> None:
    chemin = os.environ.get("GITHUB_OUTPUT")
    if chemin:
        with open(chemin, "a", encoding="utf-8") as f:
            for cle, val in valeurs.items():
                f.write(f"{cle}={val}\n")


def deja_en_ligne(page: Path, nouvelle: Path) -> bool:
    """Verrou : la version en file est déjà celle en ligne (une refonte remplace une page différente)."""
    return page.exists() and page.read_bytes() == nouvelle.read_bytes()


def reporter(dossier: Path, e: dict, jour: date, raison: str) -> int:
    nouveau = prochain_creneau_libre(jour).isoformat()
    source = BLOG / "_sources" / f"{e['slug']}.md"
    dater_source(source, nouveau)
    cible = FILE / f"{nouveau}-{e['slug']}"
    dossier.rename(cible)
    construire(source, apercu=False, destination=cible / "page.html")
    a, m, j = nouveau.split("-")
    e.update({"date_iso": nouveau, "date": f"{j}/{m}/{a}"})
    (cible / "entree.json").write_text(json.dumps(e, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    notifier(f"Article bloqué : {e['title']}\n{raison}\nReporté au {nouveau}.")
    sortie_github(publie="", reporte=e["slug"], file=str(len(elements())))
    return 2


def verifier_tampon() -> int:
    n = len(elements())
    if n < TAMPON_MIN_ALERTE:
        notifier(f"File d'attente basse : {n} article(s) prêt(s) (minimum {TAMPON_MIN_ALERTE}, objectif 6).")
    return n


def publier(jour: date) -> int:
    if en_pause():
        print("BLOG_PAUSE actif : aucune publication.")
        sortie_github(publie="", pause="1")
        return 0
    maintenant = datetime.now(timezone.utc)

    def du(e: dict) -> bool:
        """Dû si sa date est passée, ou si c'est aujourd'hui et que l'heure prévue (UTC) est atteinte."""
        if e["date_iso"] < jour.isoformat():
            return True
        if e["date_iso"] > jour.isoformat():
            return False
        if jour != maintenant.date():  # date simulée (--date) : l'heure n'est pas vérifiée
            return True
        return maintenant.strftime("%H:%M") >= e.get("heure_utc", "07:00")

    dus = [d for d in elements() if du(entree(d))]
    if not dus:
        print(f"Rien à publier le {jour}.")
        sortie_github(publie="", file=str(verifier_tampon()))
        return 0
    dossier = dus[0]
    e = entree(dossier)
    slug = e["slug"]
    page = BLOG / f"{slug}.html"
    image = BLOG / "assets" / "og" / f"{slug}.jpg"
    if deja_en_ligne(page, dossier / "page.html"):
        shutil.rmtree(dossier)
        print(f"{slug} est déjà en ligne : rien à faire (verrou).")
        sortie_github(publie="", file=str(len(elements())))
        return 0
    shutil.copy2(dossier / "page.html", page)
    image.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dossier / "og.jpg", image)
    resultats = controles.statiques(slug, page)
    rouges = [f"contrôle n° {r['numero']} ({r['nom']}) : {r['detail']}" for r in resultats if r["statut"] != "OK"]
    if rouges:
        page.unlink()
        image.unlink()
        return reporter(dossier, e, jour, "\n".join(rouges))
    articles = [a for a in pages.lire_articles() if a["slug"] != slug]
    articles.append({k: e[k] for k in CHAMPS_INDEX})
    pages.ecrire_articles(articles)
    pages.rendre_index()
    pages.rendre_auteur()
    pages.maj_sitemap()
    reseaux_src = dossier / "reseaux"
    reseaux_racine = BLOG / "_reseaux"
    if reseaux_racine.exists():
        shutil.rmtree(reseaux_racine)
    if reseaux_src.exists():
        reseaux_dst = reseaux_racine / slug
        reseaux_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(reseaux_src), str(reseaux_dst))
    shutil.rmtree(dossier)
    url = f"{pages.SITE}/blog/{slug}"
    restants = verifier_tampon()
    print(f"publié : {url} ({restants} article(s) en file)")
    sortie_github(publie=slug, url=url, file=str(restants))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--date", help="AAAA-MM-JJ (par défaut : aujourd'hui, UTC)")
    args = p.parse_args()
    jour = date.fromisoformat(args.date) if args.date else datetime.now(timezone.utc).date()
    try:
        return publier(jour)
    except (OSError, ValueError, KeyError) as e:
        notifier(f"Erreur de publication : {type(e).__name__} : {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
