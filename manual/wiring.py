"""Wiring diagram in the same style as the assembly steps (step 8). python3 wiring.py OUT.png"""
import sys
from font import font
from PIL import Image, ImageDraw, ImageFont
INK, GREY = (20, 20, 20), (225, 225, 225)
im = Image.new("RGB", (1800, 1200), "white"); d = ImageDraw.Draw(im)
f = lambda s: font(s)
def box(x0, y0, x1, y1, title, fill="white", size=34):
    d.rounded_rectangle([x0, y0, x1, y1], radius=14, outline=INK, width=5, fill=fill)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2), title, font=f(size), fill=INK, anchor="mm", align="center")
def port(x, y, label, anchor="mm", w=120, h=44):
    d.rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], outline=INK, width=4, fill=GREY)
    d.text((x, y), label, font=f(24), fill=INK, anchor="mm")
def wire(pts, label=None, at=0, w=6, dash=False):
    for a, b in zip(pts, pts[1:]):
        d.line([a, b], fill=INK, width=w)
    for p in pts[1:-1]:
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=INK)
    if label:
        (x0, y0), (x1, y1) = pts[at], pts[at + 1]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        tw = d.textlength(label, font=f(24))
        d.rectangle([mx - tw / 2 - 8, my - 18, mx + tw / 2 + 8, my + 18], fill="white")
        d.text((mx, my), label, font=f(24), fill=INK, anchor="mm")

d.text((60, 40), "8", font=f(110), fill=INK)
# wires first, boxes on top
wire([(290, 360), (290, 520)], "ribbon cable (FFC)")
wire([(520, 640), (760, 640)])
d.text((640, 690), "Mini-HDMI adapters", font=f(24), fill=INK, anchor="mm"); d.text((640, 720), "+ ribbon", font=f(24), fill=INK, anchor="mm")
wire([(1100, 360), (1100, 520)], "OTG cable")
wire([(730, 1020), (730, 930), (290, 930), (290, 760)], "Y cable", 1)
wire([(730, 930), (1030, 930), (1030, 760)])
wire([(1300, 590), (1380, 590)], w=4)
box(60, 200, 520, 360, "Display"); port(290, 360, "FFC", w=100)
box(60, 520, 520, 760, "Display\ndriver board")
port(290, 520, "FFC", w=100); port(520, 640, "Mini-HDMI", w=150); port(290, 760, "USB-C", w=120)
d.text((305, 830), "micro-USB to USB-C adapter", font=f(22), fill=INK, anchor="lm")
box(900, 200, 1300, 360, "USB sound card"); port(1100, 360, "USB", w=100)
box(760, 520, 1300, 760, "Raspberry Pi Zero 2 W")
port(760, 640, "Mini-HDMI", w=150); port(1100, 520, "USB", w=100); port(1030, 760, "PWR", w=100)
box(560, 1020, 900, 1140, "USB-C socket (back)", size=30)

# GPIO header: pins 1–12, odd row on top
hx, hy, p = 1390, 560, 48
d.text((hx, hy - 50), "GPIO header", font=f(28), fill=INK)
used = {5, 6, 9, 11}
for n in range(1, 13):
    col, row = (n - 1) // 2, (n - 1) % 2
    x, y = hx + col * p, hy + row * p
    d.rectangle([x, y, x + 38, y + 38], outline=INK, width=3, fill=INK if n in used else "white")
    d.text((x + 19, y + 19), str(n), font=f(20), fill="white" if n in used else INK, anchor="mm")
d.text((hx, hy + 2 * p + 8), "pin 1: the corner next to the SD card", font=f(20), fill=INK)
def button(y, title, s_pin, g_pin):
    d.rounded_rectangle([1390, y, 1740, y + 170], radius=14, outline=INK, width=5, fill="white")
    d.text((1410, y + 18), title, font=f(28), fill=INK)
    d.text((1410, y + 68), f"S  to pin {s_pin}", font=f(26), fill=INK)
    d.text((1410, y + 110), f"–  to pin {g_pin} (GND)", font=f(26), fill=INK)
button(760, "Right button (power)", "5 (GPIO 3)", 6)
button(960, "Left button (mic)", "11 (GPIO 17)", 9)
d.text((1390, 1150), "female–female jumper wires", font=f(22), fill=INK)
im.convert("L").quantize(16).save(sys.argv[1], optimize=True)
