#!/usr/bin/env python3
"""Après la mise en ligne d'un article : IndexNow, redirections Cloudflare et envoi Telegram complet.

Usage :
    python3 blog/_moteur/apres_publication.py <slug> [--attendre 300]

1. Attend que la page réponde 200 en ligne.
2. IndexNow : signale l'article, /blog/ et le sitemap.
3. Cloudflare : pose les éventuelles règles 301 d'anciennes adresses.
4. Telegram : envoie simultanément le lien publié et, si blog/_reseaux/<slug>/manifest.json
   est présent, les packs prêts à publier (Facebook, Instagram, LinkedIn PDF, Fiche Google).
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import mimetypes
import os
import re
import struct
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import horaires  # noqa: E402
from file_attente import notifier  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]
BLOG = RACINE / "blog"
MOTEUR = BLOG / "_moteur"
SITE = "https://eperformance.pro"
ZONE = "eperformance.pro"
ZONE_ID = "feb9042444cacc93535dc3230d7b3d28"
HOTE_ANCIEN = "blog.eperformance.pro"
API_CF = "https://api.cloudflare.com/client/v4"


def requete(url: str, methode: str = "GET", corps: dict | None = None, entetes: dict | None = None) -> tuple[int, dict]:
    donnees = json.dumps(corps).encode() if corps is not None else None
    req = urllib.request.Request(
        url, data=donnees, method=methode,
        headers={"Content-Type": "application/json", "User-Agent": "eperformance-blog/1.0", **(entetes or {})},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            brut = r.read().decode() or "{}"
            return r.status, json.loads(brut) if brut.strip().startswith(("{", "[")) else {}
    except urllib.error.HTTPError as e:
        return e.code, {}


def attendre_en_ligne(url: str, secondes: int) -> bool:
    fin = time.time() + max(0, secondes)
    while True:
        if requete(url)[0] == 200:
            return True
        if time.time() >= fin:
            return False
        time.sleep(15)


def indexnow(slug: str) -> int:
    cle = json.loads((MOTEUR / "reglages.json").read_text(encoding="utf-8"))["indexnow_cle"]
    corps = {
        "host": ZONE, "key": cle, "keyLocation": f"{SITE}/{cle}.txt",
        "urlList": [f"{SITE}/blog/{slug}", f"{SITE}/blog/", f"{SITE}/sitemap.xml"],
    }
    code, _ = requete("https://api.indexnow.org/indexnow", "POST", corps)
    print(f"IndexNow : HTTP {code}")
    return code


def anciennes_adresses(slug: str) -> list[str]:
    src = BLOG / "_sources" / f"{slug}.md"
    if not src.exists():
        return []
    texte = src.read_text(encoding="utf-8")
    m = re.match(r"---json\n(.*?)\n---\n", texte, re.S)
    if not m:
        return []
    meta = json.loads(m.group(1))
    chemins = []
    for c in meta.get("anciennes_adresses", []):
        base = c.rstrip("/") + "/"
        chemins += [base, base + "index.html", base.rstrip("/")]
    return chemins


def redirections(slug: str) -> str:
    chemins = anciennes_adresses(slug)
    if not chemins:
        return "aucune ancienne adresse"
    jeton = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not jeton:
        return "jeton Cloudflare absent : règle non posée"
    h = {"Authorization": f"Bearer {jeton}"}
    point = f"{API_CF}/zones/{ZONE_ID}/rulesets/phases/http_request_dynamic_redirect/entrypoint"
    code, jeu = requete(point, entetes=h)
    if code != 200:
        return f"lecture des règles refusée (HTTP {code}) : vérifier le jeton « Single Redirect »"
    regles = [r for r in jeu["result"]["rules"] if r.get("description", "").split(" ")[0] != f"article:{slug}"]
    liste = " ".join(f'"{c}"' for c in chemins)
    nouvelle = {
        "description": f"article:{slug} — anciennes adresses vers /blog/{slug}",
        "expression": f'(http.host eq "{HOTE_ANCIEN}" and http.request.uri.path in {{{liste}}})',
        "action": "redirect", "enabled": True,
        "action_parameters": {"from_value": {
            "status_code": 301, "preserve_query_string": False, "target_url": {"value": f"{SITE}/blog/{slug}"}
        }},
    }
    garder = [{k: r[k] for k in ("description", "expression", "action", "action_parameters", "enabled") if k in r}
              for r in regles]
    code, _ = requete(point, "PUT", {"rules": [nouvelle, *garder]}, h)
    return f"règle 301 posée ({len(chemins)} chemins), HTTP {code}"


# ---------- Diffusion Telegram des packs réseaux sociaux ----------

def _tg_creds() -> tuple[str, str]:
    tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if tok and chat:
        return tok, chat
    env_file = Path.home() / ".config/eperformance/hermes-telegram.env"
    if env_file.exists():
        vals = {}
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip("\"'")
        tok = tok or vals.get("TELEGRAM_BOT_TOKEN", "")
        chat = chat or vals.get("TELEGRAM_SOCIAL_CHAT_ID") or vals.get("TELEGRAM_HOME_CHAT_ID", "")
    return tok, chat


ECHECS: list[str] = []  # messages perdus malgré les reprises, pour le compte rendu


def _attente(erreur: Exception) -> float:
    """Telegram dit combien de secondes patienter quand on envoie trop vite (429)."""
    if isinstance(erreur, urllib.error.HTTPError) and erreur.code == 429:
        try:
            return min(60, json.loads(erreur.read())["parameters"]["retry_after"] + 1)
        except (ValueError, KeyError):
            return 20
    return 3


def _tg_multipart(method: str, fields: dict[str, str], files: dict[str, tuple[str, bytes, str]]) -> dict:
    tok, chat = _tg_creds()
    if os.environ.get("ESSAI") == "1":
        print(f"[telegram ESSAI] {method} keys={list(fields.keys())} files={list(files.keys())}")
        return {"ok": True, "essai": True}
    if not (tok and chat):
        print(f"[telegram] jeton ou chat_id absent, {method} ignoré")
        return {"ok": False}

    boundary = "----ePerfBoundary" + uuid.uuid4().hex
    parts: list[bytes] = []
    all_fields = {"chat_id": chat, **fields}
    for name, val in all_fields.items():
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n".encode("utf-8")
        )
    for field_name, (filename, raw_bytes, ctype) in files.items():
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field_name}\"; "
            f"filename=\"{filename}\"\r\nContent-Type: {ctype}\r\n\r\n".encode("utf-8")
            + raw_bytes + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{tok}/{method}",
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    for tentative in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            print(f"[telegram] HTTP {e.code} sur {method}", file=sys.stderr)
            if e.code == 429 and tentative < 2:
                time.sleep(_attente(e))
                continue
            print(e.read().decode("utf-8", errors="ignore")[:300], file=sys.stderr)
            ECHECS.append(method)
            return {"ok": False, "code": e.code}
        except Exception as e:  # noqa: BLE001
            print(f"[telegram] erreur {type(e).__name__} sur {method}", file=sys.stderr)
            if tentative < 2:
                time.sleep(3)
                continue
            ECHECS.append(method)
            return {"ok": False}
    return {"ok": False}


def _tg_copiable(titre: str, texte: str) -> None:
    """Un texte prêt à coller : sur le téléphone, un appui sur le bloc le copie en entier."""
    corps = html.escape(texte.strip(), quote=False)
    _tg_text(f"<b>{html.escape(titre, quote=False)}</b>\n<pre>{corps}</pre>", html_actif=True)


def _tg_text(text: str, html_actif: bool = False) -> None:
    tok, chat = _tg_creds()
    if os.environ.get("ESSAI") == "1":
        print(f"[telegram ESSAI] sendMessage ({len(text)} car.)")
        return
    if not (tok and chat):
        return
    # Découpage sous 4 000 car. (limite Telegram : 4 096)
    blocs: list[str] = []
    reste = text.strip()
    while len(reste) > 4000:
        coupe = reste.rfind("\n", 0, 4000)
        if coupe < 1000:
            coupe = 4000
        blocs.append(reste[:coupe].strip())
        reste = reste[coupe:].strip()
    if reste:
        blocs.append(reste)

    for bloc in blocs:
        champs = {"chat_id": chat, "text": bloc, "disable_web_page_preview": "false"}
        if html_actif:
            champs |= {"parse_mode": "HTML", "disable_web_page_preview": "true"}
        donnees = urllib.parse.urlencode(champs).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=donnees, method="POST")
        for tentative in range(4):
            try:
                with urllib.request.urlopen(req, timeout=30):
                    break
            except Exception as e:  # noqa: BLE001
                print(f"[telegram] échec sendMessage, essai {tentative + 1} : {type(e).__name__}", file=sys.stderr)
                time.sleep(_attente(e))
        else:
            ECHECS.append(bloc[:60])
        time.sleep(0.6)


def _tg_send_media(method: str, field: str, path: Path, caption_header: str, full_text: str | None = None,
                   extra_fields: dict[str, str] | None = None) -> None:
    if not path.exists():
        print(f"[telegram] média absent : {path}", file=sys.stderr)
        return
    ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    fields = dict(extra_fields or {})
    if full_text and len(full_text) <= 980 and not caption_header:
        fields["caption"] = full_text
        full_text = None
    elif caption_header:
        fields["caption"] = caption_header[:980]
    res = _tg_multipart(method, fields, {field: (path.name, path.read_bytes(), ctype)})
    if not res.get("ok"):
        print(f"[telegram] échec envoi {path.name}", file=sys.stderr)
    time.sleep(0.5)
    if full_text:
        _tg_text(full_text)


def _tg_send_album(paths: list[Path], header: str, full_text: str | None = None) -> None:
    existants = [p for p in paths if p.exists()]
    if not existants:
        return
    if len(existants) == 1:
        _tg_send_media("sendPhoto", "photo", existants[0], header, full_text)
        return
    # Telegram limite sendMediaGroup entre 2 et 10 fichiers
    media = []
    files: dict[str, tuple[str, bytes, str]] = {}
    for idx, p in enumerate(existants[:10]):
        key = f"file{idx}"
        ctype = mimetypes.guess_type(p.name)[0] or "image/jpeg"
        item = {"type": "photo", "media": f"attach://{key}"}
        if idx == 0 and header:
            item["caption"] = header[:980]
        media.append(item)
        files[key] = (p.name, p.read_bytes(), ctype)
    _tg_multipart("sendMediaGroup", {"media": json.dumps(media, ensure_ascii=False)}, files)
    time.sleep(0.6)
    if full_text:
        _tg_text(full_text)


def _jpeg_size(raw: bytes) -> tuple[int, int]:
    i = 2
    while i < len(raw) - 8:
        if raw[i] != 0xFF:
            i += 1
            continue
        marker = raw[i + 1]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3):
            h, w = struct.unpack(">HH", raw[i + 5:i + 9])
            return w, h
        if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
            i += 2
            continue
        seglen = struct.unpack(">H", raw[i + 2:i + 4])[0]
        i += 2 + seglen
    return 1080, 1350


def _construire_pdf_jpeg(images: list[Path], title: str, out_pdf: Path) -> Path:
    """Assemble un PDF 1.4 multi-pages (/DCTDecode) sans dépendances, avec /Title UTF-16BE."""
    valid = [p for p in images if p.exists()]
    if not valid:
        raise FileNotFoundError("Aucune image trouvée pour le PDF LinkedIn")
    objs: list[bytes] = []
    n = len(valid)
    # 1: Catalog, 2: Pages, 3: Info, puis 3 objets par page: Page, Content, XObject Image
    pages_kids = " ".join(f"{4 + i * 3} 0 R" for i in range(n))
    title_hex = ("FEFF" + title.encode("utf-16-be").hex()).upper()
    objs.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objs.append(f"2 0 obj\n<< /Type /Pages /Kids [{pages_kids}] /Count {n} >>\nendobj\n".encode("ascii"))
    objs.append(f"3 0 obj\n<< /Title <{title_hex}> /Producer (ePerformance Blog Engine) >>\nendobj\n".encode("ascii"))
    for i, img_p in enumerate(valid):
        raw = img_p.read_bytes()
        w_px, h_px = _jpeg_size(raw)
        pw = 810.0
        ph = round(pw * h_px / w_px, 2)
        p_id, c_id, i_id = 4 + i * 3, 5 + i * 3, 6 + i * 3
        stream_txt = f"q {pw:.2f} 0 0 {ph:.2f} 0 0 cm /Im0 Do Q\n".encode("ascii")
        objs.append(
            f"{p_id} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {pw:.2f} {ph:.2f}] "
            f"/Resources << /XObject << /Im0 {i_id} 0 R >> >> /Contents {c_id} 0 R >>\nendobj\n".encode("ascii")
        )
        objs.append(
            f"{c_id} 0 obj\n<< /Length {len(stream_txt)} >>\nstream\n".encode("ascii")
            + stream_txt + b"\nendstream\nendobj\n"
        )
        objs.append(
            f"{i_id} 0 obj\n<< /Type /XObject /Subtype /Image /Width {w_px} /Height {h_px} "
            f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(raw)} >>\nstream\n".encode("ascii")
            + raw + b"\nendstream\nendobj\n"
        )
    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(buf))
        buf.extend(obj)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info 3 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    out_pdf.write_bytes(bytes(buf))
    return out_pdf


def _lire_txt(dossier: Path, nom_fichier: str | None) -> str:
    if not nom_fichier:
        return ""
    p = dossier / nom_fichier
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""


def _envoyer_v2(dossier: Path, m: dict, jour: dt.date | None = None) -> None:
    """Manifeste de la fabrique : le plan du jour, puis chaque média à son heure avec ses textes prêts à coller."""
    _tg_text(horaires.plan(m, jour))
    envois = horaires.ranger(m["envois"])
    for rang, envoi in enumerate(envois, 1):
        entete = " · ".join(x for x in (f"{rang}/{len(envois)}", envoi["heure"], envoi["titre"]) if x)
        medias = [dossier / f for f in envoi.get("fichiers", [])]
        genre = envoi["type"]
        if genre == "video":
            dimensions = {"supports_streaming": "true", "width": "1080", "height": "1920"}
            _tg_send_media("sendVideo", "video", medias[0], entete, None, dimensions)
        elif genre == "photo":
            _tg_send_media("sendPhoto", "photo", medias[0], entete)
        elif genre == "album":
            _tg_send_album(medias, entete)
        elif genre == "pdf":
            with tempfile.TemporaryDirectory() as tmp:
                pdf = _construire_pdf_jpeg(medias, envoi["titre_pdf"], Path(tmp) / envoi["nom"])
                _tg_send_media("sendDocument", "document", pdf, entete)
        for titre, fichier, *direct in envoi.get("textes", []):
            texte = direct[0] if direct else _lire_txt(dossier, fichier)
            if texte:
                _tg_copiable(titre, texte)


def envoyer_pack_telegram(slug: str, url: str) -> bool:
    dossier = BLOG / "_reseaux" / slug
    manifest_path = dossier / "manifest.json"
    if not manifest_path.exists():
        return False
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    if m.get("version") == 2:
        _envoyer_v2(dossier, m)
        return True

    # 1. Facebook
    fb = m.get("facebook", {})
    if fb:
        fb_txt = _lire_txt(dossier, fb.get("caption_file"))
        v45 = dossier / fb["video_feed"] if fb.get("video_feed") else None
        v916 = dossier / fb["video_reels"] if fb.get("video_reels") else None
        etapes = [dossier / x for x in fb.get("images_etapes", [])]
        if v45 and v45.exists():
            _tg_send_media("sendVideo", "video", v45,
                           f"[FACEBOOK · FIL 4:5] {m.get('title', slug)}",
                           None, {"supports_streaming": "true", "width": "1080", "height": "1350"})
        if v916 and v916.exists():
            _tg_send_media("sendVideo", "video", v916,
                           f"[FACEBOOK · REEL 9:16] {m.get('title', slug)}",
                           None, {"supports_streaming": "true", "width": "1080", "height": "1920"})
        if etapes:
            _tg_send_album(etapes, f"[FACEBOOK · VISUELS FIXES 4:5] {m.get('title', slug)}", None)
        if fb_txt:
            _tg_text(f"[FACEBOOK · TEXTE DU POST]\n\n{fb_txt}")

    # 2. Instagram
    ig = m.get("instagram", {})
    if ig:
        ig_txt = _lire_txt(dossier, ig.get("caption_file"))
        slides = [dossier / x for x in ig.get("slides", [])]
        _tg_send_album(slides, f"[INSTAGRAM · CARROUSEL 4:5] {m.get('title', slug)}",
                       f"[INSTAGRAM · LÉGENDE DU POST]\n\n{ig_txt}" if ig_txt else None)

    # 3. LinkedIn
    li = m.get("linkedin", {})
    if li:
        li_txt = _lire_txt(dossier, li.get("caption_file"))
        pdf_name = li.get("pdf") or f"{slug}-carrousel-linkedin.pdf"
        pdf_path = dossier / pdf_name if li.get("pdf") else None
        pdf_pages = [dossier / x for x in li.get("pdf_pages", [])]
        pdf_title = li.get("pdf_title", "")
        gen_tmp_pdf: Path | None = None
        try:
            if (not pdf_path or not pdf_path.exists()) and pdf_pages:
                gen_tmp_pdf = Path(tempfile.gettempdir()) / pdf_name
                _construire_pdf_jpeg(pdf_pages, pdf_title, gen_tmp_pdf)
                pdf_path = gen_tmp_pdf
            if pdf_path and pdf_path.exists():
                header = f"[LINKEDIN · PDF CARROUSEL 10 PAGES]\nTitre SEO du PDF : {pdf_title}"
                _tg_send_media("sendDocument", "document", pdf_path, header,
                               f"[LINKEDIN · TEXTE DU POST]\n\n{li_txt}" if li_txt else None)
            elif li_txt:
                _tg_text(f"[LINKEDIN · TEXTE DU POST]\nTitre PDF : {pdf_title}\n\n{li_txt}")
        finally:
            if gen_tmp_pdf is not None:
                gen_tmp_pdf.unlink(missing_ok=True)

    # 4. Fiche Google Business Profile
    gbp = m.get("fiche_google", {})
    if gbp:
        gbp_txt = _lire_txt(dossier, gbp.get("caption_file"))
        gbp_img = dossier / gbp["image"] if gbp.get("image") else None
        gbp_url = gbp.get("link_utm", f"{url}?utm_source=gbp&utm_medium=post&utm_campaign={slug}")
        bloc_gbp = f"[FICHE GOOGLE · POST PRÊT À PUBLIER]\n\n{gbp_txt}\n\nBouton « En savoir plus » :\n{gbp_url}"
        if gbp_img and gbp_img.exists():
            _tg_send_media("sendPhoto", "photo", gbp_img, f"[FICHE GOOGLE · IMAGE 4:3] {m.get('title', slug)}", bloc_gbp)
        else:
            _tg_text(bloc_gbp)

    return True


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("slug")
    p.add_argument("--attendre", type=int, default=300, help="secondes d'attente de la mise en ligne")
    args = p.parse_args()
    url = f"{SITE}/blog/{args.slug}"
    if args.attendre > 0 and not attendre_en_ligne(url, args.attendre):
        notifier(f"Article publié dans le dépôt mais pas encore en ligne après {args.attendre} s : {url}")
        return 1
    code = indexnow(args.slug)
    redir = redirections(args.slug)
    print(f"Redirections : {redir}")
    notifier(f"Article publié : {url}\nIndexNow : HTTP {code} ; redirections : {redir}")
    envoye = envoyer_pack_telegram(args.slug, url)
    print(f"Pack réseaux Telegram : {'envoyé' if envoye else 'absent'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
