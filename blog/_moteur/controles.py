#!/usr/bin/env python3
"""Les 10 contrôles bloquants d'un article (plan SEO §4.4 + consigne v2 §1.3).

Usage :
    python3 blog/_moteur/controles.py prix-publicite-facebook [--sans-reseau] [--port 8842]

Statuts : OK, ECHEC (bloque la publication), PARTIEL (contrôle incomplet faute d'outil :
bloque aussi tant qu'il n'est pas complété à la main et noté dans le rapport).
Sortie : blog/_moteur/rapports/<slug>.json ; code de sortie 1 si un contrôle n'est pas OK.
Le contrôle 10 a besoin d'un serveur local qui sert la racine du dépôt (--port).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

RACINE = Path(__file__).resolve().parents[2]
BLOG = RACINE / "blog"
MOTEUR = BLOG / "_moteur"
CORPUS = Path.home() / ".config/eperformance/blog-corpus.json"
CHROME = "google-chrome"
TAILLE_NGRAM = 6


# ---------- outils ----------

def sans_accents(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def mots(t: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", sans_accents(t))


def ngrams(t: str, n: int = TAILLE_NGRAM) -> set[tuple[str, ...]]:
    m = mots(t)
    return {tuple(m[i:i + n]) for i in range(len(m) - n + 1)}


def recouvrement(article: set, autre: set) -> float:
    return len(article & autre) / len(article) if article else 0.0


def texte_fichier(p: Path) -> str:
    if p.suffix == ".pdf":
        return subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout
    brut = p.read_text(encoding="utf-8", errors="ignore")
    return BeautifulSoup(brut, "html.parser").get_text(" ") if p.suffix in {".html", ".htm"} else brut


def fichiers(chemins: list[str]) -> list[Path]:
    sortie = []
    for c in chemins:
        p = Path(c)
        if p.is_dir():
            sortie += [f for f in p.rglob("*") if f.suffix in {".html", ".md", ".json", ".txt"}]
        elif p.exists():
            sortie.append(p)
    return sortie


def resultat(numero: int, nom: str, statut: str, detail: str) -> dict:
    return {"numero": numero, "nom": nom, "statut": statut, "detail": detail}


def luminance(hexa: str) -> float:
    r, g, b = (int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ---------- contrôles ----------

def c1_lecons(corps: str) -> dict:
    if not CORPUS.exists():
        return resultat(1, "Aucun contenu de leçon (D36)", "ECHEC", f"corpus introuvable : {CORPUS}")
    cfg = json.loads(CORPUS.read_text(encoding="utf-8"))
    art = ngrams(corps)
    pire, source = 0.0, ""
    for f in fichiers(cfg.get("lecons", [])):
        r = recouvrement(art, ngrams(texte_fichier(f)))
        if r > pire:
            pire, source = r, f.name
    statut = "OK" if pire <= 0.03 else "ECHEC"
    return resultat(1, "Aucun contenu de leçon (D36)", statut,
                    f"recouvrement max {pire:.1%} avec {source or '—'} (seuil 3 %, n-grammes de {TAILLE_NGRAM} mots)")


def c2_interdits(corps: str, cfg: dict) -> dict:
    t = sans_accents(corps)
    trouves = [m for m in cfg["mots_interdits"] if sans_accents(m) in t]
    return resultat(2, "Promesses, faux témoignages, Chariow, offres non ouvertes",
                    "ECHEC" if trouves else "OK", ", ".join(trouves) or "aucun terme interdit")


def c3_sources(soup: BeautifulSoup, reseau: bool) -> dict:
    corps = soup.select_one(".article-body")
    sans_source, section_exemple = [], False
    for el in corps.find_all(["h2", "p", "li", "td"]):
        if el.name == "h2":
            section_exemple = False
            continue
        if "note-exemple" in (el.get("class") or []):
            section_exemple = True
            continue
        txt = el.get_text(" ")
        if not re.search(r"\d", txt) or re.fullmatch(r"[^\d]*1 000[^\d]*", txt):
            continue
        if el.find_parent(class_="cta-bloc") or el.find_parent(class_="sommaire") or el.find_parent(class_="ilx"):
            continue
        if el.find("a") or section_exemple or re.search(r"exemple|hypoth|imaginons", txt, re.I):
            continue
        sans_source.append(txt.strip()[:70])
    casses = []
    for a in soup.select(".article-body a[href]"):
        href = a["href"]
        if href.startswith("#"):
            if not soup.find(id=href[1:]):
                casses.append(href)
        elif href.startswith("/"):
            cible = RACINE / urlparse(href).path.lstrip("/")
            if not (cible.exists() or cible.with_suffix(".html").exists() or (cible / "index.html").exists()):
                casses.append(href)
        elif reseau and href.startswith("http"):
            try:
                req = urllib.request.Request(href, headers={"User-Agent": "Mozilla/5.0 (verification de liens)"})
                code = urllib.request.urlopen(req, timeout=20).status
                if code >= 400:
                    casses.append(f"{href} ({code})")
            except Exception as e:  # noqa: BLE001 — tout échec réseau compte comme lien à vérifier
                casses.append(f"{href} ({type(e).__name__})")
    statut = "OK" if not sans_source and not casses else "ECHEC"
    detail = f"chiffres sans source : {sans_source or 'aucun'} ; liens cassés : {sorted(set(casses)) or 'aucun'}"
    if not reseau:
        statut, detail = ("PARTIEL" if statut == "OK" else statut), detail + " (liens externes non testés)"
    return resultat(3, "Chaque chiffre a une source, aucun lien cassé", statut, detail)


def texte_web(url: str) -> str | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (controle d'originalite)",
                                                   "Accept-Language": "fr-FR,fr;q=0.9"})
        brut = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="ignore")
    except Exception:  # noqa: BLE001 — une page illisible est comptée comme non comparée
        return None
    return BeautifulSoup(brut, "html.parser").get_text(" ")


def c4_originalite(corps: str, slug: str, meta: dict, reseau: bool) -> dict:
    art = ngrams(corps)
    comparaisons = [(f.name, texte_fichier(f)) for f in BLOG.glob("*.html")
                    if f.stem not in {slug, "index"} and not f.name.startswith("_")]
    if CORPUS.exists():
        comparaisons += [(Path(e).name, texte_fichier(Path(e)))
                         for e in json.loads(CORPUS.read_text(encoding="utf-8")).get("ebooks", []) if Path(e).exists()]
    serp = meta.get("serp_top10", []) if reseau else []
    # Ne se lisent pas sans navigateur : pages d'aide et posts Meta (dynamiques, et ce sont nos sources citées,
    # lues dans le navigateur), vidéos, fiches d'applications et documents Scribd. Exclus du dénominateur.
    illisibles = ("facebook.com", "youtube.com", "play.google.com", "scribd.com", "apps.apple.com", "reddit.com")
    comparables = [u for u in serp if not any(d in urlparse(u).netloc for d in illisibles)]
    lus = [(u, t) for u, t in ((u, texte_web(u)) for u in comparables) if t and len(mots(t)) > 150]
    comparaisons += lus
    pire = max(((recouvrement(art, ngrams(t)), n) for n, t in comparaisons), default=(0.0, "—"))
    attendu = min(6, max(1, -(-len(comparables) // 2)))  # au moins la moitié des pages comparables, jusqu'à 6
    injoignables = [u for u in comparables if u not in {x for x, _ in lus}]
    if pire[0] > 0.15:
        statut = "ECHEC"
    elif len(serp) >= 10 and comparables and len(lus) >= attendu:
        statut = "OK"
    else:
        statut = "PARTIEL"
    return resultat(4, "Originalité (< 15 %)", statut,
                    f"max {pire[0]:.1%} avec {pire[1]} ; comparé au blog, à l'ebook et à {len(lus)} pages lisibles "
                    f"sur {len(comparables)} comparables du top 10 Google ({len(serp) - len(comparables)} pages Meta, "
                    f"vidéos ou applications exclues)" + (f" ; injoignables : {injoignables}" if injoignables else ""))


LIGHTHOUSE = Path.home() / ".local/share/eperformance-outils/node_modules/.bin/lighthouse"
REFERENCE = "/mentions-legales"  # page textuelle v5.1 en production, même habillage sans image héroïque


def lighthouse(url: str, categories: str) -> dict | None:
    if not LIGHTHOUSE.exists():
        return None
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        sortie = Path(tmp.name)
    try:
        subprocess.run([str(LIGHTHOUSE), url, "--quiet", "--chrome-flags=--headless=new", "--form-factor=mobile",
                        "--blocked-url-patterns=*analytics.eperformance.pro*",  # aucune fausse vue dans Umami
                        f"--only-categories={categories}", "--output=json", f"--output-path={sortie}"],
                       capture_output=True, timeout=240)
        return json.loads(sortie.read_text(encoding="utf-8")) if sortie.stat().st_size else None
    finally:
        sortie.unlink(missing_ok=True)


def c5_seo(soup: BeautifulSoup, meta: dict, cfg: dict) -> dict:
    lim, erreurs = cfg["limites"], []
    if len(meta["title"]) > lim["title"]:
        erreurs.append(f"title {len(meta['title'])} car.")
    if len(meta["description"]) > lim["description"]:
        erreurs.append(f"description {len(meta['description'])} car.")
    vides = {"une", "des", "les", "pour", "sur", "avec", "dans", "aux", "par", "que", "qui", "est"}
    cle = [m for m in mots(meta["mot_cle"]) if len(m) > 2 and m not in vides]
    debut = soup.select_one(".verdict").get_text(" ") + " " + soup.select(".article-body > p")[0].get_text(" ")
    lieux = {"title": meta["title"], "H1": meta["h1"], "URL": meta["slug"], "premier paragraphe": debut}
    if meta.get("adresse_conservee"):  # refonte : l'adresse existante garde son ancienneté, on ne la change pas
        lieux.pop("URL")
    for nom, texte in lieux.items():
        manquants = [m for m in cle if m not in mots(texte)]
        if manquants:
            erreurs.append(f"{nom} sans {manquants}")
    return resultat(5, "Mot-clé dans title, H1, URL, début ; longueurs", "ECHEC" if erreurs else "OK",
                    "; ".join(erreurs) or f"title {len(meta['title'])}/60, description {len(meta['description'])}/155")


def c6_liens(soup: BeautifulSoup, slug: str, cfg: dict) -> dict:
    erreurs = []
    ctas = soup.select("a[data-blog-cta]")
    positions = sorted(a["data-blog-cta"] for a in ctas)
    if positions != ["fin", "haut", "milieu"]:
        erreurs.append(f"boutons {positions}")
    cibles = {re.sub(r"[?&]utm_content=[^&]*", "", a["href"]).rstrip("?&") for a in ctas}
    if len(cibles) != 1:
        erreurs.append(f"plusieurs destinations : {sorted(cibles)}")
    for a in ctas:
        href = a["href"]
        if "wa.me" in href or "whatsapp" in href.lower():
            erreurs.append(f"bouton {a['data-blog-cta']} vers WhatsApp (interdit avant l'achat)")
        elif cfg["cta_mode"] == "suivant":
            cible = RACINE / urlparse(href).path.lstrip("/")
            if not href.startswith("/blog/") or slug in href or not (cible.exists() or cible.with_suffix(".html").exists()):
                erreurs.append(f"bouton {a['data-blog-cta']} : article suivant introuvable ({href})")
        else:
            u = urlparse(href)
            if f"{u.scheme}://{u.netloc}{u.path}" != cfg["blog_cta_url"] or parse_qs(u.query).get("utm_campaign") != [slug]:
                erreurs.append(f"bouton {a['data-blog-cta']} : {href}")
    internes = {a["href"] for a in soup.select(".article-body a[href^='/blog/']") if slug not in a["href"]}
    if len(internes) < 2:
        erreurs.append(f"{len(internes)} lien(s) vers d'autres articles (2 attendus)")
    return resultat(6, f"Bouton unique ×3 (mode {cfg['cta_mode']}) et 2 liens internes", "ECHEC" if erreurs else "OK",
                    "; ".join(erreurs) or f"3 boutons vers {sorted(cibles)[0]} ; liens internes : {sorted(internes)}")


def jetons_couleurs() -> dict[str, dict[str, str]]:
    css = (RACINE / "assets/css/eperf-v5.css").read_text(encoding="utf-8")
    clair_debut = css.index('[data-theme="light"]')
    lire = lambda bloc: dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{6})", bloc))
    return {"sombre": lire(css[:clair_debut]), "clair": lire(css[clair_debut:clair_debut + 4000])}


def c7_accessibilite(soup: BeautifulSoup, url: str) -> dict:
    erreurs = [f"image sans alt : {i.get('src')}" for i in soup.select("main img") if not i.get("alt")]
    erreurs += ["SVG sans <title>" for s in soup.select("main svg") if not s.find("title")]
    j = jetons_couleurs()
    paires = {"texte": "text", "secondaire": "text-sec", "or": "gold", "vert": "success", "rouge": "danger"}
    for theme, t in j.items():
        for nom, cle in paires.items():
            if cle in t and "surface-1" in t:
                r = contraste(t[cle], t["surface-1"])
                if r < 4.5:
                    erreurs.append(f"{theme} : {nom} sur carte {r:.2f}:1")
    rapport = lighthouse(url, "accessibility")
    if rapport is None:
        return resultat(7, "Accessibilité (contrastes, alt, axe)", "ECHEC" if erreurs else "PARTIEL",
                        "; ".join(erreurs) or "axe non exécuté (Lighthouse absent)")
    refs = [r["id"] for r in rapport["categories"]["accessibility"]["auditRefs"]]
    echecs = [k for k in refs if rapport["audits"][k].get("score") == 0]
    erreurs += [f"axe : {k}" for k in echecs]
    score = round(rapport["categories"]["accessibility"]["score"] * 100)
    return resultat(7, "Accessibilité (contrastes, alt, axe)", "ECHEC" if erreurs else "OK",
                    "; ".join(erreurs) or f"axe (Lighthouse) : 0 erreur, score {score} ; contrastes ≥ 4,5:1 dans les deux thèmes")


def c8_poids(page: Path, url: str, port: int, reseau: bool) -> dict:
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    total = page.stat().st_size
    for el in soup.select("link[rel=stylesheet][href^='/'], script[src^='/']"):
        f = RACINE / (el.get("href") or el.get("src")).lstrip("/")
        total += f.stat().st_size if f.exists() else 0
    ko = total / 1024
    lcp = lambda r: r["audits"]["largest-contentful-paint"]["numericValue"] if r else None
    page_local = lcp(lighthouse(url, "performance"))
    ref_local = lcp(lighthouse(f"http://127.0.0.1:{port}{REFERENCE}", "performance"))
    ref_ligne = lcp(lighthouse(f"https://eperformance.pro{REFERENCE}", "performance")) if reseau else None
    if ko >= 300:
        return resultat(8, "Poids < 300 Ko, LCP mobile < 2,5 s", "ECHEC", f"{ko:.0f} Ko avant défilement")
    if None in (page_local, ref_local, ref_ligne):
        return resultat(8, "Poids < 300 Ko, LCP mobile < 2,5 s", "PARTIEL", f"{ko:.0f} Ko ; LCP non mesuré")
    estime = page_local * ref_ligne / ref_local
    statut = "OK" if estime < 2500 else "ECHEC"
    return resultat(8, "Poids < 300 Ko, LCP mobile < 2,5 s", statut,
                    f"{ko:.0f} Ko (HTML + CSS + JS, hors polices) ; LCP estimé en ligne {estime / 1000:.2f} s "
                    f"(page en local {page_local / 1000:.2f} s × référence en ligne {ref_ligne / 1000:.2f} s "
                    f"/ référence en local {ref_local / 1000:.2f} s)")


_EMOJIS_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def c9_vocabulaire(corps: str, soup: BeautifulSoup | None = None) -> dict:
    erreurs = []
    if re.search(r"\b(élèves?|étudiants?|apprenants?|leçons?|quiz|école)\b", corps, re.I):
        erreurs.append("vocabulaire scolaire interdit (élève, étudiant, apprenant, leçon, quiz, école)")
    if re.search(r"\b(diagnostic gratuit|test de départ|cas concrets?|simulations?)\b", sans_accents(corps), re.I):
        erreurs.append("terme pédagogique interdit (diagnostic gratuit, test de départ, cas concret, simulation)")
    if re.search(r"\b(eperformance\s+academy|essai\s+gratuit|42\s*min(?:utes?)?)\b", sans_accents(corps), re.I):
        erreurs.append("ancien positionnement interdit (utiliser ePerformance Ads et le nouveau bouton CTA)")
    if re.search(r"\d[\d\s,.]*\s?(€|euros?)\b", corps, re.I):
        erreurs.append("montant en euros")
    if "\u2014" in corps:
        erreurs.append("tiret cadratin U+2014 interdit")
    if _EMOJIS_RE.search(corps):
        erreurs.append("émoji interdit")
    if soup is not None:
        for a in soup.select("a[href]"):
            href = a.get("href", "")
            if "wa.me" in href or "whatsapp.com" in href.lower():
                erreurs.append(f"lien WhatsApp interdit ({href})")
            if "academy.eperformance.pro" in href.lower():
                erreurs.append(f"ancienne adresse academy.eperformance.pro interdite ({href})")
    return resultat(9, "Vocabulaire v5.1 (hors scolaire, FCFA/$, sans em-dash ni émoji)", "ECHEC" if erreurs else "OK",
                    "; ".join(erreurs) or "conforme")


# Écran visé : téléphone 390 × 844. En mode --dump-dom, Chrome donne une fenêtre plus basse (757 px) :
# on mesure donc la limite par rapport à 844 px (les blocs du haut ne dépendent pas de la hauteur).
MESURE_JS = """<script>window.addEventListener('load',()=>document.fonts.ready.then(()=>setTimeout(()=>{const vh=844;
const ban=document.getElementById('cookieBanner');const lim=(ban&&!ban.classList.contains('hidden')&&ban.offsetHeight>0)?ban.getBoundingClientRect().top:vh;
const b=s=>{const e=document.querySelector(s);return e?e.getBoundingClientRect().bottom:99999};
const v=document.querySelector('.verdict p');document.body.setAttribute('data-mesure',JSON.stringify({vh,lim,
h1:b('.article-head h1'),verdict:b('.verdict'),cta:b('.cta-haut a'),mots:v?v.innerText.trim().split(/\\s+/).length:0,ban:ban?ban.offsetHeight:0}))},800)));</script>"""


def c10_premier_ecran(page: Path, cfg: dict, capture: Path, port: int) -> dict:
    html_page = page.read_text(encoding="utf-8").replace("</body>", MESURE_JS + "</body>")
    with tempfile.NamedTemporaryFile("w", suffix=".html", dir=page.parent, delete=False, encoding="utf-8") as tmp:
        tmp.write(html_page)
    tmp_path = Path(tmp.name)
    try:
        url = f"http://127.0.0.1:{port}/blog/{tmp_path.name}"
        base = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=390,844",
                "--force-prefers-reduced-motion", "--virtual-time-budget=6000"]
        dom = subprocess.run(base + ["--dump-dom", url], capture_output=True, text=True, timeout=90).stdout
        subprocess.run(base + [f"--screenshot={capture}", url], capture_output=True, timeout=90)
    finally:
        tmp_path.unlink(missing_ok=True)
    m = re.search(r"data-mesure=\"([^\"]+)\"", dom)
    if not m:
        return resultat(10, "Premier écran 390 px : titre, verdict, bouton", "ECHEC", "mesure impossible (page non chargée)")
    d = json.loads(m.group(1).replace("&quot;", '"'))
    erreurs = [k for k in ("h1", "verdict", "cta") if d[k] > d["lim"]]
    if d["mots"] > cfg["limites"]["verdict_mots"]:
        erreurs.append(f"verdict {d['mots']} mots")
    return resultat(10, "Premier écran 390 px : titre, verdict, bouton", "ECHEC" if erreurs else "OK",
                    f"limite visible {d['lim']:.0f} px (bannière de consentement comprise) ; bas du titre {d['h1']:.0f}, "
                    f"du verdict {d['verdict']:.0f}, du bouton {d['cta']:.0f} ; verdict {d['mots']} mots"
                    + (f" ; hors écran : {erreurs}" if erreurs else "") + f" ; capture : {capture.relative_to(RACINE)}")


def controler(slug: str, reseau: bool, port: int) -> list[dict]:
    cfg = json.loads((MOTEUR / "reglages.json").read_text(encoding="utf-8"))
    src = (BLOG / "_sources" / f"{slug}.md").read_text(encoding="utf-8")
    meta = json.loads(re.match(r"---json\n(.*?)\n---\n", src, re.S).group(1))
    page = BLOG / f"{slug}.html"
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    corps = soup.select_one(".article-body").get_text(" ")
    rapports = MOTEUR / "rapports"
    rapports.mkdir(exist_ok=True)
    url = f"http://127.0.0.1:{port}/blog/{page.name}"
    return [
        c1_lecons(corps), c2_interdits(corps, cfg), c3_sources(soup, reseau), c4_originalite(corps, slug, meta, reseau),
        c5_seo(soup, meta, cfg), c6_liens(soup, slug, cfg), c7_accessibilite(soup, url), c8_poids(page, url, port, reseau),
        c9_vocabulaire(corps, soup), c10_premier_ecran(page, cfg, rapports / f"{slug}-390.png", port),
    ]


def statiques(slug: str, page: Path) -> list[dict]:
    """Contrôles relancés au moment de publier (GitHub Actions, sans Chrome ni corpus) : 2, 3, 5, 6, 9.

    Les contrôles 1, 4, 7, 8 et 10 ont été passés à la rédaction (résultats dans entree.json).
    """
    cfg = json.loads((MOTEUR / "reglages.json").read_text(encoding="utf-8"))
    src = (BLOG / "_sources" / f"{slug}.md").read_text(encoding="utf-8")
    meta = json.loads(re.match(r"---json\n(.*?)\n---\n", src, re.S).group(1))
    soup = BeautifulSoup(page.read_text(encoding="utf-8"), "html.parser")
    corps = soup.select_one(".article-body").get_text(" ")
    res = [c2_interdits(corps, cfg), c3_sources(soup, False), c5_seo(soup, meta, cfg),
           c6_liens(soup, slug, cfg), c9_vocabulaire(corps, soup)]
    for r in res:  # sans réseau, le n° 3 est PARTIEL : les liens externes ont été testés à la rédaction
        if r["numero"] == 3 and r["statut"] == "PARTIEL":
            r["statut"] = "OK"
    return res


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("slug")
    p.add_argument("--sans-reseau", action="store_true", help="ne teste pas les liens externes")
    p.add_argument("--port", type=int, default=8842, help="port du serveur local qui sert le dépôt")
    args = p.parse_args()
    res = controler(args.slug, not args.sans_reseau, args.port)
    (MOTEUR / "rapports" / f"{args.slug}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in res:
        print(f"{r['numero']:>2}. [{r['statut']}] {r['nom']} — {r['detail']}")
    return 0 if all(r["statut"] == "OK" for r in res) else 1


if __name__ == "__main__":
    sys.exit(main())
