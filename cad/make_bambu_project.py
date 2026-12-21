"""Create the project settings (Metadata/project_settings.config) for the print 3MF files.

Without this file Bambu Studio reports that the 3MF was made with an old version and loads geometry only –
then the per-part settings are missing too. So we ship a complete project configuration:
Bambu Lab X1 Carbon 0.4, "0.20mm Standard @BBL X1C", "Bambu PLA Wood @BBL X1C", Textured PEI Plate.
Printer/filament can be changed as usual after opening; the per-part settings stay.

Needs Bambu Studio only once to generate; the result is in the repo as cad/bambu_project_settings.config.
Run (from cad/):  python3 make_bambu_project.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import zipfile

APP = "/Applications/BambuStudio.app"
PROFILES = f"{APP}/Contents/Resources/profiles/BBL"
MACHINE, PROCESS, FILAMENT = "Bambu Lab X1 Carbon 0.4 nozzle", "0.20mm Standard @BBL X1C", "Bambu PLA Wood @BBL X1C"
BED_TYPE = "Textured PEI Plate"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bambu_project_settings.config")
META = {"type", "name", "inherits", "from", "setting_id", "instantiation", "description"}


def find(name: str) -> str:
    for sub in ("machine", "process", "filament"):
        p = os.path.join(PROFILES, sub, name + ".json")
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


def resolved(name: str) -> dict:
    """Profile with all inherited values (parents first, child overrides)."""
    chain, cur = [], name
    while cur:
        d = json.load(open(find(cur)))
        chain.append(d)
        cur = d.get("inherits")
    out: dict = {}
    for d in reversed(chain):
        out.update({k: v for k, v in d.items() if k not in META})
    return out


def base_config() -> dict:
    """Complete set of all keys in the right format: from the Bambu command line for a test piece."""
    with tempfile.TemporaryDirectory() as tmp:
        stl = os.path.join(tmp, "w.stl")
        tri = [((0, 0, 0), (0, 10, 0), (10, 0, 0)), ((0, 0, 0), (10, 0, 0), (0, 0, 10)),
               ((0, 0, 0), (0, 0, 10), (0, 10, 0)), ((10, 0, 0), (0, 10, 0), (0, 0, 10))]     # closed tetrahedron
        with open(stl, "w") as f:
            f.write("solid w\n")
            for t in tri:
                f.write("facet normal 0 0 0\nouter loop\n" + "".join(f"vertex {x} {y} {z}\n" for x, y, z in t)
                        + "endloop\nendfacet\n")
            f.write("endsolid w\n")
        subprocess.run([f"{APP}/Contents/MacOS/BambuStudio",
                        "--load-settings", f"{find(MACHINE)};{find(PROCESS)}", "--load-filaments", find(FILAMENT),
                        "--outputdir", tmp, "--export-3mf", "p.3mf", stl],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return json.loads(zipfile.ZipFile(os.path.join(tmp, "p.3mf")).read("Metadata/project_settings.config"))


def main():
    cfg = base_config()
    for name in (MACHINE, PROCESS):
        for k, v in resolved(name).items():
            if k in cfg:
                cfg[k] = v
    for k, v in resolved(FILAMENT).items():
        if k in cfg:
            cfg[k] = v if isinstance(v, list) else [v]
    cfg.update({"printer_settings_id": MACHINE, "print_settings_id": PROCESS, "filament_settings_id": [FILAMENT],
                "curr_bed_type": BED_TYPE})
    assert cfg["printable_area"] == ["0x0", "256x0", "256x256", "0x256"], cfg["printable_area"]
    json.dump(cfg, open(OUT, "w"), indent=4, ensure_ascii=False)
    print(f"{OUT}: {len(cfg)} values, bed {cfg['printable_area'][2]}, exclusion zone {cfg['bed_exclude_area']}")


if __name__ == "__main__":
    sys.exit(main())
