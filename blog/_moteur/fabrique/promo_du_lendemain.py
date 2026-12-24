"""Ajoute la promo de l'application du lendemain à la fin du paquet réseaux d'un article.

python3 promo_du_lendemain.py <dossier reseaux> <dossier de la promo fabriquée>
Relancer la commande remplace la promo déjà jointe, sans doublon.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

TITRE = "POUR DEMAIN · PROMO DE L'APPLICATION (Instagram, réel Facebook, LinkedIn, Snapchat, WhatsApp)"
TEXTES = [
    ("INSTAGRAM · légende", "instagram.txt"),
    ("RÉEL FACEBOOK · légende", "facebook-reel.txt"),
    ("FACEBOOK · à mettre en premier commentaire", "facebook-commentaire.txt"),
    ("LINKEDIN · texte de la vidéo", "linkedin.txt"),
    ("LINKEDIN · à mettre en premier commentaire", "linkedin-commentaire.txt"),
    ("SNAPCHAT · titre", "snapchat.txt"),
    ("STATUT WHATSAPP · texte", "whatsapp.txt"),
]


def joindre(reseaux: Path, promo: Path) -> dict:
    manifeste = json.loads((reseaux / "manifest.json").read_text(encoding="utf-8"))
    if manifeste.get("version") != 2:
        raise SystemExit(f"{reseaux} : ce paquet ne vient pas de la fabrique")
    for nom in ["video.mp4", *(f for _, f in TEXTES)]:
        shutil.copyfile(promo / nom, reseaux / f"promo-{nom}")
    envoi = {
        "titre": TITRE,
        "type": "video",
        "fichiers": ["promo-video.mp4"],
        "textes": [[f"DEMAIN · {titre}", f"promo-{nom}"] for titre, nom in TEXTES],
    }
    autres = [e for e in manifeste["envois"] if e["titre"] != TITRE]
    nouveau = {**manifeste, "envois": [*autres, envoi]}
    (reseaux / "manifest.json").write_text(json.dumps(nouveau, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return nouveau


if __name__ == "__main__":
    joindre(Path(sys.argv[1]), Path(sys.argv[2]))
