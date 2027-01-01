"""Which way round the pins go on a round INMP441 board, in the style of the assembly steps.
python3 solder.py OUT_DIR → solder_i2s.png. The board is drawn after photos of a real one (13.8 mm across,
pin rows 7.84 mm apart, 2.54 mm pitch)."""
import os, sys
from font import font
from PIL import Image, ImageDraw

INK, PART, DARK, GREY = (20, 20, 20), (238, 238, 238), (200, 200, 200), (120, 120, 120)
W, H, AA = 1800, 1290, 2                     # drawn twice as large, then scaled down
im = Image.new("RGB", (W * AA, H * AA), "white"); d = ImageDraw.Draw(im)
k = lambda *v: [x * AA for x in v]
def rect(x0, y0, x1, y1, fill="white", w=4, r=0):
    d.rounded_rectangle(k(x0, y0, x1, y1), radius=r * AA, fill=fill, outline=INK, width=w * AA)
def disc(x, y, r, fill="white", w=4):
    d.ellipse(k(x - r, y - r, x + r, y + r), fill=fill, outline=INK, width=w * AA)
def line(*p, w=4, fill=INK):
    d.line(k(*p), fill=fill, width=w * AA, joint="curve")
def text(x, y, s, size=30, anchor="mm", fill=INK, bold=True):
    d.multiline_text(k(x, y), s, font=font(size * AA, bold), fill=fill, anchor=anchor, align="center" if anchor[0] == "m" else "left", spacing=8 * AA)
def turned(x, y, s, size):                   # text upside down, as printed on the board
    f = font(size * AA); b = f.getbbox(s); t = Image.new("L", (b[2] + 8, b[3] + 8), 0)
    ImageDraw.Draw(t).text((4, 4), s, font=f, fill=255); t = t.rotate(180)
    im.paste(Image.new("RGB", t.size, INK), (int(x * AA - t.width / 2), int(y * AA - t.height / 2)), t)

D, ROW, PITCH = 13.8, 3.92, 2.54

# --- the two sides of the board ---
def face(cx, cy, s):
    for w, c in ((2.5, INK), (-2.5, PART)):   # disc with two notches in the edge, outline 5 wide
        m = Image.new("L", im.size, 0); q = ImageDraw.Draw(m)
        R, r = D / 2 * s + w, 0.75 * s - w
        q.ellipse(k(cx - R, cy - R, cx + R, cy + R), fill=255)
        for y in (cy - D / 2 * s, cy + D / 2 * s):
            q.ellipse(k(cx - r, y - r, cx + r, y + r), fill=0)
        im.paste(c, (0, 0), m)
    for sy in (-1, 1):
        for i in (-1, 0, 1):
            x, yp = cx + i * PITCH * s, cy + sy * ROW * s
            disc(x, yp, 0.85 * s, DARK, 3); disc(x, yp, 0.42 * s, "white", 3)
s, cy = 32, 250
face(470, cy, s)
rect(470 - 1.9 * s, cy - 1.45 * s, 470 + 1.9 * s, cy + 1.45 * s, DARK, 4, 8)          # metal can
rect(470 - 1.6 * s, cy - 1.15 * s, 470 + 1.6 * s, cy + 1.15 * s, DARK, 2, 6)
for dx in (3.1, 4.5):                                                                # two small parts
    rect(470 + dx * s, cy - 0.85 * s, 470 + (dx + 0.9) * s, cy + 0.85 * s, "white", 3)
text(470, 520, "Side with the metal microphone", 34)
text(470, 566, "Put the pins in from this side", 30, fill=GREY)
face(1330, cy, s)
disc(1330, cy, 0.5 * s, INK)
for i, (a, b) in enumerate((("SCK", "SD"), ("WS", "VDD"), ("L/R", "GND"))):
    x = 1330 + (i - 1) * PITCH * s
    turned(x, cy - 2.25 * s, a, 23); text(x, cy + 2.25 * s, b, 23)
text(1330, 520, "Side with the small hole and the names", 34)
text(1330, 566, "Solder on this side", 30, fill=GREY)
line(60, 630, W - 60, 630, w=2, fill=DARK)

# --- seen from the side: up = +1 pins on the microphone side (right), -1 on the side with the hole (wrong) ---
def side(cx, y, s, up):
    t = 1.6 * s
    def box(x0, x1, h0, h1, **q):            # heights above the top of the board, towards the microphone
        rect(cx + x0 * s, y - h1 * s, cx + x1 * s, y - h0 * s, **q)
    for sx in (-1, 1):
        c = sx * ROW
        if up > 0:
            box(c - 0.32, c + 0.32, 2.5, 8.5, fill="white"); box(c - 1.27, c + 1.27, 0, 2.5, fill=INK)
            joint = [(c - 0.95, -1.6), (c + 0.95, -1.6), (c + 0.3, -2.9), (c - 0.3, -2.9)]
        else:
            box(c - 0.32, c + 0.32, -10.1, -4.1, fill="white"); box(c - 1.27, c + 1.27, -4.1, -1.6, fill=INK)
            joint = [(c - 0.95, 0), (c + 0.95, 0), (c + 0.3, 1.3), (c - 0.3, 1.3)]
        p = [(cx + a * s, y - b * s) for a, b in joint]
        d.polygon([q * AA for v in p for q in v], fill=DARK); line(*[q for v in p + p[:1] for q in v], w=4)
    box(-1.9, 1.9, 0, 1.0, fill=DARK, r=4)                                            # microphone
    box(-D / 2, D / 2, -1.6, 0, fill=PART, w=5)                                       # board
    rect(cx - 0.5 * s, y + 3, cx + 0.5 * s, y + t - 3, "white", 1)                     # sound hole through the board
    line(cx - 0.5 * s, y + 4, cx - 0.5 * s, y + t, w=3); line(cx + 0.5 * s, y + 4, cx + 0.5 * s, y + t, w=3)
def label(x0, y0, x1, y1, s):
    line(x0, y0, x1, y1, w=3); d.ellipse(k(x0 - 6, y0 - 6, x0 + 6, y0 + 6), fill=INK); text(x1 + 12, y1, s, 28, "lm")

s, cx, y = 30, 330, 1050
disc(90, 710, 34, INK); line(74, 711, 86, 724, 108, 697, w=8, fill="white"); text(140, 710, "Right", 40, "lm")
side(cx, y, s, 1)
label(cx + ROW * s, y - 6.5 * s, 590, y - 6.5 * s, "long ends of the pins")
line(cx, y - 0.5 * s, cx, y - 9.0 * s, w=3); disc(cx, y - 0.5 * s, 6, INK, 1); text(cx, y - 9.7 * s, "metal microphone", 28)
label(cx + (ROW + 0.3) * s, y + 2.3 * s, 590, y + 1.9 * s, "solder joints, cut short")
label(cx, y + 2.3 * s, 590, y + 4.2 * s, "sound gets in here,\nkeep the hole clean")
ax = cx - ROW * s
line(ax, y + 3.6 * s, ax, y + 4.7 * s, w=8); d.polygon(k(ax - 15, y + 4.6 * s, ax + 15, y + 4.6 * s, ax, y + 5.6 * s), fill=INK)
text(ax, y + 6.4 * s, "to the holder", 30, fill=GREY)
cx, y = 1330, 830
disc(1010, 710, 34, INK); line(996, 696, 1024, 724, w=8, fill="white"); line(996, 724, 1024, 696, w=8, fill="white")
text(1060, 710, "Wrong", 40, "lm")
side(cx, y, s, -1)
text(1330, 1215, "Pins on the side with the hole:\nthe board does not fit into the holder", 30, fill=GREY)
im.resize((W, H), Image.LANCZOS).convert("L").quantize(16).save(os.path.join(sys.argv[1], "solder_i2s.png"), optimize=True)
