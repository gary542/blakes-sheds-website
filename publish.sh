#!/usr/bin/env bash
# Rebuild the site and publish site/ to the `deploy` branch (the branch Hostinger pulls into public_html).
set -euo pipefail
cd "$(dirname "$0")"
python3 build.py
git add -A
git diff --cached --quiet || git commit -m "Rebuild site"
git subtree split --prefix site -b deploy >/dev/null
git push origin main deploy
echo "Pushed. Now pull it on Hostinger (hPanel > Websites > Manage > Advanced > Git > Deploy, or the API) and then clear the website cache."
