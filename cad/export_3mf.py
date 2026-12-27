"""Print-ready 3MF files for Bambu Studio with stored settings per part.

When opened as a project, Bambu Studio reads the per-object settings from Metadata/model_settings.config
(the values you set via right-click "Add settings" in the object list). Printer,
filament and all other values come from Metadata/project_settings.config (see make_bambu_project.py).

Run (from cad/, after export_mesh.py):  python3 export_3mf.py
"""
from __future__ import annotations

import os
import zipfile

import numpy as np
import trimesh

BED = 256.0                     # Bambu X1C: 256 x 256 mm
EXCLUDE_Y = 28.0                # X1C exclusion zone front left (0..18 x 0..28 mm): parts go behind it
PROJECT = "bambu_project_settings.config"   # printer/process/filament (make_bambu_project.py); without it Bambu only loads geometry
APP = "BambuStudio-02.09.02.65"  # marker so that Bambu Studio opens the file as a project

# Settings per part (Bambu keys). The base is printed upside down on its smooth top (base_print.stl
# is already rotated), 3 walls, 15 % gyroid, 5 top / 4 bottom layers. No slicer supports: the edge of the
# display window is carried by break-off ribs that stand behind the display window (in the model, stand.py print_ribs).
BASE_SETTINGS = {
    "wall_loops": "3",
    "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "5",
    "bottom_shell_layers": "4",
    "enable_support": "0",        # no slicer supports: the break-off ribs in the display pocket are in the model (stand.py)
    "brim_type": "no_brim",       # lies flat on 250 x 86 mm, no brim needed
    # Outer wall always at the same slow speed (instead of up to 200 mm/s per layer): otherwise colour/gloss bands appear
    # wherever something changes inside (wood PLA darkens with temperature/dwell time).
    "outer_wall_speed": "60",
}
PLATE_SETTINGS = {
    "wall_loops": "3",
    "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid",
    "top_shell_layers": "5",
    "bottom_shell_layers": "4",
    "enable_support": "0",
    "brim_type": "no_brim",
}


def upright_on_end(m: trimesh.Trimesh) -> trimesh.Trimesh:
    """Stand the base on its left end: x (width) points up, the acrylic slot runs vertically."""
    m = m.copy()
    m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(-90), [0, 1, 0]))   # x -> z
    return m


def place(m: trimesh.Trimesh, cx: float, cy: float, *extra: trimesh.Trimesh):
    """Put on the bed (z = 0) and center the footprint at (cx, cy). Further meshes (e.g. the
    support blocker) are moved the same way; then a tuple is returned."""
    lo, hi = m.bounds
    t = [cx - (lo[0] + hi[0]) / 2, cy - (lo[1] + hi[1]) / 2, -lo[2]]
    out = []
    for x in (m, *extra):
        x = x.copy()
        x.apply_translation(t)
        out.append(x)
    return out[0] if not extra else tuple(out)


NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
      'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
REL_3D = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"


def mesh_xml(m: trimesh.Trimesh) -> str:
    v = "\n".join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in m.vertices)
    t = "\n".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    return f"<mesh><vertices>\n{v}\n</vertices><triangles>\n{t}\n</triangles></mesh>"


def _uuid(kind: int, i: int) -> str:
    return f"{kind:04x}{i:04x}-61cb-4c03-9d28-80fed5dfa1dc"


def write(path: str, parts: list):
    """Layout as Bambu Studio saves it: the meshes of each part in 3D/Objects/object_<k>.model,
    one object referencing them in the main model; settings in Metadata/model_settings.config.
    parts: (name, mesh, settings[, [(name, mesh, subtype), …]]) – subtype e.g. "support_blocker"."""
    n = len(parts)
    files, objs, items, cfg, inst, rels = {}, [], [], [], [], []
    sid = 0                                   # running ids of the meshes in the sub files
    for k, part in enumerate(parts, start=1):
        name, m, settings = part[:3]
        volumes = [(name, m, "normal_part")] + list(part[3] if len(part) > 3 else [])
        oid = 1000 + k
        sub = f"3D/Objects/object_{k}.model"
        sub_objs, comps, cparts = [], [], []
        for vname, vm, subtype in volumes:
            sid += 1
            sub_objs.append(f'<object id="{sid}" p:UUID="{_uuid(1, sid)}" type="model">{mesh_xml(vm)}</object>')
            comps.append(f'<component p:path="/{sub}" objectid="{sid}" p:UUID="{_uuid(3, sid)}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
            cparts.append(f'<part id="{sid}" subtype="{subtype}"><metadata key="name" value="{vname}"/>'
                          '<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/></part>')
        files[sub] = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS}>\n'
                      '<metadata name="BambuStudio:3mfVersion">1</metadata>\n<resources>\n'
                      + "\n".join(sub_objs) + '\n</resources>\n<build/>\n</model>\n')
        rels.append(f'<Relationship Target="/{sub}" Id="rel-{k}" Type="{REL_3D}"/>')
        objs.append(f'<object id="{oid}" p:UUID="{_uuid(2, k)}" type="model"><components>{"".join(comps)}</components></object>')
        items.append(f'<item objectid="{oid}" p:UUID="{_uuid(4, k)}" transform="1 0 0 0 1 0 0 0 1 0 0 0" printable="1"/>')
        meta = "".join(f'<metadata key="{key}" value="{v}"/>' for key, v in settings.items())
        cfg.append(f'<object id="{oid}"><metadata key="name" value="{name}"/><metadata key="extruder" value="1"/>{meta}'
                   + "".join(cparts) + '</object>')
        inst.append(f'<model_instance><metadata key="object_id" value="{oid}"/><metadata key="instance_id" value="0"/>'
                    f'<metadata key="identify_id" value="{100 + k}"/></model_instance>')
    files["3D/3dmodel.model"] = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS}>\n'
        f'<metadata name="Application">{APP}</metadata>\n<metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        '<metadata name="Title">plinth</metadata>\n'
        f'<resources>\n{chr(10).join(objs)}\n</resources>\n<build p:UUID="{_uuid(5, 0)}">{"".join(items)}</build>\n</model>\n')
    files["3D/_rels/3dmodel.model.rels"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rels) + "</Relationships>")
    files["Metadata/model_settings.config"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(cfg)
        + '\n<plate><metadata key="plater_id" value="1"/><metadata key="plater_name" value=""/>'
        '<metadata key="locked" value="false"/>' + "".join(inst) + "</plate>\n<assemble>\n</assemble>\n</config>\n")
    files["Metadata/project_settings.config"] = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), PROJECT)).read()
    files["[Content_Types].xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '<Default Extension="png" ContentType="image/png"/><Default Extension="gcode" ContentType="text/x.gcode"/></Types>')
    files["_rels/.rels"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{REL_3D}"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name in ("[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model", "3D/_rels/3dmodel.model.rels"):
            z.writestr(name, files.pop(name))
        for name, data in files.items():
            z.writestr(name, data)


if __name__ == "__main__":
    base = trimesh.load("out/base_print.stl")
    # Front towards the middle of the bed (towards the bottom plate). With the front towards the back edge
    # of the bed, Bambu reported "gcode path conflicts" between base and bottom plate.
    base.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
    plate = trimesh.load("out/bottom_plate_print.stl")
    sy, py = base.extents[1], plate.extents[1]
    p_y0 = EXCLUDE_Y + 0.5
    s_y0 = p_y0 + py + 12           # gap in front of the base
    if s_y0 + sy <= BED - 1:
        parts = [("Base", place(base, BED / 2, s_y0 + sy / 2), BASE_SETTINGS),
                 ("Bottom plate", place(plate, BED / 2, p_y0 + py / 2), PLATE_SETTINGS)]
        files = [("out/print_base_and_plate.3mf", parts),
                 # bottom plate on its own (for reprints)
                 ("out/print_bottom_plate.3mf", [("Bottom plate", place(plate, BED / 2, BED / 2 + EXCLUDE_Y / 2), PLATE_SETTINGS)])]
    else:   # don't fit on the bed together: one file each
        files = [("out/print_base.3mf", [("Base", place(base, BED / 2, BED / 2), BASE_SETTINGS)]),
                 ("out/print_bottom_plate.3mf", [("Bottom plate", place(plate, BED / 2, BED / 2 + EXCLUDE_Y / 2), PLATE_SETTINGS)])]
    for path, parts in files:
        for name, m, *_ in parts:
            lo, hi = m.bounds
            assert lo.min() >= -0.01 and hi[0] <= BED and hi[1] <= BED, f"{name} does not fit on the bed: {lo} {hi}"
            assert lo[1] >= EXCLUDE_Y or lo[0] >= 18, f"{name} lies in the exclusion zone"
        write(path, parts)
        print(path, ", ".join(f"{n} {np.round(m.extents, 1).tolist()}" for n, m, *_ in parts))
