#!/usr/bin/env python3
"""Jaxlee Digital hinged storage box, sized for the Bambu A1 mini (180 x 180 mm bed).

Based on the box Sheehan liked (knuckle hinge on the back, separate bow-tie latch clips on
the front), scaled up and rebuilt parametric. Jaxlee Digital logo + name flush in the lid top, two colors.

Parts (no supports needed):
  jaxlee-box-body.stl        print upright (open side up).
  jaxlee-box-lid.stl         print top face DOWN. Flat top: no logo, no cutout.
  jaxlee-box-logo-badge.3mf  logo as its own piece, face up: backing + raised logo as 2 parts
                             (give the logo part the second color). Glue or tape it on the lid.
  jaxlee-box-logo-badge.stl  same badge, single color.
  jaxlee-box-clips.stl       4 bow-tie latch clips (2 used + 2 spares). Print flat.
  test-latch.stl             ~10 min: a pocket block + 1 clip. Print FIRST, tune CLIP_BUMP.
  test-hinge.stl             ~10 min: 2 hinge pieces. Pin = a length of 1.75 mm filament.

Hinge: snap-together, no pin. Set the lid straight down on the body and press over the hinge
until the cone pins click into their sockets. Lift straight up at the back to separate.
Pure Python (Pillow only for the logo). Parts are 2.5D slabs on a 0.25 mm grid.
"""
import math
import os
import struct

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO_PNG = os.path.join(HERE, "jaxlee-digital-512.png")          # swap in your own logo (any color on a light background)
if not os.path.exists(LOGO_PNG):
    LOGO_PNG = os.path.join(HERE, "..", "..", "jaxlee-site", "assets", "images", "brand", "jaxlee-digital-512.png")
RES = 0.25
BED = 180.0

# ---- size (outer body, mm) ----
W, D = 160.0, 120.0           # outer width (x) and depth (y), without pads / hinge
HB = 60.0                     # body height: floor to seam
HL = 25.0                     # lid height: seam to top
R_CORNER = 8.0
WALL, FLOOR, TOP = 2.4, 2.0, 2.0
SKIRT = 1.15                  # lid skirt = outer half of the wall; body lip = inner half
LIP_H, LIP_CLR = 3.0, 0.1     # alignment lip height, gap between skirt and lip

# ---- bow-tie latch (catalog #14) ----
CLIP_X = [-W / 4, W / 4]      # clip centers along the front
NECK, WING, LW = 7.0, 16.0, 12.0   # neck width at the seam, wing end width, wing length
CLIP_T = 4.2                  # clip thickness (2026-12-18: deeper, like the original box)
PAD_T, POCKET_D = 5.0, 4.6    # pad stands out 5.0; pocket 4.6 deep (all inside the pad)
PAD_W, PAD_L = WING + 8.0, LW + 8.0   # pad width; body pad length below the seam (room for the 45 deg chamfer)
PCLR = 0.15                   # pocket clearance per side
TINE, SLIT, SLIT_V0 = 1.6, 0.8, 2.5   # spring tines along each wing edge (9.5 mm long)
CLIP_BUMP = 0.1               # light press at the tine tips; the notches do the holding
TOOTH, TOOTH_V, TOOTH_L = 0.6, LW - 3.0, 1.2   # pocket-wall teeth that click into V-notches on the tines

# ---- knuckle hinge (catalog #15) ----
KR, KGAP = 4.0, 0.5           # knuckle radius, gap between back wall and knuckle
SNAP_R = 2.0                  # snap hinge: lid knuckles carry 45 deg cone pins, body knuckles cone sockets
SNAP_H = 0.8                  # cone length past the gap (pin tip radius SNAP_R - SNAP_H)
SOCK_D, SOCK_CLR = 0.9, 0.15  # socket depth and radial clearance
RAMP_T = 0.45                 # entry groove depth next to the socket (ramps to SNAP_H at the knuckle top)
NSEG, SEG_GAP = 7, 0.4
HINGE_SPAN = W - 2 * R_CORNER - 8.0
YC, ZC = D / 2 + KGAP + KR, HB  # hinge axis
S2 = math.sqrt(2.0)

# ---- logo ----
LOGO_W = 0.68 * min(W, D)     # artwork width on the lid
LOGO_D = 0.6                  # deboss depth (3 layers at 0.2)

assert W + 1 < BED and D + PAD_T + KGAP + 2 * KR + 1 < BED, "doesn't fit the A1 mini bed"
assert HB + LIP_H < BED and HL < BED

# =====================================================================
# mesh helpers
# =====================================================================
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


def zsteps(z0, z1, mask3, x0, x1, y0, y1, dz=0.2):
    """Slabs every dz for shapes that change with z (sampled at mid-height)."""
    n = max(1, int(round((z1 - z0) / dz)))
    for k in range(n):
        a, b = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        zm = (a + b) / 2
        slab(a, b, lambda x, y, zm=zm: mask3(x, y, zm), x0, x1, y0, y1)


def extrude_x(x0, x1, mask_yz, y0, y1, z0, z1):
    """Profile in (y, z) extruded along x (cyclic axis swap keeps normals outward)."""
    start = len(tris)
    slab(x0, x1, mask_yz, y0, y1, z0, z1)
    for k in range(start, len(tris)):
        tris[k] = tuple((p[2], p[0], p[1]) for p in tris[k])


def transform(start, fn):
    for k in range(start, len(tris)):
        tris[k] = tuple(fn(p) for p in tris[k])


def save_3mf(name, parts):
    """One object made of several parts (name, triangles), already aligned. Bambu Studio keeps
    them as parts of one object, so each part can get its own filament."""
    import zipfile
    res, comps, oid = [], [], 1
    for pname, ptris in parts:
        idx, verts, faces = {}, [], []
        for t in ptris:
            f = []
            for p in t:
                k = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
                if k not in idx:
                    idx[k] = len(verts)
                    verts.append(k)
                f.append(idx[k])
            if len(set(f)) == 3:
                faces.append(f)
        v = "".join('<vertex x="%g" y="%g" z="%g"/>' % k for k in verts)
        tr = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in faces)
        res.append('<object id="%d" type="model" name="%s"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object>' % (oid, pname, v, tr))
        comps.append('<component objectid="%d"/>' % oid)
        oid += 1
    res.append('<object id="%d" type="model" name="%s"><components>%s</components></object>' % (oid, name.rsplit(".", 1)[0], "".join(comps)))
    model = ('<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>%s</resources>'
             '<build><item objectid="%d"/></build></model>' % ("".join(res), oid))
    types = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(os.path.join(HERE, name), "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model)
    print("%-28s %d parts" % (name, len(parts)))


def save(name):
    path = os.path.join(HERE, name)
    with open(path, "wb") as f:
        f.write(name.encode().ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            u = [b[i] - a[i] for i in range(3)]
            v = [c[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            ln = math.sqrt(sum(k * k for k in n)) or 1.0
            f.write(struct.pack("<12fH", n[0] / ln, n[1] / ln, n[2] / ln, *a, *b, *c, 0))
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    size = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    print("%-28s %7d tris  %.1f x %.1f x %.1f mm" % (name, len(tris), *size))
    tris.clear()
    return size


# =====================================================================
# shapes (use coordinates: x right, y toward the BACK, z up; box centered on x/y)
# =====================================================================
def rrect(x, y, off=0.0):
    """Inside the outer rounded rectangle, inset by off."""
    hx, hy, r = W / 2 - off, D / 2 - off, max(R_CORNER - off, 0.01)
    ax, ay = abs(x), abs(y)
    if ax > hx or ay > hy:
        return False
    qx, qy = ax - (hx - r), ay - (hy - r)
    return qx <= 0 or qy <= 0 or qx * qx + qy * qy <= r * r


def clip_half(v):
    """Half-width of the clip outline at v (distance along the clip from the seam)."""
    return NECK / 2 + (WING - NECK) / 2 * min(abs(v), LW) / LW


def tooth(v):
    """Triangular tooth profile along the pocket wall (and matching notch on the clip)."""
    d = abs(abs(v) - TOOTH_V)
    return max(0.0, TOOTH * (1.0 - d / TOOTH_L))


def pocket(u, v, body_side):
    if abs(v) <= LW + PCLR and abs(u) <= clip_half(v) + PCLR - tooth(v):
        return True
    return body_side and abs(u) <= 3.0 and -LW - 2.5 <= v <= 0     # fingernail notch to pop the clip


def pad_mask(x, y, z, body_side):
    """Front pad (outside the wall, y < -D/2) with the latch pocket cut in."""
    for cx in CLIP_X:
        u = x - cx
        if abs(u) > PAD_W / 2:
            continue
        t = PAD_T if not body_side else min(PAD_T, z - (HB - PAD_L))   # 45 deg chamfer under the body pad
        if not -D / 2 - t <= y < -D / 2:
            return False
        if y < -D / 2 - PAD_T + POCKET_D and pocket(u, z - HB, body_side):
            return False
        return True
    return False


def body_shell(x, y, z):
    if z < FLOOR:
        return rrect(x, y)
    if z < HB:
        return rrect(x, y) and not rrect(x, y, WALL)
    return rrect(x, y, SKIRT + LIP_CLR) and not rrect(x, y, WALL)      # alignment lip


def hinge_segments():
    seg = (HINGE_SPAN - (NSEG - 1) * SEG_GAP) / NSEG
    return [(-HINGE_SPAN / 2 + i * (seg + SEG_GAP), -HINGE_SPAN / 2 + i * (seg + SEG_GAP) + seg) for i in range(NSEG)]


def knuckle(yy, zz, sign):
    """Knuckle profile. sign=-1: body (gusset below the axis), +1: lid (gusset above)."""
    dy, dz = yy - YC, (zz - ZC) * -sign       # flip so the gusset side is always dz < 0
    if dy * dy + dz * dz <= KR * KR:
        return True
    edge = KR / S2
    return D / 2 <= yy <= YC + edge and dz <= 0 and dz >= -edge - (YC + edge - yy)


def socket_hole(yy, zz, t):
    """Cone socket + ramped entry groove in a body knuckle end face, t mm deep from the face.
    The lid drops straight down: its pins ride the groove, cam the knuckles apart a little, click in."""
    dy, dz = yy - YC, zz - ZC
    r = SNAP_R + SOCK_CLR - t
    if t <= SOCK_D and dy * dy + dz * dz <= r * r:
        return True
    if abs(dy) > SNAP_R + SOCK_CLR or dz < 0 or t > SNAP_H:
        return False
    if t <= RAMP_T:
        return True
    return dz >= 2.2 + (t - RAMP_T) / (SNAP_H - RAMP_T) * (KR - 2.2)


def body_knuckle(a, b, left, right, step=0.1):
    """Body knuckle a..b. left/right: that end faces a lid knuckle and gets a socket."""
    y0, y1, z0, z1 = D / 2, YC + KR + 0.5, ZC - 12.0, ZC + KR + 0.5
    s, e = a + (SOCK_D if left else 0.0), b - (SOCK_D if right else 0.0)
    extrude_x(s, e, lambda yy, zz: knuckle(yy, zz, -1), y0, y1, z0, z1)
    n = int(round(SOCK_D / step))
    for k in range(n):
        t = (k + 0.5) * step
        if left:
            extrude_x(a + k * step, a + (k + 1) * step, lambda yy, zz, t=t: knuckle(yy, zz, -1) and not socket_hole(yy, zz, t), y0, y1, z0, z1)
        if right:
            extrude_x(b - (k + 1) * step, b - k * step, lambda yy, zz, t=t: knuckle(yy, zz, -1) and not socket_hole(yy, zz, t), y0, y1, z0, z1)


def lid_knuckle(a, b, step=0.1):
    """Lid knuckle a..b with a cone pin on each end face."""
    extrude_x(a, b, lambda yy, zz: knuckle(yy, zz, 1), D / 2, YC + KR + 0.5, ZC - KR - 0.5, ZC + 12.0)
    n = int(round((SEG_GAP + SNAP_H) / step))
    for k in range(n):
        s = (k + 0.5) * step
        r = SNAP_R if s <= SEG_GAP else SNAP_R - (s - SEG_GAP)
        circ = lambda yy, zz, r=r: (yy - YC) ** 2 + (zz - ZC) ** 2 <= r * r
        extrude_x(a - (k + 1) * step, a - k * step, circ, YC - SNAP_R - 0.5, YC + SNAP_R + 0.5, ZC - SNAP_R - 0.5, ZC + SNAP_R + 0.5)
        extrude_x(b + k * step, b + (k + 1) * step, circ, YC - SNAP_R - 0.5, YC + SNAP_R + 0.5, ZC - SNAP_R - 0.5, ZC + SNAP_R + 0.5)


def logo_mask():
    im = Image.open(LOGO_PNG).convert("RGB")
    w, h = im.size
    px = im.load()
    ink = [[(px[i, j][0] - px[i, j][2]) > 55 and px[i, j][0] > 120 for i in range(w)] for j in range(h)]
    xs = [i for j in range(h) for i in range(w) if ink[j][i]]
    ys = [j for j in range(h) for i in range(w) if ink[j][i]]
    i0, i1, j0, j1 = min(xs), max(xs), min(ys), max(ys)
    s = LOGO_W / (i1 - i0 + 1)               # mm per pixel
    ci, cj = (i0 + i1 + 1) / 2, (j0 + j1 + 1) / 2

    def m(x, y):                             # use coords on the lid top, readable from the front
        i, j = int(math.floor(ci + x / s)), int(math.floor(cj - y / s))
        return 0 <= i < w and 0 <= j < h and ink[j][i]
    return m, (i1 - i0 + 1) * s, (j1 - j0 + 1) * s


LOGO, LOGO_SW, LOGO_SH = logo_mask()
LZ = HB + HL                                  # lid top


def lid_shell(x, y, z, pocket=False):
    if z < HB + LIP_H:
        return rrect(x, y) and not rrect(x, y, SKIRT)
    if z < LZ - TOP:
        return rrect(x, y) and not rrect(x, y, WALL)
    if z < LZ - LOGO_D or not pocket:
        return rrect(x, y)
    return rrect(x, y) and not LOGO(x, y)


def to_print_lid(p):                          # flip the lid top-down (rotation about x, keeps normals)
    return (p[0], -p[1], LZ - p[2])


# ---- separate logo badge (Sheehan 2026-12-18: flat lid, logo as its own piece) ----
BADGE_BASE, BADGE_RAISE = 0.8, 1.0           # backing plate + raised logo, printed face up


def badge_backing():
    """Logo grown outward until every star and letter joins one piece; returns (mask, radius)."""
    x0, x1, y0, y1 = -LOGO_SW / 2 - 8, LOGO_SW / 2 + 8, -LOGO_SH / 2 - 8, LOGO_SH / 2 + 8
    nx, ny = int((x1 - x0) / RES), int((y1 - y0) / RES)
    ink = [[LOGO(x0 + (i + 0.5) * RES, y0 + (j + 0.5) * RES) for i in range(nx)] for j in range(ny)]
    INF = 1e9
    d = [[0.0 if ink[j][i] else INF for i in range(nx)] for j in range(ny)]
    r2 = math.sqrt(2.0)
    for j in range(ny):
        for i in range(nx):
            if d[j][i]:
                b = d[j][i]
                if i: b = min(b, d[j][i - 1] + 1)
                if j:
                    b = min(b, d[j - 1][i] + 1)
                    if i: b = min(b, d[j - 1][i - 1] + r2)
                    if i < nx - 1: b = min(b, d[j - 1][i + 1] + r2)
                d[j][i] = b
    for j in range(ny - 1, -1, -1):
        for i in range(nx - 1, -1, -1):
            if d[j][i]:
                b = d[j][i]
                if i < nx - 1: b = min(b, d[j][i + 1] + 1)
                if j < ny - 1:
                    b = min(b, d[j + 1][i] + 1)
                    if i < nx - 1: b = min(b, d[j + 1][i + 1] + r2)
                    if i: b = min(b, d[j + 1][i - 1] + r2)
                d[j][i] = b

    def pieces(rad):
        cells = rad / RES
        seen, count = set(), 0
        for j in range(ny):
            for i in range(nx):
                if d[j][i] <= cells and (i, j) not in seen:
                    count += 1
                    stack = [(i, j)]
                    seen.add((i, j))
                    while stack:
                        a, b = stack.pop()
                        for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            p, q = a + da, b + db
                            if 0 <= p < nx and 0 <= q < ny and (p, q) not in seen and d[q][p] <= cells:
                                seen.add((p, q))
                                stack.append((p, q))
        return count
    rad = next(r for r in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0) if pieces(r) == 1)

    def mask(x, y):
        i, j = int((x - x0) / RES), int((y - y0) / RES)
        return 0 <= i < nx and 0 <= j < ny and d[j][i] * RES <= rad
    return mask, rad, (x0, x1, y0, y1)

X0, X1, Y0, Y1 = -W / 2 - 0.5, W / 2 + 0.5, -D / 2 - 0.5, D / 2 + 0.5
PY0 = -D / 2 - PAD_T - 0.5


def build_body():
    slab(0.0, FLOOR, lambda x, y: body_shell(x, y, 0.0), X0, X1, Y0, Y1)
    slab(FLOOR, HB, lambda x, y: body_shell(x, y, FLOOR + 1), X0, X1, Y0, Y1)
    slab(HB, HB + LIP_H - 0.2, lambda x, y: body_shell(x, y, HB + 0.1), X0, X1, Y0, Y1)
    for cx in CLIP_X:
        zsteps(HB - PAD_L, HB, lambda x, y, z: pad_mask(x, y, z, True), cx - PAD_W / 2 - 0.5, cx + PAD_W / 2 + 0.5, PY0, -D / 2)
    for i, (a, b) in enumerate(hinge_segments()):
        if i % 2 == 0:
            body_knuckle(a, b, i > 0, i < NSEG - 1)


def build_lid(with_body=True, inlay=False, pocket=False):
    start = len(tris)
    if inlay:
        slab(LZ - LOGO_D, LZ, lambda x, y: rrect(x, y, 1.0) and LOGO(x, y), X0, X1, Y0, Y1)
    else:
        slab(HB, HB + LIP_H, lambda x, y: lid_shell(x, y, HB + 0.1), X0, X1, Y0, Y1)
        slab(HB + LIP_H, LZ - TOP, lambda x, y: lid_shell(x, y, HB + LIP_H + 0.1), X0, X1, Y0, Y1)
        slab(LZ - TOP, LZ - LOGO_D, lambda x, y: lid_shell(x, y, LZ - TOP + 0.1), X0, X1, Y0, Y1)
        slab(LZ - LOGO_D, LZ, lambda x, y: lid_shell(x, y, LZ - 0.1, pocket), X0, X1, Y0, Y1)
        for cx in CLIP_X:
            zsteps(HB, HB + LW + 0.4, lambda x, y, z: pad_mask(x, y, z, False), cx - PAD_W / 2 - 0.5, cx + PAD_W / 2 + 0.5, PY0, -D / 2)
            slab(HB + LW + 0.4, LZ, lambda x, y: pad_mask(x, y, LZ - 1, False), cx - PAD_W / 2 - 0.5, cx + PAD_W / 2 + 0.5, PY0, -D / 2)
        for i, (a, b) in enumerate(hinge_segments()):
            if i % 2 == 1:
                lid_knuckle(a, b)
    if not with_body:
        transform(start, to_print_lid)


def clip_mask(u, v):
    if abs(v) > LW:
        return False
    h = clip_half(v) - (tooth(v) + 0.15 if tooth(v) > 0 else 0.0)   # V-notch the teeth click into
    if abs(v) >= LW - 1.5:
        h += CLIP_BUMP                            # tine tips press lightly on the pocket walls
    if abs(u) > h:
        return False
    e = clip_half(v)                              # slit just inside each wing edge -> thin spring tine
    return not (abs(v) >= SLIT_V0 and e - TINE - SLIT <= abs(u) <= e - TINE)


def build_clip(ox, oy):
    slab(0.0, CLIP_T, lambda x, y: clip_mask(x - ox, y - oy), ox - WING / 2 - 1, ox + WING / 2 + 1, oy - LW - 1, oy + LW + 1)


def place_clips():
    """Clips seated in their pockets (render only)."""
    for cx in CLIP_X:
        start = len(tris)
        build_clip(0.0, 0.0)
        transform(start, lambda p, cx=cx: (cx + p[0], -D / 2 - (PAD_T - POCKET_D) - p[2] - (POCKET_D - CLIP_T), HB + p[1]))


if __name__ == "__main__":
    build_body()
    body = save("jaxlee-box-body.stl")
    build_lid(with_body=False)                       # flat top, no logo, no embossing
    lid = save("jaxlee-box-lid.stl")
    back, brad, (bx0, bx1, by0, by1) = badge_backing()
    slab(0.0, BADGE_BASE, back, bx0, bx1, by0, by1)
    base_part = list(tris)
    tris.clear()
    slab(BADGE_BASE, BADGE_BASE + BADGE_RAISE, LOGO, bx0, bx1, by0, by1)
    logo_part = list(tris)
    tris.clear()
    save_3mf("jaxlee-box-logo-badge.3mf", [("backing", base_part), ("logo", logo_part)])
    tris.extend(base_part + logo_part)
    save("jaxlee-box-logo-badge.stl")
    print("badge backing grows %.1f mm around the logo so it prints as one piece" % brad)
    for k in range(4):
        build_clip((k - 1.5) * (WING + 4), 0.0)
    save("jaxlee-box-clips.stl")
    for part in (body, lid):
        assert part[0] <= BED - 4 and part[1] <= BED - 4 and part[2] <= BED - 4, "part too big for the A1 mini"

    # ---- test-latch: block with a full pocket (body orientation) + one clip ----
    TW, TH = PAD_W, 2 * (LW + 5)
    def tblock(x, y, z):
        if not (-TW / 2 <= x <= TW / 2 and 0 <= y <= POCKET_D + 2.0):
            return False
        return not (y < POCKET_D and pocket(x, z - TH / 2, True))
    zsteps(0.0, TH, tblock, -TW / 2 - 0.5, TW / 2 + 0.5, -0.5, POCKET_D + 2.5)
    build_clip(TW / 2 + WING / 2 + 5, LW)
    save("test-latch.stl")

    # ---- test-hinge: short wall pieces with 3 knuckles (2 body-style, 1 lid-style) ----
    seg, gap = 8.0, SEG_GAP
    xs = [(-1.5 * seg - gap, -0.5 * seg - gap), (-0.5 * seg, 0.5 * seg), (0.5 * seg + gap, 1.5 * seg + gap)]
    def twall(x, y, z, lo, hi):
        return D / 2 - WALL <= y <= D / 2 and lo <= z <= hi
    slab(HB - 14, HB, lambda x, y: twall(x, y, 0, 0, 1), xs[0][0], xs[2][1], D / 2 - WALL, D / 2)
    slab(HB - 14, HB - 12, lambda x, y: True, xs[0][0], xs[2][1], D / 2 - 10, D / 2)            # foot
    body_knuckle(xs[0][0], xs[0][1], False, True)
    body_knuckle(xs[2][0], xs[2][1], True, False)
    start = len(tris)
    slab(HB, HB + 14, lambda x, y: True, xs[0][0], xs[2][1], D / 2 - WALL, D / 2)
    slab(HB + 12, HB + 14, lambda x, y: True, xs[0][0], xs[2][1], D / 2 - 10, D / 2 - WALL)
    lid_knuckle(xs[1][0], xs[1][1])
    transform(start, lambda p: (p[0], p[1] - 30.0, 2 * HB - p[2]))   # flip like the lid, set beside
    transform(0, lambda p: (p[0], p[1] - D / 2, p[2] - (HB - 14)))
    save("test-hinge.stl")

    print("logo %.1f x %.1f mm, hinge span %.1f mm, snap hinge (no pin)" % (LOGO_SW, LOGO_SH, HINGE_SPAN))
