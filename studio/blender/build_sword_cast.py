"""The cast of "My Magic Sword Is a COWARD": an autumn valley where everybody wears a thick embroidered coat with a fur collar and carved buttons.

Run: .venv/bin/python blender/build_sword_cast.py [names]  -> assets/cs_<hero|sister|baker|mom|grandma|folka|folkb|girl|baby>.glb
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
from clothes import SIDES, m  # noqa: E402

PI = math.pi
X90 = (PI / 2, 0, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
FUR = "#f0e2c4"


# ---------- hair for this film ----------
def anime_gust(h):
    """The boy: hair that looks as if he has been running into the wind his whole life. Everything is swept back, one tuft stands up in front."""
    line = H.hairline(0.40, 0.02, -0.40)
    h.cap(line, off=0.06)
    H.sides(h, 0.08, line, w=0.36, sw=0.34)
    for az, s0, up, ln, w in ((-1.9, 0.38, 0.25, 0.74, 0.50), (-1.2, 0.34, 0.55, 0.78, 0.52), (-0.6, 0.24, 0.85, 0.78, 0.50), (0.0, 0.18, 0.95, 0.82, 0.52), (0.6, 0.24, 0.85, 0.78, 0.50), (1.2, 0.34, 0.55, 0.78, 0.52), (1.9, 0.38, 0.25, 0.74, 0.50), (2.6, 0.42, 0.10, 0.80, 0.54), (3.1, 0.40, 0.20, 0.86, 0.56), (-2.6, 0.42, 0.10, 0.80, 0.54), (3.1, 0.18, 0.70, 0.80, 0.52)):
        h.spike(az, s0, H.rad(az, up) + [0, -1.0, 0.12], ln, w, bend=(0.10, -0.40, 0.34), th=w * 0.48)
    h.streak(lambda: [h.spike(0.35, 0.14, [0.25, -0.2, 1.0], 0.62, 0.30, bend=(0.2, -0.5, 0.1), th=0.18), h.spike(-0.35, 0.20, [-0.3, -0.7, 0.8], 0.60, 0.26, bend=(0, -0.4, 0.3), th=0.16)])
    h.bangs(((-0.55, -0.90, -0.06, 0.30), (-0.50, -0.55, 0.16, 0.34), (-0.35, -0.22, 0.22, 0.34), (-0.40, 0.12, 0.14, 0.24), (-0.30, 0.45, 0.22, 0.34), (-0.25, 0.80, 0.02, 0.32)))
    H.ahoge(h)


def anime_sidebraid(h):
    """The sister: smooth heavy fringe and one thick braid that falls over the left shoulder, with a red ribbon."""
    line = H.hairline(0.34, -0.06, -0.52)
    h.cap(line, off=0.07)
    H.sides(h, 0.34, line, w=0.36, sw=0.06)
    for i in range(9):
        az = 0.9 + (2 * PI - 1.8) * i / 8
        az = az - 2 * PI if az > PI else az
        h.over(az, 0.10, H.z_to_s(-0.44), 0.12, 0.06, sw=0.05, lift=0.07, w=0.46)
    h.bangs(((0.10, -0.95, -0.20, 0.34), (0.08, -0.62, 0.05, 0.36), (0.05, -0.28, 0.12, 0.36), (0.0, 0.06, 0.09, 0.34), (-0.05, 0.40, 0.12, 0.36), (-0.08, 0.74, 0.02, 0.34), (-0.10, 1.00, -0.22, 0.32)))


H.STYLES.update(anime_gust=anime_gust, anime_sidebraid=anime_sidebraid)


# ---------- the coat everybody in this valley wears ----------
def tuft(b, pts, r, mt, bone, seed=1):
    """fluffy fur along a line of points"""
    rn = random.Random(seed)
    for p in pts:
        for _ in range(2):
            b.sphere((p[0] + rn.uniform(-0.05, 0.05), p[1] + rn.uniform(-0.05, 0.05), p[2] + rn.uniform(-0.05, 0.05)), r * rn.uniform(0.75, 1.15), mt, bone, scale=(1, 1, rn.uniform(0.8, 1.25)), rot=(rn.uniform(-1, 1), rn.uniform(-1, 1), 0), seg=8)


def ring(cx, x, y, z, n, dz=0.0):
    out = []
    for i in range(n):
        a = 2 * PI * i / n
        q = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** -0.2
        out.append((cx + math.sin(a) * q * x, -math.cos(a) * q * y, z - dz * math.cos(a)))
    return out


def leaf(b, p, r, a, mt, bone, y=-1):
    """an embroidered leaf"""
    b.sphere(p, r, mt, bone, scale=(0.48, 0.18, 1.0), rot=(0, a, 0), seg=10)


def vine(b, x0, x1, z, y, th, lf, fl, bone, n=6, amp=0.07, r=0.09, seed=0):
    """embroidered vine with leaves and flowers"""
    t = np.linspace(0, 1, n * 6)
    Z.tube(b, np.stack([x0 + (x1 - x0) * t, np.full(len(t), y), z + amp * np.sin(t * n * PI + seed)], -1), 0.020, th, bone, seg=5)
    for i in range(n):
        u = (i + 0.5) / n
        s = 1 if (i + seed) % 2 else -1
        x, zz = x0 + (x1 - x0) * u, z + amp * math.sin(u * n * PI + seed)
        if i % 2:
            Z.blossom(b, (x, y, zz + 0.05 * s), r * 0.95, fl, th, bone, y=math.copysign(1, y), a0=i)
        else:
            leaf(b, (x - 0.05, y, zz + 0.10 * s), r, 0.7 * s, lf, bone)
            leaf(b, (x + 0.07, y, zz + 0.10 * s), r * 0.9, -0.6 * s, lf, bone)


def coat(b, main, trim, thread, flower, fur=FUR, skirt=0.72, flare=0.30, buttons="#e8d0a0", kind="canvas", cuffs=True):
    mt, tr, th, fl, fu = m(kind, main, 0.95), m("cloth", trim, 0.85), m("cloth", thread, 0.6), m("cloth", flower, 0.7), m("knit", fur, 1.0)
    b.box((0, 0, 3.0), (2.10, 1.16, 2.02), mt, "Torso", bevel=0.13, seg=4)
    F.skirt(b, main, 2.14, skirt, x=0.56, y=0.60, flare=flare, kind=kind)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.18), (1.10, 1.10, 1.70), mt, arm, bevel=0.16, seg=4)
        b.box((x, 0, 2.52), (1.17, 1.17, 0.26), tr, arm, bevel=0.05)
        for y in (-0.60, 0.60):
            vine(b, x - 0.46, x + 0.46, 2.86, y * 0.945, th, th, fl, arm, n=4, amp=0.05, r=0.085, seed=int(s > 0))
        if cuffs:
            tuft(b, ring(x, 0.52, 0.52, 2.32, 16), 0.13, fu, arm, seed=3)
        for y in (-1, 1):                                                              # hem band with leaves
            yy = y * (0.60 + flare + 0.01)
            b.box((0.53 * s, yy - 0.02 * y, skirt + 0.17), (0.98 + 0.02, 0.05, 0.22), tr, leg, bevel=0.02)
            for k in range(4):
                leaf(b, (0.53 * s - 0.36 + 0.24 * k, yy + 0.02 * y, skirt + 0.17), 0.085, 0.8 if k % 2 else -0.8, th, leg)
        b.box((0.62 * s, -0.585, 3.02), (0.05, 0.03, 1.7), th, "Torso", bevel=0.01)
    b.box((0, -0.60, 3.0), (0.36, 0.07, 1.96), tr, "Torso", bevel=0.03)                 # placket with carved wooden buttons and cord loops
    bt, cd = m("leather", buttons, 0.55), m("cloth", thread, 0.7)
    for k in range(4):
        z = 2.34 + 0.42 * k
        Z.tube(b, [(-0.40, -0.61, z), (-0.20, -0.665, z + 0.05), (0, -0.67, z), (-0.20, -0.665, z - 0.05), (-0.40, -0.61, z)], 0.022, cd, "Torso", seg=5)
        Z.tube(b, [(0.40, -0.61, z), (0.20, -0.665, z + 0.05), (0, -0.67, z), (0.20, -0.665, z - 0.05), (0.40, -0.61, z)], 0.022, cd, "Torso", seg=5)
        b.cyl((0, -0.68, z), 0.115, 0.07, bt, "Torso", rot=X90, seg=18)
        for a in range(3):
            b.cyl((math.sin(a * 2.09) * 0.045, -0.72, z + math.cos(a * 2.09) * 0.045), 0.016, 0.02, m("leather", "#5a3a20", 0.8), "Torso", rot=X90, seg=6)
    for s in (1, -1):                                                                  # flowers on the chest
        for k, (dx, dz) in enumerate(((0, 0), (0.20, 0.19), (-0.02, 0.36))):
            Z.blossom(b, ((0.80 + dx * 0.4) * s, -0.592, 3.20 + dz), 0.13 - 0.02 * k, fl, th, "Torso", a0=k)
            leaf(b, ((0.80 + dx * 0.4 - 0.13) * s, -0.59, 3.12 + dz), 0.09, 0.8 * s, th, "Torso")
    for y in (0.592,):                                                                 # a big embroidered sun on the back
        Z.blossom(b, (0, y, 3.22), 0.36, th, fl, "Torso", y=1)
        Z.blossom(b, (0, y + 0.01, 3.22), 0.20, fl, th, "Torso", y=1, a0=0.6)
        vine(b, -0.9, 0.9, 2.5, y, th, th, fl, "Torso", n=8, amp=0.07)
    tuft(b, ring(0, 0.80, 0.58, 3.98, 26, 0.10), 0.20, fu, "Torso", seed=5)             # fur collar


def sash(b, col, buckle="#e8b84a", z=2.22):
    F.belt(b, m("leather", col, 0.6), m("metal", buckle, 0.3, 1.0), z=z, h=0.24, pouches=False)


def felt_boots(b, main, trim, thread):
    for s, _, leg in SIDES:
        x = 0.51 * s
        mt = m("leather", main, 0.55)
        b.box((x, 0, 0.58), (0.96, 0.98, 0.86), mt, leg, bevel=0.13, seg=4)
        b.box((x, -0.14, 0.27), (0.98, 1.24, 0.42), mt, leg, bevel=0.16, seg=4)
        b.sphere((x, -0.78, 0.36), 0.16, mt, leg, scale=(1.3, 0.9, 0.9), seg=12)        # turned-up toe
        b.box((x, -0.10, 0.05), (1.02, 1.28, 0.12), m("leather", "#3e2a1c", 0.8), leg, bevel=0.03)
        tuft(b, ring(x, 0.48, 0.48, 1.02, 14), 0.12, m("knit", trim, 1.0), leg, seed=8)
        for q in (-1, 1):
            Z.tube(b, [(x - 0.36 * q, -0.50, 0.90), (x + 0.36 * q, -0.52, 0.52)], 0.022, m("cloth", thread, 0.7), leg, seg=5)


# ---------- the cast ----------
def hero(b, skin, rig=None):
    """The boy: deep teal coat, gold leaves, a long rust scarf that streams behind him when he runs."""
    coat(b, "#1f6a70", "#143f48", "#f2b838", "#ff8a4a")
    sash(b, "#7a4424")
    C.trousers(b, "#5a4632", kind="canvas", z0=0.9)
    felt_boots(b, "#8a4a26", FUR, "#f2b838")
    sc, st = m("knit", "#d8542a", 0.95), m("knit", "#ffc85a", 0.95)
    for k in range(3):
        t = np.linspace(0, 2 * PI, 40)
        Z.tube(b, np.stack([np.sin(t) * (0.76 - 0.03 * k), -np.cos(t) * (0.66 - 0.03 * k), 4.02 + 0.13 * k - 0.06 * np.cos(t)], -1), 0.13, sc if k != 1 else st, "Torso", seg=8)

    def tail(u, v):
        return (-0.62 + 0.50 * u + 0.10 * math.sin(v * 5), 0.66 + 0.42 * v + 0.07 * math.sin(v * 9), 4.0 - 1.75 * v)
    F.sheet(b, tail, 6, 22, sc, "Torso", th=0.09)
    for v in (0.80, 0.90):
        a, c = tail(0, v), tail(1, v)
        Z.tube(b, [(a[0], a[1] + 0.05, a[2]), (c[0], c[1] + 0.05, c[2])], 0.045, st, "Torso", seg=6)
    C.hands(b, skin)


def sister(b, skin, rig=None):
    """The sister: crimson coat with cream embroidery, a wide skirt, a silver bell on her sash, one long braid."""
    coat(b, "#a82a3c", "#6e1828", "#ffe9b8", "#ffc04a", skirt=0.52, flare=0.42)
    sash(b, "#ffe0a0", "#cfd8e4")
    felt_boots(b, "#6e3a2a", FUR, "#ffe9b8")
    si = m("metal", "#dfe8f2", 0.2, 1.0)
    b.sphere((0.55, -0.80, 1.98), 0.14, si, "Torso", cut_below=-0.03, seg=16)
    b.cyl((0.55, -0.80, 1.96), 0.16, 0.04, si, "Torso", seg=18)
    hm, rb = L.mat("hair_main", "#8a4a22", 0.42), m("cloth", "#e8344a", 0.6)
    for k in range(9):                                                                 # the braid
        z = 4.20 - 0.24 * k
        for q in (1, -1):
            b.sphere((0.66 + 0.09 * q * (1 - k * 0.05), -0.46 - 0.17 * min(1, k * 0.5), z), 0.20 - 0.008 * k, hm, "Torso", scale=(0.85, 0.75, 1.0), rot=(0, 0.6 * q, 0), seg=12)
    b.sphere((0.66, -0.64, 1.98), 0.17, hm, "Torso", scale=(0.8, 0.7, 1.4), seg=10)
    b.cyl((0.66, -0.63, 2.18), 0.15, 0.14, rb, "Torso", seg=14)
    for q in (1, -1):
        b.sphere((0.66 + 0.18 * q, -0.68, 2.20), 0.15, rb, "Torso", scale=(1.2, 0.4, 0.8), rot=(0, 0.4 * q, 0), seg=12)
    C.hands(b, skin)


def baker(b, skin, rig=None):
    """The baker: cream coat over a very round belly, flour everywhere, scorched sleeves, a hat like a loaf of bread."""
    coat(b, "#f0dcb4", "#c8823a", "#b4522a", "#ffb040", skirt=0.92, flare=0.30, buttons="#8a5630")
    ap = m("canvas", "#fffaf0", 0.95)
    b.sphere((0, -0.30, 2.62), 0.98, ap, "Torso", scale=(1.02, 0.70, 0.86), seg=26)
    b.box((0, -0.63, 3.42), (1.10, 0.07, 0.80), ap, "Torso", bevel=0.04)
    for s, arm, leg in SIDES:
        b.box((0.44 * s, -0.60, 3.80), (0.14, 0.08, 0.6), ap, "Torso", bevel=0.02)
        b.box((0.32 * s, -0.86, 1.48), (0.66, 0.05, 1.0), ap, leg, bevel=0.02, rot=(-0.18, 0, 0))
        b.box((1.5 * s, 0, 2.40), (1.14, 1.14, 0.24), m("cloth", "#3a2a20", 0.95), arm, bevel=0.05)     # scorched
        for k in range(3):
            b.sphere((1.5 * s - 0.3 + 0.28 * k, -0.56, 2.58), 0.12, m("cloth", "#3a2a20", 0.95), arm, scale=(1, 0.2, 1.5), seg=8)
    for x, z in ((-0.5, 2.8), (0.42, 2.45), (0.1, 3.3)):
        b.sphere((x, -0.94 + 0.12 * abs(z - 2.6), z), 0.15, m("cloth", "#e8c890", 1.0), "Torso", scale=(1.2, 0.2, 0.8), seg=10)
    C.trousers(b, "#8a5630", kind="canvas", z0=0.6)
    felt_boots(b, "#5a3420", FUR, "#ffb040")
    br, dk = m("bread", "#e0a050", 0.8), m("canvas", "#fff6e4", 0.95)
    b.cyl((0, 0, 5.26), 0.80, 0.34, dk, "Head", seg=40)
    for k in range(9):                                                                 # puffy hat
        a = 2 * PI * k / 9
        b.sphere((math.sin(a) * 0.46, -math.cos(a) * 0.46, 5.72), 0.44, dk, "Head", seg=16)
    b.sphere((0, 0, 5.86), 0.56, dk, "Head", scale=(1, 1, 0.8), seg=20)
    b.sphere((0.30, -0.78, 5.40), 0.20, br, "Head", scale=(1.6, 0.8, 0.7), rot=(0, 0.4, 0), seg=14)
    C.hands(b, skin)


def mom(b, skin, rig=None):
    coat(b, "#d8952c", "#8a5214", "#fff0c8", "#c83a3a", skirt=0.40, flare=0.36)
    F.mantle(b, "#2c5a62", x=1.18, y=0.76, drop=0.80, kind="knit", hem="#ffe0a0")
    tuft(b, ring(0, 0.80, 0.60, 4.0, 26, 0.10), 0.19, m("knit", FUR, 1.0), "Torso", seed=7)
    sash(b, "#8a3a2a")
    felt_boots(b, "#6e3a2a", FUR, "#fff0c8")
    C.hands(b, skin)


def grandma(b, skin, rig=None):
    """Grandma: plum coat, a thick patchwork shawl, round glasses."""
    coat(b, "#6a3a5a", "#42203a", "#ffd890", "#ff9a7a", skirt=0.36, flare=0.40)
    F.mantle(b, "#e8c06a", x=1.20, y=0.78, drop=1.05, kind="knit")
    for i in range(26):
        a = 2 * PI * i / 26
        q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
        Z.tube(b, [(math.sin(a) * q * 1.20, -math.cos(a) * q * 0.79, 3.02), (math.sin(a) * q * 1.23, -math.cos(a) * q * 0.82, 2.84)], 0.04, m("knit", "#c8542e", 0.95), "Torso", seg=6)
    fr, t = m("metal", "#e8b84a", 0.3, 1.0), np.linspace(0, 2 * PI, 28)
    for s in (1, -1):
        Z.tube(b, np.stack([0.17 * s * 0.80 + np.cos(t) * 0.155, np.full(28, -0.72), 4.70 + np.sin(t) * 0.15], -1), 0.020, fr, "Head", seg=6)
        Z.tube(b, [(0.29 * s, -0.72, 4.72), (0.50 * s, -0.56, 4.74), (0.68 * s, -0.10, 4.74)], 0.020, fr, "Head", seg=6)
    felt_boots(b, "#5a3420", FUR, "#ffd890")
    C.hands(b, skin)


def folka(b, skin, rig=None):
    """Townsman: fur hat with flaps."""
    coat(b, "#7a8a3a", "#4a5420", "#ffe2a0", "#e86a3a")
    sash(b, "#6a3a20")
    C.trousers(b, "#6a5236", kind="canvas", z0=0.8)
    felt_boots(b, "#5a3420", FUR, "#ffe2a0")
    fu, ht = m("knit", "#c89a68", 1.0), m("canvas", "#7a8a3a", 0.95)
    b.sphere((0, 0, 5.24), 0.84, ht, "Head", scale=(1, 1, 0.80), cut_below=-0.05, seg=30)
    tuft(b, ring(0, 0.76, 0.76, 5.22, 26), 0.19, fu, "Head", seed=4)
    for s in (1, -1):
        tuft(b, [(0.78 * s, 0.05, 5.05 - 0.17 * k) for k in range(5)], 0.17, fu, "Head", seed=6)
    C.hands(b, skin)


def folkb(b, skin, rig=None):
    """Townswoman: headscarf with flowers."""
    coat(b, "#c8643a", "#7a3018", "#ffe9b8", "#ffd050", skirt=0.44, flare=0.40)
    sash(b, "#ffe0a0")
    felt_boots(b, "#6e3a2a", FUR, "#ffe9b8")
    sc, fl = m("cloth", "#2f7a7a", 0.85), m("cloth", "#ffd050", 0.7)
    b.sphere((0, 0.05, 4.86), 0.80, sc, "Head", scale=(1.0, 0.98, 1.02), cut_below=0.16, seg=32)
    b.sphere((0, 0.32, 4.60), 0.62, sc, "Head", scale=(1.12, 0.85, 1.05), seg=24)
    for k in range(9):
        a = -PI / 2 + PI * k / 8
        Z.blossom(b, (math.sin(a) * 0.80, -math.cos(a) * 0.76, 5.08 + 0.16 * math.cos(a)), 0.10, fl, sc, "Head", y=-1 if abs(a) < 1.2 else 1, a0=k)
    for s in (1, -1):
        b.sphere((0.16 * s, -0.42, 4.02), 0.18, sc, "Torso", scale=(1.3, 0.6, 0.7), rot=(0, 0.5 * s, 0), seg=12)
    C.hands(b, skin)


def girl(b, skin, rig=None):
    """The next girl: moss green coat, orange mittens, a woolly hat with a huge pompom."""
    coat(b, "#4a8a5a", "#28543a", "#fff0c0", "#ff9ac0", skirt=0.60, flare=0.38)
    sash(b, "#ff9a3a")
    felt_boots(b, "#8a4a26", FUR, "#fff0c0")
    kn, wh = m("knit", "#ff9a3a", 0.95), m("knit", "#fff4dc", 0.95)
    b.sphere((0, 0, 5.10), 0.88, kn, "Head", scale=(1, 1, 0.92), cut_below=0.0, seg=32)
    for k in range(22):
        a = 2 * PI * k / 22
        b.cyl((math.sin(a) * 0.86, -math.cos(a) * 0.86, 5.14), 0.10, 0.30, wh, "Head", seg=8)
    tuft(b, [(0.12 * math.sin(k * 2.1), 0.12 * math.cos(k * 2.1), 6.02 + 0.05 * (k % 3)) for k in range(9)], 0.22, wh, "Head", seed=2)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.13), (0.92, 0.92, 0.36), kn, arm, bevel=0.14)


def baby(b, skin, rig=None):
    """The baby brother: a bear suit with ears and exactly one tooth."""
    fu, li = m("knit", "#d8a468", 1.0), m("knit", "#fff0d0", 1.0)
    b.box((0, 0, 3.0), (2.14, 1.30, 2.04), fu, "Torso", bevel=0.30, seg=5)
    b.sphere((0, -0.36, 2.85), 0.78, li, "Torso", scale=(1.0, 0.55, 1.0), seg=24)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.02), (1.10, 1.10, 1.98), fu, arm, bevel=0.30, seg=5)
        b.box((0.52 * s, -0.03, 1.02), (1.06, 1.18, 2.0), fu, leg, bevel=0.30, seg=5)
        b.sphere((0.52 * s, -0.60, 0.42), 0.30, li, leg, scale=(1, 0.3, 1), seg=14)
        b.sphere((0.58 * s, 0.08, 5.40), 0.30, fu, "Head", scale=(1, 0.6, 1), seg=18)
        b.sphere((0.58 * s, -0.06, 5.40), 0.18, li, "Head", scale=(1, 0.5, 1), seg=14)
    b.sphere((0, 0.05, 4.84), 0.84, fu, "Head", scale=(1.0, 0.98, 1.0), cut_below=0.16, seg=32)
    b.sphere((0, 0.34, 4.60), 0.64, fu, "Head", scale=(1.16, 0.85, 1.08), seg=24)
    b.box((0.0, -0.70, 4.40), (0.115, 0.07, 0.13), m("gloss", "#ffffff", 0.1), "Head", bevel=0.03)          # the tooth


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_gust", "#4a2c1e", "#e88a3a", "#f0bc94"), "sister": (sister, "anime_sidebraid", "#8a4a22", None, "#f4c4a0"), "baker": (baker, None, "#b8763a", None, "#eab088"),
    "mom": (mom, "anime_hanabun", "#5a3020", None, "#eeb890"), "grandma": (grandma, "anime_buns", "#e8e4ec", None, "#ecbc9c"), "folka": (folka, None, "#6a4424", None, "#dca47c"),
    "folkb": (folkb, None, "#5a3420", None, "#eab894"), "girl": (girl, "anime_twintails", "#e8b04a", None, "#f6c8a8"), "baby": (baby, None, None, None, "#f6c4a0"),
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
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#e8344a", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        elif col:                                                                   # short hair under a hat
            hm = L.mat("hair_main", col, 0.42)
            for s in (1, -1):
                b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), hm, "Head", bevel=0.045)
            for k in range(9):
                a = PI + (k - 4) * 0.27
                b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.72 - 0.05 * (k % 2)), 0.17, hm, "Head", scale=(1, 0.7, 1.7), seg=10)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"cs_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
