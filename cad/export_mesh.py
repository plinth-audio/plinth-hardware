import trimesh
def clean(p):
    m=trimesh.load(p); m.merge_vertices(digits_vertex=3)
    parts=m.split(only_watertight=False); m=max(parts,key=lambda x:len(x.faces))
    trimesh.repair.fill_holes(m); m.fix_normals(); return m
for name in ("base_print", "bottom_plate_print", "ledge", "pin", "foot", "dot", "carrier_print", "test_base_print", "test_rim_print", "test_vent_print", "mic_holder_usb_print",
             "mic_holder_i2s_print", "test_mic_print", "edge_cap_250mm"):
    m = clean(f"out/{name}.stl")
    print(f"{name}: watertight {m.is_watertight}, {m.volume / 1000:.1f} cm3")
    assert m.is_watertight, name
    m.export(f"out/{name}.stl")
# 3MF files with placement and print settings: export_3mf.py, export_parts.py
