#!/usr/bin/env python3
"""Render the assembled house (shell + shutters + back wall + sensors) to PNGs. Pure Python + Pillow.

World axes: X right, Y up, Z toward the back (front face of the shell at Z=0).
Usage: python3 render.py   -> render-front-left.png, render-front-right.png, render-back.png
"""
import math
import os
import struct
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CLIP = "clip" in sys.argv[1:]       # python3 render.py clip -> renders the clip version
SUF = "-clip" if CLIP else ""
SHELL_H = 20.0
ZT = 22.4 + 1.2                      # clip back: assembled z = ZT - printed z
WB = 55.88


def load(name):
    with open(os.path.join(HERE, name), "rb") as f:
        data = f.read()
    n = struct.unpack_from("<I", data, 80)[0]
    out = []
    for i in range(n):
        v = struct.unpack_from("<12f", data, 84 + 50 * i)
        out.append((v[3:6], v[6:9], v[9:12]))
    return out


def unmirror(name):
    # shell + shutters were exported mirrored in X (printed face down); undo that
    return [tuple((-p[0], p[1], p[2]) for p in t) for t in load(name)]


def parts(with_back=True):
    if CLIP:
        back = [tuple((p[0], p[1], ZT - p[2]) for p in t) for t in load("funhouse-back-clip.stl")]
    else:
        back = [tuple((p[0], p[1], SHELL_H + p[2]) for p in t) for t in load("funhouse-back.stl")]
    out = [(unmirror("funhouse-shell%s.stl" % SUF), (240, 240, 234)),
           (load("preview-shutters-placed.stl"), (85, 120, 155)),
           (load("preview-caps-placed%s.stl" % SUF), (200, 204, 214)),
           (load("preview-sensors%s.stl" % SUF), (45, 45, 50))]
    return out + [(back, (150, 190, 150))] if with_back else out


def render(name, yaw, pitch, size=800, parts=parts):
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def view(p):
        x, y, z = p[0] - 0.0, p[1] - 45.0, p[2] - 11.0
        x, z = x * cy + z * sy, -x * sy + z * cy          # yaw around Y
        y, z = y * cp - z * sp, y * sp + z * cp           # pitch around X
        return x, y, z

    light = (-0.4, 0.6, -0.7)
    ln = math.sqrt(sum(c * c for c in light))
    light = tuple(c / ln for c in light)
    tris = []
    for mesh, color in parts():
        for t in mesh:
            tris.append(([view(p) for p in t], color))
    xs = [p[0] for t, _ in tris for p in t]
    ys = [p[1] for t, _ in tris for p in t]
    scale = 0.9 * size / max(max(xs) - min(xs), max(ys) - min(ys))
    ox, oy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    zbuf = [[1e9] * size for _ in range(size)]
    img = Image.new("RGB", (size, size), (214, 232, 246))
    px = img.load()
    for t, color in tris:
        a, b, c = t
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        nl = math.sqrt(sum(k * k for k in n)) or 1.0
        n = tuple(k / nl for k in n)
        if n[2] > 0:          # flip so the normal faces the camera (camera looks toward +Z)
            n = tuple(-k for k in n)
        shade = 0.35 + 0.65 * max(0.0, sum(n[i] * light[i] for i in range(3)))
        col = tuple(int(ch * shade) for ch in color)
        P = [((p[0] - ox) * scale + size / 2, size / 2 - (p[1] - oy) * scale, p[2]) for p in t]
        x0 = max(0, int(min(p[0] for p in P))); x1 = min(size - 1, int(max(p[0] for p in P)) + 1)
        y0 = max(0, int(min(p[1] for p in P))); y1 = min(size - 1, int(max(p[1] for p in P)) + 1)
        (ax, ay, az), (bx, by, bz), (cx, cy2, cz) = P
        den = (by - cy2) * (ax - cx) + (cx - bx) * (ay - cy2)
        if abs(den) < 1e-9:
            continue
        for yy in range(y0, y1 + 1):
            py = yy + 0.5
            zrow = zbuf[yy]
            for xx in range(x0, x1 + 1):
                pxx = xx + 0.5
                w0 = ((by - cy2) * (pxx - cx) + (cx - bx) * (py - cy2)) / den
                w1 = ((cy2 - ay) * (pxx - cx) + (ax - cx) * (py - cy2)) / den
                w2 = 1 - w0 - w1
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6:
                    continue
                z = w0 * az + w1 * bz + w2 * cz
                if z < zrow[xx]:
                    zrow[xx] = z
                    px[xx, yy] = col
    img.save(os.path.join(HERE, name))
    print("saved", name)


if __name__ == "__main__" and CLIP:
    render("render-front-clip.png", yaw=12, pitch=-10)
    render("render-back-clip.png", yaw=180 + 30, pitch=-18)
    render("render-back-open-clip.png", yaw=180 + 20, pitch=-12, parts=lambda: parts(False))
    render("render-plate-clip.png", yaw=0, pitch=-89.9, parts=lambda: [(load("funhouse-back-clip.stl"), (150, 190, 150))])
    render("render-test-clip.png", yaw=0, pitch=-60, parts=lambda: [(load("clip-test.stl"), (150, 190, 150))])
elif __name__ == "__main__":
    render("render-front.png", yaw=12, pitch=-10)
    render("render-front-right.png", yaw=-35, pitch=-18)
    render("render-back.png", yaw=180 + 30, pitch=-18)
