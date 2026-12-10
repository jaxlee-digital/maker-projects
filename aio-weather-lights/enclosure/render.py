#!/usr/bin/env python3
"""Render the assembled house (shell + frame + base) to PNGs. Pure Python + Pillow.

World axes: X right, Y up, Z toward the back (front face of the shell at Z=0).
Usage: python3 render.py   -> render-front-left.png, render-front-right.png, render-back.png
"""
import math
import os
import struct

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHELL_H, T = 16.6, 3.0
W, WB = 82.0, 55.88
FX, FY = (W - WB) / 2, 76.0          # FunHouse origin on the frame (matches generate.py)
BW, LIP, GAP, BH = W + 10.0, 6.0, T + 0.6, 15.0


def load(name):
    with open(os.path.join(HERE, name), "rb") as f:
        data = f.read()
    n = struct.unpack_from("<I", data, 80)[0]
    out = []
    for i in range(n):
        v = struct.unpack_from("<12f", data, 84 + 50 * i)
        out.append((v[3:6], v[6:9], v[9:12]))
    return out


def parts():
    # shell was exported mirrored in X (printed face down); undo that, then shift onto the frame
    shell = [tuple((-p[0] + FX, p[1] + FY, p[2]) for p in t) for t in load("funhouse-shell.stl")]
    # frame is printed flat; standing up it sits right behind the shell
    frame = [tuple((p[0], p[1], SHELL_H + p[2]) for p in t) for t in load("funhouse-frame.stl")]
    # base: its Y is depth, its Z is height; slot floor is 3 mm up and holds the frame
    bz = SHELL_H - LIP - 0.3
    base = [tuple((p[0] - 5.0, p[2] - 3.0, p[1] + bz) for p in t) for t in load("funhouse-base.stl")]
    shutters = [tuple((-p[0] + FX, p[1] + FY, p[2]) for p in t) for t in load("preview-shutters-placed.stl")]
    return [(shell, (240, 240, 234)), (shutters, (85, 120, 155)),
            (frame, (200, 200, 206)), (base, (120, 120, 130))]


def render(name, yaw, pitch, size=800):
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def view(p):
        x, y, z = p[0] - W / 2, p[1] - 90.0, p[2] - 10.0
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


if __name__ == "__main__":
    render("render-front-left.png", yaw=35, pitch=-18)
    render("render-front-right.png", yaw=-35, pitch=-18)
    render("render-back.png", yaw=180 + 30, pitch=-18)
