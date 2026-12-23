"""The cast of "In This Town, We Can Never STOP": people who live on the back of a walking turtle. Climbing gear, wind goggles, patched wool, brass bells.

Run: .venv/bin/python blender/build_turtle_cast.py [names]  -> assets/tw_<hero|uncle|mail|folka|folkb>.glb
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
from clothes import SIDES, m  # noqa: E402
from build_snake_cast import tunic, diamonds  # noqa: E402

PI = math.pi
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


# ---------- hair for this film ----------
def anime_gale(h):
    """Six years of head wind: the front stands up, everything streams backwards in long flames, two strands fall over the brow."""
    line = H.hairline(0.42, 0.04, -0.40)
    h.cap(line, off=0.07)
    H.sides(h, 0.04, line, w=0.34, sw=0.28)
    for az, s0, up, ln, w in ((0.0, 0.20, 1.05, 0.62, 0.50), (-0.55, 0.26, 0.95, 0.66, 0.50), (0.55, 0.26, 0.98, 0.70, 0.50), (-1.1, 0.34, 0.70, 0.78, 0.52), (1.1, 0.34, 0.72, 0.82, 0.52), (-1.7, 0.42, 0.38, 0.86, 0.52),
                              (1.7, 0.42, 0.40, 0.90, 0.52), (-2.4, 0.46, 0.20, 0.92, 0.54), (2.4, 0.46, 0.22, 0.96, 0.54), (3.1, 0.42, 0.40, 1.05, 0.58), (2.8, 0.22, 0.72, 1.00, 0.54), (-2.8, 0.22, 0.75, 0.94, 0.54), (3.1, 0.62, 0.02, 0.80, 0.54)):
        h.spike(az, s0, H.rad(az, up) + [0, -1.05, 0.05], ln, w, bend=(0.06 * np.sign(az), -0.42, -0.10), th=w * 0.52)
    h.streak(lambda: [h.spike(0.25, 0.18, [0.15, -0.6, 1.0], 0.74, 0.34, bend=(0, -0.6, -0.12), th=0.22), h.spike(-1.4, 0.36, [-0.7, -1.0, 0.45], 0.86, 0.34, bend=(0, -0.4, -0.1), th=0.20)])
    h.bangs(((-0.45, -0.74, 0.20, 0.30), (-0.15, -0.30, 0.12, 0.32), (0.30, 0.52, 0.17, 0.32), (0.55, 0.96, 0.02, 0.30)))


H.STYLES.update(anime_gale=anime_gale)


# ---------- gear ----------
def bell(b, p, r, bone, gold, dark):
    b.cyl((p[0], p[1], p[2]), r, r * 1.5, gold, bone, seg=18, radius2=r * 0.55)
    b.cyl((p[0], p[1], p[2] - r * 0.76), r * 1.12, r * 0.24, gold, bone, seg=18)
    b.sphere((p[0], p[1], p[2] - r * 0.95), r * 0.34, dark, bone, seg=10)
    b.sphere((p[0], p[1], p[2] + r * 0.85), r * 0.30, gold, bone, seg=10)


def rope(b, P, r, mt, bone, turns=26):
    """twisted rope: two strands round each other"""
    P = np.asarray(P, float)
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    u = np.cross(d, [0.31, 0.2, 0.93])
    u /= np.linalg.norm(u, axis=1)[:, None] + 1e-9
    v = np.cross(d, u)
    a = np.linspace(0, turns * 2 * PI, len(P))[:, None]
    for s in (0, PI):
        Z.tube(b, P + (u * np.cos(a + s) + v * np.sin(a + s)) * r * 0.55, r * 0.62, mt, bone, seg=6)


def boots(b, main, trim, sole="#2a1c14"):
    for s, _, leg in SIDES:
        x = 0.51 * s
        b.box((x, 0, 0.62), (0.94, 0.96, 0.96), m("leather", main, 0.65), leg, bevel=0.12, seg=4)
        b.box((x, -0.10, 0.26), (0.98, 1.20, 0.40), m("leather", main, 0.65), leg, bevel=0.14, seg=4)
        b.box((x, -0.08, 0.06), (1.04, 1.28, 0.13), m("leather", sole, 0.8), leg, bevel=0.04)
        b.box((x, 0, 1.08), (1.08, 1.08, 0.20), m("knit", trim, 0.95), leg, bevel=0.08)
        for k in range(4):
            Z.tube(b, [(x - 0.26, -0.50, 0.50 + 0.14 * k), (x, -0.545, 0.55 + 0.14 * k), (x + 0.26, -0.50, 0.50 + 0.14 * k)], 0.03, m("cloth", "#e8dcc0", 0.8), leg, seg=6)
        for k in range(5):
            b.cone((x - 0.36 + 0.18 * k, -0.62, 0.10), 0.05, 0.12, m("metal", "#a8a298", 0.4, 1.0), leg, seg=8) if hasattr(b, "cone") else b.cyl((x - 0.36 + 0.18 * k, -0.68, 0.07), 0.045, 0.10, m("metal", "#a8a298", 0.4, 1.0), leg, seg=8, rot=(PI / 2, 0, 0))


def goggles(b, z, frame, glass, y=-0.70):
    t = np.linspace(0, 2 * PI, 30)
    for s in (1, -1):
        Z.tube(b, np.stack([0.26 * s + np.cos(t) * 0.19, np.full(30, y - 0.06), z + np.sin(t) * 0.17], -1), 0.05, frame, "Head", seg=8)
        b.sphere((0.26 * s, y - 0.02, z), 0.18, glass, "Head", scale=(1, 0.42, 0.92), seg=18)
    b.box((0, y - 0.05, z), (0.16, 0.06, 0.07), frame, "Head", bevel=0.02)
    t = np.linspace(-PI * 0.80, PI * 0.80, 40)
    Z.tube(b, np.stack([np.sin(t + PI) * 0.76, -np.cos(t + PI) * 0.76, z + 0.05 * np.cos(t)], -1), 0.05, m("leather", "#4a2c1a", 0.7), "Head", seg=6, flat=0.6)


# ---------- the cast ----------
def hero(b, skin, rig=None):
    """The bell keeper: mustard climbing jacket over a cream sweater, coil of bell rope across the chest, a row of small brass bells, plum trousers with patches."""
    gold, dk, le = m("metal", "#e2a23a", 0.26, 1.0), m("metal", "#5a3a18", 0.4, 1.0), m("leather", "#5a321c", 0.6)
    ja, cr, rp = m("canvas", "#d89a2c", 0.9), m("knit", "#efe4cc", 0.95), m("canvas", "#d8c090", 0.95)
    tunic(b, "#d89a2c", cuff="#5a321c")
    b.box((0, -0.03, 3.02), (0.66, 1.08, 1.96), cr, "Torso", bevel=0.06)
    for k in range(9):
        b.box((0, -0.575, 2.20 + 0.20 * k), (0.60, 0.05, 0.10), cr, "Torso", bevel=0.03)
    for s in (1, -1):                                                               # jacket fronts, piping, pockets
        b.box((0.36 * s, -0.575, 3.0), (0.09, 0.06, 1.94), le, "Torso", bevel=0.02)
        b.box((0.70 * s, -0.57, 2.50), (0.46, 0.08, 0.44), ja, "Torso", bevel=0.03)
        b.box((0.70 * s, -0.60, 2.70), (0.50, 0.08, 0.15), le, "Torso", bevel=0.03)
        b.sphere((0.70 * s, -0.655, 2.68), 0.045, gold, "Torso", seg=10)
        C.stitches(b, (0.50 * s, -0.615, 2.34), (0.90 * s, -0.615, 2.34), m("cloth", "#f4e0a8", 0.8), "Torso", 6, 0.013)
    for s, arm, _ in SIDES:                                                         # leather shoulder and elbow patches, stitched
        b.box((1.5 * s, 0, 3.86), (1.12, 1.12, 0.34), le, arm, bevel=0.14, seg=4)
        b.box((1.5 * s, 0.585, 3.0), (0.56, 0.05, 0.50), le, arm, bevel=0.06)
        C.stitches(b, (1.5 * s - 0.44, -0.57, 3.64), (1.5 * s + 0.44, -0.57, 3.64), m("cloth", "#f4e0a8", 0.8), arm, 8, 0.013)
        for k in range(3):
            b.box((1.5 * s, 0, 2.50 + 0.10 * k), (1.13 - 0.02 * k, 1.13 - 0.02 * k, 0.06), le if k % 2 else m("cloth", "#c8402c", 0.8), arm, bevel=0.025)
    t = np.linspace(0, 1, 200)                                                      # the coil of bell rope, from the left shoulder to the right hip
    for k in range(3):
        a = 2 * PI * t
        rope(b, np.stack([-0.02 + np.sin(a) * (0.98 + 0.04 * k) * 0.95 + 0.0, -np.cos(a) * (0.60 + 0.035 * k) - 0.05, 3.12 - np.sin(a) * 0.78 + 0.10 * (k - 1)], -1), 0.065, rp, "Torso", 40)
    F.belt(b, le, gold, z=2.14, h=0.22, pouches=False)
    for k in range(7):
        u = -0.78 + 0.26 * k
        bell(b, (u, -0.68, 1.90 - 0.05 * (k % 2)), 0.092 + 0.02 * (k == 3), "Torso", gold, dk)
        Z.tube(b, [(u, -0.62, 2.10), (u, -0.68, 2.0)], 0.018, le, "Torso", seg=5)
    C.trousers(b, "#5a3458", z0=1.0)
    for s, _, leg in SIDES:
        b.box((0.51 * s, -0.53, 1.52), (0.56, 0.05, 0.46), m("cloth", "#c8602c" if s > 0 else "#2f8a80", 0.85), leg, bevel=0.03)
        C.stitches(b, (0.51 * s - 0.24, -0.565, 1.71), (0.51 * s + 0.24, -0.565, 1.71), m("cloth", "#f4e0a8", 0.8), leg, 6, 0.014)
        C.stitches(b, (0.51 * s - 0.24, -0.565, 1.33), (0.51 * s + 0.24, -0.565, 1.33), m("cloth", "#f4e0a8", 0.8), leg, 6, 0.014)
    boots(b, "#7a4a28", "#efe4cc")
    sc = m("knit", "#c8402c", 0.95)                                                 # red scarf, its ends blown back
    for k in range(3):
        t = np.linspace(0, 2 * PI, 40)
        Z.tube(b, np.stack([np.sin(t) * (0.70 + 0.03 * k), -np.cos(t) * (0.60 + 0.03 * k), 4.02 + 0.10 * k - 0.05 * np.cos(t)], -1), 0.12, sc, "Torso", seg=8)
    for q, ln in ((-0.26, 1.7), (0.20, 1.35)):
        def fn(u, v, q=q, ln=ln):
            return (q + (u - 0.5) * 0.40 + 0.12 * math.sin(v * 4 + q * 9), 0.62 + ln * v, 4.02 - 0.55 * v ** 1.5 + 0.16 * math.sin(v * 6.5 + u))
        F.sheet(b, fn, 6, 18, sc, "Torso", th=0.06)
        for k in range(5):
            u = (k + 0.5) / 5
            p = np.array(fn(u, 1.0))
            Z.tube(b, [p, p + [0, 0.12, -0.03], p + [0, 0.22, -0.02]], 0.03, m("knit", "#efe4cc", 0.95), "Torso", seg=5)
    goggles(b, 5.20, gold, m("gloss", "#2fa8a0", 0.1), y=-0.72)
    C.hands(b, skin)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.20), (1.06, 1.06, 0.30), le, arm, bevel=0.06)          # rope gloves without fingers


def uncle(b, skin, rig=None):
    """The uncle: a big flowered holiday shirt, braces, sandals over socks, straw hat, proud moustache (drawn on the face)."""
    ss = m("cloth", "#f07a58", 0.85)
    b.box((0, 0, 3.0), (2.08, 1.14, 2.0), ss, "Torso", bevel=0.12, seg=4)
    b.sphere((0, -0.34, 2.62), 0.82, ss, "Torso", scale=(1.12, 0.66, 0.72), seg=26)
    fl, co, lf = m("cloth", "#fff0c8", 0.85), m("cloth", "#f0b030", 0.85), m("cloth", "#2f8a6a", 0.85)
    r = np.random.default_rng(3)
    for k in range(13):
        x, z = -0.86 + 0.29 * (k % 7) + 0.1 * r.random(), 2.25 + 0.62 * (k // 7) + 0.5 * r.random() + 0.3
        y = -0.60 - 0.30 * max(0, 1 - ((x / 0.9) ** 2 + ((z - 2.62) / 0.6) ** 2)) ** 0.5
        Z.blossom(b, (x, y, z), 0.13, fl if k % 2 else co, co if k % 2 else ss, "Torso", a0=k)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.05), (0.98, 0.98, 1.8), skin, arm, bevel=0.12, seg=4)
        b.box((x, 0, 3.58), (1.16, 1.16, 0.92), ss, arm, bevel=0.13, seg=4)
        b.box((x, 0, 3.14), (1.20, 1.20, 0.08), co, arm, bevel=0.03)
        for k in range(3):
            Z.blossom(b, (x - 0.34 + 0.34 * k, -0.60, 3.42 + 0.22 * (k % 2)), 0.12, fl if k % 2 else co, ss, arm, a0=k * 2)
        b.box((0.52 * s, 0, 3.06), (0.17, 1.22, 2.06), m("leather", "#6a4020", 0.6), "Torso", bevel=0.04)
    C.trousers(b, "#4a6a8a", z0=1.18, cuff="#6a8aa8")
    for s, _, leg in SIDES:
        x = 0.51 * s
        b.box((x, 0, 0.72), (0.86, 0.88, 0.95), skin, leg, bevel=0.12)
        b.box((x, 0, 0.44), (0.92, 0.94, 0.62), m("knit", "#f4ecd8", 0.95), leg, bevel=0.12)
        for k in range(2):
            b.box((x, 0, 0.58 + 0.12 * k), (0.945, 0.965, 0.05), m("cloth", "#c8402c", 0.9), leg, bevel=0.02)
        b.box((x, -0.10, 0.22), (0.90, 1.14, 0.32), m("knit", "#f4ecd8", 0.95), leg, bevel=0.12)
        b.box((x, -0.10, 0.05), (1.02, 1.30, 0.12), m("leather", "#6a4020", 0.7), leg, bevel=0.05)
        for y in (-0.42, 0.06):
            b.box((x, y, 0.24), (1.0, 0.20, 0.38), m("leather", "#8a5630", 0.65), leg, bevel=0.08)
    st = m("canvas", "#ecca78", 0.95)                                               # straw hat, a little too big
    for k in range(9):
        t = np.linspace(0, 2 * PI, 48)
        rr = 1.30 - 0.075 * k
        Z.tube(b, np.stack([np.sin(t) * rr, -np.cos(t) * rr, 5.12 + 0.02 * k + 0.05 * np.sin(t * 2) * (1 - k / 9)], -1), 0.05, st, "Head", seg=6)
    for k in range(9):
        t = np.linspace(0, 2 * PI, 40)
        rr = 0.70 * (1 - (k / 9) ** 3.2) ** 0.5 + 0.02
        Z.tube(b, np.stack([np.sin(t) * rr, -np.cos(t) * rr, np.full(40, 5.16 + 0.072 * k)], -1), 0.055, st, "Head", seg=6)
    b.sphere((0, 0, 5.50), 0.62, st, "Head", scale=(1, 1, 0.42), seg=20)
    b.cyl((0, 0, 5.27), 0.755, 0.17, m("cloth", "#c8402c", 0.85), "Head", seg=36)
    C.hands(b, skin)


def mail(b, skin, rig=None):
    """The mailman: royal blue uniform with red piping and brass buttons, short trousers, a huge satchel, a cap with a winged letter, sweat band."""
    bl, rd, gold, le = m("cloth", "#2a58b8", 0.85), m("cloth", "#d8382c", 0.85), m("metal", "#f0b83c", 0.28, 1.0), m("leather", "#8a5630", 0.6)
    b.box((0, 0, 3.0), (2.03, 1.06, 2.0), bl, "Torso", bevel=0.10, seg=4)
    b.box((0, -0.545, 3.0), (0.09, 0.05, 1.92), rd, "Torso", bevel=0.01)
    for s in (1, -1):
        for k in range(5):
            b.sphere((0.24 * s, -0.575, 2.30 + 0.34 * k), 0.065, gold, "Torso", scale=(1, 0.6, 1), seg=12)
        b.box((0.62 * s, -0.56, 3.42), (0.48, 0.07, 0.42), bl, "Torso", bevel=0.03)
        b.box((0.62 * s, -0.58, 3.62), (0.52, 0.08, 0.13), rd, "Torso", bevel=0.03)
        b.box((0.26 * s, -0.50, 4.02), (0.46, 0.22, 0.18), m("cloth", "#f4ecd8", 0.85), "Torso", bevel=0.05, rot=(0.2, 0.35 * s, 0))
    b.box((0, -0.60, 3.86), (0.20, 0.10, 0.17), rd, "Torso", bevel=0.04)
    b.box((0, -0.62, 3.60), (0.17, 0.06, 0.50), rd, "Torso", bevel=0.03)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.05), (0.98, 0.98, 1.8), skin, arm, bevel=0.12, seg=4)
        b.box((x, 0, 3.52), (1.09, 1.09, 1.0), bl, arm, bevel=0.13, seg=4)
        b.box((x, 0, 3.06), (1.13, 1.13, 0.10), rd, arm, bevel=0.03)
        b.box((x, 0, 4.0), (0.70, 0.86, 0.10), rd, arm, bevel=0.03)
        for k in range(6):
            b.sphere((x - 0.30 + 0.12 * k, -0.42, 4.03), 0.05, gold, arm, seg=8)
    b.box((0, -0.02, 3.12), (0.19, 1.20, 2.55), le, "Torso", bevel=0.03, rot=(0, -0.68, 0))
    b.box((-1.10, -0.02, 1.90), (0.56, 1.36, 1.0), le, "Torso", bevel=0.10)          # the bag, stuffed with six years of mail
    b.box((-1.38, -0.02, 2.05), (0.12, 1.40, 0.76), m("leather", "#6a3e20", 0.6), "Torso", bevel=0.05)
    b.box((-1.46, -0.02, 1.74), (0.05, 0.20, 0.26), gold, "Torso", bevel=0.02)
    r = np.random.default_rng(5)
    for k in range(11):
        a = (r.random() - 0.5) * 0.7
        b.box((-1.10 + 0.05 * (k % 5) - 0.1, -0.52 + 0.10 * k, 2.50 + 0.10 * r.random()), (0.40, 0.035, 0.46), m("cloth", ["#fff6e0", "#f0d8c0", "#e8e8f4"][k % 3], 0.9), "Torso", bevel=0.005, rot=(a * 0.4, a, 0))
    F.belt(b, le, gold, z=2.14, h=0.20, pouches=False)
    for s, _, leg in SIDES:
        x = 0.51 * s
        b.box((x, 0, 1.62), (1.0, 1.0, 0.86), bl, leg, bevel=0.08)
        b.box((x + 0.49 * s, 0, 1.62), (0.05, 0.16, 0.84), rd, leg, bevel=0.01)
        b.box((x, 0, 1.22), (1.05, 1.05, 0.10), rd, leg, bevel=0.03)
        b.box((x, 0, 0.90), (0.84, 0.86, 0.7), skin, leg, bevel=0.10)
        b.box((x, 0, 0.58), (0.92, 0.94, 0.50), m("knit", "#f4ecd8", 0.95), leg, bevel=0.10)
        b.box((x, 0, 0.72), (0.95, 0.97, 0.08), rd, leg, bevel=0.03)
    C.sneakers(b, "#d8382c", sole="#f0e8d8", lace="#fff6e0")
    b.cyl((0, 0, 5.24), 0.80, 0.34, bl, "Head", seg=36, radius2=0.86)               # cap
    b.sphere((0, 0, 5.40), 0.90, bl, "Head", scale=(1, 1, 0.24), seg=28)
    b.cyl((0, 0, 5.14), 0.815, 0.12, rd, "Head", seg=36)

    def visor(u, v):
        a = (u - 0.5) * 2.1
        return (math.sin(a) * (0.78 + 0.36 * v), -math.cos(a) * (0.78 + 0.42 * v), 5.13 - 0.15 * v)
    F.sheet(b, visor, 24, 6, m("gloss", "#1a2030", 0.2), "Head", th=0.05)
    b.box((0, -0.87, 5.33), (0.30, 0.05, 0.20), gold, "Head", bevel=0.02)
    for s in (1, -1):
        for k in range(3):
            Z.tube(b, [(0.15 * s, -0.87, 5.37 - 0.05 * k), (0.34 * s, -0.84, 5.45 - 0.07 * k), ((0.50 - 0.06 * k) * s, -0.76, 5.45 - 0.09 * k)], lambda u: 0.032 * (1 - 0.7 * u), gold, "Head", seg=6)
    C.hands(b, skin)


def folka(b, skin, rig=None):
    """Townsman: quilted wind waistcoat over a rolled shirt, tool belt, tall lace boots, a wool cap with a brass button."""
    vs, gold, le = m("cloth", "#3f7a6a", 0.88), m("metal", "#d8a440", 0.3, 1.0), m("leather", "#6a4020", 0.65)
    tunic(b, "#ece0c4", sleeve=2.75, cuff="#ece0c4")
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.55), (0.98, 0.98, 0.85), skin, arm, bevel=0.12)
        b.box((0.60 * s, 0, 3.02), (0.90, 1.16, 1.98), vs, "Torso", bevel=0.10, seg=4)
        for k in range(6):
            b.box((0.60 * s, 0, 2.20 + 0.32 * k), (0.93, 1.21, 0.22), vs, "Torso", bevel=0.09, seg=4)
        for k in range(4):
            b.sphere((0.20 * s, -0.62, 2.36 + 0.42 * k), 0.05, gold, "Torso", seg=10)
    F.belt(b, le, gold, z=2.10, h=0.24)
    C.trousers(b, "#6a5a4a", z0=0.9)
    boots(b, "#5a3a24", "#d8c8a8")
    F.mantle(b, "#d8604a", x=1.06, y=0.66, drop=0.30, kind="knit")
    cp = m("knit", "#d8604a", 0.95)
    b.sphere((0, 0.02, 5.10), 0.80, cp, "Head", scale=(1, 1, 0.80), seg=28)
    for k in range(3):
        t = np.linspace(0, 2 * PI, 40)
        Z.tube(b, np.stack([np.sin(t) * 0.80, -np.cos(t) * 0.80, 5.02 + 0.10 * k + 0 * t], -1), 0.075, cp, "Head", seg=8)
    b.sphere((0, 0, 5.80), 0.17, m("knit", "#f4ecd8", 0.95), "Head", seg=14)
    C.hands(b, skin)


def folkb(b, skin, rig=None):
    """Townswoman: long buttoned wind coat with embroidered hem, woven shawl, a satchel of herbs."""
    tunic(b, "#8a5aa0", cuff="#f0c860")
    gold, ap = m("metal", "#d8a440", 0.3, 1.0), m("cloth", "#f0c860", 0.85)
    F.skirt(b, "#ece0c4", 2.08, 0.50, x=0.53, y=0.54, flare=0.12, kind="canvas")
    F.skirt(b, "#8a5aa0", 2.10, 0.78, x=0.57, y=0.58, flare=0.20, hem="#f0c860")
    Z.obi(b, "#d8604a", h=0.36)
    for s, _, leg in SIDES:
        diamonds(b, 1.10, ap, 0.44, -0.745, leg, 4, 0.13, 0.48 * s)
        diamonds(b, 1.34, m("cloth", "#d8604a", 0.85), 0.40, -0.725, leg, 5, 0.08, 0.48 * s)
    boots(b, "#6a4028", "#ece0c4")
    F.mantle(b, "#3f8a80", x=1.10, y=0.70, drop=0.50, kind="knit", hem="#f0c860")
    b.sphere((0, -0.74, 3.86), 0.11, gold, "Torso", scale=(1, 0.5, 1), seg=14)
    for k in range(5):
        b.sphere((0, -0.575, 2.44 + 0.22 * k), 0.05, gold, "Torso", seg=10)
    C.hands(b, skin)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_gale", "#a83c1c", "#f0a040", "#e8b088"), "uncle": (uncle, None, "#6a4a34", None, "#dc9c74"), "mail": (mail, None, "#5a3a20", None, "#e0a880"),
    "folka": (folka, None, "#3a2418", None, "#d8a078"), "folkb": (folkb, "anime_buns", "#3a2030", None, "#d0987a"),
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
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#e9a21c", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        else:                                                                       # short hair under a hat
            hm = L.mat("hair_main", col, 0.42)
            for s in (1, -1):
                b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), hm, "Head", bevel=0.045)
            for k in range(9):
                a = PI + (k - 4) * 0.27
                b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.72 - 0.05 * (k % 2)), 0.17, hm, "Head", scale=(1, 0.7, 1.7), seg=10)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"tw_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
