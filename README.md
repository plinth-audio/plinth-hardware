<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/plinth-audio/plinth/main/docs/assets/logo/logo-dark.svg">
  <img src="https://raw.githubusercontent.com/plinth-audio/plinth/main/docs/assets/logo/logo-light.svg" alt="Plinth" width="200">
</picture>

# Plinth – hardware

The enclosure of [Plinth](https://github.com/plinth-audio/plinth), a record stand with an 8.8″ bar display that
reacts to the music in the room.

> **Status:** version 2 of the enclosure is printed, built and tested. Shopping list, dimension drawings and a
> step-by-step build guide are in the [documentation](https://plinth-audio.github.io/plinth/build/).

| Folder | What it is |
|---|---|
| `cad/stand.py` | The parametric model (CadQuery, Python). **All dimensions live here.** |
| `cad/build.sh` | Rebuilds everything: STEP, STL and ready-to-print 3MF files for Bambu Studio, plus collision checks. |
| `cad/components.py`, `cad/check.py` | Simple models of the electronics inside and the collision check against them. |

The print files in `cad/out/`:

| File | Contents |
|---|---|
| `print_base_and_plate.3mf` | Base (upside down) and bottom plate on one 256 mm plate |
| `print_all_parts.3mf` | Everything except the base: bottom plate, edge cap, display clamps, ledge, pins, dots, feet |
| `print_installation_parts.3mf` | Display clamps, ledge, pins and dots |
| `print_feet.3mf` | Four feet (TPU recommended) |
| `print_edge_cap.3mf` | Cap for the top edge of the acrylic sheet |
| `print_bottom_plate.3mf` | Bottom plate on its own |
| `plinth.step` | The assembled stand for other CAD programs |

Ready-to-print files will be attached to each [release](https://github.com/plinth-audio/plinth-hardware/releases),
so you do not need to run any code to print a stand.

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
