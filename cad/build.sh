#!/usr/bin/env bash
# Rebuild everything: CAD -> STL/STEP -> 3MF, then check for collisions. Run from cad/:  ./build.sh
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out
python3 stand.py out 15
python3 export_mesh.py
python3 export_3mf.py
python3 export_parts.py
python3 check.py
python3 light_cube.py
echo "Done. Print files are in cad/out/."
