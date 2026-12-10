#!/usr/bin/env python3
"""House-shaped FunHouse enclosure for the aio-weather-lights project.

The FunHouse is the front of the house; the PMSA003I + SCD-30 live behind it, inside
the house, on the back wall. Stands on its own flat bottom (no base needed).

Parts (all print without supports on a Bambu A1 mini, 180 mm bed):
  funhouse-shell.stl     front + walls + roof. Print FACE DOWN (as exported).
                         0.8 mm skin over the 5 roof DotStars = light diffuser;
                         windows for the display, 3 buttons, light sensor/buzzer,
                         USB-C "garage", open "carport" on the left for the JST/STEMMA
                         cables; engraved solar panels (no chimney: Florida);
                         Florida-coastal trim: roof fascia + overhang, eave brackets,
                         entry pillars + louvered transom, side windows with mullions,
                         foundation vents along the bottom.
  funhouse-back.stl      back wall: both sensors mount on its inside face; open
                         window grid for airflow. Print flat.
  funhouse-shutters.stl  Bahama shutters, print in a second color, glue above the
                         side windows (glue tab goes against the wall).

Pure Python (no CAD libraries). Parts are 2.5D: stacked slabs whose outlines are
sampled on a 0.25 mm grid and merged into boxes, plus round tubes for posts.
Board geometry measured from Adafruit's CAD model (Adafruit_CAD_Parts/4985 Funhouse).
Hardware (from a standard M2.5 nylon standoff kit):
  FunHouse:  4x M2.5 x 10 mm screws from the front through the shell posts and the
             board, 4 nuts behind the board.
  Sensors:   8x M2.5 male-female standoffs 6 mm + 6 mm thread through the back wall,
             8 nuts on the outside, 8x M2.5 x 6 mm screws through the sensor boards.
             Sensors face forward (toward the FunHouse); chain the STEMMA QT cables inside.
  Back wall: 3x M2.5 x 10 mm screws into the 2.2 mm pilot holes in the shell bosses.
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
SHELL_H = 33.0                # front face to the back wall (room for the sensors behind the board)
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


USB_Z = 12.0                  # USB-C plug opening on the right wall, front part only
BOARD_BACK = 11.0             # deepest FunHouse part (board back + components)
WIN_ZS = [(15.0, 21.0), (24.5, 30.5)]    # two windows deep along each side
WIN_MULL = 0.8
SIDE_WINDOWS = {"left": [(51.5, 59.5)], "right": [(24.0, 32.0), (37.0, 45.0), (51.5, 59.5)]}
VENT_Z = (15.0, 30.0)                    # foundation vents in the bottom wall
VENTS_X = [(8.0, 16.0), (20.0, 26.5), (29.5, 36.0), (40.0, 48.0)]

# ---- back wall + sensors (front-view board coordinates, sensors face forward) ----
BACK_T = 3.0
SCD_O, PMSA_O = (2.54, 1.5), (2.54, 29.0)      # SCD-30 flat along the bottom, PMSA003I above it
SCD_HOLES = [(SCD_O[0] + bx, SCD_O[1] + by) for bx, by in [(2.5, 2.5), (2.5, 22.9), (48.3, 2.5), (48.3, 22.9)]]
PMSA_HOLES = [(PMSA_O[0] + 50.8 - by, PMSA_O[1] + bx)            # rotated 90 deg
              for bx, by in [(2.5, 2.5), (33.0, 2.5), (2.8, 48.3), (32.8, 15.3)]]
BACK_SCREWS = [(-0.4, 17.0), (WB + 0.4, 17.0), (WB / 2, 80.0)]   # into shell bosses
STANDOFF_L, SENSOR_PCB = 6.0, 1.6

# ---- bosses inside the shell for the back-wall screws (chamfered 45 deg, print without supports) ----
BOSS_Z = 12.0


def boss(x, y, z):
    if z < BOSS_Z:
        return False
    grow = z - BOSS_Z
    p = min(grow, 2.4)
    if abs(y - 17.0) <= 3.5 and (-CLEAR <= x <= -CLEAR + p or WB + CLEAR - p <= x <= WB + CLEAR):
        return True
    return abs(x - WB / 2) <= 4.0 and inside(x, y, CLEAR) and y >= max(76.5, 84.0 - grow)


def pilot(x, y):
    return any(math.hypot(x - sx, y - sy) <= 1.1 for sx, sy in BACK_SCREWS)


def side_window(x, y, z):
    side = "left" if x < 0 else "right" if x > WB else None
    if side is None:
        return False
    for z0, z1 in WIN_ZS:
        if z0 <= z <= z1 and abs(z - (z0 + z1) / 2) > WIN_MULL / 2:      # horizontal mullion
            for y0, y1 in SIDE_WINDOWS[side]:
                if y0 <= y <= y1 and abs(y - (y0 + y1) / 2) > WIN_MULL / 2:  # vertical mullion
                    return True
    return False


def vent(x, y, z):
    return y < -CLEAR and VENT_Z[0] <= z <= VENT_Z[1] and any(a <= x <= b for a, b in VENTS_X)


def wall(x, y, z):
    if x >= 45.0 and 7.0 <= y <= 17.0 and z < USB_Z:            # USB-C plug
        return False
    if x <= 10.0 and 7.0 <= y <= 48.5 and z >= PORT_W:            # JST/STEMMA "carport"
        return False
    if side_window(x, y, z) or vent(x, y, z):
        return False
    return outline(x, y) and not inside(x, y, CLEAR)


def shell_mask(x, y, z):
    if z < ENGRAVE:
        return (front(x, y) or corbel(x, y)) and not front_engrave(x, y)
    if z < SKIN_THIN:
        return front(x, y) or corbel(x, y)
    if z < SKIN:
        return (front(x, y) and not led_pocket(x, y)) or corbel(x, y)
    solid = wall(x, y, z) or (z < CORBEL_Z and corbel(x, y)) or boss(x, y, z)
    return solid and not pilot(x, y)


SX0, SX1 = -OUT - EAVE_X - 0.5, WB + OUT + EAVE_X + 0.5
SY0, SY1 = -OUT - 0.5, HB + OUT + EAVE_T + 4.0
zs = {0.0, ENGRAVE, SKIN_THIN, SKIN, CORBEL_Z, PORT_W, USB_Z, VENT_Z[0], VENT_Z[1], SHELL_H}
zs |= {BOSS_Z + 0.5 * i for i in range(16)}
for z0, z1 in WIN_ZS:
    m = (z0 + z1) / 2
    zs |= {z0, z1, m - WIN_MULL / 2, m + WIN_MULL / 2}
zs = sorted(zs)
for z0, z1 in zip(zs, zs[1:]):
    zm = (z0 + z1) / 2
    slab(z0, z1, lambda x, y, zm=zm: shell_mask(x, y, zm), SX0, SX1, SY0, SY1)
for hx, hy in HOLES:
    tube(hx, hy, SKIN, POST_W, 2.8, 1.45)
save("funhouse-shell.stl", mirror_x=True)   # mirrored: you see the bed side from the front


# =====================================================================
# Back wall: flat plate, house outline, window grid for air, sensor + screw holes.
# =====================================================================
GRID_ROWS = [4.0, 24.4, 31.65, 46.5, 61.9]
GRID_COLS = [5.04, WB / 2, 50.84]


def back(x, y):
    if not inside(x, y, OUT):
        return False
    holes = SCD_HOLES + PMSA_HOLES + BACK_SCREWS
    if any(math.hypot(x - hx, y - hy) <= 1.45 for hx, hy in holes):
        return False
    if any(math.hypot(x - hx, y - hy) <= 4.5 for hx, hy in holes):
        return True
    if not inside(x, y, -0.4):                     # 3 mm border
        return True
    return any(abs(y - r) <= 1.5 for r in GRID_ROWS) or any(abs(x - c) <= 1.5 for c in GRID_COLS)


slab(0.0, BACK_T, back, -OUT - 0.5, WB + OUT + 0.5, -OUT - 0.5, HB + OUT + 0.5)
save("funhouse-back.stl")

# sensors (render / fit check only): PCB + sensor body, true depth from the front face
pcb_z = SHELL_H - STANDOFF_L - SENSOR_PCB
box(SCD_O[0], SCD_O[1], pcb_z, SCD_O[0] + 50.8, SCD_O[1] + 25.4, pcb_z + SENSOR_PCB)
box(WB / 2 - 17.5, SCD_O[1] + 1.2, pcb_z - 7.0, WB / 2 + 17.5, SCD_O[1] + 24.2, pcb_z)
box(PMSA_O[0], PMSA_O[1], pcb_z, PMSA_O[0] + 50.8, PMSA_O[1] + 35.56, pcb_z + SENSOR_PCB)
box(WB / 2 - 19.0, PMSA_O[1] + 0.3, pcb_z - 12.0, WB / 2 + 19.0, PMSA_O[1] + 35.3, pcb_z)
assert pcb_z - 12.0 > BOARD_BACK + 1.0, "PMSA003I would hit the FunHouse"
save("preview-sensors.stl")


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
        return 0.0 <= out <= 1.0 and -0.5 <= y - hy <= 2.5
    return mask


SHUTTERS = []      # (mask, xy bounds, z band) in shell coordinates
for side, s, wx in (("left", -1, -OUT), ("right", 1, WB + OUT)):
    for y0, y1 in SIDE_WINDOWS[side]:
        for z0, z1 in WIN_ZS:
            hy = y1 + 1.0
            SHUTTERS.append((shutter_profile(wx, hy, s), (wx - 6.0, wx + 6.0, hy - 7.0, hy + 3.0),
                             (z0 - 0.6, z1 + 0.6)))

for m, (a, b, c, d), (z0, z1) in SHUTTERS:      # placed version (render only), mirrored like the shell
    slab(z0, z1, m, a, b, c, d)
save("preview-shutters-placed.stl", mirror_x=True)

for i, (m, (a, b, c, d), (z0, z1)) in enumerate(SHUTTERS):   # print layout: flat, 2 rows
    ox, oy = (i % 4) * 14.0 - a, (i // 4) * 12.0 - c
    slab(0.0, z1 - z0, (lambda mm, ox, oy: lambda x, y: mm(x - ox, y - oy))(m, ox, oy),
         a + ox, b + ox, c + oy, d + oy)
save("funhouse-shutters.stl")
