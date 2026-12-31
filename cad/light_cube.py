"""Light cube: a small lamp that glows with the music, a companion of the stand.

A Waveshare ESP32-S3-Matrix (8 x 8 LEDs) lies in a dark base, LEDs up, under a white hood that turns them into one soft light.
No screws, no glue: the board clicks into two spring hooks, the hood into a groove of the base.

x to the right, y to the back (USB side), z up; the board is centered at x = y = 0.
Board dimensions: manufacturer drawing (docs.waveshare.com); values marked "assumed" were never measured.
Run (from cad/):  python3 light_cube.py      -> out/cube_light_*.stl, out/print_cube_light_*.3mf, then the checks
"""
import sys

import cadquery as cq
import numpy as np
import trimesh

OUT = "out"
SIZE = 55.0                         # outer size of the cube


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def rbox(w, d, z0, z1, r, cy=0.0):
    """Box centered in x (and at cy in y) with rounded vertical edges."""
    return cq.Workplane("XY", origin=(0, cy, z0)).rect(w, d).extrude(z1 - z0).edges("|Z").fillet(r)


def cyl(d, x, y, z0, z1):
    return cq.Workplane("XY", origin=(x, y, z0)).circle(d / 2).extrude(z1 - z0)


MX, MX_R = 25.0, 1.0                # board 25 x 25
MX_T = (0.8, 1.7)                   # board thickness: assumed range, the hooks are slanted and take all of it
MX_LED_H = 1.6                      # LED height, assumed
USB_W, USB_H, USB_OUT = 8.94, 3.2, 1.0   # socket on the back of the board, sticks out by USB_OUT
BTN_X, BTN_Y = (-8.2, 7.9), 9.2     # BOOT, RESET (from a photo), pressed from below

L_BASE_H, L_FLOOR = 12.0, 2.0
L_R = 9.0
HOOD, HOOD_R = 50.0, 6.5            # outer size of the hood
HOOD_FIT = 0.15                     # clearance per side
HOOD_Z0 = 9.0                       # the hood stands on a ledge at this height
L_IN = 46.0                         # inside of the base below the ledge
BOARD_Z = 7.6                       # back of the board; the USB plug then sits at z = 6
PLUG = (13.5, 8.0)                  # opening for the molded part of the plug
FIT = 0.2                           # board clearance per side
SNAP_Z, SNAP = 10.6, 0.35           # small bead on the hood, groove in the base
# Multiples of the 0.42 mm line. A test hood with 0.84 / 1.26 / 1.68 / 2.10 mm showed: the thinnest wall glows best
HOOD_WALL = 0.84
HOOD_WALLS = {"front": HOOD_WALL, "right": HOOD_WALL, "back": HOOD_WALL, "left": HOOD_WALL}
HOOD_TOP = 1.2
HOOD_RIM = 1.26                     # the lowest 4 mm are the same everywhere (fit in the base)


def light_base():
    b = rbox(SIZE, SIZE, 0, L_BASE_H, L_R)
    b = b.faces("<Z").edges().chamfer(0.8).faces(">Z").edges().fillet(0.8)
    pocket = HOOD + 2 * HOOD_FIT
    b = b.cut(rbox(pocket, pocket, HOOD_Z0, L_BASE_H + 1, HOOD_R + HOOD_FIT))
    b = b.cut(rbox(L_IN, L_IN, L_FLOOR, L_BASE_H + 1, 4.5))
    # groove for the bead of the hood, 45 degrees so that it prints without support
    g = SNAP + 0.1
    for a in range(4):
        prof = (cq.Workplane("XZ", origin=(0, 9, 0)).moveTo(pocket / 2 - 0.5, SNAP_Z - g - 0.5)
                .lineTo(pocket / 2 + g, SNAP_Z).lineTo(pocket / 2 - 0.5, SNAP_Z + g + 0.5).close().extrude(18))
        b = b.cut(prof.rotate((0, 0, 0), (0, 0, 1), 90 * a))
    # board: two rails under the bare strips left and right, corners as stops, one spring hook per side
    h = MX / 2
    for s in (-1, 1):
        x = lambda a, c: (min(s * a, s * c), max(s * a, s * c))
        rail = box(*x(h - 1.7, h + FIT + 1.6), -h - 1.6, h + 1.6, L_FLOOR - 0.5, BOARD_Z)
        rail = rail.cut(box(*x(h - 0.6, h + 3), -5.2, 5.2, L_FLOOR, BOARD_Z + 1))   # room for the hook
        b = b.union(rail)
        for t in (-1, 1):
            y = lambda a, c: (min(t * a, t * c), max(t * a, t * c))
            top = BOARD_Z + 1.6
            post = box(*x(h + FIT, h + FIT + 1.6), *y(h - 4, h + FIT + 1.6), L_FLOOR - 0.5, top)
            post = post.union(box(*x(h - 1.7, h + FIT + 1.6), *y(h + FIT, h + FIT + 1.6), L_FLOOR - 0.5, top))
            b = b.union(post)
        # hook: 1 mm arm. The steep part takes up the unknown thickness of the board, the lip above keeps it in
        x0 = h + FIT
        z1, z2 = BOARD_Z + MX_T[0], BOARD_Z + MX_T[1]
        i1, i2 = 0.45, 0.95                       # reach inwards at z2 and at the lip
        pts = [(x0, L_FLOOR - 0.5), (x0, z1), (x0 - i1, z2), (x0 - i2, z2 + 0.5), (x0 - i2, z2 + 0.7),
               (x0 + 0.3, z2 + 1.7), (x0 + 1.0, z2 + 1.7), (x0 + 1.0, L_FLOOR - 0.5)]
        hook = cq.Workplane("XZ", origin=(0, 4, 0)).polyline([(s * px, pz) for px, pz in pts]).close().extrude(8)
        b = b.union(hook)
    # plug opening through the back wall, up to the socket
    zc = BOARD_Z - USB_H / 2
    tun = box(-PLUG[0] / 2, PLUG[0] / 2, L_IN / 2 - 1, SIZE / 2 + 1, zc - PLUG[1] / 2, zc + PLUG[1] / 2).edges("|Y").fillet(2.5)
    b = b.cut(tun)
    for bx in BTN_X:
        b = b.cut(cyl(3.2, bx, BTN_Y, -1, L_FLOOR + 1))
    return b


def light_hood(walls=HOOD_WALLS):
    H = SIZE
    o = rbox(HOOD, HOOD, HOOD_Z0, H, HOOD_R).faces(">Z").edges().chamfer(1.2)      # printed top down: chamfer instead of fillet
    a = HOOD / 2
    x0, x1 = -a + walls["left"], a - walls["right"]
    y0, y1 = -a + walls["front"], a - walls["back"]
    zi = HOOD_Z0 + 4.0
    hollow = box(x0, x1, y0, y1, zi + 1.0, H - HOOD_TOP).edges("|Z").fillet(5.0).faces(">Z").edges().fillet(1.2)
    r = a - HOOD_RIM
    rim = rbox(2 * r, 2 * r, HOOD_Z0 - 1, zi, HOOD_R - HOOD_RIM)
    trans = (cq.Workplane("XY", origin=(0, 0, zi)).rect(2 * r, 2 * r)
             .workplane(offset=1.0).center((x0 + x1) / 2, (y0 + y1) / 2).rect(x1 - x0, y1 - y0).loft())
    trans = trans.intersect(rbox(2 * r, 2 * r, zi, zi + 1.0, HOOD_R - HOOD_RIM))
    o = o.cut(hollow).cut(rim).cut(trans)
    for k in range(4):
        bead = (cq.Workplane("XZ", origin=(0, 6, 0)).moveTo(a - 0.3, SNAP_Z - SNAP - 0.3).lineTo(a + SNAP, SNAP_Z)
                .lineTo(a - 0.3, SNAP_Z + SNAP + 0.3).close().extrude(12))
        o = o.union(bead.rotate((0, 0, 0), (0, 0, 1), 90 * k))
    # only for a test hood with different walls: marks in the rim (hidden in the base), 1 notch = thinnest wall
    for i, side in enumerate(sorted(walls, key=walls.get) if len(set(walls.values())) > 1 else ()):
        ang = {"front": 0, "right": 90, "back": 180, "left": 270}[side]
        for k in range(i + 1):
            x = (k - i / 2) * 3.0
            o = o.cut(box(x - 0.6, x + 0.6, -a - 1, -a + 2, HOOD_Z0 - 1, HOOD_Z0 + 0.8).translate((14, 0, 0)).rotate((0, 0, 0), (0, 0, 1), ang))
    return o


def matrix_board(t=1.2):
    b = rbox(MX, MX, BOARD_Z, BOARD_Z + t, MX_R)
    led = rbox(21.2, 22.2, BOARD_Z + t, BOARD_Z + t + MX_LED_H, 0.5)
    usb = box(-USB_W / 2 + 0.2, USB_W / 2 + 0.2, MX / 2 - 6.5, MX / 2 + USB_OUT, BOARD_Z - USB_H, BOARD_Z)
    chips = box(-10, 10, -11.5, MX / 2 - 1, BOARD_Z - 2.0, BOARD_Z)
    return b.union(led).union(usb).union(chips)


def usb_plug(y0):
    """Molded part of a USB-C plug, pushed in fully (y0 = mouth of the socket)."""
    zc = BOARD_Z - USB_H / 2
    return box(-6.0, 6.4, y0 + 0.3, y0 + 25, zc - 3.5, zc + 3.5).edges("|Y").fillet(2.4)


# ------------------------------------------------------------------ export and checks
def mesh(wp, name):
    path = f"{OUT}/{name}.stl"
    cq.exporters.export(wp, path, tolerance=0.02, angularTolerance=0.15)
    m = trimesh.load(path)
    m.merge_vertices(digits_vertex=3)
    return m


def check(base, hood, meshes):
    """The finished cube, and the plug on its way in. The hooks are springs and lean against a thick board: that contact is wanted."""
    vol = lambda a, b: sum(s.Volume() for s in a.intersect(b).solids().vals())
    bad = 0
    things = [("Hood in the base", hood, base, 0.01)]
    for t in MX_T:
        things += [(f"Board {t} mm in the base", matrix_board(t), base, 1.5), (f"Board {t} mm in the hood", matrix_board(t), hood, 0.01)]
    for d in (0, 5, 10, 15):
        things += [(f"USB plug, {d} mm out", usb_plug(MX / 2 + USB_OUT + d), base, 0.01)]
    for name, a, b, allowed in things:
        v = vol(a, b)
        bad += v > allowed
        print(f"{name:32s} {v:8.3f}{'  <-- COLLISION' if v > allowed else ''}")
    for name, m in meshes.items():
        ok = m.is_watertight and m.body_count == 1
        bad += not ok
        print(f"{name:32s} {m.extents.round(1)} mm, {m.volume / 1000:.1f} cm3{'' if ok else '  <-- NOT ONE CLOSED BODY'}")
    print("OK, no collisions" if not bad else f"{bad} problems")
    return bad


if __name__ == "__main__":
    from export_3mf import BED, PLATE_SETTINGS, place, write
    base, hood = light_base(), light_hood()
    meshes = {"Base": mesh(base, "cube_light_base"), "Hood": mesh(hood, "cube_light_hood")}
    top_down = meshes["Hood"].copy()
    top_down.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    HOOD_SET = dict(PLATE_SETTINGS, wall_loops="6", sparse_infill_density="100%", sparse_infill_pattern="zig-zag", outer_wall_speed="60")
    mid = BED / 2
    write(f"{OUT}/print_cube_light_base.3mf", [("Light cube base", place(meshes["Base"], mid, mid), PLATE_SETTINGS)])
    write(f"{OUT}/print_cube_light_hood.3mf", [("Light cube hood (white)", place(top_down, mid, mid), HOOD_SET)])
    sys.exit(1 if check(base, hood, meshes) else 0)
