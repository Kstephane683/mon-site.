"""Fabrique et livre les contenus réseaux écrits par l'agent (contenus/<slug>.json).

python3 livrer.py <fichier.json>…
- article encore en attente : le paquet remplace son dossier reseaux/ ; il partira sur Telegram à la publication ;
- article déjà en ligne : le paquet part tout de suite sur Telegram.
ESSAI=1 : rien n'est envoyé. Un contenu refusé n'empêche pas les autres, mais la commande finit en erreur.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FABRIQUE = Path(__file__).resolve().parent
sys.path[:0] = [str(FABRIQUE), str(FABRIQUE.parent)]
import en_attente  # noqa: E402

MOTIF_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TAILLE_MAX = 60_000
DUREE_MAX = 900


def fabriquer(slug: str, sortie: Path) -> None:
    for outil, *reste in (("fabriquer.mjs", "tout"), ("tiktok.mjs",)):
        r = subprocess.run(
            ["node", str(FABRIQUE / outil), slug, str(sortie), *reste],
            capture_output=True, text=True, timeout=DUREE_MAX,
        )
        print(r.stdout, r.stderr, sep="")
        if r.returncode or "DEBORDE" in r.stderr:
            raise RuntimeError(f"{slug} : fabrication refusée ({r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'erreur'})")


def livrer(source: Path) -> str:
    slug = source.stem
    if not MOTIF_SLUG.match(slug) or source.suffix != ".json":
        raise RuntimeError(f"Nom de fichier refusé : {source.name}")
    if source.stat().st_size > TAILLE_MAX:
        raise RuntimeError(f"{slug} : fichier trop lourd")
    json.loads(source.read_text(encoding="utf-8"))
    attente = {s: page.parent for _, s, page in en_attente.en_file()}
    if slug not in attente and slug not in {s for _, s, _ in en_attente.publies()}:
        raise RuntimeError(f"{slug} : aucun article de ce nom")
    cible = FABRIQUE / "contenus" / source.name
    if source.resolve() != cible:
        shutil.copyfile(source, cible)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            paquet = Path(tmp) / slug
            fabriquer(slug, paquet)
            if slug in attente:
                reseaux = attente[slug] / "reseaux"
                if reseaux.exists():
                    shutil.rmtree(reseaux)
                shutil.copytree(paquet, reseaux)
                return f"{slug} : prêt, partira à la publication"
            import apres_publication as annonces

            manifeste = json.loads((paquet / "manifest.json").read_text(encoding="utf-8"))
            annonces._envoyer_v2(paquet, manifeste)
            return f"{slug} : envoyé sur Telegram"
    except Exception:
        cible.unlink(missing_ok=True)
        raise


def main(fichiers: list[str]) -> int:
    refus = []
    for fichier in fichiers:
        try:
            print(livrer(Path(fichier)))
        except Exception as erreur:  # noqa: BLE001 : un refus ne doit pas bloquer les autres articles
            refus.append(str(erreur))
            print(f"REFUSÉ {erreur}", file=sys.stderr)
    return 1 if refus else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
