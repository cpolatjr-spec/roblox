"""The cast of "In This Town, the Maze MOVES at Night": maze runners from a meadow village. Linen tunics, leather harnesses with
small layered plates, a map tube on the back, a coil of rope, wrapped forearms. The showpieces are the shoes: one design per rank.

Run: .venv/bin/python blender/build_maze_cast.py [names]
  -> assets/mz_<hero|nova|neighbor|baker|mom|runa|runb>.glb and assets/mz_shoes.glb (every pair on its own, for the beauty shots)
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
Y90 = (0, PI / 2, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
LEA, LEAD, BRASS, LINEN = "#7a4a28", "#3c2415", "#d8a048", "#e4d8bc"


# ---------- hair for this film ----------
def anime_runner(h):
    """The hero: wind-blown tufts that all lean back and to one side, as if he never stops running, a split fringe."""
    line = H.hairline(0.40, -0.04, -0.46)
    h.cap(line, off=0.07)
    H.sides(h, 0.10, line, w=0.36, sw=0.10)
    for az, s0, d, ln, w in ((0.0, 0.10, (0.25, 0.55, 0.95), 0.72, 0.54), (-0.7, 0.22, (-0.25, 0.55, 0.95), 0.74, 0.52), (0.7, 0.22, (0.75, 0.50, 0.80), 0.72, 0.52), (-1.3, 0.38, (-0.70, 0.75, 0.45), 0.74, 0.50), (1.3, 0.38, (1.0, 0.65, 0.40), 0.74, 0.50),
                              (3.14, 0.12, (0.15, 1.0, 0.95), 0.86, 0.56), (-2.4, 0.32, (-0.35, 1.0, 0.65), 0.92, 0.56), (2.4, 0.32, (0.70, 1.0, 0.60), 0.92, 0.56), (3.14, 0.38, (0.15, 1.0, 0.35), 0.95, 0.58), (-2.5, 0.60, (-0.4, 1.0, 0.0), 0.66, 0.50), (2.5, 0.60, (0.6, 1.0, 0.0), 0.66, 0.50), (3.14, 0.64, (0.1, 1.0, -0.1), 0.62, 0.52)):
        h.spike(az, s0, d, ln, w, bend=(0.05, 0.10, -0.24), th=w * 0.55)
    h.bangs(((0.10, -0.95, -0.04, 0.32), (0.05, -0.58, 0.10, 0.34), (0.05, -0.18, 0.04, 0.32), (0.15, 0.32, 0.16, 0.34), (0.25, 0.68, 0.06, 0.34), (0.42, 1.02, -0.06, 0.32)))


def anime_comet(h):
    """Nova: a high tail that streams back like the tail of a comet (gold strands in it), two long face locks."""
    line = H.hairline(0.40, -0.02, -0.34)
    h.cap(line, off=0.07)
    H.pulled(h, PI, 0.30, 26, line)
    root = H.scalp(PI, 0.30, 0.12)
    for k, (dx, dz, ln, w) in enumerate(((0.0, 0.62, 1.55, 0.42), (0.34, 0.42, 1.65, 0.42), (-0.34, 0.42, 1.65, 0.42), (0.20, 0.10, 1.85, 0.44), (-0.20, 0.10, 1.85, 0.44), (0.0, -0.18, 1.70, 0.42), (0.45, -0.05, 1.35, 0.36), (-0.45, -0.05, 1.35, 0.36))):
        def one(dx=dx, dz=dz, ln=ln, w=w):
            t = np.linspace(0, 1, 16)[:, None]
            d = np.array([dx, 1.0, dz]) / np.linalg.norm([dx, 1.0, dz])
            h.lock(root + d * ln * t + np.array([dx * 0.3, 0.0, -0.75]) * t ** 2.2 * ln * 0.7, w, th=0.24, root=0.4, full=0.45, centre=root - [0, 0.3, 0.2])
        h.streak(one) if k in (0, 3) else one()
    for s in (1, -1):
        h.over(0.80 * s, 0.30, H.z_to_s(-0.40), 0.10, 0.07, sw=0.28 * s, lift=0.10, flick=0.10, w=0.26)
    h.bangs(((0.30, -0.80, 0.02, 0.32), (0.28, -0.40, 0.14, 0.34), (0.28, 0.02, 0.10, 0.32), (0.34, 0.44, 0.18, 0.30), (0.40, 0.84, 0.06, 0.30)))


H.STYLES.update(anime_runner=anime_runner, anime_comet=anime_comet)
H.TIES["anime_comet"] = [tuple(H.scalp(PI, 0.30, 0.16))]


# ---------- the shoes ----------
class Alone:
    """A builder wrapper that ignores bones: the same shoe functions make the loose pairs."""
    def __init__(self, b): self.b = b
    def __getattr__(self, k):
        f = getattr(self.b, k)
        if k == "box": return lambda c, s, mt, bone=None, **q: f(c, s, mt, None, **q)
        if k in ("sphere", "cyl"): return lambda *a, **q: f(*[x for x in a if not isinstance(x, str)], **{**q, "bone": None})
        if k == "_merge": return lambda t, mt, bone, smooth=True, **q: f(t, mt, None, smooth=smooth, **q)
        return f


def base_shoe(b, x, leg, main, dark, sole, glow, lace, toe=None, top=1.02):
    """A chunky high-top: sculpted sole with grooves, toe cap, stitched panels, tongue, crossed laces, a padded collar."""
    mt, dk, so, gl, la, tc = m("leather", main, 0.42), m("leather", dark, 0.45), m("plain", sole, 0.7), L.mat("glow_" + glow.strip("#"), glow, 0.4), m("cloth", lace, 0.8), m("gloss", toe or dark, 0.3)
    for mm, z, h, w in ((so, 0.09, 0.18, 0.485), (gl, 0.185, 0.045, 0.495)):                                                 # a foot-shaped sole; the light sits in it
        b.box((x, 0.12, z), (w * 2, 0.98, h), mm, leg, bevel=min(0.07, h * 0.4), seg=3)
        b.cyl((x, -0.36, z), w, h * 0.96, mm, leg, seg=36)
    for k in range(6):
        for s in (1, -1):
            b.box((x + 0.475 * s, -0.36 + 0.17 * k, 0.09), (0.04, 0.09, 0.13), m("plain", "#17120f", 0.9), leg, bevel=0.01, rot=(0.35, 0, 0))
    b.box((x, 0.06, 0.52), (0.98, 1.00, 0.66), mt, leg, bevel=0.14, seg=4)
    b.box((x, 0.10, 0.86), (0.95, 0.94, 0.34), mt, leg, bevel=0.10, seg=4)
    b.sphere((x, -0.44, 0.25), 0.50, mt, leg, scale=(0.99, 0.66, 0.68), seg=26, cut_below=-0.12)
    b.sphere((x, -0.52, 0.23), 0.46, tc, leg, scale=(1.0, 0.62, 0.52), seg=26, cut_below=-0.10)                                # toe cap
    for s in (1, -1):
        b.box((x + 0.485 * s, 0.05, 0.48), (0.05, 0.62, 0.34), dk, leg, bevel=0.02, rot=(0.28, 0, 0))                          # side panel
        for k in range(7):
            b.sphere((x + 0.512 * s, -0.22 + 0.09 * k, 0.66 + 0.024 * k), 0.016, la, leg, seg=6)                             # stitches
    b.box((x, 0.55, 0.52), (0.46, 0.08, 0.60), dk, leg, bevel=0.03)
    b.box((x, -0.42, 0.62), (0.46, 0.12, 0.74), dk, leg, bevel=0.05, rot=(-0.42, 0, 0))                                      # tongue
    for k in range(4):
        z, y = 0.44 + 0.135 * k, -0.565 + 0.062 * k
        for r in (0.42, -0.42):
            b.cyl((x, y - 0.03, z), 0.030, 0.48, la, leg, rot=(0, PI / 2 + r, 0), seg=8)
        for s in (1, -1):
            b.cyl((x + 0.235 * s, y, z), 0.045, 0.03, m("metal", BRASS, 0.3, 1.0), leg, rot=X90, seg=10)
    for s in (1, -1):
        Z.tube(b, [(x, -0.42, 0.92), (x + 0.13 * s, -0.50, 0.99), (x + 0.20 * s, -0.51, 0.90), (x + 0.04 * s, -0.47, 0.90)], 0.026, la, leg, seg=6)
    def collar(u, v):
        a = 2 * PI * u
        q = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** -0.2
        r = 0.055 * math.cos(2 * PI * v)
        return (x + math.sin(a) * q * (0.505 + r), 0.09 - math.cos(a) * q * (0.50 + r), top + 0.055 * math.sin(2 * PI * v) + 0.05 * math.cos(a) ** 2)
    F.sheet(b, collar, 44, 8, dk, leg, th=0.01)
    return mt, dk, gl


def crystal(b, p, d, r, h, mt, bone):
    d = np.array(d, float) / np.linalg.norm(d)
    p = np.array(p, float)
    rx, ry = -math.asin(max(-1, min(1, d[1]))), math.atan2(d[0], d[2])
    b.cyl(tuple(p + d * h * 0.35), r, h * 0.7, mt, bone, rot=(rx, ry, 0), seg=6, radius2=r * 0.86)
    b.cyl(tuple(p + d * h * 0.85), r * 0.86, h * 0.32, mt, bone, rot=(rx, ry, 0), seg=6, radius2=0.004)


def shoes(b, rank, sides=SIDES):
    for s, _, leg in sides:
        x = 0.5 * s
        if rank == "common":                                                                 # grey felt and stone, a steel spring under the heel
            base_shoe(b, x, leg, "#8d8f96", "#54565e", "#c8c4b8", "#dfe6f0", "#e8e4d8", "#6c6e76")
            st, rk = m("metal", "#c8ced8", 0.22, 1.0), m("stone", "#777a84", 0.9)
            t = np.linspace(0, 1, 60)
            Z.tube(b, np.stack([x + np.cos(t * 2 * PI * 3.5) * 0.17, 0.66 + np.sin(t * 2 * PI * 3.5) * 0.11, 0.20 + 0.62 * t], -1), 0.034, st, leg, seg=6)
            for z in (0.18, 0.84):
                b.cyl((x, 0.66, z), 0.21, 0.05, st, leg, seg=18)
            for q in (1, -1):
                for k in range(3):
                    b.sphere((x + 0.50 * q, -0.10 + 0.20 * k, 0.40 + 0.05 * k), 0.10, rk, leg, scale=(0.5, 1, 0.8), seg=8)
        elif rank == "rare":                                                                 # blue, scales, curved claws that hold on to walls, two fins
            base_shoe(b, x, leg, "#2f7fd8", "#163f7e", "#dcecff", "#58c8ff", "#ffffff", "#1c57a8")
            cl, fi, gl = m("metal", "#dcecff", 0.18, 1.0), m("gloss", "#8adcff", 0.2), L.mat("glow_58c8ff", "#58c8ff", 0.4)
            for k in range(3):
                Z.tube(b, [(x + 0.27 * (k - 1), -0.66, 0.30), (x + 0.29 * (k - 1), -0.88, 0.32), (x + 0.30 * (k - 1), -1.02, 0.18), (x + 0.30 * (k - 1), -1.05, 0.02)], lambda t: 0.075 * (1 - t) ** 0.8 + 0.006, cl, leg, seg=10)
            for q in (1, -1):
                for k in range(3):
                    Z.tube(b, [(x + 0.50 * q, 0.02 + 0.16 * k, 0.50 + 0.08 * k), (x + 0.66 * q, 0.30 + 0.18 * k, 0.72 + 0.12 * k), (x + 0.72 * q, 0.62 + 0.16 * k, 0.98 + 0.13 * k)], lambda t: 0.10 * (1 - t) ** 0.7 + 0.005, fi if k % 2 == 0 else gl, leg, seg=8, flat=0.35)
                for j in range(2):
                    for k in range(4):
                        b.sphere((x + 0.50 * q, -0.30 + 0.15 * k + 0.07 * j, 0.33 + 0.10 * j), 0.075, m("gloss", "#58a8f0", 0.25), leg, scale=(0.4, 1, 1), seg=8)
        elif rank == "epic":                                                                 # purple, a cuff of ten crystals: one for each of you
            base_shoe(b, x, leg, "#7a3cc0", "#3c1a6a", "#e8d8ff", "#c070ff", "#ffe8ff", "#54249a")
            cr, cg, go = m("gloss", "#b070ff", 0.08), L.mat("glow_c070ff", "#c070ff", 0.4), m("metal", "#e8b85a", 0.25, 1.0)
            for k in range(10):
                a = 2 * PI * (k + 0.5) / 10
                h = 0.34 + 0.16 * (k % 2)
                crystal(b, (x + math.sin(a) * 0.52, 0.09 - math.cos(a) * 0.52, 0.98), (math.sin(a) * 0.55, -math.cos(a) * 0.55, 1.0), 0.10, h, cr if k % 3 else cg, leg)
            Z.tube(b, [(x + math.sin(a) * 0.555, 0.09 - math.cos(a) * 0.55, 0.96) for a in np.linspace(0, 2 * PI, 40)], 0.05, go, leg, seg=8)
            for q in (1, -1):
                crystal(b, (x + 0.50 * q, 0.12, 0.48), (q, 0.0, 0.12), 0.13, 0.20, cg, leg)
                for k in range(8):
                    a = 2 * PI * k / 8
                    b.sphere((x + 0.52 * q, 0.12 + 0.19 * math.cos(a), 0.48 + 0.19 * math.sin(a)), 0.03, go, leg, seg=6)
        elif rank == "legendary":                                                            # gold, a wing made of lightning bolts on each ankle
            base_shoe(b, x, leg, "#f0b02a", "#8a4a10", "#fff4d0", "#ffe86a", "#ffffff", "#ffd24a")
            go, gl = m("metal", "#ffc83a", 0.18, 1.0), L.mat("glow_ffe86a", "#ffe86a", 0.4)
            for q in (1, -1):
                for k in range(4):
                    ln, z = 0.95 - 0.13 * k, 0.86 - 0.155 * k
                    P0 = np.array([x + 0.50 * q, 0.10 + 0.03 * k, z])
                    up = 0.62 - 0.20 * k
                    P = [P0, P0 + [0.10 * q, 0.30 * ln, 0.34 * up], P0 + [0.13 * q, 0.38 * ln, 0.10 * up], P0 + [0.24 * q, 0.72 * ln, 0.62 * up], P0 + [0.26 * q, 0.78 * ln, 0.38 * up], P0 + [0.34 * q, 1.20 * ln, 0.98 * up]]
                    Z.tube(b, np.concatenate([np.linspace(P[i], P[i + 1], 6)[:5] for i in range(5)] + [[P[5]]]), lambda t: 0.085 * (1 - t) ** 0.65 + 0.006, gl if k % 2 else go, leg, seg=6, flat=0.45)
                star(b, (x + 0.53 * q, 0.02, 0.44), 0.01, go, leg)
                b.cyl((x + 0.50 * q, 0.10, 0.62), 0.15, 0.07, go, leg, rot=Y90, seg=20)
                b.cyl((x + 0.53 * q, 0.10, 0.62), 0.09, 0.05, gl, leg, rot=Y90, seg=16)
            Z.tube(b, [(x + math.sin(a) * 0.55, 0.09 - math.cos(a) * 0.545, 0.94) for a in np.linspace(0, 2 * PI, 40)], 0.045, go, leg, seg=8)
        else:                                                                               # "?": worn-out brown shoes, patched, a small dark compass on the side
            base_shoe(b, x, leg, "#94643a", "#5c3a20", "#cbbd9a", "#5a4a3a" if rank == "plain" else "#fff2c0", "#d8c8a0", "#6e4626")
            pa, th, br = m("cloth", "#c8502a", 0.9), m("cloth", "#f0e0b8", 0.8), m("metal", "#b88a4a", 0.35, 1.0)
            b.box((x - 0.20, -0.62, 0.40), (0.30, 0.10, 0.22), pa, leg, bevel=0.03, rot=(-0.75, 0, 0.2))
            for k in range(6):
                b.box((x - 0.34 + 0.055 * k, -0.68 + 0.012 * k, 0.46), (0.018, 0.02, 0.07), th, leg, bevel=0.004, rot=(-0.75, 0, 0))
            for q in (1, -1):
                b.cyl((x + 0.515 * q, 0.10, 0.60), 0.20, 0.06, br, leg, rot=Y90, seg=26)
                b.cyl((x + 0.545 * q, 0.10, 0.60), 0.165, 0.02, L.mat("compass_dial", "#241c18", 0.4), leg, rot=Y90, seg=26)
                nd = L.mat("compass_needle", "#8a7a5a", 0.4)
                for a, r in ((0, 0.15), (PI / 2, 0.09), (PI, 0.15), (3 * PI / 2, 0.09)):
                    c = np.array([x + 0.56 * q, 0.10, 0.60])
                    Z.tube(b, [c, c + [0, math.sin(a) * r, math.cos(a) * r]], lambda t: 0.032 * (1 - t) + 0.003, nd, leg, seg=5)


# ---------- clothes ----------
def tunic(b, col, trim, skin, leaf=None, sleeves=True):
    """Linen tunic: soft folds, a stitched neck, embroidered hem and rolled sleeves."""
    mt, tr, st = m("cloth", col, 0.9), m("cloth", trim, 0.8), m("cloth", "#fff2d0", 0.8)
    b.box((0, 0, 3.02), (2.04, 1.08, 2.0), mt, "Torso", bevel=0.12, seg=4)
    for k in range(5):
        Z.tube(b, [(-0.72 + 0.36 * k, -0.535, 3.6 - 0.2 * (k % 2)), (-0.70 + 0.35 * k, -0.56, 3.0), (-0.76 + 0.38 * k, -0.545, 2.4)], lambda t: 0.035 * math.sin(PI * min(1, t + 0.05)) + 0.005, mt, "Torso", seg=6)
    for s in (1, -1):
        b.box((0.17 * s, -0.55, 3.72), (0.10, 0.05, 0.52), tr, "Torso", bevel=0.02, rot=(0, 0.42 * s, 0))
        for k in range(4):
            b.sphere((0.17 * s + 0.05 * s * (k - 1.5), -0.585, 3.56 + 0.11 * k), 0.022, st, "Torso", seg=6)
    F.skirt(b, col, 2.18, 1.42, x=0.55, y=0.56, flare=0.14)
    for s, arm, leg in SIDES:
        def fn(u, v, s=s):
            a = 2 * PI * u
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
            k = 1 + 0.14 * (0.84 + 0.15 * v) + 0.05 * (0.84 + 0.15 * v) * math.sin(a * 9 + s)
            return (0.52 * s + math.sin(a) * q * 0.566 * k, -math.cos(a) * q * 0.576 * k, 1.545 - 0.115 * v)
        F.sheet(b, fn, 48, 2, tr, leg, th=0.06)
        x = 1.5 * s
        if sleeves:
            b.box((x, 0, 3.52), (1.08, 1.08, 1.02), mt, arm, bevel=0.14, seg=4)
            b.box((x, 0, 3.02), (1.14, 1.14, 0.20), tr, arm, bevel=0.07)
            for q in (0.045, -0.045):
                b.box((x, 0, 3.02 + q), (1.155, 1.155, 0.022), st, arm, bevel=0.005)
        b.box((x, 0, 2.62), (0.98, 0.98, 1.20), skin, arm, bevel=0.12, seg=4)


def wraps(b, col, trim, z0=2.18, z1=2.86, only=(1, -1)):
    """Bandaged forearms, half open, with a leather strap and a buckle."""
    w, tr, bs = m("canvas", col, 0.95), m("leather", trim, 0.45), m("metal", BRASS, 0.3, 1.0)
    for s, arm, _ in SIDES:
        if s not in only:
            continue
        x = 1.5 * s
        n = 5
        for k in range(n):
            b.box((x, 0, z0 + (z1 - z0) * (k + 0.5) / n), (1.035, 1.035, (z1 - z0) / n * 1.15), w, arm, bevel=0.03, rot=(0.05 * (-1) ** k, 0.05 * (-1) ** (k + 1), 0))
        b.box((x, 0, z1 - 0.10), (1.075, 1.075, 0.10), tr, arm, bevel=0.03)
        b.box((x + 0.1 * s, -0.55, z1 - 0.10), (0.16, 0.05, 0.15), bs, arm, bevel=0.02)


def harness(b, lea, dark, plates=3, tube=True, rope=True, metal=BRASS, side=1, gem=None):
    """Runner's harness: two crossing straps, a chest ring, layered shoulder plates, a map tube and a coil of rope."""
    le, dk, bs = m("leather", lea, 0.42), m("leather", dark, 0.45), m("metal", metal, 0.28, 1.0)
    for s in (1, -1):
        Z.tube(b, [(0.80 * s, 0.10, 4.05), (0.76 * s, -0.50, 3.98), (0.42 * s, -0.62, 3.45), (0.0, -0.64, 3.12), (-0.50 * s, -0.62, 2.70), (-0.98 * s, -0.56, 2.36)], 0.075, le, "Torso", seg=8, flat=1.7)
        Z.tube(b, [(0.80 * s, 0.10, 4.05), (0.72 * s, 0.58, 3.92), (0.0, 0.62, 3.20), (-0.98 * s, 0.56, 2.36)], 0.075, le, "Torso", seg=8, flat=1.7)
        for t in (0.25, 0.75):
            b.cyl((0.42 * s * (1.4 - t), -0.70, 3.45 + 0.28 * (0.5 - t)), 0.035, 0.03, bs, "Torso", rot=X90, seg=8)
    b.cyl((0, -0.70, 3.12), 0.21, 0.06, dk, "Torso", rot=X90, seg=26)
    Z.tube(b, [(math.sin(a) * 0.19, -0.735, 3.12 + math.cos(a) * 0.19) for a in np.linspace(0, 2 * PI, 30)], 0.032, bs, "Torso", seg=8)
    P = Z.spiral((0, 0, 3.12), 0.14, 2.2, n=36)
    Z.tube(b, [(p[0], -0.745, p[2]) for p in P], 0.014, m("glow", gem or "#ff9a3a", 0.4, emit=1.0), "Torso", seg=6)                # the spiral of the town
    for s, arm, _ in SIDES:
        x = 1.5 * s
        for k in range(plates):
            z, w = 3.98 - 0.23 * k, 1.16 - 0.02 * k
            b.box((x + 0.09 * s + 0.045 * s * k, 0, z), (w, 1.20 - 0.02 * k, 0.27), le if k % 2 == 0 else dk, arm, bevel=0.09, seg=3, rot=(0, 0.16 * s, 0))
            b.box((x + 0.09 * s + 0.045 * s * k, 0, z - 0.125), (w * 1.015, 1.22 - 0.02 * k, 0.035), bs, arm, bevel=0.012, rot=(0, 0.16 * s, 0))
            for q in (-0.36, 0.36):
                b.sphere((x + 0.09 * s + q, -0.615, z + 0.02), 0.035, bs, arm, seg=8)
    b.box((0, 0, 2.20), (2.14, 1.20, 0.26), dk, "Torso", bevel=0.05)
    b.box((0, -0.62, 2.20), (0.34, 0.08, 0.32), bs, "Torso", bevel=0.05)
    b.box((0, -0.65, 2.20), (0.18, 0.06, 0.16), dk, "Torso", bevel=0.03)
    b.box((-0.62 * side, -0.68, 2.10), (0.40, 0.24, 0.40), le, "Torso", bevel=0.08)
    b.box((-0.62 * side, -0.72, 2.22), (0.44, 0.24, 0.18), dk, "Torso", bevel=0.06)
    b.sphere((-0.62 * side, -0.85, 2.16), 0.04, bs, "Torso", seg=8)
    if tube:                                                                                 # the map tube, a rolled map sticks out
        a = np.array([0.72 * side, 0.86, 4.10]); e = np.array([-0.58 * side, 0.80, 2.30])
        Z.tube(b, [a + (e - a) * t for t in np.linspace(0, 1, 8)], 0.24, le, "Torso", seg=18)
        for t in (0.04, 0.34, 0.66, 0.96):
            Z.tube(b, [a + (e - a) * (t + d) for d in (-0.02, 0, 0.02)], 0.27, dk if 0.1 < t < 0.9 else bs, "Torso", seg=18)
        Z.tube(b, [a + (a - e) * t for t in np.linspace(0, 0.20, 5)], 0.17, m("canvas", "#f0e2bc", 0.95), "Torso", seg=14)
        Z.tube(b, [a + (a - e) * t for t in np.linspace(0.14, 0.205, 3)], 0.13, m("canvas", "#c8a870", 0.95), "Torso", seg=12)
    if rope:                                                                                 # a coil of rope on the hip
        ro = m("canvas", "#cfa868", 0.95)
        for k in range(5):
            Z.tube(b, [(1.10 * side + 0.075 * side * (k - 2) * 0.5 + 0.04, math.sin(g) * (0.30 + 0.03 * (k % 2)), 2.02 + math.cos(g) * (0.38 + 0.03 * (k % 2))) for g in np.linspace(0, 2 * PI, 26)], 0.045, ro, "Torso", seg=7)
        b.box((1.12 * side, 0, 2.32), (0.34, 0.12, 0.20), dk, "Torso", bevel=0.04)


def trousers(b, col, knee, strap):
    mt, kn, st = m("cloth", col, 0.9), m("leather", knee, 0.45), m("leather", strap, 0.45)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, 0, 1.45), (0.98, 1.0, 1.10), mt, leg, bevel=0.12, seg=4)
        for k in range(3):
            b.box((x, 0.0, 1.16 + 0.07 * k), (1.03 - 0.03 * k, 1.05 - 0.03 * k, 0.07), mt, leg, bevel=0.03)                 # gathered above the shoe
        b.sphere((x, -0.42, 1.36), 0.33, kn, leg, scale=(1.1, 0.55, 0.85), seg=20)
        b.sphere((x, -0.58, 1.36), 0.055, m("metal", BRASS, 0.3, 1.0), leg, seg=10)
        for z in (1.18, 1.54):
            b.box((x, 0, z), (1.025, 1.045, 0.07), st, leg, bevel=0.02)


def scarf(b, col, stripe, tails=2):
    mt, st = m("cloth", col, 0.85), m("cloth", stripe, 0.8)
    for k in range(3):
        Z.tube(b, [(math.sin(a) * (0.70 + 0.05 * k), -math.cos(a) * (0.62 + 0.05 * k), 4.22 - 0.13 * k + 0.05 * math.cos(a * 2 + k)) for a in np.linspace(0, 2 * PI, 40)], 0.14, mt, "Torso", seg=10)
    for q in range(tails):                                                                   # the ends fly behind him
        s = 1 if q else -1
        def fn(u, v, s=s, q=q):
            return (0.30 * s + (u - 0.5) * (0.42 + 0.10 * v) + 0.22 * s * v, 0.66 + 1.25 * v + 0.07 * math.sin(v * 9 + q), 4.10 - 0.62 * v ** 1.4 + 0.09 * math.sin(v * 7 + q * 2 + u))
        F.sheet(b, fn, 6, 20, mt, "Torso", th=0.05)
        F.sheet(b, lambda u, v: tuple(np.array(fn(u, 0.80 + 0.10 * v)) + [0, 0, 0.004]), 6, 3, st, "Torso", th=0.075)


# ---------- the cast ----------
def hero(b, skin, rig=None):
    """The boy: cream tunic, moss green trousers, a burnt orange scarf that flies, brown leather. And the shoes that squeak."""
    tunic(b, "#e6dabb", "#4a6b3a", skin)
    trousers(b, "#4c5f3a", LEA, LEAD)
    harness(b, LEA, LEAD)
    wraps(b, "#e8dcc0", LEA)
    scarf(b, "#e0702a", "#ffd890")
    shoes(b, "secret")


def nova(b, skin, rig=None):
    """Nova: deep navy, white leather, gold edges, a short split cape like a pair of wings, gold lightning on the shoes."""
    tunic(b, "#22305e", "#f0b83a", skin, sleeves=True)
    trousers(b, "#1a2444", "#e8e4dc", "#2a3a6c")
    harness(b, "#dcd6ca", "#2a3358", gem="#ffe86a", side=-1, metal="#f0b83a")
    wraps(b, "#f4efe2", "#2a3358")
    go, bl = m("cloth", "#f0b83a", 0.7), m("cloth", "#2f4488", 0.85)
    for s in (1, -1):
        def fn(u, v, s=s, off=0.0):
            return (s * (0.16 + 0.95 * u + 0.30 * u * v), 0.62 + 0.62 * v + 0.10 * math.sin(u * 8 + v * 3) * v + off, 4.02 - 1.75 * v * (0.55 + 0.45 * u))
        F.sheet(b, fn, 16, 16, bl, "Torso", th=0.05)
        F.sheet(b, lambda u, v, s=s: fn(u, 0.92 + 0.07 * v, s), 16, 2, go, "Torso", th=0.09)
        def zig(u, v, s=s):
            p = fn(0.15 + 0.7 * u, 0.62 + 0.06 * v + 0.10 * (abs((u * 3) % 1 - 0.5) * 2), s)
            return (p[0], p[1] + 0.045, p[2])
        F.sheet(b, zig, 24, 2, go, "Torso", th=0.03)
        star(b, (0.62 * s, -0.66, 3.86), 0.13, m("metal", "#f0b83a", 0.28, 1.0), "Torso")
    b.box((0, 0, 4.06), (1.5, 1.2, 0.16), bl, "Torso", bevel=0.07)
    hb = m("cloth", "#f0b83a", 0.7)                                                          # headband
    b.cyl((0, 0, 4.98), 0.69, 0.11, hb, "Head", seg=44)
    shoes(b, "legendary")


def neighbor(b, skin, rig=None):
    """The neighbour: always late for lunch. Sky blue tunic, open vest, a napkin round his neck, a fork and spoon in the belt."""
    tunic(b, "#d8e6f0", "#2f6fc0", skin)
    trousers(b, "#3a4a66", "#5a7aa8", "#24344e")
    ve, ed, nap = m("leather", "#2f5f9e", 0.5), m("cloth", "#9ad8ff", 0.8), m("cloth", "#ffffff", 0.9)
    for s in (1, -1):
        b.box((0.68 * s, 0, 3.0), (0.76, 1.16, 1.86), ve, "Torso", bevel=0.09, seg=4)
        b.box((0.32 * s, -0.585, 3.0), (0.07, 0.05, 1.8), ed, "Torso", bevel=0.02)
        for k in range(4):
            b.sphere((0.70 * s, -0.60, 2.45 + 0.34 * k), 0.05, m("metal", "#dfe8f2", 0.2, 1.0), "Torso", seg=8)
    b.box((0, 0.32, 3.0), (1.1, 0.54, 1.86), ve, "Torso", bevel=0.05)
    harness(b, "#3f74b8", "#1f3c66", plates=2, rope=False, metal="#c8d4e4", gem="#58c8ff", side=-1)
    wraps(b, "#eaf2fa", "#2f5f9e")
    F.sheet(b, lambda u, v: ((u - 0.5) * 1.25 * (1 - v * 0.96), -0.70 - 0.03 * math.sin(u * PI), 4.08 - 0.98 * v), 12, 12, nap, "Torso", th=0.04)
    Z.tube(b, [(math.sin(a) * 0.72, -math.cos(a) * 0.62, 4.12) for a in np.linspace(0, 2 * PI, 30)], 0.10, nap, "Torso", seg=8)
    sv = m("metal", "#e4ecf4", 0.15, 1.0)
    b.cyl((0.72, -0.72, 2.42), 0.04, 0.85, sv, "Torso", seg=8)
    b.sphere((0.72, -0.72, 2.95), 0.16, sv, "Torso", scale=(0.8, 0.35, 1.2), seg=14)
    b.cyl((0.94, -0.70, 2.42), 0.04, 0.85, sv, "Torso", seg=8)
    for k in range(3):
        b.cyl((0.94 + 0.065 * (k - 1), -0.70, 2.98), 0.02, 0.30, sv, "Torso", seg=6)
    shoes(b, "rare")


def baker(b, skin, rig=None):
    """The baker: round belly, plum shirt, flour-white apron with a pretzel, a tall soft hat, a wooden peel on his back."""
    tunic(b, "#6a3a9a", "#e8b85a", skin)
    trousers(b, "#4a3a56", "#7a5a9a", "#2c2036")
    ap, tr, wd, hw = m("canvas", "#fbf4e2", 0.95), m("cloth", "#b070ff", 0.8), m("wood", "#c89058", 0.7), m("cloth", "#fffaf0", 0.9)
    b.sphere((0, -0.36, 2.78), 0.98, ap, "Torso", scale=(1.0, 0.68, 0.94), seg=30)
    b.box((0, -0.60, 3.60), (1.20, 0.08, 0.72), ap, "Torso", bevel=0.05)
    for s, arm, leg in SIDES:
        Z.tube(b, [(0.52 * s, -0.62, 3.90), (0.62 * s, -0.30, 4.12), (0.50 * s, 0.50, 4.0), (0, 0.62, 3.3)], 0.07, tr, "Torso", seg=8, flat=1.5)
        b.box((0.32 * s, -0.66, 1.52), (0.62, 0.05, 1.06), ap, leg, bevel=0.02, rot=(-0.08, 0, 0))
        b.box((0.32 * s, -0.71, 1.06), (0.64, 0.05, 0.10), tr, leg, bevel=0.02, rot=(-0.08, 0, 0))
        b.box((1.5 * s, 0, 2.90), (1.10, 1.10, 0.22), m("cloth", "#e8b85a", 0.8), arm, bevel=0.08)
    pz = m("bread", "#d08a3a", 0.8)                                                          # a pretzel on the belly
    t = np.linspace(0, 1, 60)
    a = (t - 0.5) * 2 * 2.80
    px = np.where(np.abs(a) < 1.9, np.sin(a) * 0.44, np.sign(a) * (0.416 - (np.abs(a) - 1.9) * 0.80))
    pz_z = np.where(np.abs(a) < 1.9, -np.cos(a) * 0.40, 0.129 + 0.16 * np.sin((np.abs(a) - 1.9) * 3.2) - (np.abs(a) - 1.9) * 0.52)
    Z.tube(b, np.stack([px, -1.03 + 0.24 * px ** 2 + 0.10 * pz_z ** 2, 2.86 + pz_z], -1), 0.075, pz, "Torso", seg=10)
    b.box((0, 0, 2.12), (2.14, 1.20, 0.20), tr, "Torso", bevel=0.05)
    Z.tube(b, [(-0.75, 0.74, 2.0), (0.55, 0.74, 4.35)], 0.07, wd, "Torso", seg=8)
    b.box((0.86, 0.74, 4.90), (0.86, 0.09, 1.15), wd, "Torso", bevel=0.04, rot=(0, 0.505, 0))
    b.cyl((0, 0, 5.28), 0.72, 0.36, hw, "Head", seg=40)
    b.cyl((0, 0, 5.18), 0.735, 0.10, tr, "Head", seg=40)
    for k in range(9):
        g = 2 * PI * k / 9
        b.sphere((math.sin(g) * 0.48, -math.cos(g) * 0.48, 5.78 + 0.05 * math.sin(k * 3)), 0.46, hw, "Head", scale=(1, 1, 0.9), seg=16)
    b.sphere((0.05, 0.05, 6.02), 0.54, hw, "Head", scale=(1, 1, 0.75), seg=18)
    shoes(b, "epic")


def mom(b, skin, rig=None):
    """Mom: a leaf green dress with a woven belt, an apron full of clothes pegs, a sock over her shoulder."""
    tunic(b, "#5f9a5a", "#f4d88a", skin)
    F.skirt(b, "#4a8248", 2.16, 0.66, x=0.56, y=0.57, flare=0.50)
    he, ap, wh = m("cloth", "#f4d88a", 0.85), m("canvas", "#fbf2dc", 0.95), m("cloth", "#ffffff", 0.8)
    for s, arm, leg in SIDES:
        def fn(u, v, s=s):
            v = 0.86 + 0.12 * v
            a = 2 * PI * u
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
            k = 1 + 0.50 * v + 0.05 * v * math.sin(a * 9 + s)
            return (0.52 * s + math.sin(a) * q * 0.575 * k, -math.cos(a) * q * 0.585 * k, 2.16 - 1.50 * v)
        F.sheet(b, fn, 48, 3, he, leg, th=0.07)
        b.box((0.33 * s, -0.84, 1.52), (0.62, 0.05, 1.16), ap, leg, bevel=0.02, rot=(-0.17, 0, 0))
        for k in range(3):
            b.box((0.16 * s + 0.17 * s * k, -0.90, 1.86), (0.06, 0.06, 0.26), m("wood", "#d8a468", 0.7), leg, bevel=0.015, rot=(-0.17, 0, 0.0))
        b.box((0.5 * s, -0.08, 0.22), (0.90, 1.10, 0.38), m("leather", "#6a4228", 0.4), leg, bevel=0.13, seg=4)
        b.box((0.5 * s, 0, 0.62), (0.78, 0.80, 0.50), m("knit", LINEN, 0.95), leg, bevel=0.1)
        b.box((1.5 * s, 0, 3.98), (1.12, 1.12, 0.10), he, arm, bevel=0.04)
    b.box((0, 0, 2.20), (2.12, 1.18, 0.26), m("cloth", "#c8703a", 0.8), "Torso", bevel=0.06)
    for k in range(12):
        b.box((-0.94 + 0.171 * k, -0.60, 2.20), (0.05, 0.03, 0.24), he, "Torso", bevel=0.01, rot=(0, 0.5 * (-1) ** k, 0))
    so, st = m("knit", "#e0702a", 0.95), m("knit", "#fff2d8", 0.95)                           # the sock
    Z.tube(b, [(0.62, -0.62, 3.05), (0.66, -0.64, 3.55), (0.66, -0.45, 4.05), (0.62, 0.20, 4.12), (0.60, 0.58, 3.80)], 0.17, so, "Torso", seg=12)
    Z.tube(b, [(0.62, -0.62, 3.10), (0.50, -0.74, 2.95), (0.30, -0.80, 2.98)], 0.17, st, "Torso", seg=12)
    for z in (3.35, 3.65):
        Z.tube(b, [(0.655, -0.64, z - 0.05), (0.66, -0.63, z + 0.05)], 0.185, st, "Torso", seg=12)
    fl = m("cloth", "#ffd24a", 0.7)
    for k in range(5):
        g = 2 * PI * k / 5
        b.sphere((0.64 + 0.09 * math.cos(g), -0.34, 5.18 + 0.09 * math.sin(g)), 0.08, wh, "Head", seg=8)
    b.sphere((0.66, -0.38, 5.18), 0.06, fl, "Head", seg=8)


def runa(b, skin, rig=None):
    """Runner a: hooded vest, two shoulder plates, common shoes."""
    tunic(b, "#d8c8a0", "#8a5a34", skin)
    trousers(b, "#5a4a3a", "#8a5a34", LEAD)
    ho = m("cloth", "#3f6e6a", 0.88)
    for s in (1, -1):
        b.box((0.62 * s, 0, 3.05), (0.86, 1.17, 1.80), ho, "Torso", bevel=0.10, seg=4)
    b.box((0, 0.32, 3.05), (1.0, 0.54, 1.80), ho, "Torso", bevel=0.05)
    for k in range(3):
        Z.tube(b, [(math.sin(a) * (0.78 - 0.04 * k), 0.12 - math.cos(a) * (0.64 - 0.03 * k), 4.02 + 0.13 * k + 0.12 * (1 - math.cos(a)) / 2) for a in np.linspace(0.5, 2 * PI - 0.5, 34)], 0.16, ho, "Torso", seg=10)
    b.sphere((0, 0.72, 3.98), 0.52, ho, "Torso", scale=(1.15, 0.6, 0.9), seg=20)
    harness(b, LEA, LEAD, plates=2, side=1)
    wraps(b, "#d8ccb0", LEA)
    shoes(b, "common")


def runb(b, skin, rig=None):
    """Runner b: a wrap tunic with a wide sash, one long shoulder scarf, common shoes."""
    tunic(b, "#e8dcc0", "#b8503a", skin)
    trousers(b, "#6a3a34", "#c88a5a", "#3a201c")
    wr, sa = m("cloth", "#b8503a", 0.88), m("cloth", "#f0c060", 0.8)
    F.sheet(b, lambda u, v: (-0.98 + 1.9 * u, -0.60 - 0.04 * math.sin(u * PI), 4.0 - 1.5 * v - 0.55 * u * (1 - v) * 0.8), 14, 14, wr, "Torso", th=0.06)
    b.box((0, 0.10, 3.05), (2.08, 1.02, 1.84), wr, "Torso", bevel=0.10, seg=4)
    harness(b, "#8a5a34", LEAD, plates=2, side=-1)
    b.box((0, 0, 2.40), (2.16, 1.24, 0.36), sa, "Torso", bevel=0.08, seg=4)
    scarf(b, "#f0c060", "#b8503a", tails=1)
    wraps(b, "#efe4cc", "#8a5a34")
    shoes(b, "common")


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_runner", "#5a3018", None, "#f4c8a4"), "nova": (nova, "anime_comet", "#ece6f4", "#ffc83a", "#e8b088"),
    "neighbor": (neighbor, "anime_wolf", "#22262e", None, "#dca47c"), "baker": (baker, None, "#5a3420", None, "#eab08a"),
    "mom": (mom, "anime_samurai", "#7a4224", None, "#f0c09a"), "runa": (runa, "anime_shadow", "#3a2a24", None, "#dca47c"), "runb": (runb, "anime_bob", "#4a2a20", None, "#eab894"),
}


def loose_shoes():
    L.reset()
    for k, rank in enumerate(("common", "rare", "epic", "legendary", "secret")):
        b = L.Builder(None)
        shoes(Alone(b), rank)
        ob = b.to_object("Shoes_" + rank)
        print("shoes", rank, ob)
    L.export_glb(os.path.join(OUT, "mz_shoes.glb"))


def main(names):
    if not names or "shoes" in names:
        loose_shoes()
    for w in [n for n in names if n != "shoes"] or ([] if names else CAST):
        L.reset()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        if st:
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#f0b83a", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        else:
            hm = L.mat("hair_main", col, 0.42)
            for s in (1, -1):
                b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), hm, "Head", bevel=0.045)
            for k in range(9):
                a = PI + (k - 4) * 0.27
                b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.72 - 0.05 * (k % 2)), 0.17, hm, "Head", scale=(1, 0.7, 1.7), seg=10)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"mz_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
