"""Dimension drawings from the CAD model.
  python3 drawings.py spec PARTS_DIR/parts.json drawings.json      → views for render.py
  python3 drawings.py sheet RENDER_DIR PARTS_DIR/parts.json OUT_DIR → dimensions.png, acrylic.png"""
import json, math, os, sys
from PIL import Image, ImageDraw
from font import font

INK, PPM = (20, 20, 20), 4.0          # pixels per mm, the same in all views

def model(parts_json):
    d = json.load(open(parts_json)); b = {k: v["bounds"] for k, v in d["parts"].items()}
    m = dict(d)
    m["x1"] = b["base"][1][0]; m["depth"] = b["base"][1][1]; m["H"] = b["base"][1][2]
    m["table"] = min(b[k][0][2] for k in b if k.startswith("foot"))
    m["ledge"] = b["ledge"]; m["acr_b"] = b["acrylic"]; m["cap_top"] = b["cap"][1][2]
    return m

def spec(parts_json, out):
    m = model(parts_json); x1, t, D = m["x1"], m["table"], m["depth"]
    ly0, lz1 = m["ledge"][0][1], m["ledge"][1][2]; ly1 = m["ledge"][1][1]
    ay0 = m["acr_b"][0][1]
    outside = ["base", "plate", "ledge", "acrylic", "cap", "display"] + [k for k in m["parts"] if k.startswith("foot")]
    common = dict(show=outside, ppm=PPM, line=2.0, pad=30)
    views = [
        dict(id="dim_front", view=[0, 0], points={
            "l": [-x1, 0, t], "r": [x1, 0, t]}, **common),
        dict(id="dim_side", view=[-90, 0], points={
            "front": [x1, 0, 0], "back": [x1, D, 0], "table_f": [x1, 0, t], "table_b": [x1, D, t],
            "shelf": [x1, D, m["H"]], "cap": [x1, m["acr_b"][1][1], m["cap_top"]], "ledge_top": [x1, (ly0 + ly1) / 2, lz1],
            "ledge_back": [x1, ly1, lz1], "acr_front": [x1, ay0, lz1],
            "tilt_up": [x1, 0, 60], "tilt_face": [x1, 60 * math.tan(math.radians(m["tilt"])), 60]}, **common),
        dict(id="dim_top", view=[0, 90], points={
            "l": [-x1, 0, m["H"]], "r": [x1, 0, m["H"]], "lb": [-x1, D, m["H"]],
            "ledge_l": [-m["ledge"][1][0], ly1, lz1], "ledge_r": [m["ledge"][1][0], ly1, lz1]}, **common),
    ]
    json.dump(views, open(out, "w"), indent=1)

def arrowhead(d, tip, ux, uy, size=16):
    px, py = -uy, ux
    d.polygon([tip, (tip[0] - ux * size + px * size * 0.35, tip[1] - uy * size + py * size * 0.35),
               (tip[0] - ux * size - px * size * 0.35, tip[1] - uy * size - py * size * 0.35)], fill=INK)

def dim(im, a, b, axis, at, text, side=1):
    """Dimension between points a and b, measured along 'h' or 'v'; the dimension line lies at x/y = at."""
    d = ImageDraw.Draw(im); f = font(30, bold=False)
    if axis == "h":
        A, B = (a[0], at), (b[0], at)
        for p in (a, b):
            d.line([(p[0], p[1] + math.copysign(6, at - p[1])), (p[0], at + math.copysign(10, at - p[1]))], fill=INK, width=2)
    else:
        A, B = (at, a[1]), (at, b[1])
        for p in (a, b):
            d.line([(p[0] + math.copysign(6, at - p[0]), p[1]), (at + math.copysign(10, at - p[0]), p[1])], fill=INK, width=2)
    d.line([A, B], fill=INK, width=2)
    L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
    arrowhead(d, B, ux, uy); arrowhead(d, A, -ux, -uy)
    mx, my = (A[0] + B[0]) / 2, (A[1] + B[1]) / 2
    if axis == "h":
        d.text((mx, my - 8 * side), text, font=f, fill=INK, anchor="mb" if side > 0 else "mt")
    else:
        w = int(d.textlength(text, font=f)) + 8
        t = Image.new("RGBA", (w, 44), (255, 255, 255, 0)); ImageDraw.Draw(t).text((w / 2, 40), text, font=f, fill=INK, anchor="mb")
        t = t.rotate(90, expand=True)
        im.paste(t, (int(mx - 46) if side > 0 else int(mx + 4), int(my - w / 2)), t)

def note(d, xy, lines, size=28):
    y = xy[1]
    for i, s in enumerate(lines):
        d.text((xy[0], y), s, font=font(size, bold=(i == 0)), fill=INK); y += size + 12

def sheet(render_dir, parts_json, out_dir):
    m = model(parts_json); os.makedirs(out_dir, exist_ok=True)
    v = {}
    for k in ("front", "side", "top"):
        v[k] = (Image.open(os.path.join(render_dir, f"dim_{k}.png")).convert("RGB"),
                json.load(open(os.path.join(render_dir, f"dim_{k}.json")))["points"])
    (fi, fp), (si, sp), (ti, tp) = v["front"], v["side"], v["top"]
    M, G = 170, 150                         # margin, gap between views
    fx, ty = M, M
    fy = ty + ti.height + G
    sx = fx + fi.width + G + 40
    sy = fy + fp["l"][1] - sp["table_f"][1]                 # same table line
    tx = fx + fp["l"][0] - tp["l"][0]                       # same left edge
    W = sx + si.width + M + 60; H = max(fy + fi.height, sy + si.height) + M + 60
    im = Image.new("RGB", (int(W), int(H)), "white")
    im.paste(fi, (fx, fy)); im.paste(si, (int(sx), int(sy))); im.paste(ti, (int(tx), ty))
    P = lambda pts, k, ox, oy: (pts[k][0] + ox, pts[k][1] + oy)
    F = lambda k: P(fp, k, fx, fy); S = lambda k: P(sp, k, sx, sy); T = lambda k: P(tp, k, tx, ty)
    mm = lambda x: f"{x:.1f}".rstrip("0").rstrip(".")
    W0 = 2 * m["x1"]
    dim(im, F("l"), F("r"), "h", F("l")[1] + 70, mm(W0), side=-1)
    # side: depth, heights from the table, tilt, room for records
    dim(im, S("table_f"), S("table_b"), "h", S("table_f")[1] + 70, mm(m["depth"]), side=-1)
    xr = S("table_b")[0]
    dim(im, S("table_b"), S("shelf"), "v", xr + 60, mm(m["H"] - m["table"]), side=-1)
    dim(im, S("table_b"), (xr, S("cap")[1]), "v", xr + 140, mm(m["cap_top"] - m["table"]), side=-1)
    d = ImageDraw.Draw(im)
    d.line([S("cap"), (xr + 10, S("cap")[1])], fill=INK, width=2)
    dim(im, S("table_f"), S("ledge_top"), "v", S("table_f")[0] - 60, mm(m["ledge"][1][2] - m["table"]))
    yl = S("ledge_back")[1] - 170
    dim(im, S("ledge_back"), S("acr_front"), "h", yl, mm(m["acr_b"][0][1] - m["ledge"][1][1]))
    d.text(((S("ledge_back")[0] + S("acr_front")[0]) / 2, yl - 44), "room for the record", font=font(24, False), fill=INK, anchor="mb")
    # tilt angle at the front edge
    c = S("front"); r = 150
    up = (S("tilt_up")[0] - c[0], S("tilt_up")[1] - c[1]); fa = (S("tilt_face")[0] - c[0], S("tilt_face")[1] - c[1])
    a0, a1 = math.degrees(math.atan2(up[1], up[0])), math.degrees(math.atan2(fa[1], fa[0]))
    d.line([c, (c[0] + up[0] / math.hypot(*up) * (r + 30), c[1] + up[1] / math.hypot(*up) * (r + 30))], fill=INK, width=2)
    d.arc([c[0] - r, c[1] - r, c[0] + r, c[1] + r], min(a0, a1), max(a0, a1), fill=INK, width=2)
    d.text((c[0] - 14, c[1] - r + 10), f"{m['tilt']:.0f}°", font=font(30, False), fill=INK, anchor="rm")
    # top view: width of the ledge, depth
    dim(im, T("ledge_l"), T("ledge_r"), "h", T("ledge_l")[1] - 70, mm(2 * m["ledge"][1][0]))
    dim(im, T("l"), T("lb"), "v", T("l")[0] - 60, mm(m["depth"]))
    # labels and notes
    for txt, (x, y) in (("Front", (fx, fy - 40)), ("Right side", (sx, sy - 40)), ("Top", (tx, ty - 40))):
        d.text((x, y), txt, font=font(34), fill=INK)
    wn = m["win"]
    note(d, (sx - 40, ty + 20), ["All dimensions in mm, feet included.",
         f"Display window {mm(wn[0])} × {mm(wn[1])}.", "Records and covers may overhang",
         "to the left, right and top."])
    im.convert("L").quantize(16).save(os.path.join(out_dir, "dimensions.png"), optimize=True)

    # acrylic panel: cut drawing at the same scale
    aw, ah, at = m["acr"]; k = PPM; y0_pad = M + 40
    im = Image.new("RGB", (int(aw * k + 2 * M + 220), int(ah * k + y0_pad + 170)), "white"); d = ImageDraw.Draw(im)
    x0, y0 = M + 20, M + 40
    d.rectangle([x0, y0, x0 + aw * k, y0 + ah * k], outline=INK, width=4, fill=(238, 243, 247))
    sx0 = x0 + aw * k + 90
    d.rectangle([sx0, y0, sx0 + at * k, y0 + ah * k], outline=INK, width=4, fill=(238, 243, 247))
    slot = (m["H"] - m["acr_b"][0][2]) * k
    for xx in range(int(x0), int(x0 + aw * k), 18):
        d.line([(xx, y0 + ah * k - slot), (xx + 9, y0 + ah * k - slot)], fill=INK, width=2)
    d.text((x0 + aw * k / 2, y0 + ah * k - slot / 2), f"sits in the slot ({mm(slot / k)} deep)", font=font(26, False), fill=INK, anchor="mm")
    dim(im, (x0, y0), (x0 + aw * k, y0), "h", y0 - 50, mm(aw))
    dim(im, (x0, y0), (x0, y0 + ah * k), "v", x0 - 50, mm(ah))
    dim(im, (sx0, y0 + ah * k), (sx0 + at * k, y0 + ah * k), "h", y0 + ah * k + 50, "", side=-1)
    d.text((sx0 + at * k + 16, y0 + ah * k + 50), mm(at), font=font(30, False), fill=INK, anchor="lm")
    d.text((x0, 30), "Acrylic panel", font=font(34), fill=INK)
    note(d, (x0, y0 + ah * k + 40), ["Clear acrylic (PMMA), cut to size with square corners.",
         "Many DIY stores and online shops cut it for you."], size=26)
    im.convert("L").quantize(16).save(os.path.join(out_dir, "acrylic.png"), optimize=True)

if __name__ == "__main__":
    {"spec": spec, "sheet": sheet}[sys.argv[1]](*sys.argv[2:])
