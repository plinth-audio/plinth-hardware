"""plinth – housing for 3D printing (designed for a Bambu Lab X1C, any printer with a 256 mm bed works).

The top is flat; the rounded stop at the front is a separate ledge held by pins, so the base is printed
upside down on its top (chamber open towards the top, hardly any supports inside). The back is hollow
(room for cables, heat, less material); the bottom plate reaches under the back wall, push-in feet below.
Version 3: a carrier behind the display holds it in the front and carries all boards (display driver board and
a Raspberry Pi in either format). It is assembled on the table, slides in from below, hooks in under the ceiling
and is fixed with screws at the bottom only. The bottom plate is just a lid. Air enters through the bottom plate
and leaves through slots at the top of the back wall; a 60 mm fan is optional.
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
# Break-off ribs (print part only): printed upside down, the step under the display is a free 233 × 7 mm
# ceiling and the window edge a 221 mm long bridge. Slicer supports grew out through the window (strings on the
# frame), a blocker in front did not help. Ribs inside the pocket, break them out after printing.
# They stand on the chamber ceiling behind the carrier: a T section (web + flange) with a deep foot. Free ribs that only
# stood in the pocket on a 0.5 mm neck fell over in the full-height print (65 mm tall).
RIB_XS = (-105.0, -69.5, -38.5, -5.5, 25.5, 56.5, 89.5, 105.5)   # between the carrier hooks (HOOKS)
RIB_T, RIB_NECK = 1.2, 0.8                  # wall thickness / at the ceiling, where they break off
RIB_FLANGE, RIB_FOOT_Y, RIB_CAP = 8.0, (11.4, 13.2, 20.0), 4.0   # flange width; foot start, flange back, foot end; cap
RAIL_GAP, RAIL_H, RAIL_Y0 = 0.22, 1.2, 0.2  # rail under the window edge: one empty layer below it, height, front face
BEZEL_T = 2.0                     # wall thickness in front of the display
WIN_CHAMFER = 1.0
POCKET_W, POCKET_H, POCKET_T = DISP_W + 0.8, DISP_H + 0.6, DISP_T + 0.3   # pocket: the display back is flush with the
# chamber wall, so the flat carrier holds it;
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
# Microphone at the back wall, left (seen from the front), away from the fan. Two vertical rails on the inside take a
# plug-in holder from below, either for the USB sound card or for a small I2S microphone; the base is the same.
# Waveshare USB TO AUDIO as a bare board (case removed, speaker jack clipped off): component side towards the wall,
# tab to the left. USB plug and OTG socket stick out up to 6.9 mm on that side, hence the distance to the wall.
SC_L, SC_W, SC_PCB = 41.3, 20.1, 1.6       # board without tab and plug
SC_TAB_L, SC_TAB_W = 10.0, 14.5            # narrow tab (former speaker jack)
SC_RUN = 93.0                              # end of the tab to the bend of the OTG cable
SC_X_END, SC_Z = -108.0, 32.0              # end of the tab (left), center height of the board
SC_GAP = 7.2                               # component side to the back wall
MIC_FROM_END, MIC_FROM_EDGE = 6.2, 2.7     # MEMS microphones: distance from the board end / from the long edge
MIC_X = SC_X_END + SC_TAB_L + MIC_FROM_END                             # both holes at this x …
MIC_Z = (SC_Z - SC_W / 2 + MIC_FROM_EDGE, SC_Z + SC_W / 2 - MIC_FROM_EDGE)   # … lower (also for I2S), upper
MIC_HOLE = 2.0                             # hole on the outside
MH_X0, MH_X1, MH_Z0, MH_Z1 = -105.0, -63.0, 5.4, 44.3   # holder plate; the bottom plate keeps it from sliding out
MH_T, MH_LIP, MH_LIP_T = 2.4, 1.5, 1.8     # plate thickness, rail lip (overlap, thickness)
MIC_TEST = (-130.0, -52.0, 93.5, 130.0, -1.0, 56.0)     # test print: this corner of the base (x, y, z)
MH_CLEAR = (0.4, 0.1)                      # play behind the lip at the bottom / top: pushed in, it presses on the wall
# Round INMP441 board (13.7 and the pin rows 7.85 apart, both taken from a photo; thickness assumed): V-shaped rest below,
# two M2.5 screw heads hold the edge. The pin rows lie above and below the sound hole, so the two notches in the edge
# are at the top and bottom, not under the screws. The printed side with the sound hole faces the wall, the pins
# point into the chamber; the solder joints get two pits.
I2S_D, I2S_PCB, I2S_PAD, I2S_SCREW = 13.8, 1.6, 5.0, 8.5
I2S_ROW, I2S_PIT = 3.92, (4.6, 1.5, 2.0)     # pin row to the sound hole; pit: half length, half width, depth
CABLE_R = 3.0                              # radius of edges that cables run over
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

# ---------- Carrier (front coordinates: y = depth behind the front plane, z = up along the front) ----------
CAR_T, CAR_GAP = 3.0, 0.1                    # thickness, gap to the chamber wall
CAR_X0, CAR_X1 = -108.5, 108.5               # between the front screw bosses
CAR_Z0, CAR_Z1 = 8.5, 86.8                   # just above the bottom plate / just below the ceiling
CAR_SCREW_X = (-95.0, -30.0, 40.0, 103.0)    # M2.5 self-tapping, all below the display (reachable from below)
CAR_SCREW_Z = 13.0                           # the free edge of the display pocket is at 15.5
CAR_SCREW_DEPTH = 5.0                        # pilot hole in the front wall (7.3 mm thick there)
HOOKS = ((-64.0, -44.0), (0.0, 20.0), (62.0, 84.0))  # lips under the ceiling behind the top edge of the carrier
HOOK_Z0, HOOK_T, HOOK_GAP = 84.0, 3.2, 0.3
FLEX_WIN = (-120.0, -71.0, 28.0, 100.0)      # notch for the display's flex board and ribbon cable: open to the left and to
# the top, because the carrier slides up past both
POST_D, POST_FOOT_D, POST_FOOT_H = 6.5, 10.0, 4.0       # posts with a conical foot (thin ones broke off in V2)
BOARD_PILOT = 2.2                            # M2.5 self-tapping for all boards

# Raspberry Pi: SD card to the right wall, connectors down (towards the open bottom), components to the back.
# Full-size boards (3B/3B+/4B/5: holes 58 x 49) and Zero boards (58 x 23) have their own posts. The Zero posts are
# shorter: they end below a full-size board, whose SD card socket sits on the underside.
PI_POST = 14.7                               # high enough for the driver board's USB-C plug to pass underneath
PI_X_SD = 105.0                              # board edge on the SD card side
PI_Z = 31.0                                  # connector edge of a full-size board
PI_HOLE_X = (3.5, 61.5)                      # from the SD card edge
PI_ROWS = (3.5, 52.5)                        # above PI_Z
PI_ZERO_POST = 12.8
PI_ZERO_X_SD, PI_ZERO_Z = PI_X_SD + 1.5, PI_Z + 18.9   # leaves about 36 mm below a Zero for straight plugs
PI_ZERO_ROWS = (3.5, 26.5)                   # above PI_ZERO_Z

# Display driver board HDMI-HSD088-V12 (measured 55 x 45.1, holes Ø 3, 3 mm from the edge: 49 x 39.1).
# Components face the carrier, ribbon cable socket to the left, HDMI/USB-C to the right: the ribbon cable then
# arrives without a twist. The hole pattern is symmetric, so every other orientation fits the same posts.
DRV_W, DRV_D, DRV_POST = 55.0, 45.1, 8.0
DRV_X, DRV_Z = -14.0 - DRV_W / 2, 28.0 + DRV_D / 2      # center
DRV_HOLE_DX, DRV_HOLE_DY = DRV_W - 6, DRV_D - 6

# Ventilation
FAN_X, FAN_W, FAN_T, FAN_HOLES = 71.0, 60.0, 25.0, 50.0 # optional fan (Noctua NF-A6x25), lies flat, blows up
FAN_Z = 6.0                                  # its bottom, just above the bottom plate
TEST_X0 = 37.0                               # the test print contains the base from here to the right end
FAN_BOSS_D = 8.5                             # it hangs from two bosses at the back wall (M3 x 30, self-tapping)
OUT_Z0, OUT_Z1, OUT_W, OUT_PITCH = 62.0, 80.0, 2.6, 7.0 # outlet slots at the top of the back wall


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
    # pilot holes for the carrier screws (M2.5 self-tapping)
    for x in CAR_SCREW_X:
        b = b.cut(tilt_front(cq.Workplane("XZ").workplane(offset=-(BEZEL_T + POCKET_T + 0.5)).center(x, CAR_SCREW_Z).circle(1.1).extrude(CAR_SCREW_DEPTH + 0.5), g))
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
    b = mic_mount(b, g)
    b = b.union(carrier_hooks(g))
    b = vent_and_fan(b, g)
    return b


def round_edges(b, p0, p1, r):
    """Round the body's edges whose center lies in the box p0..p1 with radius r."""
    sel = b.edges(cq.selectors.BoxSelector(p0, p1))
    n = sel.size()
    if n == 0:
        raise ValueError(f"no edges to round in {p0}..{p1}")
    return sel.fillet(r)


def cyl_y(r, x, z, y0, y1):
    return cq.Workplane("XZ").workplane(offset=-y0).center(x, z).circle(r).extrude(-(y1 - y0))


def mic_mount(b, g):
    """Two sound holes in the back wall and two vertical rails for the plug-in holder (make_mic_holder)."""
    bi = g["back_in"]
    zt = MH_Z1 + 0.2                                    # the groove is closed here: stop for the holder
    for sx, xe in ((-1, MH_X0), (1, MH_X1)):
        x_in, x_gr, x_out = xe - sx * MH_LIP, xe + sx * TOL, xe + sx * (TOL + 1.8)
        depth = MH_T + MH_CLEAR[0] + MH_LIP_T
        # 45 degrees at the top end: printed upside down it grows out of the wall there
        prof = [(bi + 0.5, PLATE_T + 0.3), (bi - depth, PLATE_T + 0.3), (bi - depth, zt + 1.2), (bi + 0.5, zt + 1.2 + depth + 0.5)]
        rail = cq.Workplane("YZ").workplane(offset=min(x_in, x_out)).polyline(prof).close().extrude(abs(x_out - x_in))
        groove = [(bi, PLATE_T), (bi - MH_T - MH_CLEAR[0], PLATE_T), (bi - MH_T - MH_CLEAR[1], zt), (bi, zt)]
        rail = rail.cut(cq.Workplane("YZ").workplane(offset=min(x_in - sx, x_gr)).polyline(groove).close().extrude(abs(x_gr - x_in) + 1))
        b = b.union(rail)
    for z in MIC_Z:
        b = b.cut(cyl_y(MIC_HOLE / 2, MIC_X, z, bi - 1, g["d"] + 1))
    return b


def make_mic_holder(kind, tilt=TILT):
    """Plug-in microphone holder in its installed position. kind: "usb" (sound card) or "i2s" (INMP441 board)."""
    bi = tilt_geom(tilt)["back_in"]
    h = box(MH_X0, MH_X1, bi - MH_T, bi, MH_Z0, MH_Z1).edges("|Y").chamfer(1.0)
    xi0, xi1 = MH_X0 + MH_LIP + 0.4, MH_X1 - MH_LIP - 0.4          # free width between the rail lips
    if kind == "usb":
        yf, yk = bi - SC_GAP, bi - SC_GAP - SC_PCB                 # component side, back of the board
        x_sh = SC_X_END + SC_TAB_L                                 # the shoulders next to the tab stop here
        for sz in (-1, 1):
            ze = SC_Z + sz * (SC_W / 2 + TOL)
            zb = lambda u, v: (min(ze + sz * u, ze + sz * v), max(ze + sz * u, ze + sz * v))
            h = h.union(box(x_sh - 1.7, xi1, yk - TOL - 1.4, bi - 0.5, *zb(0, 1.8)))        # side wall
            h = h.union(box(x_sh - 1.7, xi1, yf + 0.1, bi - 0.5, *zb(-0.8, 0.1)))           # shelf, component side
            h = h.union(box(x_sh - 1.7, xi1, yk - TOL - 1.4, yk - TOL, *zb(-1.0, 0.1)))     # lip behind the board
            h = h.union(box(x_sh - 1.7, x_sh - TOL, yk - TOL - 1.4, bi - 0.5, *zb(-2.6, 0.1)))   # stop
            h = h.union(cyl_y(0.6, xi1 - 6, ze + sz * 0.3, yk - TOL, yf + 0.2))             # nub: holds the board by friction
        for z in MIC_Z:
            h = h.union(cyl_y(3.2, MIC_X, z, yf + 1.3, bi - 0.5))
        h = h.intersect(box(-300, 300, -300, 300, SC_Z - SC_W / 2 - 2.0, MH_Z1).union(box(MH_X0, MH_X1, bi - MH_T, bi, 0, 60)))
        for z in MIC_Z:
            h = h.cut(cyl_y(2.2, MIC_X, z, bi - 20, bi + 1))
    else:
        z, yp = MIC_Z[0], bi - I2S_PAD
        x0, x1 = max(xi0, MIC_X - 12), MIC_X + 12
        h = h.union(box(x0, x1, yp, bi - 0.5, z - 12, z + 8))
        for sx in (-1, 1):                                         # V rest, thinner than the board
            r = I2S_D / 2 * math.sqrt(2)
            v = cq.Workplane("XZ").workplane(offset=-(yp - 1.0)).polyline(
                [(MIC_X, z - r), (MIC_X + sx * 5.6, z - r + 5.6), (MIC_X + sx * 5.6, z - 12), (MIC_X, z - 12)]).close().extrude(-1.5)
            h = h.union(v)
            h = h.cut(cyl_y(BOARD_PILOT / 2, MIC_X + sx * I2S_SCREW, z, yp - 1, bi - 0.4))
        h = h.cut(cyl_y(1.5, MIC_X, z, yp - 1, bi + 1))
        for sz in (-1, 1):
            zr = z + sz * I2S_ROW
            h = h.cut(box(MIC_X - I2S_PIT[0], MIC_X + I2S_PIT[0], yp - 2, yp + I2S_PIT[2], zr - I2S_PIT[1], zr + I2S_PIT[1]))
    return h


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
    """Break-off ribs behind the display window (front coordinates, tilted). They are attached only to the chamber
    ceiling, behind the carrier, where stubs neither show nor disturb. Towards the display pocket, the step under the
    display and the window edge there is always one empty layer (RAIL_GAP), so no stubs stay there.
    They carry a rail under the whole lower window edge: because of the tilt the edge starts as a single strand
    and grows by 0.75 mm per layer, which sags between single support points. The rail follows the edge (with its
    chamfer) one empty layer away, so it does not stick; pointed 45° arches carry it from rib to rib."""
    pb, pt = DISP_Z - POCKET_H / 2, DISP_Z + POCKET_H / 2
    y0, y1 = BEZEL_T + 0.6, BEZEL_T + POCKET_T - 0.2
    yw = BEZEL_T + POCKET_T + 0.4                      # clear of the chamber wall above the pocket
    foot0, back, foot1 = RIB_FOOT_Y
    ceil = lambda y: (CH_TOP + y * math.sin(math.radians(g["tilt"]))) / g["co"]
    zw = WIN_Z - WIN_H / 2
    zt = zw + RAIL_GAP                                 # side of the rail that faces the edge
    yb = y0 + 0.8                                      # the rail overlaps the ribs behind the frame
    x_min, x_max = WIN_X - WIN_W / 2 + 0.4, WIN_X + WIN_W / 2 - 0.4
    reach = max(b - a for a, b in zip(RIB_XS, RIB_XS[1:])) / 2 + 0.5   # neighbouring arches overlap in the middle
    pbg, z_back = pb + RAIL_GAP, pb + 7.0
    # towards the pocket the web grows out of the foot at 45° (in the print), so nothing starts as a loose island there
    drop = (yw - y0) * math.tan(math.radians(45 + g["tilt"]))
    web = [(y0, pt - RAIL_GAP - drop), (yw, pt - RAIL_GAP), (yw, ceil(yw) - RAIL_GAP), (foot0, ceil(foot0) - RAIL_GAP),
           (foot0, ceil(foot0) + 0.05), (foot1, ceil(foot1) + 0.05), (back, 55.0), (back, z_back), (y1, pbg), (y0, pbg)]
    r = arches = None
    for x in RIB_XS:
        parts = []
        for t in (RIB_T, RIB_NECK):
            w = cq.Workplane("YZ").workplane(offset=x - t / 2).polyline(web).close().extrude(t)
            f = (cq.Workplane("YZ").workplane(offset=x - RIB_FLANGE / 2)
                 .polyline([(back - t, z_back), (back, z_back), (back, ceil(back) + 0.05), (back - t, ceil(back - t) + 0.05)])
                 .close().extrude(RIB_FLANGE))
            parts.append(tilt_front(w.union(f), g))
        z_neck = CH_TOP - 0.8
        rib = parts[0].intersect(box(-300, 300, -100, 100, -10, z_neck)).union(
            parts[1].intersect(box(-300, 300, -100, 100, z_neck - 0.01, CH_TOP + 1)))
        # cap under the step: shortens the bridge from rib to rib
        hw = RIB_T / 2
        cap = (cq.Workplane("XZ").workplane(offset=-y0)
               .polyline([(x - hw - RIB_CAP, pbg), (x + hw + RIB_CAP, pbg), (x + hw, pbg + RIB_CAP), (x - hw, pbg + RIB_CAP)])
               .close().extrude(-(y1 - y0)))
        rib = rib.union(tilt_front(cap, g))
        r = rib if r is None else r.union(rib)
        z1, z2 = zt + RAIL_H - 0.01, zt + RAIL_H + reach
        arch = (cq.Workplane("XZ").workplane(offset=-RAIL_Y0)
                .polyline([(x - hw - reach, z1), (x + hw + reach, z1), (x + hw, z2), (x + hw, z2 + 8),
                           (x - hw, z2 + 8), (x - hw, z2)]).close().extrude(-(yb - RAIL_Y0)))
        arches = arch if arches is None else arches.union(arch)
    arches = arches.union(box(x_min, x_max, RAIL_Y0, yb, zt - WIN_CHAMFER, zt + RAIL_H))
    # Side view: follows chamfer and edge, and grows forward out of the ribs steeply enough to print without support
    zn = zt + RAIL_H + reach
    side = (cq.Workplane("YZ").workplane(offset=x_min)
            .polyline([(RAIL_Y0, zt - (WIN_CHAMFER - RAIL_Y0)), (WIN_CHAMFER, zt), (yb, zt),
                       (yb, zn + 2 * (yb - RAIL_Y0)), (RAIL_Y0, zn)]).close().extrude(x_max - x_min))
    return r.union(tilt_front(arches.intersect(side), g))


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


def foot_mounted(x, y):
    """Foot in its installed position: disc under the bottom plate, peg up in its hole."""
    return make_foot().translate((x, y, -FOOT_H))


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


def fan_y(g):
    return g["back_in"] - 0.5 - FAN_W / 2


def pi_posts():
    """Post centers (x, z in front coordinates) for full-size boards."""
    return [(PI_X_SD - hx, PI_Z + hz) for hx in PI_HOLE_X for hz in PI_ROWS]


def zero_posts():
    return [(PI_ZERO_X_SD - hx, PI_ZERO_Z + hz) for hx in PI_HOLE_X for hz in PI_ZERO_ROWS]


def drv_posts():
    return [(DRV_X + sx * DRV_HOLE_DX / 2, DRV_Z + sz * DRV_HOLE_DY / 2) for sx in (-1, 1) for sz in (-1, 1)]


def make_carrier():
    """Carrier in front coordinates (tilt_front turns it into place). Flat front side = print bed."""
    y0 = BEZEL_T + POCKET_T + CAR_GAP
    y1 = y0 + CAR_T
    c = box(CAR_X0, CAR_X1, y0, y1, CAR_Z0, CAR_Z1).edges("|Y").fillet(2)
    c = c.edges(">Z and |X").chamfer(0.8)                      # slides over the pocket edge and under the hooks
    c = c.cut(box(FLEX_WIN[0], FLEX_WIN[1], y0 - 1, y1 + 1, FLEX_WIN[2], FLEX_WIN[3]).edges("|Y and >X").fillet(3))
    # openings: air behind the Pi and the driver board, less material
    for x0, x1, z0, z1 in ((53, 94, 41, 78), (-57, -26, 36, 65)):
        c = c.cut(box(x0, x1, y0 - 1, y1 + 1, z0, z1).edges("|Y").fillet(3))
    # pairs of slots for cable ties
    for x, z in ((-90, 21), (-50, 21), (10, 21), (10, 50), (28, 50), (30, 78), (-35, 79)):
        for dz in (-3.5, 3.5):
            c = c.cut(box(x - 2.2, x + 2.2, y0 - 1, y1 + 1, z + dz - 1, z + dz + 1))
    y_cyl = lambda r, x, z, a, b: cq.Workplane("XZ").workplane(offset=-a).center(x, z).circle(r).extrude(-(b - a))
    for posts, h in ((pi_posts(), PI_POST), (zero_posts(), PI_ZERO_POST), (drv_posts(), DRV_POST)):
        for x, z in posts:
            foot = cq.Workplane("XZ").workplane(offset=-(y1 - 0.01)).center(x, z).circle(POST_FOOT_D / 2) \
                .workplane(offset=-POST_FOOT_H).circle(POST_D / 2).loft()
            c = c.union(y_cyl(POST_D / 2, x, z, y1 - 0.01, y1 + h)).union(foot)
    c = c.intersect(box(CAR_X0, CAR_X1, y0 - 1, y1 + 50, CAR_Z0, CAR_Z1))
    for posts, h in ((pi_posts(), PI_POST), (zero_posts(), PI_ZERO_POST), (drv_posts(), DRV_POST)):
        for x, z in posts:
            c = c.cut(y_cyl(BOARD_PILOT / 2, x, z, y1 + 0.6, y1 + h + 1))
    for x in CAR_SCREW_X:
        c = c.cut(y_cyl(1.45, x, CAR_SCREW_Z, y0 - 1, y1 + 1))
    return c


def carrier_hooks(g):
    """Lips hanging from the ceiling: the top edge of the carrier sits between them and the front wall."""
    a = BEZEL_T + POCKET_T + CAR_GAP + CAR_T + HOOK_GAP
    r = None
    for x0, x1 in HOOKS:
        h = box(x0, x1, a, a + HOOK_T, HOOK_Z0, 92).faces("<Z").edges("<Y").chamfer(1.0)
        r = h if r is None else r.union(h)
    return tilt_front(r, g).intersect(box(-300, 300, -50, 300, 0, CH_TOP + 0.5))


def vent_and_fan(b, g):
    """Outlet slots at the top of the back wall, two bosses for the optional fan."""
    n = int(max(RIB_X) / OUT_PITCH)                    # only between the outer ribs: three even groups
    for i in range(-n, n + 1):
        x = i * OUT_PITCH
        if any(abs(x - r) < BACK_RIB_T / 2 + OUT_W / 2 + 0.8 for r in RIB_X):
            continue
        # pointed ends: the strips between the slots grow together gradually. Round ends all closed in one layer with
        # small bridges (slow layer) and left a line across the back wall that could be felt.
        w, t = OUT_W / 2, OUT_W / 2 * 1.2
        b = b.cut(cq.Workplane("XZ").workplane(offset=-(g["d"] + 1))
                  .polyline([(x, OUT_Z0), (x + w, OUT_Z0 + t), (x + w, OUT_Z1 - t), (x, OUT_Z1), (x - w, OUT_Z1 - t), (x - w, OUT_Z0 + t)])
                  .close().extrude(BACK_WALL + 2))
    y, z = fan_y(g) + FAN_HOLES / 2, FAN_Z + FAN_T
    for sx in (-1, 1):
        x = FAN_X + sx * FAN_HOLES / 2
        boss = cyl_z(FAN_BOSS_D / 2, x, y, z, H - TOP_SKIN + 0.5)
        boss = boss.union(box(x - 1.5, x + 1.5, y, g["back_in"] + 0.5, z, H - TOP_SKIN + 0.5))
        b = b.union(boss).cut(cyl_z(PILLAR_HOLE / 2, x, y, z - 0.1, z + 12))
    return b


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
    slot = lambda x, y0, y1: box(x - 1.5, x + 1.5, y0, y1, -1, PLATE_T + 1).edges("|Z").fillet(1.4)
    # air inlet under the fan (also without a fan the main inlet): slots inside a circle of the fan's size
    r, yf = FAN_W / 2 - 2, fan_y(g)
    for i in range(-4, 5):
        x = i * 6.0
        h = math.sqrt(r * r - x * x)
        for y0, y1 in ((yf - h, yf - 1.5), (yf + 1.5, yf + h)):                    # a bar across the middle keeps it stiff
            p = p.cut(slot(FAN_X + x, y0, y1))
    # inlet on the left under the driver board
    for i in range(7):
        x = -90 + i * 11
        p = p.cut(slot(x, 24, 50)).cut(slot(x, 62, 88))
    # holes for the push-in feet
    for x, y in foot_xy(tilt):
        p = p.cut(cyl_z(FOOT_HOLE / 2, x, y, -1, PLATE_T + 1))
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
    carrier = make_carrier()
    asm.add(tilt_front(carrier, g_), name="Carrier", color=cq.Color(0.2, 0.2, 0.2))
    cq.exporters.export(tilt_front(carrier, g_), f"{out}/carrier.stl", tolerance=0.03, angularTolerance=0.1)
    cq.exporters.export(carrier.rotate((0, 0, 0), (1, 0, 0), 90), f"{out}/carrier_print.stl", tolerance=0.03, angularTolerance=0.1)

    # Print orientation: base upside down on its smooth top (rotated about the x axis).
    # The chamber is then open towards the top; the edge under the display window is carried by
    # the break-off ribs (print_ribs).
    body_p = body.union(print_ribs(g_)).rotate((0, 0, 0), (1, 0, 0), 180)
    plate_p = plate
    # Test print: only the right part of the base (carrier hook and screws, Pi, fan, power button) – the full-length
    # display sticks out at the cut. Fits next to the complete carrier on one bed.
    test_p = body_p.intersect(box(TEST_X0, W, -200, 200, -200, 200))
    cq.exporters.export(test_p, f"{out}/test_base_print.stl", tolerance=0.05, angularTolerance=0.1)
    # Test print of the ribs and the lower window edge at FULL height (right end, three ribs, front part only)
    rim = body.union(print_ribs(g_)).intersect(box(50, W, -5, 46, 8, H + 1))
    cq.exporters.export(rim.rotate((0, 0, 0), (1, 0, 0), 180), f"{out}/test_rim_print.stl", tolerance=0.05, angularTolerance=0.1)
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
        asm.add(foot_mounted(x, y), name=f"Foot_{i + 1}", color=cq.Color(0.15, 0.15, 0.15))
    # microphone holders (print: wall side down) and a small test print: the corner of the base with the rails
    for kind in ("usb", "i2s"):
        cq.exporters.export(make_mic_holder(kind, tilt).rotate((0, 0, 0), (1, 0, 0), -90), f"{out}/mic_holder_{kind}_print.stl", tolerance=0.02, angularTolerance=0.1)
    asm.add(make_mic_holder("usb", tilt), name="Mic_holder", color=cq.Color(0.2, 0.2, 0.2))
    mic_test = body.intersect(box(*MIC_TEST)).rotate((0, 0, 0), (1, 0, 0), 180)
    cq.exporters.export(mic_test, f"{out}/test_mic_print.stl", tolerance=0.05, angularTolerance=0.1)
    asm.save(f"{out}/plinth.step")
    for n, s in (("Base (print)", body_p), ("Bottom plate", plate_p), ("Ledge", ledge)):
        bb = s.val().BoundingBox()
        print(f"{n}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, volume {s.val().Volume()/1000:.0f} cm3")
