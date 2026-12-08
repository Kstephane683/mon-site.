#!/usr/bin/env python3
"""Serveur local de prévisualisation, compressé comme GitHub Pages / Cloudflare (gzip).

Sans compression, Lighthouse mesure un LCP très supérieur à la production (3,9 s en local contre
2,1 s en ligne pour le même gabarit, mesures du 8 déc. 2026). Ce serveur sert la racine du dépôt.

Usage : python3 blog/_moteur/serveur.py [--port 8842]
"""
from __future__ import annotations

import argparse
import gzip
import http.server
from functools import partial
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
COMPRESSIBLES = {".html", ".css", ".js", ".svg", ".json", ".xml", ".txt"}


class Gestionnaire(http.server.SimpleHTTPRequestHandler):
    def send_head(self):  # noqa: D401 — surcharge de la bibliothèque standard
        chemin = Path(self.translate_path(self.path))
        if chemin.is_dir():
            chemin = chemin / "index.html"
        elif not chemin.exists() and chemin.with_suffix(".html").exists():
            chemin = chemin.with_suffix(".html")
            self.path = self.path.split("?")[0] + ".html"  # adresse sans .html, comme GitHub Pages
        accepte = "gzip" in self.headers.get("Accept-Encoding", "")
        if not (accepte and chemin.is_file() and chemin.suffix in COMPRESSIBLES):
            return super().send_head()
        donnees = gzip.compress(chemin.read_bytes(), compresslevel=6)
        self.send_response(200)
        self.send_header("Content-Type", self.guess_type(str(chemin)))
        self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(donnees)))
        self.send_header("Cache-Control", "max-age=600")
        self.end_headers()
        self.wfile.write(donnees)
        return None

    def log_message(self, *args) -> None:  # silencieux
        return


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--port", type=int, default=8842)
    args = p.parse_args()
    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), partial(Gestionnaire, directory=str(RACINE)))
    serveur.serve_forever()


if __name__ == "__main__":
    main()
