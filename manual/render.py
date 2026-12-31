"""Blender (background): render assembly steps as line drawings + projected annotation points.
The lines are computed from three renders at twice the size (flat colors, surface normals, depth + object number):
a line wherever the object changes, two faces meet at more than CREASE degrees, or the depth jumps by more than STEP mm.
blender -b --factory-startup -P render.py -- PARTS_DIR STEPS_JSON OUT_DIR [step ids…]"""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:]
PARTS, STEPS, OUT = argv[:3]
ONLY = set(argv[3:])
os.makedirs(OUT, exist_ok=True)
data = json.load(open(os.path.join(PARTS, "parts.json")))
steps = json.load(open(STEPS))
RES = (1800, 1200)
SS, CREASE, STEP, INK = 2, 28, 0.5, 0.08     # supersampling, line thresholds, line color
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

def setup_scene(res=RES):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    sc.render.resolution_percentage = 100 * SS
    sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "32"
    sc.eevee.taa_render_samples = 1; sc.render.filter_size = 0.01      # hard pixels: the passes hold data, not colors
    return sc

def data_material(name, build):
    """Emission material whose color carries data (normal, depth)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(build(nt), e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])
    return m

def render_pass(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path); im.colorspace_settings.name = "Non-Color"
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im); os.remove(path)
    return a.reshape(h, w, 4)[::-1, :, :3]

def blur(a, sigma):
    n = max(1, int(3 * sigma + 0.5)); k = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2); k /= k.sum()
    for ax in (0, 1):
        q = np.pad(a, [(n, n) if i == ax else (0, 0) for i in (0, 1)], mode="edge")
        a = sum(w * np.take(q, range(i, i + a.shape[ax]), axis=ax) for i, w in enumerate(k))
    return a

def line_drawing(sc, fwd, line, path):
    """Flat colors + lines → PNG in the final size."""
    meshes = [o for o in sc.objects if o.type == "MESH"]
    tmp = os.path.join(OUT, "_pass.exr")
    color = render_pass(sc, tmp)
    zs = [(o.matrix_world @ Vector(c)).dot(fwd) for o in meshes for c in o.bound_box]
    z0 = (min(zs) + max(zs)) / 2; assert max(zs) - min(zs) < 1000
    def normal(nt):
        g, v = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
        v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = v.inputs[2].default_value = (0.5, 0.5, 0.5)   # no negative light
        nt.links.new(g.outputs["True Normal"], v.inputs[0]); return v.outputs[0]
    def depth(nt):
        g, i = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeObjectInfo")
        d = nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; d.inputs[1].default_value = fwd
        nt.links.new(g.outputs["Position"], d.inputs[0])
        c = nt.nodes.new("ShaderNodeCombineColor")
        # the render buffer only has 16 bits per channel: whole steps of 32 mm in red, the rest in blue
        def math_node(op, src, v=0.0):
            m = nt.nodes.new("ShaderNodeMath"); m.operation = op; m.inputs[1].default_value = v
            nt.links.new(src, m.inputs[0]); return m.outputs[0]
        t = math_node("DIVIDE", math_node("ADD", d.outputs["Value"], 512 - z0), 32)
        nt.links.new(math_node("FLOOR", t), c.inputs[0]); nt.links.new(math_node("FRACT", t), c.inputs[2])
        nt.links.new(i.outputs["Object Index"], c.inputs[1])
        return c.outputs[0]
    passes = []
    for i, o in enumerate(meshes):
        o.pass_index = i + 1
    for name, build in (("normal", normal), ("depth", depth)):
        m = data_material(name, build)
        for o in meshes:
            o.data.materials.clear(); o.data.materials.append(m)
        passes.append(render_pass(sc, tmp))
    n, (z, ob) = passes[0] * 2 - 1, ((np.rint(passes[1][..., 0]) + passes[1][..., 2]) * 32, np.rint(passes[1][..., 1]))
    z = np.where(ob > 0, z, 1e4); cos = math.cos(math.radians(CREASE))
    edge = np.zeros(z.shape, bool)
    for ax in (0, 1):
        lo, hi = [tuple(slice(*x) if i == ax else slice(None) for i in (0, 1)) for x in ((0, -1), (1, None))]
        e = (ob[lo] != ob[hi]) | (((n[lo] * n[hi]).sum(-1) < cos) & (ob[lo] > 0) & (ob[hi] > 0))
        d = np.diff(z, axis=ax)                           # on a plane the depth grows evenly: only kinks and jumps remain
        dd = np.abs(np.diff(d, axis=ax)) > STEP
        edge[lo] |= e; edge[hi] |= e
        mid = tuple(slice(1, -1) if i == ax else slice(None) for i in (0, 1)); edge[mid] |= dd
    # round pen: distance-like profile from a blurred mask, then down to the final size
    r = line * SS / 2; grow = edge.astype(np.float32)
    k = int(r + 1); ink = np.zeros_like(grow)
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            w = min(1.0, max(0.0, r - math.hypot(dx, dy) + 0.5))
            if w > 0:
                ink = np.maximum(ink, w * np.roll(grow, (dy, dx), (0, 1)))
    ink = np.clip((blur(ink, 0.8) - 0.15) / 0.7, 0, 1)[..., None]
    a = np.clip(color, 0, 1) ** (1 / 2.2) * (1 - ink) + INK ** (1 / 2.2) * ink
    h, w = a.shape[0] // SS, a.shape[1] // SS
    a = a[:h * SS, :w * SS].reshape(h, SS, w, SS, 3).mean((1, 3))
    im = bpy.data.images.new("out", w, h); px = np.ones((h, w, 4), np.float32); px[..., :3] = a[::-1]
    im.pixels.foreach_set(px.ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)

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
    sc = setup_scene(RES)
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
            end = Vector(st.get("arrow_to", {}).get(name, (0, 0, 0)))
            notes["arrows"].append([px(M @ (c + off)), px(M @ (c + end))])
    notes["screws"] = [[px(M @ a), px(M @ b)] for a, b in notes["screws"]]
    notes["points"] = {k: px(M @ Vector(p)) for k, p in st.get("points", {}).items()}
    notes["res"] = list(RES)
    for lab in st.get("labels", []):
        notes["labels"].append({"text": lab["text"], "at": px(M @ Vector(lab["at"]))})
    line_drawing(sc, fwd, st.get("line", 2.2), os.path.join(OUT, st["id"] + ".png"))
    json.dump(notes, open(os.path.join(OUT, st["id"] + ".json"), "w"))

for st in steps:
    if not ONLY or st["id"] in ONLY:
        render_step(st)
