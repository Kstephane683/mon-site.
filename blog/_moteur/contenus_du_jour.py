"""Envoie sur Telegram les contenus des jours sans article (promos de l'application, articles déjà en ligne).

Un dossier par jour : blog/_contenus-du-jour/<AAAA-MM-JJ>-<nom>/ avec son manifest.json (version 2).
Le paquet part la veille à partir de 16 h UTC : GitHub peut avoir des heures de retard, le contenu est là le matin.
Un paquet envoyé passe dans blog/_reseaux/ : il ne part jamais deux fois.
python3 contenus_du_jour.py [--jour AAAA-MM-JJ]   ESSAI=1 : rien n'est envoyé ni déplacé.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import apres_publication as annonces

FILE = annonces.BLOG / "_contenus-du-jour"
ENVOYES = annonces.BLOG / "_reseaux"
HEURE_VEILLE = 16


def jusqu_a(maintenant: dt.datetime) -> dt.date:
    """Dernier jour à envoyer : demain à partir de 16 h UTC, sinon aujourd'hui."""
    return maintenant.date() + dt.timedelta(days=1 if maintenant.hour >= HEURE_VEILLE else 0)


def a_envoyer(limite: dt.date, file: Path = FILE) -> list[tuple[dt.date, Path]]:
    dossiers = sorted(d for d in file.iterdir() if d.is_dir()) if file.is_dir() else []
    dates = [(dt.date.fromisoformat(d.name[:10]), d) for d in dossiers if re.match(r"\d{4}-\d{2}-\d{2}-", d.name)]
    return [(j, d) for j, d in dates if j <= limite]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--jour", help="envoyer jusqu'à cette date comprise")
    args = p.parse_args()
    essai = os.environ.get("ESSAI") == "1"
    if not essai and not all(annonces._tg_creds()):
        print("Accès Telegram absents : rien n'est envoyé.", file=sys.stderr)
        return 1
    limite = dt.date.fromisoformat(args.jour) if args.jour else jusqu_a(dt.datetime.now(dt.timezone.utc))
    for jour, dossier in a_envoyer(limite):
        manifeste = json.loads((dossier / "manifest.json").read_text(encoding="utf-8"))
        annonces._envoyer_v2(dossier, manifeste, jour)
        print(f"Envoyé : {dossier.name} ({len(annonces.ECHECS)} échec(s))")
        if annonces.ECHECS:
            annonces._tg_text(f"{len(annonces.ECHECS)} élément(s) n'ont pas pu partir. Ils sont aussi dans ton dossier Stratégie de communication.")
            annonces.ECHECS.clear()
        if not essai:
            ENVOYES.mkdir(exist_ok=True)
            dossier.rename(ENVOYES / dossier.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
