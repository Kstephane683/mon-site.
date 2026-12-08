"""File d'attente des articles à paraître (consigne blog 4, §1) et outils partagés de publication.

blog/_a-paraitre/AAAA-MM-JJ-<slug>/
    page.html    page finale (indexable), datée du jour de parution
    og.jpg       image de partage 1200 × 630
    entree.json  entrée de blog/articles.json + date_iso, heure_utc, controles (10 contrôles à la rédaction)

Le dossier commence par « _ » : ni GitHub Pages ni Cloudflare ne le publient.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
FILE = RACINE / "blog" / "_a-paraitre"
JOURS_DE_PARUTION = (0, 2, 4)  # lundi, mercredi, vendredi
HEURE_UTC = "07:00"  # 7 h à Abidjan (UTC+0)
TAMPON_MIN_ALERTE = 3


def creneau_suivant(apres: date) -> date:
    """Premier lundi, mercredi ou vendredi strictement après `apres`."""
    j = apres + timedelta(days=1)
    while j.weekday() not in JOURS_DE_PARUTION:
        j += timedelta(days=1)
    return j


def elements() -> list[Path]:
    """Dossiers de la file, du plus ancien au plus récent."""
    if not FILE.exists():
        return []
    return sorted(p for p in FILE.iterdir() if p.is_dir() and (p / "entree.json").exists())


def entree(dossier: Path) -> dict:
    return json.loads((dossier / "entree.json").read_text(encoding="utf-8"))


def dates_prises() -> set[str]:
    return {entree(d)["date_iso"] for d in elements()}


def prochain_creneau_libre(apres: date) -> date:
    prises = dates_prises()
    j = creneau_suivant(apres)
    while j.isoformat() in prises:
        j = creneau_suivant(j)
    return j


def notifier(texte: str) -> bool:
    """Alerte Telegram (canal d'alertes existant). Sans jeton (essai local), écrit seulement le message."""
    jeton, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if os.environ.get("ESSAI") == "1":
        texte = f"[ESSAI, rien n'est publié] {texte}"
    print(f"[alerte] {texte}")
    if not (jeton and chat):
        return False
    donnees = urllib.parse.urlencode({"chat_id": chat, "text": f"BLOG ePerformance\n{texte}"}).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(
            f"https://api.telegram.org/bot{jeton}/sendMessage", data=donnees, method="POST"), timeout=15)
        return True
    except Exception as e:  # noqa: BLE001 — une alerte ratée ne doit pas bloquer la publication
        print(f"[alerte] échec d'envoi Telegram : {type(e).__name__}")
        return False
