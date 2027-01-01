"""The cast of "In This Town, Nobody Is Ever SAD": a lake town that dresses in sherbet colours and smile badges, and one boy who does not.

Run: .venv/bin/python blender/build_lake_cast.py [names]  -> assets/ns_<hero|grandpa|grandma|mayor|police|folka|folkb|olly>.glb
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
from build_snake_cast import tunic  # noqa: E402

PI = math.pi
X90 = (PI / 2, 0, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
SUN = "#ffcf3a"


# ---------- hair for this film ----------
def anime_ripple(h):
    """The boy: soft waves that all fall to one side like water, one wet strand between the eyes, a light blue strand."""
    line = H.hairline(0.40, 0.00, -0.46)
    h.cap(line, off=0.07)
    H.sides(h, 0.12, line, w=0.36, sw=0.30)
    for az, s0, up, ln, w in ((-1.9, 0.40, 0.30, 0.66, 0.50), (-1.2, 0.36, 0.62, 0.62, 0.52), (-0.6, 0.26, 0.86, 0.56, 0.50), (0.1, 0.20, 0.92, 0.60, 0.50), (0.8, 0.30, 0.70, 0.66, 0.52), (1.5, 0.38, 0.42, 0.72, 0.54), (2.3, 0.44, 0.10, 0.72, 0.54), (3.1, 0.44, 0.16, 0.74, 0.56), (-2.6, 0.44, 0.12, 0.70, 0.54), (2.7, 0.20, 0.72, 0.60, 0.50)):
        h.spike(az, s0, H.rad(az, up) + [0.55, -0.35, 0], ln, w, bend=(0.42, -0.20, -0.42), th=w * 0.50)
    h.streak(lambda: [h.spike(0.5, 0.16, [0.7, 0.3, 0.72], 0.64, 0.32, bend=(0.35, 0.1, -0.55), th=0.2), h.over(0.98, 0.26, H.z_to_s(-0.30), 0.13, 0.08, sw=0.16, lift=0.06, flick=0.12, w=0.25)])
    h.bangs(((-0.2, -0.92, -0.08, 0.30), (0.25, -0.60, 0.12, 0.34), (0.35, -0.28, 0.17, 0.34), (0.1, 0.04, -0.02, 0.20), (0.55, 0.30, 0.18, 0.34), (0.65, 0.66, 0.10, 0.34), (0.6, 0.98, -0.10, 0.30)))


def anime_drip(h):
    """Olly: cried on for a hundred years. Heavy wet strands that hang and drip, a cowlick that still stands up."""
    line = H.hairline(0.36, -0.10, -0.50)
    h.cap(line, off=0.06)
    H.sides(h, 0.30, line, w=0.36, sw=0.05)
    for i in range(11):
        az = 0.7 + (2 * PI - 1.4) * i / 10
        az = az - 2 * PI if az > PI else az
        h.over(az, 0.10, H.z_to_s(-0.34 - h.u(0, 0.24)), 0.14, 0.07, sw=0.06, lift=0.09, w=0.42)
    h.bangs(((-0.10, -0.95, -0.22, 0.34), (-0.05, -0.62, 0.02, 0.36), (0.0, -0.28, 0.14, 0.36), (0.0, 0.08, 0.04, 0.34), (0.05, 0.42, 0.15, 0.36), (0.05, 0.76, -0.06, 0.34), (0.1, 1.02, -0.26, 0.30)))
    H.ahoge(h)


def anime_breaker(h):
    """Grandpa: a white wave that breaks backwards, with sideburns."""
    line = H.hairline(0.46, 0.02, -0.34)
    h.cap(line, off=0.06, shade=0.7)
    H.sides(h, 0.10, line, w=0.34, sw=0.34)
    for az, s0, up, ln, w in ((-0.55, 0.26, 0.95, 0.62, 0.46), (0.0, 0.22, 1.05, 0.66, 0.48), (0.55, 0.26, 0.95, 0.62, 0.46), (-1.2, 0.36, 0.60, 0.66, 0.48), (1.2, 0.36, 0.60, 0.66, 0.48), (-2.0, 0.42, 0.22, 0.70, 0.50), (2.0, 0.42, 0.22, 0.70, 0.50), (3.1, 0.42, 0.20, 0.74, 0.52), (2.6, 0.2, 0.7, 0.62, 0.48), (-2.6, 0.2, 0.7, 0.62, 0.48)):
        h.spike(az, s0, H.rad(az, up) + [0, -0.65, 0], ln, w, bend=(0, -0.50, -0.30), th=w * 0.5)


H.STYLES.update(anime_ripple=anime_ripple, anime_drip=anime_drip, anime_breaker=anime_breaker)


# ---------- gear ----------
def smile(b, p, r, bone="Torso", face="#5a3a10", y=-1):
    """the town's smile badge, everybody has to wear one"""
    dk = m("gloss", face, 0.4)
    b.cyl(p, r, 0.07, m("gloss", SUN, 0.25), bone, rot=X90, seg=30)
    b.cyl((p[0], p[1] - 0.01, p[2]), r * 1.12, 0.045, m("metal", "#e8b040", 0.3, 1.0), bone, rot=X90, seg=30)
    for s in (1, -1):
        b.sphere((p[0] + s * r * 0.34, p[1] - 0.04, p[2] + r * 0.28), r * 0.13, dk, bone, scale=(0.8, 0.4, 1.4), seg=10)
    Z.tube(b, [(p[0] + math.sin(a) * r * 0.62, p[1] - 0.045, p[2] + 0.02 - math.cos(a) * r * 0.58) for a in np.linspace(-1.15, 1.15, 13)], r * 0.075, dk, bone, seg=6)


def wellies(b, main, trim, sole="#f4ead0"):
    for s, _, leg in SIDES:
        x = 0.51 * s
        mt = m("vinyl", main, 0.22)
        b.box((x, 0, 0.70), (0.98, 1.0, 1.10), mt, leg, bevel=0.14, seg=4)
        b.box((x, -0.12, 0.27), (1.0, 1.24, 0.42), mt, leg, bevel=0.15, seg=4)
        b.box((x, -0.10, 0.06), (1.05, 1.30, 0.13), m("gloss", sole, 0.5), leg, bevel=0.04)
        b.box((x, 0, 1.22), (1.06, 1.08, 0.16), m("vinyl", trim, 0.25), leg, bevel=0.05)
        b.box((x, -0.645, 0.27), (0.60, 0.05, 0.10), m("vinyl", trim, 0.25), leg, bevel=0.02)


def shoes(b, main, sole="#4a3020", sock=None):
    for s, _, leg in SIDES:
        x = 0.51 * s
        if sock:
            b.box((x, 0, 0.62), (0.90, 0.92, 0.50), m("knit", sock, 0.95), leg, bevel=0.10)
        b.box((x, -0.09, 0.28), (0.98, 1.20, 0.42), m("leather", main, 0.4), leg, bevel=0.15, seg=4)
        b.box((x, -0.08, 0.06), (1.04, 1.28, 0.13), m("leather", sole, 0.7), leg, bevel=0.04)
        for k in range(3):
            b.box((x, -0.44 - 0.09 * k, 0.51 - 0.045 * k), (0.42, 0.035, 0.035), m("cloth", "#fff4dc", 0.8), leg, bevel=0.01)


def cablestitch(b, x, y, z0, z1, mt, bone, r=0.075, w=0.075, n=6):
    t = np.linspace(0, 1, 60)
    for q in (0, PI):
        Z.tube(b, np.stack([x + np.sin(t * n * PI + q) * w, y - 0.02 * np.cos(t * n * PI + q), z0 + (z1 - z0) * t], -1), r * 0.55, mt, bone, seg=6)


# ---------- the cast ----------
def hero(b, skin, rig=None):
    """The boy who does not smile: Grandpa's old fisherman's sweater (much too big), deep sea blue, cream cables, a tiny cork-stoppered bottle on a cord, coral wellies."""
    sw, dk, cr = m("knit", "#1f4a6e", 0.95), m("knit", "#16344f", 0.95), m("knit", "#ece2cc", 0.95)
    b.box((0, 0, 3.02), (2.12, 1.14, 1.98), sw, "Torso", bevel=0.14, seg=4)
    C.ribs(b, dk, "Torso", 0, 2.10, 2.14, 1.16, 0.26, 26)
    for x in (-0.62, 0.0, 0.62):
        cablestitch(b, x, -0.585, 2.30, 3.50, cr if x == 0 else sw, "Torso", 0.10, 0.10, 7)
    for x in (-0.33, 0.33, -0.86, 0.86):
        Z.tube(b, [(x, -0.585, 2.28), (x, -0.585, 3.50)], 0.035, cr, "Torso", seg=6)
    for y in (-0.60, 0.60):                                                         # knitted waves over the chest
        for k in range(2):
            t = np.linspace(-0.98, 0.98, 60)
            Z.tube(b, np.stack([t, np.full(60, y), 3.62 + 0.13 * k + 0.05 * np.sin(t * 13 + k * PI)], -1), 0.045, cr, "Torso", seg=6)
    n = 30                                                                           # big rolled collar
    for k in range(3):
        t = np.linspace(0, 2 * PI, 44)
        Z.tube(b, np.stack([np.sin(t) * (0.72 - 0.02 * k), -np.cos(t) * (0.62 - 0.02 * k), 3.98 + 0.13 * k - 0.05 * np.cos(t)], -1), 0.12, sw if k % 2 else dk, "Torso", seg=8)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.10), (1.10, 1.10, 1.78), sw, arm, bevel=0.16, seg=4)
        cablestitch(b, x, -0.565, 2.55, 3.70, cr, arm, 0.09, 0.09, 6)
        C.ribs(b, dk, arm, x, 2.30, 1.02, 1.02, 0.34, 12)                            # sleeves too long, rolled up
        b.box((x, 0, 2.46), (1.16, 1.16, 0.22), sw, arm, bevel=0.09)
        b.box((x + 0.02, 0.565, 2.98), (0.52, 0.05, 0.50), m("leather", "#8a5630", 0.6), arm, bevel=0.10)
    le, gold = m("leather", "#6a4024", 0.6), m("metal", "#d8a848", 0.3, 1.0)         # the cork and the little bottle
    Z.tube(b, np.stack([np.sin(np.linspace(-1.7, 1.7, 30)) * 0.52, -0.60 - 0.09 * np.cos(np.linspace(-1.7, 1.7, 30)), 3.42 + 0.60 * (1 - np.cos(np.linspace(-1.7, 1.7, 30)))], -1), 0.022, le, "Torso", seg=6)
    b.cyl((0, -0.73, 3.26), 0.085, 0.20, m("gloss", "#7fd0f0", 0.1), "Torso", seg=16)
    b.sphere((0, -0.73, 3.36), 0.085, m("gloss", "#7fd0f0", 0.1), "Torso", seg=14)
    b.cyl((0, -0.73, 3.45), 0.045, 0.09, m("canvas", "#c89a64", 0.9), "Torso", seg=12)
    b.cyl((0, -0.73, 3.41), 0.055, 0.025, gold, "Torso", seg=12)
    C.trousers(b, "#4a4a58", kind="canvas", z0=1.0, patch="#e0785a")
    for s, _, leg in SIDES:
        C.folds(b, m("canvas", "#4a4a58", 0.9), leg, 0.51 * s, (1.30, 1.42), 0.86)
    wellies(b, "#e8604a", "#ffd0b0")
    C.hands(b, skin)


def grandpa(b, skin, rig=None):
    """Grandpa: gold tweed waistcoat, rolled cream shirt, whale bow tie, watch chain, round felt hat with a blue band."""
    sh, vs, gold = m("canvas", "#f4e8cc", 0.9), m("knit", "#c88a34", 0.95), m("metal", "#f0bc48", 0.25, 1.0)
    tunic(b, "#f4e8cc", sleeve=2.8, cuff="#f4e8cc")
    lp = m("cloth", "#8a5a24", 0.85)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.55), (0.98, 0.98, 0.85), skin, arm, bevel=0.12)
        b.box((0.60 * s, 0, 2.98), (0.88, 1.16, 1.90), vs, "Torso", bevel=0.10, seg=4)
        for i in range(4):                                                           # tweed checks
            b.box((0.60 * s, -0.585, 2.24 + 0.40 * i), (0.86, 0.02, 0.035), lp, "Torso", bevel=0.005)
            b.box(((0.28 + 0.21 * i) * s, -0.585, 2.95), (0.03, 0.02, 1.76), lp, "Torso", bevel=0.005)
        b.box((0.36 * s, -0.60, 3.60), (0.20, 0.06, 0.72), lp, "Torso", bevel=0.03, rot=(0, 0.42 * s, 0))
        b.box((0.66 * s, -0.60, 2.52), (0.44, 0.06, 0.10), lp, "Torso", bevel=0.02)
        b.box((0.60 * s, 0, 3.10), (0.14, 1.22, 2.0), m("leather", "#5a321c", 0.6), "Torso", bevel=0.03) if False else None
    for k in range(4):
        b.sphere((0.17, -0.62, 2.28 + 0.32 * k), 0.055, gold, "Torso", scale=(1, 0.5, 1), seg=12)
    bl = m("cloth", "#3a8ae0", 0.7)                                                  # bow tie made of two whale tails
    b.sphere((0, -0.66, 3.90), 0.10, bl, "Torso", seg=14)
    for s in (1, -1):
        for q in (0.30, -0.30):
            b.sphere((0.24 * s, -0.66, 3.90 + 0.10 * np.sign(q)), 0.18, bl, "Torso", scale=(1.15, 0.35, 0.60), rot=(0, -q * 1.6 * s, 0), seg=14)
    t = np.linspace(0, 1, 26)
    Z.tube(b, np.stack([0.17 + 0.50 * t, np.full(26, -0.64), 2.60 - 0.26 * np.sin(PI * t)], -1), 0.024, gold, "Torso", seg=6)
    b.cyl((0.70, -0.64, 2.46), 0.13, 0.06, gold, "Torso", rot=X90, seg=20)
    C.trousers(b, "#6a5a48", kind="canvas", z0=0.46, cuff="#7a6a56")
    shoes(b, "#7a4424")
    ft, bd = m("canvas", "#7a5a3c", 0.95), m("cloth", "#3a8ae0", 0.8)                # the hat everybody remembers him by
    b.cyl((0, 0, 5.24), 1.08, 0.08, ft, "Head", seg=44)
    Z.tube(b, [(math.sin(a) * 1.08, -math.cos(a) * 1.08, 5.28 + 0.05 * math.sin(a) ** 2) for a in np.linspace(0, 2 * PI, 50)], 0.06, ft, "Head", seg=8)
    b.sphere((0, 0, 5.34), 0.80, ft, "Head", scale=(1, 1, 0.92), cut_below=-0.05, seg=36)
    b.cyl((0, 0, 5.37), 0.815, 0.18, bd, "Head", seg=40)
    b.sphere((0.42, -0.70, 5.45), 0.15, m("cloth", "#fff4dc", 0.8), "Head", scale=(0.5, 0.3, 1.5), rot=(0.3, 0.5, 0), seg=12)
    C.hands(b, skin)


def grandma(b, skin, rig=None):
    """Grandma: lilac dress full of daisies, lemon crochet shawl, pearl beads, pink glasses, a smile badge she was given."""
    tunic(b, "#b89ae0", cuff="#fff0d8")
    F.skirt(b, "#fff0d8", 2.08, 0.62, x=0.53, y=0.54, flare=0.14, kind="canvas")
    F.skirt(b, "#b89ae0", 2.10, 0.82, x=0.58, y=0.59, flare=0.24, kind="cloth")
    wh, yl = m("cloth", "#fff8e8", 0.85), m("cloth", "#ffc83a", 0.85)
    for s, arm, leg in SIDES:
        for k in range(4):
            Z.blossom(b, (0.52 * s - 0.33 + 0.22 * k, -0.735 - 0.02 * (k % 2), 1.10 + 0.42 * (k % 2)), 0.11, wh, yl, leg, a0=k)
        for k in range(3):
            Z.blossom(b, (1.5 * s - 0.3 + 0.3 * k, -0.60, 2.75 + 0.35 * (k % 2)), 0.11, wh, yl, arm, a0=k)
        shawl = m("knit", "#ffe07a", 0.95)
    for k in range(3):
        Z.blossom(b, (-0.36 + 0.36 * k, -0.56, 2.45 + 0.24 * (k % 2)), 0.12, wh, yl, "Torso", a0=k)
    F.mantle(b, "#ffe07a", x=1.16, y=0.74, drop=0.95, kind="knit")
    for i in range(26):                                                              # fringe
        a = 2 * PI * i / 26
        q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
        Z.tube(b, [(math.sin(a) * q * 1.16, -math.cos(a) * q * 0.75, 3.14), (math.sin(a) * q * 1.19, -math.cos(a) * q * 0.78, 2.98)], 0.035, shawl, "Torso", seg=6)
    for i in range(15):
        a = (i - 7) * 0.16
        b.sphere((math.sin(a) * 0.62, -0.62 - 0.10 * math.cos(a), 3.96 - 0.16 * math.cos(a * 1.2)), 0.07, m("gloss", "#fff6ee", 0.15), "Torso", seg=12)
    smile(b, (0.52, -0.80, 3.55), 0.19)
    F.belt(b, m("cloth", "#8a68c0", 0.85), m("metal", "#f0c050", 0.3, 1.0), z=2.10, h=0.18, pouches=False)
    fr = m("gloss", "#ff7aa8", 0.2)                                                  # glasses
    t = np.linspace(0, 2 * PI, 28)
    for s in (1, -1):
        Z.tube(b, np.stack([0.17 * s * 0.80 + np.cos(t) * 0.155, np.full(28, -0.72), 4.70 + np.sin(t) * 0.15], -1), 0.022, fr, "Head", seg=6)
        Z.tube(b, [(0.29 * s, -0.72, 4.72), (0.50 * s, -0.56, 4.74), (0.68 * s, -0.10, 4.74)], 0.022, fr, "Head", seg=6)
    shoes(b, "#8a68c0", sock="#fff0d8")
    C.hands(b, skin)


def mayor(b, skin, rig=None):
    """The mayor: candy striped tail coat, lemon waistcoat, a tall hat with a smile on it, a chain of office made of little smiles, white gloves."""
    pk, wh, gold = m("cloth", "#ff8a9c", 0.8), m("cloth", "#fff4ea", 0.8), m("metal", "#f0b83c", 0.25, 1.0)
    b.box((0, 0, 3.0), (2.06, 1.10, 2.0), pk, "Torso", bevel=0.10, seg=4)
    b.sphere((0, -0.30, 2.66), 0.80, m("cloth", "#ffdc5a", 0.8), "Torso", scale=(1.02, 0.66, 0.92), seg=26)
    b.box((0, -0.54, 3.35), (0.80, 0.06, 1.2), m("cloth", "#ffdc5a", 0.8), "Torso", bevel=0.02)
    for s, arm, leg in SIDES:
        for i in range(3):
            for y in (-1, 1):
                b.box(((0.60 + 0.16 * i) * s, y * 0.556, 3.0), (0.07, 0.02, 1.86), wh, "Torso", bevel=0.005)
        b.box((0.42 * s, -0.60, 3.42), (0.26, 0.08, 1.10), wh, "Torso", bevel=0.04, rot=(0, 0.30 * s, 0))
        x = 1.5 * s
        b.box((x, 0, 3.14), (1.06, 1.06, 1.74), pk, arm, bevel=0.14, seg=4)
        for i in range(4):
            for y in (-1, 1):
                b.box((x - 0.33 + 0.22 * i, y * 0.535, 3.10), (0.07, 0.02, 1.5), wh, arm, bevel=0.005)
        b.box((x, 0, 2.36), (1.13, 1.13, 0.22), m("cloth", "#ffdc5a", 0.8), arm, bevel=0.05)
        b.box((x, 0, 2.13), (0.92, 0.92, 0.32), m("cloth", "#ffffff", 0.7), arm, bevel=0.10)

        def tail(u, v, s=s):
            return (s * (0.10 + 0.86 * u - 0.30 * u * v), 0.60 + 0.12 * v, 2.14 - 1.45 * v * (0.72 + 0.28 * u))
        F.sheet(b, tail, 8, 10, pk, leg, th=0.06)
    for k in range(4):
        b.sphere((0, -0.86 + 0.06 * abs(k - 1), 2.24 + 0.26 * k), 0.06, gold, "Torso", seg=12)
    for i in range(9):                                                               # chain of office
        a = (i - 4) * 0.30
        p = (math.sin(a) * 0.86, -0.66 - 0.16 * math.cos(a), 3.96 - 0.62 * math.cos(a * 1.1))
        (smile(b, p, 0.24 if i == 4 else 0.12) if i % 2 == 0 else b.sphere(p, 0.07, gold, "Torso", seg=10))
    for s in (1, -1):                                                                # big bow
        b.sphere((0.24 * s, -0.68, 3.98), 0.22, m("cloth", "#58c8c0", 0.7), "Torso", scale=(1.1, 0.4, 0.7), seg=14)
    b.sphere((0, -0.72, 3.98), 0.10, m("cloth", "#58c8c0", 0.7), "Torso", seg=12)
    C.trousers(b, "#fff4ea", kind="cloth", z0=0.46)
    for s, _, leg in SIDES:
        b.box((0.51 * s + 0.50 * s, 0, 1.25), (0.04, 0.16, 1.5), pk, leg, bevel=0.01)
    shoes(b, "#ff8a9c", sole="#fff4ea")
    b.cyl((0, 0, 5.22), 1.10, 0.09, pk, "Head", seg=44)                              # tall hat
    for i in range(7):
        b.cyl((0, 0, 5.35 + 0.19 * i), 0.74 + 0.012 * i, 0.195, pk if i % 2 else wh, "Head", seg=40)
    b.cyl((0, 0, 5.36), 0.78, 0.22, m("cloth", "#58c8c0", 0.7), "Head", seg=40)
    smile(b, (0, -0.80, 5.80), 0.34, "Head")


def police(b, skin, rig=None):
    """A Smile Police officer: lemon yellow uniform with white cross belt, epaulettes, a giant smile badge, whistle, a peaked cap with a smile."""
    ye, wh, bl, gold = m("cloth", "#ffc930", 0.8), m("leather", "#fffaf0", 0.45), m("cloth", "#3a7ad0", 0.8), m("metal", "#f4e2b0", 0.25, 1.0)
    b.box((0, 0, 3.0), (2.05, 1.08, 2.0), ye, "Torso", bevel=0.10, seg=4)
    b.box((0, -0.02, 3.1), (0.24, 1.18, 2.55), wh, "Torso", bevel=0.03, rot=(0, 0.68, 0))
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.05, 1.05, 1.76), ye, arm, bevel=0.13, seg=4)
        b.box((x, 0, 2.36), (1.12, 1.12, 0.26), bl, arm, bevel=0.05)
        b.box((x, 0, 2.10), (0.92, 0.92, 0.30), wh, arm, bevel=0.10)
        b.box((x, 0, 4.02), (0.92, 0.98, 0.10), bl, arm, bevel=0.04)
        for i in range(9):
            b.cyl((x + 0.50 * s, -0.40 + 0.10 * i, 3.88), 0.035, 0.26, gold, arm, seg=8)
        smile(b, (x, -0.555, 3.40), 0.20, arm)
        b.box((0.34 * s, -0.56, 3.93), (0.44, 0.10, 0.20), bl, "Torso", bevel=0.03, rot=(0, 0.35 * s, 0))
    for k in range(5):
        b.sphere((-0.10, -0.59, 2.40 + 0.32 * k), 0.06, gold, "Torso", seg=12)
    smile(b, (0.55, -0.62, 3.30), 0.27)
    F.belt(b, wh, gold, z=2.14, h=0.26)
    Z.tube(b, [(-0.55, -0.60, 3.75), (-0.62, -0.66, 3.35), (-0.45, -0.68, 3.05)], 0.022, bl, "Torso", seg=6)
    b.cyl((-0.45, -0.70, 2.98), 0.09, 0.10, gold, "Torso", rot=X90, seg=16)
    C.trousers(b, "#3a7ad0", kind="cloth", z0=0.9)
    for s, _, leg in SIDES:
        b.box((0.51 * s + 0.50 * s, 0, 1.45), (0.04, 0.16, 1.1), ye, leg, bevel=0.01)
        b.box((0.51 * s, 0, 0.66), (0.98, 1.0, 1.0), wh, leg, bevel=0.12, seg=4)
        b.box((0.51 * s, -0.11, 0.25), (1.0, 1.22, 0.40), wh, leg, bevel=0.14, seg=4)
        b.box((0.51 * s, -0.08, 0.05), (1.05, 1.28, 0.12), bl, leg, bevel=0.03)
    b.cyl((0, 0, 5.22), 0.80, 0.30, ye, "Head", seg=40, radius2=0.92)
    b.sphere((0, 0, 5.38), 1.02, ye, "Head", scale=(1, 1, 0.24), seg=32)
    b.cyl((0, 0, 5.13), 0.82, 0.14, bl, "Head", seg=40)

    def visor(u, v):
        a = (u - 0.5) * 2.1
        return (math.sin(a) * (0.80 + 0.36 * v), -math.cos(a) * (0.80 + 0.44 * v), 5.12 - 0.16 * v)
    F.sheet(b, visor, 24, 6, m("gloss", "#2a4a80", 0.2), "Head", th=0.05)
    smile(b, (0, -0.95, 5.40), 0.24, "Head")


def folka(b, skin, rig=None):
    """Townsman: sherbet striped boating shirt, braces, rolled white trousers, straw boater."""
    tunic(b, "#7accc0", stripe="#fff4e0", sleeve=2.70, cuff="#fff4e0", n=9)
    br, gold = m("leather", "#ff9a6a", 0.6), m("metal", "#f0bc48", 0.3, 1.0)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.50), (0.98, 0.98, 0.80), skin, arm, bevel=0.12)
        b.box((0.56 * s, 0, 3.06), (0.17, 1.20, 2.06), br, "Torso", bevel=0.04)
        b.sphere((0.56 * s, -0.62, 2.30), 0.07, gold, "Torso", scale=(1, 0.5, 1), seg=12)
    smile(b, (0.62, -0.64, 3.40), 0.20)
    b.box((0, -0.60, 3.94), (0.18, 0.10, 0.16), br, "Torso", bevel=0.04)
    for s in (1, -1):
        b.sphere((0.20 * s, -0.62, 3.94), 0.17, br, "Torso", scale=(1.1, 0.35, 0.7), seg=12)
    C.trousers(b, "#fff4e0", kind="canvas", z0=0.72, cuff="#fff4e0")
    for s, _, leg in SIDES:
        b.box((0.51 * s, 0, 0.55), (0.86, 0.88, 0.5), skin, leg, bevel=0.10)
    shoes(b, "#ff9a6a", sole="#fff4e0")
    st = m("canvas", "#f4d488", 0.95)
    b.cyl((0, 0, 5.18), 1.06, 0.09, st, "Head", seg=40)
    b.cyl((0, 0, 5.40), 0.74, 0.42, st, "Head", seg=40)
    b.cyl((0, 0, 5.32), 0.755, 0.20, br, "Head", seg=40)
    C.hands(b, skin)


def folkb(b, skin, rig=None):
    """Townswoman: scalloped tea dress, apron with a smile, ribbon sash."""
    tunic(b, "#ff9ab8", cuff="#fff4e0")
    ap = m("canvas", "#fff4e0", 0.9)
    F.skirt(b, "#ff9ab8", 2.10, 0.74, x=0.57, y=0.58, flare=0.30, kind="canvas")
    F.skirt(b, "#fff4e0", 2.06, 0.58, x=0.53, y=0.54, flare=0.16, kind="canvas")
    for s, _, leg in SIDES:
        for i in range(6):                                                           # scallops along the hem
            b.sphere((0.52 * s - 0.55 + 0.22 * i, -0.76, 0.80), 0.13, ap, leg, scale=(1, 0.25, 1), seg=10)
        b.box((0.30 * s, -0.68, 1.56), (0.58, 0.06, 0.96), ap, leg, bevel=0.03, rot=(-0.14, 0, 0))
        b.box((0.50 * s, -0.56, 3.10), (0.14, 0.07, 1.80), ap, "Torso", bevel=0.03)
        b.sphere((1.5 * s, 0, 3.80), 0.66, m("canvas", "#ff9ab8", 0.9), "LeftArm" if s > 0 else "RightArm", scale=(1, 1, 0.72), seg=18)
    b.box((0, -0.57, 2.95), (0.98, 0.07, 0.86), ap, "Torso", bevel=0.04)
    smile(b, (0, -0.63, 2.98), 0.26)
    Z.obi(b, "#7accc0", h=0.30)
    shoes(b, "#7accc0", sock="#fff4e0")
    C.hands(b, skin)


def olly(b, skin, rig=None):
    """Olly after a hundred years: soaked blue striped pajamas from another century, bone buttons, a whale on the pocket, bare feet, a bit of pond weed."""
    pj, st, dk = m("canvas", "#6aa4d8", 0.55), m("cloth", "#e4f0f8", 0.6), m("canvas", "#4a80b8", 0.55)
    b.box((0, 0, 3.0), (2.08, 1.10, 2.02), pj, "Torso", bevel=0.13, seg=4)
    for i in range(9):
        u = -0.92 + 0.23 * i
        for y in (-1, 1):
            b.box((u, y * 0.555, 3.0), (0.085, 0.02, 1.84), st, "Torso", bevel=0.005)
    for y in (-0.56,):
        b.box((0, y, 2.95), (0.24, 0.05, 1.90), dk, "Torso", bevel=0.02)
    for k in range(4):
        C.button(b, 0, -0.60, 2.28 + 0.42 * k, m("gloss", "#fff4dc", 0.3), r=0.085)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.06), (1.10, 1.10, 1.86), pj, arm, bevel=0.15, seg=4)
        b.box((x, 0, 2.24), (1.16, 1.16, 0.20), dk, arm, bevel=0.06)
        for i in range(4):
            for y in (-1, 1):
                b.box((x - 0.36 + 0.24 * i, y * 0.555, 3.06), (0.085, 0.02, 1.5), st, arm, bevel=0.005)
        b.sphere((0.36 * s, -0.52, 3.98), 0.30, dk, "Torso", scale=(1.3, 0.5, 0.5), rot=(0, 0.35 * s, 0), seg=16)
        xx = 0.52 * s
        b.box((xx, 0, 1.36), (1.04, 1.06, 1.36), pj, leg, bevel=0.10, seg=4)
        b.box((xx, 0, 0.72), (1.10, 1.12, 0.18), dk, leg, bevel=0.05)
        for i in range(4):
            for y in (-1, 1):
                b.box((xx - 0.36 + 0.24 * i, y * 0.535, 1.38), (0.085, 0.02, 1.16), st, leg, bevel=0.005)
        b.box((xx, 0, 0.45), (0.80, 0.82, 0.56), skin, leg, bevel=0.10)
        b.box((xx, -0.12, 0.17), (0.90, 1.14, 0.32), skin, leg, bevel=0.13)
        for k in range(4):
            b.sphere((xx - 0.31 + 0.205 * k, -0.68, 0.14), 0.12, skin, leg, seg=10)
        C.folds(b, pj, arm, x, (2.7, 2.86), 0.94, y=-0.54)
        C.folds(b, pj, leg, xx, (0.95, 1.08), 0.9, y=-0.53)
    b.box((0.60, -0.58, 3.30), (0.52, 0.07, 0.50), dk, "Torso", bevel=0.04)          # whale on the pocket
    wl = m("cloth", "#fff8ec", 0.8)
    b.sphere((0.58, -0.63, 3.30), 0.17, wl, "Torso", scale=(1, 0.25, 0.66), seg=16)
    for q in (0.6, -0.6):
        b.sphere((0.79, -0.63, 3.36 + 0.05 * np.sign(q)), 0.08, wl, "Torso", scale=(1.1, 0.3, 0.5), rot=(0, -q, 0), seg=10)
    b.sphere((0.50, -0.675, 3.32), 0.022, m("gloss", "#17304a", 0.3), "Torso", seg=8)
    b.box((-0.46, -0.565, 2.42), (0.48, 0.05, 0.44), m("cloth", "#ffcf6a", 0.8), "Torso", bevel=0.03, rot=(0, 0.12, 0))  # patches
    b.box((0.60, -0.54, 1.40), (0.46, 0.05, 0.42), m("cloth", "#ff9a7a", 0.8), "LeftLeg", bevel=0.03, rot=(0, -0.15, 0))
    gr = m("gloss", "#3a9a6a", 0.4)                                                  # pond weed on one shoulder
    t = np.linspace(0, 1, 16)
    for k in range(3):
        Z.tube(b, np.stack([-0.82 + 0.10 * k + 0.06 * np.sin(t * 8 + k), -0.30 - 0.32 * np.sin(t * 1.8), 4.10 - (0.9 + 0.3 * k) * t ** 1.4], -1), lambda u: 0.05 * (1 - 0.7 * u), gr, "Torso", seg=6, flat=0.5)
    C.hands(b, skin)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_ripple", "#26283c", "#58b8e0", "#eebc98"), "grandpa": (grandpa, "anime_breaker", "#f2f0ea", None, "#e8b090"), "grandma": (grandma, "anime_buns", "#d8d4e0", None, "#efc0a4"),
    "mayor": (mayor, None, "#f0a040", None, "#f4c4a4"), "police": (police, None, "#5a3a24", None, "#dca07c"),
    "folka": (folka, None, "#8a5430", None, "#e8b490"), "folkb": (folkb, "anime_bob", "#b0603a", None, "#f0c0a0"), "olly": (olly, "anime_drip", "#2c4a80", None, "#f0c8b0"),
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
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#ff9a6a", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        else:                                                                       # short hair under a hat
            hm = L.mat("hair_main", col, 0.42)
            for s in (1, -1):
                b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), hm, "Head", bevel=0.045)
            for k in range(9):
                a = PI + (k - 4) * 0.27
                b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.72 - 0.05 * (k % 2)), 0.17, hm, "Head", scale=(1, 0.7, 1.7), seg=10)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"ns_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
