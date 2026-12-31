"""Assembly steps → steps.json. Offsets are in world coordinates (mm) of the upright stand:
x to the right, y to the back, z up. flip_x 180 = base upside down (working inside from below).
arrow_to: end of the arrow, as an offset from the final place (default: the final place)."""
import json, math, os, sys
P = json.load(open(sys.argv[1]))             # parts.json (for a few dimensions)
t = math.radians(-15)
def rot(v):                                   # direction on the tilted front
    x, y, z = v; return [x, y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)]

V_IN = [200, 55]          # base upside down, looking into the chamber at the back wall
V_BACK = [-20, 55]        # the same from the other side, looking at the front wall with the display
V_OUT = [35, 26]          # upright, from the front left
V_FLAT = [20, 50]         # with flip_x 90: carrier flat on the table, posts up
buttons = ["dot_r", "dot_l", "ky_r", "ky_l"]
usb, us = ["usb_socket"], [{"group": "usb_socket"}]
mic = ["holder", "sound", "otg"]
board = ["carrier", "pi", "driver"]
bs = [{"group": "pi"}, {"group": "driver"}]
cs = [{"group": "carrier_in"}]
feet = [f"foot{i}" for i in range(4)]
pins = ["pin0", "pin1", "pin2"]
top = ["ledge"] + pins
inside = ["base"] + buttons + usb + mic + ["display"] + board
everything = inside + ["plate"]

# record cover leaning against the acrylic
H, y0 = P["H"], P["ledge_y"] + P["ledge_r"] + 1
run = P["acr_y"] - 0.2 - y0 - 3
a = math.asin(run / 314)
cover = {"center": [0, y0 + math.sin(a) * 157 + math.cos(a) * 1.5, H + math.cos(a) * 157 - math.sin(a) * 1.5],
         "size": [314, 3, 314], "rot_x": -math.degrees(a), "color": "part"}

def T(id, show, view=(30, 30), res2=None, **k):
    return dict(id="thumb_" + id, show=show, view=list(view), res=res2 or [500, 500], line=3.2, zoom=1.1, **k)
steps = [
    T("dot", ["dot_r"], (90, 20)), T("ky", ["ky_r"], (70, 30)), T("display", ["display"]),
    T("carrier", ["carrier"], V_FLAT, flip_x=90, res2=[900, 900]), T("holder", ["holder"], (200, 25)), T("sound", ["sound"], (30, 40)),
    T("holder_i2s", ["holder_i2s"], (20, 25)), T("mic_i2s", ["mic_i2s"], (30, 30)), T("usb", ["usb_socket"], (200, 25)),
    T("pi", ["pi"], V_FLAT, flip_x=90), T("driver", ["driver"], V_FLAT, flip_x=90), T("foot", ["foot0"], (20, 30), flip_x=180),
    T("ledge", ["ledge"], (20, 30)), T("pin", ["pin0"], (20, 20)), T("acrylic", ["acrylic"], (30, 20)),
    T("cap", ["cap"], (30, 30)), T("base", ["base"], (35, 26), res2=[1100, 1100]), T("plate", ["plate"], (20, 50), res2=[1100, 1100]),
    T("m25", [], (0, 20), screw_thumb=["M2.5", 8]), T("m3", [], (0, 20), screw_thumb=["M3", 12]),

    dict(id="ribs", number=1, show=["base", "ribs"], flip_x=180, view=V_BACK, move={"ribs": [0, 30, -90]}, reverse=True),
    dict(id="buttons", number=2, show=["base"] + buttons, flip_x=180, view=V_IN,
         move={"dot_r": [-45, 0, 0], "dot_l": [45, 0, 0], "ky_r": [0, 0, -75], "ky_l": [0, 0, -75]},
         parts=[["thumb_dot", "2×"], ["thumb_ky", "2× KY-004"]]),
    dict(id="usb", number=3, show=["base"] + buttons + usb, flip_x=180, view=V_IN,
         move={"usb_socket": [0, -35, -40]}, screws=[{"group": "usb_socket", "explode": 22}],
         parts=[["thumb_usb", "1×"]]),
    dict(id="microphone", number=4, show=["base"] + buttons + usb + mic, flip_x=180, view=V_IN, screws=us,
         move={"holder": [0, 0, -65], "sound": [75, 0, -65], "otg": [75, 0, -65]}, arrows={"holder": 1, "sound": 1},
         arrow_to={"sound": [0, 0, -65]}, parts=[["thumb_holder", "1×"], ["thumb_sound", "1×"]]),
    dict(id="microphone_i2s", number=4, show=["base"] + buttons + usb + ["holder_i2s", "mic_i2s"], flip_x=180, view=V_IN,
         move={"holder_i2s": [0, 0, -65], "mic_i2s": [0, -45, -65]}, arrow_to={"mic_i2s": [0, 0, -65]},
         screws=us + [{"group": "mic_i2s", "explode": 16}],
         parts=[["thumb_holder_i2s", "1×"], ["thumb_mic_i2s", "1×"], ["thumb_m25", "2× M2.5"]]),
    dict(id="display", number=5, turn=True, show=["base"] + buttons + usb + mic + ["display"], flip_x=180, view=V_BACK,
         screws=us, move={"display": rot([0, 6, -100])}, parts=[["thumb_display", "1×"]]),
    dict(id="boards", number=6, show=board, flip_x=90, view=V_FLAT, move={"pi": rot([0, 32, 0]), "driver": rot([0, 32, 0])},
         screws=[{"group": "pi", "explode": 16}, {"group": "driver", "explode": 16}],
         parts=[["thumb_carrier", "1×"], ["thumb_pi", "1×"], ["thumb_driver", "1×"], ["thumb_m25", "8× M2.5"]]),
    dict(id="carrier", number=7, show=inside, flip_x=180, view=V_BACK, move={k: rot([0, 0, -95]) for k in board}, arrows={"carrier": 1},
         screws=us + bs + [{"group": "carrier_in", "explode": 30}], parts=[["thumb_m25", "4× M2.5"]]),
    dict(id="close", number=9, show=everything, flip_x=180, view=V_BACK, move={"plate": [0, 0, -70]},
         screws=us + bs + cs + [{"group": "plate", "explode": 30}], parts=[["thumb_plate", "1×"], ["thumb_m3", "4× M3"]]),
    dict(id="feet", number=10, show=everything + feet, flip_x=180, view=V_BACK, screws=us + bs + cs + [{"group": "plate"}],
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
