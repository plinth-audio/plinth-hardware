"""Parts overview from the thumbnails. python3 overview.py RENDER_DIR OUT.png [cube]"""
import os, sys
from font import font
from PIL import Image, ImageDraw, ImageFont, ImageOps
R, OUT = sys.argv[1:3]
INK = (20, 20, 20)
printed = [("base", "1× base"), ("plate", "1× bottom plate"), ("carrier", "1× carrier"), ("holder", "1× mic holder"), ("ledge", "1× ledge"),
           ("pin", "3× pin"), ("dot", "2× button dot"), ("foot", "4× foot"), ("cap", "1× edge cap")]
bought = [("display", "1× display"), ("driver", "1× driver board"), ("pi", "1× Pi Zero 2 W"), ("sound", "1× sound card"), ("mic_i2s", "or 1× INMP441"),
          ("ky", "2× KY-004"), ("usb", "1× USB-C socket"), ("acrylic", "1× acrylic 5 mm"),
          ("m25", "12× M2.5"), ("m3", "4× M3")]
cell, cols = 330, 5
if sys.argv[3:] == ["cube"]:
    printed, bought = [("base", "1× base"), ("hood", "1× hood")], [("board", "1× ESP32-S3-Matrix"), ("cable", "1× USB-C cable")]
    cols = 2
f, fh = font(28), font(44)
rows = lambda n: (n + cols - 1) // cols
H = 120 + rows(len(printed)) * (cell + 50) + 120 + rows(len(bought)) * (cell + 50)
im = Image.new("RGB", (cols * cell + 60, H), "white"); d = ImageDraw.Draw(im)
y = 40
for title, items in (("Printed parts", printed), ("Parts to buy", bought)):
    d.text((30, y), title, font=fh, fill=INK); y += 80
    for i, (t, label) in enumerate(items):
        x0, y0 = 30 + (i % cols) * cell, y + (i // cols) * (cell + 50)
        th = Image.open(os.path.join(R, "thumb_" + t + ".png")).convert("RGB")
        bb = ImageOps.invert(th.convert("L")).getbbox(); th = th.crop(bb); th.thumbnail((cell - 60, cell - 60))
        im.paste(th, (x0 + (cell - th.width) // 2, y0 + (cell - 20 - th.height) // 2))
        d.text((x0 + cell / 2, y0 + cell), label, font=f, fill=INK, anchor="mm")
    y += rows(len(items)) * (cell + 50) + 40
im.convert("L").quantize(16).save(OUT, optimize=True)
