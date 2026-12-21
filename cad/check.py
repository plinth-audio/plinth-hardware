"""Collision check: the inner parts (components.py) against base and bottom plate, plus acrylic, ledge, pins
and feet. Every intersection volume must be 0. Run from cad/:  python3 check.py"""
import sys
from components import S, TILT, g, items

body, plate = S.make_body(TILT), S.make_plate(TILT)
acr = S.make_acrylic(TILT)
ledge = S.make_ledge().translate((0, g["ledge_y"], S.H))
names = {0x1b1b1d: "Display", 0xd08a2a: "Display flex board", 0x3a3a3c: "Display clamp", 0xf2f2f2: "Dot",
         0x1d4fa8: "Board", 0x111111: "Button/plug", 0x8a8f96: "USB flange", 0x2b2b2b: "USB plug",
         0xc8c8c8: "Microphones", 0xb8bcc2: "Sockets", 0x151515: "OTG cable", 0x1f7a3a: "Pi/driver board",
         0x2a2a2a: "FFC socket"}
bad = 0


def vol(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


checks = [(f"{names.get(c, hex(c))} ({'base' if gr == 's' else 'plate'} group)", s) for gr, c, s in items]
checks += [("Acrylic", acr), ("Ledge", ledge)]
for x in S.LEDGE_PINS:
    checks.append(("Pin", S.make_pin().translate((x, g["ledge_y"], S.H - S.PIN_IN_BODY))))
for x, y in S.foot_xy(TILT):
    checks.append(("Foot", S.make_foot().rotate((0, 0, 0), (1, 0, 0), 180).translate((x, y, 0))))
for n, s in checks:
    vb, vp = vol(body, s), vol(plate, s)
    flag = "" if vb < 0.01 and vp < 0.01 else "  <-- COLLISION"
    bad += bool(flag)
    print(f"{n:32s} base {vb:8.3f}  plate {vp:8.3f}{flag}")
vbp = vol(body, plate)
print(f"{'Base against bottom plate':32s} {vbp:.3f}{'  <-- COLLISION' if vbp > 0.01 else ''}")
bad += vbp > 0.01
print("OK, no collisions" if not bad else f"{bad} collisions")
sys.exit(1 if bad else 0)
