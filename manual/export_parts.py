"""Export every part in its assembled position (world coordinates, mm) + screw positions → parts/, parts.json."""
import json, math, os, sys
import cadquery as cq
import numpy as np, trimesh
OUT = sys.argv[1]
sys.argv = ["x"]
import stand as S
from components import items, TILT, g

def save(name, solid):
    p = os.path.join(OUT, name + ".stl")
    cq.exporters.export(solid, p, tolerance=0.05, angularTolerance=0.2)
    return np.round(trimesh.load(p).bounds, 2).tolist()      # exact (OCC boxes are loose)

parts = {}
def put(name, solid, color, kind="print"):
    parts[name] = {"color": color, "kind": kind}; parts[name]["bounds"] = save(name, solid)

# printed parts, assembled
put("base", S.make_body(TILT), "body")
put("plate", S.make_plate(TILT), "body")
put("ledge", S.make_ledge().translate((0, g["ledge_y"], S.H)), "body")
for i, x in enumerate(S.LEDGE_PINS):
    put(f"pin{i}", S.make_pin().translate((x, g["ledge_y"], S.H - S.PIN_IN_BODY)), "body")
for i, (x, y) in enumerate(S.foot_xy(TILT)):
    put(f"foot{i}", S.make_foot().translate((x, y, -S.FOOT_H)), "dark")   # disc under the plate, peg in its hole
put("ribs", S.print_ribs(g), "dark")
put("acrylic", S.make_acrylic(TILT), "glass", "buy")
ay = g["acr_y"] + S.ACR_CLEAR / 2 + S.ACR_T / 2
put("cap", S.make_edge_cap().translate((0, ay, S.ACR_TOP - (S.CAP_DEPTH - 1.5))), "body")
# inner parts from components.py (same order as there)
names = ["display", "display_flex", "clamp_bottom", "clamp_top",
         "dot_r", "dot_r_flange", "ky_r", "ky_r_jumper", "dot_l", "dot_l_flange", "ky_l", "ky_l_jumper",
         "usb_socket", "usb_socket_body", "sound", "sound_mics", "sound_usb", "otg",
         "pi", "pi_header", "pi_sockets", "driver", "driver_ports", "driver_ffc"]
assert len(names) == len(items), (len(names), len(items))
merge = {"dot_r_flange": "dot_r", "dot_l_flange": "dot_l", "ky_r_jumper": "ky_r", "ky_l_jumper": "ky_l",
         "usb_socket_body": "usb_socket", "sound_mics": "sound", "sound_usb": "sound",
         "pi_header": "pi", "pi_sockets": "pi", "driver_ports": "driver", "driver_ffc": "driver", "display_flex": "display"}
solids = {}
for n, (grp, color, s) in zip(names, items):
    k = merge.get(n, n)
    solids[k] = s if k not in solids else solids[k].union(s)
kind = {"clamp_bottom": "print", "clamp_top": "print", "dot_r": "print", "dot_l": "print"}
for k, s in solids.items():
    put(k, s, "body" if kind.get(k) == "print" else "part", kind.get(k, "buy"))

# screws: (kind, head position, axis pointing into the material)
def rot(p):   # like tilt_front: rotate by -tilt about x
    a = math.radians(-TILT); x, y, z = p
    return [x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)]
screws = []
y9 = S.BEZEL_T + S.POCKET_T
for which, zs in zip(("clamp_bottom", "clamp_top"), S.clamp_screw_z()):
    for x in S.CLAMP_SCREW_X:
        screws.append({"group": which, "size": "M2.5", "len": 8, "pos": rot((S.DISP_X + x, y9 + 2.8, zs)), "dir": rot((0, -1, 0))})
px = S.CH_W / 2 - S.PILLAR_R + 1
for sx in (-1, 1):
    for y in g["pillar_y"]:
        screws.append({"group": "plate", "size": "M3", "len": 12, "pos": [sx * px, y, 0.5], "dir": [0, 0, 1]})
zp = S.PLATE_T + S.STANDOFF_H
for dx in (-29, 29):
    for dy in (-11.5, 11.5):
        screws.append({"group": "pi", "size": "M2", "len": 6, "pos": [S.ZERO_X + dx, g["zero_y"] + dy, zp + 1.4], "dir": [0, 0, -1]})
for dx in (-S.DRV_HOLE_DX / 2, S.DRV_HOLE_DX / 2):
    for dy in (-S.DRV_HOLE_DY / 2, S.DRV_HOLE_DY / 2):
        screws.append({"group": "driver", "size": "M2.5", "len": 6, "pos": [S.DRV_X + dx, S.DRV_Y + dy, zp + 1.6], "dir": [0, 0, -1]})
yf = g["d"] - S.USB_WALL
for sx in (-1, 1):
    screws.append({"group": "usb_socket", "size": "M2", "len": 6, "pos": [sx * S.USB_HOLE_X, yf - S.USBF_T, S.USB_Z], "dir": [0, 1, 0]})
json.dump({"parts": parts, "screws": screws, "H": S.H, "W": S.W, "ledge_y": g["ledge_y"], "acr_y": g["acr_y"], "ledge_r": S.LEDGE_R, "tilt": TILT, "foot_h": S.FOOT_H,
           "win": [S.WIN_W, S.WIN_H, S.WIN_Z], "acr": [S.W, S.ACR_TOP - (S.H - S.SLOT_DEPTH), S.ACR_T]}, open(os.path.join(OUT, "parts.json"), "w"), indent=1)
print(len(parts), "parts,", len(screws), "screws")
