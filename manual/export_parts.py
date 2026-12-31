"""Export every part in its assembled position (world coordinates, mm) + screw positions → parts/, parts.json."""
import json, math, os, sys
import cadquery as cq
import numpy as np, trimesh
OUT = sys.argv[1]
sys.argv = ["x"]
import stand as S
from components import items, TILT, g, pi_parts, driver_parts, mic_parts, CAR_BACK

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
put("carrier", S.tilt_front(S.make_carrier(), g), "body")
put("holder", S.make_mic_holder("usb"), "body")
put("holder_i2s", S.make_mic_holder("i2s"), "body")

# parts to buy, from components.py: the fixed ones (group "s", same order as there) …
names = ["display", "display",
         "dot_r", "dot_r", "ky_r", "ky_r", "dot_l", "dot_l", "ky_l", "ky_l",
         "usb_socket", "usb_socket", "sound", "sound", "sound", "otg"]
fixed = [s for grp, _, s in items if grp == "s"]
assert len(names) == len(fixed), (len(names), len(fixed))
solids = {}
def merge(k, s):
    solids[k] = s if k not in solids else solids[k].union(s)
for k, s in zip(names, fixed):
    merge(k, s)
for _, s in mic_parts("i2s").values():
    merge("mic_i2s", s)
# … and the boards on the carrier (a Zero; the model on the carrier in components.py is a full-size Pi)
zero, drv = pi_parts("zero"), driver_parts()
for k in ("board", "header", "SD card", "sockets"):
    merge("pi", zero[k][1])
for k in ("driver board", "ribbon cable socket", "driver sockets"):
    merge("driver", drv[k][1])
for k, s in solids.items():
    printed = k.startswith("dot")
    put(k, s, "body" if printed else "part", "print" if printed else "buy")

# screws: (kind, head position, axis pointing into the material)
def rot(p):   # like tilt_front: rotate by -tilt about x
    a = math.radians(-TILT); x, y, z = p
    return [x, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)]
screws = []
def front_screw(group, length, x, y, z):       # pointing at the front wall
    screws.append({"group": group, "size": "M2.5", "len": length, "pos": rot((x, y, z)), "dir": rot((0, -1, 0))})
for x in S.CAR_SCREW_X:
    front_screw("carrier_in", 8, x, CAR_BACK, S.CAR_SCREW_Z)
for x, z in S.zero_posts():
    front_screw("pi", 8, x, CAR_BACK + S.PI_ZERO_POST + 1.4, z)
for x, z in S.drv_posts():
    front_screw("driver", 8, x, CAR_BACK + S.DRV_POST + 1.6, z)
for sx in (-1, 1):
    screws.append({"group": "mic_i2s", "size": "M2.5", "len": 6, "pos": [S.MIC_X + sx * S.I2S_SCREW, g["back_in"] - S.I2S_PAD - S.I2S_PCB, S.MIC_Z[0]], "dir": [0, 1, 0]})
px = S.CH_W / 2 - S.PILLAR_R + 1
for sx in (-1, 1):
    for y in g["pillar_y"]:
        screws.append({"group": "plate", "size": "M3", "len": 12, "pos": [sx * px, y, 0.5], "dir": [0, 0, 1]})
yf = g["d"] - S.USB_WALL
for sx in (-1, 1):
    screws.append({"group": "usb_socket", "size": "M2", "len": 6, "pos": [sx * S.USB_HOLE_X, yf - S.USBF_T, S.USB_Z], "dir": [0, 1, 0]})
json.dump({"parts": parts, "screws": screws, "H": S.H, "W": S.W, "ledge_y": g["ledge_y"], "acr_y": g["acr_y"], "ledge_r": S.LEDGE_R, "tilt": TILT, "foot_h": S.FOOT_H,
           "win": [S.WIN_W, S.WIN_H, S.WIN_Z], "acr": [S.W, S.ACR_TOP - (S.H - S.SLOT_DEPTH), S.ACR_T]}, open(os.path.join(OUT, "parts.json"), "w"), indent=1)
print(len(parts), "parts,", len(screws), "screws")
