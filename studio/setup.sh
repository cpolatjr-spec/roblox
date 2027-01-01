#!/usr/bin/env bash
# One-time setup of the studio in a fresh workspace (Linux, Python 3.11, Node 18+, ffmpeg, Chrome).
# Usage: bash setup.sh        (run from the studio folder; takes a few minutes)
set -euo pipefail
cd "$(dirname "$0")"
echo "== Python env: Blender (bpy), Kokoro TTS, numpy/scipy/opencv"
[ -d .venv ] || uv venv --python 3.11 .venv >/dev/null
uv pip install --python .venv/bin/python bpy "kokoro-onnx==0.6.1" soundfile scipy scikit-image >/dev/null
python3 -c "import numpy, scipy, cv2" 2>/dev/null || pip install --break-system-packages numpy scipy opencv-python-headless >/dev/null
echo "== Node packages: three, puppeteer-core, fonts, mp4-muxer"
npm install --silent >/dev/null
echo "== Voice model (Kokoro v1.0, from GitHub)"
mkdir -p models
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s models/$f ] || curl -sL --max-time 600 -o models/$f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f
done
echo "== Textures"
python3 tools/make_textures.py >/dev/null
echo "== Shop sign font (the street model needs it)"
FD=/usr/share/fonts/truetype/google-fonts/ofl/crimsontext
[ -s $FD/CrimsonText-Regular.ttf ] || { mkdir -p $FD && curl -sfL -o $FD/CrimsonText-Regular.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/crimsontext/CrimsonText-Regular.ttf; }
echo "== Shared models (Blender). Each film's own model builders are listed in FILMS.md"
for s in build_characters build_street build_palace build_sets build_crystal; do .venv/bin/python blender/$s.py 2>&1 | grep -E "exported|Error:" | grep -v numpy || true; done
ls assets/*.glb
echo "== Ready"
