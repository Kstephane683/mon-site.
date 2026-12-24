#!/usr/bin/env python3
"""Rapport hebdomadaire du blog, sans session (consigne blog 5, §3) : le dimanche soir, Telegram + fichier.

Usage :
    python3 blog/_moteur/hebdo.py [--jours 7] [--sortie DOSSIER] [--sans-telegram]

Contenu : articles publiés sur la période, file d'attente (taille et prochaines dates), vues des pages du blog
et événements du blog (Umami, API locale). L'indexation (Search Console via OpenSEO) est ajoutée au rapport
lors des séances de travail : elle n'est pas accessible sans session.
Clé Umami : ~/.config/eperformance/umami-api-key (jamais dans le dépôt).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent / "fabrique")]
import en_attente  # noqa: E402
from file_attente import elements, entree, notifier  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
UMAMI = "https://analytics.eperformance.pro/api/websites/bd5f2ffe-76a6-4684-ba41-2f0126648cd6"
CLE = Path.home() / ".config/eperformance/umami-api-key"
SORTIE = Path.home() / "eperformance-chantier/docs/rapports/blog-seo"


def umami(type_: str, jours: int) -> list[dict] | None:
    """Métriques Umami ([{x, y}]) ; None si Umami ne répond pas (le rapport le signale)."""
    if not CLE.exists():
        return None
    fin = int(time.time() * 1000)
    debut = fin - jours * 86400000
    req = urllib.request.Request(f"{UMAMI}/metrics?type={type_}&startAt={debut}&endAt={fin}&limit=100",
                                 headers={"Authorization": f"Bearer {CLE.read_text().strip()}",
                                          "User-Agent": "eperformance-blog-hebdo/1.0", "Accept": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=20).read())
    except Exception as e:  # noqa: BLE001 — Umami indisponible : le rapport le signale au lieu d'échouer
        print(f"Umami indisponible : {type(e).__name__}", file=sys.stderr)
        return None


def rapport(jours: int) -> tuple[str, str]:
    aujourdhui = datetime.now(timezone.utc).date()
    debut = aujourdhui - timedelta(days=jours)
    articles = json.loads((RACINE / "blog/articles.json").read_text(encoding="utf-8"))
    publies = [a for a in articles if debut.isoformat() < a.get("date_iso", "") <= aujourdhui.isoformat()]
    file = [entree(d) for d in elements()]
    vues = umami("path", jours)
    evenements = umami("event", jours)

    lignes = [f"# Blog ePerformance Pro : rapport hebdomadaire du {aujourdhui.strftime('%d/%m/%Y')}",
              "", f"Période : du {(debut + timedelta(days=1)).strftime('%d/%m')} au {aujourdhui.strftime('%d/%m/%Y')}. "
              "Généré automatiquement (sans session).", "", "## Articles publiés"]
    lignes += [f"- {a['date']} · [{a['title']}](https://eperformance.pro{a.get('href') or '/blog/' + a['slug'] + '.html'})"
               for a in publies] or ["- aucun"]
    lignes += ["", f"## File d'attente : {len(file)} article(s) prêt(s) (objectif 6, alerte sous 3)"]
    lignes += [f"- {e['date']} · {e['title']}" for e in file] or ["- vide"]
    sans_contenus = [a for a in en_attente.a_preparer() if a["etat"] == "en attente"]
    lignes += ["", "## Contenus réseaux à préparer"]
    lignes += [f"- {a['date']} · {a['slug']}" for a in sans_contenus] or ["- tout est prêt"]
    lignes += ["", "## Mesure (Umami, sans cookie)"]
    ev: dict[str, int] = {}
    if vues is None or evenements is None:
        lignes.append("- Umami indisponible au moment du rapport.")
    else:
        blog = [v for v in vues if v["x"].startswith("/blog")]
        ev = {e["x"]: e["y"] for e in evenements}
        lignes.append(f"- Vues des pages du blog : {sum(v['y'] for v in blog)}")
        lignes += [f"  - {v['x']} : {v['y']}" for v in sorted(blog, key=lambda v: -v["y"])[:10]]
        lignes.append(f"- Clics sur le bouton (blog_cta) : {ev.get('blog_cta', 0)}")
        lignes.append(f"- Lectures jusqu'à 75 % (blog_scroll_75) : {ev.get('blog_scroll_75', 0)}")
        lignes.append(f"- Clics dans le sommaire : {ev.get('blog_sommaire_click', 0)} ; "
                      f"liens internes : {ev.get('blog_lien_interne', 0)}")
    lignes += ["", "## Indexation", "- Ajoutée lors de la prochaine séance de travail (inspection d'URL OpenSEO)."]
    texte = "\n".join(lignes) + "\n"

    resume = f"Rapport hebdo blog ({aujourdhui.strftime('%d/%m')})\nPubliés : {len(publies)} · en file : {len(file)}"
    if vues is not None and evenements is not None:
        resume += (f"\nVues blog : {sum(v['y'] for v in vues if v['x'].startswith('/blog'))} · "
                   f"clics bouton : {ev.get('blog_cta', 0)} · lectures 75 % : {ev.get('blog_scroll_75', 0)}")
    if sans_contenus:
        resume += (f"\nÀ FAIRE : {len(sans_contenus)} article(s) en file sans contenus réseaux, "
                   f"le premier paraît le {sans_contenus[0]['date']}. Demande-les à Claude Code.")
    else:
        resume += "\nContenus réseaux : tous prêts."
    return texte, resume


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--jours", type=int, default=7)
    p.add_argument("--sortie", type=Path, default=SORTIE)
    p.add_argument("--sans-telegram", action="store_true")
    args = p.parse_args()
    texte, resume = rapport(args.jours)
    args.sortie.mkdir(parents=True, exist_ok=True)
    fichier = args.sortie / f"hebdo-{date.today().isoformat()}.md"
    fichier.write_text(texte, encoding="utf-8")
    print(fichier)
    if not args.sans_telegram:
        notifier(resume + f"\nRapport : {fichier.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
