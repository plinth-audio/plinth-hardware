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
| `cad/light_cube.py` | The [light cube](https://plinth-audio.github.io/plinth/cubes/), a small lamp that glows with the music. Its software is in [plinth-cubes](https://github.com/plinth-audio/plinth-cubes). |

The print files – attached to every [release](https://github.com/plinth-audio/plinth-hardware/releases/latest), or in `cad/out/` after building them yourself:

| File | Contents |
|---|---|
| `print_base_and_plate.3mf` | Base (upside down) and bottom plate on one 256 mm plate |
| `print_installation_parts.3mf` | Carrier for the boards, both microphone holders, ledge, pins and dots |
| `print_feet.3mf` | Four feet (TPU recommended) |
| `print_edge_cap.3mf` | Cap for the top edge of the acrylic sheet |
| `print_all_parts.3mf` | Everything except the base and the microphone holders on one plate |
| `print_bottom_plate.3mf`, `print_carrier.3mf`, `print_mic_holders.3mf`, `print_mic_holder_i2s.3mf` | Single parts, if you need one again |
| `plinth.step` | The assembled stand for other CAD programs |
| `print_cube_light_base.3mf`, `print_cube_light_hood.3mf` | Light cube: base (dark) and hood (white) |

**Version 3** holds all boards on one carrier behind the display, takes a USB sound card or a small INMP441 microphone at
the back wall, and has ventilation slots, posts for full-size Raspberry Pis and a mount for a 60 mm fan (the last two are
not tested in a finished stand yet). Version 2 stays available as
[release v2.0.0](https://github.com/plinth-audio/plinth-hardware/releases/tag/v2.0.0).

You do not need to run any code to print a stand. A GitHub Action builds all files from `cad/stand.py` and `cad/light_cube.py` whenever a
version tag (`v3.0.0` …) is pushed and attaches them to the release.

## Build the files yourself

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r cad/requirements.txt
cd cad && ./build.sh
```

The output lands in `cad/out/`.

## Assembly instructions

`manual/` turns the CAD model into IKEA-style assembly drawings (Blender line art, arrows and parts boxes added
with Pillow), wiring diagrams and dimension drawings (`manual/drawings.py`). `manual/make.sh ../plinth/docs/build/assembly` rebuilds all images after a CAD
change; the steps are defined in `manual/steps.py`. `manual/cube.sh ../plinth/docs/cubes/assembly` does the same for the light
cube, `manual/cube_photo.py` renders its title picture. Needs Blender, the CAD venv and Python 3 with Pillow.

## License

Free for **personal and other noncommercial use**: print it, change it, share it.
Selling printed parts or kits needs permission – see [COMMERCIAL.md](COMMERCIAL.md).

Design files and documentation: [CC BY-NC-SA 4.0](LICENSE.txt).
