"""Assembly steps → steps.json. Offsets are in world coordinates (mm) of the upright stand:
x to the right, y to the back, z up. flip_x 180 = base upside down (working inside from below)."""
import json, math, os, sys
P = json.load(open(sys.argv[1]))             # parts.json (for a few dimensions)
t = math.radians(-15)
def rot(v):                                   # direction on the tilted front
    x, y, z = v; return [x, y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)]

V_IN = [200, 55]          # base upside down, looking into the chamber
V_OUT = [35, 26]          # upright, from the front left
V_PLATE = [25, 50]
inner = ["base", "dot_r", "dot_l", "ky_r", "ky_l"]
disp = ["display", "clamp_bottom", "clamp_top"]
cs = [{"group": "clamp_bottom"}, {"group": "clamp_top"}]
board = ["plate", "pi", "driver"]
bs = [{"group": "pi"}, {"group": "driver"}]
feet = [f"foot{i}" for i in range(4)]
pins = ["pin0", "pin1", "pin2"]
top = ["ledge"] + pins
everything = inner + disp + ["sound", "otg", "usb_socket"] + board

# record cover leaning against the acrylic
H, y0 = P["H"], P["ledge_y"] + P["ledge_r"] + 1
run = P["acr_y"] - 0.2 - y0 - 3
a = math.asin(run / 314)
cover = {"center": [0, y0 + math.sin(a) * 157 + math.cos(a) * 1.5, H + math.cos(a) * 157 - math.sin(a) * 1.5],
         "size": [314, 3, 314], "rot_x": -math.degrees(a), "color": "part"}

def T(id, show, view=(30, 30), res2=None, **k):
    return dict(id="thumb_" + id, show=show, view=list(view), res=res2 or [500, 500], line=3.2, zoom=1.1, **k)
usb, us = ["usb_socket"], [{"group": "usb_socket"}]
steps = [
    T("dot", ["dot_r"], (90, 20)), T("ky", ["ky_r"], (70, 30)), T("display", ["display"]),
    T("clamp", ["clamp_bottom"], (30, 40)), T("sound", ["sound", "otg"], (30, 40)), T("usb", ["usb_socket"], (200, 25)),
    T("pi", ["pi"], (20, 50)), T("driver", ["driver"], (20, 50)), T("foot", ["foot0"], (20, 30), flip_x=180),
    T("ledge", ["ledge"], (20, 30)), T("pin", ["pin0"], (20, 20)), T("acrylic", ["acrylic"], (30, 20)),
    T("cap", ["cap"], (30, 30)), T("base", ["base"], (35, 26), res2=[1100, 1100]), T("plate", ["plate"], (20, 50), res2=[1100, 1100]),
    T("m2", [], (0, 20), screw_thumb=["M2", 6]), T("m25", [], (0, 20), screw_thumb=["M2.5", 8]),
    T("m3", [], (0, 20), screw_thumb=["M3", 12]),

    dict(id="ribs", number=1, show=["base", "ribs"], flip_x=180, view=V_IN, move={"ribs": [0, 30, -90]}, reverse=True),
    dict(id="buttons", number=2, show=inner, flip_x=180, view=V_IN,
         move={"dot_r": [-45, 0, 0], "dot_l": [45, 0, 0], "ky_r": [0, 0, -75], "ky_l": [0, 0, -75]},
         parts=[["thumb_dot", "2×"], ["thumb_ky", "2× KY-004"]]),
    dict(id="usb", number=3, show=inner + ["usb_socket"], flip_x=180, view=V_IN,
         move={"usb_socket": [0, -35, -40]}, screws=[{"group": "usb_socket", "explode": 22}],
         parts=[["thumb_usb", "1×"]]),
    dict(id="display", number=4, show=inner + usb + ["display"], flip_x=180, view=V_IN, screws=us,
         move={"display": [0, 20, -110]}, parts=[["thumb_display", "1×"]]),
    dict(id="clamps", number=5, show=inner + usb + disp, flip_x=180, view=V_IN,
         move={"clamp_bottom": rot([0, 30, 0]), "clamp_top": rot([0, 30, 0])},
         screws=us + [{"group": "clamp_bottom", "explode": 28}, {"group": "clamp_top", "explode": 28}],
         parts=[["thumb_clamp", "2×"], ["thumb_m25", "6× M2.5"]]),
    dict(id="soundcard", number=6, show=inner + usb + disp + ["sound", "otg"], flip_x=180, view=V_IN,
         move={"sound": [45, 0, -70], "otg": [45, 0, -70]}, arrows={"sound": 1}, screws=cs + us,
         parts=[["thumb_sound", "1×"]]),
    dict(id="boards", number=7, show=board, view=V_PLATE,
         move={"pi": [0, 0, 35], "driver": [0, 0, 35]},
         screws=[{"group": "pi", "explode": 18}, {"group": "driver", "explode": 18}],
         parts=[["thumb_pi", "1×"], ["thumb_driver", "1×"], ["thumb_m2", "4× M2"], ["thumb_m25", "4× M2.5"]]),
    dict(id="close", number=9, show=everything, flip_x=180, view=V_IN,
         move={k: [0, 0, -70] for k in board}, arrows={"plate": 1},
         screws=cs + [{"group": "usb_socket"}] + bs + [{"group": "plate", "explode": 30}],
         parts=[["thumb_m3", "4× M3"]]),
    dict(id="feet", number=10, show=everything + feet, flip_x=180, view=V_IN,
         screws=cs + [{"group": "usb_socket"}] + bs + [{"group": "plate"}],
         move={f: [0, 0, -35] for f in feet}, parts=[["thumb_foot", "4×"]]),
    dict(id="ledge", number=11, show=everything + feet + top, view=V_OUT, turn=True, screws=cs + bs + [{"group": "plate"}],
         move={"ledge": [0, 0, 45], "pin0": [0, 0, 22], "pin1": [0, 0, 22], "pin2": [0, 0, 22]}, arrows={"ledge": 1},
         parts=[["thumb_ledge", "1×"], ["thumb_pin", "3×"]]),
    dict(id="acrylic", number=12, show=everything + feet + top + ["acrylic", "cap"], view=V_OUT,
         move={"acrylic": [0, 0, 110], "cap": [0, 0, 190]}, parts=[["thumb_acrylic", "1×"], ["thumb_cap", "1×"]]),
    dict(id="done", number=13, show=everything + feet + top + ["acrylic", "cap"], view=V_OUT, boxes=[cover]),
]
json.dump(steps, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "steps.json"), "w"), indent=1)
print(len(steps), "steps")
