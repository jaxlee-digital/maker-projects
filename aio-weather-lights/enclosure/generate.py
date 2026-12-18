#!/usr/bin/env python3
"""House-shaped FunHouse enclosure for the aio-weather-lights project.

Main house = the FunHouse, screen flush with the front. A one-story wing on the left
holds the PMSA003I behind two front windows (with Bahama shutters). The SCD-30 sits
behind the FunHouse, sensor facing back through the back wall, so the house stays thin
(about 23 mm deep). Stands on its own flat bottom.

Parts (all print without supports on a Bambu A1 mini, 180 mm bed):
  funhouse-shell.stl     front + walls + roofs. Print FACE DOWN (as exported).
                         0.8 mm skin over the 5 roof DotStars = light diffuser;
                         display opening sized to the screen so it sits flush; buttons,
                         light sensor/buzzer "door", left "carport" opening the
                         JST/STEMMA plugs into the wing; coastal trim (fascia + overhang,
                         eave brackets), a yard with ground line, sidewalk (reset button
                         cutout), mailbox, grass and shrubs; real 3D hip roof on the wing; side windows,
                         foundation vents; USB-C cable runs straight in through the
                         main house's right wall (long side window). Two buttresses on
                         the right wall + two wing bosses hold the back-wall nuts, all
                         outside the FunHouse outline so the board drops in from the back.
  funhouse-back.stl      back wall for house + wing. SCD-30 on standoffs with its sensor
                         poking into a back-wall window; PMSA003I on raised pads in the
                         wing. Captive-nut screws hold it on. Print flat, pads up.
  funhouse-roof-caps.stl glue-on roof caps (main V cap + wing front plate) for a
                         1.5 mm front overhang; print in white or a roof color.
  funhouse-shutters.stl  5 Bahama shutters (2 wing front, 3 side windows). Print
                         separately in a second color, glue the tab above each window.

Pure Python (no CAD libraries). Parts are 2.5D: stacked slabs whose outlines are
sampled on a 0.25 mm grid and merged into boxes, plus round tubes for posts.
Board geometry measured from Adafruit's CAD model (Adafruit_CAD_Parts/4985 Funhouse):
display module x12.1-43.75 y26.25-61.6, top 3.87 mm above the PCB front.
Hardware (COMRUN-style M2.5 nylon kit: screws 6/8/12, nuts, M-F standoffs 6+6):
  FunHouse:  4x M2.5 x 8 screws from the front through the shell posts + board, 4 nuts.
  SCD-30:    4x M2.5 M-F 6+6 standoffs, screws (x6) on the FunHouse side, threads
             through the back wall, 4 nuts outside.
  PMSA003I:  4x M2.5 x 12 screws from the front through the board, pads and back wall,
             4 nuts outside.
  Back wall: 4x M2.5 x 8 screws into nuts dropped in the hex pockets in the shell bosses.

2026-12-12: test print showed the old back-wall bosses (bottom corners + roof apex) sat
over the FunHouse outline and blocked the board going in from the back. Bosses now live
outside the board footprint; check_board_path() enforces it. Wing moved to the left.
"""
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = 0.25

# 2026-12-18: clip version (python3 generate.py clip -> *-clip.stl). The screw version stays
# the default until the clip test print passes. Clip version, per skills/3d-print-design:
#   back wall: hook-and-latch (catalog #2). 2 rigid hooks in the wing's left wall, 2 flex
#              snaps on the right wall. The back is now a plug (sits inside the walls) + flange
#              (sits on the rim). Snap arms lie IN the plate, so they bend along the layers.
#              Release: push each right-side bump in through its little window with a pick.
#   FunHouse:  front posts become locating pegs; 4 pusher tubes on the back clamp the board
#              at its mounting holes. No screws, no holes in the front face.
#   sensors:   press-fit pegs on the posts/pads (tune PEG_PRESS with clip-peg-gauge.stl).
#              The PMSA003I is also captive: it can't slide far enough to leave its pegs.
#   Why no flex fingers on the boards: they would print standing up (bending across layers).
CLIP = "clip" in sys.argv[1:]
SUF = "-clip" if CLIP else ""

# ---- FunHouse board (board coordinates, mm, front view, origin bottom-left) ----
WB, HB = 55.88, 85.147
ROOF_L = (-0.6149, 0.7886, 50.5015)   # n.x, n.y, offset: n . p <= offset
ROOF_R = (0.6149, 0.7886, 84.8634)
HOLES = [(3.26, 4.69), (52.5, 4.72), (3.5, 61.5), (52.5, 61.5)]
DOTSTARS = [(27.9, 82.6), (16.6, 73.9), (38.1, 73.9), (7.5, 66.0), (48.4, 66.0)]


def inside(x, y, d=0.0):
    """Point inside the board outline grown by d mm (negative = shrunk)."""
    if y < -d or x < -d or x > WB + d or y > HB + d:
        return False
    for nx, ny, off in (ROOF_L, ROOF_R):
        if nx * x + ny * y > off + d:
            return False
    return True


def in_rect(x, y, x0, y0, x1, y1):
    return x0 <= x <= x1 and y0 <= y <= y1


# ---- solar panels: one on each roof face, below the LEDs, engraved 0.4 mm ----
# u runs along the roof (up toward the apex), v is the distance in from the roof edge.
# The right roof LED sits 1.2 mm off mirror-symmetric, so that array is shorter.
PANEL_V = (7.2, 11.8)
PANEL_U = {"left": (12.6, 24.2), "right": (12.6, 17.4)}
PANEL_COLS = {"left": 4, "right": 2}
PANEL_ROWS, PANEL_RIB = 2, 0.5                    # 2 rows of cells, 0.5 mm grid lines
PANEL_DEPTH = 0.4


def solar_cell(x, y):
    """True inside an engraved cell (the grid lines and border stay at full height)."""
    side = "left"
    if x > WB / 2:                                   # right roof: mirror onto the left
        x, side = WB - x, "right"
    u0, u1 = PANEL_U[side]
    nx, ny, off = ROOF_L
    v = off - (nx * x + ny * y)                      # depth below the roof edge
    u = x * ny - (y - off / ny) * nx                 # along the roof from the left eave
    if not (u0 <= u <= u1 and PANEL_V[0] <= v <= PANEL_V[1]):
        return False
    cw = (u1 - u0) / PANEL_COLS[side]
    ch = (PANEL_V[1] - PANEL_V[0]) / PANEL_ROWS
    du = (u - u0) % cw
    dv = (v - PANEL_V[0]) % ch
    return PANEL_RIB / 2 < du < cw - PANEL_RIB / 2 and PANEL_RIB / 2 < dv < ch - PANEL_RIB / 2


# ---- mesh helpers ----
tris = []


def quad(a, b, c, d):
    tris.append((a, b, c))
    tris.append((a, c, d))


def box(x0, y0, z0, x1, y1, z1):
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    quad(p[0], p[3], p[2], p[1]); quad(p[4], p[5], p[6], p[7])
    quad(p[0], p[1], p[5], p[4]); quad(p[2], p[3], p[7], p[6])
    quad(p[1], p[2], p[6], p[5]); quad(p[3], p[0], p[4], p[7])


def tube(cx, cy, z0, z1, ro, ri, n=40):
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        o0 = (cx + ro * math.cos(a0), cy + ro * math.sin(a0))
        o1 = (cx + ro * math.cos(a1), cy + ro * math.sin(a1))
        i0 = (cx + ri * math.cos(a0), cy + ri * math.sin(a0))
        i1 = (cx + ri * math.cos(a1), cy + ri * math.sin(a1))
        quad((*o0, z0), (*o1, z0), (*o1, z1), (*o0, z1))
        quad((*i1, z0), (*i0, z0), (*i0, z1), (*i1, z1))
        quad((*o0, z1), (*o1, z1), (*i1, z1), (*i0, z1))
        quad((*i0, z0), (*i1, z0), (*o1, z0), (*o0, z0))


def slab(z0, z1, mask, x0, x1, y0, y1):
    """Fill everywhere mask(x, y) is true between z0 and z1, merged into boxes."""
    nx = int(math.ceil((x1 - x0) / RES))
    ny = int(math.ceil((y1 - y0) / RES))
    open_runs = {}
    for j in range(ny + 1):
        runs = set()
        if j < ny:
            y = y0 + (j + 0.5) * RES
            row = [mask(x0 + (i + 0.5) * RES, y) for i in range(nx)]
            i = 0
            while i < nx:
                if row[i]:
                    s = i
                    while i < nx and row[i]:
                        i += 1
                    runs.add((s, i))
                else:
                    i += 1
        for r in list(open_runs):
            if r not in runs:
                js = open_runs.pop(r)
                box(x0 + r[0] * RES, y0 + js * RES, z0, x0 + r[1] * RES, y0 + j * RES, z1)
        for r in runs:
            if r not in open_runs:
                open_runs[r] = j


def save(name, mirror_x=False):
    path = os.path.join(HERE, name)
    with open(path, "wb") as f:
        f.write(name.encode().ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            if mirror_x:  # mirror and swap winding so normals stay outward
                a, b, c = (-a[0], a[1], a[2]), (-c[0], c[1], c[2]), (-b[0], b[1], b[2])
            u = [b[i] - a[i] for i in range(3)]
            v = [c[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            ln = math.sqrt(sum(k * k for k in n)) or 1.0
            f.write(struct.pack("<12fH", n[0] / ln, n[1] / ln, n[2] / ln, *a, *b, *c, 0))
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    print("%-20s %6d tris  %.1f x %.1f x %.1f mm" % (
        name, len(tris), max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
    tris.clear()


# =====================================================================
# Shell: z = depth from the front face (printed face down)
# =====================================================================
CLEAR, WALL = 0.6, 2.0
OUT = CLEAR + WALL            # outer outline offset from the board edge
SKIN_THIN, SKIN = 0.8, 1.6    # 0.8 mm (4 layers) over the LEDs, 1.6 mm elsewhere
DISPLAY_H = 3.87              # display top above the PCB front -> board front sits this deep
POST_W = DISPLAY_H            # posts reach the board's front surface
BOARD_BACK = DISPLAY_H + 1.6 + 4.5   # deepest FunHouse part (PCB back + connectors)
BACK_FACE = 20.0              # front face to the back wall's inner face
PLUG_T, FLANGE_T = 2.4, 1.2   # clip version: plug inside the walls + flange on the rim
SHELL_H = BACK_FACE + (PLUG_T if CLIP else 0.0)   # front face to the rim
PORT_W = 5.0                  # left "carport" (JST/STEMMA plugs) opens from here back
USB_Z = 12.0                  # USB-C cable tunnel depth (front part only)
LONG_WIN_Z = 18.0             # side "long window" around the USB-C opening, mullion at USB_Z
ENGRAVE = 0.4                 # depth of front-face line details

# ---- Florida coastal styling ----
EAVE_T, EAVE_X = 1.4, 3.0     # roof fascia thickness past the wall, overhang past the side walls
CORBEL_Z = 2.4
SHUTTER_ANGLE, SHUTTER_L = 35.0, 6.5

# ---- left wing (holds the PMSA003I) ----
# The wing functions below are written in MIRROR coordinates (xm = WB - x): the wing was
# designed on the right, and the main roof is symmetric about WB / 2, so mirroring x puts
# the identical wing on the left. Callers pass real x; each function mirrors it.
WX0 = WB + OUT                # (mirror coords) wing interior starts at the main house wall
WING_IN_W = 53.8              # 50.8 mm sensor board + clearance
WX1 = WX0 + WING_IN_W         # wing interior right face
WXO = WX1 + WALL              # wing outer right face
# Wing roof is a real 3D hip roof: 45 deg slopes up from the front eave, the back and the
# right end to a ridge that tucks under the main roof. 45 deg prints face down without supports.
ROOF_TOP0 = 67.0              # ridge height
WING_EAVE_Y = 54.0            # eave height at the front face and at the right overhang tip
WING_BACK_Y = 60.0            # roof height where it meets the back wall
WING_ROOF_T, WING_EAVE = 2.4, 2.5    # slab thickness (vertical), right overhang past the wall
WING_PITCH = 1.0              # rise per mm (45 deg)


def mx(x):
    return WB - x


WL0, WL1 = mx(WX1), mx(WX0)    # real x: wing interior left / right faces
WLO = mx(WXO)                  # real x: wing outer left face


def wing_surface(x, z):
    """Top of the wing roof at (real x, depth z)."""
    x = mx(x)
    return min(ROOF_TOP0,
               WING_EAVE_Y + WING_PITCH * z,                          # front slope
               WING_BACK_Y + WING_PITCH * (SHELL_H - z),              # back slope
               WING_EAVE_Y + WING_PITCH * (WXO + WING_EAVE - x))      # hip on the right end


def wing_top(x):
    """Front-face silhouette (z = 0)."""
    return wing_surface(x, 0.0)


def wing_outline(x, y):
    xm = mx(x)
    if WX0 - WALL <= xm <= WXO:
        return -OUT <= y <= wing_top(x)
    return WXO < xm <= WXO + WING_EAVE and wing_top(x) - WING_ROOF_T <= y <= wing_top(x)


def wing_roof(x, y, z):
    if not (WX0 - WALL <= mx(x) <= WXO + WING_EAVE):
        return False
    s = wing_surface(x, z)
    return s - WING_ROOF_T <= y <= s


def wing_inner(x, y, z=0.0):
    return WL0 < x < WL1 and -CLEAR < y < wing_surface(x, z) - WING_ROOF_T


def wing_body(x, y, z):
    """Wing walls + roof behind the front skin."""
    if WLO <= x <= WL1 and -OUT <= y <= wing_surface(x, z):
        return not wing_inner(x, y, z)
    return wing_roof(x, y, z)


def roof_band(x, y):
    """Thick fascia along both main roof slopes, overhanging past the side walls."""
    if x < -OUT - EAVE_X or x > WB + OUT + EAVE_X:
        return False
    nx, ny, off = ROOF_L if x <= WB / 2 else ROOF_R
    d = nx * x + ny * y - off
    return CLEAR < d <= OUT + EAVE_T


def corbel(x, y):
    """Eave bracket under the main house's right overhang (the wing covers the left)."""
    out = x - (WB + OUT)
    if 0 <= out <= EAVE_X - 0.4:
        nx, ny, off = ROOF_R
        top = (off + CLEAR - nx * x) / ny
        return top - 6.0 + 1.6 * out <= y <= top + 0.2
    return False


def main_outline(x, y):
    return inside(x, y, OUT) or roof_band(x, y)


def outline(x, y):
    return main_outline(x, y) or wing_outline(x, y)


# ---- wing front windows (open, cross mullions) + their shutters ----
WING_WINDOWS = [(WL0 + 5.0, WL0 + 23.0), (WL1 - 23.0, WL1 - 5.0)]   # 18 x 12 mm, under the eave
WING_WIN_Y = (34.0, 46.0)        # lowered a touch
MULL = 1.0


def wing_window(x, y):
    y0, y1 = WING_WIN_Y
    if not y0 <= y <= y1:
        return False
    for x0, x1 in WING_WINDOWS:
        if x0 <= x <= x1:
            return abs(x - (x0 + x1) / 2) > MULL / 2 and abs(y - (y0 + y1) / 2) > MULL / 2
    return False


# ---- yard: ground line, sidewalk to the door (reset button), mailbox post, grass, shrubs ----
GROUND_Y = 21.6               # "bottom of the house": top of the reset paver, so the display reads as recessed
RESET = (31.5, 17.6)          # reset button center (board coords)
PAVER_W, PAVER_H, JOINT = 7.0, 8.0, 0.6   # each paver = the reset cutout size
BUZZER = (37.75, 17.9)        # buzzer: small round sound hole under a shrub
MAILBOX = (49.0, WB + CLEAR)  # opening x span (y 7-17 + arch); USB-C sits behind it
BUSHES = [(x0 + 3.5, 17.4) for x0, _ in WING_WINDOWS] + [(x1 - 3.5, 17.4) for _, x1 in WING_WINDOWS] \
    + [((x0 + x1) / 2, 16.8) for x0, x1 in WING_WINDOWS] + [(5.5, 16.2), (11.0, 17.4)]


def sidewalk_x(y):
    return RESET[0] - PAVER_W / 2 - JOINT, RESET[0] + PAVER_W / 2 + JOINT


def reset_cutout(x, y):
    """The paver centered on the reset button is open."""
    return abs(x - RESET[0]) <= PAVER_W / 2 and abs(y - RESET[1]) <= PAVER_H / 2


def yard_engrave(x, y):
    if abs(y - GROUND_Y) <= 0.3:                                   # ground line
        return True
    if y >= GROUND_Y - 0.3 or y < -OUT + 0.8:
        return False
    x0, x1 = sidewalk_x(y)
    if x0 <= x <= x1:                                              # sidewalk: one column of pavers
        if x - x0 <= JOINT or x1 - x <= JOINT:
            return True
        k = (y - (RESET[1] - PAVER_H / 2)) % (PAVER_H + JOINT)
        return k >= PAVER_H                                        # joint between pavers
    if math.hypot(x - BUZZER[0], y - BUZZER[1]) <= 3.8:            # shrub ring around the buzzer hole
        return abs(math.hypot(x - BUZZER[0], y - BUZZER[1]) - 3.3) <= 0.25
    mx = sum(MAILBOX) / 2
    if y < 7.0 and abs(x - mx) <= 1.6:                             # mailbox post
        return abs(abs(x - mx) - 1.1) <= 0.25
    if abs(x - (MAILBOX[0] - 0.9)) <= 0.25 and 12.0 <= y <= 16.5:  # mailbox flag
        return True
    if MAILBOX[0] - 0.9 <= x <= MAILBOX[0] - 0.9 + 2.2 and abs(y - 16.2) <= 0.3:
        return False
    if x0 - 0.8 <= x <= x1 + 0.8 or (abs(x - mx) <= 2.4 and y < 7.6) \
            or (MAILBOX[0] - 1.8 <= x <= MAILBOX[1] + 0.8 and y < 21.5):
        return False
    for bx, by in BUSHES:                                          # round shrubs
        d = math.hypot(x - bx, y - by)
        if d <= 3.3:
            return abs(d - 2.7) <= 0.25 or (abs(d - 1.4) <= 0.22 and y > by)
    cw, ch = 3.0, 2.6                                              # grass tufts, jittered grid
    ci, cj = int(math.floor((x + 10) / cw)), int(math.floor((y + 10) / ch))
    for i in (ci - 1, ci, ci + 1):
        for j in (cj - 1, cj):
            bx = i * cw - 10 + 0.9 + 1.2 * _rand(i, j, 1)
            by = j * ch - 10 + 0.3 + 0.8 * _rand(i, j, 2)
            if by + 2.0 > GROUND_Y - 0.6:
                continue
            for ang, ln in ((-28, 1.5), (0, 2.0), (26, 1.6)):
                r = math.radians(ang + 10 * (_rand(i, j, 3) - 0.5))
                if _seg(x, y, bx, by, bx + ln * math.sin(r), by + ln * math.cos(r)) <= 0.24:
                    return True
    return False


def _seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def _rand(i, j, k):
    return ((i * 73856093) ^ (j * 19349663) ^ (k * 83492791)) % 1000 / 1000.0


def front_engrave(x, y):
    """Line details cut 0.4 mm into the front face (prints fine face down)."""
    for nx, ny, off in (ROOF_L, ROOF_R):             # fascia trim line along the main roof
        if (nx < 0) == (x <= WB / 2) and abs(nx * x + ny * y - off - OUT) <= 0.3 and y < HB + OUT \
                and x >= -OUT:
            return True
    for lx, ly in DOTSTARS:                          # window frame ring around each LED cutout
        if abs(math.hypot(x - lx, y - ly) - (LED_HOLE + 0.9)) <= 0.3:
            return True
    for ax, bx in ((11.8, 9.6), (44.05, 46.25)):     # angled reveal lines: display reads as a recessed front door
        if _seg(x, y, ax, 25.95, bx, GROUND_Y + 0.3) <= 0.3:
            return True
    for x0, x1 in WING_WINDOWS:                      # sills under the wing windows
        if x0 - 1.5 <= x <= x1 + 1.5 and abs(y - (WING_WIN_Y[0] - 1.0)) <= 0.3:
            return True
    return yard_engrave(x, y)


def window(x, y):
    if in_rect(x, y, 11.8, 25.95, 44.05, 61.9):           # display: flush, 0.3 mm clearance
        return True
    for cy in (54.1, 42.25, 30.5):                         # 3 buttons
        if in_rect(x, y, 7.0, cy - 4.5, 12.0, cy + 4.5):
            return True
    if reset_cutout(x, y) or math.hypot(x - BUZZER[0], y - BUZZER[1]) <= 2.2:   # reset paver + buzzer hole
        return True
    if MAILBOX[0] <= x <= MAILBOX[1] and 7.0 <= y <= 17.0:       # mailbox body (USB-C behind it)
        return True
    if y > 17.0 and math.hypot(x - sum(MAILBOX) / 2, y - 17.0) <= (MAILBOX[1] - MAILBOX[0]) / 2:
        return True                                              # mailbox arched top
    if wing_window(x, y):
        return True
    if any(math.hypot(x - lx, y - ly) <= LED_HOLE for lx, ly in DOTSTARS):   # round attic windows: LEDs show through
        return True
    return not CLIP and any(math.hypot(x - hx, y - hy) <= 1.45 for hx, hy in HOLES)   # screw holes


LED_HOLE = 2.4                # open round cutout over each roof DotStar


def led_pocket(x, y):
    return inside(x, y, CLEAR) and any(math.hypot(x - lx, y - ly) <= 4.2 for lx, ly in DOTSTARS)


def front(x, y):
    return outline(x, y) and not window(x, y)


# ---- side windows, vents, cable passes ----
WIN_ZS = [(8.0, 17.0)]
SIDE_WINDOWS = {"left": [(24.0, 32.0), (37.0, 45.0)], "right": [(24.0, 32.0)]}   # left = wing end
VENT_Z = (11.0, 18.0)
VENTS_X = [(8.0, 16.0), (20.0, 26.5), (29.5, 36.0), (40.0, 48.0), (WL1 - 18, WL1 - 10),
           (WL1 - 33, WL1 - 22), (WL1 - 44, WL1 - 38)]


def side_window(x, y, z):
    side = "left" if x < WL0 else "right" if x > WB + CLEAR else None
    if side is None:
        return False
    for z0, z1 in WIN_ZS:
        if z0 <= z <= z1 and abs(z - (z0 + z1) / 2) > MULL / 2:
            for y0, y1 in SIDE_WINDOWS[side]:
                if y0 <= y <= y1 and abs(y - (y0 + y1) / 2) > MULL / 2:
                    return True
    return False


def vent(x, y, z):
    return y < -CLEAR and VENT_Z[0] <= z <= VENT_Z[1] and any(a <= x <= b for a, b in VENTS_X)


def wall(x, y, z):
    if x >= 45.0 and 7.0 <= y <= 17.0 and z < USB_Z:            # USB-C cable tunnel, right wall
        return False
    if x > WB + CLEAR and 7.0 <= y <= 17.0 and SKIN <= z <= LONG_WIN_Z and not (USB_Z <= z <= USB_Z + MULL):
        return False                                                # ...styled as a long window on the side
    if -OUT - 0.1 <= x <= 10.0 and 7.0 <= y <= 48.5 and z >= PORT_W:   # JST/STEMMA "carport" into the wing
        return False                                                   # (also the SCD-30 -> PMSA003I cable pass)
    if side_window(x, y, z) or vent(x, y, z):
        return False
    main = main_outline(x, y) and not inside(x, y, CLEAR) and not wing_inner(x, y, z)
    return main or wing_body(x, y, z)


# ---- bosses with hex nut pockets for the back-wall screws (45 deg chamfer, no supports) ----
BOSS_Z, BOSS = 10.4, 7.0
NUT_R, NUT_D = 3.06, 2.2      # M2.5 nut 5 mm across flats + 0.3 clearance, pocket depth
# All four sit OUTSIDE the FunHouse outline (it goes in from the back): two in the wing's
# bottom corners, two in buttresses on the main house's right wall.
BUTT_OUT = 6.5                                  # buttress depth past the right wall
BUTT_X = WB + OUT + 2.6                         # screw x in the buttresses
BUTT_YS = [(-OUT, 6.6), (39.5, 48.5)]           # buttress y spans (bottom, upper)
BACK_SCREWS = [(WL0 + 3.2, -CLEAR + 3.2), (WL1 - 3.2, -CLEAR + 3.2),
               (BUTT_X, 2.0), (BUTT_X, 44.0)]


def buttress(x, y, z=SHELL_H):
    """Right-wall buttress, 45 deg chamfer off the wall so it prints face down unsupported."""
    if CLIP or z < BOSS_Z or not any(y0 <= y <= y1 for y0, y1 in BUTT_YS):
        return False
    return WB + OUT - 0.1 <= x <= WB + OUT + min(z - BOSS_Z, BUTT_OUT)


def boss(x, y, z):
    if CLIP or z < BOSS_Z:
        return False
    g = min(z - BOSS_Z, BOSS)
    if y <= -CLEAR + g and (WL0 <= x <= WL0 + g or WL1 - g <= x <= WL1):
        return True
    return buttress(x, y, z)


def hexagon(x, y, cx, cy, r):
    a = r * math.sqrt(3) / 2
    dx, dy = x - cx, y - cy
    return all(abs(dx * math.cos(t) + dy * math.sin(t)) <= a for t in (0, math.pi / 3, 2 * math.pi / 3))


# ---- clip version: latch windows through the walls (the plate's bumps click into these) ----
BUMP, BUMP_ZH = 1.0, 1.2      # bump sticks out 1.0 past the plug edge; catch face 1.2 behind BACK_FACE
PLUG_CLR, HOOK_RELIEF = 0.25, 1.0   # plug clearance; extra gap on the hook side so it can tilt in
WIN_Z = (BACK_FACE - 0.4, BACK_FACE + BUMP_ZH + 0.1)
SNAP_YS = [(10.0, 16.0), (36.0, 42.0)]     # right wall: bump spans at the free ends of the flex arms
HOOK_YS = [(8.0, 14.0), (47.0, 53.0)]      # wing's left wall: rigid hooks


def snap_window(x, y, z):
    if not CLIP or not WIN_Z[0] <= z <= WIN_Z[1]:
        return False
    if WB + CLEAR - 0.05 <= x <= WB + OUT + 0.05:
        return any(a - 0.5 <= y <= b + 0.5 for a, b in SNAP_YS)
    if WLO - 0.05 <= x <= WL0 + 0.05:
        return any(a - 0.5 <= y <= b + 0.5 for a, b in HOOK_YS)
    return False


def screw_cut(x, y, z):
    if CLIP:
        return snap_window(x, y, z)
    for sx, sy in BACK_SCREWS:
        if math.hypot(x - sx, y - sy) <= 1.45:
            return True
        if z >= SHELL_H - NUT_D and hexagon(x, y, sx, sy, NUT_R):
            return True
    return False


def shell_mask(x, y, z):
    if z < ENGRAVE:
        return ((front(x, y) or corbel(x, y)) and not front_engrave(x, y)) or wing_roof(x, y, z)
    if z < SKIN_THIN:
        return front(x, y) or corbel(x, y) or wing_roof(x, y, z)
    if z < SKIN:
        return (front(x, y) and not led_pocket(x, y)) or corbel(x, y) or wing_roof(x, y, z)
    solid = wall(x, y, z) or (z < CORBEL_Z and corbel(x, y)) or boss(x, y, z)
    return solid and not screw_cut(x, y, z)


def check_board_path():
    """The FunHouse goes in from the back: nothing solid may sit over its outline behind the posts."""
    bad = []
    for z in [POST_W + 0.05 + 0.5 * i for i in range(int((SHELL_H - POST_W) / 0.5))]:
        for i in range(int(WB / 0.5) + 1):
            for j in range(int(HB / 0.5) + 1):
                x, y = i * 0.5, j * 0.5
                if inside(x, y) and shell_mask(x, y, z):
                    bad.append((x, y, round(z, 2)))
    assert not bad, "shell blocks the FunHouse outline at %d points, e.g. %s" % (len(bad), bad[:5])


check_board_path()
SX0, SX1 = WLO - WING_EAVE - 0.5, WB + OUT + BUTT_OUT + 0.5
SY0, SY1 = -OUT - 0.5, HB + OUT + EAVE_T + 4.0
zs = {0.0, ENGRAVE, SKIN_THIN, SKIN, CORBEL_Z, PORT_W, USB_Z, 11.0, VENT_Z[0], VENT_Z[1],
      SHELL_H - NUT_D, SHELL_H}
zs |= {BOSS_Z + 0.5 * i for i in range(int(BOSS * 2) + 1)}
zs |= {0.4 * i for i in range(int(SHELL_H / 0.4) + 1)}        # smooth 45 deg wing roof slopes
zs |= {LONG_WIN_Z, USB_Z + MULL}
if CLIP:
    zs |= set(WIN_Z)
for z0, z1 in WIN_ZS:
    m = (z0 + z1) / 2
    zs |= {z0, z1, m - MULL / 2, m + MULL / 2}
zs = sorted(z for z in zs if z <= SHELL_H)
for z0, z1 in zip(zs, zs[1:]):
    zm = (z0 + z1) / 2
    slab(z0, z1, lambda x, y, zm=zm: shell_mask(x, y, zm), SX0, SX1, SY0, SY1)
PEG_LOC = 2.2                 # FunHouse locating pegs (loose; the back's pushers do the clamping)
PEG_PRESS = 2.5               # sensor press-fit pegs: set from clip-peg-gauge.stl on the real boards


def cyl(cx, cy, z0, z1, r, n=40):
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        o0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
        o1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
        quad((*o0, z0), (*o1, z0), (*o1, z1), (*o0, z1))
        tris.append(((cx, cy, z1), (*o0, z1), (*o1, z1)))
        tris.append(((cx, cy, z0), (*o1, z0), (*o0, z0)))


def peg(cx, cy, z0, z1, d):
    """Peg pointing +z with a 0.4 mm chamfered-step tip."""
    cyl(cx, cy, z0, z1 - 0.4, d / 2)
    cyl(cx, cy, z1 - 0.4, z1, d / 2 - 0.3)


for hx, hy in HOLES:
    if CLIP:
        cyl(hx, hy, SKIN, POST_W, 2.8)
        peg(hx, hy, POST_W, POST_W + 1.6 - 0.1, PEG_LOC)
    else:
        tube(hx, hy, SKIN, POST_W, 2.8, 1.45)
save("funhouse-shell%s.stl" % SUF, mirror_x=True)   # mirrored: you see the bed side from the front


# =====================================================================
# Back wall (front-view coordinates). SCD-30 sensor faces BACK into a window here;
# PMSA003I faces forward on raised pads in the wing.
# =====================================================================
BACK_T, PAD_H = 3.0, 2.0
SCD_O = (2.54, 24.0)                                   # 50.8 x 25.4 board behind the FunHouse
SCD_HOLES = [(SCD_O[0] + bx, SCD_O[1] + by) for bx, by in [(2.5, 2.5), (2.5, 22.9), (48.3, 2.5), (48.3, 22.9)]]
SCD_MOD = (WB / 2, SCD_O[1] + 12.7, 36.0, 24.0)       # sensor body window: cx, cy, w, h
PMSA_O = (WL0 + 1.5, 18.5)                             # 50.8 x 35.56 board, rotated (same as before, just moved left)
PMSA_HOLES = [(PMSA_O[0] + by, PMSA_O[1] + 35.56 - bx)
              for bx, by in [(2.5, 2.5), (33.0, 2.5), (2.8, 48.3), (32.8, 15.3)]]
PMSA_H = 13.4                                          # measured: 15 mm total incl. 1.6 mm PCB
STANDOFF_L, PCB = 6.0, 1.6
BACK_ROWS = [2.6, 21.1, 26.5, 46.9, 51.4, 61.9]
BACK_COLS = [2.6, WB / 2, WB - 2.6, PMSA_HOLES[0][0], PMSA_HOLES[3][0], PMSA_HOLES[2][0], WL0 + 3.2, WL1 - 3.2]


def back_outline(x, y):
    return inside(x, y, OUT) or (WLO <= x <= WB / 2 and -OUT <= y <= wing_surface(x, SHELL_H)) \
        or buttress(x, y)


def back(x, y):
    if not back_outline(x, y):
        return False
    holes = SCD_HOLES + PMSA_HOLES + BACK_SCREWS
    if any(math.hypot(x - hx, y - hy) <= 1.45 for hx, hy in holes):
        return False
    if any(math.hypot(x - hx, y - hy) <= 4.5 for hx, hy in holes):
        return True
    cx, cy, w, h = SCD_MOD
    if abs(x - cx) <= w / 2 and abs(y - cy) <= h / 2:
        return False
    border = not (inside(x, y, -0.4) or (WL0 + 0.4 < x < WL1 - 0.4 and 0.4 < y < wing_surface(x, SHELL_H) - WING_ROOF_T - 1.0))
    if border:
        return True
    return any(abs(y - r) <= 1.5 for r in BACK_ROWS) or any(abs(x - c) <= 1.5 for c in BACK_COLS)


BX0, BX1, BY0, BY1 = WLO - 0.5, WB + OUT + BUTT_OUT + 0.5, -OUT - 0.5, HB + OUT + 0.5
scd_pcb = BACK_FACE - STANDOFF_L - PCB
pmsa_pcb = BACK_FACE - PAD_H - PCB


# ---- clip version: plug + flange back with hook-and-latch ----
ARM_T, SLOT_W = 1.6, 1.0      # flex arm width (in the plate) and the slot that frees it
ARM_L = 20.0                  # arm length: strain ~ 3 * 2.4 * 0.75 / 20^2 = 1.4 % (PLA limit ~2 %)
PUSH_RO, PUSH_RI = 2.5, 1.3   # pusher tubes onto the FunHouse mounting holes
ZT = SHELL_H + FLANGE_T       # plate print frame: z_print = ZT - z (flange on the bed, pegs up)


def latch_fns(xr, xl, arms, snap_ys, hook_ys):
    """Bump + slot shapes for a plug whose right edge is xr (flex arms) and left edge xl (hooks)."""
    def bumps(x, y, prot):
        if any(a <= y <= b for a, b in snap_ys) and xr - ARM_T <= x <= xr + prot:
            return True
        return any(a <= y <= b for a, b in hook_ys) and xl - prot <= x <= xl + HOOK_RELIEF + 1.0

    def slot(x, y):
        for y0, y1 in arms:                       # arm hangs from y1, free end (with bump) at y0
            if xr - ARM_T - SLOT_W <= x <= xr - ARM_T and y0 - SLOT_W <= y <= y1:
                return True
            if y0 - SLOT_W <= y <= y0 and x >= xr - ARM_T - SLOT_W:
                return True
        return False
    return bumps, slot


def build_plate(flange, plug, bumps, slot, x0, x1, y0, y1):
    """Flange (z_print 0..FLANGE_T) + plug with 45 deg lead-in chamfer and latch bumps."""
    slab(0.0, FLANGE_T, lambda x, y: flange(x, y) and not slot(x, y), x0, x1, y0, y1)
    bands = [(BUMP_ZH, PLUG_T), (0.8, BUMP_ZH), (0.6, 0.8), (0.4, 0.6), (0.2, 0.4), (0.0, 0.2)]
    for d0, d1 in bands:                          # d = depth from the plug's front face
        dm = (d0 + d1) / 2
        prot = 0.0 if d0 >= BUMP_ZH else min(BUMP, dm + 0.2)
        e = max(0.0, 0.6 - dm)
        slab(FLANGE_T + PLUG_T - d1, FLANGE_T + PLUG_T - d0,
             lambda x, y, e=e, p=prot: (plug(x, y, e) or bumps(x, y, p)) and not slot(x, y), x0, x1, y0, y1)


def back_lattice(x, y, border):
    if any(math.hypot(x - hx, y - hy) <= 4.5 for hx, hy in SCD_HOLES + PMSA_HOLES + HOLES):
        return True
    cx, cy, w, h = SCD_MOD
    if abs(x - cx) <= w / 2 and abs(y - cy) <= h / 2:
        return False
    if border:
        return True
    return any(abs(y - r) <= 1.5 for r in BACK_ROWS) or any(abs(x - c) <= 1.5 for c in BACK_COLS)


def clip_back():
    nx, ny = int(math.ceil((BX1 - BX0) / RES)), int(math.ceil((BY1 - BY0) / RES))
    INF = 1e9
    zr = SHELL_H - 0.05
    dist = [[INF if (back_outline(BX0 + (i + 0.5) * RES, BY0 + (j + 0.5) * RES)
                     and not shell_mask(BX0 + (i + 0.5) * RES, BY0 + (j + 0.5) * RES, zr)) else 0.0
             for i in range(nx)] for j in range(ny)]
    r2 = math.sqrt(2.0)
    for j in range(ny):                           # chamfer distance transform (cells)
        for i in range(nx):
            if dist[j][i]:
                best = dist[j][i]
                if i > 0: best = min(best, dist[j][i - 1] + 1)
                if j > 0:
                    best = min(best, dist[j - 1][i] + 1)
                    if i > 0: best = min(best, dist[j - 1][i - 1] + r2)
                    if i < nx - 1: best = min(best, dist[j - 1][i + 1] + r2)
                dist[j][i] = best
    for j in range(ny - 1, -1, -1):
        for i in range(nx - 1, -1, -1):
            if dist[j][i]:
                best = dist[j][i]
                if i < nx - 1: best = min(best, dist[j][i + 1] + 1)
                if j < ny - 1:
                    best = min(best, dist[j + 1][i] + 1)
                    if i < nx - 1: best = min(best, dist[j + 1][i + 1] + r2)
                    if i > 0: best = min(best, dist[j + 1][i - 1] + r2)
                dist[j][i] = best

    def wall_dist(x, y):                          # mm from a cavity point to the nearest wall
        i, j = int((x - BX0) / RES), int((y - BY0) / RES)
        return dist[j][i] * RES if 0 <= i < nx and 0 <= j < ny else 0.0

    def plug(x, y, e):
        d = wall_dist(x, y)
        if d < PLUG_CLR + e + RES / 2 or x < WL0 + PLUG_CLR + HOOK_RELIEF + e:
            return False
        return back_lattice(x, y, d < PLUG_CLR + 2.0 + RES / 2)

    def flange(x, y):
        if not back_outline(x, y):
            return False
        border = not (inside(x, y, -0.4) or (WL0 + 0.4 < x < WL1 - 0.4 and 0.4 < y < wing_surface(x, SHELL_H) - WING_ROOF_T - 1.0))
        return back_lattice(x, y, border)

    xr, xl = WB + CLEAR - PLUG_CLR, WL0 + PLUG_CLR
    arms = [(a, a + ARM_L) for a, _ in SNAP_YS]
    bumps, slot = latch_fns(xr, xl, arms, SNAP_YS, HOOK_YS)
    for y0, y1 in arms:                           # the arm must be real plug along its length
        assert all(wall_dist(xr - 0.1, y) >= PLUG_CLR for y in [y0 + 0.5 * k for k in range(int((y1 - y0) * 2))]), "arm off the plug"
    build_plate(flange, plug, bumps, slot, BX0, BX1, BY0, BY1)

    z0 = FLANGE_T + PLUG_T                        # plug front face in print coordinates
    for hx, hy in HOLES:                          # pushers clamp the FunHouse onto its front pegs
        assert not (SCD_O[1] - PUSH_RO < hy < SCD_O[1] + 25.4 + PUSH_RO), "pusher hits the SCD-30"
        assert not any(slot(hx + PUSH_RO * math.cos(a), hy + PUSH_RO * math.sin(a)) for a in [k * 0.3 for k in range(21)]), "pusher over a slot"
        tube(hx, hy, z0, ZT - (DISPLAY_H + PCB), PUSH_RO, PUSH_RI)
    for hx, hy in SCD_HOLES:                      # SCD-30: 6 mm posts + press-fit pegs (sensor faces the plate)
        cyl(hx, hy, z0, ZT - (scd_pcb + PCB), 2.3)
        peg(hx, hy, ZT - (scd_pcb + PCB), ZT - scd_pcb + 0.2, PEG_PRESS)
    for hx, hy in PMSA_HOLES:                     # PMSA003I: pads + press-fit pegs
        cyl(hx, hy, z0, z0 + PAD_H, 3.2)
        peg(hx, hy, z0 + PAD_H, z0 + PAD_H + PCB + 0.2, PEG_PRESS)
    assert (pmsa_pcb - PMSA_H) - SKIN < PCB, "PMSA003I could slide off its pegs"


def clip_test():
    """Coupon: mini rim with both latch windows + mini back + a peg gauge. Same latch numbers."""
    ix, iy, wt, h = 13.0, 15.0, 2.0, 8.0          # inner half sizes, wall, rim height (rim on top)
    bf = h - PLUG_T                               # coupon BACK_FACE

    def frame(x, y, z):
        ax, ay = abs(x), abs(y)
        if ax > ix + wt or ay > iy + wt:
            return False
        if z < 1.2:
            return True
        if ax <= ix and ay <= iy:
            return False
        if bf - 0.4 <= z <= bf + BUMP_ZH + 0.1:
            if x >= ix - 0.05 and -12.5 <= y <= -5.5:
                return False
            if x <= -ix + 0.05 and -3.5 <= y <= 3.5:
                return False
        return True
    for a, b in ((0.0, 1.2), (1.2, bf - 0.4), (bf - 0.4, bf + BUMP_ZH + 0.1), (bf + BUMP_ZH + 0.1, h)):
        slab(a, b, lambda x, y, zm=(a + b) / 2: frame(x, y, zm), -ix - wt - 0.5, ix + wt + 0.5, -iy - wt - 0.5, iy + wt + 0.5)

    ox = 2 * (ix + wt) + 8.0                      # plate beside the frame
    xr, xl = ox + ix - PLUG_CLR, ox - ix + PLUG_CLR
    bumps, slot = latch_fns(xr, xl, [(-12.0, -12.0 + ARM_L)], [(-12.0, -6.0)], [(-3.0, 3.0)])
    build_plate(lambda x, y: abs(x - ox) <= ix + wt and abs(y) <= iy + wt,
                lambda x, y, e: abs(y) <= iy - PLUG_CLR - e and xl + HOOK_RELIEF + e <= x <= xr - e,
                bumps, slot, ox - ix - wt - 0.5, ox + ix + wt + 0.5, -iy - wt - 0.5, iy + wt + 0.5)

    gy = -iy - wt - 10.0                          # peg gauge: 2.2 ... 2.7 mm, small end has the notch
    slab(0.0, 1.6, lambda x, y: not (x < -21 and y > gy + 3), -24.0, 24.0, gy - 4.0, gy + 4.0)
    for k in range(6):
        peg(-20.0 + 8.0 * k, gy, 1.6, 1.6 + 3.0, 2.2 + 0.1 * k)


if not CLIP:
    slab(0.0, BACK_T, back, BX0, BX1, BY0, BY1)
    for hx, hy in PMSA_HOLES:
        tube(hx, hy, BACK_T, BACK_T + PAD_H, 3.2, 1.45)
    save("funhouse-back.stl")
else:
    clip_back()
    save("funhouse-back-clip.stl")
    clip_test()
    save("clip-test.stl")

# ---- internals for the render / fit check (true depth from the front face, not mirrored) ----
slab(DISPLAY_H, DISPLAY_H + PCB, lambda x, y: inside(x, y), -0.5, WB + 0.5, -0.5, HB + 0.5)   # FunHouse PCB
box(12.1, 26.25, 0.05, 43.75, 61.6, DISPLAY_H)                                                 # display
assert scd_pcb - 1.8 > BOARD_BACK, "SCD-30 screw heads would hit the FunHouse"
box(SCD_O[0], SCD_O[1], scd_pcb, SCD_O[0] + 50.8, SCD_O[1] + 25.4, scd_pcb + PCB)
cx, cy, w, h = SCD_MOD
box(cx - 17.5, cy - 11.5, scd_pcb + PCB, cx + 17.5, cy + 11.5, scd_pcb + PCB + 7.0)       # sensor, facing back
assert pmsa_pcb - PMSA_H > SKIN + 0.4, "PMSA003I would hit the wing front"
box(PMSA_O[0], PMSA_O[1], pmsa_pcb, PMSA_O[0] + 50.8, PMSA_O[1] + 35.56, pmsa_pcb + PCB)
pcx, pcy = PMSA_O[0] + 25.4, PMSA_O[1] + 17.78
box(pcx - 19.0, pcy - 17.5, pmsa_pcb - PMSA_H, pcx + 19.0, pcy + 17.5, pmsa_pcb)
save("preview-sensors%s.stl" % SUF)


# =====================================================================
# Bahama shutters (printed separately, glued on): 2 over the wing's front windows,
# 3 over the side windows. Each prints flat: profile on the bed, extruded to the window width.
# =====================================================================
def shutter_profile():
    """Profile in (out, y): out = distance out from the wall, hinge at (0, 0)."""
    a = math.radians(SHUTTER_ANGLE)
    dx, dy = math.sin(a), -math.cos(a)
    px, py = math.cos(a), math.sin(a)

    def mask(x, y):
        along, across = x * dx + y * dy, x * px + y * py
        if 0.0 <= along <= SHUTTER_L:
            if 0.0 <= across <= 0.9 + 0.45 * ((along % 1.3) / 1.3):    # louver slats
                return True
        return 0.0 <= x <= 1.0 and -0.5 <= y <= 2.5                     # glue tab
    return mask


prof = shutter_profile()
FRONT_SH = [(x0 - 0.6, x1 - x0 + 1.2, WING_WIN_Y[1] + 1.0) for x0, x1 in WING_WINDOWS]   # x start, width, hinge y
SIDE_SH = [(WLO, -1, y1 + 1.0) for _, y1 in SIDE_WINDOWS["left"]] + \
          [(WB + OUT, 1, y1 + 1.0) for _, y1 in SIDE_WINDOWS["right"]]                         # wall x, dir, hinge y
SIDE_Z = (WIN_ZS[0][0] - 0.6, WIN_ZS[0][1] + 0.6)

widths = [w for _, w, _ in FRONT_SH] + [SIDE_Z[1] - SIDE_Z[0]] * len(SIDE_SH)
for i, w in enumerate(widths):                       # print layout: one row per shutter
    oy = i * 11.0
    slab(0.0, w, lambda x, y, oy=oy: prof(x, y - oy), -0.5, 6.0, oy - 7.0, oy + 3.0)
save("funhouse-shutters.stl")

for wx, sgn, hy in SIDE_SH:                          # placed (render only), true coordinates
    slab(SIDE_Z[0], SIDE_Z[1], lambda x, y, wx=wx, sgn=sgn, hy=hy: prof(sgn * (x - wx), y - hy),
         wx - 7.0, wx + 7.0, hy - 7.0, hy + 3.0)
for x0, w, hy in FRONT_SH:                           # front ones: out -> -z, extrude -> x
    start = len(tris)
    slab(0.0, w, prof, -0.5, 6.0, -7.0, 3.0)
    for k in range(start, len(tris)):
        tris[k] = tuple((x0 + q[2], hy + q[1], -q[0]) for q in tris[k])
save("preview-shutters-placed.stl")


# =====================================================================
# Roof caps (glue on, optional roof color): give both roofs a 1.5 mm front overhang.
# The shell prints face down, so anything sticking out past the front face has to be
# a separate part. Main cap = V profile extruded front to back; wing cap = flat plate
# lying on the wing's 45 deg front slope.
# =====================================================================
CAP_T, CAP_OVER = 1.2, 1.5
R2 = math.sqrt(2.0)


def main_cap(x, y):
    if x < -OUT - EAVE_X or x > WB + OUT + EAVE_X:
        return False
    nx, ny, off = ROOF_L if x <= WB / 2 else ROOF_R
    d = nx * x + ny * y - off
    return OUT + EAVE_T <= d <= OUT + EAVE_T + CAP_T


TIP = WXO + WING_EAVE
U_MAX = (ROOF_TOP0 - WING_EAVE_Y + CAP_OVER) * R2


def wing_cap(x, u):
    """Plate in roof-plane coordinates (MIRROR x): u runs up the front slope from the overhanging edge."""
    if not 0.0 <= u <= U_MAX:
        return False
    z = -CAP_OVER + u / R2
    y = WING_EAVE_Y + z
    if not WX0 + 0.2 <= x <= TIP - z:                 # stops at the hip line
        return False
    nx, ny, off = ROOF_R                               # stay clear of the main roof's eave
    if x <= WB + OUT + EAVE_X + 0.3 and y + CAP_T / R2 >= (off + CLEAR - nx * x) / ny - 0.2:
        return False
    return True


# placed (render only): true coordinates, front overhang at negative z
slab(-CAP_OVER, SHELL_H, main_cap, -OUT - EAVE_X - 0.5, WB + OUT + EAVE_X + 0.5, 55.0, HB + 12.0)
start = len(tris)
slab(0.0, CAP_T, wing_cap, WX0, TIP + CAP_OVER + 0.5, 0.0, U_MAX)
for k in range(start, len(tris)):
    a, b, c = (tuple((mx(q[0]), WING_EAVE_Y - CAP_OVER + q[1] / R2 + q[2] / R2,
                      -CAP_OVER + q[1] / R2 - q[2] / R2) for q in tris[k]))
    tris[k] = (a, c, b)                                 # mirrored x: swap winding
save("preview-caps-placed%s.stl" % SUF)

# print layout: main cap standing on its V profile, wing cap flat beside it
slab(0.0, SHELL_H + CAP_OVER, main_cap, -OUT - EAVE_X - 0.5, WB + OUT + EAVE_X + 0.5, 55.0, HB + 12.0)
slab(0.0, CAP_T, lambda x, y: wing_cap(60.0 - x, y + 30.0), 60.0 - TIP - 2.0, 60.0 - WX0, -30.0, U_MAX - 30.0)
save("funhouse-roof-caps%s.stl" % SUF)
