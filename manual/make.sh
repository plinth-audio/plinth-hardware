#!/usr/bin/env bash
# Build the assembly instructions and dimension drawings from the CAD model:
#   manual/make.sh OUT_DIR      (e.g. ../plinth/docs/build/assembly)
# Needs the CAD venv (../.venv with cadquery), Blender (BLENDER=…) and Python 3 with Pillow.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; CAD="$HERE/../cad"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"
WORK="${WORK:-$(mktemp -d)}"; mkdir -p "$WORK/parts" "$WORK/render"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
PY="${PY:-$HERE/../../.venv/bin/python}"
(cd "$CAD" && PYTHONPATH="$CAD" "$PY" "$HERE/export_parts.py" "$WORK/parts")
python3 "$HERE/steps.py" "$WORK/parts/parts.json"
"$BLENDER" -b --factory-startup -P "$HERE/render.py" -- "$WORK/parts" "$HERE/steps.json" "$WORK/render" > "$WORK/blender.log" 2>&1
python3 "$HERE/compose.py" "$WORK/render" "$HERE/steps.json" "$OUT"
python3 "$HERE/wiring.py" "$OUT"
python3 "$HERE/solder.py" "$OUT"
python3 "$HERE/overview.py" "$WORK/render" "$OUT/parts.png"
python3 "$HERE/drawings.py" spec "$WORK/parts/parts.json" "$WORK/drawings.json"
"$BLENDER" -b --factory-startup -P "$HERE/render.py" -- "$WORK/parts" "$WORK/drawings.json" "$WORK/render" >> "$WORK/blender.log" 2>&1
python3 "$HERE/drawings.py" sheet "$WORK/render" "$WORK/parts/parts.json" "$OUT"
echo "Assembly images and dimension drawings in $OUT"
