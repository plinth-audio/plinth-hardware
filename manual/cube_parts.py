"""Parts and steps of the light cube for the drawings → parts/, parts.json, steps.json. Run by cube.sh."""
import json, os, sys
import cadquery as cq
import numpy as np, trimesh
OUT, STEPS = sys.argv[1:3]
sys.argv = ["x"]
import light_cube as L

def leds():
    """The board as you see it: 8 x 8 single LEDs instead of one block."""
    t, pitch = 1.2, 2.7
    b = L.rbox(L.MX, L.MX, L.BOARD_Z, L.BOARD_Z + t, L.MX_R)
    for i in range(8):
        for k in range(8):
            x, y = (i - 3.5) * pitch, (k - 3.5) * pitch
            b = b.union(L.box(x - 1, x + 1, y - 1, y + 1, L.BOARD_Z + t - 0.1, L.BOARD_Z + t + L.MX_LED_H))
    b = b.union(L.box(-L.USB_W / 2, L.USB_W / 2, L.MX / 2 - 6.5, L.MX / 2 + L.USB_OUT, L.BOARD_Z - L.USB_H, L.BOARD_Z + 0.1).edges("|Y").fillet(1.2))
    for x in L.BTN_X:
        b = b.union(L.box(x - 1.6, x + 1.6, L.BTN_Y - 1.2, L.BTN_Y + 1.2, L.BOARD_Z - 1.2, L.BOARD_Z + 0.1)).union(L.cyl(1.4, x, L.BTN_Y, L.BOARD_Z - 1.7, L.BOARD_Z))
    return b

def cable():
    y, z = L.MX / 2 + L.USB_OUT, L.BOARD_Z - L.USB_H / 2
    c = L.usb_plug(y).union(L.box(-4.1, 4.5, y - 5, y + 1, z - 1.2, z + 1.2).edges("|Y").fillet(1.1))
    return c.union(cq.Workplane("XZ", origin=(0.2, y + 24, z)).circle(1.9).extrude(-45))

parts = {}
for name, solid, color in (("base", L.light_base(), "dark"), ("board", leds(), "part"), ("hood", L.light_hood(), "body"), ("cable", cable(), "part")):
    p = os.path.join(OUT, name + ".stl")
    cq.exporters.export(solid, p, tolerance=0.02, angularTolerance=0.15)
    parts[name] = {"color": color, "kind": "print" if name in ("base", "hood") else "buy", "bounds": np.round(trimesh.load(p).bounds, 2).tolist()}
json.dump({"parts": parts, "screws": []}, open(os.path.join(OUT, "parts.json"), "w"))

V = [208, 36]              # from behind and above: the opening for the cable faces the reader
def T(id, show, view, **k):
    return dict(id="thumb_" + id, show=show, view=view, res=[500, 500], zoom=1.1, **{"line": 2.4, **k})
steps = [
    T("base", ["base"], V), T("hood", ["hood"], V), T("board", ["board"], V, line=1.4), T("cable", ["cable"], V),
    dict(id="board", number=1, line=1.8, show=["base", "board"], view=V, move={"board": [0, 0, 32]}, parts=[["thumb_base", "1×"], ["thumb_board", "1×"]]),
    dict(id="hood", number=2, line=1.8, show=["base", "board", "hood"], view=V, move={"hood": [0, 0, 42]}, parts=[["thumb_hood", "1×"]]),
    dict(id="cable", number=3, line=1.8, show=["base", "board", "hood", "cable"], view=V, move={"cable": [0, 38, 0]}, parts=[["thumb_cable", "1×"]]),
    # from below, the opening for the cable towards the reader: BOOT is on the left (photo of the board)
    dict(id="boot", line=1.8, show=["base", "board"], flip_x=180, view=[12, 50], res=[1500, 1000],
         labels=[{"text": "BOOT", "at": [L.BTN_X[0] - 3.2, L.BTN_Y - 7.5, 0]}, {"text": "RESET", "at": [L.BTN_X[1] - 3.6, L.BTN_Y - 7.5, 0]}]),
]
json.dump(steps, open(STEPS, "w"), indent=1)
