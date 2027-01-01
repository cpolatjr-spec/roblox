"""The cast of "In This Town, One of Us Is an ALIEN": a hill town of lemon growers. Embroidered vests, puffed white sleeves,
short capes with star clasps, star buttons, knee breeches, striped socks. The hero wears a long hunter coat and brass goggles.

Run: .venv/bin/python blender/build_alien_cast.py [names]  -> assets/al_<hero|sister|mom|baker|teacher|grandpa|doctor|baby|folka|folkb>.glb
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import samurai as Z  # noqa: E402
from clothes import SIDES, m, star  # noqa: E402

PI = math.pi
X90 = (PI / 2, 0, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
LEMON, LEAF, CREAM, GOLD = "#ffd83a", "#4f8a3a", "#efe6d2", "#f0b43c"


# ---------- hair for this film ----------
def anime_stardust(h):
    """The hero: soft pointed tufts pushed up by the goggles, tips turning outwards like a star, a messy fringe."""
    line = H.hairline(0.40, -0.04, -0.46)
    h.cap(line, off=0.07)
    H.sides(h, 0.10, line, w=0.36, sw=0.10)
    for az, s0, d, ln, w in ((-1.15, 0.36, (-1.0, 0.25, 0.55), 0.66, 0.50), (1.15, 0.36, (1.0, 0.25, 0.55), 0.66, 0.50), (-0.6, 0.24, (-0.6, 0.35, 0.95), 0.66, 0.50), (0.6, 0.24, (0.6, 0.35, 0.95), 0.62, 0.50), (0.0, 0.12, (0.05, 0.2, 1.0), 0.62, 0.52),
                              (-1.9, 0.42, (-1.0, -0.4, 0.35), 0.70, 0.52), (1.9, 0.42, (1.0, -0.4, 0.35), 0.70, 0.52), (-2.6, 0.38, (-0.6, -0.9, 0.55), 0.72, 0.54), (2.6, 0.38, (0.6, -0.9, 0.55), 0.72, 0.54), (3.14, 0.32, (0, -1.0, 0.7), 0.74, 0.54),
                              (-2.3, 0.60, (-0.8, -0.8, -0.15), 0.56, 0.48), (2.3, 0.60, (0.8, -0.8, -0.15), 0.56, 0.48), (3.14, 0.62, (0, -1.0, -0.15), 0.56, 0.50), (3.14, 0.10, (0.0, -0.5, 1.0), 0.66, 0.52)):
        h.spike(az, s0, d, ln, w, bend=(0.10 * d[0], 0, -0.22), th=w * 0.55)
    h.bangs(((-0.35, -1.02, -0.06, 0.32), (-0.20, -0.66, 0.12, 0.34), (-0.12, -0.26, 0.05, 0.34), (0.02, 0.10, 0.17, 0.30), (0.18, 0.46, 0.06, 0.34), (0.38, 0.98, -0.06, 0.32)))


def anime_breeze(h):
    """The sister: two low bushy tails that swing out like lemon branches, a short curved fringe."""
    line = H.hairline(0.38, -0.14, -0.50)
    h.cap(line, off=0.08)
    H.sides(h, 0.00, line, w=0.36, sw=0.16)
    for i in range(9):
        az = PI + (i - 4) * 0.30
        h.over(az, 0.14, H.z_to_s(-0.42), 0.11, 0.06, sw=0.05 * (i - 4), lift=0.10, w=0.40)
    for s in (1, -1):
        for d, ln in (((1.0, -0.25, 0.10), 0.95), ((0.9, -0.35, -0.35), 1.05), ((0.8, -0.1, -0.75), 1.0), ((1.0, 0.05, -0.2), 0.80)):
            h.spike(1.95 * s, 0.56, (d[0] * s, d[1], d[2]), ln, 0.46, bend=(0.15 * s, 0, -0.45), th=0.28)
    h.bangs(((-0.10, -0.95, 0.00, 0.34), (-0.05, -0.55, 0.13, 0.36), (0.0, -0.15, 0.17, 0.34), (0.05, 0.28, 0.16, 0.34), (0.10, 0.66, 0.10, 0.36), (0.15, 1.0, -0.02, 0.32)))
    H.ahoge(h)


H.STYLES.update(anime_stardust=anime_stardust, anime_breeze=anime_breeze)


# ---------- small parts ----------
def sprig(b, p, r, bone="Torso", y=-1, flip=1, th=1.0):
    """Embroidery: a curved lemon branch with leaves, two lemons and a white flower."""
    st, le, lm, wh = m("cloth", "#3c6a34", 0.7), m("cloth", LEAF, 0.7), m("cloth", LEMON, 0.6), m("cloth", "#ffffff", 0.7)
    t = np.linspace(0, 1, 14)
    x, z = p[0] + flip * r * (0.55 * np.sin(t * 2.6) - 0.1), p[2] + r * (t * 2 - 1)
    Z.tube(b, np.stack([x, np.full(14, p[1]), z], -1), 0.05 * r * 1.6, st, bone, seg=6, flat=0.6)
    for k, i in enumerate((2, 4, 6, 8, 10, 12)):
        s = 1 if k % 2 else -1
        b.sphere((x[i] + s * 0.26 * r, p[1], z[i] + 0.10 * r), 0.24 * r, le, bone, scale=(1, 0.25 * th, 0.42), rot=(0, -s * 0.6, 0), seg=10)
    for i, s in ((3, 1), (9, -1)):
        b.sphere((x[i] + s * 0.34 * r, p[1] + y * 0.012, z[i] - 0.20 * r), 0.22 * r, lm, bone, scale=(0.85, 0.30 * th, 1.15), seg=12)
    for k in range(5):
        a = 2 * PI * k / 5
        b.sphere((x[-1] + math.sin(a) * 0.13 * r, p[1], z[-1] + math.cos(a) * 0.13 * r), 0.10 * r, wh, bone, scale=(1, 0.3 * th, 1), seg=8)
    b.sphere((x[-1], p[1] + y * 0.01, z[-1]), 0.07 * r, lm, bone, seg=8)


def stitches(b, pts, mt, bone, r=0.028):
    for q in pts:
        b.sphere(q, r, mt, bone, scale=(1, 0.7, 1), seg=6)


def lemon(b, p, r, bone, rot=(0, 0, 0), leaf=True):
    b.sphere(p, r, m("gloss", LEMON, 0.35), bone, scale=(0.82, 0.82, 1.0), seg=14, rot=rot)
    b.sphere((p[0], p[1], p[2] - r * 1.02), r * 0.22, m("gloss", LEMON, 0.35), bone, seg=8)
    if leaf:
        b.sphere((p[0] + r * 0.5, p[1], p[2] + r * 1.1), r * 0.55, m("cloth", LEAF, 0.7), bone, scale=(1, 0.5, 0.25), seg=10, rot=(0, -0.4, 0))


def buttons(b, n=4, z0=2.55, dz=0.32, y=-0.60, x=0.0, r=0.085, col=GOLD):
    mt = m("metal", col, 0.28, 1.0)
    for k in range(n):
        b.cyl((x, y + 0.01, z0 + dz * k), r * 0.75, 0.03, mt, "Torso", rot=X90, seg=14)
        star(b, (x, y - 0.015, z0 + dz * k), r, mt)


def shirt(b, col, cuff, skin):
    """White shirt with big puffed sleeves, gathered at a stitched cuff, and a ruffled collar."""
    sh, cu, st = m("cloth", col, 0.9), m("cloth", cuff, 0.8), m("cloth", LEMON, 0.7)
    b.box((0, 0, 3.0), (2.0, 1.04, 2.0), sh, "Torso", bevel=0.10, seg=4)
    for i in range(18):
        a = 2 * PI * i / 18
        b.sphere((math.sin(a) * 0.60, -math.cos(a) * 0.50, 4.03 + 0.02 * (-1) ** i), 0.13, sh, "Torso", scale=(1, 1, 0.7), seg=8)
    for s, arm, _ in SIDES:
        x = 1.5 * s

        def fn(u, v, x=x):
            a = 2 * PI * u
            q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
            k = 0.52 + 0.17 * math.sin(PI * min(1, v * 1.02)) ** 0.7 + 0.022 * math.sin(a * 13) * math.sin(PI * v)
            return (x + math.sin(a) * q * k, -math.cos(a) * q * k, 4.02 - 1.42 * v)
        F.sheet(b, fn, 52, 14, sh, arm, th=0.05)
        b.sphere((x, 0, 3.93), 0.56, sh, arm, scale=(1, 1, 0.45), seg=18)
        b.box((x, 0, 2.55), (1.10, 1.10, 0.24), cu, arm, bevel=0.06)
        stitches(b, [(x + dx, y, 2.55 + 0.05 * (-1) ** k) for y in (-0.56, 0.56) for k, dx in enumerate(np.linspace(-0.42, 0.42, 7))], st, arm)
        b.box((x, 0, 2.28), (0.88, 0.88, 0.62), skin, arm, bevel=0.12, seg=4)


def vest(b, main, edge, sprigs=True, back=True, kind="cloth"):
    mt, ed, st = m(kind, main, 0.85), m("cloth", edge, 0.8), m("cloth", LEMON, 0.7)
    for s in (1, -1):
        b.box((0.60 * s, 0, 3.02), (0.92, 1.16, 1.84), mt, "Torso", bevel=0.09, seg=4)
        b.box((0.175 * s, -0.585, 2.92), (0.07, 0.05, 1.62), ed, "Torso", bevel=0.02)
        b.box((0.36 * s, -0.575, 3.72), (0.10, 0.06, 0.50), ed, "Torso", bevel=0.02, rot=(0, 0.62 * s, 0))
        stitches(b, [(0.26 * s, -0.592, z) for z in np.linspace(2.2, 3.45, 11)], st, "Torso", 0.020)
        if sprigs:
            sprig(b, (0.62 * s, -0.590, 3.0), 0.55, flip=-s)
    b.box((0, 0.30, 3.02), (1.0, 0.56, 1.84), mt, "Torso", bevel=0.05)
    b.box((0, 0, 2.12), (2.14, 1.20, 0.10), ed, "Torso", bevel=0.03)
    if back:
        sprig(b, (0.05, 0.595, 3.05), 0.80, y=1)
        sprig(b, (-0.45, 0.595, 2.95), 0.50, y=1, flip=-1)


def cape(b, main, lining, hem, drop=1.15, clasp=GOLD, full=0.80):
    """A short cape over back and shoulders, stars along the hem, a star clasp under the chin."""
    def fn(v0, v1, off):
        def f(u, v):
            v = v0 + (v1 - v0) * v
            a = PI + (u * 2 - 1) * PI * full
            q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
            k = min(1, v * 3.0)
            fold = 1 + 0.045 * v * math.sin(a * 12)
            rx, ry = (0.66 + 1.50 * k + 0.16 * v + off), (0.50 + 0.18 * k + 0.24 * v + off)
            return (math.sin(a) * q * rx * fold, -math.cos(a) * q * ry * fold, 4.17 - 0.10 * k ** 2 - drop * max(0, v - 0.22) / 0.78)
        return f
    F.sheet(b, fn(0, 1, 0), 72, 14, m("cloth", main, 0.88), th=0.05)
    F.sheet(b, fn(0.05, 0.98, -0.045), 60, 8, m("canvas", lining, 0.9), th=0.02)
    F.sheet(b, fn(0.88, 0.985, 0.012), 72, 2, m("cloth", hem, 0.8), th=0.07)
    g, w = m("metal", clasp, 0.28, 1.0), m("cloth", "#fff6dc", 0.7)
    f = fn(0, 1, 0.035)
    for i in range(13):
        u = 0.06 + 0.88 * i / 12
        p = f(u, 0.72 if i % 2 else 0.62)
        b.sphere(p, 0.055 if i % 2 else 0.085, w, "Torso", scale=(1, 1, 1), seg=6)
    for s in (1, -1):
        b.sphere((0.50 * s, -0.60, 4.02), 0.11, g, "Torso", seg=12)
        Z.tube(b, [(0.50 * s, -0.62, 4.02), (0.25 * s, -0.70, 3.93), (0, -0.72, 3.90)], 0.035, g, "Torso", seg=6)
    star(b, (0, -0.74, 3.90), 0.17, g)


def breeches(b, main, sock, stripe, shoe, buckle=GOLD):
    mt, so, sr, sh, bu, dk = m("cloth", main, 0.88), m("knit", sock, 0.95), m("knit", stripe, 0.95), m("leather", shoe, 0.4), m("metal", buckle, 0.3, 1.0), m("plain", "#1c1512", 0.8)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, 0, 1.56), (1.02, 1.04, 0.98), mt, leg, bevel=0.12, seg=4)
        b.box((x, 0, 1.08), (0.96, 0.98, 0.16), sr, leg, bevel=0.05)
        b.cyl((x + 0.36 * s, -0.50, 1.08), 0.07, 0.05, bu, leg, rot=X90, seg=12)
        b.box((x, 0, 0.74), (0.86, 0.88, 0.80), so, leg, bevel=0.10, seg=4)
        for k in range(3):
            b.box((x, 0, 0.55 + 0.20 * k), (0.875, 0.895, 0.08), sr, leg, bevel=0.03)
        b.box((x, -0.10, 0.06), (0.98, 1.22, 0.12), dk, leg, bevel=0.03)
        b.box((x, -0.06, 0.24), (0.94, 1.12, 0.30), sh, leg, bevel=0.12, seg=4)
        b.sphere((x, -0.46, 0.20), 0.42, sh, leg, scale=(1.04, 0.66, 0.50), seg=18)
        b.box((x, -0.40, 0.42), (0.36, 0.06, 0.26), bu, leg, bevel=0.03, rot=(-0.6, 0, 0))
        b.box((x, -0.43, 0.43), (0.20, 0.06, 0.13), sh, leg, bevel=0.02, rot=(-0.6, 0, 0))


def gown(b, main, hem, bottom=0.55, flare=0.42):
    """A full skirt with a stitched border: lemons and leaves run around it."""
    F.skirt(b, main, 2.16, bottom, x=0.56, y=0.57, flare=flare)
    he, st, lm, le = m("cloth", hem, 0.85), m("cloth", "#ffffff", 0.8), m("cloth", LEMON, 0.6), m("cloth", LEAF, 0.7)
    for s, _, leg in SIDES:
        def fn(v0, v1, off, s=s):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = 2 * PI * u
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                k = 1 + flare * v + 0.05 * v * math.sin(a * 9 + s)
                return (0.52 * s + math.sin(a) * q * (0.56 + off) * k, -math.cos(a) * q * (0.57 + off) * k, 2.16 + (bottom - 2.16) * v)
            return f
        F.sheet(b, fn(0.74, 0.985, 0.014), 48, 3, he, leg, th=0.07)
        f = fn(0, 1, 0.055)
        for i in range(14):
            p = f(i / 14, 0.86)
            b.sphere(p, 0.085, lm if i % 2 else le, leg, scale=(1, 1, 1.15 if i % 2 else 0.6), seg=8)
            b.sphere(f(i / 14 + 0.035, 0.72), 0.03, st, leg, seg=6)
        b.box((0.5 * s, -0.08, 0.20), (0.90, 1.12, 0.36), m("leather", "#5a3222", 0.4), leg, bevel=0.13, seg=4)
        b.box((0.5 * s, 0, 0.60), (0.80, 0.82, 0.60), m("knit", CREAM, 0.95), leg, bevel=0.1)


def sash(b, col, knot, z=2.24):
    mt, k = m("cloth", col, 0.8), m("cloth", knot, 0.8)
    b.box((0, 0, z), (2.20, 1.26, 0.34), mt, "Torso", bevel=0.08, seg=4)
    for q in (-0.10, 0.0, 0.10):
        b.box((0, 0, z + q), (2.225, 1.285, 0.028), k, "Torso", bevel=0.01)


# ---------- the cast ----------
def hero(b, skin, rig=None):
    """The alien hunter: a long teal leather coat far too serious for his age, lemon yellow lining, harness, brass goggles, two strands with a light."""
    TEAL, DARK = "#1f6470", "#123c48"
    shirt(b, "#f2ead8", DARK, skin)
    co, dk, li, br, bs = m("leather", TEAL, 0.5), m("leather", DARK, 0.5), m("cloth", "#ffc82e", 0.8), m("leather", "#6a3c20", 0.45), m("metal", "#e0a040", 0.26, 1.0)
    for s in (1, -1):
        b.box((0.66 * s, 0, 3.02), (0.86, 1.18, 1.96), co, "Torso", bevel=0.10, seg=4)
        b.box((0.38 * s, -0.63, 3.42), (0.40, 0.07, 1.02), li, "Torso", bevel=0.03, rot=(0, 0.26 * s, 0))
        b.box((0.24 * s, -0.625, 2.62), (0.06, 0.05, 0.96), dk, "Torso", bevel=0.02)
        b.box((0.72 * s, -0.625, 2.72), (0.46, 0.06, 0.12), dk, "Torso", bevel=0.03)
        b.cyl((0.72 * s, -0.655, 2.70), 0.05, 0.04, bs, "Torso", rot=X90, seg=12)
    b.box((0, 0.34, 3.02), (1.1, 0.50, 1.96), co, "Torso", bevel=0.06)
    star(b, (0, 0.625, 3.25), 0.52, m("cloth", "#ffc82e", 0.7), y=-1)
    Z.tube(b, [(math.sin(a) * 0.70, 0.63, 3.25 + math.cos(a) * 0.70) for a in np.linspace(0, 2 * PI, 40)], 0.035, m("cloth", "#ffc82e", 0.7), "Torso", seg=6)

    def col(off, v1=1):                                                                 # collar, turned up
        def f(u, v):
            a, v = PI * (0.20 + 1.60 * u), v * v1
            r = 0.86 + 0.22 * v + off
            return (math.sin(a) * r, -math.cos(a) * r * 0.72 + 0.03, 3.90 + 0.52 * v * (0.72 + 0.28 * math.cos(a + PI)))
        return f
    F.sheet(b, col(0), 30, 5, co, "Torso", th=0.06)
    F.sheet(b, col(-0.06), 30, 5, li, "Torso", th=0.03)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.50), (1.08, 1.08, 1.06), co, arm, bevel=0.14, seg=4)
        b.box((x, 0, 2.98), (1.14, 1.14, 0.16), dk, arm, bevel=0.05)
        for k in range(2):
            b.sphere((x + 0.30 * (2 * k - 1), -0.575, 2.98), 0.045, bs, arm, seg=8)
        star(b, (x, -0.56, 3.56), 0.17, bs, arm)
        b.box((x, 0, 2.30), (0.94, 0.94, 0.36), br, arm, bevel=0.10, seg=4)             # half gloves

        def tail(v0, v1, off, s=s):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = PI + (u * 2 - 1) * PI * 0.80
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                k = 1 + 0.40 * v + 0.05 * v * math.sin(a * 7 + s)
                return (0.53 * s + math.sin(a) * q * (0.57 + off) * k, -math.cos(a) * q * (0.60 + off) * k + 0.10 * v, 2.14 - 1.56 * v)
            return f
        F.sheet(b, tail(0, 1, 0), 44, 12, co, leg, th=0.05)
        F.sheet(b, tail(0.02, 0.98, -0.045), 36, 8, li, leg, th=0.02)
        F.sheet(b, tail(0.90, 0.99, 0.012), 44, 2, dk, leg, th=0.08)
        b.box((0.5 * s, 0, 1.42), (0.96, 0.96, 1.2), m("cloth", "#e8dcc0", 0.88), leg, bevel=0.10, seg=4)
    C.boots(b, "#6a3c20", trim="#8a5430", top=0.98)
    for s in (1, -1):                                                                   # harness
        Z.tube(b, [(0.88 * s, -0.55, 4.0), (0.40 * s, -0.70, 3.40), (-0.20 * s, -0.72, 2.80), (-0.80 * s, -0.66, 2.30)], 0.055, br, "Torso", seg=6, flat=1.6)
    b.cyl((0.10, -0.755, 3.10), 0.15, 0.05, bs, "Torso", rot=X90, seg=20)
    F.belt(b, br, bs, pouches=False, z=2.20, h=0.28)
    gl, ru = m("gloss", "#9fe8ff", 0.05), m("leather", "#3a2418", 0.5)                  # goggles on the forehead
    b.cyl((0, 0, 5.05), 0.715, 0.17, ru, "Head", seg=40)
    for s in (1, -1):
        c = (0.27 * s, -0.71, 5.08)
        b.cyl(c, 0.235, 0.20, bs, "Head", rot=(PI / 2 - 0.10, 0, 0.34 * s), seg=26)
        b.cyl((c[0] * 1.06, c[1] - 0.06, c[2]), 0.255, 0.05, bs, "Head", rot=(PI / 2 - 0.10, 0, 0.34 * s), seg=26)
        b.sphere((c[0] * 1.08, c[1] - 0.07, c[2]), 0.19, gl, "Head", scale=(1, 0.35, 1), seg=18, rot=(0, 0, 0.34 * s))
        for k in range(6):
            a = 2 * PI * k / 6
            b.sphere((c[0] * 1.08 + math.cos(a) * 0.225, c[1] - 0.085, c[2] + math.sin(a) * 0.225), 0.022, ru, "Head", seg=6)
    b.box((0, -0.77, 5.08), (0.14, 0.06, 0.07), bs, "Head", bevel=0.02)
    antennas(b)


def antennas(b, k=1.0, z=5.35):
    """Two strands that stand straight up, a tiny light at each end."""
    st, gl = L.mat("hair_strand", "#2a2146", 0.42), L.mat("tip_light", "#e8ff7a", 0.3)
    for s in (1, -1):
        P = [(0.16 * s, -0.10, z - 0.15), (0.22 * s, -0.12, z + 0.35 * k), (0.34 * s, -0.16, z + 0.78 * k), (0.52 * s, -0.26, z + 1.06 * k), (0.66 * s, -0.36, z + 1.08 * k)]
        Z.tube(b, P, lambda t: 0.055 - 0.022 * t, st, "Head", seg=8)
        b.sphere((0.70 * s, -0.39, z + 1.07 * k), 0.105, gl, "Head", seg=16)


def sister(b, skin, rig=None):
    """The little sister: coral vest, short white cape, a lemon bag, a lemon in each hair tie."""
    shirt(b, CREAM, "#e8604a", skin)
    vest(b, "#e8604a", "#ffd070")
    gown(b, "#f0c04a", "#e8604a", bottom=0.85, flare=0.50)
    sash(b, "#3a8a7a", "#ffe8b0")
    cape(b, "#3a8a7a", "#fff0c8", "#ffd070", drop=0.75)
    for s in (1, -1):
        lemon(b, (0.86 * s, 0.30, 4.72), 0.17, "Head")
    Z.tube(b, [(-0.86, -0.50, 3.95), (-0.2, -0.72, 3.2), (0.72, -0.72, 2.45)], 0.045, m("leather", "#7a4a28", 0.5), "Torso", seg=6)
    lemon(b, (0.86, -0.78, 2.22), 0.34, "Torso")


def mom(b, skin, rig=None):
    """Mom: sky blue vest, a long skirt, an apron with a big lemon, garden gloves in the belt, a headscarf."""
    shirt(b, "#f6eee0", "#3a7ac0", skin)
    vest(b, "#3a7ac0", "#ffe08a")
    gown(b, "#2a5a9a", "#ffe08a")
    sash(b, "#ffd24a", "#c88a20")
    ap, wh = m("canvas", "#fff4dc", 0.95), m("cloth", "#ffffff", 0.8)
    for s, _, leg in SIDES:
        b.box((0.33 * s, -0.86, 1.50), (0.62, 0.05, 1.26), ap, leg, bevel=0.02, rot=(-0.16, 0, 0))
        for k in range(4):
            b.sphere((0.10 * s + 0.16 * s * k, -0.965, 0.90), 0.09, wh, leg, scale=(1, 0.5, 1), seg=8)
    lemon(b, (0.30, -0.93, 1.60), 0.22, "RightLeg" if False else SIDES[0][2])
    sc = m("cloth", "#ffd24a", 0.85)
    for a in np.linspace(-1.35, 1.35, 13):
        b.sphere((math.sin(a) * 0.70, -0.30 * math.cos(a), 5.02 + 0.46 * math.cos(a)), 0.13, sc, "Head", scale=(1.1, 0.8, 1), seg=10)
    for s in (1, -1):
        b.sphere((0.16 * s, -0.36, 5.66), 0.17, sc, "Head", scale=(1.3, 0.6, 0.8), rot=(0, -0.5 * s, 0), seg=12)
    b.sphere((0, -0.38, 5.60), 0.09, sc, "Head", seg=10)


def baker(b, skin, rig=None):
    """The baker: a barrel of a man in a brick red vest, flour everywhere, a huge soft hat, a rolling pin in his sash."""
    shirt(b, "#f6f0e4", "#a8382c", skin)
    vest(b, "#a8382c", "#ffe0a0", back=True)
    b.sphere((0, -0.36, 2.74), 0.96, m("canvas", "#f4ead4", 0.95), "Torso", scale=(1.0, 0.66, 0.92), seg=28)
    sprig(b, (0, -1.0, 2.74), 0.34)
    sash(b, "#f4ead4", "#a8382c", z=2.10)
    breeches(b, "#5a4632", "#f4ead4", "#a8382c", "#4a2c1c")
    ap, wd, hw = m("canvas", "#f4ead4", 0.95), m("wood", "#c89058", 0.7), m("cloth", "#fffaf0", 0.9)
    for s, _, leg in SIDES:
        b.box((0.30 * s, -0.62, 1.50), (0.60, 0.05, 1.0), ap, leg, bevel=0.02)
    b.cyl((0.80, -0.78, 2.30), 0.12, 1.25, wd, "Torso", rot=(0.15, 0.55, 0), seg=16)
    for q in (1, -1):
        b.cyl((0.80 + 0.39 * q, -0.78 - 0.03 * q, 2.30 + 0.63 * q), 0.06, 0.28, m("wood", "#7a4a28", 0.6), "Torso", rot=(0.15, 0.55, 0), seg=12)
    b.cyl((0, 0, 5.28), 0.72, 0.36, hw, "Head", seg=40)
    for k in range(9):
        a = 2 * PI * k / 9
        b.sphere((math.sin(a) * 0.50, -math.cos(a) * 0.50, 5.72 + 0.04 * math.sin(k * 3)), 0.46, hw, "Head", scale=(1, 1, 0.82), seg=16)
    b.sphere((0, 0, 5.92), 0.52, hw, "Head", scale=(1, 1, 0.7), seg=18)
    b.box((0, -0.70, 5.28), (0.50, 0.08, 0.12), m("cloth", LEMON, 0.7), "Head", bevel=0.03)


def teacher(b, skin, rig=None):
    """The teacher: a plum vest, a long star-lined cape, a tall bun with two pencils, glasses with sharp corners."""
    shirt(b, "#f2ecf4", "#5a2a6a", skin)
    vest(b, "#5a2a6a", "#e8c8ff")
    gown(b, "#3c1c4c", "#c89ae0", flare=0.30)
    sash(b, "#e8c8ff", "#5a2a6a")
    cape(b, "#7a3a8c", "#ffe8a0", "#ffd24a", drop=1.75)
    fr = m("gloss", "#2a1236", 0.2)
    for s in (1, -1):
        c = 0.215 * s
        P = [(c - 0.19 * s, 4.79), (c + 0.24 * s, 4.92), (c + 0.20 * s, 4.68), (c + 0.02 * s, 4.60), (c - 0.15 * s, 4.65), (c - 0.19 * s, 4.79)]
        Z.tube(b, [(x, -0.70 + 0.10 * abs(x), z) for x, z in P], 0.026, fr, "Head", seg=6)
        Z.tube(b, [(c + 0.24 * s, -0.655, 4.90), (0.60 * s, -0.42, 4.84), (0.70 * s, -0.02, 4.82)], 0.022, fr, "Head", seg=6)
    Z.tube(b, [(-0.03, -0.72, 4.80), (0.03, -0.72, 4.80)], 0.024, fr, "Head", seg=6)
    for s in (1, -1):
        b.cyl((0.05 * s, 0.30, 5.85), 0.045, 1.35, m("wood", "#f0b43c" if s > 0 else "#e8604a", 0.6), "Head", rot=(0.2, 0.95 * s, 0), seg=8)


def grandpa(b, skin, rig=None):
    """Grandpa: a knitted cardigan with lemon pockets, a nightcap with a lemon at its end, a long beard, slippers."""
    shirt(b, "#e8e0cc", "#4a6a4a", skin)
    kn, ed = m("knit", "#5f8a5a", 1.0), m("knit", "#e8dcb0", 1.0)
    for s, arm, leg in SIDES:
        b.box((0.60 * s, 0, 2.94), (0.96, 1.20, 2.04), kn, "Torso", bevel=0.12, seg=4)
        b.box((0.17 * s, -0.61, 2.94), (0.12, 0.06, 1.98), ed, "Torso", bevel=0.03)
        b.box((0.66 * s, -0.63, 2.42), (0.52, 0.08, 0.50), ed, "Torso", bevel=0.05)
        b.box((1.5 * s, 0, 3.40), (1.14, 1.14, 1.16), kn, arm, bevel=0.16, seg=4)
        b.box((1.5 * s, 0, 2.82), (1.18, 1.18, 0.16), ed, arm, bevel=0.06)
        b.box((0.5 * s, 0, 1.24), (0.98, 0.98, 1.72), m("cloth", "#c8d4e8", 0.9), leg, bevel=0.12, seg=4)
        for k in range(4):
            b.box((0.5 * s + (k - 1.5) * 0.24, 0, 1.24), (0.06, 0.995, 1.70), m("cloth", "#7a94c0", 0.9), leg, bevel=0.01)
        b.sphere((0.5 * s, -0.14, 0.22), 0.52, m("knit", "#c85a3a", 1.0), leg, scale=(0.95, 1.25, 0.50), seg=18)
    b.box((0, 0.30, 2.94), (1.0, 0.58, 2.04), kn, "Torso", bevel=0.06)
    lemon(b, (0.66, -0.72, 2.66), 0.17, "Torso")
    bd = L.mat("hair_beard", "#f0ece0", 0.7)
    for k, (x, z, w, ln) in enumerate(((0, 4.14, 0.34, 1.35), (0.26, 4.20, 0.30, 1.15), (-0.26, 4.20, 0.30, 1.15), (0.50, 4.36, 0.26, 0.9), (-0.50, 4.36, 0.26, 0.9), (0.13, 4.18, 0.28, 1.25), (-0.13, 4.18, 0.28, 1.25))):
        Z.tube(b, [(x, -0.64 + 0.30 * abs(x), z + 0.05), (x * 0.95, -0.80 + 0.18 * abs(x), z - 0.35 * ln), (x * 0.7, -0.80, z - 0.75 * ln), (x * 0.45 + 0.04 * (-1) ** k, -0.72, z - ln)], lambda t, w=w: w * 0.62 * (1 - 0.86 * t ** 1.6), bd, "Head", seg=10, flat=0.7)
    cp, st = m("cloth", "#3c5a9a", 0.9), m("cloth", "#f4ead4", 0.9)
    Z.tube(b, [(0, 0, 5.12), (0.05, 0.02, 5.55), (0.30, 0.10, 5.95), (0.75, 0.16, 6.00), (1.05, 0.12, 5.62)], lambda t: 0.76 * (1 - t) ** 0.75 + 0.05, cp, "Head", seg=24)
    b.cyl((0, 0, 5.16), 0.78, 0.22, st, "Head", seg=40)
    lemon(b, (1.08, 0.12, 5.42), 0.17, "Head", leaf=False)


def doctor(b, skin, rig=None):
    """The doctor: a white coat over a mint vest, a round mirror on his forehead, a bow tie."""
    shirt(b, "#ffffff", "#5ab89a", skin)
    vest(b, "#5ab89a", "#e8fff4", sprigs=False, back=False)
    co, me = m("cloth", "#dcdcd4", 0.85), m("metal", "#dfe8f2", 0.12, 1.0)
    for s, arm, leg in SIDES:
        b.box((0.74 * s, 0, 2.98), (0.72, 1.24, 1.98), co, "Torso", bevel=0.10, seg=4)
        b.box((0.44 * s, -0.63, 3.45), (0.24, 0.06, 0.90), co, "Torso", bevel=0.03, rot=(0, 0.28 * s, 0))
        b.box((1.5 * s, 0, 3.24), (1.14, 1.14, 1.56), co, arm, bevel=0.14, seg=4)
        b.sphere((0.16 * s, -0.66, 3.90), 0.14, m("cloth", "#e8604a", 0.8), "Torso", scale=(1.2, 0.5, 0.8), seg=12)
    F.skirt(b, "#dcdcd4", 2.14, 0.95, x=0.58, y=0.60, flare=0.22)
    breeches(b, "#3c5a5a", "#ffffff", "#5ab89a", "#2a2422")
    b.cyl((0, 0, 5.10), 0.70, 0.12, m("leather", "#3a2a24", 0.5), "Head", seg=40)
    b.cyl((0.10, -0.76, 5.24), 0.27, 0.05, me, "Head", rot=X90, seg=30)
    b.cyl((0.10, -0.79, 5.24), 0.06, 0.04, m("gloss", "#17151a", 0.2), "Head", rot=X90, seg=14)


def baby(b, skin, rig=None):
    """The hero as a baby: a yellow romper with a star, the same two strands."""
    ye, wh, st = m("knit", "#ffe07a", 0.95), m("knit", "#fff6e0", 0.95), m("cloth", "#1f6470", 0.8)
    b.box((0, 0, 2.95), (1.96, 1.16, 2.1), ye, "Torso", bevel=0.34, seg=5)
    b.sphere((0, -0.20, 2.60), 0.92, ye, "Torso", scale=(1.02, 0.66, 0.9), seg=24)
    star(b, (0, -0.80, 2.75), 0.36, st)
    for s, arm, leg in SIDES:
        b.box((1.42 * s, 0, 3.20), (0.92, 0.94, 1.5), ye, arm, bevel=0.34, seg=5)
        b.box((1.42 * s, 0, 2.48), (0.86, 0.88, 0.16), wh, arm, bevel=0.06)
        b.box((1.42 * s, 0, 2.18), (0.78, 0.80, 0.54), skin, arm, bevel=0.24, seg=4)
        b.box((0.5 * s, 0, 1.10), (0.98, 1.04, 1.84), ye, leg, bevel=0.32, seg=5)
        b.sphere((0.5 * s, -0.12, 0.30), 0.52, wh, leg, scale=(1, 1.2, 0.7), seg=18)
    for i in range(16):
        a = 2 * PI * i / 16
        b.sphere((math.sin(a) * 0.62, -math.cos(a) * 0.54, 4.03), 0.13, wh, "Torso", scale=(1, 1, 0.7), seg=8)
    antennas(b, 0.72, 5.25)


def folka(b, skin, rig=None):
    """Townsman: vest, short cape, breeches, a felt hat with a sprig."""
    shirt(b, CREAM, "#2f7a6a", skin)
    vest(b, "#2f7a6a", "#e8c860")
    sash(b, "#c8582e", "#ffe0a0")
    breeches(b, "#4a3a5a", CREAM, "#c8582e", "#4a2c1c")
    cape(b, "#5a4a8a", "#ffe8b0", "#e8c860", drop=0.95)
    ht = m("cloth", "#7a5a34", 0.9)
    b.cyl((0, 0, 5.14), 1.10, 0.09, ht, "Head", seg=44)
    b.cyl((0, 0, 5.46), 0.72, 0.60, ht, "Head", seg=40, radius2=0.52)
    b.sphere((0, 0, 5.76), 0.53, ht, "Head", scale=(1, 1, 0.35), seg=24)
    b.cyl((0, 0, 5.26), 0.735, 0.14, m("cloth", "#c8582e", 0.8), "Head", seg=40)
    lemon(b, (0.66, -0.36, 5.38), 0.14, "Head")


def folkb(b, skin, rig=None):
    """Townswoman: vest, skirt, short cape, a crown of blossom."""
    shirt(b, CREAM, "#b8487a", skin)
    vest(b, "#b8487a", "#ffe08a")
    gown(b, "#5a4a8a", "#ffe08a")
    sash(b, "#ffe08a", "#b8487a")
    cape(b, "#e88a5a", "#fff0c8", "#ffe08a", drop=0.80)
    wh, le = m("cloth", "#ffffff", 0.7), m("cloth", LEAF, 0.7)
    for i in range(12):
        a = 2 * PI * i / 12
        c = (math.sin(a) * 0.80, -math.cos(a) * 0.80, 5.12)
        for k in range(4):
            g = PI / 2 * k + i
            b.sphere((c[0] + 0.08 * math.sin(g) * math.cos(a), c[1] + 0.08 * math.sin(g) * math.sin(a), c[2] + 0.08 * math.cos(g)), 0.065, wh, "Head", seg=6)
        b.sphere(c, 0.05, m("cloth", LEMON, 0.6), "Head", seg=6)
        b.sphere((math.sin(a + 0.26) * 0.79, -math.cos(a + 0.26) * 0.79, 5.08), 0.11, le, "Head", scale=(1, 1, 0.5), seg=8)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_stardust", "#2a2146", None, "#f4c8a4"), "sister": (sister, "anime_breeze", "#8a4a26", None, "#f4c4a0"),
    "mom": (mom, "anime_samurai", "#8a4a26", None, "#eeb890"), "baker": (baker, None, "#4a3020", None, "#e8ac84"),
    "teacher": (teacher, "anime_hanabun", "#2a1c34", None, "#f0c8a8"), "grandpa": (grandpa, None, "#f0ece0", None, "#eab690"),
    "doctor": (doctor, None, "#5a5a66", None, "#dca47c"), "baby": (baby, None, None, None, "#f6cdac"),
    "folka": (folka, None, "#3a2a24", None, "#dca47c"), "folkb": (folkb, "anime_bob", "#4a2a20", None, "#eab894"),
}


def main(names):
    for w in names or CAST:
        L.reset()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        if st:
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#ffd24a", 0.7), streak=None)
        elif col:                                                                   # short hair under a hat
            hm = L.mat("hair_main", col, 0.42)
            for s in (1, -1):
                b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), hm, "Head", bevel=0.045)
            for k in range(9):
                a = PI + (k - 4) * 0.27
                b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.72 - 0.05 * (k % 2)), 0.17, hm, "Head", scale=(1, 0.7, 1.7), seg=10)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"al_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
