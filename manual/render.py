"""Blender (background): render assembly steps as line drawings + projected annotation points.
blender -b --factory-startup -P render.py -- PARTS_DIR STEPS_JSON OUT_DIR [step ids…]"""
import bpy, json, math, os, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
PARTS, STEPS, OUT = argv[:3]
ONLY = set(argv[3:])
os.makedirs(OUT, exist_ok=True)
data = json.load(open(os.path.join(PARTS, "parts.json")))
steps = json.load(open(STEPS))
RES = (1800, 1200)
COLORS = {"body": (1, 1, 1), "part": (0.86, 0.86, 0.86), "dark": (0.62, 0.62, 0.62),
          "glass": (0.93, 0.96, 0.98), "new": (1, 1, 1), "screw": (0.8, 0.8, 0.8)}

def material(name, rgb):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*rgb, 1); e.inputs[1].default_value = 1
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    return m

def setup_scene(res=RES, line=2.2):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = line
    vl = sc.view_layers[0]; fs = vl.freestyle_settings
    fs.crease_angle = math.radians(140)
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("L")
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    ls.select_by_visibility = True; ls.visibility = "VISIBLE"
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("LS")
    ls.linestyle.color = (0.08, 0.08, 0.08); ls.linestyle.thickness = line
    return sc

def load(name):
    bpy.ops.wm.stl_import(filepath=os.path.join(PARTS, name + ".stl"))
    ob = bpy.context.selected_objects[0]; ob.name = name
    return ob

def screw(sz, length, pos, d):
    r = {"M2": 1.0, "M2.5": 1.25, "M3": 1.5}[sz]
    d = Vector(d).normalized()
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=length, location=Vector(pos) + d * (length / 2))
    s = bpy.context.object
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r * 1.9, depth=r * 1.1, location=Vector(pos) - d * (r * 0.55))
    h = bpy.context.object
    for o in (s, h):
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    bpy.ops.object.select_all(action="DESELECT"); s.select_set(True); h.select_set(True)
    bpy.context.view_layer.objects.active = s; bpy.ops.object.join()
    return s

def render_step(st):
    global RES
    RES = tuple(st.get("res", (1800, 1200)))
    sc = setup_scene(RES, st.get("line", 2.2))
    root = bpy.data.objects.new("root", None); sc.collection.objects.link(root)
    obs, notes = {}, {"arrows": [], "screws": [], "labels": []}
    for name in st["show"]:
        ob = load(name)
        col = st.get("colors", {}).get(name) or data["parts"][name]["color"]
        ob.data.materials.append(material(col, COLORS[col]))
        off = Vector(st.get("move", {}).get(name, (0, 0, 0)))
        ob.location = off; ob.parent = root; obs[name] = (ob, off)
    for b in st.get("boxes", []):          # simple extra bodies, e.g. a record cover: center, size, tilt about x
        bpy.ops.mesh.primitive_cube_add(size=1, location=b["center"])
        o = bpy.context.object; o.scale = b["size"]; o.rotation_euler = (math.radians(b.get("rot_x", 0)), 0, 0)
        o.data.materials.append(material(b.get("color", "part"), COLORS[b.get("color", "part")])); o.parent = root
    if "screw_thumb" in st:
        sz, ln = st["screw_thumb"]
        ob = screw(sz, ln, (0, 0, 0), (0, 0, -1)); ob.data.materials.append(material("screw", COLORS["screw"])); ob.parent = root
    for g in st.get("screws", []):
        grp, dist = g["group"], g.get("explode", 0)
        goff = Vector(st.get("move", {}).get(grp, (0, 0, 0)))
        for s in data["screws"]:
            if s["group"] != grp: continue
            d = Vector(s["dir"]).normalized()
            p0 = Vector(s["pos"]) + goff
            ob = screw(s["size"], s["len"], p0 - d * dist, d)
            ob.data.materials.append(material("screw", COLORS["screw"])); ob.parent = root
            if dist: notes["screws"].append((p0 - d * (dist + 1.5), p0))
    # orientation of the whole assembly
    rx, rz = st.get("flip_x", 0), st.get("turn_z", 0)
    pivot = Vector((0, 45, 45))
    root.matrix_world = (Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(rz), 4, "Z")
                         @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Translation(-pivot))
    bpy.context.view_layer.update()
    M = root.matrix_world
    # camera
    az, el = map(math.radians, st.get("view", (-35, 28)))
    fwd = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), -math.sin(el)))  # camera looks along fwd
    cam_d = bpy.data.cameras.new("c"); cam_d.type = "ORTHO"; cam_d.clip_end = 10000
    cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
    rot = fwd.to_track_quat("-Z", "Y"); cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = rot
    pts = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == "MESH" for c in o.bound_box]
    inv = rot.to_matrix().inverted()
    loc = [inv @ p for p in pts]
    xs, ys = [p.x for p in loc], [p.y for p in loc]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    if "ppm" in st:                      # technical drawing: fixed scale, image sized to the content
        pad = st.get("pad", 40); ppm = st["ppm"]
        RES = (int(w * ppm + 2 * pad), int(h * ppm + 2 * pad))
        sc.render.resolution_x, sc.render.resolution_y = RES
        cam_d.ortho_scale = RES[0] / ppm if RES[0] >= RES[1] else RES[1] / ppm
    else:
        aspect = RES[0] / RES[1]
        cam_d.ortho_scale = max(w, h * aspect) * st.get("zoom", 1.18)
    center = rot.to_matrix() @ Vector((cx, cy, 0))
    cam.location = center - fwd * 2000 + fwd * (fwd.dot(sum(pts, Vector()) / len(pts)))
    bpy.context.view_layer.update()
    def px(p):
        v = world_to_camera_view(sc, cam, p); return [round(v.x * RES[0], 1), round((1 - v.y) * RES[1], 1)]
    for name, (ob, off) in obs.items():
        if off.length > 0.1 and name in st.get("arrows", st.get("move", {})):
            c = sum((Vector(b) for b in ob.bound_box), Vector()) / 8      # local center (mesh is in world coords)
            notes["arrows"].append([px(M @ (c + off)), px(M @ c)])
    notes["screws"] = [[px(M @ a), px(M @ b)] for a, b in notes["screws"]]
    notes["points"] = {k: px(M @ Vector(p)) for k, p in st.get("points", {}).items()}
    notes["res"] = list(RES)
    for lab in st.get("labels", []):
        notes["labels"].append({"text": lab["text"], "at": px(M @ Vector(lab["at"]))})
    sc.render.filepath = os.path.join(OUT, st["id"] + ".png")
    bpy.ops.render.render(write_still=True)
    json.dump(notes, open(os.path.join(OUT, st["id"] + ".json"), "w"))

for st in steps:
    if not ONLY or st["id"] in ONLY:
        render_step(st)
