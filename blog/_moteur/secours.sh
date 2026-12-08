#!/usr/bin/env bash
# Secours de publication du blog (consigne blog 4, §1.3) : lancé par systemd à H + 30 min (07:30 UTC, lun/mer/ven).
# Publie seulement si le workflow GitHub n'a pas tourné : le verrou de publier.py (article déjà en ligne = rien à faire)
# garantit qu'un seul des deux mécanismes publie.
# Travaille dans son propre clone, jamais dans les dossiers de travail des sessions.
set -euo pipefail

DEPOT_URL="https://github.com/Kstephane683/mon-site..git"
DEPOT_GH="Kstephane683/mon-site."
DOSSIER="${HOME}/.local/share/eperformance-blog-secours/depot"
JOURNAL="${HOME}/.local/share/eperformance-blog-secours/secours.log"
mkdir -p "$(dirname "$DOSSIER")"
exec >>"$JOURNAL" 2>&1
echo "=== $(date -u +%FT%TZ) secours ${*:-}"

# Interrupteur : variable du dépôt GitHub (la même que pour le workflow).
BLOG_PAUSE="$(gh variable get BLOG_PAUSE -R "$DEPOT_GH" 2>/dev/null || true)"
export BLOG_PAUSE

# Alertes : canal Telegram existant (même chat que notify_owner.py).
# Redirections : jeton Cloudflare DÉDIÉ, limité à la zone et au droit « Single Redirect »
# (~/.config/eperformance/cloudflare-redirections.env, variable CLOUDFLARE_API_TOKEN), jamais le jeton large.
set -a
# shellcheck disable=SC1091
. "${HOME}/.config/eperformance/hermes-telegram.env"
if [ -f "${HOME}/.config/eperformance/cloudflare-redirections.env" ]; then
  # shellcheck disable=SC1091
  . "${HOME}/.config/eperformance/cloudflare-redirections.env"
fi
set +a
export TELEGRAM_CHAT_ID="${TELEGRAM_SOCIAL_CHAT_ID:-$TELEGRAM_HOME_CHAT_ID}"

if [ ! -d "$DOSSIER/.git" ]; then
  git clone --quiet "$DEPOT_URL" "$DOSSIER"
fi
cd "$DOSSIER"
git fetch --quiet origin main
git reset --quiet --hard origin/main
git clean -fdq

set +e
python3 blog/_moteur/publier.py "$@" | tee /tmp/eperformance-blog-secours.out
code=${PIPESTATUS[0]}
set -e
[ "$code" = "1" ] && exit 1

slug="$(sed -n 's/^publié : https:\/\/eperformance.pro\/blog\/\([^ ]*\) .*/\1/p' /tmp/eperformance-blog-secours.out)"
if [ -z "$(git status --porcelain blog sitemap.xml)" ]; then
  echo "rien à pousser (workflow déjà passé, pause ou file vide)"
  exit 0
fi
if [ "${ESSAI:-0}" = "1" ]; then
  echo "essai à blanc : rien n'est poussé"; git status --short; exit 0
fi
git add -A blog sitemap.xml
git -c user.name="ePerformance" -c user.email="bonjour@eperformance.pro" commit --quiet -m "blog: publication par le secours local ${slug}"
if ! git push --quiet origin HEAD:main; then
  echo "envoi refusé : main a bougé (le workflow a sans doute publié entre-temps), aucune action"
  exit 0
fi
if [ -n "$slug" ]; then
  python3 blog/_moteur/apres_publication.py "$slug" --attendre 600 || true
fi
