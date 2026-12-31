"""Title picture of the light cubes, rendered from the CAD model (Blender, Cycles).
blender -b --factory-startup -P cube_photo.py -- CAD_OUT_DIR OUT.png [samples]"""
import math, os, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
CAD, OUT, SAMPLES = argv[0], argv[1], int((argv + ["128"])[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"

def material(name, color, rough=0.5, translucent=0.0, glow=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    if glow:
        b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = glow
    if translucent:
        x = t.nodes.new("ShaderNodeBsdfTranslucent"); x.inputs[0].default_value = (*color, 1)
        mix = t.nodes.new("ShaderNodeMixShader"); mix.inputs[0].default_value = translucent
        out = t.nodes["Material Output"]
        t.links.new(b.outputs[0], mix.inputs[1]); t.links.new(x.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], out.inputs[0])
    return m

DARK, WHITE = material("base", (0.012, 0.012, 0.013), 0.45), material("hood", (0.86, 0.86, 0.84), 0.6, 0.55)

def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]

def cube(x, y, turn, a, b, glow):
    """a, b: the pair of colors, from one corner to the other as in looks.h"""
    e = bpy.data.objects.new("cube", None); sc.collection.objects.link(e)
    for f, m in (("cube_light_base", DARK), ("cube_light_hood", WHITE)):
        bpy.ops.wm.stl_import(filepath=os.path.join(CAD, f + ".stl")); o = bpy.context.object
        o.scale = (0.01,) * 3; o.data.materials.clear(); o.data.materials.append(m); o.parent = e
    ca, cb = srgb(a), srgb(b)
    for i in range(8):
        for j in range(8):
            t = (i + j) / 14
            bpy.ops.mesh.primitive_plane_add(size=0.02, location=((i - 3.5) * 0.027, (j - 3.5) * 0.027, 0.106))
            o = bpy.context.object; o.parent = e
            o.data.materials.append(material("led", [p + (q - p) * t for p, q in zip(ca, cb)], glow=glow))
    e.location = (x, y, 0); e.rotation_euler = (0, 0, math.radians(turn))

cube(-0.92, 0.10, 24, "FF7D14", "FF2D5F", 38)
cube(0.02, -0.12, -14, "FF2D5F", "5F32FF", 38)
cube(0.95, 0.16, 32, "145FFF", "00A5BE", 38)
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(material("table", (0.10, 0.075, 0.06), 0.45))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.56, 0.7, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.09
target = Vector((0, 0, 0.24))
bpy.ops.object.light_add(type="AREA", location=(-2.2, -1.2, 2.6)); l = bpy.context.object
l.data.energy, l.data.size = 20, 2.0; l.rotation_euler = (target - l.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.camera_add(location=(0.1, -4.2, 1.55)); c = bpy.context.object
c.rotation_euler = (target - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.lens = 58; sc.camera = c
sc.cycles.samples, sc.cycles.use_denoising = SAMPLES, True
sc.view_settings.view_transform = "AgX"
sc.render.resolution_x, sc.render.resolution_y = 1600, 800
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
