"""The cast of "In This Town, You Can Turn Into a GIANT": a round town of brick and copper where everybody wears short leather, straps and brass.
Fighters: a short leather coat with small plates, crossed straps with buckles, a long yellow scarf and brass cable reels on the hips.
The giant forms (one per rank) use the same skeleton, so every pose of the film fits them too.

Run: .venv/bin/python blender/build_giant_cast.py [names]  -> assets/gw_<name>.glb   (names: see CAST)
"""
import math
import os
import random
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import samurai as Z  # noqa: E402
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
X90, Y90 = (PI / 2, 0, 0), (0, PI / 2, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
BRASS, COPPER, STEEL = "#d8a23c", "#c8703a", "#9aa2ae"
brass = lambda: m("metal", BRASS, 0.28, 1.0)
copper = lambda: m("metal", COPPER, 0.34, 1.0)
steel = lambda: m("metal", STEEL, 0.32, 1.0)


# ---------- hair for this film ----------
def anime_dandelion(h):
    """The hero: a big soft ball of blown-back locks, like a dandelion in the wind, with a few seeds that stick out."""
    line = H.hairline(0.40, 0.02, -0.36)
    h.cap(line, off=0.09)
    H.sides(h, 0.10, line, w=0.34, sw=0.10)
    for az, s0, d, ln, w in ((-0.75, 0.30, (-0.55, 0.45, 1.0), 0.66, 0.50), (0.0, 0.24, (0.0, 0.62, 1.05), 0.74, 0.52), (0.75, 0.30, (0.55, 0.45, 1.0), 0.66, 0.50), (-1.45, 0.36, (-1.0, 0.05, 0.85), 0.70, 0.50), (1.45, 0.36, (1.0, 0.05, 0.85), 0.70, 0.50),
                              (-2.2, 0.34, (-0.8, -0.6, 0.85), 0.78, 0.52), (2.2, 0.34, (0.8, -0.6, 0.85), 0.78, 0.52), (3.1, 0.32, (0.0, -1.0, 0.85), 0.84, 0.54), (-1.8, 0.55, (-1.0, -0.35, 0.20), 0.62, 0.48), (1.8, 0.55, (1.0, -0.35, 0.20), 0.62, 0.48),
                              (2.65, 0.55, (0.5, -1.0, 0.10), 0.66, 0.50), (-2.65, 0.55, (-0.5, -1.0, 0.10), 0.66, 0.50), (0.4, 0.06, (0.25, 0.10, 1.2), 0.74, 0.50), (-2.6, 0.10, (-0.25, -0.35, 1.2), 0.78, 0.50)):
        h.spike(az, s0, d, ln, w, bend=(0.10, -0.30, -0.10), th=w * 0.62)
    h.bangs(((0.10, -0.98, -0.02, 0.30), (0.06, -0.60, 0.17, 0.32), (0.10, -0.18, 0.09, 0.34), (-0.12, 0.26, 0.15, 0.34), (-0.05, 0.64, 0.10, 0.32), (-0.10, 0.98, -0.04, 0.30)))
    H.ahoge(h)
    h.streak(lambda: [h.spike(0.35, 0.16, (0.2, 0.5, 1.15), 0.72, 0.30, bend=(0.1, -0.3, -0.1), th=0.2), h.bangs(((-0.02, 0.05, 0.16, 0.24),), off=0.13)])


def anime_comet(h):
    """Captain Juno: swept-back mane that runs into one long high tail, two strands framing the face."""
    line = H.hairline(0.42, -0.04, -0.44)
    h.cap(line, off=0.06)
    H.sides(h, 0.18, line, w=0.34, sw=0.02)
    for i in range(11):
        az = -1.75 + 0.35 * i
        h.spike(az, 0.34, (math.sin(az) * 0.55, -0.70 + 0.35 * math.cos(az), 0.62), 0.62, 0.46, bend=(0, -0.42, 0.05), th=0.24)
    for k, (x, z, ln) in enumerate(((0, 0.55, 2.4), (0.16, 0.50, 2.1), (-0.16, 0.50, 2.2), (0.06, 0.40, 1.9), (-0.10, 0.36, 1.7))):
        P = [(x * 0.5, -0.52, z), (x * 1.5, -0.98, z + 0.28), (x * 2.4, -1.22, z - 0.35), (x * 3.0 + 0.10, -1.16, z - 0.62 * ln), (x * 2.2 + 0.28, -0.98, z - 0.98 * ln)]
        h.lock(P, 0.42, th=0.30, shade=0.92 + 0.05 * (k % 3))
    h.bangs(((-0.55, -1.02, -0.52, 0.24), (-0.20, -0.62, 0.20, 0.32), (0.30, 0.10, 0.24, 0.34), (0.45, 0.62, 0.14, 0.32), (0.60, 1.04, -0.60, 0.24)), s0=0.14, off=0.12)
    h.streak(lambda: h.bangs(((0.22, 0.34, 0.18, 0.22),), s0=0.14, off=0.155))


def anime_puffbuns(h):
    """The sister: two round dandelion puffs, a straight fringe."""
    line = H.hairline(0.38, -0.02, -0.46)
    h.cap(line, off=0.075)
    H.sides(h, -0.10, line, w=0.34, sw=0.06)
    r = random.Random(4)
    for s in (1, -1):
        c = np.array((0.62 * s, -0.10, 0.62))
        for k in range(22):
            a, q = k * 2.4, 1 - 2 * (k + 0.5) / 22
            d = np.array((math.cos(a) * math.sqrt(1 - q * q), math.sin(a) * math.sqrt(1 - q * q), q))
            h.lock([tuple(c + d * 0.05), tuple(c + d * 0.24), tuple(c + d * (0.42 + 0.06 * r.random()) + np.array((0, 0, 0.03)))], 0.24, th=0.18, shade=0.86 + 0.16 * r.random())
    h.bangs(((-0.06, -0.95, -0.02, 0.34), (-0.04, -0.58, 0.12, 0.36), (0.0, -0.20, 0.13, 0.34), (0.0, 0.20, 0.13, 0.34), (0.04, 0.58, 0.12, 0.36), (0.06, 0.95, -0.02, 0.34)))


def anime_crop(h):
    """Fighters: short, pushed up at the front."""
    line = H.hairline(0.42, 0.10, -0.30)
    h.cap(line, off=0.075)
    H.sides(h, 0.24, line, w=0.32, sw=0.04)
    for i in range(7):
        az = -1.2 + 0.4 * i
        h.spike(az, 0.30, (0.25 * math.sin(az) + 0.25, 0.35, 1.0), 0.46, 0.42, bend=(0.2, -0.2, -0.1), th=0.24)
    for i in range(6):
        az = 1.5 + 0.55 * i
        h.spike(az, 0.36, (math.sin(az) * 0.6, math.cos(az) * 0.6, 0.7), 0.42, 0.44, bend=(0, -0.1, -0.2), th=0.24)
    h.bangs(((0.05, -0.80, 0.16, 0.30), (0.20, -0.30, 0.24, 0.32), (0.25, 0.25, 0.26, 0.32), (0.20, 0.80, 0.16, 0.30)))


H.STYLES.update(anime_dandelion=anime_dandelion, anime_comet=anime_comet, anime_puffbuns=anime_puffbuns, anime_crop=anime_crop)


# ---------- pieces ----------
def seed(b, p, r, mt, bone="Torso", y=1):
    """The town's mark: a dandelion seed. A stem, a fan of hairs, a tiny grain."""
    x, yy, z = p
    Z.tube(b, [(x, yy, z - r * 1.15), (x + r * 0.10, yy + 0.02 * y, z - r * 0.4), (x, yy, z)], 0.075 * r, mt, bone, seg=6)
    b.sphere((x, yy, z - r * 1.22), 0.17 * r, mt, bone, scale=(0.7, 0.4, 1.5), seg=10)
    for k in range(9):
        a = (k - 4) * 0.36
        q = (x + math.sin(a) * r, yy, z + math.cos(a) * r * 0.92)
        Z.tube(b, [(x, yy, z), ((x + q[0]) / 2 + math.sin(a) * 0.10 * r, yy + 0.02 * y, (z + q[2]) / 2), q], 0.045 * r, mt, bone, seg=5)
        b.sphere(q, 0.085 * r, mt, bone, scale=(1, 0.5, 1), seg=8)


def buckle(b, p, mt, bone="Torso", w=0.24, h=0.20, rot=(0, 0, 0), y=-1):
    x, yy, z = p
    for dx, dz, sx, sz in ((0, h / 2, w, 0.045), (0, -h / 2, w, 0.045), (w / 2, 0, 0.045, h), (-w / 2, 0, 0.045, h), (0, 0, 0.035, h)):
        c, s = math.cos(rot[1]), math.sin(rot[1])
        b.box((x + dx * c + dz * s, yy + 0.02 * y, z - dx * s + dz * c), (sx, 0.05, sz), mt, bone, bevel=0.012, rot=rot, seg=2)


def straps(b, col, mt_b, shoulder=True):
    """Crossed chest straps, front and back, with buckles and a row of small pouches."""
    le = m("leather", col, 0.7)
    for y in (-1, 1):
        for s in ((1, -1) if shoulder else (1,)):
            for k in range(2):
                b.box((0.02 * s, y * (0.60 + 0.018 * (s > 0)), 3.12), (0.20 - 0.05 * k, 0.045 + 0.03 * k, 2.42), le, "Torso", bevel=0.015, rot=(0, 0.66 * s * -y, 0), seg=2)
            buckle(b, (0.42 * s, y * 0.655, 3.12 + 0.42 * 1.28 * -y * y), mt_b, rot=(0, 0.66 * s * -y, 0), y=y)
    for s in (1, -1):
        b.box((0.80 * s, 0, 4.03), (0.20, 1.18, 0.05), le, "Torso", bevel=0.02, seg=2)


def reel(b, s, mt_b, big=1.0):
    """A cable reel behind the hip: drum with wound cable, spokes, a crank gear and the hook gun."""
    c = np.array((0.74 * s, 0.86, 2.18))
    cb, dk, le = m("gloss", "#2c2a30", 0.35), m("metal", "#4a4650", 0.45, 1.0), m("leather", "#4a2c1c", 0.7)
    b.cyl(tuple(c), 0.30 * big, 0.36, cb, "Torso", rot=Y90, seg=28)
    for k in range(6):
        t = np.linspace(0, 2 * PI, 22)
        Z.tube(b, np.stack([np.full(22, c[0] - 0.14 + 0.056 * k), c[1] + np.cos(t) * 0.305, c[2] + np.sin(t) * 0.305], -1), 0.028, dk, "Torso", seg=5)
    for q in (1, -1):
        x = c[0] + 0.20 * q
        b.cyl((x, c[1], c[2]), 0.40 * big, 0.05, mt_b, "Torso", rot=Y90, seg=30)
        b.cyl((x + 0.03 * q, c[1], c[2]), 0.13, 0.07, dk, "Torso", rot=Y90, seg=14)
        for k in range(10):
            a = k * PI / 5
            b.box((x, c[1] + math.cos(a) * 0.41, c[2] + math.sin(a) * 0.41), (0.05, 0.10, 0.10), mt_b, "Torso", bevel=0.015, rot=(a, 0, 0), seg=1)
        for k in range(5):
            a = k * 2 * PI / 5
            b.cyl((x + 0.035 * q, c[1] + math.cos(a) * 0.26, c[2] + math.sin(a) * 0.26), 0.055, 0.03, dk, "Torso", rot=Y90, seg=10)
    b.box((c[0], 0.62, c[2] + 0.02), (0.30, 0.20, 0.44), le, "Torso", bevel=0.04)
    gx = 1.12 * s                                                                          # the hook gun lies along the hip and points forward
    b.cyl((gx, 0.02, 2.10), 0.085, 1.15, mt_b, "Torso", rot=X90, seg=14)
    b.cyl((gx, -0.60, 2.10), 0.115, 0.14, dk, "Torso", rot=X90, seg=14)
    for a in (0, 2 * PI / 3, 4 * PI / 3):
        Z.tube(b, [(gx, -0.66, 2.10), (gx + math.cos(a) * 0.05, -0.84, 2.10 + math.sin(a) * 0.05), (gx + math.cos(a) * 0.14, -0.80, 2.10 + math.sin(a) * 0.14)], 0.022, steel(), "Torso", seg=5)
    Z.tube(b, [(gx, 0.58, 2.10), (gx - 0.05 * s, 0.76, 2.12), (c[0] + 0.1 * s, 0.86, 2.48)], 0.03, cb, "Torso", seg=6)


def scarf(b, col, tail=True):
    """The long yellow scarf, wound twice; the flying end is made in the page."""
    c1, c2 = m("knit", col, 0.95), m("knit", shade(col, 0.82), 0.95)
    t = np.linspace(0, 2 * PI, 40)
    for k, (z, r, o) in enumerate(((3.98, 0.19, 0.0), (4.13, 0.165, 0.06), (4.05, 0.17, -0.07))):
        Z.tube(b, np.stack([np.sin(t) * (0.76 + o), -np.cos(t) * (0.60 + o * 0.6) - 0.02, z + 0.07 * np.cos(t + k)], -1), r, c1 if k % 2 == 0 else c2, "Torso", seg=10)
    b.sphere((0.34, 0.70, 3.98), 0.20, c2, "Torso", scale=(1.1, 0.8, 1), seg=12)


def coat(b, main, trim, lining, plate=STEEL, rows=3, bottom=1.72, high=True, pads=True, cuff=None, fur=False, emblem="#f2ead8", kind="leather", sleeve=True):
    """A short leather coat: high collar, two rows of small riveted plates, a flared hem, plated shoulders, stitched cuffs."""
    mt, tr, li = m(kind, main, 0.62), m("leather", trim, 0.6), m("cloth", lining, 0.85)
    pl, br, dk = m("metal", plate, 0.32, 1.0), brass(), m(kind, shade(main, 0.72), 0.7)
    b.box((0, 0, 3.0), (2.06, 1.09, 2.0), mt, "Torso", bevel=0.10, seg=4)
    b.box((0, -0.545, 3.05), (0.40, 0.05, 1.86), li, "Torso", bevel=0.01)
    for k in range(5):
        b.box((0, -0.575, 2.42 + 0.30 * k), (0.34, 0.03, 0.035), dk, "Torso", bevel=0.008, seg=1)
    for s in (1, -1):
        b.box((0.24 * s, -0.575, 3.0), (0.09, 0.07, 1.96), tr, "Torso", bevel=0.02)
        for k in range(rows):
            for j in range(2):
                x, z = (0.45 + 0.34 * j) * s, 3.62 - 0.36 * k
                b.box((x, -0.59, z), (0.31, 0.07, 0.32), pl, "Torso", bevel=0.045, rot=(0.05, 0, 0), seg=2)
                b.box((x, -0.62, z - 0.125), (0.31, 0.04, 0.045), br, "Torso", bevel=0.01, seg=1)
                for q in (1, -1):
                    b.sphere((x + 0.115 * q, -0.63, z + 0.10), 0.026, br, "Torso", seg=6)
        b.box((1.035 * s, 0, 3.0), (0.03, 0.05, 1.9), dk, "Torso", bevel=0.01, seg=1)
    if emblem:
        seed(b, (0, 0.62 if fur else 0.575, 3.30), 0.40, m("cloth", emblem, 0.7), y=1)
    if high:
        def col(off, top):
            def f(u, v):
                a = PI * (0.20 + 1.60 * u)
                r = 0.88 + 0.16 * v + off
                return (math.sin(a) * r, -math.cos(a) * r * 0.76 + 0.02, 3.90 + top * v * (0.72 + 0.28 * math.cos(a + PI)))
            return f
        F.sheet(b, col(0, 0.50), 30, 5, mt, "Torso", th=0.07)
        F.sheet(b, col(-0.07, 0.48), 30, 5, li, "Torso", th=0.03)
    for s, arm, leg in SIDES:
        x = 1.5 * s

        def sk(v0, v1, off, s=s):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = 2 * PI * u
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                k = 1 + 0.18 * v + 0.03 * v * math.sin(a * 6 + s)
                return (0.52 * s + math.sin(a) * q * (0.56 + off) * k, -math.cos(a) * q * (0.57 + off) * k, 2.16 + (bottom - 2.16) * v)
            return f
        F.sheet(b, sk(0, 1, 0), 44, 6, mt, leg, th=0.06)
        F.sheet(b, sk(0.72, 0.985, 0.014), 44, 2, tr, leg, th=0.06)
        if not sleeve:
            continue
        b.box((x, 0, 3.10), (1.05, 1.06, 1.80), mt, arm, bevel=0.13, seg=4)
        for k in range(3):                                                             # creases at the elbow, a stitched seam
            b.box((x, 0, 2.86 + 0.11 * k), (1.075, 1.085, 0.045), dk, arm, bevel=0.02, rot=(0.05 * (-1) ** k, 0.06 * (-1) ** k, 0), seg=2)
        cu = m("leather", cuff or trim, 0.6)
        b.box((x, 0, 2.42), (1.14, 1.15, 0.34), cu, arm, bevel=0.07)
        b.box((x, 0, 2.60), (1.17, 1.18, 0.05), br, arm, bevel=0.02, seg=2)
        for k in range(3):
            b.sphere((x + 0.585 * s, -0.30 + 0.30 * k, 2.42), 0.045, br, arm, seg=8)
        b.box((x, -0.60, 3.42), (0.16, 0.05, 0.62), tr, arm, bevel=0.015, seg=2)
        buckle(b, (x, -0.62, 3.42), br, arm, w=0.24, h=0.17)
    if pads:
        F.pauldron(b, pl, br, layers=2, r=0.64)
    if fur:
        r = random.Random(3)
        fu = m("knit", "#efe6d6", 1.0)
        for k in range(26):
            a = k / 26 * 2 * PI
            b.sphere((math.sin(a) * 1.0, -math.cos(a) * 0.66, 4.02 + 0.05 * r.random()), 0.20 + 0.05 * r.random(), fu, "Torso", scale=(1, 1, 0.85), seg=9)


def belt(b, col, z=2.18):
    le, br = m("leather", col, 0.6), brass()
    b.box((0, 0, z), (2.14, 1.17, 0.26), le, "Torso", bevel=0.05)
    b.cyl((0, -0.60, z), 0.22, 0.07, br, "Torso", rot=X90, seg=24)
    seed(b, (0, -0.65, z + 0.01), 0.11, m("metal", "#5a3a1c", 0.5, 1.0), y=-1)
    for x in (-0.72, -0.46, 0.50):
        b.box((x, -0.63, z - 0.05), (0.22, 0.14, 0.26), le, "Torso", bevel=0.04)
        b.box((x, -0.70, z + 0.04), (0.23, 0.04, 0.11), m("leather", shade(col, 0.75), 0.6), "Torso", bevel=0.015, seg=2)
        b.sphere((x, -0.725, z - 0.01), 0.026, br, "Torso", seg=6)


def legs(b, trousers, boot, strap, plate=STEEL, knee=True, harness=True):
    """Trousers with thigh straps, tall laced boots with a turned top, knee plates."""
    tr, bo, st, br, pl = m("canvas", trousers, 0.9), m("leather", boot, 0.55), m("leather", strap, 0.6), brass(), m("metal", plate, 0.32, 1.0)
    so, dk = m("gloss", "#1c1714", 0.6), m("leather", shade(boot, 0.7), 0.6)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, 0, 1.52), (0.97, 0.99, 1.02), tr, leg, bevel=0.09, seg=4)
        if harness:
            for z in (1.66, 1.36):
                b.box((x, 0, z), (1.02, 1.04, 0.09), st, leg, bevel=0.02, seg=2)
                buckle(b, (x + 0.16 * s, -0.53, z), br, leg, w=0.17, h=0.14)
            b.box((x + 0.505 * s, 0, 1.75), (0.05, 0.12, 0.55), st, leg, bevel=0.015, seg=2)
        b.box((x, 0, 0.66), (0.98, 1.00, 1.02), bo, leg, bevel=0.10, seg=4)
        b.box((x, 0, 1.13), (1.06, 1.08, 0.20), dk, leg, bevel=0.06)
        b.box((x, -0.10, 0.09), (1.03, 1.30, 0.18), so, leg, bevel=0.05)
        b.box((x, -0.22, 0.27), (0.98, 1.04, 0.30), bo, leg, bevel=0.13, seg=4)
        b.box((x, -0.60, 0.25), (0.80, 0.26, 0.20), pl, leg, bevel=0.09)
        for k in range(4):
            b.box((x, -0.515, 0.52 + 0.14 * k), (0.42, 0.04, 0.035), st, leg, bevel=0.01, seg=1, rot=(0, 0.22 * (-1) ** k, 0))
            for q in (1, -1):
                b.sphere((x + 0.22 * q, -0.515, 0.52 + 0.14 * k), 0.028, br, leg, seg=6)
        if knee:
            b.sphere((x, -0.42, 1.18), 0.34, pl, leg, scale=(1.05, 0.62, 1.0), seg=18)
            b.box((x, -0.60, 1.18), (0.10, 0.06, 0.52), br, leg, bevel=0.02, seg=2)


def gloves(b, skin, col, finger=True):
    le = m("leather", col, 0.6)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.20), (0.92, 0.92, 0.40), le, arm, bevel=0.10)
        b.box((1.5 * s, 0, 2.05), (0.86, 0.86, 0.22), skin if finger else le, arm, bevel=0.09)
        for k in range(4):
            b.box((1.5 * s + (0.30 - 0.20 * k), -0.47, 2.16), (0.15, 0.05, 0.10), brass() if not finger else le, arm, bevel=0.02, seg=2)


def hands(b, skin, z=2.38, h=0.80):
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, z), (0.90, 0.90, h), skin, arm, bevel=0.1)


def blade(b, p, bone, mt=None, k=1.0):
    """A broad curved short sword with a brass ring, for a model that always holds it (blade forward)."""
    x, y, z = p
    st, br, wr = steel(), brass(), m("cloth", "#f2c230", 0.8)
    b.cyl((x, y - 0.10 * k, z), 0.085 * k, 0.75 * k, wr, bone, rot=X90, seg=10)
    b.cyl((x, y - 0.52 * k, z), 0.24 * k, 0.07 * k, br, bone, rot=X90, seg=18)
    Z.tube(b, [(x, y - 0.55 * k, z), (x, y - 1.3 * k, z + 0.03 * k), (x, y - 2.1 * k, z + 0.16 * k), (x, y - 2.8 * k, z + 0.42 * k)], lambda t: 0.19 * k * (1 - t ** 3) + 0.01, st, bone, seg=4, flat=0.25)


# ---------- people ----------
YEL = "#f6c524"


def hero(b, skin, rig=None):
    """The shortest kid in town: sand-brown leather, too many straps, the yellow scarf, reels as big as his hips."""
    coat(b, "#7a4a2a", "#3a2418", "#f4ead4")
    straps(b, "#33211a", brass())
    belt(b, "#33211a")
    legs(b, "#efe6d2", "#4a2c1c", "#33211a")
    gloves(b, skin, "#33211a")
    for s in (1, -1):
        reel(b, s, brass())
    scarf(b, YEL)


def flyer(b, skin, rig=None, main="#4c5a4a"):
    """A fighter with both swords drawn: only used for the big swarm."""
    coat(b, main, "#2a2420", "#e8dcc4", rows=2, emblem="#f2ead8")
    straps(b, "#2a2420", brass())
    belt(b, "#2a2420")
    legs(b, "#d8ccb4", "#3c2a20", "#2a2420", knee=False)
    gloves(b, skin, "#2a2420")
    for s, arm, _ in SIDES:
        reel(b, s, brass())
        blade(b, (1.5 * s, -0.25, 2.12), arm)
    scarf(b, YEL)

    def tail(u, v):
        return (0.30 + 0.34 * (u - 0.5) + 0.20 * math.sin(v * 5), 0.72 + 2.6 * v, 4.0 - 0.5 * v + 0.16 * math.sin(v * 8))
    F.sheet(b, tail, 4, 14, m("knit", YEL, 0.95), "Torso", th=0.06)


def fightera(b, skin, rig=None):
    coat(b, "#4c5a4a", "#2a2420", "#e8dcc4")
    straps(b, "#2a2420", brass())
    belt(b, "#2a2420")
    legs(b, "#d8ccb4", "#3c2a20", "#2a2420")
    gloves(b, skin, "#2a2420")
    for s in (1, -1):
        reel(b, s, brass())
    scarf(b, YEL)


def fighterb(b, skin, rig=None):
    coat(b, "#6a3a3c", "#2c1c20", "#f0e0d0", pads=False, bottom=1.60)
    straps(b, "#2c1c20", brass())
    belt(b, "#2c1c20")
    legs(b, "#cbbfae", "#3a2420", "#2c1c20", knee=False)
    gloves(b, skin, "#2c1c20")
    for s in (1, -1):
        reel(b, s, brass())
    scarf(b, YEL)


def juno(b, skin, rig=None):
    """Captain Juno: a long white leather coat with gold plates, a red sash, the captain's cord, a fur collar."""
    coat(b, "#ece4d6", "#a8322c", "#8a1f28", plate=BRASS, rows=3, bottom=1.02, fur=True, emblem="#a8322c", high=False)
    straps(b, "#5a2420", brass(), shoulder=True)
    belt(b, "#5a2420")
    legs(b, "#2c2a36", "#5a2420", "#8a5a34", plate=BRASS)
    gloves(b, skin, "#5a2420", finger=False)
    rd, go = m("cloth", "#c8322c", 0.8), brass()
    for k in range(3):                                                                 # captain's cords on the shoulder
        Z.tube(b, [(0.98, -0.50, 3.98), (0.86 - 0.12 * k, -0.74, 3.62 - 0.14 * k), (0.42, -0.72, 3.40 - 0.16 * k), (0.24, -0.62, 3.70)], 0.030, go, "Torso", seg=6)

    def sash(u, v):
        return (-0.62 + 0.40 * (u - 0.5) - 0.06 * v, -0.64 - 0.05 * math.sin(v * 4), 2.20 - 1.35 * v)
    F.sheet(b, sash, 5, 12, rd, "LeftLeg" if False else "Torso", th=0.05)
    for s in (1, -1):
        reel(b, s, brass())
    for a in (0.5, -0.5):                                                              # a plaster on the cheek
        b.box((-0.40, -0.545, 4.42), (0.24, 0.03, 0.08), m("cloth", "#f0b890", 0.9), "Head", bevel=0.015, rot=(0, a, -0.62), seg=2)


def vest(b, main, shirt, trim, tie=None, belly=0.0, chain=True, sleeves=2.55):
    """Townspeople: a stitched waistcoat with brass buttons over a rolled-up shirt."""
    ve, sh, tr, br = m("cloth", main, 0.85), m("canvas", shirt, 0.9), m("leather", trim, 0.6), brass()
    b.box((0, 0, 3.0), (2.02, 1.05, 2.0), sh, "Torso", bevel=0.10, seg=4)
    b.box((0, 0, 2.84), (2.08, 1.12, 1.62), ve, "Torso", bevel=0.10, seg=4)
    if belly:
        b.sphere((0, -0.30, 2.74), belly, ve, "Torso", scale=(1.02, 0.64, 0.86), seg=28)
    yb = lambda z: -0.575 - (max(0, belly * 0.64 * math.sqrt(max(0, 1 - ((z - 2.74) / (belly * 0.86)) ** 2)) - 0.27) if belly else 0)
    for s in (1, -1):
        b.box((0.24 * s, -0.57, 3.62), (0.16, 0.08, 0.86), tr, "Torso", bevel=0.02, rot=(0, 0.38 * s, 0))
        b.box((0.70 * s, -0.575, 3.0), (0.34, 0.05, 0.07), tr, "Torso", bevel=0.015, seg=2)
    for k in range(5):
        z = 2.30 + 0.24 * k
        b.sphere((0, yb(z) - 0.02, z), 0.065, br, "Torso", scale=(1, 0.6, 1), seg=10)
    if chain:
        Z.tube(b, [(0.06, yb(2.9) - 0.02, 2.90), (0.34, yb(2.7) - 0.02, 2.70), (0.66, -0.64, 2.98)], 0.022, br, "Torso", seg=6)
    if tie:
        t = m("cloth", tie, 0.75)
        for s in (1, -1):
            b.sphere((0.17 * s, -0.62, 3.86), 0.15, t, "Torso", scale=(1.25, 0.5, 0.85), seg=12)
        b.sphere((0, -0.65, 3.86), 0.075, t, "Torso", seg=8)
    for s, arm, _ in SIDES:
        h = 4.0 - sleeves
        b.box((1.5 * s, 0, 4.0 - h / 2), (1.05, 1.05, h), sh, arm, bevel=0.13, seg=4)
        for k in range(3):
            b.box((1.5 * s, 0, sleeves + 0.05 + 0.10 * k), (1.12 - 0.02 * k, 1.12 - 0.02 * k, 0.10), sh, arm, bevel=0.04)
        b.box((1.5 * s, 0, sleeves + 0.55), (1.09, 1.09, 0.08), tr, arm, bevel=0.025, seg=2)
        b.box((1.5 * s, 0, (sleeves + 2.0) / 2), (0.90, 0.90, sleeves - 1.96), m("skin", "#ffffff") if False else b.skin, arm, bevel=0.1)


def uncle(b, skin, rig=None):
    """Uncle Bo: a barrel of a man in a patched mustard waistcoat, a flat cap, braces."""
    b.skin = skin
    vest(b, "#c88a2a", "#e8e2d4", "#5a3420", tie="#8a2c24", belly=1.0)
    legs(b, "#4a5468", "#5a3824", "#3a261c", knee=False, harness=False)
    for x, z, c in ((0.62, 2.50, "#a8442c"), (-0.66, 3.14, "#4a7a74")):
        b.box((x, -0.80 if z < 2.8 else -0.70, z), (0.32, 0.10, 0.30), m("cloth", c, 0.9), "Torso", bevel=0.02, rot=(0.0, 0.2, 0), seg=2)
    ca = m("knit", "#6a4a38", 0.95)
    b.sphere((0, 0.05, 5.10), 0.80, ca, "Head", scale=(1.04, 1.08, 0.46), cut_below=-0.25, seg=30)
    b.box((0, -0.72, 5.06), (0.96, 0.52, 0.09), ca, "Head", bevel=0.04, rot=(0.16, 0, 0))


def baker(b, skin, rig=None):
    """The baker: a white double-breasted jacket, a floury apron, a tall puffed hat, a rolling pin."""
    b.skin = skin
    vest(b, "#f0e8dc", "#f7f2ea", "#c8a078", belly=0.96, chain=False, tie="#c8442c")
    legs(b, "#6a7c94", "#4a3428", "#3a261c", knee=False, harness=False)
    ap, wh = m("canvas", "#fbf6ec", 0.95), m("cloth", "#ffffff", 0.9)
    for s, _, leg in SIDES:
        b.box((0.36 * s, -0.66, 1.56), (0.76, 0.06, 1.02), ap, leg, bevel=0.03, seg=2)
        b.box((0.36 * s, -0.69, 1.12), (0.76, 0.05, 0.10), m("cloth", "#c8442c", 0.85), leg, bevel=0.015, seg=2)
    b.box((0, 0, 2.20), (2.16, 1.20, 0.18), ap, "Torso", bevel=0.05)
    b.cyl((0, 0, 5.22), 0.70, 0.30, wh, "Head", seg=36)
    for k in range(9):
        a = k / 9 * 2 * PI
        b.sphere((math.sin(a) * 0.50, math.cos(a) * 0.50, 5.72 + 0.04 * (k % 2)), 0.40, wh, "Head", seg=16)
    b.sphere((0, 0, 5.92), 0.52, wh, "Head", seg=18)
    b.cyl((-0.72, 0.62, 2.62), 0.11, 1.1, m("wood", "#c8965a", 0.8), "Torso", rot=(0, 0.35, 0), seg=14)


def general(b, skin, rig=None):
    """The general: navy coat with far too many medals, epaulettes, a plumed helmet and a moustache wider than his head."""
    coat(b, "#27385e", "#c8a040", "#b02a30", plate=BRASS, rows=0, bottom=1.30, emblem="#f0c860", high=True, pads=False, kind="cloth", cuff="#b02a30")
    belt(b, "#f0e6d0")
    legs(b, "#f0ece0", "#1c1a20", "#c8a040", plate=BRASS, harness=False)
    b.skin = skin
    go, wh = brass(), m("cloth", "#f8f4ec", 0.8)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.16), (0.92, 0.92, 0.40), wh, arm, bevel=0.11)
        b.box((1.42 * s, 0, 4.03), (1.16, 0.96, 0.12), go, arm, bevel=0.05)
        for k in range(13):
            a = -PI / 2 + PI * k / 12
            b.cyl((1.42 * s + 0.62 * math.cos(a) * s, 0.50 * math.sin(a), 3.88), 0.05, 0.34, go, arm, seg=8)
        for k in range(4):
            b.sphere((0.40 * s, -0.60, 2.55 + 0.36 * k), 0.07, go, "Torso", scale=(1, 0.6, 1), seg=10)
            Z.tube(b, [(0.12 * s, -0.60, 2.55 + 0.36 * k), (0.34 * s, -0.61, 2.55 + 0.36 * k)], 0.03, go, "Torso", seg=6)
    cols = ("#c8322c", "#3a78c8", "#3a9a5a", "#e8a02a", "#8a4ac8")
    for k in range(9):                                                                 # medals
        x, z = 0.58 + 0.17 * (k % 3), 3.60 - 0.34 * (k // 3)
        b.box((x, -0.60, z), (0.12, 0.04, 0.16), m("cloth", cols[k % 5], 0.8), "Torso", bevel=0.01, seg=1)
        b.cyl((x, -0.625, z - 0.14), 0.075, 0.04, go, "Torso", rot=X90, seg=12)
    mo = m("hair_main", "#e8e2d8", 0.5)
    for s in (1, -1):                                                                  # the moustache
        for j in range(5):
            Z.tube(b, [(0.02 * s, -0.70, 4.47 - 0.02 * j), (0.30 * s, -0.86 + 0.02 * j, 4.42 - 0.05 * j), (0.66 * s, -0.78 + 0.03 * j, 4.36 - 0.03 * j), (0.96 * s, -0.66, 4.50 + 0.02 * j), (1.02 * s, -0.62, 4.74 - 0.02 * j), (0.90 * s, -0.62, 4.78 - 0.02 * j)],
                   lambda t: 0.085 * (1 - 0.75 * t) + 0.01, mo, "Head", seg=8)
        b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), mo, "Head", bevel=0.045)
    st = m("metal", "#d0a040", 0.25, 1.0)
    b.sphere((0, 0, 5.04), 0.80, st, "Head", scale=(1, 1.04, 0.78), cut_below=-0.02, seg=34)
    b.cyl((0, 0, 5.03), 0.86, 0.10, st, "Head", seg=36)
    b.box((0, -0.80, 5.02), (0.90, 0.40, 0.06), st, "Head", bevel=0.03, rot=(0.25, 0, 0))
    seed(b, (0, -0.84, 5.34), 0.20, m("cloth", "#b02a30", 0.6), "Head", y=-1)
    r = random.Random(5)
    for k in range(34):
        t = k / 33
        x = (r.random() - 0.5) * 0.16
        Z.tube(b, [(x * 0.4, -0.20 + 0.7 * t, 5.60 - 0.12 * t), (x, -0.12 + 0.95 * t, 6.10 - 0.25 * t), (x * 1.6, 0.05 + 1.25 * t, 6.18 - 0.75 * t)], lambda q: 0.075 * (1 - 0.7 * q), m("cloth", "#c8322c", 0.9), "Head", seg=6)


def dress(b, main, apr, trim, shirt):
    F.skirt(b, main, 2.16, 0.62, x=0.56, y=0.58, flare=0.34)
    ap, ed = m("canvas", apr, 0.95), m("cloth", trim, 0.8)
    b.box((0, -0.60, 3.05), (1.10, 0.06, 1.0), ap, "Torso", bevel=0.03)
    for s, _, leg in SIDES:
        b.box((0.32 * s, -0.80, 1.44), (0.66, 0.05, 1.26), ap, leg, bevel=0.02, rot=(-0.10, 0, 0), seg=2)
        b.box((0.32 * s, -0.875, 0.92), (0.66, 0.04, 0.12), ed, leg, bevel=0.01, seg=1)
        b.box((0.46 * s, -0.60, 3.74), (0.13, 0.07, 0.60), ed, "Torso", bevel=0.02)
        b.box((0.5 * s, 0, 0.55), (0.80, 0.82, 0.9), m("leather", "#5a3824", 0.6), leg, bevel=0.1)
        b.box((0.5 * s, -0.10, 0.13), (0.92, 1.18, 0.26), m("leather", "#3c261a", 0.6), leg, bevel=0.09)
    seed(b, (0, -0.65, 3.0), 0.24, ed, y=-1)


def mom(b, skin, rig=None):
    """Mom: a teal dress with a cream apron, rolled sleeves, a pencil behind her ear."""
    b.skin = skin
    vest(b, "#2f7a78", "#f4ecdc", "#1f4f50", chain=False)
    dress(b, "#2f7a78", "#fbf4e4", "#e0a02a", "#f4ecdc")
    b.box((0, 0, 2.20), (2.14, 1.18, 0.20), m("cloth", "#e0a02a", 0.8), "Torso", bevel=0.05)
    b.cyl((0.74, -0.22, 4.86), 0.045, 0.80, m("wood", "#f0b030", 0.6), "Head", rot=(1.35, 0, 0), seg=6)
    b.cyl((0.74, -0.66, 4.96), 0.045, 0.12, m("wood", "#e8c8a0", 0.6), "Head", radius2=0.01, rot=(1.35, 0, 0), seg=6)


def sister(b, skin, rig=None):
    """The little sister: a red hooded cape over a cream dress, striped socks, a paper dandelion."""
    b.skin = skin
    vest(b, "#d8483a", "#fbf2e2", "#8a2420", chain=False, sleeves=2.4)
    F.skirt(b, "#d8483a", 2.16, 1.10, x=0.56, y=0.58, flare=0.40)
    for s, _, leg in SIDES:
        for k in range(6):
            b.box((0.5 * s, 0, 0.42 + 0.16 * k), (0.84, 0.86, 0.165), m("knit", "#fbf2e2" if k % 2 else "#f0b030", 0.95), leg, bevel=0.03, seg=2)
        b.box((0.5 * s, -0.10, 0.17), (0.94, 1.20, 0.34), m("leather", "#6a3a24", 0.55), leg, bevel=0.12, seg=4)
        b.box((0.5 * s, -0.40, 0.38), (0.88, 0.14, 0.08), m("leather", "#4a2418", 0.55), leg, bevel=0.02, seg=2)
    F.mantle(b, "#d8483a", x=1.14, y=0.72, drop=0.70, hem="#fbf2e2")
    for s in (1, -1):
        b.sphere((0.16 * s, -0.80, 3.86), 0.12, m("cloth", "#fbf2e2", 0.8), "Torso", scale=(1.3, 0.6, 0.9), seg=10)


def folka(b, skin, rig=None):
    """Townsman: waistcoat, cap, a leather tool apron."""
    b.skin = skin
    vest(b, "#3a5a8a", "#ece4d2", "#4a3020", tie="#c8a03a")
    legs(b, "#5a5046", "#4a2f20", "#3a261c", knee=False, harness=False)
    ca = m("knit", "#4a4a56", 0.95)
    b.sphere((0, 0.05, 5.08), 0.79, ca, "Head", scale=(1.03, 1.08, 0.46), cut_below=-0.25, seg=26)
    b.box((0, -0.72, 5.04), (0.94, 0.50, 0.09), ca, "Head", bevel=0.04, rot=(0.16, 0, 0))


def folkb(b, skin, rig=None):
    """Townswoman: dress, apron, shawl."""
    b.skin = skin
    vest(b, "#b8506a", "#f4ecdc", "#6a2438", chain=False)
    dress(b, "#b8506a", "#f7eede", "#6a2438", "#f4ecdc")
    F.mantle(b, "#e8d8b8", x=1.13, y=0.71, drop=0.55, hem="#6a2438", kind="knit")


# ---------- the giant forms ----------
def tiles(b, bone, cx, cy, cz, hx, hy, hz, put, w, h, seed_=1, faces=("-y", "+y", "-x", "+x", "+z")):
    """Calls put(centre, size, normal axis, sign, random) for a running bond over the sides of a block."""
    r = random.Random(seed_)
    for f in faces:
        sg = -1 if f[0] == "-" else 1
        if f[1] == "z":
            nx, ny = max(1, round(2 * hx / w)), max(1, round(2 * hy / h))
            for i in range(nx):
                for j in range(ny):
                    put((cx - hx + (i + 0.5) * 2 * hx / nx, cy - hy + (j + 0.5) * 2 * hy / ny, cz + sg * hz), (2 * hx / nx, 2 * hy / ny, 0), "z", sg, r)
            continue
        half = hx if f[1] == "y" else hy
        nr = max(1, round(2 * hz / h))
        for j in range(nr):
            z = cz - hz + (j + 0.5) * 2 * hz / nr
            n = max(1, round(2 * half / w))
            ww = 2 * half / n
            cells = [(-half + (i + 0.5) * ww, ww) for i in range(n)] if j % 2 == 0 else [(-half + ww * 0.25, ww * 0.5)] + [(-half + (i + 1) * ww, ww) for i in range(n - 1)] + [(half - ww * 0.25, ww * 0.5)]
            for u, cw in cells:
                c = (cx + u, cy + sg * hy, z) if f[1] == "y" else (cx + sg * hx, cy + u, z)
                put(c, (cw, 0, 2 * hz / nr) if f[1] == "y" else (0, cw, 2 * hz / nr), f[1], sg, r)


BODY = [("Torso", 0, 0, 3.0, 1.0, 0.52, 1.0), ("LeftArm", 1.5, 0, 3.0, 0.5, 0.5, 1.0), ("RightArm", -1.5, 0, 3.0, 0.5, 0.5, 1.0), ("LeftLeg", 0.5, 0, 1.0, 0.49, 0.5, 1.0), ("RightLeg", -0.5, 0, 1.0, 0.49, 0.5, 1.0)]


def masonry(b, mats, w, h, th, gap, seed_, jitter=0.03, bevel=0.03, tilt=0.0, core=None, skip=0.0, rows_faces=("-y", "+y", "-x", "+x", "+z")):
    for i, (bone, *q) in enumerate(BODY):
        if core:
            b.box((q[0], q[1], q[2]), (q[3] * 2 - 0.02, q[4] * 2 - 0.02, q[5] * 2 - 0.02), core, bone, bevel=0.05)

        def put(c, s, ax, sg, r, bone=bone):
            if r.random() < skip:
                return
            t = th * (0.8 + 0.6 * r.random())
            off = r.random() * jitter
            cc, ss = list(c), [max(0.03, v - gap) for v in s]
            k = "xyz".index(ax)
            cc[k] += sg * (off + t * 0.2)
            ss[k] = t
            b.box(tuple(cc), tuple(ss), mats[int(r.random() * len(mats))], bone, bevel=bevel, seg=1, rot=tuple((r.random() - 0.5) * tilt for _ in range(3)))
        tiles(b, bone, *q, put, w, h, seed_ + i * 7, rows_faces)


def glow(col):
    return m("glow", col, 0.4)


def common(b, skin, rig=None):
    """Common: the uncle as big as a house. He wears the roof he went through: tiles, beams, a chimney for a hat."""
    uncle(b, skin, rig)
    cu, cd, wo, bk = m("wood", "#8a5a34", 0.8), m("plaster", "#c86a3c", 0.7), m("wood", "#5a3822", 0.8), m("plaster", "#b05038", 0.8)
    r = random.Random(8)
    for j in range(4):                                                                 # a ring of roof tiles round the shoulders
        n = 26 + 4 * j
        for k in range(n):
            a = 2 * PI * k / n + 0.1 * j
            R = 1.05 + 0.22 * j
            if r.random() < 0.10:
                continue
            b.box((math.sin(a) * R * 1.28, -math.cos(a) * R * 0.86, 4.22 - 0.16 * j), (0.27, 0.36, 0.06), m("plaster", ("#c86a3c", "#b85a30", "#d88048", "#5a9a86")[int(r.random() * 3.4)], 0.6), "Torso", bevel=0.02, rot=(0.52 + 0.1 * r.random(), 0, a), seg=1)
    for k in range(9):
        a = 2 * PI * k / 9
        b.box((math.sin(a) * 1.95, -math.cos(a) * 1.35, 3.66), (0.16, 0.9, 0.16), wo, "Torso", bevel=0.02, rot=(0.5, 0.2 * (r.random() - 0.5), a), seg=1)
    for s in (1, -1):                                                                  # torn sleeves
        for k in range(8):
            a = k * PI / 4
            b.box((1.5 * s + math.sin(a) * 0.55, -math.cos(a) * 0.55, 2.50 - 0.05 * (k % 3)), (0.30, 0.05, 0.36), m("canvas", "#e8e2d4", 0.9), SIDES[0][1] if SIDES[0][0] == s else SIDES[1][1], bevel=0.01, rot=(0.15, 0.3 * (r.random() - 0.5), a), seg=1)
    for j in range(5):                                                                 # the chimney
        for k in range(8):
            a = 2 * PI * (k + 0.5 * (j % 2)) / 8
            b.box((0.26 + math.sin(a) * 0.30, 0.10 - math.cos(a) * 0.30, 5.52 + 0.16 * j), (0.25, 0.12, 0.145), bk, "Head", bevel=0.02, rot=(0, 0, a), seg=1)
    b.cyl((0.26, 0.10, 6.34), 0.40, 0.10, cd, "Head", seg=16)


def rare(b, skin, rig=None):
    """Rare: the baker made of stone. Slabs with glowing blue seams, moss, a stone hat, a flour-white slab for an apron."""
    core = glow("#2f8cff")
    rk = [m("plaster", c, 0.9) for c in ("#6f7c92", "#5c6880", "#8492a8", "#4e586e", "#76849c")]
    masonry(b, rk, 0.46, 0.40, 0.26, 0.05, 11, jitter=0.10, bevel=0.07, tilt=0.20, core=core)
    r = random.Random(2)
    lm = m("plaster", "#dfe4ea", 0.9)
    for k in range(14):                                                                # belly boulders, the slab apron
        a, z = r.uniform(-1.2, 1.2), r.uniform(2.2, 3.2)
        b.box((math.sin(a) * 0.72, -0.62 - 0.26 * math.cos(a), z), (0.46, 0.34, 0.42), rk[k % 5], "Torso", bevel=0.09, seg=1, rot=(r.random(), r.random(), r.random()))
    b.box((0, -0.96, 2.72), (0.98, 0.16, 1.15), lm, "Torso", bevel=0.05, rot=(0.06, 0, 0.0), seg=2)
    seed(b, (0, -1.06, 2.75), 0.28, glow("#8fd0ff"), y=-1)
    mo = m("knit", "#5a8a4a", 1.0)
    for s, arm, leg in SIDES:
        for k in range(9):                                                             # big shoulders and fists
            a = k * 0.7
            b.box((1.58 * s + 0.44 * math.cos(a) * s, 0.42 * math.sin(a), 3.92 + 0.16 * (k % 3)), (0.62, 0.58, 0.52), rk[k % 5], arm, bevel=0.11, seg=1, rot=(a, k, a * 0.5))
        b.box((1.5 * s, 0, 2.02), (1.36, 1.36, 0.80), rk[1], arm, bevel=0.16, seg=2)
        for k in range(4):
            b.box((1.5 * s + 0.48 - 0.32 * k, -0.68, 1.98), (0.29, 0.26, 0.46), rk[2], arm, bevel=0.07, seg=1)
        for k in range(12):
            b.sphere((1.5 * s + r.uniform(-0.7, 0.7), r.uniform(-0.55, 0.6), 4.30 + 0.06 * r.random()), r.uniform(0.10, 0.22), mo, arm, scale=(1.2, 1.2, 0.6), seg=8)
        b.box((0.5 * s, -0.12, 0.20), (1.14, 1.40, 0.44), rk[3], leg, bevel=0.10, seg=1)
    for k in range(12):                                                                # a jaw and a hat of rock
        a = PI * (0.32 + 1.36 * k / 11)
        b.box((math.sin(a) * 0.70, -math.cos(a) * 0.70, 4.40 + 0.12 * (k % 2)), (0.36, 0.26, 0.56), rk[k % 5], "Head", bevel=0.07, seg=1, rot=(0, 0.1, a))
    for k in range(10):
        a = 2 * PI * k / 10
        b.box((math.sin(a) * 0.56, -math.cos(a) * 0.56, 5.26), (0.44, 0.34, 0.32), rk[(k + 2) % 5], "Head", bevel=0.07, seg=1, rot=(0, 0, a))
        b.box((math.sin(a) * 0.62, -math.cos(a) * 0.62, 5.66 + 0.06 * (k % 2)), (0.52, 0.46, 0.46), lm if k % 3 else rk[2], "Head", bevel=0.13, seg=1, rot=(0.2, 0.1 * k, a))
    b.box((0, 0, 5.92), (1.0, 1.0, 0.46), lm, "Head", bevel=0.16, seg=1, rot=(0.1, 0.1, 0.5))


def epic(b, skin, rig=None):
    """Epic: the general as a walking furnace. Black plates over a violet-orange fire, a burning moustache, a helmet of flames."""
    core = glow("#ff6a1c")
    bk = [m("metal", c, 0.42, 1.0) for c in ("#2a2430", "#1e1a26", "#382c40")]
    masonry(b, bk, 0.50, 0.42, 0.20, 0.085, 23, jitter=0.07, bevel=0.05, tilt=0.12, core=core)
    vi, ye = glow("#b04aff"), glow("#ffd060")
    r = random.Random(6)

    def flame(p, d, ln, w, mt, bone):
        p, d = np.array(p, float), np.array(d, float)
        s = np.cross(d, (0.3, 1, 0.2))
        s /= np.linalg.norm(s)
        Z.tube(b, [p, p + d * ln * 0.35 + s * 0.10 * ln, p + d * ln * 0.72 - s * 0.08 * ln, p + d * ln + s * 0.10 * ln], lambda t: w * (1 - t) ** 0.7 + 0.004, mt, bone, seg=7)
    for s, arm, leg in SIDES:
        F_ = m("metal", "#6a3a9a", 0.3, 1.0)
        for k in range(3):
            b.sphere((1.56 * s, 0, 3.96 - 0.16 * k), 0.80 + 0.05 * k, F_ if k % 2 else bk[0], arm, scale=(0.95, 0.95, 0.62), cut_below=0.12, seg=24)
        for k in range(12):
            a = k * PI / 6
            flame((1.56 * s + 0.45 * math.cos(a), 0.45 * math.sin(a), 4.25), (0.35 * math.cos(a) + 0.2 * s, 0.35 * math.sin(a), 1.0), r.uniform(0.6, 1.2), 0.15, (core, vi, ye)[k % 3], arm)
        b.box((1.5 * s, 0, 2.06), (1.22, 1.22, 0.66), bk[1], arm, bevel=0.12, seg=2)
        for k in range(4):
            Z.tube(b, [(1.5 * s + 0.42 - 0.28 * k, -0.56, 2.10), (1.5 * s + 0.42 - 0.28 * k, -0.86, 1.94), (1.5 * s + 0.42 - 0.28 * k, -0.92, 1.66)], lambda t: 0.12 * (1 - 0.8 * t), bk[2], arm, seg=6)
        b.box((0.5 * s, -0.14, 0.22), (1.12, 1.42, 0.46), bk[1], leg, bevel=0.10, seg=2)
        for j in range(4):
            Z.tube(b, [(0.02 * s, -0.74, 4.46), (0.40 * s, -0.94, 4.36 - 0.05 * j), (0.90 * s, -0.80, 4.42 - 0.03 * j), (1.28 * s, -0.66, 4.82 + 0.10 * j), (1.20 * s, -0.62, 5.10 + 0.12 * j)], lambda t: 0.13 * (1 - t) ** 0.8 + 0.01, (ye, core, vi, core)[j], "Head", seg=8)
    b.sphere((0, 0, 5.02), 0.84, bk[0], "Head", scale=(1, 1.04, 0.72), cut_below=-0.02, seg=30)
    b.cyl((0, 0, 5.02), 0.90, 0.12, m("metal", "#6a3a9a", 0.3, 1.0), "Head", seg=32)
    for k in range(26):
        t = k / 25
        flame((0.10 * math.sin(k * 2.1), -0.55 + 1.2 * t, 5.40 + 0.22 * math.sin(PI * t)), (0.18 * math.sin(k), 0.30 + 0.5 * t, 1.0), 1.0 + 0.6 * math.sin(PI * t), 0.19, (core, ye, vi)[k % 3], "Head")
    b.cyl((0, -0.60, 3.10), 0.46, 0.16, m("metal", "#6a3a9a", 0.3, 1.0), "Torso", rot=X90, seg=28)
    b.cyl((0, -0.66, 3.10), 0.34, 0.10, ye, "Torso", rot=X90, seg=28)
    for k in range(3):
        b.box((0, -0.73, 2.94 + 0.16 * k), (0.62, 0.05, 0.05), bk[1], "Torso", bevel=0.015, seg=1)


def legend(b, skin, rig=None):
    """Legendary: Juno in gold and white marble, a sun ring behind her head, clouds round her shoulders."""
    go, gd, ma, gl = m("metal", "#f0b83c", 0.22, 1.0), m("metal", "#c8862a", 0.3, 1.0), m("plaster", "#f4efe6", 0.5), glow("#ffe08a")
    for bone, *q in BODY:
        b.box((q[0], q[1], q[2]), (q[3] * 2, q[4] * 2, q[5] * 2), ma, bone, bevel=0.12, seg=4)
    F.scales(b, (go, gd), "Torso", 0, 1.03, 0.55, 2.35, 3.95, 0.30)
    for s, arm, leg in SIDES:
        F.scales(b, (go, gd), arm, 1.5 * s, 0.54, 0.54, 2.30, 3.10, 0.24)
        F.scales(b, (go, gd), leg, 0.5 * s, 0.52, 0.53, 0.45, 1.25, 0.24)
        for k in range(4):
            b.sphere((1.55 * s + 0.06 * k * s, 0, 4.02 - 0.17 * k), 0.74 + 0.05 * k, (go, gd)[k % 2], arm, scale=(1, 0.95, 0.60), cut_below=0.10, seg=28)
        for k in range(4):                                                             # wing feathers on the shoulders
            Z.tube(b, [(1.6 * s, 0.30, 4.1), (2.1 * s + 0.1 * k * s, 0.62, 4.5 + 0.16 * k), (2.3 * s + 0.20 * k * s, 0.95, 5.0 + 0.34 * k)], lambda t: 0.17 * (1 - t) ** 0.6 + 0.01, go, arm, seg=8, flat=0.35)
        b.box((1.5 * s, 0, 2.12), (1.02, 1.02, 0.46), gd, arm, bevel=0.12, seg=2)
        b.box((0.5 * s, -0.12, 0.20), (1.06, 1.36, 0.42), gd, leg, bevel=0.12, seg=2)
    seed(b, (0, -0.70, 3.24), 0.42, gl, y=-1)
    F.skirt(b, "#fbf6ea", 2.16, 0.95, x=0.58, y=0.60, flare=0.30, hem="#f0b83c")
    t = np.linspace(0, 2 * PI, 80)
    for R, r_ in ((1.55, 0.07), (1.34, 0.03)):                                         # the sun ring
        Z.tube(b, np.stack([np.sin(t) * R, np.full(80, 0.62), 4.9 + np.cos(t) * R], -1), r_, gl if R < 1.5 else go, "Head", seg=8)
    for k in range(24):
        a = k * PI / 12
        ln = 0.75 if k % 2 == 0 else 0.40
        Z.tube(b, [(math.sin(a) * 1.6, 0.62, 4.9 + math.cos(a) * 1.6), (math.sin(a) * (1.6 + ln), 0.62, 4.9 + math.cos(a) * (1.6 + ln))], lambda q: 0.09 * (1 - q) + 0.005, go, "Head", seg=6)
    b.box((0, -0.62, 5.02), (0.86, 0.12, 0.16), go, "Head", bevel=0.05)
    b.sphere((0, -0.72, 5.06), 0.10, m("gloss", "#c8322c", 0.1), "Head", seg=12)


def bigme(b, skin, rig=None):
    """The hero's own giant: a town that stands up. Brick by brick, copper roofs for shoulders, lit windows, chimneys, pipes, a clock in the chest."""
    core = glow("#ffb030")
    bk = [m("plaster", c, 0.85) for c in ("#b4553a", "#a04830", "#c4684a", "#8e3f2c", "#cc7a56")]
    masonry(b, bk, 0.40, 0.21, 0.16, 0.035, 31, jitter=0.05, bevel=0.025, tilt=0.04, core=core, skip=0.035)
    co, cv, st, br, ir = copper(), m("metal", "#5aa08a", 0.5, 0.7), m("plaster", "#e8dfcf", 0.8), brass(), m("metal", "#34303a", 0.4, 1.0)
    wi = m("glow", "#ffc45a", 0.4)
    r = random.Random(12)

    def window(x, y, z, bone, ax="y", sg=-1, w=0.26, h=0.36):
        sz = lambda a, d, c: (a, d, c) if ax == "y" else (d, a, c)
        o = lambda k: (x, y + sg * k, z) if ax == "y" else (x + sg * k, y, z)
        b.box(o(0.10), sz(w + 0.14, 0.14, h + 0.14), st, bone, bevel=0.03, seg=2)
        b.box(o(0.16), sz(w, 0.06, h), wi, bone, bevel=0.02, seg=1)
        b.box(o(0.195), sz(0.035, 0.03, h), st, bone, bevel=0.008, seg=1)
        b.box(o(0.195), sz(w, 0.03, 0.035), st, bone, bevel=0.008, seg=1)
        c = o(0.19)
        b.box((c[0], c[1], z - h / 2 - 0.09), sz(w + 0.22, 0.16, 0.07), st, bone, bevel=0.02, seg=1)
    # the clock in the chest
    b.cyl((0, -0.66, 3.26), 0.52, 0.20, br, "Torso", rot=X90, seg=40)
    b.cyl((0, -0.76, 3.26), 0.44, 0.06, m("cloth", "#fbf4e0", 0.6), "Torso", rot=X90, seg=40)
    for k in range(12):
        a = k * PI / 6
        b.box((math.sin(a) * 0.36, -0.80, 3.26 + math.cos(a) * 0.36), (0.035, 0.03, 0.10), ir, "Torso", bevel=0.005, rot=(0, a, 0), seg=1)
    for a, ln, w in ((0.9, 0.30, 0.05), (-1.1, 0.22, 0.065)):
        b.box((math.sin(a) * ln / 2, -0.815, 3.26 + math.cos(a) * ln / 2), (w, 0.03, ln), ir, "Torso", bevel=0.01, rot=(0, a, 0), seg=1)
    for x in (-0.68, 0.68):
        window(x, -0.56, 2.52, "Torso")
        window(x, 0.56, 3.40, "Torso", sg=1)
        window(x, 0.56, 2.60, "Torso", sg=1)
    window(0, 0.56, 3.0, "Torso", sg=1, w=0.32, h=0.46)
    b.box((0, 0, 2.12), (2.24, 1.28, 0.20), st, "Torso", bevel=0.05, seg=2)            # cornices
    b.box((0, 0, 4.02), (2.24, 1.28, 0.16), st, "Torso", bevel=0.05, seg=2)
    for k in range(13):
        for y in (-0.62, 0.62):
            b.box((-1.0 + k * 0.167, y, 3.90), (0.09, 0.12, 0.12), st, "Torso", bevel=0.02, seg=1)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        for j in range(5):                                                             # copper roofs on the shoulders, scale by scale
            R = 0.30 + 0.17 * j
            n = 7 + 4 * j
            for k in range(n):
                a = 2 * PI * (k + 0.5 * (j % 2)) / n
                b.box((x + 0.06 * s + math.sin(a) * R, -math.cos(a) * R, 4.58 - 0.17 * j), (0.27, 0.34, 0.05), co if r.random() > 0.22 else cv, arm, bevel=0.015, rot=(0.70, 0, a), seg=1)
        b.cyl((x + 0.06 * s, 0, 4.78), 0.16, 0.34, br, arm, radius2=0.02, seg=14)
        for y, hh in ((0.34, 0.75), (-0.05, 0.0)):
            if hh:                                                                     # a chimney behind each shoulder
                for j in range(5):
                    for k in range(4):
                        a = k * PI / 2
                        b.box((x + 0.36 * s + math.sin(a) * 0.12, y + 0.22 - math.cos(a) * 0.12, 4.12 + 0.17 * j), (0.26, 0.10, 0.15), bk[(j + k) % 5], arm, bevel=0.02, rot=(0, 0, a), seg=1)
                b.box((x + 0.36 * s, y + 0.22, 4.97), (0.44, 0.44, 0.09), st, arm, bevel=0.02, seg=1)
                b.cyl((x + 0.36 * s, y + 0.22, 5.12), 0.11, 0.24, co, arm, seg=12)
        window(x, -0.54, 3.42, arm)
        window(x + 0.54 * s, 0, 3.30, arm, "x", s)
        b.box((x, 0, 2.62), (1.26, 1.26, 0.14), st, arm, bevel=0.04, seg=2)            # cuffs, fists of dressed stone
        fs = m("plaster", "#d8cbb6", 0.8)
        b.box((x, 0, 2.10), (1.30, 1.30, 0.78), fs, arm, bevel=0.14, seg=3)
        for k in range(4):
            b.box((x + 0.47 - 0.313 * k, -0.68, 2.10), (0.285, 0.24, 0.56), fs, arm, bevel=0.07, seg=2)
            b.box((x + 0.47 - 0.313 * k, -0.81, 2.32), (0.16, 0.05, 0.08), br, arm, bevel=0.02, seg=1)
        Z.tube(b, [(x + 0.60 * s, 0.30, 4.0), (x + 0.64 * s, 0.30, 3.2), (x + 0.60 * s, 0.42, 2.7)], 0.055, co, arm, seg=8)
        window(0.52 * s, -0.54, 1.36, leg)
        window(0.5 * s, 0.54, 1.30, leg, sg=1)
        b.box((0.5 * s, 0, 0.80), (1.14, 1.16, 0.12), st, leg, bevel=0.04, seg=2)
        b.box((0.5 * s, 0, 0.44), (1.10, 1.14, 0.62), co, leg, bevel=0.10, seg=3)
        b.box((0.5 * s, -0.20, 0.20), (1.14, 1.50, 0.40), co, leg, bevel=0.13, seg=3)
        for k in range(5):
            b.sphere((0.5 * s - 0.40 + 0.20 * k, -0.72, 0.56), 0.04, br, leg, seg=6)
    b.box((0, -0.64, 2.12), (0.50, 0.14, 0.34), br, "Torso", bevel=0.05, seg=2)
    seed(b, (0, -0.73, 2.13), 0.13, ir, y=-1)
    scarf(b, YEL)
    for k in range(7):                                                                 # copper ear guards and brow
        a = 1.30 + 0.12 * k
        for s in (1, -1):
            b.box((math.sin(a) * 0.71 * s, -math.cos(a) * 0.71, 4.62), (0.16, 0.07, 0.62 - 0.04 * abs(k - 3)), co if k % 2 else cv, "Head", bevel=0.02, rot=(0, 0, a * s), seg=1)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_dandelion", "#f0d494", "#fff8e0", "#f0b88e"), "sister": (sister, "anime_puffbuns", "#f0d494", None, "#f4c09a"), "mom": (mom, "anime_ponytail", "#e4c07c", None, "#eeb48c"),
    "uncle": (uncle, None, "#c8a868", None, "#e0a07a"), "baker": (baker, None, "#5a3a24", None, "#e8b08a"), "general": (general, None, None, None, "#eeb090"),
    "juno": (juno, "anime_comet", "#b8302a", "#ffb060", "#e8b48e"), "fightera": (fightera, "anime_crop", "#3a2a24", None, "#dca47c"), "fighterb": (fighterb, "anime_bob", "#5a3a2a", None, "#eab894"),
    "flyer": (flyer, "anime_crop", "#4a3428", None, "#e4b08a"), "folka": (folka, None, "#3a2a24", None, "#dca47c"), "folkb": (folkb, "anime_bob", "#7a4a2a", None, "#eab894"),
    "common": (common, None, "#c8a868", None, "#e0a07a"), "rare": (rare, None, None, None, "#8492a8"), "epic": (epic, None, None, None, "#4a3040"),
    "legend": (legend, "anime_comet", "#ffcf5a", "#fff4c8", "#f8e2c0"), "bigme": (bigme, "anime_dandelion", "#d8823c", "#ffb868", "#c87a56"),
}


def main(names):
    for w in names or CAST:
        L.reset()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        if st and st not in H.STYLES:
            st = {"anime_ponytail": "anime_samurai"}.get(st, "anime_bob")
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        if st:
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c8322c", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        elif col:                                                                   # short hair under a hat
            hm = L.mat("hair_main", col, 0.42)
            for s in (1, -1):
                b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), hm, "Head", bevel=0.045)
            for k in range(9):
                a = PI + (k - 4) * 0.27
                b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.72 - 0.05 * (k % 2)), 0.17, hm, "Head", scale=(1, 0.7, 1.7), seg=10)
        C.finish(b, rig, "Outfit")
        if w == "flyer":                                                                # sixty of them fly at once: far fewer triangles
            for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
                md = ob.modifiers.new("Lite", "DECIMATE")
                md.ratio = 0.16
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.modifier_move_to_index(modifier="Lite", index=0)
                bpy.ops.object.modifier_apply(modifier="Lite")
        L.export_glb(os.path.join(OUT, f"gw_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
