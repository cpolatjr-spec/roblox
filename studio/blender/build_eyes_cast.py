"""The cast of "In This Town, You Wake Up With Magic EYES": a cliff town of bathhouses where everybody wears a short jacket with stitched waves,
a wide woven belt, cropped trousers, leg wraps and rope sandals.

Run: .venv/bin/python blender/build_eyes_cast.py [names]  -> assets/me_<hero|kai|sister|uncle|teacher|mayor|mom|dad|bather|hugkid|stranger|folka|folkb>.glb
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
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
X90 = (PI / 2, 0, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
ROPE = "#d8b878"


# ---------- hair for this film ----------
def anime_splash(h):
    """The hero: thick locks that burst up and over to one side like a breaking wave, one gold lock in the fringe."""
    line = H.hairline(0.40, 0.0, -0.40)
    h.cap(line, off=0.07)
    H.sides(h, 0.12, line, w=0.36, sw=0.22)
    for az, s0, d, ln, w in ((-0.9, 0.34, (-0.4, 0.5, 1.0), 0.70, 0.52), (-0.2, 0.26, (0.1, 0.55, 1.1), 0.84, 0.54), (0.5, 0.26, (0.6, 0.4, 1.0), 0.90, 0.56), (1.2, 0.34, (1.0, 0.1, 0.75), 0.88, 0.56),
                              (-1.7, 0.44, (-0.8, -0.2, 0.7), 0.62, 0.50), (-2.5, 0.36, (-0.5, -0.8, 0.8), 0.72, 0.54), (3.1, 0.30, (0.1, -0.9, 0.8), 0.82, 0.56), (2.3, 0.36, (0.8, -0.6, 0.7), 0.84, 0.56),
                              (1.8, 0.52, (1.0, -0.2, 0.25), 0.66, 0.50), (2.8, 0.55, (0.3, -1.0, 0.1), 0.66, 0.52), (-2.8, 0.55, (-0.3, -1.0, 0.1), 0.62, 0.52), (0.3, 0.06, (0.35, -0.1, 1.2), 0.86, 0.54), (2.6, 0.12, (0.4, -0.5, 1.1), 0.86, 0.54)):
        h.spike(az, s0, d, ln, w, bend=(0.42, -0.06, -0.16), th=w * 0.55)
    h.bangs(((-0.35, -1.00, -0.02, 0.32), (-0.25, -0.62, 0.16, 0.34), (-0.05, -0.20, 0.10, 0.36), (0.25, 0.62, 0.14, 0.34), (0.40, 1.00, -0.06, 0.32)))
    h.streak(lambda: [h.bangs(((0.10, 0.24, 0.17, 0.32),), off=0.13), h.spike(0.1, 0.18, (0.35, 0.55, 1.0), 0.80, 0.34, bend=(0.45, 0, -0.2), th=0.2)])


def anime_razor(h):
    """Kai: long flat blades combed over one side, a long lock down the cheek, the neck ends in thin points."""
    line = H.hairline(0.40, -0.04, -0.50)
    h.cap(line, off=0.06)
    H.sides(h, 0.30, line, w=0.34, sw=0.08)
    for i in range(9):
        az = PI + (i - 4) * 0.30
        h.over(az, 0.30, H.z_to_s(-0.86 + 0.07 * abs(i - 4)), 0.12, 0.10, sw=0.04 * (i - 4), lift=0.06, flick=0.16, w=0.34)
    for az, s0, d, ln in ((2.2, 0.40, (0.7, -0.7, 0.45), 0.72), (-2.2, 0.40, (-0.7, -0.7, 0.45), 0.66), (3.1, 0.34, (0, -1, 0.6), 0.78), (1.4, 0.34, (0.9, -0.3, 0.5), 0.62), (2.7, 0.14, (0.3, -0.7, 0.8), 0.72), (-2.5, 0.16, (-0.35, -0.7, 0.8), 0.68)):
        h.spike(az, s0, d, ln, 0.46, bend=(0, -0.25, -0.25), th=0.24)
    h.bangs(((-0.60, 1.10, -0.40, 0.30), (-0.55, 0.78, -0.06, 0.36), (-0.55, 0.42, 0.08, 0.38), (-0.60, 0.06, 0.15, 0.36), (-0.70, -0.30, 0.24, 0.34), (-0.80, -0.70, 0.14, 0.32), (-0.9, -1.05, -0.24, 0.30)), s0=0.16, off=0.12)
    h.streak(lambda: h.bangs(((-0.50, 0.95, -0.28, 0.22), (-0.75, -0.90, -0.12, 0.22)), s0=0.16, off=0.155))


def anime_shell(h):
    """The sister: chin-length bob whose ends curl in like a shell, wide straight fringe with a gap."""
    line = H.hairline(0.36, -0.20, -0.50)
    h.cap(line, off=0.08)
    for i in range(15):
        az = 0.75 + (2 * PI - 1.5) * i / 14
        az = az - 2 * PI if az > PI else az
        h.over(az, 0.14, H.z_to_s(-0.60), 0.12, -0.02, sw=0.05, lift=0.13, w=0.42)
    h.bangs(((-0.10, -0.95, -0.08, 0.34), (-0.05, -0.60, 0.10, 0.36), (0.0, -0.24, 0.12, 0.34), (0.05, 0.22, 0.12, 0.34), (0.10, 0.58, 0.10, 0.36), (0.15, 0.94, -0.08, 0.34)))
    H.ahoge(h)


H.STYLES.update(anime_splash=anime_splash, anime_razor=anime_razor, anime_shell=anime_shell)


# ---------- what everybody in this town wears ----------
def crest(b, p, r, mt, bone, y=-1):
    """a breaking wave: a big curl with three drops"""
    yy = p[1]
    Z.tube(b, np.concatenate([[(p[0] - r * 1.5, yy, p[2] - r * 0.7), (p[0] - r * 0.6, yy, p[2] - r * 0.95)], Z.spiral((p[0] + r * 0.1, yy, p[2]), r, 1.35, a0=-1.9, n=30)]), lambda t: r * (0.16 - 0.09 * t), mt, bone, seg=7, flat=0.5)
    for k, (dx, dz, s) in enumerate(((0.75, 1.15, 0.13), (1.10, 0.72, 0.10), (0.30, 1.38, 0.09))):
        b.sphere((p[0] + dx * r, yy, p[2] + dz * r), r * s, mt, bone, scale=(1, 0.4, 1), seg=8)


def jacket(b, main, hem, wave, lining, sleeve=2.62, bottom=1.52, flare=0.20, inner="#f0e8d8", back=True, kind="cloth"):
    mt, he, wa, li, inn = m(kind, main, 0.88), m("cloth", hem, 0.85), m("cloth", wave, 0.6), m("cloth", lining, 0.8), m("cloth", inner, 0.85)
    b.box((0, 0, 3.0), (2.05, 1.08, 2.0), mt, "Torso", bevel=0.10, seg=4)
    b.box((0, -0.54, 3.70), (0.62, 0.05, 0.56), inn, "Torso", bevel=0.01)
    for s, y in ((-1, 0.0), (1, -0.035)):                                              # broad collar, contrast edge, stitched
        b.box((0.20 * s, -0.575 + y, 3.32), (0.25, 0.07, 1.66), he, "Torso", bevel=0.02, rot=(0, 0.42 * s, 0))
        b.box((0.335 * s, -0.570 + y, 3.35), (0.05, 0.07, 1.60), li, "Torso", bevel=0.015, rot=(0, 0.42 * s, 0))
        for k in range(8):
            z = 2.66 + 0.19 * k
            b.box(((0.20 + (z - 3.32) * 0.44) * s, -0.617 + y, z), (0.10, 0.02, 0.028), wa, "Torso", bevel=0.005, rot=(0, 0.42 * s, 0))
    for i in range(15):
        a = PI + (i - 7) * 0.29
        b.sphere((math.sin(a) * 0.82, -math.cos(a) * 0.52, 4.01), 0.14, he, "Torso", scale=(1.1, 1.0, 0.9), seg=10)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.42), (1.06, 1.06, 1.18), mt, arm, bevel=0.13, seg=4)

        def fn(v0, v1, off, x=x):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = 2 * PI * u
                q = (abs(math.cos(a)) ** 7 + abs(math.sin(a)) ** 7) ** (-1 / 7)
                k = 0.535 + off + 0.15 * v
                return (x + math.sin(a) * q * k, -math.cos(a) * q * k, 3.10 - (3.10 - sleeve) * v - 0.10 * v * max(0, math.cos(a + PI)) - 0.015 * math.sin(a * 6) * v)
            return f
        F.sheet(b, fn(0, 1, 0), 48, 8, mt, arm, th=0.05)
        F.sheet(b, fn(0, 0.96, -0.045), 32, 4, li, arm, th=0.02)
        F.sheet(b, fn(0.52, 0.985, 0.012), 48, 3, he, arm, th=0.07)
        zc = 3.10 - (3.10 - sleeve) * 0.78
        for y in (-1, 1):
            Z.waves(b, x - 0.42, x + 0.42, zc - 0.05, zc + 0.02, y * (0.535 + 0.15 * 0.78 + 0.075), 0.14, wa, arm)
        for q in (-1, 1):                                                              # the wave band runs on along the outer side
            for k in range(3):
                Z.tube(b, [(x + q * 0.735, -0.28 + 0.28 * k + math.cos(a) * 0.125, zc - 0.05 + math.sin(a) * 0.125) for a in np.linspace(0, PI, 9)], 0.014, wa, arm, seg=5)
        crest(b, (x - 0.02, -0.555, 3.52), 0.15, wa, arm)

        def sk(v0, v1, off, s=s):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = 2 * PI * u
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                k = 1 + flare * v + 0.035 * v * math.sin(a * 7 + s)
                return (0.52 * s + math.sin(a) * q * (0.56 + off) * k, -math.cos(a) * q * (0.57 + off) * k, 2.16 + (bottom - 2.16) * v)
            return f
        F.sheet(b, sk(0, 1, 0), 48, 8, mt, leg, th=0.05)
        F.sheet(b, sk(0.45, 0.985, 0.012), 48, 3, he, leg, th=0.07)
        zh = 2.16 + (bottom - 2.16) * 0.80
        for y in (-1, 1):
            Z.waves(b, 0.52 * s - 0.44, 0.52 * s + 0.44, zh - 0.06, zh + 0.03, y * (0.57 * (1 + flare * 0.8) + 0.085), 0.147, wa, leg)
    if back:
        crest(b, (-0.05, 0.565, 3.18), 0.42, wa, "Torso", y=1)
    for s in (1, -1):
        crest(b, (0.76 * s - 0.03, -0.555, 3.00), 0.15, wa, "Torso")


def woven(b, col, alt, cord=ROPE, z=2.28, h=0.44, knot=True):
    """A wide belt woven from two colours, with a rope and a loop knot with tassels."""
    a, c, ro = m("cloth", col, 0.8), m("cloth", alt, 0.8), m("canvas", cord, 0.95)
    b.box((0, 0, z), (2.12, 1.16, h), a, "Torso", bevel=0.05)
    for j in range(3):
        for i in range(12):
            if (i + j) % 2:
                for y in (-0.585, 0.585):
                    b.box((-0.97 + i * 0.176, y, z - 0.13 + j * 0.13), (0.165, 0.03, 0.115), c, "Torso", bevel=0.012)
        for i in range(6):
            if (i + j) % 2:
                for x in (-1.065, 1.065):
                    b.box((x, -0.44 + i * 0.176, z - 0.13 + j * 0.13), (0.03, 0.165, 0.115), c, "Torso", bevel=0.012)
    t = np.linspace(0, 2 * PI, 72)
    q = (np.abs(np.cos(t)) ** 7 + np.abs(np.sin(t)) ** 7) ** (-1 / 7)
    for ph in (0, PI):
        Z.tube(b, np.stack([np.sin(t) * q * (1.09 + 0.02 * np.cos(t * 26 + ph)), -np.cos(t) * q * (0.62 + 0.02 * np.cos(t * 26 + ph)), z + 0.028 * np.sin(t * 26 + ph)], -1), 0.030, ro, "Torso", seg=6)
    if knot:
        for q_ in (1, -1):
            Z.tube(b, [(0.30, -0.68, z), (0.30 + 0.20 * q_, -0.72, z + 0.16), (0.30 + 0.34 * q_, -0.72, z + 0.02), (0.30 + 0.18 * q_, -0.70, z - 0.08), (0.30, -0.70, z)], 0.045, ro, "Torso", seg=7)
            Z.tube(b, [(0.30, -0.70, z), (0.30 + 0.07 * q_, -0.76, z - 0.30), (0.30 + 0.09 * q_, -0.78, z - 0.62)], 0.040, ro, "Torso", seg=7)
            b.cyl((0.30 + 0.09 * q_, -0.78, z - 0.76), 0.085, 0.28, ro, "Torso", radius2=0.05, seg=10)
        b.sphere((0.30, -0.71, z), 0.085, ro, "Torso", seg=10)


def legs(b, main, wrap, rope=ROPE, skin=None, sole="#c8a060", z1=1.12):
    """Cropped wide trousers, wound leg wraps, rope sandals."""
    Z.hakama(b, main, z0=2.16, z1=z1, flare=0.16, x=0.53, y=0.55)
    wr, ro, so = m("canvas", wrap, 0.95), m("canvas", rope, 0.95), m("canvas", sole, 0.95)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, 0, 0.82), (0.84, 0.86, 1.10), wr, leg, bevel=0.10, seg=4)
        for k in range(5):
            b.box((x, 0, 0.50 + 0.17 * k), (0.88, 0.90, 0.075), wr, leg, bevel=0.03, rot=(0.06 * (-1) ** k, 0.10 * (-1) ** k, 0))
        b.box((x, -0.10, 0.075), (0.98, 1.26, 0.15), so, leg, bevel=0.06)
        for j in range(3):                                                             # braided sole edge
            b.box((x, -0.10, 0.03 + 0.045 * j), (1.02 - 0.02 * j, 1.30 - 0.02 * j, 0.028), ro, leg, bevel=0.01)
        b.box((x, -0.20, 0.27), (0.80, 0.96, 0.26), skin, leg, bevel=0.10, seg=4)
        for i in range(4):
            b.sphere((x - 0.30 + 0.20 * i, -0.66, 0.23), 0.115, skin, leg, scale=(0.9, 1.1, 0.85), seg=10)
        for q in (1, -1):
            Z.tube(b, [(x, -0.62, 0.40), (x + 0.20 * q, -0.42, 0.45), (x + 0.42 * q, -0.10, 0.36), (x + 0.45 * q, 0.10, 0.12)], 0.050, ro, leg, seg=7)
            Z.tube(b, [(x + 0.42 * q, -0.05, 0.36), (x + 0.22 * q, -0.44, 0.62), (x - 0.10 * q, -0.45, 0.74)], 0.040, ro, leg, seg=7)


def beads(b, col, r=0.075, n=22, z=3.98, drop=0.42, big=None):
    mt = m("gloss", col, 0.25)
    for i in range(n):
        a = -PI * 0.5 + PI * i / (n - 1)
        b.sphere((math.sin(a) * 0.62, -0.66 + 0.10 * abs(math.sin(a)), z - drop * math.cos(a) ** 1.2), r, mt, "Torso", seg=10)
    if big:
        b.sphere((0, -0.72, z - drop - 0.12), 0.15, m("gloss", big, 0.2), "Torso", seg=16)


def apron(b, col, edge):
    ap, ed = m("canvas", col, 0.95), m("cloth", edge, 0.8)
    b.box((0, -0.64, 3.05), (1.15, 0.05, 1.05), ap, "Torso", bevel=0.03)
    for s, _, leg in SIDES:
        b.box((0.30 * s, -0.72, 1.62), (0.62, 0.05, 1.10), ap, leg, bevel=0.02)
        b.box((0.30 * s, -0.745, 1.12), (0.62, 0.04, 0.12), ed, leg, bevel=0.01)
        b.box((0.46 * s, -0.60, 3.74), (0.13, 0.07, 0.62), ed, "Torso", bevel=0.02)
    crest(b, (-0.02, -0.675, 3.02), 0.20, ed, "Torso")


def hands(b, skin):
    """Hands that reach up into the wide sleeves, so no gap shows between sleeve and hand."""
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.38), (0.86, 0.86, 0.80), skin, arm, bevel=0.1)


# ---------- the cast ----------
def hero(b, skin, rig=None):
    """The boy who sees lies: ivory jacket, midnight wave bands, marigold lining and belt, a twisted temple rope over the shoulder."""
    jacket(b, "#f2ead8", "#1e2c56", "#ffcf5a", "#f0a020", inner="#1e2c56")
    woven(b, "#f0a020", "#1e2c56")
    legs(b, "#26345e", "#f2ead8", skin=skin)
    ro, wh = m("canvas", ROPE, 0.95), m("cloth", "#ffffff", 0.85)
    t = np.linspace(0, 2 * PI, 80)
    for ph in (0, PI):                                                                 # rope round the body, over the right shoulder
        x, y, z = np.sin(t) * 1.02, -np.cos(t) * 0.66, 3.22 + 0.86 * np.sin(t)
        Z.tube(b, np.stack([x + 0.05 * np.cos(t * 22 + ph), y * (1 + 0.05 * np.cos(t * 22 + ph)), np.minimum(z, 4.10) + 0.05 * np.sin(t * 22 + ph)], -1), 0.065, ro, "Torso", seg=7)
    for k, u in enumerate((-0.55, 0.05, 0.60)):                                        # folded paper zigzags on the rope
        x, z = math.sin(u) * 1.02, 3.22 + 0.86 * math.sin(u)
        for j in range(3):
            b.box((x + 0.05 * (-1) ** j, -0.74, z - 0.15 - 0.14 * j), (0.16, 0.025, 0.15), wh, "Torso", bevel=0.005, rot=(0, 0.35 * (-1) ** j, 0))
    hands(b, skin)


def kai(b, skin, rig=None):
    """Kai: black jacket with blood red lining and silver waves, collar up, a long red scarf-belt, wrapped forearms."""
    jacket(b, "#1b1a24", "#8a1220", "#c8ccd8", "#d81e30", inner="#2c2a38", sleeve=2.90, bottom=1.30, flare=0.26)
    woven(b, "#8a1220", "#2a2834", cord="#c8ccd8")
    legs(b, "#23222e", "#c8ccd8", rope="#8a1220", skin=skin, sole="#3a3440")
    rd, bl, wr = m("cloth", "#8a1220", 0.85), m("cloth", "#1b1a24", 0.88), m("canvas", "#c8ccd8", 0.95)

    def col(off):
        def f(u, v):
            a = PI * (0.24 + 1.52 * u)
            r = 0.92 + 0.20 * v + off
            return (math.sin(a) * r, -math.cos(a) * r * 0.74 + 0.02, 3.92 + 0.62 * v * (0.75 + 0.25 * math.cos(a + PI)))
        return f
    F.sheet(b, col(0), 30, 5, bl, "Torso", th=0.06)
    F.sheet(b, col(-0.07), 30, 5, rd, "Torso", th=0.03)
    for q in (1, -1):                                                                  # two long belt ends behind him

        def tail(u, v, q=q):
            return (0.30 * q + 0.26 * (u - 0.5) + 0.12 * q * v + 0.05 * math.sin(v * 7), 0.66 + 0.34 * v + 0.06 * math.sin(v * 9 + q), 2.28 - 1.75 * v)
        F.sheet(b, tail, 5, 20, rd, "Torso", th=0.05)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.62), (0.86, 0.86, 0.72), wr, arm, bevel=0.08)
        for k in range(4):
            b.box((1.5 * s, 0, 2.36 + 0.16 * k), (0.90, 0.90, 0.07), wr, arm, bevel=0.03, rot=(0.07 * (-1) ** k, 0.09 * (-1) ** k, 0))
    hands(b, skin)


def sister(b, skin, rig=None):
    """The sister: sea green jacket with white waves, long skirt panels, a shell clip in her hair, a book strap."""
    jacket(b, "#3a9a78", "#17594e", "#f0fff0", "#f8e0a0", bottom=1.34, flare=0.30)
    woven(b, "#f8e0a0", "#e87a5a")
    legs(b, "#17594e", "#f0e8d8", skin=skin)
    cl, pk = m("gloss", "#ffe8d0", 0.3), m("gloss", "#f08a78", 0.3)
    for k in range(5):
        a = -0.9 + 0.45 * k
        b.sphere((0.66 + 0.02 * k, -0.30 + 0.17 * math.sin(a), 5.02 + 0.17 * math.cos(a)), 0.10, cl if k % 2 else pk, "Head", scale=(0.5, 0.7, 1.4), rot=(-a, 0, 0), seg=10)
    hands(b, skin)


def uncle(b, skin, rig=None):
    """The uncle: a barrel of a man in a pale grey jacket, a towel round his neck, a rolled headband and a plaster on his forehead."""
    jacket(b, "#c8ccd4", "#5a6a8a", "#ffffff", "#8aa0c8", inner="#f0e8d8", flare=0.30)
    b.sphere((0, -0.32, 2.72), 0.94, m("cloth", "#c8ccd4", 0.88), "Torso", scale=(1.02, 0.62, 0.84), seg=26)
    woven(b, "#5a6a8a", "#e8e0d0", z=2.10)
    legs(b, "#3c4866", "#f0e8d8", skin=skin)
    tw, hb = m("knit", "#f8f4ea", 1.0), m("cloth", "#e8e0d0", 0.9)
    for s in (1, -1):
        Z.tube(b, [(0.0, 0.52, 4.10), (0.62 * s, 0.30, 4.14), (0.66 * s, -0.42, 4.02), (0.52 * s, -0.80, 3.30), (0.50 * s, -0.92, 2.90)], 0.15, tw, "Torso", seg=9)
    t = np.linspace(0, 2 * PI, 60)
    for ph in (0, PI):
        Z.tube(b, np.stack([np.sin(t) * (0.72 + 0.03 * np.cos(t * 14 + ph)), -np.cos(t) * (0.72 + 0.03 * np.cos(t * 14 + ph)), 5.10 + 0.04 * np.sin(t * 14 + ph)], -1), 0.065, hb, "Head", seg=7)
    pl = m("cloth", "#e8a878", 0.9)
    for a in (0.6, -0.6):
        b.box((0.30, -0.665, 4.98), (0.36, 0.04, 0.12), pl, "Head", bevel=0.02, rot=(0, a, 0.42))
    hands(b, skin)


def teacher(b, skin, rig=None):
    """The teacher: a long sky blue jacket with white foam, wide sleeves, a scroll case, silver hairpins and round glasses."""
    jacket(b, "#5aa8e0", "#22508e", "#ffffff", "#d8f0ff", bottom=0.92, flare=0.34, sleeve=2.45)
    woven(b, "#ffffff", "#22508e")
    legs(b, "#22508e", "#f0e8d8", skin=skin, z1=0.9)
    fr, si, t = m("metal", "#dfe8f2", 0.2, 1.0), m("metal", "#dfe8f2", 0.2, 1.0), np.linspace(0, 2 * PI, 30)
    for s in (1, -1):
        Z.tube(b, np.stack([0.175 * s + np.cos(t) * 0.17, np.full(30, -0.715), 4.70 + np.sin(t) * 0.165], -1), 0.018, fr, "Head", seg=6)
        Z.tube(b, [(0.34 * s, -0.70, 4.72), (0.54 * s, -0.52, 4.74), (0.69 * s, -0.08, 4.74)], 0.018, fr, "Head", seg=6)
    Z.tube(b, [(-0.02, -0.72, 4.72), (0.02, -0.72, 4.72)], 0.018, fr, "Head", seg=6)
    b.cyl((-0.95, 0.52, 2.9), 0.17, 1.5, m("wood", "#8a5a34", 0.8), "Torso", rot=(0, 0.5, 0), seg=16)
    for q in (1, -1):
        b.cyl((-0.95 + 0.36 * q, 0.52, 2.9 + 0.66 * q), 0.20, 0.14, si, "Torso", rot=(0, 0.5, 0), seg=16)
    hands(b, skin)


def mayor(b, skin, rig=None):
    """The mayor: a plum velvet jacket over a round belly, gold waves, a chain of office, a tall stepped hat."""
    jacket(b, "#6a2f8a", "#3a1452", "#ffcf5a", "#e8a0ff", bottom=0.98, flare=0.34)
    b.sphere((0, -0.34, 2.74), 1.0, m("cloth", "#6a2f8a", 0.88), "Torso", scale=(1.0, 0.66, 0.86), seg=26)
    woven(b, "#ffcf5a", "#3a1452", z=2.08, cord="#ffcf5a")
    legs(b, "#3a1452", "#f0e8d8", skin=skin, z1=0.8)
    go, pu = m("metal", "#f0b43c", 0.28, 1.0), m("cloth", "#3a1452", 0.85)
    for i in range(17):
        a = -PI * 0.5 + PI * i / 16
        b.cyl((math.sin(a) * 0.74, -0.70 - 0.34 * math.cos(a) ** 2, 4.0 - 0.78 * math.cos(a) ** 1.1), 0.12, 0.05, go, "Torso", rot=(PI / 2 - 0.2, 0, 0), seg=14)
    b.cyl((0, -1.05, 3.06), 0.26, 0.08, go, "Torso", rot=X90, seg=26)
    b.cyl((0, 0, 5.36), 0.80, 0.24, pu, "Head", seg=40)
    b.cyl((0, 0, 5.72), 0.62, 0.62, pu, "Head", seg=40, radius2=0.70)
    b.cyl((0, 0, 5.50), 0.655, 0.14, go, "Head", seg=40)
    crest(b, (0, -0.70, 5.76), 0.17, go, "Head")
    hands(b, skin)


def mom(b, skin, rig=None):
    """Mom: terracotta jacket, cream apron with a wave, tied-up sleeves."""
    jacket(b, "#d8693e", "#7a2c20", "#ffe8c0", "#ffd070", bottom=1.10, flare=0.32)
    apron(b, "#fff4dc", "#3a8a92")
    woven(b, "#3a8a92", "#ffe8c0", knot=False)
    legs(b, "#7a2c20", "#f0e8d8", skin=skin)
    ro = m("cloth", "#3a8a92", 0.8)
    for s in (1, -1):
        Z.tube(b, [(0.95 * s, 0.10, 2.9), (0.92 * s, -0.60, 3.3), (0.80 * s, -0.55, 4.02), (0.30 * s, 0.56, 3.9), (-0.5 * s, 0.62, 3.2)], 0.055, ro, "Torso", seg=7)
    hands(b, skin)


def dad(b, skin, rig=None):
    """Dad: moss jacket, a bald head (his hair is a separate thing)."""
    jacket(b, "#6a8a4a", "#2f4a2c", "#ffeab0", "#d8c070", flare=0.28)
    b.sphere((0, -0.26, 2.70), 0.88, m("cloth", "#6a8a4a", 0.88), "Torso", scale=(1.02, 0.62, 0.80), seg=26)
    woven(b, "#a8602c", "#ffeab0", z=2.12)
    legs(b, "#5a4632", "#f0e8d8", skin=skin)
    hm = L.mat("hair_side", "#4a3020", 0.5)
    for s in (1, -1):                                                                  # what is left above his ears
        for k in range(4):
            b.sphere((0.66 * s, -0.02 + 0.14 * k, 4.66 - 0.03 * k), 0.13, hm, "Head", scale=(0.5, 1, 1.3), seg=10)
    hands(b, skin)


def bather(b, skin, rig=None):
    """The man in the bathtub: only a towel on his head."""
    b.box((0, 0, 3.0), (2.04, 1.06, 2.0), skin, "Torso", bevel=0.18, seg=5)
    hr = L.mat("hair_chest", "#5a3a24", 0.6)
    for k in range(5):
        Z.tube(b, Z.spiral(((k - 2) * 0.16, -0.54, 3.42 + 0.07 * (k % 2)), 0.06, 1.2, a0=k), 0.012, hr, "Torso", seg=5)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.0), (0.96, 0.98, 2.0), skin, arm, bevel=0.16, seg=5)
        b.box((0.5 * s, 0, 1.0), (0.98, 0.98, 2.0), skin, leg, bevel=0.14, seg=5)
    b.box((0, 0, 2.0), (2.06, 1.10, 0.8), m("cloth", "#3a8ad0", 0.85), "Torso", bevel=0.08)
    tw, st = m("knit", "#ffffff", 1.0), m("cloth", "#3a8ad0", 0.85)
    b.box((0, 0, 5.36), (1.12, 0.92, 0.22), tw, "Head", bevel=0.09, seg=4)
    b.box((0, 0, 5.55), (1.04, 0.84, 0.20), tw, "Head", bevel=0.09, seg=4)
    for x in (-0.36, 0.36):
        b.box((x, 0, 5.55), (0.10, 0.87, 0.215), st, "Head", bevel=0.03)


def hugkid(b, skin, rig=None):
    """The kid who only wants a hug: a sunny jacket much too big, a duck bag."""
    jacket(b, "#ffc83a", "#e8683a", "#ffffff", "#ff9a5a", sleeve=2.2, flare=0.34)
    woven(b, "#e8683a", "#fff4d8")
    legs(b, "#3a7ab8", "#f0e8d8", skin=skin)
    hands(b, skin)


def stranger(b, skin, rig=None):
    """Just a normal human: a long buttoned coat, high collar, white gloves, a very nice hat."""
    co, dk, go, gl, rd = m("cloth", "#3a3a44", 0.8), m("cloth", "#1c1b22", 0.85), m("metal", "#d8b060", 0.3, 1.0), m("cloth", "#f4f2ea", 0.8), m("cloth", "#b0303a", 0.8)
    b.box((0, 0, 3.0), (2.08, 1.10, 2.02), co, "Torso", bevel=0.10, seg=4)
    F.skirt(b, "#3a3a44", 2.14, 0.50, x=0.56, y=0.58, flare=0.26)
    b.box((0, -0.57, 2.9), (0.10, 0.04, 1.8), dk, "Torso", bevel=0.01)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.14), (1.04, 1.06, 1.74), co, arm, bevel=0.13, seg=4)
        b.box((1.5 * s, 0, 2.42), (1.10, 1.12, 0.22), dk, arm, bevel=0.05)
        b.box((1.5 * s, 0, 2.15), (0.90, 0.90, 0.32), gl, arm, bevel=0.12, seg=4)
        b.box((0.5 * s, 0, 0.62), (0.90, 0.92, 1.0), dk, leg, bevel=0.08)
        b.box((0.5 * s, -0.12, 0.20), (0.96, 1.26, 0.38), m("gloss", "#17151a", 0.2), leg, bevel=0.14, seg=4)
        b.box((0.40 * s, -0.575, 3.56), (0.46, 0.06, 0.80), dk, "Torso", bevel=0.03, rot=(0, 0.35 * s, 0))
        for k in range(4):
            b.cyl((0.24 * s, -0.58, 2.20 + 0.36 * k), 0.075, 0.05, go, "Torso", rot=X90, seg=16)
    b.box((0, -0.56, 3.80), (0.40, 0.10, 0.34), rd, "Torso", bevel=0.05)
    for s in (1, -1):
        b.sphere((0.17 * s, -0.63, 3.92), 0.14, rd, "Torso", scale=(1.2, 0.5, 0.8), seg=12)
    hb = m("cloth", "#26242e", 0.8)
    b.cyl((0, 0, 5.18), 1.26, 0.09, hb, "Head", seg=48)                                # the hat
    b.cyl((0, 0, 5.66), 0.74, 0.92, hb, "Head", seg=48, radius2=0.70)
    b.cyl((0, 0, 5.34), 0.755, 0.22, rd, "Head", seg=48)
    Z.tube(b, [(0.72, -0.10, 5.30), (0.92, -0.02, 5.80), (0.98, 0.16, 6.30)], lambda t: 0.05 + 0.08 * math.sin(PI * t), m("cloth", "#f0b43c", 0.7), "Head", seg=8, flat=0.35)


def folka(b, skin, rig=None):
    """Townsman: indigo jacket, a folded cloth on his head."""
    jacket(b, "#3a5a9a", "#1c2c54", "#e8f0ff", "#8ab0e8")
    woven(b, "#e8dcc0", "#a8442c")
    legs(b, "#4a4238", "#f0e8d8", skin=skin)
    b.sphere((0, 0.02, 5.02), 0.80, m("canvas", "#f8f4ea", 0.95), "Head", scale=(1, 1, 0.62), cut_below=-0.06, seg=30)
    b.sphere((0.05, 0.74, 5.00), 0.17, m("canvas", "#f8f4ea", 0.95), "Head", scale=(1.6, 0.8, 0.9), seg=12)
    hands(b, skin)


def folkb(b, skin, rig=None):
    """Townswoman: rose jacket, long panels."""
    jacket(b, "#c8506a", "#6a1c38", "#ffe8f0", "#ffc0c8", bottom=1.02, flare=0.34)
    woven(b, "#e8dcc0", "#3a7a8a")
    legs(b, "#6a1c38", "#f0e8d8", skin=skin)
    hands(b, skin)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_splash", "#2a2030", "#ffb52a", "#f2c09a"), "kai": (kai, "anime_razor", "#e4e6f0", "#d81e30", "#f0c8b0"), "sister": (sister, "anime_shell", "#3a2a3c", None, "#f4c4a0"),
    "uncle": (uncle, "anime_topknot", "#5a4a44", None, "#dca47c"), "teacher": (teacher, "anime_hanabun", "#1e2a50", None, "#f6d0b0"), "mayor": (mayor, None, "#8a8490", None, "#eab088"),
    "mom": (mom, "anime_ponytail", "#6a3420", None, "#eeb890"), "dad": (dad, None, None, None, "#e8b08a"), "bather": (bather, None, "#5a3a24", None, "#f0b890"), "hugkid": (hugkid, "anime_buns", "#e88a4a", "#ffe0a0", "#f6c8a8"),
    "stranger": (stranger, None, "#1c1b22", None, "#e8d8c8"), "folka": (folka, None, "#3a2a24", None, "#dca47c"), "folkb": (folkb, "anime_bob", "#4a2a20", None, "#eab894"),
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
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#e8a02a", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        elif col:                                                                   # short hair under a hat
            hm = L.mat("hair_main", col, 0.42)
            for s in (1, -1):
                b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), hm, "Head", bevel=0.045)
            for k in range(9):
                a = PI + (k - 4) * 0.27
                b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.72 - 0.05 * (k % 2)), 0.17, hm, "Head", scale=(1, 0.7, 1.7), seg=10)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"me_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
