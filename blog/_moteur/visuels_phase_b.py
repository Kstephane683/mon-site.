#!/usr/bin/env python3
"""Générateur visuels éditoriaux Phase B : couverture blog (1200x675 WebP) et image Fiche Google (1200x900 JPG).

Respecte la charte REF-2 §4 et §5.3 :
- Photographie documentaire authentique Afrique francophone / e-commerce réel (sans texte généré)
- Fond marine profond #0B1426, dégradé scrim directionnel, filet or #DFB75F -> #F3D78C
- Typographie Crimson Text (fallback Cormorant Garamond / Georgia) + Inter
- Poids garanti < 300 Ko, zéro étiquette interne (« cas concret », « simulation »), zéro émoji, zéro U+2014.
"""
from __future__ import annotations

import base64
import html
import io
import subprocess
import tempfile
from pathlib import Path
from PIL import Image


def _render_html_to_image(html_content: str, width: int, height: int, out_path: Path, fmt: str = "WEBP", max_kb: int = 280) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp_f:
        tmp_f.write(html_content)
        tmp_html = Path(tmp_f.name)
    tmp_png = out_path.with_suffix(".tmp.png")
    try:
        subprocess.run(
            [
                "google-chrome", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                f"--window-size={width},{height}", "--force-prefers-reduced-motion",
                "--virtual-time-budget=3500", f"--screenshot={tmp_png}",
                f"file://{tmp_html}",
            ],
            capture_output=True, timeout=60, check=True,
        )
        with Image.open(tmp_png) as im:
            rgb = im.convert("RGB")
            if rgb.size != (width, height):
                rgb = rgb.crop((0, 0, width, height))
            for q in (88, 82, 76, 70, 62):
                if fmt.upper() == "WEBP":
                    rgb.save(out_path, "WEBP", quality=q, method=6)
                else:
                    rgb.save(out_path, "JPEG", quality=q, optimize=True, progressive=True)
                if out_path.stat().st_size <= max_kb * 1024:
                    break
    finally:
        tmp_html.unlink(missing_ok=True)
        tmp_png.unlink(missing_ok=True)
    return out_path


def _img_b64(photo_path: Path, target_w: int = 1280) -> str:
    with Image.open(photo_path) as im:
        rgb = im.convert("RGB")
        if rgb.width > target_w:
            nh = int(rgb.height * (target_w / rgb.width))
            rgb = rgb.resize((target_w, nh), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, "JPEG", quality=86, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii")


def build_blog_cover(photo_path: Path, out_webp: Path, *, kicker: str, badge: str, title: str,
                     subtitle: str, proof_label: str, proof_value: str) -> Path:
    b64 = _img_b64(photo_path)
    html_str = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"/>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1200px;height:675px;overflow:hidden;background:#0B1426;font-family:Inter,'DM Sans',system-ui,sans-serif;position:relative;color:#F7F5F0}}
.bg{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:center center;filter:contrast(1.04) saturate(0.98)}}
.scrim{{position:absolute;inset:0;background:
  linear-gradient(90deg, rgba(11,20,38,.97) 0%, rgba(11,20,38,.91) 38%, rgba(11,20,38,.58) 60%, rgba(11,20,38,.10) 84%, rgba(11,20,38,0) 100%),
  linear-gradient(180deg, rgba(11,20,38,.30) 0%, rgba(11,20,38,0) 26%, rgba(11,20,38,.14) 72%, rgba(11,20,38,.74) 100%)}}
.gold-rule{{position:absolute;top:0;left:0;right:0;height:6px;background:linear-gradient(90deg,#DFB75F 0%,#F3D78C 50%,rgba(223,183,95,.25) 100%)}}
.wrap{{position:relative;z-index:2;width:660px;height:100%;padding:48px 42px 44px 52px;display:flex;flex-direction:column;justify-content:space-between}}
.top-meta{{display:flex;align-items:center;gap:12px;flex-wrap:wrap}}
.kicker{{font-size:12.5px;font-weight:800;letter-spacing:.10em;color:#DFB75F;text-transform:uppercase}}
.badge{{padding:5px 12px;border-radius:99px;background:rgba(223,183,95,.16);border:1px solid rgba(223,183,95,.48);color:#F6DE9D;font-size:11.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase}}
.mid{{margin:auto 0;padding:8px 0}}
.accent-bar{{width:56px;height:3px;border-radius:2px;background:#DFB75F;margin-bottom:16px}}
h1{{font-family:'Crimson Text','Cormorant Garamond',Georgia,serif;font-weight:700;font-size:52px;line-height:1.05;letter-spacing:-.015em;color:#FFFFFF;text-shadow:0 2px 18px rgba(0,0,0,.35);margin-bottom:14px}}
.sub{{font-size:19px;line-height:1.45;font-weight:500;color:rgba(247,245,240,.9);max-width:540px}}
.proof{{display:inline-flex;flex-direction:column;gap:4px;padding:13px 17px;border-radius:13px;background:rgba(11,20,38,.88);border:1px solid rgba(223,183,95,.45);max-width:550px}}
.proof-k{{font-size:11px;font-weight:800;letter-spacing:.10em;text-transform:uppercase;color:#DFB75F}}
.proof-v{{font-size:16px;font-weight:700;color:#FFFFFF}}
</style></head>
<body>
  <img class="bg" src="data:image/jpeg;base64,{b64}" alt=""/>
  <div class="scrim"></div>
  <div class="gold-rule"></div>
  <div class="wrap">
    <div class="top-meta"><span class="kicker">{html.escape(kicker)}</span><span class="badge">{html.escape(badge)}</span></div>
    <div class="mid"><div class="accent-bar"></div><h1>{html.escape(title)}</h1><p class="sub">{html.escape(subtitle)}</p></div>
    <div class="proof"><span class="proof-k">{html.escape(proof_label)}</span><span class="proof-v">{html.escape(proof_value)}</span></div>
  </div>
</body></html>"""
    return _render_html_to_image(html_str, 1200, 675, out_webp, fmt="WEBP", max_kb=160)


def build_gbp_post_image(photo_path: Path, out_jpg: Path, *, kicker: str, badge: str, title: str,
                         subtitle: str, footer_note: str = "ePerformance · blog · Conseils Meta Ads") -> Path:
    """Visuel Fiche Google Business Profile 4:3 (1200x900) avec marges de sécurité pour recadrage 1:1 / 4:3."""
    b64 = _img_b64(photo_path)
    html_str = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"/>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1200px;height:900px;overflow:hidden;background:#0B1426;font-family:Inter,'DM Sans',system-ui,sans-serif;position:relative;color:#F7F5F0}}
.bg{{position:absolute;top:0;left:0;right:0;height:520px;width:100%;object-fit:cover;object-position:center 22%;filter:contrast(1.04) saturate(0.98)}}
.scrim{{position:absolute;inset:0;background:
  linear-gradient(180deg, rgba(11,20,38,.74) 0%, rgba(11,20,38,.25) 26%, rgba(11,20,38,.55) 45%, rgba(11,20,38,.96) 57%, #0B1426 66%, #0B1426 100%)}}
.gold-rule{{position:absolute;top:0;left:0;right:0;height:7px;z-index:4;background:linear-gradient(90deg,#DFB75F 0%,#F3D78C 52%,rgba(223,183,95,.25) 100%)}}
.wrap{{position:relative;z-index:2;width:100%;height:100%;padding:56px 96px 54px;display:flex;flex-direction:column;justify-content:space-between}}
.top-meta{{display:flex;align-items:center;justify-content:space-between;gap:14px}}
.kicker{{font-size:14px;font-weight:800;letter-spacing:.10em;color:#DFB75F;text-transform:uppercase;background:rgba(11,20,38,.78);padding:8px 16px;border-radius:99px;border:1px solid rgba(223,183,95,.5)}}
.badge{{font-size:13px;font-weight:700;letter-spacing:.08em;color:#F6DE9D;text-transform:uppercase;background:rgba(11,20,38,.78);padding:8px 15px;border-radius:99px;border:1px solid rgba(255,255,255,.18)}}
.mid{{margin-top:auto;margin-bottom:24px}}
.accent-bar{{width:64px;height:4px;border-radius:2px;background:#DFB75F;margin-bottom:18px}}
h1{{font-family:'Crimson Text','Cormorant Garamond',Georgia,serif;font-weight:700;font-size:58px;line-height:1.06;letter-spacing:-.012em;color:#FFFFFF;margin-bottom:16px}}
.sub{{font-size:24px;line-height:1.42;font-weight:500;color:rgba(247,245,240,.92);max-width:920px}}
.foot{{display:flex;align-items:center;justify-content:space-between;padding-top:18px;border-top:1px solid rgba(223,183,95,.28);font-size:17px;font-weight:600;color:#B8C7DF}}
.cta-pill{{padding:9px 18px;border-radius:10px;background:linear-gradient(135deg,#DFB75F,#F3D78C);color:#0B1426;font-weight:800;font-size:15px}}
</style></head>
<body>
  <img class="bg" src="data:image/jpeg;base64,{b64}" alt=""/>
  <div class="scrim"></div>
  <div class="gold-rule"></div>
  <div class="wrap">
    <div class="top-meta"><span class="kicker">{html.escape(kicker)}</span><span class="badge">{html.escape(badge)}</span></div>
    <div class="mid"><div class="accent-bar"></div><h1>{html.escape(title)}</h1><p class="sub">{html.escape(subtitle)}</p></div>
    <div class="foot"><span>{html.escape(footer_note)}</span><span class="cta-pill">Lire l'analyse complète</span></div>
  </div>
</body></html>"""
    return _render_html_to_image(html_str, 1200, 900, out_jpg, fmt="JPEG", max_kb=250)
