"""Fonts for the drawings: $PLINTH_FONT / $PLINTH_FONT_REGULAR, else a few common system fonts, else Pillow's own."""
import glob, os
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BOLD = [os.environ.get("PLINTH_FONT", "")] + sorted(glob.glob(os.path.join(
    HERE, "../../plinth/.venv/lib/python3*/site-packages/pygame/freesansbold.ttf"))) + [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
REGULAR = [os.environ.get("PLINTH_FONT_REGULAR", ""), "/System/Library/Fonts/Helvetica.ttc",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]

def font(size, bold=True):
    for p in (BOLD if bold else REGULAR):
        if p and os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)
