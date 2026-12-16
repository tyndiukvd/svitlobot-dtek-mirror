#!/usr/bin/env bash
# Рендерить картинки графіка й публікує їх у гілку images ОДНИМ новим коммітом (force-push):
# історія git не росте, у гілці лежать лише актуальні PNG (+ manifest.json).
# Потрібні: GH_TOKEN, GITHUB_REPOSITORY. Необов'язково: IMAGES_BRANCH (за замовчуванням images).
# Код виходу 2 = частину картинок не вдалося зробити (бот тоді шле текст); крок у workflow continue-on-error.
set -euo pipefail
BRANCH="${IMAGES_BRANCH:-images}"
OUT=/tmp/images
URL="https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
rm -rf "$OUT" "$OUT.git" "$OUT.changed"; mkdir -p "$OUT"
if git ls-remote --exit-code --heads "$URL" "$BRANCH" >/dev/null 2>&1; then
  git clone -q --depth 1 --branch "$BRANCH" "$URL" "$OUT.git"
  cp "$OUT.git"/*.png "$OUT.git"/manifest.json "$OUT"/ 2>/dev/null || true   # наявні картинки не перемальовуємо
fi
rc=0
python scripts/render_images.py "$OUT" || rc=$?
if [ "$rc" -eq 1 ]; then exit 1; fi
if [ -f "$OUT.changed" ]; then
  cd "$OUT"
  git init -q -b "$BRANCH"
  git config user.name "dtek-mirror[bot]"
  git config user.email "actions@users.noreply.github.com"
  git add -A
  git commit -qm "images $(date -u +%FT%TZ)"
  git push -qf "$URL" "HEAD:${BRANCH}"
  echo "images: опубліковано"
else
  echo "images: змін немає"
fi
exit "$rc"
