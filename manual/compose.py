"""Add IKEA-style annotations to rendered steps: arrows, dashed screw paths, step number, parts box.
python3 compose.py OUT_DIR STEPS_JSON FINAL_DIR"""
import json, math, os, sys
from font import font
from PIL import Image, ImageDraw, ImageFont
OUT, STEPS, FINAL = sys.argv[1:4]
os.makedirs(FINAL, exist_ok=True)
INK = (20, 20, 20)
steps = json.load(open(STEPS))

def arrow(d, a, b, w=7, head=30, shorten=(0.18, 0.12)):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy)
    if L < 40: return
    ux, uy = dx / L, dy / L
    s = (ax + ux * L * shorten[0], ay + uy * L * shorten[0]); e = (bx - ux * L * shorten[1], by - uy * L * shorten[1])
    d.line([s, (e[0] - ux * head * 0.6, e[1] - uy * head * 0.6)], fill=INK, width=w)
    px, py = -uy, ux
    d.polygon([e, (e[0] - ux * head + px * head * 0.5, e[1] - uy * head + py * head * 0.5),
               (e[0] - ux * head - px * head * 0.5, e[1] - uy * head - py * head * 0.5)], fill=INK)

def dashed(d, a, b, dash=12, gap=9, w=3):
    ax, ay = a; bx, by = b; L = math.hypot(bx - ax, by - ay)
    if L < 1: return
    ux, uy = (bx - ax) / L, (by - ay) / L; t = 0
    while t < L:
        t2 = min(t + dash, L)
        d.line([(ax + ux * t, ay + uy * t), (ax + ux * t2, ay + uy * t2)], fill=INK, width=w); t = t2 + gap

CELL = 190                                   # one part in the parts box

def make_room(im, st):
    """Cut the empty edge at the top and bottom, but leave the step number and the parts box free of the drawing."""
    ink = im.convert("L").point(lambda v: 255 if v < 250 else 0)
    _, top, _, bottom = ink.getbbox()
    free = [(40, 40, 330 if st.get("turn") else 220, 180)] if "number" in st else []
    if st.get("parts"):
        free.append((im.width - len(st["parts"]) * CELL - 100, 30, im.width - 40, 45 + CELL + 85))
    pad = 60 - top
    while any(ink.crop((x0, y0 - pad, x1, y1 - pad)).getbbox() for x0, y0, x1, y1 in free):
        pad += 5
    out = Image.new("RGB", (im.width, bottom + pad + 60), "white"); out.paste(im, (0, pad))
    return out

for st in steps:
    p = os.path.join(OUT, st["id"] + ".png")
    if not os.path.exists(p) or st["id"].startswith("thumb_"): continue
    im = Image.open(p).convert("RGB"); d = ImageDraw.Draw(im)
    notes = json.load(open(os.path.join(OUT, st["id"] + ".json")))
    for a, b in notes["screws"]:
        dashed(d, a, b)
    for a, b in notes["arrows"]:
        arrow(d, *((b, a) if st.get("reverse") else (a, b)), shorten=(0.12, 0.12) if st.get("reverse") else (0.18, 0.12))
    im = make_room(im, st); d = ImageDraw.Draw(im)
    if "number" in st:
        d.text((60, 40), str(st["number"]), font=font(110), fill=INK)
    if st.get("turn"):                       # "turn it over" symbol next to the number
        cx, cy, r = 260, 100, 48
        d.arc([cx - r, cy - r, cx + r, cy + r], 200, 120 + 360 - 20, fill=INK, width=8)
        ex, ey = cx + r * math.cos(math.radians(100)), cy + r * math.sin(math.radians(100))
        d.polygon([(ex - 22, ey - 2), (ex + 10, ey - 22), (ex + 8, ey + 16)], fill=INK)
    # parts box: [[thumb id, count text], …]
    if st.get("parts"):
        thumbs = [(Image.open(os.path.join(OUT, t + ".png")).convert("RGB"), n) for t, n in st["parts"]]
        cell = CELL; f = font(38)
        bw = len(thumbs) * cell + 30; bx0 = im.width - bw - 50; by0 = 45
        d.rounded_rectangle([bx0, by0, bx0 + bw, by0 + cell + 60], radius=18, outline=INK, width=4, fill="white")
        for i, (t, n) in enumerate(thumbs):
            from PIL import ImageOps
            bb = ImageOps.invert(t.convert("L")).getbbox()
            t = t.crop(bb) if bb else t.copy(); t.thumbnail((cell - 20, cell - 20))
            x = bx0 + 15 + i * cell + (cell - t.width) // 2
            im.paste(t, (x, by0 + 12 + (cell - 20 - t.height) // 2))
            tw = d.textlength(n, font=f)
            d.text((bx0 + 15 + i * cell + (cell - tw) / 2, by0 + cell + 5), n, font=f, fill=INK)
    im.convert("L").quantize(16).save(os.path.join(FINAL, st["id"] + ".png"), optimize=True)
    print("ok", st["id"])
