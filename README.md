# ePerformance : site eperformance.pro

Site statique (HTML, CSS, JavaScript). Cloudflare Pages publie la branche `main` avec `python3 _cloudflare/construire.py`.
Chaque autre branche envoyée a son propre aperçu, jamais indexé et jamais mesuré.

L'application, la page d'atterrissage et la page Tarifs sont sur `ads.eperformance.pro`, dans un autre dépôt.

## Ce que contient le dépôt

| Emplacement | Rôle |
|---|---|
| `index.html`, `contact/` | Accueil et contact |
| `blog/` | Articles, page fondateur (`auteur/`), articles à paraître (`_a-paraitre/`), gabarits et moteur |
| `mentions-legales.html`, `politique-confidentialite.html`, `cookies.html`, `404.html` | Pages légales et page d'erreur |
| `_redirects` | Anciennes adresses (301) et liens courts (302) |
| `functions/api/contact.js` | Réception du formulaire de contact |
| `assets/` | Styles, scripts, images, polices |
| `scripts/`, `.githooks/`, `.github/workflows/` | Contrôles et publication des articles |

Les dossiers et fichiers qui commencent par `_` ou `.` ne sont pas publiés, ni ceux que liste `_config.yml`.

## Liens courts

Ils se règlent dans `_redirects` et mènent à `ads.eperformance.pro`, avec la provenance pour le compteur de visites :
`/ads`, `/tarifs`, `/fb` (Facebook), `/ig` (Instagram), `/in` (LinkedIn), `/tk` (TikTok), `/sc` (Snapchat), `/yt` (YouTube), `/wa` (WhatsApp).

## Règles

- Dépôt public : aucun `.pdf`, `.env`, `.bak`, `package.json`, `.nojekyll`, ni aucun secret.
- Toute page supprimée reçoit une ligne 301 dans `_redirects`.
- Le site vouvoie. Les règles d'écriture des articles sont dans `blog/_moteur/`.

## Avant d'envoyer

```bash
git config core.hooksPath .githooks          # une fois par copie du dépôt
python3 scripts/verifier-blocs-critiques.py
python3 scripts/verifier-secrets.py
python3 -m http.server 8010                  # aperçu sur http://localhost:8010
```
