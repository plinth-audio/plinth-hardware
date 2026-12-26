"""Collision check: the inner parts (components.py) against base, carrier and bottom plate and against each other,
for a full-size and a Zero board, with fan. Also: the loaded carrier must slide in from below and the carrier
screws must be reachable with a straight screwdriver. Every volume must be 0. Run from cad/:  python3 check.py"""
import math
import sys
import cadquery as cq
from components import S, TILT, g, tf, items, pi_parts, driver_parts, fan_parts

body, plate = S.make_body(TILT), S.make_plate(TILT)
carrier = S.tilt_front(S.make_carrier(), g)
names = {0x1b1b1d: "Display", 0xd08a2a: "Display flex board", 0xf2f2f2: "Dot", 0x1d4fa8: "Board (button/sound)",
         0x111111: "Button", 0x8a8f96: "USB flange", 0x2b2b2b: "USB plug", 0xc8c8c8: "Microphones",
         0xb8bcc2: "Sound card plug", 0x151515: "OTG cable"}
bad = 0


def bb(s):
    b = s.val().BoundingBox() if len(s.vals()) == 1 else cq.Compound.makeCompound(s.vals()).BoundingBox()
    return (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax)


def vol(a, b):
    p, q = bb(a), bb(b)
    if any(p[i] >= q[i + 1] or q[i] >= p[i + 1] for i in (0, 2, 4)):
        return 0.0
    return sum(s.Volume() for s in a.intersect(b).solids().vals())   # errors must surface, not count as "free"


def report(label, pairs):
    global bad
    hits = [(n, m, v) for n, m, v in pairs if v > 0.05]
    bad += len(hits)
    print(f"{label:52s} {'ok' if not hits else ''}")
    for n, m, v in hits:
        print(f"    {n} / {m}: {v:.1f} mm3  <-- COLLISION")


housing = {"base": body, "bottom plate": plate, "carrier": carrier}
fixed = {f"{names.get(c, hex(c))} {i}": s for i, (gr, c, s) in enumerate(items) if gr == "s"}
fixed["Acrylic"] = S.make_acrylic(TILT)
report("Housing parts against each other", [(a, b, vol(housing[a], housing[b])) for a, b in
       (("base", "bottom plate"), ("base", "carrier"), ("bottom plate", "carrier"))])
outside = {"Ledge": S.make_ledge().translate((0, g["ledge_y"], S.H))}
for x in S.LEDGE_PINS:
    outside[f"Pin {x:.0f}"] = S.make_pin().translate((x, g["ledge_y"], S.H - S.PIN_IN_BODY))
for x, y in S.foot_xy(TILT):
    outside[f"Foot {x:.0f}/{y:.0f}"] = S.make_foot().rotate((0, 0, 0), (1, 0, 0), 180).translate((x, y, 0))
report("Built-in parts, ledge, feet against the housing", [(n, m, vol(s, h)) for n, s in {**fixed, **outside}.items() for m, h in housing.items()])

drv = {k: s for k, (_, s) in driver_parts().items()}
fan = {k: s for k, (_, s) in fan_parts().items()}
report("Driver board, fan against housing and built-in parts",
       [(n, m, vol(s, o)) for n, s in {**drv, **fan}.items() for m, o in {**housing, **fixed}.items()] +
       [(n, "fan", vol(s, fan["fan"])) for n, s in drv.items()])
a = math.radians(TILT)
for kind, label in (("3b", "Full-size Pi"), ("zero", "Pi Zero")):
    pi = {k: s for k, (_, s) in pi_parts(kind).items()}
    report(f"{label}: installed", [(n, m, vol(s, o)) for n, s in pi.items() for m, o in {**housing, **fixed, **drv, **fan}.items()])
    # slide in along the front from below; the sound card with its cable is already in place
    pairs = []
    for d in (3, 8, 15, 25, 40, 55, 70, 85):
        for n, s in {**pi, **(drv if kind == "3b" else {}), "carrier": carrier}.items():
            m_ = s.translate((0, -d * math.sin(a), -d * math.cos(a)))
            pairs += [(f"{n} {d} mm down", m, vol(m_, o)) for m, o in {"base": body, **fixed}.items()]
    report(f"{label}: loaded carrier slides in from below", pairs)
# screwdriver Ø 6 behind every carrier screw, 150 mm long; the base is turned over, bottom plate and fan are off
yb = S.BEZEL_T + S.POCKET_T + S.CAR_GAP + S.CAR_T
pairs = []
for x in S.CAR_SCREW_X:
    tool = tf(cq.Workplane("XZ").workplane(offset=-(yb + 0.1)).center(x, S.CAR_SCREW_Z).circle(3).extrude(-150))
    rest = {"base": body, "carrier": carrier, **fixed, **drv,
            **{f"pi {k}": s for k, (_, s) in pi_parts("3b").items() if k != "plugs"}}
    pairs += [(f"Screwdriver x = {x:.0f}", m, vol(tool, o)) for m, o in rest.items()]
report("Carrier screws reachable (plugs of the Pi not in yet)", pairs)
print("OK, no collisions" if not bad else f"{bad} collisions")
sys.exit(1 if bad else 0)
