<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/plinth-audio/plinth/main/docs/assets/logo/logo-dark.svg">
  <img src="https://raw.githubusercontent.com/plinth-audio/plinth/main/docs/assets/logo/logo-light.svg" alt="plinth" width="200">
</picture>

# plinth – hardware

The enclosure of [plinth](https://github.com/plinth-audio/plinth), a record stand with an 8.8″ bar display that
reacts to the music in the room.

[![Print files](https://img.shields.io/github/v/release/plinth-audio/plinth-hardware?sort=semver&label=print%20files)](https://github.com/plinth-audio/plinth-hardware/releases/latest)
[![Build guide](https://img.shields.io/badge/build%20guide-docs-informational)](https://plinth-audio.github.io/plinth/build/)
[![License](https://img.shields.io/badge/license-CC%20BY--NC--SA%204.0-blue)](LICENSE.txt)

| Folder | What it is |
|---|---|
| `cad/stand.py` | The parametric model (CadQuery, Python). **All dimensions live here.** |
| `cad/build.sh` | Rebuilds everything: STEP, STL and ready-to-print 3MF files for Bambu Studio, plus collision checks. |
| `cad/components.py`, `cad/check.py` | Simple models of the electronics inside and the collision check against them. |

The print files – attached to every [release](https://github.com/plinth-audio/plinth-hardware/releases/latest), or in `cad/out/` after building them yourself:

| File | Contents |
|---|---|
| `print_base_and_plate.3mf` | Base (upside down) and bottom plate on one 256 mm plate |
| `print_all_parts.3mf` | Everything except the base: bottom plate, edge cap, display clamps, ledge, pins, dots, feet |
| `print_installation_parts.3mf` | Display clamps, ledge, pins and dots |
| `print_feet.3mf` | Four feet (TPU recommended) |
| `print_edge_cap.3mf` | Cap for the top edge of the acrylic sheet |
| `print_bottom_plate.3mf` | Bottom plate on its own |
| `plinth.step` | The assembled stand for other CAD programs |

You do not need to run any code to print a stand. A GitHub Action builds all files from `cad/stand.py` whenever a
version tag (`v2.0.0` …) is pushed and attaches them to the release.

## Build the files yourself

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r cad/requirements.txt
cd cad && ./build.sh
```

The output lands in `cad/out/`.

## Assembly instructions

`manual/` turns the CAD model into IKEA-style assembly drawings (Blender line art, arrows and parts boxes added
with Pillow) a wiring diagram and dimension drawings (`manual/drawings.py`). `manual/make.sh ../plinth/docs/build/assembly` rebuilds all images after a CAD
change; the steps are defined in `manual/steps.py`. Needs Blender, the CAD venv and Python 3 with Pillow.

## License

Free for **personal and other noncommercial use**: print it, change it, share it.
Selling printed parts or kits needs permission – see [COMMERCIAL.md](COMMERCIAL.md).

Design files and documentation: [CC BY-NC-SA 4.0](LICENSE.txt).
