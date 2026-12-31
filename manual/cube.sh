#!/usr/bin/env bash
# Build the assembly pictures of the light cube from the CAD model:
#   manual/cube.sh OUT_DIR      (e.g. ../plinth/docs/cubes/assembly)
# Needs the same as make.sh.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; CAD="$HERE/../cad"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"
WORK="${WORK:-$(mktemp -d)}"; mkdir -p "$WORK/parts" "$WORK/render"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
PY="${PY:-$HERE/../../.venv/bin/python}"
PYTHONPATH="$CAD" "$PY" "$HERE/cube_parts.py" "$WORK/parts" "$WORK/steps.json"
"$BLENDER" -b --factory-startup -P "$HERE/render.py" -- "$WORK/parts" "$WORK/steps.json" "$WORK/render" > "$WORK/blender.log" 2>&1
python3 "$HERE/compose.py" "$WORK/render" "$WORK/steps.json" "$OUT"
python3 "$HERE/overview.py" "$WORK/render" "$OUT/parts.png" cube
echo "Pictures of the light cube in $OUT"
