"""Inner parts as simple bodies (world coordinates, 15°), used by check.py and the preview."""
import sys, json, base64
import numpy as np, trimesh
import cadquery as cq
sys.argv = ["x"]
import stand as S

TILT = 15.0
g = S.tilt_geom(TILT)
tf = lambda s: S.tilt_front(s, g)
box, cyl_x, cyl_z = S.box, S.cyl_x, S.cyl_z

items = []   # (group, color, solid)
def add(grp, color, solid):
    items.append((grp, color, solid))

# --- in the base ---
pt = S.DISP_Z + S.POCKET_H / 2
d_top = pt - 0.2
add("s", 0x1b1b1d, tf(box(S.DISP_X - S.DISP_W / 2, S.DISP_X + S.DISP_W / 2, 2.3, S.BEZEL_T + S.DISP_T, d_top - S.DISP_H, d_top)))
if S.DISP_ROT180:
    d_bot = d_top - S.DISP_H
    add("s", 0xd08a2a, tf(box(S.DISP_X - S.DISP_W / 2 + 0.5, S.DISP_X - S.DISP_W / 2 + 29.8, 7.0, 8.5, d_bot + 16, d_bot + 53)))   # flex board, bottom left
else:
    add("s", 0xd08a2a, tf(box(S.DISP_X + S.DISP_W / 2 - 29.8, S.DISP_X + S.DISP_W / 2 - 0.5, 7.0, 8.5, pt - 53, pt - 16)))       # flex board
# Dot buttons + KY-004: power on the right, mic on the left (mirrored)
xo, xi = S.W / 2, S.CH_W / 2
yc, z = g["btn_y"], S.BTN_Z
xpt = xi + 0.15 - S.KY_TACT_H
z_top = z + S.KY_BTN_FROM_END
for sx in (1, -1):
    parts = [(0xf2f2f2, cyl_x(S.DOT_D / 2, yc, z, xo - 5.6, xo - 0.3)),
             (0xf2f2f2, cyl_x(S.DOT_FLANGE_D / 2, yc, z, xi, xi + S.DOT_FLANGE_T)),
             (0x1d4fa8, box(xpt - S.KY_T, xpt, yc - S.KY_W / 2, yc + S.KY_W / 2, z_top - S.KY_L, z_top)),
             (0x111111, box(xpt, xi + 0.1, yc - 3, yc + 3, z - 3, z + 3))]
    for c, p_ in parts:
        add("s", c, p_ if sx > 0 else p_.mirror("YZ"))
# USB-C panel socket
dd = g["d"]
yf = dd - S.USB_WALL
add("s", 0x8a8f96, box(-S.USBF_W / 2, S.USBF_W / 2, yf - S.USBF_T, yf, S.USB_Z - S.USBF_H / 2, S.USB_Z + S.USBF_H / 2))
add("s", 0x2b2b2b, box(-10.5, 10.5, yf - S.USBF_T - 7, yf - S.USBF_T, S.USB_Z - 5.25, S.USB_Z + 5.25))


def mic_parts(kind):
    """Microphone at the back wall: USB sound card or INMP441 board (its jumper sockets are an assumption)."""
    bi = g["back_in"]
    if kind == "usb":
        y, z = bi - S.SC_GAP, S.SC_Z; x0 = S.SC_X_END; a, b = x0 + S.SC_TAB_L, x0 + S.SC_TAB_L + S.SC_L; w = S.SC_W / 2
        mic = lambda zc: box(S.MIC_X - 1.4, S.MIC_X + 1.4, y, y + 1.0, zc - 1.7, zc + 1.7)
        return {"sound card": (0x1d4fa8, box(a, b, y - S.SC_PCB, y, z - w, z + w).union(box(x0, a, y - S.SC_PCB, y, z - 6.25, z + 6.25))),
                "microphones": (0xc8c8c8, mic(S.MIC_Z[0]).union(mic(S.MIC_Z[1]))),
                "sound card plug": (0xb8bcc2, box(b - 2, b + 12.9, y - 0.6, y + 3.9, z - 6.05, z + 6.05)),
                "OTG cable": (0x151515, box(b + 10, x0 + S.SC_RUN, y - 4.1, y + 6.9, z - 8.5, z + 8.5))}
    y, x, z = bi - S.I2S_PAD, S.MIC_X, S.MIC_Z[0]
    pins = lambda s: box(x - 3.9, x + 3.9, y - S.I2S_PCB - 17, y - S.I2S_PCB, z + s * S.I2S_ROW - 1.3, z + s * S.I2S_ROW + 1.3)
    return {"I2S microphone": (0x5b3fa0, S.cyl_y(S.I2S_D / 2, x, z, y - S.I2S_PCB, y)), "jumper sockets": (0x151515, pins(-1).union(pins(1)))}


for c, s_ in mic_parts("usb").values():
    add("s", c, s_)

# --- on the carrier (front coordinates, see stand.py) ---
CAR_BACK = S.BEZEL_T + S.POCKET_T + S.CAR_GAP + S.CAR_T
PCB, METAL, PLUG = 0x1f7a3a, 0xb8bcc2, 0x2a2a2a


def pi_parts(kind):
    """Raspberry Pi seen from behind: connectors down, SD card at the right wall. Local coordinates: along the
    board from the SD side, up from the connector edge, away from the carrier (0 = underside of the board).
    Full size: official drawing RPI-3B-V1_2; plugs are assumptions (angled on full-size boards)."""
    yb = CAR_BACK + (S.PI_ZERO_POST if kind == "zero" else S.PI_POST)
    x0, z0 = (S.PI_ZERO_X_SD, S.PI_ZERO_Z) if kind == "zero" else (S.PI_X_SD, S.PI_Z)
    f = lambda a, b, c, d, e, h: tf(box(x0 - b, x0 - a, yb + e, yb + h, z0 + c, z0 + d))
    if kind == "zero":
        return {"board": (PCB, f(0, 65, 0, 30, 0, 1.4)), "header": (PLUG, f(7, 58, 24, 29, 1.4, 9.9)),
                "SD card": (METAL, f(-2.5, 0, 11, 23, 1.4, 3)), "sockets": (METAL, f(8, 58, -1, 6, 1.4, 4.8)),
                "solder side": (PLUG, f(7, 58, 24, 29, -2, 0)),
                "HDMI adapter": (PLUG, f(2.4, 22.4, -27, -1, 2.4, 6.5)),
                "plugs": (PLUG, f(36.1, 46.7, -35, -1, -1, 6.8).union(f(48.7, 59.3, -35, -1, -1, 6.8))), "jumper wires": (PLUG, f(7, 30, 24, 29, 9.9, 20))}
    # USB/Ethernet: the 3B has Ethernet at the bottom, the 4B at the top; both are covered by one block
    return {"board": (PCB, f(0, 85, 0, 56, 0, 1.6)), "header": (PLUG, f(7, 58, 50, 55, 1.6, 10.1)),
            "SD card + socket": (METAL, f(-2.5, 15, 21, 35, -1.8, 0)), "sockets": (METAL, f(6, 57, -2.5, 12, 1.6, 8.1)),
            "solder side": (PLUG, f(15.5, 56.5, 1, 55, -2.3, 0).union(f(66, 84, 1, 55, -2.3, 0))),
            "USB/Ethernet": (METAL, f(65.5, 87.3, 2, 54.5, 1.6, 17.6)),
            "plugs": (PLUG, f(4, 42, -16, -2.5, -1.5, 9)), "USB plug": (PLUG, f(87.3, 103, 39, 54, 1.6, 17)),
            "jumper wires": (PLUG, f(7, 30, 50, 55, 10.1, 20))}


def driver_parts():
    """Display driver board as built: components away from the carrier, ribbon cable socket left, HDMI/USB-C right.
    Local coordinates: from the ribbon cable side, up from the open bottom, away from the carrier (0 = underside).
    Positions of the sockets and the length of the USB-C plug are taken from photos (about ± 1 mm)."""
    yb = CAR_BACK + S.DRV_POST
    f = lambda a, b, c, d, e, h: tf(box(S.DRV_X - S.DRV_W / 2 + a, S.DRV_X - S.DRV_W / 2 + b, yb + e, yb + h,
                                        S.DRV_Z - S.DRV_D / 2 + c, S.DRV_Z - S.DRV_D / 2 + d))
    r = {"driver board": (PCB, f(0, 55, 0, 45.1, 0, 1.6)), "ribbon cable socket": (PLUG, f(0, 5.5, 14.6, 39.3, 1.6, 4.1)),
         "driver sockets": (METAL, f(47.5, 55.6, 8, 17, 1.6, 4.8).union(f(47.5, 55.6, 28.2, 39.6, 1.6, 5.0))),
         "driver chip": (PLUG, f(25.5, 35, 27.5, 37, 1.6, 2.8))}
    r["HDMI adapter"] = (PLUG, f(55.6, 82, 24.4, 43.4, 1.1, 6.1))
    r["USB-C plug"] = (PLUG, f(55.6, 86, 7.2, 17.8, -1.4, 8.1))
    return r


def fan_parts():
    y, w = S.fan_y(g), S.FAN_W / 2
    return {"fan": (0xa9735a, box(S.FAN_X - w, S.FAN_X + w, y - w, y + w, S.FAN_Z, S.FAN_Z + S.FAN_T))}


for group in (pi_parts("3b"), driver_parts(), fan_parts()):
    for c, s_ in group.values():
        add("p", c, s_)
