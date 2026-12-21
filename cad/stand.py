"""Plinth – housing for 3D printing (designed for a Bambu Lab X1C, any printer with a 256 mm bed works).

The top is flat; the rounded stop at the front is a separate ledge held by pins, so the base is printed
upside down on its top (chamber open towards the top, hardly any supports inside). The back is hollow
(room for cables, heat, less material); the bottom plate reaches under the back wall, push-in feet below.
Two dot buttons on the sides: power on the right, microphone on/off on the left.

Coordinates: X = width (centered), Y = depth (front at y=0, back at y=D), Z = height.
All dimensions in mm. Change the values below and run the script again (or ./build.sh).
"""
import math
import cadquery as cq

# ---------- Parameters ----------
TILT = 15.0                       # tilt of the front in degrees (0 = vertical)
W, D, H = 250.0, 87.0, 90.0       # base: width, depth, height of the top
R_OUT = 3.0                       # radius of the vertical outer edges
EDGE_CHAMFER = 1.2                # 45° chamfer around the top (lies on the bed when printing: a round would not work)

# Ledge (stop at the front of the top, pushed in): pins sit in holes in the base and the ledge.
# Round bar Ø 9, center 3 mm above the top: stands on a 6.7 mm wide flat (overhang below it 42°, prints
# without supports), 7.5 mm high.
LEDGE_L, LEDGE_R, LEDGE_ZC = 160.0, 4.5, 3.0         # length, radius, center above the top
LEDGE_H = LEDGE_ZC + LEDGE_R
LEDGE_END_R = 3.0                                   # rounded ends
LEDGE_PINS = (-60.0, 0.0, 60.0)
PIN_D, PIN_HOLE = 3.0, 3.3        # pin / hole (small printed holes come out ~0.25 mm smaller → press fit)
PIN_IN_BODY, PIN_IN_LEDGE = 5.0, 4.5

# Hollow spaces at the back
BACK_WALL = 4.0                   # back wall (the USB-C flange sits directly against its inside)
SLOT_WALL = 4.0                   # wall behind the acrylic slot
TOP_SKIN = 3.0                    # top above the hollow behind the slot
SLOT_FLOOR = 4.0                  # floor under the acrylic slot
RIB_X = (-90.0, -30.0, 30.0, 90.0)  # ribs between slot wall and back wall
BACK_RIB_T = 2.4
PLATE_OVERLAP = 1.5               # the bottom plate reaches this far under the back wall

# Feet (pushed into the bottom plate, TPU works best)
FOOT_D, FOOT_H = 14.0, 6.0        # diameter, clearance under the stand
FOOT_PEG_D, FOOT_PEG_L, FOOT_HOLE = 4.0, 4.5, 4.3
FOOT_X = 106.0                    # foot center across (feet as far out as possible: tipping edge = foot edge)
FOOT_EDGE = 1.0                   # foot edge to the front/back edge of the base

# Display Elecrow DIS88240P = HannStar HSD088IPW1. Measured: module ~232 x 64.4; black border
# as installed, seen from the front (flex cable left): left 6.8 / right 2.1 / top 3.0 / bottom 3.4. Given here in the
# unrotated position (connector right), DISP_ROT180 rotates it. Active area per datasheet 221.9 x 57.7.
# Flex board at the back: reaches 29.8 mm in from the connector end, 25.3 mm high. Thickness 5.0 (measured).
DISP_W, DISP_H, DISP_T = 232.0, 64.4, 5.0
DISP_BL, DISP_BR, DISP_BT, DISP_BB = 2.1, 6.8, 3.4, 3.0
DISP_AW, DISP_AH = 221.9, 57.7    # active area (datasheet)
DISP_Z = 48.0                     # center of the display (front coordinates)
WIN_W = DISP_AW - 0.6             # active area minus 0.3 per side
WIN_H = DISP_AH - 0.6
DISP_ROT180 = True                # display installed rotated by 180° (connector bottom left), the software rotates the image
_sg = -1 if DISP_ROT180 else 1
# The active area is not centered on the module. So that the window sits centered in the front (same border
# left/right), the whole display (pocket, clamps) is shifted by DISP_X.
DISP_X = -_sg * (DISP_BL - DISP_BR) / 2            # = -2.35: display to the left (seen from the front)
WIN_X = DISP_X + _sg * (DISP_BL - DISP_BR) / 2     # = 0: window centered
WIN_Z = DISP_Z + _sg * (DISP_BB - DISP_BT) / 2
CLAMP_L, CLAMP_SCREW_X = 200.0, (-70.0, 0.0, 70.0) # display clamps at the top and bottom
CLAMP_LIP = 2.3                                    # how far the lip reaches behind the display edge
CLAMP_FLANGE = 9.0                                 # flange on the chamber wall (height)
# Break-off ribs (print part only): printed upside down, the step under the display is a free 233 × 7 mm
# ceiling and the window edge a 221 mm long bridge. Slicer supports grew out through the window (strings on the
# frame), a blocker in front did not help. Ribs inside the pocket, break them out after printing.
RIB_N, RIB_SPAN, RIB_T, RIB_NECK = 8, 210.0, 1.2, 0.5
BEZEL_T = 2.0                     # wall thickness in front of the display
WIN_CHAMFER = 1.0
POCKET_W, POCKET_H, POCKET_T = DISP_W + 0.8, DISP_H + 0.6, 7.0   # pocket (display 5 mm, open to the chamber behind);
# clearance 0.8/0.6: with 0.4 the display did not fit the print (prints come out tighter, module rather 232)

# Electronics chamber (open at the bottom, closed by the bottom plate)
CH_W, CH_Y1, CH_TOP = 236.0, 58.0, 82.0
PLATE_T = 5.0                     # thick enough for countersunk M3 cylinder heads
PLATE_W, PLATE_Y0 = 242.0, 6.0   # cut-out for the bottom plate (at the back up to under the back wall, see tilt_geom)
PILLAR_R, PILLAR_HOLE = 4.5, 2.5                  # screw bosses for M3 self-tapping screws

# Acrylic back rest
ACR_T, ACR_CLEAR = 5.0, 0.4       # sheet thickness + clearance
ACR_Y = 63.8                      # front edge of the slot
SLOT_DEPTH = 40.0                 # how deep the sheet sits in the base
ACR_TOP = 240.0                   # top edge of the sheet above the table

# Cable and microphone
USB_Z = 16.0                              # center of the USB-C socket above the table
MIC_D, MIC_Z = 2.5, 40.0                  # microphone hole left (unused)
# Waveshare USB TO AUDIO as a bare board (case removed, speaker jack clipped off),
# lies horizontally under the ceiling in front of the acrylic (under the leaning cover), microphones face up
SC_L, SC_W, SC_PCB = 41.3, 20.1, 1.6       # board without tab and plug
SC_TAB_L, SC_TAB_W = 10.0, 14.5            # narrow tab (former speaker jack)
SC_RUN = 93.0                              # end of the tab to the bend of the OTG cable
# Pi with its connectors facing back, plug side about 29 mm in front of the back wall. At x = 76 the SD card
# (right, sticks out ~2.5 mm) hit the front screw boss, so the Pi moved to x = 72.
ZERO_X, ZERO_Y = 72.0, 31.4
ZERO_X_SC = 76.0              # Pi position the sound card bay is calculated from (kept so the base stays unchanged)
PI_OTG_FROM_RIGHT = 41.4                   # USB data socket of the Pi Zero: center 41.4 mm from the SD card end
# The SD card is on the right (components up, sockets at the back) → socket at x ≈ 63. The sound card
# sits so that its OTG cable bends down right above it.
SC_X_END = ZERO_X_SC + 32.5 - PI_OTG_FROM_RIGHT - SC_RUN    # end of the tab (left), ≈ −26
SC_TOP_SKIN = 2.5                          # ceiling thickness above the board bay
SC_PCB_TOP = 80.0                          # top (component side) of the board
SC_ADAPTER_H, SC_ADAPTER_W = 12.0, 19.0    # USB-A socket of the OTG cable (height, width)
SC_BAY_EXTRA = 12.0                        # the bay above the cable reaches this far past the bend
CABLE_R = 3.0                              # radius of edges that cables run over (Pi + sound card bays)
MIC_FROM_END, MIC_FROM_EDGE = 6.2, 2.7     # MEMS microphones: distance from the board end / from the long edge
MIC_HOLE = 2.0                             # hole on the outside
BTN_Z = 40.0                              # height of the power dot (right) and mic dot (left)
TOL = 0.2                                 # clearance for fits

# USB-C panel socket (measured): flange 25.4 x 10.5 x 5.3, socket sticks out 1.6, holes 4 mm from the edge
USBF_W, USBF_H, USBF_T, USB_PROTR = 25.4, 10.5, 5.3, 1.6
USB_HOLE_X = USBF_W / 2 - 4.0
USB_WALL = BACK_WALL                      # wall in front of the flange (the 7.75 mm screws must not poke through)
USB_SCREW_PILOT = 2.2                     # pilot hole for the supplied screws (about 2.3 mm)
USB_PLUG_W, USB_PLUG_H = 13.5, 7.5        # recess on the outside for the plug body

# Button module KY-004 (measured): board 18.4 x 14.65 x 1.25, button 6x6, center 8.35 mm from the end without pin header
KY_L, KY_W, KY_T = 18.4, 14.65, 1.25
KY_BTN_FROM_END = 8.35
JUMPER_POCKET = 2.5                         # depth of the pocket for the jumper sockets in the side wall
KY_TACT_H = 4.5                            # board top to button tip (not measured yet)
# Hole 8.4 / counterbore 11.4. A dot with a 8.0 head was too tight; test print: 7.8 fits
# (flange 10.8). Hole and dot are separate values so that a smaller dot does not shrink the hole.
DOT_HOLE_D, DOT_FLANGE_HOLE_D = 8.4, 11.4
DOT_D, DOT_FLANGE_D, DOT_FLANGE_T = 7.8, 10.8, 1.2
DOT_TEST_D = (7.9, 7.8, 7.7, 7.6)          # head sizes for a fit test (make_dot(marks=…) marks them)
DOT_PLUNGER_D = 2.6                        # plunger on the back of the flange (button cap is about Ø 3.5)
DOT_TEST_PLUNGER = (0.5, 1.0, 1.5, 2.0)    # fit test: gap to the button (button height not measured), head 7.7

# Pi Zero (WH / 2 W): hole spacing 58 x 23, M2.5
DRV_X, DRV_Y = -45.0, 48.0         # center of the display driver board on the bottom plate
DRV_W, DRV_D = 55.0, 45.1          # board (x across, y depth)
DRV_HOLE_DX, DRV_HOLE_DY = DRV_W - 6, DRV_D - 6   # holes 3 mm from the edge: 49 x 39.1
ZERO_SCREW_PILOT = 1.9            # pilot hole for M2 screws (self-tapping in PLA)
DRV_SCREW_PILOT = 2.2             # pilot hole for the M2.5 screws of the display driver board
STANDOFF_H = 6.0


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl_x(r, y, z, x0, x1):
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(r).extrude(x1 - x0)


def cyl_z(r, x, y, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(z1 - z0)


def tilt_geom(tilt):
    """Derived dimensions for a front tilt of `tilt` degrees (0 = vertical)."""
    t = math.radians(tilt)
    ta, co = math.tan(t), math.cos(t)
    g = dict(tilt=tilt, ta=ta, co=co)
    g["sh"] = (H - 3) * ta                       # how far the stop and everything behind it moves back
    g["d"] = D + g["sh"]
    g["acr_y"] = ACR_Y + g["sh"]
    g["ch_y1"] = CH_Y1 + g["sh"]
    g["back_in"] = g["d"] - BACK_WALL                          # inside of the back wall
    g["plate_y1"] = g["back_in"] + PLATE_OVERLAP
    g["slot_back"] = g["acr_y"] + ACR_T + ACR_CLEAR             # back edge of the acrylic slot
    g["low_top"] = H - SLOT_DEPTH - SLOT_FLOOR                  # ceiling of the hollow under the slot
    g["zero_y"] = ZERO_Y + g["sh"] / 2
    front_top = CH_TOP * ta + (BEZEL_T + POCKET_T) / co          # chamber front wall, top
    g["pillar_y"] = (max(BEZEL_T + POCKET_T, front_top) + PILLAR_R + 1, g["back_in"] - PILLAR_R + 1)
    front40 = BTN_Z * ta + (BEZEL_T + POCKET_T) / co
    g["btn_y"] = (front40 + g["ch_y1"]) / 2 + 3
    g["ledge_y"] = H * ta + EDGE_CHAMFER + 0.3 + LEDGE_R                    # center of the ledge
    return g


def front_space(g, offset=0.0):
    """Everything in front of the (tilted) front plane, moved back in parallel by `offset` mm."""
    s = box(-300, 300, -400, 0, -400, 400).rotate((0, 0, 0), (1, 0, 0), -g["tilt"])
    return s.translate((0, offset / g["co"], 0))


def tilt_front(solid, g):
    """Turn a part built in vertical front coordinates onto the tilted front."""
    return solid.rotate((0, 0, 0), (1, 0, 0), -g["tilt"])


def make_body(tilt=0.0):
    g = tilt_geom(tilt)
    d, sh = g["d"], g["sh"]
    # Main body: side profile (wedge) extruded across the width. The top is completely flat (printed upside down on it).
    prof = [(0, 0), (d, 0), (d, H), (H * g["ta"], H)]
    b = cq.Workplane("YZ").workplane(offset=-W / 2).polyline(prof).close().extrude(W)
    b = b.edges("not |X").edges(cq.selectors.BoxSelector((-W, -1, -1), (W, d + 1, H - 0.5))).fillet(R_OUT)
    b = b.faces(">Z").edges().chamfer(EDGE_CHAMFER)                      # chamfer around the top
    # holes for the ledge pins
    for x in LEDGE_PINS:
        b = b.cut(cyl_z(PIN_HOLE / 2, x, g["ledge_y"], H - PIN_IN_BODY - 0.5, H + 1))
    # display window with chamfer + display pocket (built in front coordinates, then tilted)
    wz0, wz1 = WIN_Z - WIN_H / 2, WIN_Z + WIN_H / 2
    win = box(WIN_X - WIN_W / 2, WIN_X + WIN_W / 2, -1, BEZEL_T + 0.1, wz0, wz1)
    chamfer = cq.Workplane("XZ").workplane(offset=-WIN_CHAMFER).center(WIN_X, WIN_Z).rect(WIN_W, WIN_H).extrude(WIN_CHAMFER + 1.5, taper=-45)
    pb, pt = DISP_Z - POCKET_H / 2, DISP_Z + POCKET_H / 2
    pocket = box(DISP_X - POCKET_W / 2, DISP_X + POCKET_W / 2, BEZEL_T, BEZEL_T + POCKET_T, pb, pt)
    for c in (win, chamfer, pocket):
        b = b.cut(tilt_front(c, g))
    # pilot holes for the display clamps top and bottom (M2.5 self-tapping)
    for zs in clamp_screw_z():
        for x in CLAMP_SCREW_X:
            b = b.cut(tilt_front(cq.Workplane("XZ").workplane(offset=-(BEZEL_T + POCKET_T + 0.5)).center(DISP_X + x, zs).circle(1.1).extrude(6.5), g))
    # chamber (front wall parallel to the front) + cut-out for the bottom plate
    ch_y0 = BEZEL_T + POCKET_T
    chamber = box(-CH_W / 2, CH_W / 2, 0, g["ch_y1"], -1, CH_TOP).cut(front_space(g, ch_y0))
    b = b.cut(chamber)
    # hollow at the back: under the acrylic slot up to the back wall (cables, plugs at the Pi, heat) …
    lt = g["low_top"]
    b = b.cut(box(-CH_W / 2, CH_W / 2, g["ch_y1"] - 1, g["back_in"], -1, lt))
    # … and behind the slot up to under the top, with ribs to the back wall (they hold the slot wall)
    ys0 = g["slot_back"] + SLOT_WALL
    xs = [-CH_W / 2] + [v for x in RIB_X for v in (x - BACK_RIB_T / 2, x + BACK_RIB_T / 2)] + [CH_W / 2]
    for x0, x1 in zip(xs[0::2], xs[1::2]):
        b = b.cut(box(x0, x1, ys0, g["back_in"], lt - 1, H - TOP_SKIN))
    b = b.cut(box(-PLATE_W / 2, PLATE_W / 2, PLATE_Y0, g["plate_y1"], -1, PLATE_T))
    # round the edge under which the cables run from the chamber to the back
    b = round_edges(b, (-CH_W / 2 + 1, g["ch_y1"] - 0.5, lt - 0.5), (CH_W / 2 - 1, g["ch_y1"] + 0.5, lt + 0.5), CABLE_R)
    for c in (win, chamfer, pocket):
        b = b.cut(tilt_front(c, g))
    # screw bosses in the corners (at the back up to under the top: they also act as supports)
    px = CH_W / 2 - PILLAR_R + 1
    for sx in (-1, 1):
        for y, top in zip(g["pillar_y"], (CH_TOP + 0.5, H - TOP_SKIN + 0.5)):
            b = b.union(cyl_z(PILLAR_R, sx * px, y, PLATE_T, top))
            b = b.cut(cyl_z(PILLAR_HOLE / 2, sx * px, y, PLATE_T - 0.1, PLATE_T + 14))
    # acrylic slot (all the way across)
    ay = g["acr_y"]
    b = b.cut(box(-W / 2 - 1, W / 2 + 1, ay, ay + ACR_T + ACR_CLEAR, H - SLOT_DEPTH, H + 1))
    b = usb_mount(b, g)
    b = power_dot_mount(b, g, side=1)       # right: power
    b = power_dot_mount(b, g, side=-1)      # left: mic on/off
    b = soundcard_mount(b, g)
    return b


def round_edges(b, p0, p1, r):
    """Round the body's edges whose center lies in the box p0..p1 with radius r."""
    sel = b.edges(cq.selectors.BoxSelector(p0, p1))
    n = sel.size()
    if n == 0:
        raise ValueError(f"no edges to round in {p0}..{p1}")
    return sel.fillet(r)


def soundcard_mount(b, g):
    """Bare sound card horizontally under the ceiling, component side up, right in front of the acrylic.
    Installing from below: lift the board up to the right of the rails and push it, tab first,
    to the left into both grooves up to the stop. Then plug in the OTG cable;
    the cable bends down to the right into the chamber."""
    y1 = g["ch_y1"] - 0.3                            # back edge of the board
    y0 = y1 - SC_W
    zt, zb = SC_PCB_TOP, SC_PCB_TOP - SC_PCB
    x0, x1 = SC_X_END, SC_X_END + SC_RUN + SC_BAY_EXTRA
    xm0, xm1 = x0 + SC_TAB_L, x0 + SC_TAB_L + SC_L
    ztop = H - SC_TOP_SKIN
    yc = (y0 + y1) / 2
    # bay in the ceiling above board, tab and cable socket (rounded inner corners)
    b = b.cut(box(x0 - 0.5, x1, y0 - 0.6, y1 + 0.6, CH_TOP - 1, ztop))
    deep = box(xm1, x1, y0 - 0.6, y1 + 0.6, zt + 1.4 - SC_ADAPTER_H / 2 - 0.5, ztop)
    b = b.cut(deep.edges(">X and (|Y or |Z)").edges(">Z or |Z").fillet(CABLE_R - 0.5))
    # round the edge at the right end over which the cable bends down into the chamber
    b = round_edges(b, (x1 - 0.5, y0 - 2, CH_TOP - 0.5), (x1 + 0.5, g["ch_y1"] - 0.05, CH_TOP + 0.5), CABLE_R)
    # rails with grooves along both long edges, stop for the shoulders on the left
    for ra, rb, ga, gb in ((y0 - 2.0, y0 + 0.6, y0 - TOL, y0 + 0.6), (y1 - 0.6, y1 + 2.0, y1 - 0.6, y1 + TOL)):
        rail = box(xm0 - 1.5, xm1, ra, rb, zb - 2.0, ztop + 0.5)
        rail = rail.cut(box(xm0 - TOL, xm1 + 1, ga, gb, zb - TOL, zt + TOL))
        b = b.union(rail)
    # microphone holes facing up, collar down to just above the microphones
    xmic = xm0 + MIC_FROM_END
    for ym in (y0 + MIC_FROM_EDGE, y1 - MIC_FROM_EDGE):
        b = b.union(cyl_z(3.2, xmic, ym, zt + 1.3, ztop + 0.5))
        b = b.cut(cyl_z(MIC_HOLE / 2, xmic, ym, ztop - 1, H + 1))
        b = b.cut(cyl_z(2.2, xmic, ym, zt, ztop - 0.8))
    return b


def usb_mount(b, g):
    """USB-C panel socket: the flange sits against the inside of the back wall, the screws go into the wall."""
    d, z = g["d"], USB_Z
    fw, fh = USBF_W + 2 * TOL, USBF_H + 2 * TOL
    y_flange = d - USB_WALL                                   # front of the flange
    # pocket from the chamber to the flange (as large as the flange so it can be pushed in from inside)
    b = b.cut(box(-fw / 2, fw / 2, g["ch_y1"] - 1, y_flange, z - fh / 2, z + fh / 2))
    # opening for the socket through the wall
    sock = cq.Workplane("XZ").workplane(offset=-(d + 1)).center(0, z).slot2D(9.6, 3.8).extrude(USB_WALL + 2)  # XZ normal is -Y: from outside to inside
    b = b.cut(sock)
    # recess on the outside for the plug body (sets the socket back a little)
    recess = cq.Workplane("XZ").workplane(offset=-(d + 1)).center(0, z).slot2D(USB_PLUG_W, USB_PLUG_H).extrude(1 + USB_WALL - USB_PROTR)
    b = b.cut(recess)
    # pilot holes for the screws
    for sx in (-1, 1):
        hole = cq.Workplane("XZ").workplane(offset=-(y_flange + 2.5)).center(sx * USB_HOLE_X, z).circle(USB_SCREW_PILOT / 2).extrude(2.6)
        b = b.cut(hole)
    return b


def power_dot_mount(b, g, side=1):
    """Dot button: hole with counterbore on the inside, rails for the KY-004 (pin header down).
    side=1 right (power), side=-1 left (mic on/off, mirrored)."""
    yc, z = g["btn_y"], BTN_Z
    xo, xi = W / 2, CH_W / 2
    cuts = cyl_x(DOT_HOLE_D / 2, yc, z, xi - 1, xo + 1)                                             # hole
    cuts = cuts.union(cyl_x(DOT_FLANGE_HOLE_D / 2, yc, z, xi - 1, xi + DOT_FLANGE_T + 0.2))  # counterbore for the flange
    # board: top faces the wall, button centered on the hole
    x_pcb_top = xi + 0.15 - KY_TACT_H                       # button tip touches the flange of the dot
    x_pcb_back = x_pcb_top - KY_T
    y0, y1 = yc - KY_W / 2, yc + KY_W / 2
    z_top = z + KY_BTN_FROM_END                              # end without pin header faces up
    z_bot = z_top - KY_L
    groove = KY_T + 0.3
    adds = None
    for sd, yr in ((-1, y0), (1, y1)):
        r0, r1 = (yr - 2.0 - TOL, yr + 1.0) if sd < 0 else (yr - 1.0, yr + 2.0 + TOL)
        rail = box(x_pcb_back - 1.6, xi + 0.5, r0, r1, z_bot + 4, z_top + 1.6)
        rail = rail.cut(box(x_pcb_back - 0.15, x_pcb_back - 0.15 + groove, yr - 0.15 if sd < 0 else yr - 1.1, yr + 1.1 if sd < 0 else yr + 0.15, z_bot, z_top + 0.15))
        rail = rail.cut(box(x_pcb_back - 0.15 + groove, xi + 1, yr - 0.15 if sd < 0 else yr - 1.1, yr + 1.1 if sd < 0 else yr + 0.15, z_bot, z_top + 0.15))
        adds = rail if adds is None else adds.union(rail)
    # pocket in the wall for the jumper sockets: the angled pin header is on the button side,
    # the sockets stick out about 1.3 mm further towards the wall than the button tip.
    # Lower end at 45°: printed upside down it would otherwise be a free-hanging ceiling.
    jp = cq.Workplane("XZ").polyline([(xi - 0.5, PLATE_T + 1), (xi + JUMPER_POCKET, PLATE_T + 1 + JUMPER_POCKET + 0.5),
                                      (xi + JUMPER_POCKET, z_bot + 3), (xi - 0.5, z_bot + 3)]).close()
    pocket = jp.extrude(-(y1 - y0 + 0.8)).translate((0, y0 - 0.4, 0))
    # stop at the top so the board does not slide further; above it a 45° wedge to the wall (printed upside down
    # the stop would otherwise hang 7 mm free on the wall – Bambu reported "unsupported overhangs")
    ax0, az0 = x_pcb_back - 1.6, z_top + 1.6
    adds = adds.union(box(ax0, xi + 0.5, y0 - 2.0 - TOL, y1 + 2.0 + TOL, z_top + 0.15, az0))
    wedge = cq.Workplane("XZ").polyline([(ax0, az0 - 0.01), (xi + 0.5, az0 - 0.01), (xi + 0.5, az0 + (xi + 0.5 - ax0))]).close()
    adds = adds.union(wedge.extrude(-(y1 - y0 + 4.0 + 2 * TOL)).translate((0, y0 - 2.0 - TOL, 0)))
    if side < 0:
        cuts, pocket, adds = (s.mirror("YZ") for s in (cuts, pocket, adds))
    return b.cut(cuts).cut(pocket).union(adds)


def print_ribs(g):
    """Break-off ribs in the display pocket (front coordinates, tilted). Thickness RIB_T, only RIB_NECK thin at
    every attachment point (step below, pocket top, frame in front), so that they break off cleanly."""
    pb, pt = DISP_Z - POCKET_H / 2, DISP_Z + POCKET_H / 2
    y0, y1 = BEZEL_T, BEZEL_T + POCKET_T - 0.2
    r = None
    for i in range(RIB_N):
        x = DISP_X - RIB_SPAN / 2 + i * RIB_SPAN / (RIB_N - 1)
        body = box(x - RIB_T / 2, x + RIB_T / 2, y0 + 0.6, y1, pb + 0.6, pt - 0.6)
        neck = box(x - RIB_NECK / 2, x + RIB_NECK / 2, y0 - 0.01, y1, pb - 0.01, pt + 0.01)
        rib = body.union(neck)
        r = rib if r is None else r.union(rib)
    return tilt_front(r, g)


def make_ledge():
    """Ledge: round bar (radius LEDGE_R, center LEDGE_ZC above the top), cut flat at the bottom, rounded
    ends, pin holes below. Center at x = 0, y = 0, bottom z = 0 (this is also its print orientation)."""
    r, zc = LEDGE_R, LEDGE_ZC
    rod = cyl_x(r, 0, zc, -LEDGE_L / 2, LEDGE_L / 2).intersect(box(-LEDGE_L / 2, LEDGE_L / 2, -r - 1, r + 1, 0, LEDGE_H + 1))
    try:
        rod = rod.edges("not |X").edges(">X or <X").fillet(LEDGE_END_R)
    except Exception:
        rod = rod.faces(">X or <X").edges().chamfer(1.0)
    for x in LEDGE_PINS:
        rod = rod.cut(cyl_z(PIN_HOLE / 2, x, 0, -1, PIN_IN_LEDGE))
    return rod


def make_pin():
    """Pin for the ledge (printed standing)."""
    L = PIN_IN_BODY + PIN_IN_LEDGE - 0.5
    return cyl_z(PIN_D / 2, 0, 0, 0, L).faces(">Z or <Z").chamfer(0.3)


def make_foot():
    """Foot with peg (disc down on the bed, peg up; TPU works best)."""
    f = cyl_z(FOOT_D / 2, 0, 0, 0, FOOT_H).faces("<Z").edges().fillet(1.0)
    f = f.union(cyl_z(FOOT_PEG_D / 2, 0, 0, FOOT_H - 0.01, FOOT_H + FOOT_PEG_L).faces(">Z").chamfer(0.4))
    return f


def foot_xy(tilt=TILT):
    g = tilt_geom(tilt)
    # The discs reach beyond the bottom plate under the edge of the base (bottoms in one plane):
    # tipping edge almost at the outer edge. The peg hole stays completely inside the plate.
    yf = max(4 + FOOT_D / 2, PLATE_Y0 + FOOT_HOLE / 2 + 2.5)
    yb = min(g["d"] - FOOT_EDGE - FOOT_D / 2, g["plate_y1"] - FOOT_HOLE / 2 - 2.5)
    return [(sx * FOOT_X, y) for sx in (-1, 1) for y in (yf, yb)]


def make_dot(d=None, plunger=0.0, marks=0, flange_d=None):
    """Dot button: head flush with the side wall, the flange holds it from inside. d: head diameter,
    plunger: plunger at the back (Ø DOT_PLUNGER_D) against a gap between flange and button tip (fit tests),
    marks: number of notches on the flange edge (to tell test variants apart), flange_d: flange diameter."""
    wall = (W - CH_W) / 2
    fr = (flange_d or DOT_FLANGE_D) / 2
    head = cyl_x((d or DOT_D) / 2, 0, 0, 0, wall - DOT_FLANGE_T - 0.2)
    flange = cyl_x(fr, 0, 0, -DOT_FLANGE_T, 0)
    dot = head.union(flange).faces(">X").edges().fillet(0.8)
    for i in range(marks):
        notch = box(-DOT_FLANGE_T - 0.1, 0.01, fr - 0.7, fr + 0.5, -0.5, 0.5)
        dot = dot.cut(notch.rotate((0, 0, 0), (1, 0, 0), 25 * i))
    if plunger > 0:
        dot = dot.union(cyl_x(DOT_PLUNGER_D / 2, 0, 0, -DOT_FLANGE_T - plunger, -DOT_FLANGE_T + 0.01))
    return dot


def clamp_screw_z():
    """Screw heights (front coordinates): bottom, top – centered in the flange."""
    pb, pt = DISP_Z - POCKET_H / 2, DISP_Z + POCKET_H / 2
    return (pb + CLAMP_LIP - CLAMP_FLANGE / 2, pt - CLAMP_LIP + CLAMP_FLANGE / 2)


def make_display_clamp(tilt=15.0, top=False):
    """Display clamp (bottom or top, same shape mirrored): the lip reaches behind the display edge, the flange is
    screwed to the chamber front wall. Lay the display straight into the pocket from behind, screw on both clamps.
    In front coordinates (laid flat for printing)."""
    pb = DISP_Z - POCKET_H / 2
    y9 = BEZEL_T + POCKET_T
    db = BEZEL_T + DISP_T + 0.3
    L = CLAMP_L
    zs = clamp_screw_z()[0]
    lip = box(-L / 2, L / 2, db, y9 + 0.3, pb + 0.2, pb + CLAMP_LIP)
    flange = box(-L / 2, L / 2, y9 + 0.3, y9 + 2.8, pb + CLAMP_LIP - CLAMP_FLANGE, pb + CLAMP_LIP)
    c = lip.union(flange).edges("|X and <Z").fillet(0.8)
    for x in CLAMP_SCREW_X:
        c = c.cut(cq.Workplane("XZ").workplane(offset=-(y9 + 5)).center(x, zs).circle(1.45).extrude(6))
    if top:
        c = c.mirror("XY", (0, 0, DISP_Z))
    return c.translate((DISP_X, 0, 0))     # sits centered on the (shifted) display


STANDOFF_PAD = 3.0 + 1.8          # radius of the solid area under a standoff


def standoff_xy(g):
    """Centers of all standoffs on the bottom plate (driver board and Pi)."""
    drv = [(DRV_X + dx, DRV_Y + dy) for dx in (-DRV_HOLE_DX / 2, DRV_HOLE_DX / 2) for dy in (-DRV_HOLE_DY / 2, DRV_HOLE_DY / 2)]
    pi = [(ZERO_X + dx, g["zero_y"] + dy) for dx in (-29, 29) for dy in (-11.5, 11.5)]
    return drv + pi


def make_plate(tilt=0.0):
    g = tilt_geom(tilt)
    c = 0.2
    p = box(-PLATE_W / 2 + c, PLATE_W / 2 - c, PLATE_Y0 + c, g["plate_y1"] - c, 0, PLATE_T)
    p = p.edges("|Z").fillet(2)
    px = CH_W / 2 - PILLAR_R + 1
    for sx in (-1, 1):
        for y in g["pillar_y"]:
            p = p.cut(cyl_z(1.7, sx * px, y, -1, PLATE_T + 1))                     # M3 clearance hole
            p = p.cut(cyl_z(3.2, sx * px, y, -1, 3.3))                             # counterbore for the cylinder head
    # vent slots: front left (under the sound card/display board) and at the back across the width (under the Pi and the hollow)
    ym = (PLATE_Y0 + 61.0) / 2
    near = lambda x, y0, y1: any(abs(sx - x) < 1.5 + STANDOFF_PAD and y0 - STANDOFF_PAD < sy < y1 + STANDOFF_PAD
                                 for sx, sy in standoff_xy(g))
    for i in range(7):
        x = -95 + i * 12
        if near(x, ym - 14, ym + 14):      # would lie under a standoff (standoffs broke off there): leave out
            continue
        p = p.cut(box(x - 1.5, x + 1.5, ym - 14, ym + 14, -1, PLATE_T + 1).edges("|Z").fillet(1.4))
    yb = (g["ch_y1"] + g["plate_y1"]) / 2 + 1
    for i in range(15):
        x = -98 + i * 14
        if near(x, yb - 9, yb + 9):
            continue
        p = p.cut(box(x - 1.5, x + 1.5, yb - 9, yb + 9, -1, PLATE_T + 1).edges("|Z").fillet(1.4))
    # holes for the push-in feet
    for x, y in foot_xy(tilt):
        p = p.cut(cyl_z(FOOT_HOLE / 2, x, y, -1, PLATE_T + 1))
    # Display driver board HDMI-HSD088-V12, 55 x 45.1, holes Ø 3, 3 mm from the edge (spacing 49 x 39.1, measured,
    # M2.5 screws). Installed with HDMI/USB-C to the right (towards the Pi), FFC socket to the left (towards the display).
    for dx in (-DRV_HOLE_DX / 2, DRV_HOLE_DX / 2):
        for dy in (-DRV_HOLE_DY / 2, DRV_HOLE_DY / 2):
            p = p.union(cyl_z(2.8, DRV_X + dx, DRV_Y + dy, PLATE_T, PLATE_T + STANDOFF_H))
            p = p.cut(cyl_z(DRV_SCREW_PILOT / 2, DRV_X + dx, DRV_Y + dy, PLATE_T, PLATE_T + STANDOFF_H + 1))
    # Pi Zero standoffs
    for dx in (-29, 29):
        for dy in (-11.5, 11.5):
            p = p.union(cyl_z(3, ZERO_X + dx, g["zero_y"] + dy, PLATE_T, PLATE_T + STANDOFF_H))
            p = p.cut(cyl_z(ZERO_SCREW_PILOT / 2, ZERO_X + dx, g["zero_y"] + dy, PLATE_T, PLATE_T + STANDOFF_H + 1))
    return p


# Edge cap for the top edge of the acrylic (print with the open side down, TPU or PETG)
CAP_SLOT = 5.2          # inner width, tune to your sheet with a test print
CAP_WALL = 1.6          # wall thickness at the sides
CAP_DEPTH = 7.0         # how far the cap reaches over the sheet
CAP_R = 5.0             # radius of the top (larger = softer rest)


def make_edge_cap(length=W, slot=CAP_SLOT):
    w = slot + 2 * CAP_WALL
    r = max(CAP_R, w / 2)
    body = box(-length / 2, length / 2, -w / 2, w / 2, 0, CAP_DEPTH)
    # round top: circle segment with radius r, chord = cap width
    zc = CAP_DEPTH - (r**2 - (w / 2) ** 2) ** 0.5
    top = cq.Workplane("YZ").workplane(offset=-length / 2).center(0, zc).circle(r).extrude(length)
    top = top.intersect(box(-length / 2, length / 2, -w / 2, w / 2, CAP_DEPTH, CAP_DEPTH + r))
    cap = body.union(top)
    cap = cap.cut(box(-length / 2 - 1, length / 2 + 1, -slot / 2, slot / 2, -1, CAP_DEPTH - 1.5))
    return cap


def make_acrylic(tilt=0.0):
    z0, y = H - SLOT_DEPTH, tilt_geom(tilt)["acr_y"]
    return box(-W / 2, W / 2, y + ACR_CLEAR / 2, y + ACR_CLEAR / 2 + ACR_T, z0, ACR_TOP)


if __name__ == "__main__":
    import os, sys
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    tilt = float(sys.argv[2]) if len(sys.argv) > 2 else TILT
    os.makedirs(out, exist_ok=True)
    body, plate, acr = make_body(tilt), make_plate(tilt), make_acrylic(tilt)

    asm = cq.Assembly(name="NowPlayingStand")
    asm.add(body, name="Base", color=cq.Color(0.72, 0.55, 0.36))
    asm.add(plate, name="Bottom_plate", color=cq.Color(0.3, 0.3, 0.3))
    asm.add(acr, name="Acrylic_rest", color=cq.Color(0.85, 0.92, 0.95, 0.35))
    g_ = tilt_geom(tilt)
    clamp = make_display_clamp(tilt)
    asm.add(tilt_front(clamp, g_), name="Display_clamp_bottom", color=cq.Color(0.2, 0.2, 0.2))
    asm.add(tilt_front(make_display_clamp(tilt, top=True), g_), name="Display_clamp_top", color=cq.Color(0.2, 0.2, 0.2))
    cq.exporters.export(tilt_front(clamp, g_), f"{out}/display_clamp.stl", tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(clamp.rotate((0, 0, 0), (1, 0, 0), -90), f"{out}/display_clamp_print.stl", tolerance=0.02, angularTolerance=0.1)

    # Print orientation: base upside down on its smooth top (rotated about the x axis).
    # The chamber is then open towards the top; the edge under the display window is carried by
    # the break-off ribs (print_ribs).
    body_p = body.union(print_ribs(g_)).rotate((0, 0, 0), (1, 0, 0), 180)
    plate_p = plate
    cq.exporters.export(body_p, f"{out}/base_print.stl", tolerance=0.05, angularTolerance=0.1)
    cq.exporters.export(plate_p, f"{out}/bottom_plate_print.stl", tolerance=0.05, angularTolerance=0.1)
    cq.exporters.export(body, f"{out}/base.stl", tolerance=0.05, angularTolerance=0.1)
    cq.exporters.export(plate, f"{out}/bottom_plate.stl", tolerance=0.05, angularTolerance=0.1)
    cq.exporters.export(acr, f"{out}/acrylic.stl", tolerance=0.05, angularTolerance=0.1)
    # ledge, pins, feet, dots
    ledge = make_ledge()
    cq.exporters.export(ledge, f"{out}/ledge.stl", tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(ledge.translate((0, g_["ledge_y"], H)), f"{out}/ledge_mounted.stl", tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(make_pin(), f"{out}/pin.stl", tolerance=0.01, angularTolerance=0.1)
    cq.exporters.export(make_foot(), f"{out}/foot.stl", tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(make_dot(), f"{out}/dot.stl", tolerance=0.01, angularTolerance=0.1)
    cq.exporters.export(make_edge_cap(), f"{out}/edge_cap_250mm.stl", tolerance=0.02, angularTolerance=0.1)
    asm.add(ledge.translate((0, g_["ledge_y"], H)), name="Ledge", color=cq.Color(0.72, 0.55, 0.36))
    for i, (x, y) in enumerate(foot_xy(tilt)):
        asm.add(make_foot().rotate((0, 0, 0), (1, 0, 0), 180).translate((x, y, 0)), name=f"Fuss_{i + 1}", color=cq.Color(0.15, 0.15, 0.15))
    asm.save(f"{out}/plinth.step")
    for n, s in (("Base (print)", body_p), ("Bottom plate", plate_p), ("Ledge", ledge)):
        bb = s.val().BoundingBox()
        print(f"{n}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, volume {s.val().Volume()/1000:.0f} cm3")
