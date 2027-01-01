"""The cast of "I'm the Only HUMAN at Vampire School": a night school in a castle above the clouds. Everybody wears a black coat with a
high collar, silver bat buttons, silver thorn embroidery and a short cape with stitched roses along the hem.

Run: .venv/bin/python blender/build_vampire_cast.py [names]
-> assets/vs_<hero|friend|girl|principal|flyer|lunch|janitor|king|tan|folka|folkb>.glb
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

PI = math.pi
X90 = (PI / 2, 0, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
SILVER = "#d4dae6"


# ---------- hair for this film ----------
def anime_batwing(h):
    """The hero: swept back from a widow's peak into two raised points, like a bat's ears, with loose locks in front."""
    line = H.hairline(0.34, 0.0, -0.42)
    h.cap(line, off=0.07)
    H.sides(h, 0.12, line, w=0.34, sw=0.18)
    for az, s0, d, ln, w in ((-0.75, 0.24, (-0.55, 0.05, 1.25), 0.92, 0.56), (0.75, 0.24, (0.55, 0.05, 1.25), 0.92, 0.56), (0.0, 0.16, (0.0, -0.45, 1.0), 0.66, 0.54),
                              (-1.5, 0.40, (-0.9, -0.45, 0.6), 0.62, 0.50), (1.5, 0.40, (0.9, -0.45, 0.6), 0.62, 0.50), (-2.3, 0.34, (-0.5, -0.9, 0.55), 0.72, 0.54), (2.3, 0.34, (0.5, -0.9, 0.55), 0.72, 0.54),
                              (3.1, 0.28, (0.0, -1.0, 0.6), 0.74, 0.56), (-2.7, 0.56, (-0.3, -1.0, 0.0), 0.60, 0.50), (2.7, 0.56, (0.3, -1.0, 0.0), 0.60, 0.50), (3.1, 0.06, (0.0, -0.7, 0.95), 0.72, 0.54)):
        h.spike(az, s0, d, ln, w, bend=(0, -0.10, -0.14), th=w * 0.55)
    h.bangs(((-0.55, -1.02, -0.10, 0.32), (-0.35, -0.60, 0.14, 0.30), (-0.05, -0.12, 0.20, 0.30), (0.15, 0.34, 0.16, 0.30), (0.55, 0.98, -0.06, 0.32)))
    h.streak(lambda: h.bangs(((0.05, 0.10, 0.24, 0.26),), off=0.13))


def anime_comet(h):
    """The best friend: a round cloud of short curls that lean forward, two curls over the brow."""
    line = H.hairline(0.36, -0.02, -0.46)
    h.cap(line, off=0.09)
    H.sides(h, 0.10, line, w=0.36, sw=0.10)
    for j, (s0, n, ln) in enumerate(((0.10, 5, 0.42), (0.34, 9, 0.44), (0.58, 9, 0.38))):
        for i in range(n):
            az = 2 * PI * (i + 0.5 * (j % 2)) / n
            if s0 > 0.5 and abs((az + PI) % (2 * PI) - PI) < 0.9:
                continue
            h.spike(az, s0, (math.sin(az) * (0.5 + s0), math.cos(az) * (0.5 + s0) + 0.2, 0.9 - s0), ln, 0.52, bend=(0.35 * math.cos(az), -0.2, -0.45), th=0.34)
    h.bangs(((-0.10, -0.85, 0.04, 0.38), (0.10, -0.34, 0.14, 0.40), (0.30, 0.22, 0.12, 0.40), (0.35, 0.78, 0.02, 0.38)))


H.STYLES.update(anime_batwing=anime_batwing, anime_comet=anime_comet)


# ---------- small things that repeat on every outfit ----------
def bat(b, p, r, mt, bone="Torso", y=-1):
    """a tiny bat: round body, two ears, two scalloped wings"""
    b.sphere(p, r * 0.42, mt, bone, scale=(0.9, 0.7, 1.1), seg=10)
    for s in (1, -1):
        b.cyl((p[0] + 0.17 * r * s, p[1], p[2] + 0.55 * r), 0.13 * r, 0.42 * r, mt, bone, radius2=0.0, seg=6)
        for k, (dx, dz, a, ln) in enumerate(((0.75, 0.25, 1.15, 1.1), (0.95, 0.02, 1.75, 0.9), (0.60, -0.08, 2.2, 0.7))):
            b.sphere((p[0] + dx * r * s, p[1], p[2] + dz * r), r * 0.5 * ln, mt, bone, scale=(1.0, 0.28, 0.42), rot=(0, (a - 1.57) * s, 0), seg=10)


def rose(b, p, r, mt, leaf=None, bone="Torso", y=-1):
    """a stitched rose: a heart wound from three rings, two leaves"""
    b.sphere(p, r, mt, bone, scale=(1, 0.45, 1), seg=14)
    for k, (q, tu) in enumerate(((1.04, 1.2), (0.70, 1.1), (0.40, 1.0))):
        Z.tube(b, Z.spiral((p[0], p[1] + y * r * (0.30 + 0.14 * k), p[2]), r * q, tu, a0=2.1 * k, n=18), r * 0.16, mt, bone, seg=6)
    if leaf:
        for a in (0.5, 2.7):
            b.sphere((p[0] + math.cos(a) * r * 1.35, p[1], p[2] - abs(math.sin(a)) * r * 0.9), r * 0.55, leaf, bone, scale=(1.2, 0.3, 0.55), rot=(0, 0.5 if a < 1 else -0.5, 0), seg=8)


def thorn(b, P, r, mt, bone, every=4, side=(0, -1, 0)):
    """a stitched vine along P with small thorns"""
    P = np.asarray(P, float)
    Z.tube(b, P, r, mt, bone, seg=6)
    for i in range(2, len(P) - 1, every):
        t = P[i + 1] - P[i - 1]
        n = np.cross(t, side)
        n = n / (np.linalg.norm(n) + 1e-9) * (1 if (i // every) % 2 else -1)
        Z.tube(b, [P[i], P[i] + n * r * 3.2, P[i] + n * r * 5.5 + t * 0.3], lambda u: r * (1 - 0.85 * u), mt, bone, seg=5)


def collar(b, main, lining, h=0.80, r=0.90, point=0.30, edge=SILVER, notch=0.24):
    """The high collar: stands up behind the head and ends in two points next to the cheeks."""
    def col(off, v0=0.0, v1=1.0):
        def f(u, v):
            v = v0 + (v1 - v0) * v
            a = PI * (notch + (2 - 2 * notch) * u)
            q = abs(2 * u - 1)
            k = r + 0.24 * v + off
            return (math.sin(a) * k, -math.cos(a) * k * 0.76 + 0.04, 3.88 + h * v * (0.78 + 0.22 * math.cos(a + PI)) + point * v * q ** 7)
        return f
    F.sheet(b, col(0), 40, 6, m("cloth", main, 0.85), "Torso", th=0.06)
    F.sheet(b, col(-0.065), 40, 6, m("cloth", lining, 0.7), "Torso", th=0.03)
    f = col(0.0)
    Z.tube(b, [f(u, 1.0) for u in np.linspace(0, 1, 50)], 0.034, m("metal", edge, 0.25, 1.0), "Torso", seg=7)


def cape(b, main, lining, flower, z1=0.95, top=1.02, bottom=1.62, flowers=7, edge=SILVER, torn=0.0, pattern=True):
    """A cape with deep folds, silver hem, a thorn vine above it and a row of stitched roses."""
    def fn(off, v0=0.0, v1=1.0):
        def f(u, v):
            v = v0 + (v1 - v0) * v
            a = u * 2 - 1
            e = v ** 0.8
            w = top + (bottom - top) * e
            fold = 0.10 * e * math.sin(a * 11 + 0.6) + 0.03 * e * math.sin(a * 27)
            scal = 0.10 * abs(math.sin(a * PI * 2.5)) * v ** 5                          # the hem is scalloped like a bat's wing
            return (a * w, 0.52 + 0.22 * min(1, v * 6) + 0.34 * v ** 1.5 + fold - 0.30 * e * abs(a) ** 3 + off, 4.05 - (4.05 - z1) * v + scal)
        return f
    F.sheet(b, fn(0.03), 60, 24, m("cloth", main, 0.88), th=0.05)
    F.sheet(b, fn(-0.035), 60, 24, m("cloth", lining, 0.6), th=0.03)
    si = m("metal", edge, 0.28, 1.0)
    f = fn(0.075)
    Z.tube(b, [f(u, 0.995) for u in np.linspace(0.005, 0.995, 90)], 0.036, si, "Torso", seg=7)
    if pattern:
        rs, lf = m("cloth", flower, 0.55), m("cloth", "#8fa0b8", 0.6)
        thorn(b, [f(u, 0.80 + 0.035 * math.sin(u * 34)) for u in np.linspace(0.03, 0.97, 70)], 0.016, si, "Torso", 4, (0, 1, 0))
        for k in range(flowers):
            u = (k + 0.5) / flowers
            p = f(u, 0.80 + 0.035 * math.sin(u * 34))
            rose(b, (p[0], p[1] + 0.03, p[2]), 0.12, rs, lf, y=1)
        bat(b, (0, f(0.5, 0.36)[1] + 0.02, f(0.5, 0.36)[2]), 0.42, si, y=1)
        for s in (1, -1):
            u = 0.5 + 0.27 * s
            thorn(b, [f(u + 0.10 * s * math.sin(q * 2.6) ** 2, 0.20 + 0.42 * q) for q in np.linspace(0, 1, 26)], 0.014, si, "Torso", 4, (0, 1, 0))


def coat(b, main, trim, shirt="#f1eee8", tie="#a3142a", emb=SILVER, bottom=1.45, flare=0.16, buttons=4, kind="cloth", skirt=True, vest=None):
    """Double breasted school coat: velvet lapels, silver bat buttons, thorn vines on chest, cuffs and hem."""
    mt, tr, sh, ti, si = m(kind, main, 0.88), m("cloth", trim, 0.6), m("cloth", shirt, 0.85), m("cloth", tie, 0.6), m("metal", emb, 0.28, 1.0)
    b.box((0, 0, 3.0), (2.05, 1.08, 2.02), mt, "Torso", bevel=0.11, seg=4)
    b.box((0, -0.545, 3.58), (0.70, 0.05, 0.80), m("cloth", vest, 0.6) if vest else sh, "Torso", bevel=0.01)
    if vest:
        b.box((0, -0.555, 3.78), (0.52, 0.05, 0.42), sh, "Torso", bevel=0.01)
    for s in (1, -1):
        b.box((0.36 * s, -0.585, 3.48), (0.34, 0.07, 0.98), tr, "Torso", bevel=0.03, rot=(0, 0.34 * s, 0))
        b.box((0.52 * s, -0.590, 3.70), (0.28, 0.07, 0.18), tr, "Torso", bevel=0.03, rot=(0, -0.45 * s, 0))
        thorn(b, [(0.36 * s + 0.35 * (z - 3.48) * s + 0.14 * s, -0.63, z) for z in np.linspace(3.06, 3.88, 14)], 0.012, si, "Torso", 3)
        for k in range(buttons):
            bat(b, (0.30 * s, -0.59, 2.96 - 0.235 * k), 0.105, si)
        for k in range(3):                                                             # frogging between the buttons
            Z.tube(b, [(0.24 * s, -0.575, 2.84 - 0.235 * k), (0.0, -0.590, 2.87 - 0.235 * k)], 0.012, si, "Torso", seg=5)
        thorn(b, [(0.80 * s + 0.07 * math.sin(q * 9) * s, -0.560, 2.15 + 1.1 * q) for q in np.linspace(0, 1, 22)], 0.014, si, "Torso", 4)
    b.box((0, -0.62, 3.80), (0.24, 0.09, 0.20), ti, "Torso", bevel=0.05)               # ribbon tie with two tails
    for s in (1, -1):
        b.sphere((0.17 * s, -0.63, 3.82), 0.15, ti, "Torso", scale=(1.15, 0.45, 0.8), seg=12)
        b.box((0.09 * s, -0.625, 3.54), (0.14, 0.035, 0.44), ti, "Torso", bevel=0.015, rot=(0, -0.14 * s, 0))
    b.sphere((0, -0.68, 3.80), 0.055, si, "Torso", seg=10)
    b.box((0, 0, 2.06), (2.10, 1.13, 0.20), tr, "Torso", bevel=0.05)
    b.box((0, -0.58, 2.06), (0.30, 0.06, 0.24), si, "Torso", bevel=0.04)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.10), (1.04, 1.05, 1.80), mt, arm, bevel=0.13, seg=4)
        b.box((x, 0, 2.42), (1.12, 1.13, 0.40), tr, arm, bevel=0.06)
        b.box((x, 0, 2.20), (0.99, 0.99, 0.12), sh, arm, bevel=0.03)
        for y in (-1, 1):
            thorn(b, [(x - 0.48 + 0.96 * q, y * 0.575, 2.42 + 0.075 * math.sin(q * 13)) for q in np.linspace(0, 1, 24)], 0.013, si, arm, 4, (0, y, 0))
        for zz in (2.62, 2.22):
            b.box((x, 0, zz), (1.13, 1.14, 0.035), si, arm, bevel=0.01)
        for k in range(2):
            bat(b, (x - 0.02, -0.585, 2.80 + 0.2 * k), 0.085, si, arm)
        b.sphere((x, 0, 4.0), 0.52, tr, arm, scale=(1.02, 1.02, 0.30), seg=20)          # shoulder caps with a row of studs
        for k in range(11):
            a = 2 * PI * k / 11
            b.sphere((x + math.sin(a) * 0.50, -math.cos(a) * 0.50, 3.98), 0.045, si, arm, seg=8)
    if skirt:
        for s, _, leg in SIDES:
            def fn(off, v0=0.0, v1=1.0, s=s):
                def f(u, v):
                    v = v0 + (v1 - v0) * v
                    a = 2 * PI * u
                    q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                    k = 1 + flare * v + 0.035 * v * math.sin(a * 8 + s)
                    return (0.52 * s + math.sin(a) * q * (0.55 + off) * k, -math.cos(a) * q * (0.57 + off) * k, 2.12 + (bottom - 2.12) * v)
                return f
            F.sheet(b, fn(0), 48, 8, mt, leg, th=0.05)
            f = fn(0.035)
            Z.tube(b, [f(u, 0.985) for u in np.linspace(0, 1, 60)], 0.028, si, leg, seg=6)
            thorn(b, [f(u, 0.72 + 0.09 * math.sin(u * 44)) for u in np.linspace(0, 1, 80)], 0.013, si, leg, 5, (0, 0, 1))


def legs(b, main, boot="#17141c", emb=SILVER, sole="#0d0b10", knee=True):
    """Narrow trousers with a silver side seam, tall boots with two buckles."""
    tr, bo, si, so = m("cloth", main, 0.9), m("leather", boot, 0.4), m("metal", emb, 0.28, 1.0), m("rubber", sole, 0.8)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, 0, 1.45), (0.97, 0.98, 1.10), tr, leg, bevel=0.10, seg=4)
        b.box((x + 0.488 * s, 0, 1.45), (0.03, 0.10, 1.0), si, leg, bevel=0.01)
        b.box((x, 0, 0.62), (1.00, 1.02, 0.94), bo, leg, bevel=0.12, seg=4)
        b.box((x, 0, 1.06), (1.07, 1.09, 0.16), bo, leg, bevel=0.05)
        b.box((x, 0, 1.12), (1.09, 1.11, 0.035), si, leg, bevel=0.01)
        b.box((x, -0.16, 0.24), (1.00, 1.30, 0.36), bo, leg, bevel=0.14, seg=4)
        b.box((x, -0.16, 0.06), (1.04, 1.36, 0.12), so, leg, bevel=0.03)
        for z in (0.52, 0.80):
            b.box((x, 0, z), (1.045, 1.065, 0.09), bo, leg, bevel=0.03)
            b.box((x + 0.18 * s, -0.545, z), (0.16, 0.04, 0.15), si, leg, bevel=0.02)


def hands(b, skin):
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.28), (0.90, 0.90, 0.60), skin, arm, bevel=0.12, seg=4)


def glasses(b, col, r=0.17, z=4.70):
    fr, t = m("metal", col, 0.25, 1.0), np.linspace(0, 2 * PI, 30)
    for s in (1, -1):
        Z.tube(b, np.stack([0.175 * s + np.cos(t) * r, np.full(30, -0.715), z + np.sin(t) * r * 0.97], -1), 0.018, fr, "Head", seg=6)
        Z.tube(b, [(0.34 * s, -0.70, z + 0.02), (0.54 * s, -0.52, z + 0.04), (0.69 * s, -0.08, z + 0.04)], 0.018, fr, "Head", seg=6)
    Z.tube(b, [(-0.02, -0.72, z + 0.02), (0.02, -0.72, z + 0.02)], 0.018, fr, "Head", seg=6)


# ---------- the cast ----------
def hero(b, skin, rig=None):
    """The only human: midnight coat, crimson lining, a collar that is a bit too big, a real rose on the lapel, a plaster on one hand."""
    coat(b, "#23284a", "#10122a", tie="#d01c38")
    legs(b, "#1a1d38")
    cape(b, "#1b1f3e", "#c4182e", "#e02840")
    collar(b, "#1b1f3e", "#c4182e", h=0.86, r=0.94, point=0.36)
    rose(b, (0.66, -0.66, 3.52), 0.15, m("cloth", "#e8283e", 0.5), m("cloth", "#3e7a4a", 0.7))
    hands(b, skin)
    pl = m("cloth", "#e8b088", 0.9)
    b.box((-1.5, -0.455, 2.26), (0.40, 0.03, 0.13), pl, "RightArm", bevel=0.02, rot=(0, 0.4, 0))


def friend(b, skin, rig=None):
    """The best friend: plum coat with teal lining, round belly, a lunch satchel."""
    coat(b, "#3c2350", "#1e1030", tie="#28a898")
    b.sphere((0, -0.24, 2.66), 0.90, m("cloth", "#3c2350", 0.88), "Torso", scale=(1.02, 0.60, 0.72), seg=24)
    for s in (1, -1):
        for k in range(2):
            bat(b, (0.30 * s, -0.80, 2.80 - 0.24 * k), 0.11, m("metal", SILVER, 0.28, 1.0))
    legs(b, "#2c1a3e")
    cape(b, "#2e1a40", "#1e8a80", "#50d0c0")
    collar(b, "#2e1a40", "#1e8a80", h=0.66)
    le, si = m("leather", "#7a4a2c", 0.6), m("metal", SILVER, 0.28, 1.0)
    Z.tube(b, [(-0.9, 0.3, 4.02), (-0.72, -0.62, 3.9), (0.1, -0.84, 3.0), (0.95, -0.66, 2.3)], 0.06, le, "Torso", seg=7, flat=0.5)
    b.box((1.12, -0.30, 1.95), (0.24, 0.84, 0.62), le, "Torso", bevel=0.07)
    b.box((1.26, -0.30, 2.06), (0.05, 0.80, 0.40), le, "Torso", bevel=0.03)
    b.box((1.29, -0.30, 1.90), (0.05, 0.14, 0.14), si, "Torso", bevel=0.02)
    hands(b, skin)


def girl(b, skin, rig=None):
    """The smallest girl: a rose red coat with white ruffles, two bat hair clips, a cape that nearly reaches the floor."""
    coat(b, "#8a1a34", "#4a0c1e", tie="#fff4ee", bottom=1.10, flare=0.40)
    legs(b, "#f0e6e2", boot="#4a0c1e")
    cape(b, "#5a1024", "#ffc8cc", "#ffd8dc", z1=0.55)
    collar(b, "#5a1024", "#ffc8cc", h=0.70)
    wh, si = m("cloth", "#fff4ee", 0.85), m("metal", SILVER, 0.28, 1.0)
    for s, _, leg in SIDES:
        for j in range(16):
            a = 2 * PI * j / 16
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
            b.sphere((0.52 * s + math.sin(a) * q * 0.78, -math.cos(a) * q * 0.80, 1.06), 0.13, wh, leg, scale=(1, 1, 0.7), seg=8)
        bat(b, (0.52 * s, -0.42, 5.20), 0.17, si, "Head")
    hands(b, skin)


def principal(b, skin, rig=None):
    """The principal: a very long black velvet coat, purple lining, a silver chain of keys, a pointed grey moustache, a tall thin hat."""
    coat(b, "#191722", "#3a1a58", tie="#8a4ad0", bottom=0.62, flare=0.30, vest="#4a2a70")
    legs(b, "#14121c")
    cape(b, "#14121c", "#6a30a8", "#a870e8", z1=0.25, bottom=1.85, flowers=9)
    collar(b, "#14121c", "#6a30a8", h=1.10, r=0.98, point=0.45)
    si, ha, pu = m("metal", SILVER, 0.28, 1.0), m("cloth", "#1a1824", 0.8), m("cloth", "#6a30a8", 0.6)
    for i in range(15):
        a = -PI * 0.5 + PI * i / 14
        b.sphere((math.sin(a) * 0.72, -0.66 - 0.05 * math.cos(a), 3.30 - 0.52 * math.cos(a) ** 1.2), 0.055, si, "Torso", seg=8)
    for k in range(3):                                                                 # three keys
        x = -0.14 + 0.14 * k
        t = np.linspace(0, 2 * PI, 14)
        Z.tube(b, np.stack([x + np.cos(t) * 0.055, np.full(14, -0.74), 2.70 + np.sin(t) * 0.055], -1), 0.016, si, "Torso", seg=5)
        b.box((x, -0.74, 2.52), (0.03, 0.03, 0.26), si, "Torso", bevel=0.008)
        b.box((x + 0.03, -0.74, 2.42), (0.07, 0.03, 0.04), si, "Torso", bevel=0.008)
    b.cyl((0, 0, 5.20), 1.02, 0.09, ha, "Head", seg=48)
    b.cyl((0, 0, 5.86), 0.60, 1.30, ha, "Head", seg=48, radius2=0.72)
    b.cyl((0, 0, 5.38), 0.63, 0.24, pu, "Head", seg=48)
    bat(b, (0, -0.68, 5.40), 0.24, si, "Head")
    hands(b, skin)


def flyer(b, skin, rig=None):
    """The flying teacher: silver blue flying coat, a long white scarf, brass-free silver goggles on the forehead, two spare bat wings on the back."""
    coat(b, "#3a5878", "#1c2c44", tie="#f0f4fa", bottom=1.20, flare=0.26)
    legs(b, "#22344c")
    wh, le, si, gl = m("knit", "#f4f6fa", 1.0), m("leather", "#2a2430", 0.5), m("metal", SILVER, 0.28, 1.0), m("gloss", "#7ac8f0", 0.12)
    collar(b, "#1c2c44", "#a8d0f0", h=0.60)
    for s in (1, -1):                                                                  # wings: three bones and a skin between them
        def w(u, v, s=s):
            tip = 1.0 + 1.55 * u
            return (s * (0.30 + 1.75 * u), 0.72 + 0.22 * math.sin(u * PI) + 0.10 * v, 3.95 + 0.75 * math.sin(u * 2.0) - v * (1.9 - 0.75 * u - 0.32 * abs(math.sin(u * PI * 3))) + 0.0 * tip)
        F.sheet(b, w, 36, 10, m("cloth", "#26324c", 0.8), "Torso", th=0.04)
        for u in (0.02, 0.33, 0.66, 0.99):
            Z.tube(b, [w(u, v) for v in np.linspace(0, 1, 8)], lambda t: 0.055 - 0.035 * t, le, "Torso", seg=7)
        Z.tube(b, [w(u, 0) for u in np.linspace(0, 1, 14)], 0.065, le, "Torso", seg=8)
        b.cyl((0.24 * s, -0.68, 5.02), 0.20, 0.12, si, "Head", rot=(PI / 2 - 0.35, 0, 0), seg=22)
        b.cyl((0.24 * s, -0.74, 5.04), 0.155, 0.06, gl, "Head", rot=(PI / 2 - 0.35, 0, 0), seg=22)
    t = np.linspace(0, 2 * PI, 40)
    Z.tube(b, np.stack([np.sin(t) * 0.71, -np.cos(t) * 0.71, 5.0 + 0.04 * np.cos(t)], -1), 0.05, le, "Head", seg=7)
    for k in range(3):
        Z.tube(b, np.stack([np.sin(t) * (0.60 + 0.03 * k), -np.cos(t) * (0.58 + 0.03 * k), 3.98 + 0.10 * k + 0.03 * np.sin(t * 3 + k)], -1), 0.10, wh, "Torso", seg=8)
    F.sheet(b, lambda u, v: (0.55 + 0.34 * (u - 0.5) + 0.20 * v, -0.68 - 0.06 * math.sin(v * 6), 4.0 - 1.55 * v), 5, 16, wh, "Torso", th=0.06)
    hands(b, skin)


def lunch(b, skin, rig=None):
    """The lunch lady: a wide wine red dress, a white apron with a rose, rolled sleeves, a cook's cap with bat ears, a ladle in the belt."""
    coat(b, "#5c1a30", "#2e0c18", tie="#fff4ee", bottom=0.70, flare=0.40, buttons=0)
    b.sphere((0, -0.24, 2.72), 0.96, m("cloth", "#5c1a30", 0.88), "Torso", scale=(1.04, 0.62, 0.86), seg=26)
    legs(b, "#2e0c18")
    ap, si, rs = m("canvas", "#fbf6ec", 0.95), m("metal", SILVER, 0.28, 1.0), m("cloth", "#c4182e", 0.55)
    b.box((0, -0.86, 2.86), (1.20, 0.06, 1.30), ap, "Torso", bevel=0.03)
    for s, _, leg in SIDES:
        b.box((0.32 * s, -0.86, 1.50), (0.66, 0.05, 1.20), ap, leg, bevel=0.02)
        for k in range(5):
            b.sphere((0.08 * s + 0.13 * k * s, -0.88, 0.90), 0.075, ap, leg, seg=8)
        b.box((0.50 * s, -0.72, 3.70), (0.16, 0.10, 0.60), ap, "Torso", bevel=0.02, rot=(0.3, 0, 0))
    rose(b, (0, -0.91, 2.98), 0.26, rs, m("cloth", "#3e7a4a", 0.7))
    Z.tube(b, [(0.86, -0.62, 1.7), (0.88, -0.66, 2.6)], 0.045, si, "Torso", seg=8)
    b.sphere((0.86, -0.64, 1.58), 0.19, si, "Torso", scale=(1, 1, 0.75), seg=16)
    b.cyl((0, 0, 5.24), 0.66, 0.30, ap, "Head", seg=40)
    b.sphere((0, 0.02, 5.52), 0.78, ap, "Head", scale=(1, 1, 0.55), seg=26)
    for s in (1, -1):
        b.cyl((0.42 * s, 0, 5.98), 0.20, 0.42, ap, "Head", rot=(0, 0.28 * s, 0), radius2=0.02, seg=12)
    hands(b, skin)


def janitor(b, skin, rig=None):
    """The janitor: grey green overalls over a dark shirt, a bucket of tools on the belt, long pale face, a flat cap, a key ring. Something about the hands is old."""
    ov, sh, le, si, dk = m("canvas", "#4e5a52", 0.95), m("knit", "#28262e", 1.0), m("leather", "#4a3426", 0.6), m("metal", "#a8adb8", 0.35, 1.0), m("canvas", "#39433d", 0.95)
    b.box((0, 0, 3.0), (2.04, 1.06, 2.0), sh, "Torso", bevel=0.12, seg=4)
    b.box((0, -0.57, 2.86), (1.30, 0.07, 1.30), ov, "Torso", bevel=0.04)
    b.box((0, -0.625, 3.06), (0.62, 0.05, 0.46), dk, "Torso", bevel=0.03)
    b.box((0, 0, 2.20), (2.12, 1.14, 0.50), ov, "Torso", bevel=0.06)
    b.box((0, 0, 2.10), (2.17, 1.19, 0.16), le, "Torso", bevel=0.04)
    for s, arm, leg in SIDES:
        x = 0.5 * s
        Z.tube(b, [(0.52 * s, -0.60, 3.44), (0.58 * s, -0.52, 3.98), (0.50 * s, 0.10, 4.10), (0.30 * s, 0.58, 3.5), (0.2 * s, 0.60, 2.4)], 0.085, ov, "Torso", seg=8, flat=0.5)
        b.cyl((0.52 * s, -0.64, 3.40), 0.075, 0.05, si, "Torso", rot=X90, seg=14)
        b.box((1.5 * s, 0, 3.10), (1.03, 1.04, 1.78), sh, arm, bevel=0.13, seg=4)
        b.box((1.5 * s, 0, 2.52), (1.09, 1.10, 0.28), sh, arm, bevel=0.10, seg=4)
        b.box((x, 0, 1.22), (0.99, 1.00, 1.56), ov, leg, bevel=0.10, seg=4)
        b.box((x, -0.52, 0.98), (0.56, 0.06, 0.52), dk, leg, bevel=0.03)
        for q in (-1, 1):
            C.stitches(b, (x + 0.24 * q, -0.555, 0.76), (x + 0.24 * q, -0.555, 1.20), m("canvas", "#c8c8b0", 1.0), leg, 5)
        b.box((x, -0.10, 0.28), (1.02, 1.24, 0.54), m("rubber", "#2a2c2e", 0.6), leg, bevel=0.14, seg=4)
    t = np.linspace(0, 2 * PI, 24)
    Z.tube(b, np.stack([0.95 + np.cos(t) * 0.17, np.full(24, -0.68), 1.86 + np.sin(t) * 0.17], -1), 0.022, si, "Torso", seg=6)
    for k in range(5):
        a = PI * (1.1 + 0.2 * k)
        b.box((0.95 + math.cos(a) * 0.27, -0.69, 1.86 + math.sin(a) * 0.30), (0.04, 0.03, 0.26), si, "Torso", bevel=0.01, rot=(0, -a - PI / 2, 0))
    rg = m("cloth", "#a8443c", 0.9)
    F.sheet(b, lambda u, v: (-0.95 + 0.30 * (u - 0.5), -0.66 - 0.05 * math.sin(u * 9), 2.12 - 0.7 * v - 0.1 * u), 8, 6, rg, "Torso", th=0.05)
    cp = m("canvas", "#39433d", 0.95)
    b.sphere((0, 0.06, 5.08), 0.80, cp, "Head", scale=(1.0, 1.06, 0.42), seg=28)
    b.box((0, -0.62, 4.99), (0.92, 0.52, 0.07), cp, "Head", bevel=0.03, rot=(0.16, 0, 0))
    b.sphere((0, 0.06, 5.42), 0.07, cp, "Head", seg=8)
    hands(b, skin)


def king(b, skin, rig=None):
    """The first vampire: armour of hundreds of small black and red plates, white hair to the floor, long silver claws, a crown of iron thorns
    with black roses, a cape whose edge is smoke (the film page animates material cloth_smoke)."""
    bk, rd, si, ho = m("metal", "#1c1a22", 0.32, 1.0), m("metal", "#8c0f20", 0.34, 1.0), m("metal", "#aab0c0", 0.25, 1.0), m("gloss", "#e8e0d2", 0.3)
    dk, lace = m("cloth", "#121016", 0.9), m("cloth", "#c4182e", 0.6)
    b.box((0, 0, 3.0), (2.0, 1.04, 2.0), dk, "Torso", bevel=0.10, seg=4)
    row = 0
    for z in np.arange(3.86, 2.06, -0.17):                                              # small plates, black and red in turn
        for y in (-1, 1):
            n = 9
            for i in range(n):
                x = -0.92 + 1.84 * (i + 0.5 * (row % 2)) / (n - 0.5)
                b.box((x, y * (0.57 + 0.10 * math.cos(x * 1.4) * (0.5 + 0.5 * math.sin((z - 2) * 1.6))), z), (0.20, 0.05, 0.22), rd if (row % 3 == 1) else bk, "Torso", bevel=0.02, rot=(0.16 * y, 0, 0))
        for s in (1, -1):
            for i in range(4):
                b.box((1.04 * s, -0.42 + 0.26 * i, z), (0.05, 0.22, 0.22), rd if (row % 3 == 1) else bk, "Torso", bevel=0.02)
        row += 1
    for s in (1, -1):
        thorn(b, [(0.12 * s + 0.62 * q * s, -0.74 + 0.06 * q, 2.55 + 1.35 * q + 0.08 * math.sin(q * 14)) for q in np.linspace(0, 1, 26)], 0.026, si, "Torso", 3)
    rose(b, (0, -0.76, 3.30), 0.27, m("gloss", "#c01024", 0.25), bk)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.05), (0.96, 0.98, 1.90), dk, arm, bevel=0.12, seg=4)
        for j in range(6):                                                              # shoulder shells
            r = 0.62 + 0.055 * j
            for i in range(9):
                a = -PI * 0.5 + PI * (i + 0.5) / 9
                for yy in (1,):
                    b.box((x + s * (0.02 + math.cos(a) * (r - 0.02)), math.sin(a) * (r + 0.06), 4.06 - 0.17 * j), (0.07, 0.24, 0.23), rd if j % 3 == 1 else bk, arm, bevel=0.02, rot=(0, -0.35 * s, a * s))
        for k in range(3):
            Z.tube(b, [(x + 0.30 * s, -0.25 + 0.25 * k, 4.12), (x + 0.55 * s, -0.25 + 0.25 * k, 4.42), (x + 0.62 * s, -0.25 + 0.25 * k, 4.86 - 0.12 * abs(k - 1))], lambda t: 0.10 * (1 - 0.92 * t), si, arm, seg=8)
        for j in range(6):
            for i in range(4):
                for y in (-1, 1):
                    b.box((x - 0.33 + 0.22 * i, y * 0.52, 3.00 - 0.16 * j), (0.20, 0.05, 0.20), rd if j % 3 == 1 else bk, arm, bevel=0.018)
                b.box((x + 0.515 * s, -0.33 + 0.22 * i, 3.00 - 0.16 * j), (0.05, 0.20, 0.20), rd if j % 3 == 1 else bk, arm, bevel=0.018)
        b.box((x, 0, 2.06), (0.84, 0.70, 0.30), skin, arm, bevel=0.10, seg=4)
        for i in range(4):                                                             # long fingers that end in claws
            fx = x - 0.32 + 0.21 * i
            Z.tube(b, [(fx, -0.10, 1.96), (fx * 1.0 + 0.03 * (i - 1.5), -0.24, 1.62), (fx + 0.05 * (i - 1.5), -0.22, 1.30)], lambda t: 0.105 - 0.03 * t, skin, arm, seg=9)
            Z.tube(b, [(fx + 0.05 * (i - 1.5), -0.22, 1.36), (fx + 0.07 * (i - 1.5), -0.18, 1.08), (fx + 0.06 * (i - 1.5), -0.02, 0.80)], lambda t: 0.095 * (1 - 0.95 * t), bk, arm, seg=9)
            b.cyl((fx + 0.05 * (i - 1.5), -0.22, 1.40), 0.115, 0.07, si, arm, seg=12)
        Z.tube(b, [(x - 0.40 * s, -0.12, 2.06), (x - 0.58 * s, -0.32, 1.84), (x - 0.56 * s, -0.42, 1.62)], lambda t: 0.115 - 0.03 * t, skin, arm, seg=9)
        Z.tube(b, [(x - 0.56 * s, -0.42, 1.66), (x - 0.52 * s, -0.46, 1.44), (x - 0.44 * s, -0.40, 1.26)], lambda t: 0.095 * (1 - 0.95 * t), bk, arm, seg=9)
        lx = 0.5 * s
        b.box((lx, 0, 1.0), (0.96, 0.98, 1.96), dk, leg, bevel=0.10, seg=4)
        for j in range(8):                                                              # long skirt of plates
            z, k = 2.02 - 0.185 * j, 1 + 0.045 * j
            for i in range(5):
                for y in (-1, 1):
                    b.box((lx + (-0.42 + 0.21 * i) * k, y * 0.60 * k, z), (0.205 * k, 0.05, 0.23), rd if j % 3 == 1 else bk, leg, bevel=0.018, rot=(0.14 * y, 0, 0))
                b.box((lx + 0.56 * s * k, (-0.42 + 0.21 * i) * k, z), (0.05, 0.205 * k, 0.23), rd if j % 3 == 1 else bk, leg, bevel=0.018)
        for y in (-1, 1):
            for i in range(5):
                Z.tube(b, [(lx + (-0.42 + 0.21 * i), y * 0.645, 1.98), (lx + (-0.42 + 0.21 * i) * 1.3, y * 0.83, 0.66)], 0.016, lace, leg, seg=5)
        b.box((lx, -0.14, 0.22), (1.0, 1.30, 0.42), bk, leg, bevel=0.14, seg=4)
        for q in (-0.28, 0, 0.28):
            Z.tube(b, [(lx + q, -0.70, 0.24), (lx + q, -0.96, 0.26), (lx + q, -1.18, 0.06)], lambda t: 0.10 * (1 - 0.9 * t), si, leg, seg=8)
    # the collar: tall, ribbed like a bat's wing, seven thorn points
    cl, ru = m("cloth", "#141118", 0.8), m("cloth", "#a00f22", 0.5)

    def col(off, v0=0.0, v1=1.0):
        def f(u, v):
            v = v0 + (v1 - v0) * v
            a = PI * (0.27 + 1.46 * u)
            sc = abs(math.sin(u * PI * 7)) ** 0.7
            k = 0.98 + 0.62 * v ** 1.2 + off
            return (math.sin(a) * k, -math.cos(a) * k * 0.80 + 0.10, 3.86 + (1.62 - 0.42 * sc * v ** 3) * v * (0.72 + 0.28 * math.cos(a + PI)))
        return f
    F.sheet(b, col(0), 70, 10, cl, "Torso", th=0.06)
    F.sheet(b, col(-0.07), 70, 10, ru, "Torso", th=0.03)
    for k in range(8):
        u = k / 7
        f = col(0.02)
        Z.tube(b, [f(min(1, max(0, u)), v) for v in np.linspace(0, 1, 9)] + [tuple(np.array(f(u, 1.0)) * (1.05, 1.05, 1.0) + (0, 0, 0.24))], lambda t: 0.055 * (1 - 0.85 * t), si, "Torso", seg=7)
    # the cape (its lower edge is dissolved into smoke by the film page)
    sm = m("cloth", "#0c0a10", 1.0)
    sm.name = "smoke_cape"

    def cp(u, v):
        a = u * 2 - 1
        e = v ** 0.7
        return (a * (1.25 + 1.55 * e), 0.62 + 0.30 * min(1, v * 6) + 1.05 * v ** 1.5 + 0.20 * e * math.sin(a * 12) - 0.9 * e * abs(a) ** 2.4, 4.10 - 4.05 * v)
    F.sheet(b, cp, 70, 34, sm, "Torso", th=0.05)
    # white hair to the floor: many long strands on the back, two in front
    hm = L.mat("hair_main", "#eef0f6", 0.36)
    for i in range(17):
        a = -1.0 + 2.0 * i / 16

        def strand(u, v, a=a, i=i):
            ph = i * 1.7
            w = (0.34 * (1 - v) ** 0.35 + 0.02) * (u - 0.5)
            x = a * (0.62 + 0.62 * v ** 0.7) + w + 0.07 * v * math.sin(v * 7 + ph)
            y = 0.52 * math.sqrt(max(0.05, 1 - a * a * 0.8)) + 0.62 * min(1, v * 2.4) + 1.25 * v ** 1.7 + 0.05 * math.sin(v * 9 + ph) - 0.10 * abs(u - 0.5) * 2 + 0.10 * (i % 2)
            return (x, y, 5.12 - (5.02 - 0.5 * (i % 3) * 0.4) * v)
        F.sheet(b, strand, 4, 26, hm, "Head", th=0.09)
    for s in (1, -1):
        for j in range(3):
            def lock(u, v, s=s, j=j):
                return (s * (0.60 + 0.10 * j + 0.20 * v) + (0.24 * (1 - v) ** 0.4 + 0.01) * (u - 0.5), -0.36 + 0.20 * j - 0.62 * min(1, v * 3) * (1 - 0.3 * j) + 0.05 * math.sin(v * 8 + j), 5.02 - (2.9 - 0.5 * j) * v)
            F.sheet(b, lock, 4, 22, hm, "Head", th=0.08)
    # crown of iron thorns with black roses
    t = np.linspace(0, 2 * PI, 90)
    for ph in (0, 2.1, 4.2):
        Z.tube(b, np.stack([np.sin(t) * (0.78 + 0.05 * np.cos(t * 9 + ph)), -np.cos(t) * (0.78 + 0.05 * np.cos(t * 9 + ph)) + 0.02, 5.10 + 0.07 * np.sin(t * 9 + ph)], -1), 0.040, bk, "Head", seg=7)
    for k in range(11):
        a = 2 * PI * k / 11
        hh = 0.92 if k == 0 else 0.62 if k in (1, 10, 2, 9) else 0.42
        Z.tube(b, [(math.sin(a) * 0.80, -math.cos(a) * 0.80, 5.12), (math.sin(a) * 0.92, -math.cos(a) * 0.92, 5.12 + hh * 0.5), (math.sin(a) * 0.90, -math.cos(a) * 0.90, 5.14 + hh)], lambda q: 0.075 * (1 - 0.95 * q), si, "Head", seg=8)
    for a in (-0.62, 0.62, 2.0, -2.0):
        rose(b, (math.sin(a) * 0.86, -math.cos(a) * 0.86, 5.14), 0.17, m("gloss", "#5a0a18", 0.3), None, "Head")
    for s in (1, -1):                                                                  # long pointed ears
        Z.tube(b, [(0.62 * s, 0.02, 4.62), (0.84 * s, 0.08, 4.80), (1.12 * s, 0.22, 5.10)], lambda q: 0.15 * (1 - 0.9 * q), skin, "Head", seg=10, flat=0.5)


def tan(b, skin, rig=None):
    """Last year's human: a loud flower shirt, shorts, flip flops, sunglasses pushed up, a necklace of shells."""
    sh, wh, sd, bl = m("cloth", "#ff7a4a", 0.85), m("cloth", "#fff4d8", 0.8), m("cloth", "#2aa8b8", 0.85), m("gloss", "#17151c", 0.15)
    b.box((0, 0, 3.0), (2.10, 1.10, 1.98), sh, "Torso", bevel=0.10, seg=4)
    b.box((0, -0.555, 3.30), (0.62, 0.04, 1.30), skin, "Torso", bevel=0.02)
    for s, arm, leg in SIDES:
        b.box((0.42 * s, -0.59, 3.62), (0.30, 0.07, 0.72), sh, "Torso", bevel=0.03, rot=(0, 0.36 * s, 0))
        b.box((1.5 * s, 0, 3.50), (1.10, 1.10, 1.06), sh, arm, bevel=0.12, seg=4)
        b.box((1.5 * s, 0, 2.70), (0.92, 0.92, 1.40), skin, arm, bevel=0.12, seg=4)
        b.box((0.5 * s, 0, 1.62), (1.04, 1.06, 0.92), sd, leg, bevel=0.08, seg=4)
        b.box((0.5 * s, 0, 1.18), (1.08, 1.10, 0.10), wh, leg, bevel=0.03)
        b.box((0.5 * s, 0, 0.72), (0.90, 0.90, 1.10), skin, leg, bevel=0.12, seg=4)
        b.box((0.5 * s, -0.14, 0.26), (0.88, 1.18, 0.28), skin, leg, bevel=0.10, seg=4)
        b.box((0.5 * s, -0.14, 0.06), (1.0, 1.34, 0.12), m("rubber", "#ffd23a", 0.7), leg, bevel=0.04)
        for q in (1, -1):
            Z.tube(b, [(0.5 * s, -0.62, 0.40), (0.5 * s + 0.40 * q, -0.10, 0.36)], 0.045, bl, leg, seg=7)
        for (px, pz) in ((0.72, 3.0), (0.60, 2.35), (0.86, 3.62)):
            Z.blossom(b, (px * s, -0.60, pz), 0.17, wh, m("cloth", "#ffc83a", 0.7), "Torso")
        for (dx, dz) in ((0.1, 3.72), (-0.2, 3.25)):
            Z.blossom(b, (1.5 * s + dx, -0.60, dz), 0.15, wh, m("cloth", "#ffc83a", 0.7), arm)
        b.sphere((0.25 * s, -0.68, 5.00), 0.21, bl, "Head", scale=(1.1, 0.4, 0.8), rot=(-0.4, 0, 0), seg=16)
    b.box((0, -0.72, 5.02), (0.20, 0.04, 0.05), bl, "Head", bevel=0.01)
    for i in range(17):
        a = -PI * 0.5 + PI * i / 16
        b.sphere((math.sin(a) * 0.60, -0.62, 3.98 - 0.50 * math.cos(a) ** 1.2), 0.07, wh if i % 2 else m("gloss", "#ffb0a0", 0.3), "Torso", scale=(1, 0.6, 1.2), seg=8)
    hands(b, skin)


def folka(b, skin, rig=None):
    """A student: slate coat, blue lining."""
    coat(b, "#2c3040", "#161824", tie="#4a7ad8", buttons=3)
    legs(b, "#1e2130")
    cape(b, "#222636", "#3458b0", "#7aa0f0", flowers=5)
    collar(b, "#222636", "#3458b0", h=0.74)
    hands(b, skin)


def folkb(b, skin, rig=None):
    """A student: wine coat, pleated skirt."""
    coat(b, "#4a2038", "#240e1c", tie="#e8a0b8", bottom=1.05, flare=0.36, buttons=3)
    legs(b, "#1c1420")
    cape(b, "#381628", "#c86a90", "#ffb0c8", flowers=5)
    collar(b, "#381628", "#c86a90", h=0.70)
    hands(b, skin)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_batwing", "#3a2218", "#e02840", "#f4c4a0"), "friend": (friend, "anime_comet", "#d88a3a", None, "#c88a60"), "girl": (girl, "anime_twintails", "#f0d8a0", None, "#fad2b8"),
    "principal": (principal, None, "#b8b8c4", None, "#e6d2c8"), "flyer": (flyer, "anime_wolf", "#c8d4e4", None, "#ecc8ac"), "lunch": (lunch, "anime_buns", "#a8442c", None, "#f0c0a0"),
    "janitor": (janitor, None, "#8a8a92", None, "#cfd0cc"), "king": (king, None, None, None, "#cfd2de"), "tan": (tan, "anime_hero", "#ffe08a", None, "#a85a28"),
    "folka": (folka, "anime_shadow", "#4a4658", None, "#eab894"), "folkb": (folkb, "anime_bob", "#6a3a4c", None, "#f2c8a8"),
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
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c4182e", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        elif col:                                                                   # short hair under a hat
            hm = L.mat("hair_main", col, 0.42)
            for s in (1, -1):
                b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), hm, "Head", bevel=0.045)
            for k in range(9):
                a = PI + (k - 4) * 0.27
                b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.72 - 0.05 * (k % 2)), 0.17, hm, "Head", scale=(1, 0.7, 1.7), seg=10)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"vs_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
