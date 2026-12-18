"""Construction du site pour Cloudflare Pages (consigne (4) du 7 déc. 2026, §4) : reproduit la publication de GitHub Pages.

GitHub Pages (Jekyll) publie tous les fichiers du dépôt SAUF : ceux dont un élément du chemin commence par « . » ou « _ »,
et la liste « exclude » de _config.yml (fichiers internes, consigne (3)). Aucune page n'utilise de fonction Jekyll
(ni en-tête « --- », ni Liquid) : une copie filtrée donne le même site. Sortie : _site/ (réglage « Build output » de Pages).
Commande de construction dans Cloudflare Pages : python3 _cloudflare/construire.py
"""
import pathlib
import re
import shutil

RACINE = pathlib.Path(__file__).resolve().parent.parent
SORTIE = RACINE / "_site"


def exclusions() -> list[str]:
    texte = (RACINE / "_config.yml").read_text(encoding="utf-8")
    bloc = texte.split("exclude:", 1)[1] if "exclude:" in texte else ""
    return [m.strip().rstrip("/") for m in re.findall(r"^\s*-\s*(.+)$", bloc, re.M)]


def publie(chemin: pathlib.Path, exclus: list[str]) -> bool:
    rel = chemin.relative_to(RACINE)
    if rel.as_posix() == "_redirects":
        return True
    if any(p.startswith((".", "_")) for p in rel.parts):
        return False
    texte = rel.as_posix()
    return not any(texte == x or texte.startswith(x + "/") for x in exclus)


def main() -> None:
    if SORTIE.exists():
        shutil.rmtree(SORTIE)
    exclus = exclusions()
    n = 0
    for f in sorted(RACINE.rglob("*")):
        if f.is_file() and publie(f, exclus):
            cible = SORTIE / f.relative_to(RACINE)
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, cible)
            n += 1
    print(f"{n} fichiers publiés dans _site/ ; exclus : {', '.join(exclus)}")


if __name__ == "__main__":
    main()
