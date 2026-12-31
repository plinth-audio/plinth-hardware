# AGENTS.md – plinth hardware

Notes for AI coding agents (and humans) working in this repository. Read [README.md](README.md) first.

## What this is
The 3D-printed enclosure of plinth: a 250 mm wide base with a tilted 8.8″ bar display (front tilted back by 15°),
a clear 5 mm acrylic sheet the record cover leans against, and room inside for a Raspberry Pi Zero 2 W, the display
driver board, a USB sound card with two microphones or an INMP441 I2S microphone, and two push buttons ("dots"). One USB-C cable at the back.
Built with **CadQuery** (Python).

| File | Role |
|---|---|
| `cad/stand.py` | The parametric model. **The only source of all dimensions** (parameters at the top). |
| `cad/components.py` | Simple bodies of the electronics inside (display, boards, buttons, cables) in world coordinates |
| `cad/check.py` | Collision check of `components.py` (plus acrylic, ledge, pins, feet) against base and bottom plate |
| `cad/export_mesh.py`, `export_3mf.py`, `export_parts.py` | STL and ready-to-print 3MF files (Bambu Studio projects) |
| `cad/bambu_project_settings.config`, `make_bambu_project.py` | Printer/filament/process template embedded in every 3MF |
| `cad/light_cube.py` | The light cube: geometry, print files and checks in one file, independent of the stand |
| `cad/build.sh` | Runs everything above; output goes to `cad/out/` (not in git, attached to releases) |

Coordinates: x across (−125 left … +125 right, seen from the front), y towards the back, z up, millimetres.
"Front coordinates" are before the 15° rotation about the x axis.

## Build and check
```bash
python3 -m venv .venv && .venv/bin/pip install -r cad/requirements.txt
cd cad && PATH="$PWD/../.venv/bin:$PATH" ./build.sh
```
A build takes a few minutes. It must end with `OK, no collisions`.

Version 3 (printed and built with a Zero 2 W and an INMP441): all boards sit on a carrier behind the display
(`make_carrier`), the bottom plate is only a lid. Not tried yet: a finished stand with a full-size Pi or with the fan. `check.py` covers a full-size Pi and a Zero, sliding the carrier in, and screwdriver access.
The microphone sits at the back wall in a plug-in holder (`make_mic_holder`): one for the USB sound card, one for an
round INMP441 I2S board. The base is the same for both; `print_test_mic.3mf` tests the fit. Files named `print_test_*` and
`test_*` are fit tests for development and are not attached to releases.
`manual/` draws the assembly (`steps.py` = order, views and arrows). After a change to a part or to the order, rebuild the
pictures with `make.sh` and update `docs/build/` in the software repo. `render.py` computes the lines itself from depth and
surface direction, because Blender's Freestyle left gaps in long edges.

After **every** geometry change:
1. Rebuild with `build.sh` (never edit generated files in `cad/out/`).
2. All intersection volumes in the `check.py` output must be `0.000`.
3. All printed STLs must be watertight (`trimesh.load(f).is_watertight`). `base.stl` (assembly orientation, not
   printed) is known not to be; `base_print.stl` must be.
4. If a new part goes inside the enclosure, add it to `components.py` so it is checked too.
5. Optionally slice the 3MF from the command line to check print time and warnings:
   `BambuStudio --slice 1 --export-3mf out/sliced.3mf out/print_base_and_plate.3mf`.

## Rules
- Change dimensions only in `stand.py` (light cube: `light_cube.py`), never by patching meshes.
- **Printability without slicer supports** is a design goal: overhangs ≤ 45°, chamfers instead of flat ceilings,
  bridges where needed. The base prints upside down on its top surface. Small holes print about 0.2–0.3 mm tighter.
- For fits, prefer a small test print with several sizes in one 3MF over guessing.
- Reference printer: Bambu Lab X1C, 0.4 mm nozzle, PLA. Per-object print settings live in the 3MF
  (`Metadata/model_settings.config`), open with "Open as project".
- No soldering, one USB-C cable, rounded contact surfaces for record covers – these are fixed requirements.
- Keep the software repo (`plinth-audio/plinth`) in mind: GPIO pins, display orientation and sound card placement
  must match what `setup.sh` and the button service expect.
- English everywhere (code, comments, file names, docs).

## Licence
CC BY-NC-SA 4.0: free for noncommercial use; selling prints or kits needs permission (see
[COMMERCIAL.md](COMMERCIAL.md)). Don't call it "open source". Contributions need the agreement in
[CONTRIBUTING.md](CONTRIBUTING.md).
