#!/usr/bin/env python3
"""House-shaped FunHouse enclosure for the aio-weather-lights project.

Parts (all print without supports on a Bambu A1 mini, 180 mm bed):
  funhouse-shell.stl  house-shaped front cover. Print FACE DOWN (as exported).
                      0.6 mm skin over the 5 roof DotStars = light diffuser,
                      open windows for the display, 3 buttons, light sensor/buzzer,
                      USB-C "garage", notch for the JST/STEMMA ports, and two
                      solar panels engraved on the roof (no chimney: Florida),
                      Florida-coastal trim: thick roof fascia with overhang, eave
                      brackets, entry pillars + louvered transom, side windows.
  funhouse-shutters.stl  4 Bahama shutters, print in a second color, glue above
                      the side windows (glue tab goes against the wall).
  funhouse-frame.stl  flat back frame: FunHouse mounts at the top, open sensor
                      "yard" below for the PMSA003I + SCD-30. Kit standoffs bolt
                      through it with nuts on the back. Print flat.
  funhouse-base.stl   slot base that holds the frame upright on a desk.

Pure Python (no CAD libraries). Parts are 2.5D: stacked slabs whose outlines are
sampled on a 0.25 mm grid and merged into boxes, plus round tubes for posts.
Board geometry measured from Adafruit's CAD model (Adafruit_CAD_Parts/4985 Funhouse).
Hardware (from a standard M2.5 nylon standoff kit):
  FunHouse: 4x M2.5 male-female standoffs 10 mm + 6 mm thread, 4 nuts on the back,
            4x M2.5 x 12 mm screws through the shell posts and the board into the standoffs.
  Sensors:  8x M2.5 male-female standoffs 6 mm + 6 mm thread, 8 nuts, 8x M2.5 x 6 mm screws.
"""
import math
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
RES = 0.25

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
# Shell: w = depth from the front face (printed face down)
# =====================================================================
CLEAR, WALL = 0.6, 2.0
OUT = CLEAR + WALL            # outer outline offset from the board edge
SKIN_THIN, SKIN = 0.8, 1.6    # 0.8 mm (4 layers) over the LEDs, 1.6 mm elsewhere
SHELL_H = 16.6                # front face to the frame plate (board on 10 mm standoffs)
PORT_W = 5.0                  # left port notch opens from here to the back edge
POST_W = 5.0                  # posts reach the board's front surface
ENGRAVE = 0.4                 # depth of front-face line details (solar cells, trim, louvers)

# ---- Florida coastal styling ----
EAVE_T, EAVE_X = 1.4, 3.0     # roof fascia thickness past the wall, overhang past the side walls
CORBEL_Z = 2.4                # eave brackets at the front corners, printed from the bed up
SHUTTER_ANGLE, SHUTTER_L = 35.0, 6.5   # Bahama shutters: tilt from the wall (deg), length (mm)


def roof_band(x, y):
    """Thick fascia along both roof slopes, overhanging past the side walls."""
    if x < -OUT - EAVE_X or x > WB + OUT + EAVE_X:
        return False
    nx, ny, off = ROOF_L if x <= WB / 2 else ROOF_R
    d = nx * x + ny * y - off
    return CLEAR < d <= OUT + EAVE_T


def corbel(x, y):
    """Eave bracket under each overhang: triangle against the wall, tapering downward."""
    for wall_x, s in ((-OUT, -1), (WB + OUT, 1)):
        out = (x - wall_x) * s                       # distance out from the wall face
        if 0 <= out <= EAVE_X - 0.4:
            nx, ny, off = ROOF_L if s < 0 else ROOF_R
            top = (off + CLEAR - nx * x) / ny        # eave underside at this x
            if top - 6.0 + 1.6 * out <= y <= top + 0.2:
                return True
    return False


def outline(x, y):
    return inside(x, y, OUT) or roof_band(x, y)


def front_engrave(x, y):
    """Line details cut 0.4 mm into the front face (prints fine face down)."""
    if solar_cell(x, y):
        return True
    for nx, ny, off in (ROOF_L, ROOF_R):             # fascia trim line along the roof
        if (nx < 0) == (x <= WB / 2) and abs(nx * x + ny * y - off - OUT) <= 0.3 and y < HB + OUT:
            return True
    if 26.4 <= x <= 45.0 and 0.0 <= y <= 25.9:      # entry: two pillars and a louvered transom
        if abs(x - 27.0) <= 0.3 or abs(x - 44.4) <= 0.3 or abs(y - 25.6) <= 0.3:
            return True
        if 29.0 <= x <= 42.25 and 22.9 <= y <= 25.0 and (y - 22.9) % 0.75 < 0.35:
            return True
    return False


def window(x, y):
    if in_rect(x, y, 13.0, 26.6, 43.45, 61.3):           # display
        return True
    for cy in (54.1, 42.25, 30.5):                         # 3 buttons
        if in_rect(x, y, 7.0, cy - 4.5, 12.0, cy + 4.5):
            return True
    if in_rect(x, y, 29.0, 13.0, 42.25, 22.5):            # "front door": light sensor + buzzer
        return True
    if x >= 49.0 and 7.0 <= y <= 17.0:                     # USB-C "garage"
        return True
    return any(math.hypot(x - hx, y - hy) <= 1.45 for hx, hy in HOLES)   # screw holes


def led_pocket(x, y):
    return inside(x, y, CLEAR) and any(math.hypot(x - lx, y - ly) <= 4.2 for lx, ly in DOTSTARS)


def front(x, y):
    return outline(x, y) and not window(x, y)


def wall(x, y):
    if x >= 45.0 and 7.0 <= y <= 17.0:                     # USB-C opening, full depth
        return False
    return outline(x, y) and not inside(x, y, CLEAR)


def wall_back(x, y):
    if x <= 10.0 and 7.0 <= y <= 48.5:                     # JST + STEMMA QT ports
        return False
    return wall(x, y)


# Side windows: cut through the left/right walls between depth WIN_Z, with a cross mullion.
# Left wall only has room above the JST/STEMMA notch; the right wall gets three.
WIN_Z = (6.5, 12.5)
WIN_MULL = 0.8
SIDE_WINDOWS = {"left": [(51.5, 59.5)], "right": [(24.0, 32.0), (37.0, 45.0), (51.5, 59.5)]}


def side_window(x, y):
    side = "left" if x < 0 else "right" if x > WB else None
    if side is None:
        return False
    for y0, y1 in SIDE_WINDOWS[side]:
        if y0 <= y <= y1:
            return abs(y - (y0 + y1) / 2) > WIN_MULL / 2   # vertical mullion stays solid
    return False


SX0, SX1 = -OUT - EAVE_X - 0.5, WB + OUT + EAVE_X + 0.5
SY0, SY1 = -OUT - 0.5, HB + OUT + EAVE_T + 4.0
slab(0.0, ENGRAVE, lambda x, y: (front(x, y) or corbel(x, y)) and not front_engrave(x, y), SX0, SX1, SY0, SY1)
slab(ENGRAVE, SKIN_THIN, lambda x, y: front(x, y) or corbel(x, y), SX0, SX1, SY0, SY1)
slab(SKIN_THIN, SKIN, lambda x, y: (front(x, y) and not led_pocket(x, y)) or corbel(x, y), SX0, SX1, SY0, SY1)
slab(SKIN, CORBEL_Z, lambda x, y: wall(x, y) or corbel(x, y), SX0, SX1, SY0, SY1)
slab(CORBEL_Z, PORT_W, wall, SX0, SX1, SY0, SY1)
wz_mid = (WIN_Z[0] + WIN_Z[1]) / 2
slab(PORT_W, WIN_Z[0], wall_back, SX0, SX1, SY0, SY1)
slab(WIN_Z[0], wz_mid - WIN_MULL / 2, lambda x, y: wall_back(x, y) and not side_window(x, y), SX0, SX1, SY0, SY1)
slab(wz_mid - WIN_MULL / 2, wz_mid + WIN_MULL / 2, wall_back, SX0, SX1, SY0, SY1)   # horizontal mullion
slab(wz_mid + WIN_MULL / 2, WIN_Z[1], lambda x, y: wall_back(x, y) and not side_window(x, y), SX0, SX1, SY0, SY1)
slab(WIN_Z[1], SHELL_H, wall_back, SX0, SX1, SY0, SY1)
for hx, hy in HOLES:
    tube(hx, hy, SKIN, POST_W, 2.8, 1.45)
save("funhouse-shell.stl", mirror_x=True)   # mirrored: you see the bed side from the front


# =====================================================================
# Bahama shutters: separate parts (print in a second color, glue above each side window).
# Profile is louvered and tilted out from the wall; each one is extruded across the window.
# =====================================================================
def shutter_profile(hx, hy, s):
    """Mask for one shutter hinged at (hx, hy) on a wall whose outward direction is s (-1 or +1)."""
    a = math.radians(SHUTTER_ANGLE)
    dx, dy = s * math.sin(a), -math.cos(a)          # down the shutter, away from the wall
    px, py = s * math.cos(a), math.sin(a)           # out of the shutter's top face

    def mask(x, y):
        rx, ry = x - hx, y - hy
        along, across = rx * dx + ry * dy, rx * px + ry * py
        if 0.0 <= along <= SHUTTER_L:
            thick = 0.9 + 0.45 * ((along % 1.3) / 1.3)   # louver slats (sawtooth)
            if 0.0 <= across <= thick:
                return True
        out = (x - hx) * s                               # glue tab flat against the wall
        return -0.0 <= out <= 1.0 and -0.5 <= y - hy <= 2.5
    return mask


SHUTTERS = []      # (mask, bounds) in shell coordinates
for side, s, wx in (("left", -1, -OUT), ("right", 1, WB + OUT)):
    for y0, y1 in SIDE_WINDOWS[side]:
        hy = y1 + 1.0
        SHUTTERS.append((shutter_profile(wx, hy, s), (wx - 6.0, wx + 6.0, hy - 7.0, hy + 3.0)))

# placed version (render / reference only), mirrored like the shell
SH_Z = (WIN_Z[0] - 0.6, WIN_Z[1] + 0.6)
for m, (a, b, c, d) in SHUTTERS:
    slab(SH_Z[0], SH_Z[1], m, a, b, c, d)
save("preview-shutters-placed.stl", mirror_x=True)

# print layout: each profile flat on the bed, extruded up to the window width
for i, (m, (a, b, c, d)) in enumerate(SHUTTERS):
    ox, oy = i * 14.0 - a, -c
    slab(0.0, SH_Z[1] - SH_Z[0], (lambda mm, ox, oy: lambda x, y: mm(x - ox, y - oy))(m, ox, oy),
         a + ox, b + ox, c + oy, d + oy)
save("funhouse-shutters.stl")

# =====================================================================
# Frame: printed flat, posts up. z = height above the print bed.
# =====================================================================
T = 3.0
W = 82.0
FX, FY = (W - WB) / 2, 76.0          # FunHouse board origin on the frame
PX, PY = 5.0, 18.0                   # PMSA003I board origin (35.56 x 50.8)
SX, SY = W - 5.0 - 25.4, 18.0        # SCD-30 board origin, rotated 90 deg
HOLE_R, PAD_R = 1.45, 4.5           # 2.9 mm through-holes for the standoff threads
H = FY + HB + OUT + 0.5


FH_POSTS = [(FX + hx, FY + hy) for hx, hy in HOLES]
SENSOR_POSTS = [(PX + 2.5, PY + 2.5), (PX + 33.0, PY + 2.5), (PX + 2.8, PY + 48.3), (PX + 32.8, PY + 15.3)]
SENSOR_POSTS += [(SX + by, SY + bx) for bx, by in [(2.5, 2.5), (2.5, 22.9), (48.3, 2.5), (48.3, 22.9)]]
POSTS = FH_POSTS + SENSOR_POSTS


def frame(x, y):
    if any(math.hypot(x - px, y - py) <= HOLE_R for px, py in POSTS):
        return False                               # standoff through-hole
    if any(math.hypot(x - px, y - py) <= PAD_R for px, py in POSTS):
        return True                                # solid pad around each hole
    return frame_body(x, y)


def frame_body(x, y):
    if not (0 <= x <= W):
        return False
    if y <= 76.0:                                  # sensor "yard"
        if y <= 14.0 or x <= 6.0 or x >= W - 6.0 or 70.0 <= y:
            return True
        if abs(y - (PY + 2.5)) <= 3 or abs(y - (PY + 48.3)) <= 3:
            return True
        if abs(y - (PY + 15.3)) <= 3 and x <= 41.0:
            return True
        if abs(x - 41.0) <= 3:
            return True
    bx, by = x - FX, y - FY                         # house back
    if inside(bx, by, OUT) and not inside(bx, by, -3.0):
        return True
    if inside(bx, by, OUT) and (abs(by - 4.7) <= 3 or abs(by - 61.5) <= 3):
        return True
    # big window cross over the back opening: looks like a window, stays wide open for air
    if inside(bx, by, OUT) and 4.7 <= by and (abs(bx - WB / 2) <= 2.0 or abs(by - 33.1) <= 2.0):
        return True
    return False


slab(0.0, T, frame, 0.0, W, 0.0, H)
save("funhouse-frame.stl")

# =====================================================================
# Base: slot holds the frame upright
# =====================================================================
BW, LIP, GAP, DEPTH, BH = W + 10.0, 6.0, T + 0.6, 40.0, 15.0
box(0, 0, 0, BW, LIP, BH)
box(0, LIP, 0, BW, LIP + GAP, 3.0)
box(0, LIP + GAP, 0, BW, DEPTH, BH)
save("funhouse-base.stl")
