#!/usr/bin/env bash
# Build a film and push it to the repository so the Mac's built-in browser can render it on the GPU.
# Usage: bash publish.sh <film> <models,comma,separated>
# Prints the render URL. The user opens it in Chrome or Safari on the Mac: it renders picture + sound on the GPU
# and downloads <film>-<date>-<time>.mp4 by itself. Nobody needs to watch or poll it.
set -euo pipefail
cd "$(dirname "$0")"
FILM=$1; MODELS=$2
node tools/build_film.mjs "$FILM" "$MODELS" | tail -1
cd ..
rm -rf "$FILM" && cp -r "studio/dist/$FILM/share" "$FILM"
git add -A "$FILM" studio && git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit -qm "Film: $FILM" || true
git -c push.negotiate=true push -u origin HEAD 2>&1 | tail -1
SHA=$(git rev-parse --short HEAD)
OWNER_REPO=$(git remote get-url origin | sed -E 's#.*github.com[/:]([^/]+/[^/.]+)(\.git)?#\1#')
echo "RENDER_URL=https://raw.githack.com/$OWNER_REPO/$SHA/$FILM/index.html#render"
