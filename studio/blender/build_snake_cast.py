"""The cast of "In This Town, the Snake Counts Every SIP": people of a desert village.

Run: .venv/bin/python blender/build_snake_cast.py [names]  -> assets/sp_<hero|zuri|teacher|folka|folkb>.glb
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import samurai as Z  # noqa: E402
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


# ---------- hair for this film ----------
def anime_dune(h):
    """Bed hair of a desert boy: everything blown to one side like a dune, two stubborn strands standing up, sun-bleached tips."""
    line = H.hairline(0.40, 0.0, -0.40)
    h.cap(line, off=0.07)
    H.sides(h, 0.14, line, w=0.36, sw=0.22)
    for az, s0, up, ln, w in ((-2.7, 0.52, 0.10, 0.56, 0.50), (2.7, 0.52, 0.15, 0.66, 0.52), (-1.7, 0.55, 0.35, 0.50, 0.48), (1.7, 0.55, 0.20, 0.74, 0.54), (3.1, 0.34, 0.55, 0.70, 0.54),
                              (-2.3, 0.34, 0.80, 0.62, 0.52), (2.3, 0.34, 0.55, 0.84, 0.56), (1.35, 0.36, 0.65, 0.80, 0.54), (-1.3, 0.36, 1.10, 0.54, 0.48), (0.7, 0.24, 1.05, 0.66, 0.48)):
        h.spike(az, s0, H.rad(az, up) + [0.45, -0.05, 0], ln, w, bend=(0.30, -0.12, -0.28), th=w * 0.55)
    h.streak(lambda: [h.spike(1.9, 0.20, [0.95, -0.25, 0.75], 0.86, 0.38, bend=(0.25, 0, -0.35), th=0.24), h.spike(-0.5, 0.14, [0.30, 0.1, 1.0], 0.70, 0.34, bend=(0.55, 0, -0.30), th=0.22)])
    for x, ln in ((-0.10, 0.60), (0.08, 0.46)):                                    # the strands that never lie flat
        t = np.linspace(0, 1, 16)
        h.lock(np.stack([x - 0.30 * t ** 1.5, -0.05 - 0.10 * t, H.HH + 0.06 + ln * np.sin(t * 2.0)], -1), 0.15, root=0.8, centre=(x + 0.4, 0, 0.6), full=0.3, shade=0.8)
    h.bangs(((-0.55, -1.02, 0.02, 0.32), (-0.55, -0.62, 0.16, 0.34), (-0.50, -0.22, 0.10, 0.36), (-0.35, 0.18, 0.21, 0.36), (-0.15, 0.56, 0.12, 0.36), (0.15, 0.98, -0.04, 0.33)))
    h.streak(lambda: h.bangs(((-0.45, 0.02, 0.15, 0.22),), off=0.14))


BRAIDS = []


def anime_oasis(h):
    """Zuri: a high crown of swept locks, bangs, and long braids that fall in front of and behind the shoulders."""
    line = H.hairline(0.41, 0.02, -0.38)
    h.cap(line, off=0.06)
    H.sides(h, 0.05, line, w=0.30)
    for i in range(16):                                                            # hair combed up into the tail
        az = -PI + 2 * PI * i / 16
        t = np.linspace(0, 1, 14)
        h.lock(H.scalp(az + (PI - abs(az)) * 0.25 * np.sign(az or 1) * t, H.z_to_s(line(az)) + (0.20 - H.z_to_s(line(az))) * t, 0.05 + 0.07 * np.sin(t * 2.6)), 0.30, tip=0.5, root=0.7)
    for i in range(9):                                                             # a fountain of loose curls on top
        a = 2 * PI * i / 9
        h.spike(PI, 0.14, [math.sin(a) * 0.8, math.cos(a) * 0.6 - 0.45, 0.85], 0.66 * h.u(0.85, 1.1), 0.36, bend=(math.sin(a) * 0.4, -0.25, -0.55), th=0.22)
    for s in (1, -1):
        for az, z, front in ((1.15, -1.75, True), (1.75, -1.55, True), (2.55, -1.90, False)):
            t = np.linspace(0, 1, 16)
            q = H.shoulders(H.scalp(az * s, 0.42 + (H.z_to_s(z) - 0.42) * t, 0.13 + 0.05 * np.sin(t * 5)), front=front, gap=0.10)
            h.braid(q, 0.27, 7.5, taper=0.25)
            BRAIDS.append([q[int(k * 15)] for k in (0.42, 0.66, 0.97)])
    h.bangs(((-0.25, -0.92, 0.06, 0.30), (-0.15, -0.56, 0.17, 0.32), (-0.05, -0.20, 0.11, 0.32), (0.10, 0.14, 0.19, 0.32), (0.2, 0.48, 0.12, 0.32), (0.3, 0.86, 0.05, 0.30)))


H.STYLES.update(anime_dune=anime_dune, anime_oasis=anime_oasis)


# ---------- cloth blocks ----------
def tunic(b, main, stripe=None, w=2.03, d=1.05, sleeve=2.32, cuff=None, n=9):
    """Loose shirt with long sleeves; woven stripes run all around."""
    mt = m("canvas", main, 0.9)
    b.box((0, 0, 3.0), (w, d, 2.0), mt, "Torso", bevel=0.10, seg=4)
    for s, arm, _ in SIDES:
        x = 1.5 * s

        def fn(u, v, x=x):
            a = 2 * PI * u
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
            k = 0.525 + 0.09 * math.sin(PI * v ** 1.6) + 0.02 * math.sin(v * 21 + a * 2) * v
            return (x + math.sin(a) * q * k, -math.cos(a) * q * k, 4.0 - (4.0 - sleeve) * v)
        b.box((x, 0, 3.72), (1.05, 1.05, 0.58), mt, arm, bevel=0.13, seg=4)
        F.sheet(b, fn, 48, 16, mt, arm, th=0.05)
        if cuff:
            b.box((x, 0, sleeve + 0.05), (1.10, 1.10, 0.20), m("cloth", cuff, 0.8), arm, bevel=0.05)
    if stripe:
        st = m("cloth", stripe, 0.85)
        for i in range(n):
            u = -0.90 + 1.80 * i / (n - 1)
            for y in (-1, 1):
                b.box((u * w / 2, y * (d / 2 + 0.004), 3.0), (0.075, 0.02, 1.82), st, "Torso", bevel=0.006)
        for s, arm, _ in SIDES:
            for i in range(4):
                u = -0.33 + 0.22 * i
                for y in (-1, 1):
                    b.box((1.5 * s + u, y * 0.60, 3.12), (0.06, 0.04, 1.2), st, arm, bevel=0.006)
                b.box((1.5 * s + 0.60 * s, u, 3.12), (0.04, 0.06, 1.2), st, arm, bevel=0.006)


def harem(b, main, cuff, stripe=None, z1=0.62, puff=0.16):
    """Wide trousers gathered at the ankle."""
    mt = m("canvas", main, 0.9)
    for s, _, leg in SIDES:
        def fn(v0, off, du=0.0, uw=1.0):
            def f(u, v):
                a = 2 * PI * (du + uw * u)
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                k = 0.50 + off + puff * math.sin(PI * min(1, v * 1.02)) ** 0.7 + 0.022 * math.sin(a * 9) * v
                return (0.51 * s + math.sin(a) * q * k, -math.cos(a) * q * k, 2.12 - (2.12 - z1) * v)
            return f
        F.sheet(b, fn(0, 0), 64, 16, mt, leg, th=0.05)
        if stripe:
            for i in range(14):
                F.sheet(b, fn(0, 0.012, i / 14, 0.022), 2, 16, m("cloth", stripe, 0.85), leg, th=0.03)
        b.box((0.51 * s, 0, z1), (1.0, 1.0, 0.18), m("cloth", cuff, 0.8), leg, bevel=0.05)


def foot(b, s, skin):
    leg = SIDES[0][2] if s == SIDES[0][0] else SIDES[1][2]
    x = 0.51 * s
    b.box((x, 0, 0.42), (0.80, 0.82, 0.50), skin, leg, bevel=0.12, seg=4)
    b.box((x, -0.08, 0.16), (0.88, 1.14, 0.30), skin, leg, bevel=0.12, seg=4)
    for k in range(4):
        b.sphere((x + (0.30 - 0.20 * k) * s * -1, -0.64, 0.13), 0.13 - 0.012 * k, skin, leg, seg=12)


def slipper(b, s, main, trim):
    """Soft slipper with a curled tip and a pompom."""
    leg = SIDES[0][2] if s == SIDES[0][0] else SIDES[1][2]
    x, mt, tr = 0.51 * s, m("cloth", main, 0.85), m("cloth", trim, 0.8)
    b.box((x, -0.06, 0.20), (0.98, 1.18, 0.34), mt, leg, bevel=0.14, seg=4)
    b.box((x, -0.06, 0.05), (1.02, 1.22, 0.09), m("leather", "#6a4020", 0.7), leg, bevel=0.03)
    Z.tube(b, [(x, -0.50, 0.24), (x, -0.80, 0.24), (x, -0.98, 0.42), (x, -0.90, 0.62)], lambda u: 0.30 * (1 - u) ** 0.7 + 0.03, mt, leg, seg=12)
    b.sphere((x, -0.90, 0.68), 0.11, tr, leg, seg=14)
    for k in range(9):
        a = PI * (k / 8 - 0.5)
        b.sphere((x + math.sin(a) * 0.46, -0.10 - math.cos(a) * 0.36, 0.37), 0.05, tr, leg, seg=8)


def beads(b, rows, cols, mats, z=4.02, x=0.62, y=0.42, r=0.075):
    """Wide collar of bead rings lying on chest and shoulders."""
    for j in range(rows):
        k = 1 + 0.16 * j
        n = int(26 * k)
        for i in range(n):
            a = 2 * PI * (i + 0.5 * (j % 2)) / n
            q = (abs(math.cos(a)) ** 3.4 + abs(math.sin(a)) ** 3.4) ** (-1 / 3.4)
            b.sphere((math.sin(a) * q * x * k, -math.cos(a) * q * (y + 0.055 * j), z + 0.06 - 0.055 * j - (0.05 * j if math.cos(a) > 0.4 else 0)), r, mats[(j + (i // 3) * cols) % len(mats)], "Torso", scale=(1, 0.8, 1), seg=8)


def coins(b, n, z, mt, bone="Torso", x0=-0.9, x1=0.9, y=-0.62, r=0.10, sag=0.0):
    for i in range(n):
        u = i / (n - 1)
        b.cyl((x0 + (x1 - x0) * u, y, z - sag * math.sin(PI * u)), r, 0.035, mt, bone, rot=(PI / 2 + 0.12, 0, 0), seg=16)


def diamonds(b, z, mt, w, y, bone, n, s=0.12, x0=0.0):
    for i in range(n):
        b.box((x0 - w + 2 * w * (i + 0.5) / n, y, z), (s, 0.03, s), mt, bone, bevel=0.005, seg=1, rot=(0, PI / 4, 0))


def fringe(b, z, mt, leg, x, hw, hd, n=9, ln=0.20):
    for i in range(n):
        u = -hw + 2 * hw * (i + 0.5) / n
        for y in (-hd, hd):
            b.cyl((x + u, y, z - ln / 2), 0.032, ln, mt, leg, seg=6, radius2=0.05)


def moon(b, p, r, mt, bone="Torso"):
    P = [(p[0] + math.cos(a) * r * 0.75, p[1], p[2] + math.sin(a) * r * 0.75) for a in np.linspace(0.6, 2 * PI - 0.6, 14)]
    Z.tube(b, P, lambda u: 0.30 * r * math.sin(PI * min(1, u + 0.03)) ** 0.8 + 0.006, mt, bone, seg=8, flat=0.5)


# ---------- the cast ----------
def hero(b, skin, rig=None):
    """The boy in his pajamas: cream linen with teal stripes, stitched stars and moons, a quilted orange collar, one slipper (the other foot is bare)."""
    tunic(b, "#e6d8b8", "#2b8c94", cuff="#e8822c")
    tail = m("canvas", "#e6d8b8", 0.9)
    F.skirt(b, "#e6d8b8", 2.10, 1.40, x=0.57, y=0.57, flare=0.16, kind="canvas")
    for s, _, leg in SIDES:
        b.box((0.52 * s, 0, 1.42), (1.34, 1.34, 0.09), m("cloth", "#e8822c", 0.8), leg, bevel=0.03)
        for k in range(5):
            b.box((0.52 * s - 0.44 + 0.22 * k, -0.655, 1.76), (0.06, 0.03, 0.56), m("cloth", "#2b8c94", 0.85), leg, bevel=0.006, rot=(-0.09, 0, 0))
    harem(b, "#2b8c94", "#e8822c", stripe="#e6d8b8")
    co, gold, bt = m("cloth", "#e8822c", 0.8), m("metal", "#e8b84a", 0.3, 1.0), m("wood", "#7a4a26", 0.6)
    for s, y in ((-1, 0.0), (1, -0.03)):                                            # quilted shawl collar in small pads
        for k in range(9):
            v = k / 8
            b.box(((0.60 - 0.52 * v) * s, -0.565 + y, 4.00 - 1.12 * v), (0.26, 0.11, 0.17), co, "Torso", bevel=0.05, rot=(0, 0.42 * s, 0))
    for i in range(13):
        a = PI + (i - 6) * 0.30
        b.sphere((math.sin(a) * 0.76, -math.cos(a) * 0.50, 4.03), 0.15, co, "Torso", scale=(1.1, 1.0, 0.9), seg=10)
    b.box((0, -0.55, 2.52), (0.20, 0.05, 0.80), co, "Torso", bevel=0.02)
    for k in range(3):                                                              # wooden toggles with loops
        z = 2.78 - 0.26 * k
        b.cyl((0, -0.62, z), 0.045, 0.24, bt, "Torso", rot=(0, PI / 2, 0), seg=10)
        for q in (1, -1):
            Z.tube(b, [(0.02 * q, -0.63, z), (0.14 * q, -0.61, z + 0.05), (0.24 * q, -0.585, z), (0.14 * q, -0.60, z - 0.05), (0.03 * q, -0.63, z)], 0.016, gold, "Torso", seg=6)
    for p, r in (((0.64, -0.56, 3.10), 0.13), ((-0.70, -0.56, 2.74), 0.10), ((-0.60, -0.56, 3.62), 0.08), ((0.72, -0.56, 2.42), 0.08), ((0.55, 0.56, 3.5), 0.13), ((-0.5, 0.56, 2.7), 0.12)):
        C.star(b, p, r, gold)
    for p, r in (((-0.62, -0.56, 3.20), 0.17), ((0.62, -0.56, 2.72), 0.11), ((0.0, 0.56, 3.2), 0.24)):
        moon(b, p, r, gold)
    b.box((0.60, -0.57, 3.44), (0.42, 0.05, 0.40), m("canvas", "#d8c49a", 0.9), "Torso", bevel=0.02)          # chest pocket with a patch
    C.stitches(b, (0.40, -0.605, 3.60), (0.80, -0.605, 3.60), co, "Torso", 7, 0.014)
    for s, arm, _ in SIDES:
        C.star(b, (1.5 * s, -0.62, 3.30), 0.10, gold, arm)
        for k in range(8):
            b.sphere((1.5 * s - 0.42 + 0.12 * k, -0.575, 2.37), 0.035, gold, arm, seg=8)
    cord, tq = m("leather", "#5a3218", 0.6), m("gloss", "#2fd0c8", 0.2)
    Z.tube(b, [(-0.40, -0.52, 4.08), (-0.22, -0.66, 3.80), (0, -0.70, 3.66), (0.22, -0.66, 3.80), (0.40, -0.52, 4.08)], 0.025, cord, "Torso", seg=6)
    b.sphere((0, -0.73, 3.60), 0.10, tq, "Torso", scale=(1, 0.7, 1.25), seg=16)
    foot(b, 1, skin)
    slipper(b, -1, "#e8822c", "#f4ead0")
    C.hands(b, skin)


def zuri(b, skin, rig=None):
    """Zuri: crimson wrap with a wide turquoise and gold bead collar, coin belt, layered skirts with woven diamonds, bangles."""
    cr, gold, tq, iv = m("cloth", "#b8283c", 0.85), m("metal", "#f0b83c", 0.28, 1.0), m("gloss", "#28c4c0", 0.25), m("gloss", "#f6e8cc", 0.4)
    b.box((0, 0, 3.0), (2.03, 1.05, 2.0), cr, "Torso", bevel=0.10, seg=4)
    for k in range(7):                                                              # wrap folds across the chest
        Z.tube(b, [(-0.98, -0.53, 2.55 + 0.17 * k), (-0.2, -0.60, 2.78 + 0.17 * k), (0.98, -0.53, 3.20 + 0.15 * k)], 0.045, m("cloth", "#b8283c" if k % 2 else "#d8443c", 0.85), "Torso", seg=6, flat=0.6)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.1), (0.98, 0.98, 1.86), skin, arm, bevel=0.12, seg=4)
        b.box((x, 0, 3.72), (1.08, 1.08, 0.60), cr, arm, bevel=0.13, seg=4)
        for z in (3.40, 3.32):
            b.box((x, 0, z), (1.12, 1.12, 0.06), gold, arm, bevel=0.025)
        diamonds(b, 3.62, gold, 0.42, -0.555, arm, 4, 0.12, x)
        for k, mt in enumerate((gold, tq, gold, iv, gold, tq)):                     # stacked bangles
            b.box((x, 0, 2.36 + 0.085 * k), (1.05 + 0.02 * (k % 2), 1.05 + 0.02 * (k % 2), 0.07), mt, arm, bevel=0.03)
    beads(b, 6, 1, [tq, gold, iv, tq, m("gloss", "#e8602c", 0.3)])
    b.cyl((0, -0.72, 3.40), 0.17, 0.05, gold, "Torso", rot=(PI / 2, 0, 0), seg=24)
    b.sphere((0, -0.75, 3.40), 0.085, tq, "Torso", scale=(1, 0.6, 1), seg=14)
    Z.obi(b, "#4a2468", z=2.24, h=0.46)
    coins(b, 11, 2.34, gold, r=0.095); coins(b, 10, 2.12, gold, r=0.095)
    F.skirt(b, "#4a2468", 2.06, 0.55, x=0.52, y=0.53, flare=0.14)
    F.skirt(b, "#e8902c", 2.08, 0.92, x=0.55, y=0.56, flare=0.17)
    F.skirt(b, "#b8283c", 2.10, 1.28, x=0.58, y=0.59, flare=0.20, hem="#f0b83c")
    for s, _, leg in SIDES:
        x = 0.52 * s
        diamonds(b, 1.12, m("cloth", "#4a2468", 0.85), 0.52, -0.70, leg, 5, 0.14, x)
        diamonds(b, 0.72, gold, 0.50, -0.645, leg, 6, 0.10, x)
        fringe(b, 0.56, m("cloth", "#e8902c", 0.85), leg, x, 0.52, 0.60, 9, 0.16)
        b.box((x, 0, 0.40), (0.76, 0.78, 0.40), skin, leg, bevel=0.10)
        b.box((x, 0, 0.46), (0.84, 0.86, 0.07), gold, leg, bevel=0.03)
        b.box((x, -0.08, 0.17), (0.86, 1.10, 0.26), skin, leg, bevel=0.10)
        b.box((x, -0.08, 0.05), (0.94, 1.22, 0.10), m("leather", "#7a4a26", 0.7), leg, bevel=0.04)
        for q in (1, -1):
            Z.tube(b, [(x, -0.62, 0.20), (x + 0.24 * q, -0.40, 0.34), (x + 0.45 * q, -0.05, 0.22)], 0.05, m("leather", "#a8642c", 0.7), leg, seg=8)
    C.hands(b, skin)


def teacher(b, skin, rig=None):
    """The math teacher: long olive robe, embroidered waistcoat full of chalk marks, a satchel with scrolls, round glasses, a tidy turban."""
    tunic(b, "#d8ccb0", cuff="#5a6a34")
    vs, gold, le = m("cloth", "#5a6a34", 0.85), m("metal", "#d8a440", 0.3, 1.0), m("leather", "#6a3a1c", 0.6)
    for s in (1, -1):
        b.box((0.64 * s, 0, 3.02), (0.82, 1.13, 1.98), vs, "Torso", bevel=0.09, seg=4)
        b.box((0.25 * s, -0.575, 3.02), (0.06, 0.03, 1.8), gold, "Torso", bevel=0.01)
        for k in range(5):
            C.star(b, (0.62 * s, -0.585, 2.35 + 0.34 * k), 0.09, gold) if k % 2 else b.box((0.62 * s, -0.58, 2.35 + 0.34 * k), (0.16, 0.03, 0.16), gold, "Torso", bevel=0.005, rot=(0, PI / 4, 0))
    F.skirt(b, "#d8ccb0", 2.10, 0.36, x=0.55, y=0.56, flare=0.14, kind="canvas")
    F.skirt(b, "#5a6a34", 2.12, 0.85, x=0.58, y=0.59, flare=0.17, hem="#d8a440")
    Z.obi(b, "#a8422c", h=0.40, knot="#a8422c")
    b.box((0, -0.02, 3.15), (0.17, 1.20, 2.5), le, "Torso", bevel=0.03, rot=(0, -0.68, 0))
    b.box((-1.02, -0.30, 1.92), (0.34, 0.86, 0.62), le, "RightLeg", bevel=0.08)
    for k in range(3):
        b.cyl((-1.02, -0.52 + 0.24 * k, 2.36), 0.10, 0.62, m("canvas", "#efe2c0", 0.9), "RightLeg", seg=14, rot=(0.12 * (k - 1), 0, 0))
    for s, _, leg in SIDES:
        slipper(b, s, "#a8422c", "#d8a440")
    wh, rd = m("canvas", "#f0e6cc", 0.9), m("cloth", "#a8422c", 0.85)                # turban
    for k in range(6):
        t = np.linspace(0, 2 * PI, 40)
        z = 5.10 + 0.10 * k
        r = 0.72 - 0.035 * k - 0.05 * max(0, k - 3)
        Z.tube(b, np.stack([np.sin(t) * r, -np.cos(t) * r * 0.98, z + 0.09 * np.sin(t + k * 1.1)], -1), 0.135, wh if k % 3 != 1 else rd, "Head", seg=10)
    b.sphere((0, 0, 5.52), 0.56, wh, "Head", scale=(1, 1, 0.5), seg=24)
    b.sphere((0, -0.80, 5.36), 0.12, m("gloss", "#28c4c0", 0.2), "Head", seg=14)
    for s in (1, -1):                                                               # glasses
        t = np.linspace(0, 2 * PI, 26)
        Z.tube(b, np.stack([0.27 * s + np.cos(t) * 0.20, np.full(26, -0.745), 4.70 + np.sin(t) * 0.20], -1), 0.026, gold, "Head", seg=8)
        Z.tube(b, [(0.47 * s, -0.73, 4.72), (0.68 * s, -0.42, 4.74), (0.70 * s, 0.05, 4.70)], 0.022, gold, "Head", seg=6)
    Z.tube(b, [(-0.08, -0.75, 4.72), (0, -0.77, 4.76), (0.08, -0.75, 4.72)], 0.022, gold, "Head", seg=6)
    C.hands(b, skin)


def folka(b, skin, rig=None):
    """Villager: striped kaftan, open waistcoat with coin buttons, a wound head cloth with a loose end."""
    tunic(b, "#e2d2b0", "#3f6a9a", cuff="#3f6a9a", n=7)
    vs, gold, hd = m("cloth", "#3f6a9a", 0.88), m("metal", "#d8a440", 0.3, 1.0), m("knit", "#c8683a", 0.9)
    for s in (1, -1):
        b.box((0.70 * s, 0, 3.02), (0.70, 1.13, 1.98), vs, "Torso", bevel=0.09, seg=4)
        for k in range(6):
            b.cyl((0.42 * s, -0.59, 2.30 + 0.28 * k), 0.055, 0.04, gold, "Torso", rot=(PI / 2, 0, 0), seg=12)
    F.skirt(b, "#e2d2b0", 2.10, 0.62, x=0.55, y=0.56, flare=0.14, kind="canvas")
    for s, _, leg in SIDES:
        for k in range(5):
            b.box((0.52 * s - 0.44 + 0.22 * k, -0.645, 1.36), (0.06, 0.03, 1.36), m("cloth", "#3f6a9a", 0.88), leg, bevel=0.006, rot=(-0.05, 0, 0))
    harem(b, "#7a5a3a", "#5a3a20", z1=0.46, puff=0.06)
    Z.obi(b, "#c8683a", h=0.40, knot="#c8683a")
    for s, _, leg in SIDES:
        b.box((0.51 * s, -0.06, 0.20), (0.94, 1.14, 0.36), m("leather", "#6a4020", 0.7), leg, bevel=0.12)
    for k in range(5):
        t = np.linspace(0, 2 * PI, 36)
        r = 0.74 - 0.03 * k
        Z.tube(b, np.stack([np.sin(t) * r, -np.cos(t) * r, 5.06 + 0.12 * k + 0.10 * np.sin(t * 1 + k * 1.7)], -1), 0.14, hd, "Head", seg=10)

    def tail(u, v):
        return (0.55 + (u - 0.5) * 0.44 + 0.10 * math.sin(v * 5), 0.62 + 0.10 * math.sin(u * 5 + v * 3), 5.1 - 1.5 * v)
    F.sheet(b, tail, 6, 12, hd, "Head", th=0.05)
    C.hands(b, skin)


def folkb(b, skin, rig=None):
    """Villager: layered dress with a woven apron, a shawl, coin necklace."""
    tunic(b, "#8a3a5a", cuff="#e8b04a")
    F.skirt(b, "#4a2a4a", 2.08, 0.42, x=0.54, y=0.55, flare=0.14)
    F.skirt(b, "#8a3a5a", 2.10, 0.80, x=0.57, y=0.58, flare=0.17)
    gold, ap = m("metal", "#d8a440", 0.3, 1.0), m("canvas", "#e8dcc0", 0.9)
    Z.obi(b, "#e8b04a", h=0.42)
    for s, _, leg in SIDES:
        b.box((0.36 * s, -0.74, 1.42), (0.72, 0.05, 1.16), ap, leg, bevel=0.02, rot=(-0.06, 0, 0))
        diamonds(b, 1.10, m("cloth", "#8a3a5a", 0.85), 0.32, -0.80, leg, 3, 0.15, 0.36 * s)
        diamonds(b, 1.40, m("cloth", "#e8b04a", 0.85), 0.32, -0.785, leg, 4, 0.10, 0.36 * s)
        fringe(b, 0.84, ap, leg, 0.36 * s, 0.34, 0.77, 7, 0.14)
        b.box((0.51 * s, -0.06, 0.20), (0.94, 1.14, 0.36), m("leather", "#7a4a26", 0.7), leg, bevel=0.12)
    F.mantle(b, "#c8683a", x=1.10, y=0.70, drop=0.55, kind="knit")
    coins(b, 9, 3.72, gold, x0=-0.62, x1=0.62, y=-0.76, r=0.09, sag=0.34)
    C.hands(b, skin)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_dune", "#4a2c1e", "#e0a050", "#d89a68"), "zuri": (zuri, "anime_oasis", "#1c1418", None, "#8a5636"),
    "teacher": (teacher, "anime_villain", "#4a4038", None, "#c08a5c"), "folka": (folka, "anime_bob", "#2a1c18", None, "#c08a5c"), "folkb": (folkb, "anime_hime", "#2a1a1a", None, "#d0a070"),
}


def main(names):
    for w in names or CAST:
        L.reset()
        BRAIDS.clear()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#e9a21c", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        for q in BRAIDS:                                                            # gold cuffs on the braids
            for p in q:
                b.cyl((p[0], -p[1], p[2] + 4.62), 0.125, 0.11, m("metal", "#f0b83c", 0.28, 1.0), "Head", seg=16)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"sp_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
