#!/usr/bin/env python3
"""Preview renders for the Jaxlee box. Pure Python + Pillow.
Usage: python3 render.py  -> render-front.png, render-back.png, render-lid-top.png, render-open.png
"""
import math
import os

from PIL import Image

import generate as g

HERE = os.path.dirname(os.path.abspath(__file__))


def grab(fn):
    fn()
    out = list(g.tris)
    g.tris.clear()
    return out


def rot_open(mesh, deg):
    """Swing the lid open about the hinge axis (front goes up and back)."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    out = []
    for t in mesh:
        q = []
        for x, y, z in t:
            dy, dz = y - g.YC, z - g.ZC
            q.append((x, g.YC + dy * c + dz * s, g.ZC - dy * s + dz * c))
        out.append(tuple(q))
    return out


def render(name, parts, yaw, pitch, size=900, center=(0, 40, 0)):
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def view(p):   # world: x right, y back, z up -> camera: X right, Y up, Z depth
        x, y, z = p[0] - center[0], p[2] - center[1], p[1] - center[2]
        x, z = x * cy + z * sy, -x * sy + z * cy
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    light = (-0.4, 0.6, -0.7)
    ln = math.sqrt(sum(c * c for c in light))
    light = tuple(c / ln for c in light)
    tl = [([view(p) for p in t], col) for mesh, col in parts for t in mesh]
    xs = [p[0] for t, _ in tl for p in t]
    ys = [p[1] for t, _ in tl for p in t]
    scale = 0.9 * size / max(max(xs) - min(xs), max(ys) - min(ys))
    ox, oy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    zbuf = [[1e9] * size for _ in range(size)]
    img = Image.new("RGB", (size, size), (214, 232, 246))
    px = img.load()
    for t, color in tl:
        a, b, c = t
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        nl = math.sqrt(sum(k * k for k in n)) or 1.0
        n = tuple(k / nl for k in n)
        if n[2] > 0:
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
    CREAM, GREEN, PEACH = (240, 236, 222), (80, 100, 80), (214, 150, 120)
    body = grab(g.build_body)
    lid = grab(lambda: g.build_lid(with_body=True))
    inlay = grab(lambda: g.build_lid(with_body=True, inlay=True))
    clips = grab(g.place_clips)
    closed = [(body, CREAM), (lid, CREAM), (inlay, PEACH), (clips, GREEN)]
    render("render-front.png", closed, yaw=-25, pitch=-25)
    render("render-back.png", closed, yaw=180 + 30, pitch=-20)
    render("render-lid-top.png", [(lid, CREAM), (inlay, PEACH)], yaw=0, pitch=-89.9)
    render("render-open.png", [(body, CREAM), (rot_open(lid, 105), CREAM), (rot_open(inlay, 105), PEACH)], yaw=-30, pitch=-30)
