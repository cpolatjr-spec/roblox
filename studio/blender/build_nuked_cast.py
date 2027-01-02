"""The cast of "We Got NUKED... Now We Have Powers": a town that lived in a bunker for a year and sewed its clothes from curtains, carpets, road signs
and lab suits. Every power shows in the outfit AND in the hair.

Run: .venv/bin/python blender/build_nuked_cast.py [names]  -> assets/nk_<benny|jax|ruby|pim|plumber|prof>.glb
"""
import math
import os
import sys

import bpy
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
Y90 = (0, PI / 2, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
BRASS, STEEL = "#d8a23c", "#9aa2aa"


# ---------- hair: every style is made for one power ----------
def short_back(h, line, k=1.0, cnt=7, w=0.44, ln=0.34):
    """compact pointed tufts round the sides and the back, close to the head"""
    for i in range(cnt):
        az = 1.25 + (2 * PI - 2.5) * i / (cnt - 1)
        az = az - 2 * PI if az > PI else az
        h.spike(az, 0.58, H.rad(az, 0.05), ln * k, w, bend=(0, 0, -0.25), th=w * 0.5)


def anime_gust(h):
    """Benny: short messy hair, swept to one side by a draught. One green tip."""
    line = H.hairline(0.42, 0.04, -0.36)
    h.cap(line, off=0.06)
    H.sides(h, 0.16, line, w=0.34, sw=0.20)
    short_back(h, line)
    for az, s0, ln in ((-1.2, 0.34, 0.46), (-0.3, 0.26, 0.52), (0.6, 0.26, 0.58), (1.5, 0.34, 0.58), (2.6, 0.30, 0.50), (-2.5, 0.30, 0.46)):
        h.spike(az, s0, H.rad(az, 0.75) + [0.70, -0.10, 0], ln, 0.50, bend=(0.25, 0, -0.10), th=0.28)
    h.streak(lambda: h.spike(0.9, 0.12, [0.80, 0.15, 0.70], 0.60, 0.34, bend=(0.25, 0, -0.05), th=0.22))
    h.bangs(((-0.8, -0.72, 0.14, 0.34), (-0.5, -0.30, 0.20, 0.36), (-0.1, 0.16, 0.15, 0.36), (0.3, 0.60, 0.20, 0.36), (0.6, 1.02, 0.04, 0.34)))


def anime_firework(h):
    """Jax: short upright spikes, red with two gold tips."""
    line = H.hairline(0.44, 0.06, -0.34)
    h.cap(line, off=0.05)
    H.sides(h, 0.20, line, w=0.32, sw=0.05)
    short_back(h, line)
    for k, (az, s0, up, ln) in enumerate(((0.0, 0.34, 1.3, 0.46), (-0.9, 0.34, 1.1, 0.46), (0.9, 0.34, 1.1, 0.46), (-1.9, 0.36, 0.95, 0.44), (1.9, 0.36, 0.95, 0.44), (3.1, 0.34, 0.95, 0.46), (0.5, 0.10, 2.6, 0.58), (-2.2, 0.10, 2.6, 0.56))):
        f = lambda az=az, s0=s0, up=up, ln=ln: h.spike(az, s0, H.rad(az, up), ln, 0.46, th=0.30)
        h.streak(f) if k in (1, 6) else f()
    h.bangs(((-0.3, -0.72, 0.22, 0.30), (-0.05, -0.24, 0.26, 0.30), (0.1, 0.26, 0.24, 0.30), (0.35, 0.76, 0.18, 0.30)))


def anime_umbrella(h):
    """Ruby: a smooth bob that ends in neat points, like the edge of an umbrella."""
    line = H.hairline(0.38, -0.20, -0.45)
    h.cap(line, off=0.07)
    t = np.linspace(0, 1, 20)
    for i in range(13):
        az = 0.95 + (2 * PI - 1.9) * i / 12
        az = az - 2 * PI if az > PI else az
        f = lambda az=az: h.lock(H.scalp(az, 0.10 + (H.z_to_s(-0.50) - 0.10) * t, 0.12 + 0.05 * np.sin(t * 2.6) + 0.10 * t ** 3), 0.42, th=0.16, full=0.6, tip=0.0, grooves=2)
        h.streak(f) if i in (3, 9) else f()
    h.bangs(((-0.35, -0.86, 0.10, 0.34), (-0.2, -0.50, 0.19, 0.34), (-0.05, -0.16, 0.20, 0.34), (0.08, 0.18, 0.20, 0.34), (0.2, 0.52, 0.19, 0.34), (0.35, 0.88, 0.10, 0.34)))


def anime_popup(h):
    """Mr. Pim: short neat hair with a middle parting, two small tufts that pop up."""
    line = H.hairline(0.46, 0.0, -0.38)
    h.cap(line, off=0.05)
    H.sides(h, 0.16, line, w=0.34, sw=0.08)
    short_back(h, line)
    for s in (1, -1):
        h.spike(0.5 * s, 0.14, [0.35 * s, 0.10, 1.0], 0.44, 0.44, bend=(0.20 * s, 0, 0), th=0.28)
        h.spike(2.5 * s, 0.24, H.rad(2.5 * s, 0.7), 0.40, 0.46, bend=(0, 0, -0.2), th=0.28)
        h.bangs(((0.04 * s, 0.42 * s, 0.24, 0.36), (0.10 * s, 0.78 * s, 0.14, 0.36), (0.3 * s, 1.08 * s, -0.02, 0.32)))


def anime_bigwave(h):
    """The plumber: a short quiff that rolls back like a small wave, one light tip."""
    line = H.hairline(0.44, 0.0, -0.36)
    h.cap(line, off=0.05)
    H.sides(h, 0.14, line, w=0.34, sw=0.20)
    short_back(h, line)
    for k, x in enumerate((-0.42, -0.21, 0.0, 0.21, 0.42)):
        tall = 0.44 - 0.5 * x * x
        f = lambda x=x, tall=tall: h.lock([[x, 0.50, 0.44], [x * 1.05, 0.66, 0.60 + tall * 0.6], [x * 1.08 + 0.05, 0.40, 0.62 + tall], [x * 1.05 + 0.10, 0.0, 0.66 + tall * 0.8], [x + 0.10, -0.38, 0.62]], 0.30, th=0.22, root=0.7, full=0.3, tip=0.1, centre=(x, 0, 0.1))
        h.streak(f) if k == 3 else f()


def anime_dino(h):
    """The professor: wild white lab hair that stands up in a row of big dinosaur plates, and side tufts like an owl."""
    line = H.hairline(0.48, -0.05, -0.50)
    h.cap(line, off=0.05)
    for s in (1, -1):
        for i in range(8):
            az = s * (1.15 + 1.75 * i / 7)
            h.spike(az, 0.60, H.rad(az, 0.28 - 0.35 * (i % 2)), 0.78 - 0.18 * (i % 2), 0.44, bend=(0.12 * s, 0, 0.38), th=0.28)
    for k, (f, hgt, w) in enumerate(((0.42, 0.62, 0.50), (0.18, 0.90, 0.62), (-0.10, 1.12, 0.70), (-0.38, 1.00, 0.66), (-0.62, 0.74, 0.56))):
        z = H.HH + 0.02 - (0.18 if f < -0.5 or f > 0.35 else 0)
        for x, lean in ((0.13, 0.20), (-0.13, -0.20)):
            fn = lambda x=x, lean=lean, f=f, hgt=hgt, w=w, z=z: h.lock([[x, f, z], [x + lean * 0.5, f - 0.05, z + hgt * 0.5], [x + lean, f - 0.16, z + hgt]], w, th=0.20, root=0.55, full=0.42, grooves=3, centre=(x - 3, f, z))
            h.streak(fn) if k % 2 else fn()


H.STYLES.update(anime_gust=anime_gust, anime_firework=anime_firework, anime_umbrella=anime_umbrella, anime_popup=anime_popup, anime_bigwave=anime_bigwave, anime_dino=anime_dino)


# ---------- gear ----------
def metal(c, r=0.35):
    return m("metal", c, r, 1.0)


def patch(b, p, s, col, bone="Torso", rot=0.0, y=-1, kind="cloth", thread="#f0e2c4"):
    b.box(p, (s[0], 0.05, s[1]), m(kind, col, 0.9), bone, bevel=0.02, rot=(0, rot, 0))
    th = m("cloth", thread, 0.8)
    c, q = math.cos(rot), math.sin(rot)
    for i in range(5):
        u = (i / 4 - 0.5) * 0.86
        for (x, z), r in (((u * s[0], s[1] * 0.46), 0), ((u * s[0], -s[1] * 0.46), 0), ((s[0] * 0.46, u * s[1]), PI / 2), ((-s[0] * 0.46, u * s[1]), PI / 2)):
            b.box((p[0] + x * c + z * q, p[1] + y * 0.03, p[2] - x * q + z * c), (0.075, 0.025, 0.022), th, bone, bevel=0.005, rot=(0, rot + r + 0.25, 0))


def bolts(b, pts, r=0.045, bone="Torso", y=-1, col=BRASS):
    for p in pts:
        b.sphere(p, r, metal(col), bone, scale=(1, 0.6, 1), seg=10)


def strap(b, pts, w, mt, bone="Torso"):
    Z.tube(b, pts, w, mt, bone, seg=8, flat=0.35)


def knob(b, p, r, bone="Torso", y=-1):
    """a round brass doorknob with its plate"""
    b.cyl((p[0], p[1], p[2]), r * 1.25, 0.05, metal("#a87a28"), bone, rot=X90, seg=26)
    b.cyl((p[0], p[1] + y * 0.07, p[2]), r * 0.42, 0.12, metal(BRASS), bone, rot=X90, seg=16)
    b.sphere((p[0], p[1] + y * 0.17, p[2]), r, metal(BRASS, 0.22), bone, scale=(1, 0.72, 1), seg=22)


def key(b, p, ln, bone="Torso", col=BRASS, tilt=0.0):
    t = np.linspace(0, 2 * PI, 20)
    mt = metal(col)
    Z.tube(b, np.stack([p[0] + np.cos(t) * 0.085, np.full(20, p[1]), p[2] + np.sin(t) * 0.085], -1), 0.024, mt, bone, seg=6)
    e = (p[0] + math.sin(tilt) * ln, p[1] - 0.01, p[2] - 0.085 - math.cos(tilt) * ln)
    Z.tube(b, [(p[0], p[1], p[2] - 0.085), e], 0.024, mt, bone, seg=6)
    for k in (0.0, 0.10):
        b.box((e[0] + 0.05, e[1], e[2] + k), (0.10, 0.03, 0.045), mt, bone, bevel=0.008)


def sleeves(b, mt, skin, z0=2.5, cuff=None, w=1.07, cz=None):
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, (4.0 + z0) / 2), (w, w, 4.0 - z0), mt, arm, bevel=0.14, seg=4)
        if z0 > 2.35:
            b.box((x, 0, (z0 + 2.25) / 2), (0.93, 0.93, z0 - 2.1), skin, arm, bevel=0.06)
        if cuff:
            b.box((x, 0, z0 + 0.06), (w + 0.08, w + 0.08, 0.20), cuff, arm, bevel=0.06)


def flowers(b, pts, r, cols, bone, y=-1):
    for i, p in enumerate(pts):
        Z.blossom(b, p, r, m("cloth", cols[i % len(cols)], 0.9), m("cloth", "#ffd24a", 0.9), bone, y=y, a0=i * 1.3)


# ---------- the cast ----------
def benny(b, skin, rig=None):
    """Benny, the doorman: an old hotel doorman's coat, much too big, red with brass; one half is mended with a flowery curtain. A door chain over the chest, a ring of keys,
    a real doorknob as a belt buckle, a welcome mat on his back, rolled trousers, odd boots."""
    red, dk, gold = m("canvas", "#b8342c", 0.95), m("canvas", "#7a1e1c", 0.95), metal(BRASS)
    cur, cream = m("canvas", "#2f7a70", 0.95), m("canvas", "#d0c09a", 0.95)
    b.box((0, 0, 3.0), (2.10, 1.14, 2.02), red, "Torso", bevel=0.10, seg=4)
    b.box((0.0, -0.585, 3.0), (0.62, 0.05, 1.96), cream, "Torso", bevel=0.02)
    for s in (1, -1):
        b.box((0.37 * s, -0.60, 3.0), (0.13, 0.07, 1.98), dk, "Torso", bevel=0.03)
        for k in range(4):
            b.cyl((0.56 * s, -0.60, 2.42 + 0.42 * k), 0.085, 0.07, gold, "Torso", rot=X90, seg=18)
            Z.tube(b, [(0.56 * s, -0.625, 2.42 + 0.42 * k), (0.28 * s, -0.645, 2.38 + 0.42 * k), (0, -0.650, 2.36 + 0.42 * k)], 0.030, gold, "Torso", seg=6)
    for y in (-1, 1):                                                                # the curtain half
        b.box((-0.80, 0.545 * y, 2.62), (0.52, 0.10, 1.22), cur, "Torso", bevel=0.03)
    b.box((-1.03, 0, 2.62), (0.09, 1.16, 1.22), cur, "Torso", bevel=0.03)
    flowers(b, [(-0.90, -0.61, 2.96), (-0.70, -0.61, 2.62), (-0.93, -0.61, 2.30)], 0.13, ("#ff9ab0", "#ffe2a0", "#ffb0c8"), "Torso")
    F.skirt(b, "#b8342c", 2.10, 0.95, x=0.57, y=0.59, flare=0.20, kind="canvas", gap=True)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.12, 1.12, 1.80), red if s > 0 else cur, arm, bevel=0.15, seg=4)
        b.box((x, 0, 2.38), (1.24, 1.24, 0.46), cream if s > 0 else m("canvas", "#ffd9a8", 0.95), arm, bevel=0.12, seg=4)
        for k in range(2):
            b.box((x, 0, 2.27 + 0.20 * k), (1.265, 1.265, 0.045), gold, arm, bevel=0.01)
        b.box((x, 0, 4.02), (1.04, 1.02, 0.12), gold, arm, bevel=0.05)               # epaulettes with a fringe
        for i in range(14):
            a = i / 13 * PI
            Z.tube(b, [(x + 0.54 * s * math.sin(a), -0.52 * math.cos(a), 4.00), (x + 0.60 * s * math.sin(a), -0.57 * math.cos(a), 3.80)], 0.036, gold, arm, seg=6)
        if s < 0:
            flowers(b, [(x - 0.22, -0.58, 3.55), (x + 0.22, -0.58, 3.20), (x - 0.18, -0.58, 2.86)], 0.15, ("#ffe2a0", "#ff9ab0", "#ffb0c8"), arm)
    t = np.linspace(0, 1, 17)                                                        # a door chain across the chest
    for i, u in enumerate(t):
        p = np.array([0.92 - 1.80 * u, -0.70, 3.66 - 0.55 * u - 0.28 * math.sin(PI * u)])
        a = np.linspace(0, 2 * PI, 12)
        Z.tube(b, np.stack([p[0] + np.cos(a) * 0.078, p[1] + (np.sin(a) * 0.05 if i % 2 else 0 * a), p[2] + np.sin(a) * (0.02 if i % 2 else 0.05)], -1), 0.021, metal("#c8ccd0"), "Torso", seg=6)
    b.box((0, 0, 2.16), (2.16, 1.20, 0.24), m("leather", "#3a2418", 0.5), "Torso", bevel=0.05)
    knob(b, (0, -0.64, 2.16), 0.17)
    a = np.linspace(0, 2 * PI, 24)
    Z.tube(b, np.stack([0.74 + np.cos(a) * 0.15, np.full(24, -0.68), 2.02 + np.sin(a) * 0.15], -1), 0.026, metal("#c8ccd0"), "Torso", seg=6)
    for i, (dx, ln, c) in enumerate(((-0.12, 0.30, BRASS), (-0.02, 0.42, "#c8ccd0"), (0.08, 0.34, "#c8743c"), (0.16, 0.26, BRASS))):
        key(b, (0.74 + dx, -0.72 - 0.015 * i, 1.84), ln, "Torso", c, 0.10 * (i - 1.5))
    b.box((0, 0.62, 3.05), (1.60, 0.10, 1.05), m("knit", "#9a6a34", 0.98), "Torso", bevel=0.03)   # the door mat he carries
    for i in range(18):
        for q in (1, -1):
            b.box((-0.76 + 0.09 * i, 0.64, 3.05 + 0.58 * q), (0.04, 0.05, 0.13), m("knit", "#6a4420", 0.98), "Torso", bevel=0.01)
    b.box((0, 0.685, 3.05), (1.20, 0.02, 0.10), m("knit", "#3a2414", 0.98), "Torso", bevel=0.01)
    b.sphere((0, 0.68, 3.05), 0.26, m("knit", "#3a2414", 0.98), "Torso", scale=(1, 0.12, 1), seg=18)
    C.scarf(b, "#f0b42c", "#2f5a8a", tail=1.0)
    C.trousers(b, "#3a4058", kind="canvas", z0=0.72, cuff="#5a6488", patch="#e08a3a")
    for s, _, leg in SIDES:
        c = "#e8b02c" if s > 0 else "#4a8a5a"
        b.box((0.5 * s, 0, 0.66), (0.86, 0.88, 0.5), m("knit", ("#f4ead0", "#d8584a")[s > 0], 0.95), leg, bevel=0.10)
        b.box((0.5 * s, -0.02, 0.36), (0.98, 1.06, 0.44), m("vinyl", c, 0.3), leg, bevel=0.15, seg=4)
        b.sphere((0.5 * s, -0.42, 0.26), 0.47, m("vinyl", c, 0.3), leg, scale=(1.02, 0.68, 0.62), seg=20)
        b.box((0.5 * s, -0.08, 0.06), (1.06, 1.30, 0.13), m("plain", "#c8bca0", 0.7), leg, bevel=0.04)
    C.hands(b, skin)


def jax(b, skin, rig=None):
    """Jax: a cropped fire-blanket jacket in silver with burnt edges, a harness full of rockets, fuses as laces, star-burst knees, one bare arm with a launcher made of a drain pipe."""
    sil, blk, hot, gold = m("vinyl", "#9aa0ac", 0.42), m("leather", "#1c1a22", 0.5), m("cloth", "#ff5a2a", 0.85), metal(BRASS)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), m("canvas", "#26222e", 0.95), "Torso", bevel=0.08)
    b.box((0, 0, 3.42), (2.16, 1.16, 1.18), sil, "Torso", bevel=0.12, seg=4)
    b.box((0, -0.585, 3.42), (0.46, 0.06, 1.14), hot, "Torso", bevel=0.02)
    for i in range(7):                                                               # quilted silver, burnt hem
        b.box((0, 0, 2.96 + 0.17 * i), (2.18, 1.18, 0.018), m("vinyl", "#8a8e98", 0.4), "Torso", bevel=0.004)
    for i in range(22):
        a = i / 22 * 2 * PI
        q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
        b.sphere((math.sin(a) * q * 1.07, -math.cos(a) * q * 0.57, 2.84 + 0.05 * (i % 3)), 0.10, m("plain", "#2a1a14", 0.95), "Torso", scale=(1.3, 0.5, 0.9), seg=8)
    for s in (1, -1):
        b.box((0.36 * s, -0.56, 4.02), (0.42, 0.42, 0.34), hot, "Torso", bevel=0.10, rot=(0.2, 0, -0.35 * s))  # popped collar
    b.box((0, 0.50, 4.06), (1.30, 0.20, 0.44), hot, "Torso", bevel=0.10)
    for k in range(5):                                                               # rockets on the chest strap
        u = k / 4
        x, z = -0.78 + 1.50 * u, 3.00 + 0.72 * u
        c = ("#ff3a3a", "#ffc02a", "#3aa0ff", "#5ad05a", "#ff6ad0")[k]
        b.cyl((x, -0.74, z), 0.105, 0.44, m("gloss", c, 0.35), "Torso", seg=18)
        b.cyl((x, -0.74, z + 0.30), 0.13, 0.18, m("gloss", "#f4f0e4", 0.35), "Torso", radius2=0.0, seg=18)
        for q in (-0.08, 0.08):
            b.cyl((x, -0.74, z + q), 0.11, 0.045, m("gloss", "#f4f0e4", 0.4), "Torso", seg=18)
        Z.tube(b, [(x, -0.74, z - 0.22), (x + 0.05, -0.78, z - 0.34), (x - 0.02, -0.76, z - 0.44)], 0.018, m("cloth", "#c8a870", 0.9), "Torso", seg=6)
        b.sphere((x - 0.02, -0.76, z - 0.46), 0.035, m("glow", "#ffb030", 0.3), "Torso", seg=8)
    strap(b, [(-1.0, -0.64, 2.90), (0.0, -0.665, 3.38), (1.0, -0.62, 3.88)], 0.13, blk)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        if s > 0:
            b.box((x, 0, 3.30), (1.08, 1.08, 1.44), sil, arm, bevel=0.15, seg=4)
            for i in range(7):
                b.box((x, 0, 2.72 + 0.18 * i), (1.10, 1.10, 0.018), m("vinyl", "#8a8e98", 0.4), arm, bevel=0.004)
            b.box((x, 0, 2.56), (1.15, 1.15, 0.24), hot, arm, bevel=0.07)
            b.box((x, 0, 2.30), (0.94, 0.94, 0.5), blk, arm, bevel=0.08)
        else:
            b.box((x, 0, 3.0), (0.94, 0.94, 1.9), skin, arm, bevel=0.08)
            b.box((x, 0, 3.76), (1.10, 1.10, 0.52), sil, arm, bevel=0.14, seg=4)
            b.box((x, 0, 3.48), (1.13, 1.13, 0.10), m("plain", "#2a1a14", 0.95), arm, bevel=0.03)
            b.box((x, 0, 2.55), (1.02, 1.02, 0.66), blk, arm, bevel=0.06)
            for k in range(3):                                                       # the launcher: three drain pipes
                b.cyl((x - 0.28 + 0.28 * k, -0.60, 2.62), 0.14, 0.82, metal("#b87a3c", 0.4), arm, seg=18)
                b.cyl((x - 0.28 + 0.28 * k, -0.60, 2.20), 0.165, 0.10, metal(BRASS), arm, seg=18)
                b.cyl((x - 0.28 + 0.28 * k, -0.60, 2.145), 0.10, 0.02, m("glow", "#ff7a2a", 0.4), arm, seg=16)
        b.box((0.5 * s, 0, 1.32), (1.02, 1.03, 1.36), m("canvas", "#26222e", 0.95), leg, bevel=0.08)
        C.star(b, (0.5 * s, -0.56, 1.28), 0.30, m("cloth", "#ffc02a", 0.85), leg)
        b.box((0.5 * s, 0, 1.0), (1.05, 1.06, 0.05), hot, leg, bevel=0.01)
    F.belt(b, blk, gold, z=2.16, h=0.22)
    C.boots(b, "#8a1c1c", trim="#ffc02a", top=0.92)
    C.hands(b, skin)


def ruby(b, skin, rig=None):
    """Ruby: a raincoat cape made of eight umbrella panels, see-through pink hem, tights with drops, book bag, big boots."""
    F.belt(b, m("leather", "#5a2440", 0.5), metal(BRASS), z=2.14, h=0.20, pouches=False)
    b.box((0, 0, 3.0), (2.0, 1.02, 2.0), m("knit", "#d4c2b4", 0.95), "Torso", bevel=0.10)
    C.ribs(b, m("knit", "#d4c2b4", 0.95), "Torso", 0, 2.14, 2.02, 1.04, 0.2, 24)
    sh = [m("vinyl", c, 0.25) for c in ("#ff5a92", "#e8a8bc")]
    nk = 8
    for i in range(nk):                                                              # the panels: each one sags between its two ribs
        a0, a1 = 2 * PI * i / nk, 2 * PI * (i + 1) / nk

        def panel(u, v, a0=a0, a1=a1):
            a = a0 + (a1 - a0) * u
            q = (abs(math.cos(a)) ** 3.2 + abs(math.sin(a)) ** 3.2) ** (-1 / 3.2)
            r = 0.55 + 0.62 * v ** 0.75
            sag = 0.16 * math.sin(PI * u) * v
            return (math.sin(a) * q * r * 1.72 * (0.62 + 0.38 * v), -math.cos(a) * q * (r * 0.92) * 0.98, 4.10 - 1.20 * v ** 1.5 + sag)
        F.sheet(b, panel, 12, 12, sh[i % 2], "Torso", th=0.035)
        P = [panel(0, v) for v in np.linspace(0, 1, 14)]
        Z.tube(b, [(x, y, z + 0.03) for x, y, z in P], 0.028, metal("#c8ccd0"), "Torso", seg=6)
        b.sphere(P[-1], 0.075, metal(BRASS), "Torso", seg=12)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 2.95), (0.98, 0.98, 1.9), m("knit", "#d4c2b4", 0.95), arm, bevel=0.12)
        for k in range(5):
            b.box((x, 0, 2.36 + 0.26 * k), (1.0, 1.0, 0.11), m("knit", "#ff5a92", 0.95), arm, bevel=0.03)
        b.box((0.5 * s, 0, 1.25), (0.96, 0.97, 1.5), m("knit", "#4a3a6a", 0.95), leg, bevel=0.08)
        for k in range(5):                                                           # drops
            px, pz = 0.5 * s + (-0.28 + 0.28 * (k % 3)), 1.78 - 0.20 * k
            b.sphere((px, -0.49, pz), 0.065, m("gloss", "#9ad8ff", 0.2), leg, scale=(1, 0.35, 1.3), seg=10)
        b.box((0.5 * s, 0, 0.62), (1.06, 1.08, 0.92), m("vinyl", "#ff5a92", 0.22), leg, bevel=0.14, seg=4)
        b.sphere((0.5 * s, -0.42, 0.27), 0.50, m("vinyl", "#ff5a92", 0.22), leg, scale=(1.04, 0.70, 0.62), seg=20)
        b.box((0.5 * s, 0, 1.06), (1.13, 1.15, 0.16), m("vinyl", "#e8a8bc", 0.25), leg, bevel=0.05)
        b.box((0.5 * s, -0.08, 0.06), (1.10, 1.34, 0.13), m("plain", "#c8bca0", 0.7), leg, bevel=0.04)
    F.skirt(b, "#4a3a6a", 2.12, 1.42, x=0.56, y=0.56, flare=0.22, kind="cloth", hem="#ff5a92")
    C.hands(b, skin)


def pim(b, skin, rig=None):
    """Mr. Pim: striped pyjamas, a dressing gown made of a checked kitchen cloth, two toast slots in his chest pocket, a napkin, egg slippers, a belt of butter knives."""
    pj, st = m("canvas", "#a8c8e0", 0.95), m("canvas", "#ccccc0", 0.95)
    gown, dk, cr = m("canvas", "#e8c23a", 0.95), m("canvas", "#c8742c", 0.95), m("canvas", "#d6c8a4", 0.95)
    b.box((0, 0, 3.0), (1.98, 1.0, 2.0), pj, "Torso", bevel=0.08)
    b.sphere((0, -0.34, 2.72), 0.78, pj, "Torso", scale=(1.02, 0.58, 0.95), seg=24)
    for k in range(5):
        b.box((-0.40 + 0.20 * k, -0.50, 3.45), (0.07, 0.03, 1.0), st, "Torso", bevel=0.01)
    for s, arm, leg in SIDES:
        b.box((0.80 * s, 0, 3.0), (0.56, 1.18, 2.06), gown, "Torso", bevel=0.10, seg=4)
        b.box((0.52 * s, -0.60, 3.42), (0.20, 0.10, 1.10), cr, "Torso", bevel=0.05, rot=(0, 0.20 * s, 0))
        x = 1.5 * s
        b.box((x, 0, 3.16), (1.12, 1.12, 1.68), gown, arm, bevel=0.15, seg=4)
        b.box((x, 0, 2.38), (1.20, 1.20, 0.26), cr, arm, bevel=0.07)
        b.box((x, 0, 2.18), (0.92, 0.92, 0.3), pj, arm, bevel=0.06)
        for y in (-1, 1):                                                            # checks
            for i in range(3):
                b.box((x - 0.34 + 0.34 * i, y * 0.565, 3.18), (0.09, 0.02, 1.50), dk, arm, bevel=0.005)
            for i in range(4):
                b.box((x, y * 0.568, 2.66 + 0.36 * i), (1.0, 0.02, 0.09), dk, arm, bevel=0.005)
        for i in range(5):
            b.box((0.80 * s, -0.60, 2.16 + 0.42 * i), (0.52, 0.02, 0.08), dk, "Torso", bevel=0.005)
            b.box((0.80 * s, 0.60, 2.16 + 0.42 * i), (0.52, 0.02, 0.08), dk, "Torso", bevel=0.005)
        b.box((0.5 * s, 0, 1.20), (0.98, 1.0, 1.6), pj, leg, bevel=0.07)
        for i in range(4):
            b.box((0.5 * s - 0.33 + 0.22 * i, -0.505, 1.20), (0.07, 0.03, 1.5), st, leg, bevel=0.01)
        b.box((0.5 * s, -0.10, 0.20), (1.06, 1.30, 0.34), m("plain", "#d0c8b8", 0.9), leg, bevel=0.15, seg=4)   # egg slippers
        b.sphere((0.5 * s, -0.36, 0.38), 0.27, m("gloss", "#ffb82a", 0.25), leg, scale=(1, 1, 0.55), seg=20)
    b.box((0, 0.56, 3.0), (1.3, 0.12, 2.04), gown, "Torso", bevel=0.05)
    F.skirt(b, "#e8c23a", 2.10, 0.92, x=0.56, y=0.58, flare=0.14, hem="#d6c8a4", kind="canvas", gap=True)
    b.box((0.66, -0.66, 3.12), (0.66, 0.16, 0.44), metal("#c8ccd0", 0.25), "Torso", bevel=0.06)                  # a toaster as a breast pocket
    for k in range(2):
        b.box((0.66, -0.63 - 0.075 * k, 3.42), (0.46, 0.055, 0.36), m("bread", "#c88a3c", 0.9), "Torso", bevel=0.025)
        b.box((0.66, -0.63 - 0.075 * k, 3.42), (0.36, 0.062, 0.26), m("bread", "#f0d090", 0.9), "Torso", bevel=0.02)
    b.box((0.36, -0.76, 3.10), (0.05, 0.06, 0.14), m("plain", "#1c1a1a", 0.4), "Torso", bevel=0.01)
    b.box((0, 0, 2.16), (2.06, 1.24, 0.20), cr, "Torso", bevel=0.05)
    for i in range(4):
        b.box((-0.90 + 0.17 * i, -0.70, 2.02), (0.06, 0.03, 0.52), metal("#dfe3e8", 0.2), "Torso", bevel=0.01)
        b.box((-0.90 + 0.17 * i, -0.70, 2.34), (0.08, 0.06, 0.24), m("wood", "#6a3a20", 0.6), "Torso", bevel=0.02)
    b.box((0, -0.62, 3.80), (0.62, 0.05, 0.46), m("cloth", "#e84a3a", 0.9), "Torso", bevel=0.02, rot=(0.12, PI / 4, 0))
    C.hands(b, skin)


def plumber(b, skin, rig=None):
    """The plumber: a diving suit glued together from shower curtain and copper: pipes run over his shoulders into his gloves, gauges, rubber rings, a shower head on the shoulder, flippers."""
    teal, dk, cop, rb = m("vinyl", "#1e8a9a", 0.35), m("vinyl", "#0e4a5c", 0.4), metal("#c8743c", 0.32), m("vinyl", "#cfc298", 0.45)
    b.box((0, 0, 3.0), (2.08, 1.12, 2.02), teal, "Torso", bevel=0.12, seg=4)
    b.box((0, -0.575, 2.72), (1.24, 0.06, 1.30), dk, "Torso", bevel=0.05)
    for i in range(3):                                                               # waves printed on the curtain
        t = np.linspace(-0.96, 0.96, 50)
        for y in (-1, 1):
            Z.tube(b, np.stack([t, np.full(50, 0.57 * y if y > 0 else -0.60), 2.30 + 0.24 * i + 0.055 * np.sin(t * 11 + i)], -1), 0.032, rb, "Torso", seg=6)
    b.cyl((0, 0, 4.02), 0.86, 0.22, cop, "Torso", seg=40)                            # the helmet ring, no helmet
    bolts(b, [(math.sin(a) * 0.87, -math.cos(a) * 0.87, 4.03) for a in np.linspace(0, 2 * PI, 11)[:-1]], 0.06)
    for p, r, a in (((-0.50, -0.64, 3.36), 0.24, 0.8), ((0.16, -0.64, 3.42), 0.17, -0.6)):                      # gauges
        b.cyl(p, r, 0.13, cop, "Torso", rot=X90, seg=28)
        b.cyl((p[0], p[1] - 0.055, p[2]), r * 0.80, 0.04, m("gloss", "#fbf6e6", 0.2), "Torso", rot=X90, seg=26)
        b.box((p[0] + math.sin(a) * r * 0.3, p[1] - 0.085, p[2] + math.cos(a) * r * 0.3), (0.028, 0.02, r * 0.75), m("plain", "#d8302a", 0.5), "Torso", bevel=0.005, rot=(0, a, 0))
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.06, 1.06, 1.76), teal, arm, bevel=0.15, seg=4)
        for z in (2.60, 2.84, 3.52, 3.74):
            b.box((x, 0, z), (1.12, 1.12, 0.11), rb, arm, bevel=0.04)
        b.box((x, 0, 2.34), (1.16, 1.16, 0.24), cop, arm, bevel=0.06)
        b.box((x, 0, 2.10), (1.02, 1.02, 0.36), m("vinyl", "#f0a82c", 0.3), arm, bevel=0.14, seg=4)
        Z.tube(b, [(x + 0.10 * s, 0.50, 2.40), (x + 0.16 * s, 0.68, 2.9), (x + 0.10 * s, 0.70, 3.6), (x - 0.06 * s, 0.56, 4.10), (x - 0.10 * s, 0.10, 4.22)], 0.115, cop, arm, seg=12)   # pipes
        for p in ((x + 0.15 * s, 0.67, 2.86), (x + 0.10 * s, 0.70, 3.56)):
            b.cyl(p, 0.16, 0.12, metal(BRASS), arm, seg=18)
        b.box((0.5 * s, 0, 1.22), (1.02, 1.04, 1.56), teal, leg, bevel=0.10, seg=4)
        b.sphere((0.5 * s, -0.47, 1.22), 0.30, cop, leg, scale=(1, 0.5, 1), seg=18)
        b.box((0.5 * s, 0, 0.78), (1.09, 1.11, 0.13), rb, leg, bevel=0.04)
        b.box((0.5 * s, -0.02, 0.38), (1.02, 1.08, 0.60), m("vinyl", "#f0a82c", 0.3), leg, bevel=0.13, seg=4)

        def fin(u, v, s=s):
            return (0.5 * s + (u - 0.5) * (0.90 + 0.55 * v), -0.40 - 1.05 * v, 0.14 + 0.05 * abs(math.sin(u * PI * 3)) * v)
        F.sheet(b, fin, 18, 8, m("vinyl", "#f0a82c", 0.3), leg, th=0.09)
    hx, hz = 1.52, 4.20                                                              # shower head on the left shoulder
    Z.tube(b, [(hx - 0.1, 0.1, 4.15), (hx, 0.05, 4.62), (hx + 0.05, -0.22, 4.86), (hx + 0.05, -0.48, 4.80)], 0.075, cop, "LeftArm", seg=10)
    b.cyl((hx + 0.05, -0.60, 4.70), 0.30, 0.16, cop, "LeftArm", radius2=0.12, seg=26, rot=(0.9, 0, 0))
    b.box((0, 0, 2.16), (2.16, 1.20, 0.24), m("leather", "#3a2a1c", 0.5), "Torso", bevel=0.05)
    b.box((0.62, -0.70, 2.02), (0.11, 0.08, 0.62), metal("#d8302a", 0.5), "Torso", bevel=0.03, rot=(0, 0.1, 0))    # pipe wrench
    b.box((0.58, -0.70, 2.40), (0.34, 0.09, 0.18), metal(STEEL), "Torso", bevel=0.03)
    a = np.linspace(0, 2 * PI * 2.6, 70)                                              # a coil of hose at the hip
    Z.tube(b, np.stack([-0.72 + np.cos(a) * 0.27, -0.66 - 0.045 * a / (2 * PI), 1.98 + np.sin(a) * 0.27], -1), 0.055, m("vinyl", "#4ab04a", 0.35), "Torso", seg=8)


def prof(b, skin, rig=None):
    """The professor: a lab coat with burn holes and every colour of chemical on it, a knitted dinosaur jumper, test tubes in a bandolier, rubber gloves, a fossil on a cord, odd socks in sandals."""
    wh, sh = m("canvas", "#c4c0b2", 0.95), m("canvas", "#98948a", 0.95)
    jm, jl = m("knit", "#3a8a5a", 0.95), m("knit", "#f0d868", 0.95)
    b.box((0, 0, 3.0), (1.98, 1.0, 2.0), jm, "Torso", bevel=0.08)
    for k in range(5):                                                               # zigzag like a row of plates
        t = np.linspace(-0.45, 0.45, 9)
        Z.tube(b, np.stack([t, np.full(9, -0.515), 2.35 + 0.34 * k + 0.07 * (np.arange(9) % 2)], -1), 0.040, jl, "Torso", seg=6)
    for s, arm, leg in SIDES:
        b.box((0.80 * s, 0, 3.0), (0.60, 1.16, 2.06), wh, "Torso", bevel=0.08, seg=4)
        b.box((0.55 * s, -0.59, 3.50), (0.24, 0.08, 0.96), sh, "Torso", bevel=0.03, rot=(0, 0.24 * s, 0))
        x = 1.5 * s
        b.box((x, 0, 3.16), (1.10, 1.10, 1.72), wh, arm, bevel=0.13, seg=4)
        b.box((x, 0, 2.46), (1.16, 1.16, 0.26), sh, arm, bevel=0.07)
        b.box((x, 0, 2.16), (0.98, 0.98, 0.46), m("vinyl", "#ff8a2a", 0.3), arm, bevel=0.12, seg=4)
        b.box((x, 0, 2.36), (1.04, 1.04, 0.10), m("vinyl", "#ffb060", 0.3), arm, bevel=0.03)
        for i, (dx, dz, r, c) in enumerate(((-0.25, 3.50, 0.16, "#6adf3a"), (0.20, 3.10, 0.20, "#c05ae0"), (-0.10, 2.78, 0.12, "#3ab0f0"))):
            b.sphere((x + dx * s, -0.545, dz), r, m("gloss", c, 0.3), arm, scale=(1, 0.14, 1.2), seg=14)
            Z.tube(b, [(x + dx * s, -0.56, dz), (x + dx * s + 0.02, -0.565, dz - r * 2.0)], 0.035, m("gloss", c, 0.3), arm, seg=6)
        b.box((0.5 * s, 0, 1.20), (0.98, 1.0, 1.6), m("canvas", "#5a4a3a", 0.95), leg, bevel=0.07)
        b.box((0.5 * s, 0, 0.50), (0.88, 0.90, 0.5), m("knit", ("#e84a5a", "#4a8ae8")[s > 0], 0.95), leg, bevel=0.10)
        b.sphere((0.5 * s, -0.36, 0.26), 0.44, m("knit", ("#e84a5a", "#4a8ae8")[s > 0], 0.95), leg, scale=(0.95, 0.72, 0.5), seg=16)
        b.box((0.5 * s, -0.08, 0.07), (1.04, 1.30, 0.14), m("leather", "#6a4424", 0.6), leg, bevel=0.04)
        for q in (-0.48, -0.16):
            b.box((0.5 * s, q, 0.42), (1.0, 0.16, 0.10), m("leather", "#6a4424", 0.6), leg, bevel=0.03)
    F.skirt(b, "#c4c0b2", 2.10, 0.66, x=0.57, y=0.59, flare=0.16, hem="#98948a", kind="canvas", gap=True)
    b.box((0, 0.55, 3.0), (1.3, 0.10, 2.0), wh, "Torso", bevel=0.05)
    for x, z, r in ((0.84, 2.52, 0.12), (-0.90, 2.90, 0.09), (-0.74, 2.40, 0.14)):   # burn holes
        b.sphere((x, -0.585, z), r * 1.3, m("plain", "#5a3a20", 0.95), "Torso", scale=(1, 0.10, 1), seg=14)
        b.sphere((x, -0.592, z), r, m("plain", "#16110e", 0.95), "Torso", scale=(1, 0.12, 1), seg=14)
    strap(b, [(-0.98, -0.64, 3.86), (0.0, -0.67, 3.20), (0.98, -0.63, 2.52)], 0.15, m("leather", "#6a3a20", 0.5))
    for k in range(6):
        u = (k + 0.5) / 6
        x, z = -0.90 + 1.80 * u, 3.80 - 1.24 * u
        c = ("#6adf3a", "#ff5ab0", "#3ab0f0", "#ffc02a", "#c05ae0", "#ff6a2a")[k]
        b.cyl((x, -0.78, z), 0.082, 0.42, m("gloss", c, 0.12), "Torso", seg=16)
        b.sphere((x, -0.78, z - 0.21), 0.082, m("gloss", c, 0.12), "Torso", seg=14)
        b.cyl((x, -0.78, z + 0.25), 0.085, 0.10, m("canvas", "#c89a64", 0.9), "Torso", seg=14)
    t = np.linspace(-1.6, 1.6, 24)                                                   # the fossil
    Z.tube(b, np.stack([np.sin(t) * 0.42, -0.66 - 0.05 * np.cos(t), 3.52 + 0.48 * (1 - np.cos(t))], -1), 0.022, m("leather", "#3a2418", 0.6), "Torso", seg=6)
    a = np.linspace(0, 11, 60)
    Z.tube(b, np.stack([np.cos(a) * 0.016 * a, np.full(60, -0.74), 3.44 + np.sin(a) * 0.016 * a], -1), lambda u: 0.02 + 0.045 * u, m("plain", "#c8b088", 0.8), "Torso", seg=8)
    gr = metal(BRASS)                                                                # goggles pushed up on the forehead
    for s in (1, -1):
        b.cyl((0.25 * s, -0.70, 5.06), 0.20, 0.16, gr, "Head", rot=X90, seg=26)
        b.cyl((0.25 * s, -0.775, 5.06), 0.155, 0.03, m("gloss", "#5ae08a", 0.05), "Head", rot=X90, seg=24)
    t = np.linspace(0.55, 2 * PI - 0.55, 40)
    Z.tube(b, np.stack([np.sin(t) * 0.70, -np.cos(t) * 0.70, np.full(40, 5.04)], -1), 0.06, m("leather", "#3a2418", 0.6), "Head", seg=6)


def moustache(b, mt, k=1.0, z=4.50):
    for s in (1, -1):
        for j in range(5):
            Z.tube(b, [(0.01 * s, -0.69, z - 0.02 * j), (0.20 * s, -0.79 + 0.015 * j, z - 0.01 - 0.045 * j), (0.42 * s * k, -0.74 + 0.02 * j, z - 0.07 - 0.035 * j), (0.62 * s * k, -0.56, z - 0.02 - 0.02 * j), (0.70 * s * k, -0.48, z + 0.10 - 0.02 * j)],
                   lambda t: 0.070 * (1 - 0.75 * t) + 0.008, mt, "Head", seg=8)


def medals(b, pts, bone="Torso"):
    cols = ("#8a2430", "#2c4a7a", "#3a6a3a", "#a8762a")
    for i, (x, z) in enumerate(pts):
        b.box((x, -0.63, z), (0.15, 0.04, 0.22), m("cloth", cols[i % 4], 0.9), bone, bevel=0.01, seg=1)
        b.cyl((x, -0.65, z - 0.20), 0.10, 0.05, metal(BRASS), bone, rot=X90, seg=18)
        b.sphere((x, -0.68, z - 0.20), 0.05, metal("#a87828"), bone, scale=(1, 0.4, 1), seg=10)


def zigzag(b, mt, bone, cx, hw, hd, z, ln, n, seed):
    """a torn hem: ragged strips that hang round a box"""
    rn = np.random.default_rng(seed)
    P = []
    for i in range(n):
        u = 4 * i / n
        q, f = int(u), u - int(u)
        x, y = ((-hw + 2 * hw * f, -hd), (hw, -hd + 2 * hd * f), (hw - 2 * hw * f, hd), (-hw, hd - 2 * hd * f))[q]
        P.append((x, y))
    for i in range(n):
        (x0, y0), (x1, y1) = P[i], P[(i + 1) % n]
        l_, sh = ln * rn.uniform(0.35, 1.25), rn.uniform(0.25, 0.75)
        F.sheet(b, lambda u, v, x0=x0, y0=y0, x1=x1, y1=y1, l_=l_, sh=sh: (cx + (x0 + (x1 - x0) * (u + (sh - u) * v)) * (1 + 0.03 * v), (y0 + (y1 - y0) * (u + (sh - u) * v)) * (1 + 0.03 * v), z + 0.06 - (l_ + 0.06) * v), 3, 5, mt, bone, th=0.03)


def grim(b, skin, rig=None, zombie=False):
    """General Grim: a long steel-grey coat, black gloves and boots, a peaked cap, rows of medals, a mustache like two brushes. As a zombie: the same coat, far too small and in rags."""
    g0 = "#4a525e" if not zombie else "#3c4248"
    ct, dk, bk, rd, go = m("canvas", g0, 0.95), m("canvas", "#2a2f38", 0.95), m("leather", "#16151a", 0.45), m("cloth", "#7a1e22" if not zombie else "#571a1c", 0.85), metal(BRASS if not zombie else "#9a7a3a", 0.35 if not zombie else 0.5)
    b.box((0, 0, 3.0), (2.08, 1.12, 2.02), ct, "Torso", bevel=0.08, seg=4)
    b.box((0, -0.575, 3.0), (0.10, 0.05, 2.0), dk, "Torso", bevel=0.01)
    for s, arm, leg in SIDES:
        for k in range(4):
            if zombie and (k, s) in ((1, 1), (3, -1), (0, -1)):
                continue
            b.cyl((0.24 * s, -0.59, 2.44 + 0.42 * k), 0.075, 0.07, go, "Torso", rot=X90, seg=18)
        b.box((0.34 * s, -0.55, 3.98), (0.52, 0.20, 0.30), rd, "Torso", bevel=0.05, rot=(0.15, 0.25 * s, 0))    # collar
        x = 1.5 * s
        if not zombie:
            b.box((x, 0, 3.14), (1.08, 1.08, 1.76), ct, arm, bevel=0.12, seg=4)
            b.box((x, 0, 2.44), (1.15, 1.15, 0.34), rd, arm, bevel=0.05)
            b.box((x, 0, 2.15), (1.0, 1.0, 0.40), bk, arm, bevel=0.12, seg=4)
            b.box((0.5 * s, 0, 1.2), (1.0, 1.02, 1.6), dk, leg, bevel=0.06)
        b.box((x * 0.96, 0, 4.03), (1.08, 0.98, 0.11), go, arm, bevel=0.04)
        for i in range(15):
            a = i / 14 * PI
            if zombie and (i * 7 + (s > 0)) % 3 == 0:
                continue
            Z.tube(b, [(x * 0.96 + 0.54 * s * math.sin(a), -0.50 * math.cos(a), 4.02), (x * 0.96 + 0.60 * s * math.sin(a), -0.55 * math.cos(a), 3.76)], 0.040, go, arm, seg=6)
    medals(b, [(0.52, 3.56), (0.74, 3.56), (0.96, 3.56), (0.52, 3.10), (0.74, 3.10)] if not zombie else [(0.52, 3.56), (0.96, 3.50), (0.74, 3.08)])
    b.box((0, 0, 2.18), (2.14, 1.20, 0.24), bk, "Torso", bevel=0.05)
    b.box((0, -0.62, 2.18), (0.42, 0.06, 0.32), go, "Torso", bevel=0.03)
    Z.tube(b, [(-0.95, -0.62, 2.30), (-0.20, -0.655, 3.00), (0.55, -0.60, 3.98)], 0.085, bk, "Torso", seg=8, flat=0.4)
    if not zombie:
        F.skirt(b, g0, 2.10, 0.66, x=0.57, y=0.58, flare=0.16, kind="canvas", gap=True)
        C.boots(b, "#16151a", top=1.10)
        cap(b, 0.0)


def cap(b, tilt):
    """the peaked officer's cap"""
    cl, bk, go = m("canvas", "#3c434e", 0.95), m("leather", "#121116", 0.3), metal(BRASS)
    b.cyl((0, 0, 5.16), 0.74, 0.30, m("cloth", "#7a1e22", 0.85), "Head", seg=44)
    b.cyl((0, 0.0, 5.42), 0.98, 0.26, cl, "Head", radius2=0.90, seg=44)
    b.sphere((0, 0, 5.52), 0.92, cl, "Head", scale=(1, 1, 0.20), seg=36)
    b.cyl((0, 0, 5.29), 0.76, 0.06, cl, "Head", radius2=0.98, seg=44)
    F.sheet(b, lambda u, v: (math.sin((u - 0.5) * 2.1) * (0.72 + 0.34 * v), -math.cos((u - 0.5) * 2.1) * (0.72 + 0.34 * v), 5.06 - 0.16 * v * math.cos((u - 0.5) * 1.6)), 20, 6, bk, "Head", th=0.05)
    Z.tube(b, [(math.sin(a) * 0.76, -math.cos(a) * 0.76, 5.11) for a in np.linspace(-1.1, 1.1, 24)], 0.035, go, "Head", seg=6)
    C.star(b, (0, -0.95, 5.42), 0.15, go, "Head")


def zgrim(b, skin, rig=None, mutant=False):
    """The General after the green stuff: grey-green skin, the coat torn open over his ribs and burst at the sleeves, veins that glow, mold that spreads. Serious, no blood."""
    grim(b, skin, rig, zombie=True)
    ct, dk = m("canvas", "#3c4248", 0.95), m("canvas", "#22262c", 0.95)
    deep, gl, mold, fuzz = m("plain", "#3e5038", 0.8), m("glow", "#8aff3a", 0.4), m("plain", "#2c5a52", 0.95), m("plain", "#9aa890", 0.95)
    rn = np.random.default_rng(12)
    zigzag(b, ct, "Torso", 0, 1.05, 0.57, 2.06, 0.55, 22, 4)

    def veins(bone, x0, z0, z1, y, n, wd):
        for i in range(n):
            t = np.linspace(0, 1, 16)
            x = x0 + wd * ((i + 0.5) / n - 0.5) + 0.10 * np.sin(t * rn.uniform(5, 9) + i * 2) + 0.05 * np.sin(t * 17 + i)
            e = z0 + (z1 - z0) * rn.uniform(0.65, 1.0)
            Z.tube(b, np.stack([x, np.full(16, y), z0 + (e - z0) * t], -1), lambda u: 0.030 * (1 - 0.75 * u) + 0.006, gl, bone, seg=6)
            k = 6
            Z.tube(b, [(x[k], y, z0 + (e - z0) * t[k]), (x[k] + 0.12 * (-1) ** i, y, z0 + (e - z0) * t[k + 3]), (x[k] + 0.16 * (-1) ** i, y, z0 + (e - z0) * t[k + 6])], lambda u: 0.018 * (1 - 0.7 * u) + 0.004, gl, bone, seg=6)
    # the coat is torn open on his right side: skin, ribs, light between them
    b.box((-0.58, -0.545, 2.98), (0.66, 0.10, 1.10), skin, "Torso", bevel=0.04)
    for k in range(4):
        z = 3.38 - 0.25 * k
        Z.tube(b, [(-0.90, -0.60, z + 0.03), (-0.66, -0.645, z), (-0.36, -0.635, z - 0.09)], 0.055, m("plain", "#aab08c", 0.7), "Torso", seg=8)
        if k < 3:
            b.box((-0.62, -0.600, z - 0.13), (0.46, 0.02, 0.05), gl, "Torso", bevel=0.01, rot=(0, 0.2, 0))
    for i in range(16):                                                               # ragged edge of the hole
        a = 2 * PI * i / 16
        c, q = math.cos(a), math.sin(a)
        p = np.array([-0.58 + 0.37 * np.sign(c) * abs(c) ** 0.4, -0.615, 2.98 + 0.60 * np.sign(q) * abs(q) ** 0.4])
        b.box(tuple(p), (0.16 + 0.10 * rn.random(), 0.035, 0.13), ct, "Torso", bevel=0.01, rot=(0, rn.uniform(-0.9, 0.9), 0))
    for s, arm, leg in SIDES:
        x = 1.5 * s
        big = mutant and s < 0
        b.box((x, 0, 3.56), (1.10, 1.10, 0.96), ct, arm, bevel=0.10, seg=4)
        zigzag(b, ct, arm, x, 0.55, 0.55, 3.12, 0.50, 16, 5 + s)
        if not big:
            b.box((x, 0, 2.75), (0.92, 0.92, 1.5), skin, arm, bevel=0.08, seg=4)
            veins(arm, x, 3.0, 2.15, -0.475, 3, 0.6)
            for k in range(4):                                                        # blocky fingers
                b.box((x - 0.34 + 0.225 * k, -0.06, 1.86), (0.19, 0.62, 0.42), skin, arm, bevel=0.05)
                b.cyl((x - 0.34 + 0.225 * k, -0.30, 1.60), 0.065, 0.24, m("plain", "#2a2a20", 0.5), arm, radius2=0.0, seg=10, rot=(PI, 0, 0))
        else:                                                                        # the arm that kept growing
            b.box((x - 0.16, 0, 3.10), (1.34, 1.30, 0.9), skin, arm, bevel=0.20, seg=4)
            b.box((x - 0.30, -0.06, 2.15), (1.66, 1.58, 1.50), skin, arm, bevel=0.26, seg=4)
            b.box((x - 0.34, -0.12, 1.22), (1.76, 1.60, 0.70), deep, arm, bevel=0.22, seg=4)
            for k in range(4):
                b.box((x - 0.94 + 0.40 * k, -0.34, 0.72), (0.34, 0.80, 0.72), skin, arm, bevel=0.09)
                b.cyl((x - 0.94 + 0.40 * k, -0.56, 0.24), 0.13, 0.46, m("plain", "#2a2a20", 0.5), arm, radius2=0.0, seg=10, rot=(PI + 0.2, 0, 0))
            veins(arm, x - 0.30, 2.95, 1.35, -0.875, 5, 1.3)
            for k, (dx, y, z, h, r) in enumerate(((-0.10, 0.10, 3.95, 0.95, 0.24), (-0.55, 0.0, 3.62, 1.05, 0.26), (-0.95, 0.10, 3.00, 0.80, 0.22), (-0.50, 0.42, 3.60, 0.75, 0.20), (-1.12, 0.05, 2.45, 0.60, 0.18))):   # crystals of the green stuff
                d = np.array([-0.55 - 0.2 * k, 0.15, 1.0])
                d = d / np.linalg.norm(d)
                ry = math.atan2(d[0], d[2])
                b.cyl((x + dx + d[0] * h * 0.4, y, z + d[2] * h * 0.4), r, h, m("glow", "#5ae03a", 0.3), arm, radius2=0.02, seg=6, rot=(0, ry, 0), smooth=False)
        b.box((0.5 * s, 0, 1.52), (1.0, 1.02, 1.0), dk, leg, bevel=0.06)
        zigzag(b, dk, leg, 0.5 * s, 0.50, 0.51, 1.06, 0.42, 14, 9 + s)
        b.box((0.5 * s, 0, 0.72), (0.88, 0.90, 1.2), skin, leg, bevel=0.07)
        veins(leg, 0.5 * s, 1.0, 0.35, -0.465, 2, 0.5)
        b.box((0.5 * s, -0.10, 0.20), (1.02, 1.20, 0.40), m("leather", "#16151a", 0.6), leg, bevel=0.10, seg=4)
        for k in range(3):
            b.box((0.5 * s - 0.26 + 0.26 * k, -0.70, 0.16), (0.22, 0.22, 0.24), skin, leg, bevel=0.06)
    # mold: clusters of small dark blotches that spread over the skin and the coat
    for bone, c0, n_, sp in (("Head", 0.55, 11, 0.30), ("Head", -1.15, 9, 0.28), ("Torso", (0.62, 2.60), 9, 0.20), ("Torso", (-0.15, 3.72), 7, 0.14), ("LeftArm", (1.70, 2.62), 8, 0.20)):
        for i in range(n_):
            r = rn.uniform(0.025, 0.085)
            dx, dz = rn.normal(0, sp, 2)
            if bone == "Head":
                an, z = c0 + dx * 1.2, 4.72 + (0.28 if c0 > 0 else -0.18) + dz * 0.7
                z = min(5.10, max(4.15, z))
                p, rz = (math.sin(an) * 0.655, -math.cos(an) * 0.655, z), an
            else:
                p, rz = (c0[0] + dx, -0.57 if bone == "Torso" else -0.465, c0[1] + dz), 0
            b.sphere(p, r, mold if i % 3 else deep, bone, scale=(1, 0.18, rn.uniform(0.7, 1.1)), rot=(0, 0, rz), seg=12)
    for p, r, rx in (((1.35, 0.1, 4.16), 0.20, 0.2), ((1.66, -0.12, 4.12), 0.14, 0.5), ((1.10, -0.25, 4.10), 0.11, 0)):    # a few small grey mushrooms
        b.cyl((p[0], p[1], p[2]), r * 0.35, r * 1.8, m("plain", "#b0a890", 0.9), "LeftArm", seg=12)
        b.sphere((p[0], p[1], p[2] + r * 0.9), r, m("plain", "#6a5a4c", 0.7), "LeftArm", scale=(1, 1, 0.7), cut_below=-0.05, seg=18)


def zgrim2(b, skin, rig=None):
    zgrim(b, skin, rig, mutant=True)


def anime_officer(h):
    """The General: short grey hair, combed back under the cap."""
    line = H.hairline(0.44, 0.0, -0.36)
    h.cap(line, off=0.04)
    H.sides(h, 0.10, line, w=0.32, sw=0.25)
    short_back(h, line, 0.6)
    for az in (-0.8, -0.4, 0.0, 0.4, 0.8):
        h.over(az, 0.56, 0.05, 0.05, 0.06, lift=0.05, w=0.34)


def anime_rotten(h):
    """The same hair a second later: thin wet strands over a bald crown."""
    line = H.hairline(0.10, -0.05, -0.40)
    for i in range(15):
        az = 1.0 + (2 * PI - 2.0) * i / 14
        az = az - 2 * PI if az > PI else az
        h.over(az, 0.42 + 0.06 * (i % 2), H.z_to_s(-0.42 - 0.22 * (i % 3)), 0.05, 0.05, lift=0.03, flick=0.08, w=0.24)
    for a, b_, z in ((-0.5, -0.75, 0.10), (-0.2, -0.30, 0.02), (0.45, 0.62, 0.16)):
        h.bangs(((a, b_, z, 0.13),), s0=0.05, off=0.05)
    for az in (0.4, 1.6, 2.7, -0.9, -2.0):
        h.over(az, 0.08, 0.60, 0.03, 0.04, lift=0.02, w=0.13)


H.STYLES.update(anime_officer=anime_officer, anime_rotten=anime_rotten)


# ---------- the town in the bunker ----------
def overall(b, skin, col, shirt_, pcol, belt_="#4a3222", hat=None, kid=False):
    ov, sh = m("denim", col, 0.95), m("knit", shirt_, 0.95)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), sh, "Torso", bevel=0.08)
    b.box((0, 0, 2.62), (2.06, 1.07, 1.26), ov, "Torso", bevel=0.07)
    b.box((0, -0.54, 3.34), (1.24, 0.08, 0.62), ov, "Torso", bevel=0.03)
    for s in (1, -1):
        b.box((0.50 * s, -0.56, 3.76), (0.20, 0.08, 0.56), ov, "Torso", bevel=0.02)
        b.box((0.50 * s, 0.53, 3.50), (0.20, 0.08, 1.0), ov, "Torso", bevel=0.02)
        b.cyl((0.50 * s, -0.61, 3.56), 0.08, 0.04, metal(BRASS), "Torso", rot=X90, seg=14)
    patch(b, (-0.52, -0.56, 2.62), (0.46, 0.42), pcol, rot=0.12)
    b.box((0, 0, 2.12), (2.10, 1.12, 0.16), m("leather", belt_, 0.5), "Torso", bevel=0.04)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.10), (1.03, 1.03, 1.72), sh, arm, bevel=0.12, seg=4)
        b.box((x, 0, 2.32), (1.09, 1.09, 0.20), m("knit", pcol, 0.95), arm, bevel=0.06)
        b.box((0.5 * s, 0, 1.2), (1.0, 1.02, 1.62), ov, leg, bevel=0.06)
        b.box((0.5 * s, 0, 0.50), (1.05, 1.07, 0.18), m("denim", shirt_, 0.95), leg, bevel=0.05)
    patch(b, (0.5, -0.54, 1.30), (0.42, 0.42), shirt_, "LeftLeg", rot=-0.1)
    C.boots(b, belt_, top=0.5)
    if hat:                                                                          # a helmet with a lamp
        b.sphere((0, 0, 5.02), 0.78, m("gloss", hat, 0.4), "Head", scale=(1, 1.04, 0.72), cut_below=-0.02, seg=28)
        b.cyl((0, 0, 5.02), 0.86, 0.07, m("gloss", hat, 0.4), "Head", seg=30)
        b.cyl((0, -0.80, 5.26), 0.17, 0.16, metal(STEEL), "Head", rot=X90, seg=18)
        b.cyl((0, -0.89, 5.26), 0.13, 0.03, m("glow", "#ffe0a0", 0.3), "Head", rot=X90, seg=16)
    C.hands(b, skin)


def folka(b, skin, rig=None):
    overall(b, skin, "#4a5a72", "#a8703a", "#c8a03c", hat="#c8901c")


def folkb(b, skin, rig=None):
    """a dress sewn from a striped curtain, a carpet shawl"""
    dr, st = m("canvas", "#7a4a6a", 0.95), m("canvas", "#c89a5a", 0.95)
    b.box((0, 0, 3.0), (2.0, 1.02, 2.0), dr, "Torso", bevel=0.09)
    F.skirt(b, "#7a4a6a", 2.12, 0.80, x=0.58, y=0.58, flare=0.24, hem="#c89a5a", kind="canvas")
    for k in range(5):
        b.box((-0.76 + 0.38 * k, -0.525, 3.0), (0.10, 0.03, 1.9), st, "Torso", bevel=0.01)
    b.box((0, 0, 3.74), (2.16, 1.18, 0.62), m("knit", "#3a7a6a", 0.95), "Torso", bevel=0.12, seg=4)
    knob(b, (0, -0.62, 3.62), 0.11)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.06), (1.04, 1.04, 1.80), dr, arm, bevel=0.13, seg=4)
        b.box((x, 0, 3.80), (1.12, 1.14, 0.46), m("knit", "#3a7a6a", 0.95), arm, bevel=0.10)
        b.box((x, 0, 2.28), (1.10, 1.10, 0.22), st, arm, bevel=0.06)
        b.box((0.5 * s, 0, 1.0), (0.94, 0.96, 1.5), m("knit", "#c8b89a", 0.95), leg, bevel=0.07)
    C.boots(b, "#5a3422", top=0.7)
    C.hands(b, skin)


def folkc(b, skin, rig=None):
    overall(b, skin, "#8a5a34", "#4a8a7a", "#c85a4a")


def uncle(b, skin, rig=None):
    """Benny's uncle, who painted the sky: a smock full of sky blue, a brush behind the belt, a beret, a beard-free friendly face."""
    sm, bl = m("canvas", "#c8b896", 0.95), m("gloss", "#4aa0e0", 0.4)
    b.box((0, 0, 3.0), (2.10, 1.12, 2.02), sm, "Torso", bevel=0.10, seg=4)
    F.skirt(b, "#c8b896", 2.10, 1.15, x=0.58, y=0.59, flare=0.16, kind="canvas")
    rn = np.random.default_rng(3)
    for i in range(16):
        c = ("#4aa0e0", "#f0c83a", "#d0c8b8")[i % 3 if i % 4 else 0]
        x, z, r = rn.uniform(-0.9, 0.9), rn.uniform(2.2, 3.8), rn.uniform(0.05, 0.16)
        b.sphere((x, -0.565, z), r, m("gloss", c, 0.4), "Torso", scale=(1, 0.16, rn.uniform(0.8, 1.5)), seg=12)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.10), (1.10, 1.10, 1.75), sm, arm, bevel=0.15, seg=4)
        b.box((x, 0, 2.28), (1.02, 1.02, 0.3), bl, arm, bevel=0.08)
        b.sphere((x - 0.1, -0.55, 3.1), 0.16, bl, arm, scale=(1, 0.16, 1.4), seg=12)
        b.box((0.5 * s, 0, 1.2), (1.0, 1.0, 1.6), m("denim", "#3a4a6a", 0.95), leg, bevel=0.06)
    b.cyl((0.1, 0.05, 5.26), 0.84, 0.20, m("knit", "#a8322c", 0.95), "Head", seg=30, rot=(0.12, 0.14, 0))
    b.sphere((0.16, 0.05, 5.36), 0.12, m("knit", "#a8322c", 0.95), "Head", seg=12)
    C.boots(b, "#4a3222", top=0.6)
    C.hands(b, skin)


# ---------- ten thousand years of war: ours wear warm colours, theirs wear grey and the mustache ----------
def fur(b, skin, rig=None, c="#8a5a34", d="#5a3820", bones=True):
    f, k = m("knit", c, 0.98), m("knit", d, 0.98)
    b.box((0, 0, 3.0), (1.96, 0.98, 2.0), skin, "Torso", bevel=0.08)
    b.box((0.10, 0, 2.72), (2.12, 1.14, 1.50), f, "Torso", bevel=0.10, seg=4)
    Z.tube(b, [(-0.9, -0.56, 3.0), (0.2, -0.62, 3.6), (0.9, -0.50, 4.04)], 0.30, f, "Torso", seg=8, flat=0.4)
    Z.tube(b, [(-0.9, 0.56, 3.0), (0.2, 0.62, 3.6), (0.9, 0.50, 4.04)], 0.30, f, "Torso", seg=8, flat=0.4)
    zigzag(b, f, "Torso", 0, 1.06, 0.58, 2.06, 0.75, 20, 3)
    b.box((0, 0, 2.18), (2.16, 1.20, 0.16), m("leather", "#3a2416", 0.6), "Torso", bevel=0.04)
    if bones:
        for i in range(7):
            b.cyl((-0.54 + 0.18 * i, -0.66 - 0.03 * (3 - abs(i - 3)), 3.86 - 0.05 * (3 - abs(i - 3))), 0.045, 0.24, m("plain", "#c8b898", 0.7), "Torso", radius2=0.01, seg=8, rot=(PI, 0, 0))
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.0), (0.94, 0.94, 1.96), skin, arm, bevel=0.08)
        b.box((x, 0, 2.52), (1.03, 1.03, 0.36), k, arm, bevel=0.08)
        b.box((0.5 * s, 0, 1.1), (0.94, 0.96, 1.8), skin, leg, bevel=0.07)
        b.box((0.5 * s, -0.02, 0.48), (1.06, 1.12, 0.92), k, leg, bevel=0.12, seg=4)
        for z in (0.34, 0.62):
            b.box((0.5 * s, 0, z), (1.09, 1.15, 0.05), m("leather", "#3a2416", 0.6), leg, bevel=0.01)
    C.hands(b, skin)


def furg(b, skin, rig=None):
    fur(b, skin, rig, "#5a5e64", "#34373c", bones=False)


def knight(b, skin, rig=None, c="#c8862a", d="#8a2a20"):
    ml, cl, dk = metal("#8e949c", 0.42), m("canvas", c, 0.95), m("canvas", d, 0.95)
    b.box((0, 0, 3.0), (2.06, 1.08, 2.0), ml, "Torso", bevel=0.10, seg=4)
    b.box((0, -0.56, 2.86), (1.30, 0.07, 2.0), cl, "Torso", bevel=0.02)
    b.box((0, 0.56, 2.86), (1.30, 0.07, 2.0), cl, "Torso", bevel=0.02)
    b.box((0, -0.60, 3.10), (0.20, 0.03, 0.9), dk, "Torso", bevel=0.01)
    b.box((0, -0.60, 3.24), (0.72, 0.03, 0.20), dk, "Torso", bevel=0.01)
    F.skirt(b, c, 2.10, 1.15, x=0.56, y=0.57, flare=0.10, kind="canvas")
    b.box((0, 0, 2.16), (2.14, 1.18, 0.18), m("leather", "#3a2416", 0.5), "Torso", bevel=0.04)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 2.94), (1.0, 1.0, 1.6), ml, arm, bevel=0.10, seg=4)
        b.sphere((x, 0, 3.80), 0.66, ml, arm, scale=(1, 1, 0.6), cut_below=-0.1, seg=22)
        for z in (2.5, 2.9):
            b.box((x, 0, z), (1.05, 1.05, 0.06), metal("#5e646c"), arm, bevel=0.02)
        b.box((0.5 * s, 0, 1.1), (1.0, 1.02, 1.9), ml, leg, bevel=0.09)
        b.sphere((0.5 * s, -0.50, 1.16), 0.28, ml, leg, scale=(1, 0.5, 1), seg=16)
        b.box((0.5 * s, -0.10, 0.18), (1.02, 1.24, 0.36), metal("#6e747c"), leg, bevel=0.10)
    b.sphere((0, 0.02, 4.98), 0.80, ml, "Head", scale=(1, 1.04, 0.82), cut_below=-0.02, seg=30)
    b.box((0, -0.80, 4.84), (0.16, 0.10, 0.44), ml, "Head", bevel=0.03)
    b.cyl((0, 0.02, 4.97), 0.85, 0.10, metal("#5e646c"), "Head", seg=30)
    Z.tube(b, [(0, 0.1, 5.6), (0, 0.3, 6.0), (0, 0.8, 5.95), (0, 1.1, 5.5)], lambda t: 0.16 * (1 - 0.6 * t), m("knit", d, 0.95), "Head", seg=8)
    C.hands(b, skin)


def knightg(b, skin, rig=None):
    knight(b, skin, rig, "#4a525e", "#1e2026")


def soldier(b, skin, rig=None):
    """our leader in the last age: an old coat in warm brown, goggles on a leather cap"""
    ct, tr = m("canvas", "#a86a2c", 0.95), m("leather", "#3a2416", 0.5)
    b.box((0, 0, 3.0), (2.08, 1.12, 2.02), ct, "Torso", bevel=0.09, seg=4)
    F.skirt(b, "#a86a2c", 2.10, 0.95, x=0.57, y=0.58, flare=0.16, kind="canvas", gap=True)
    for k in range(4):
        for s in (1, -1):
            b.cyl((0.30 * s, -0.59, 2.44 + 0.40 * k), 0.07, 0.06, metal(BRASS), "Torso", rot=X90, seg=14)
    b.box((0, 0, 2.18), (2.14, 1.20, 0.22), tr, "Torso", bevel=0.05)
    b.box((0, 0, 4.02), (1.5, 1.2, 0.34), m("knit", "#c8a03c", 0.95), "Torso", bevel=0.12, seg=4)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.08), (1.07, 1.07, 1.76), ct, arm, bevel=0.13, seg=4)
        b.box((x, 0, 2.24), (1.10, 1.10, 0.36), tr, arm, bevel=0.07)
        b.box((0.5 * s, 0, 1.1), (1.0, 1.02, 1.8), m("canvas", "#5a4a34", 0.95), leg, bevel=0.06)
    C.boots(b, "#3a2416", top=1.0)
    b.sphere((0, 0.02, 4.94), 0.76, tr, "Head", scale=(1, 1.05, 0.72), cut_below=-0.05, seg=28)
    for s in (1, -1):
        b.cyl((0.27 * s, -0.70, 5.14), 0.20, 0.14, metal(BRASS), "Head", rot=X90, seg=22)
        b.cyl((0.27 * s, -0.775, 5.14), 0.15, 0.03, m("gloss", "#8ac8d8", 0.05), "Head", rot=X90, seg=20)
    C.hands(b, skin)


def rex(b, skin, rig=None):
    """The professor as a T. rex, on the same skeleton: a big block head with a jaw, tiny arms, a heavy tail, his own white and green plates, his lab coat as a cape, tiny glasses."""
    g, lt, dk = m("leather", "#4a8a4a", 0.6), m("leather", "#b8c488", 0.7), m("leather", "#2f5c34", 0.6)
    wh, gr, cl = m("streak_w", "#d0ccd4", 0.5), m("streak_g", "#7ad060", 0.45), m("plain", "#2a2620", 0.4)
    b.box((0, 0.35, 3.15), (2.30, 2.7, 2.15), g, "Torso", bevel=0.42, seg=5, rot=(-0.28, 0, 0))
    b.box((0, -0.55, 2.75), (1.66, 1.6, 1.9), lt, "Torso", bevel=0.34, seg=5, rot=(-0.28, 0, 0))
    b.box((0, -0.75, 4.10), (1.40, 1.35, 1.25), g, "Torso", bevel=0.30, seg=5, rot=(0.35, 0, 0))
    n = 9
    for i in range(n):                                                               # tail
        u = i / (n - 1)
        b.box((0.10 * math.sin(u * 4), 1.55 + 3.9 * u, 2.95 - 0.75 * u + 0.5 * u * u), (1.75 * (1 - 0.82 * u), 0.85, 1.55 * (1 - 0.82 * u)), g, "Torso", bevel=0.16, seg=3)
        b.box((0, 1.55 + 3.9 * u, 2.95 - 0.75 * u + 0.5 * u * u + 0.80 * (1 - 0.78 * u)), (0.14, 0.50 * (1 - 0.5 * u), 0.62 * (1 - 0.6 * u)), gr if i % 2 else wh, "Torso", bevel=0.05, rot=(0.5, 0, 0))
    for i in range(4):
        b.box((0, -0.5 + 0.55 * i, 4.45 - 0.13 * i), (0.16, 0.60, 0.86), wh if i % 2 else gr, "Torso", bevel=0.05, rot=(0.5, 0, 0))
    for i in range(6):                                                               # stripes
        for s in (1, -1):
            b.box((1.13 * s, -0.30 + 0.42 * i, 3.55 - 0.05 * i), (0.10, 0.16, 0.85), dk, "Torso", bevel=0.03, rot=(-0.3, 0, 0))
    # head
    b.box((0, -1.55, 5.20), (1.90, 2.20, 1.05), g, "Head", bevel=0.26, seg=5)
    b.box((0, -2.50, 5.02), (1.56, 1.50, 0.78), g, "Head", bevel=0.22, seg=5)
    b.box((0, -1.95, 4.40), (1.50, 2.30, 0.42), lt, "Head", bevel=0.14, seg=4, rot=(0.16, 0, 0))
    b.box((0, -1.90, 4.62), (1.24, 2.1, 0.20), m("plain", "#7a2436", 0.7), "Head", bevel=0.06, rot=(0.08, 0, 0))
    tm_ = m("plain", "#d8ccaa", 0.4)
    for s in (1, -1):
        for i in range(7):
            b.cyl((0.68 * s, -3.10 + 0.30 * i, 4.66), 0.085, 0.28, tm_, "Head", radius2=0.0, seg=8, rot=(PI, 0, 0))
        for i in range(6):
            b.cyl((0.62 * s, -2.95 + 0.32 * i, 4.66 - 0.0 * i), 0.07, 0.22, tm_, "Head", radius2=0.0, seg=8)
        b.sphere((0.34 * s, -3.24, 5.20), 0.08, cl, "Head", seg=10)
        b.sphere((0.70 * s, -2.02, 5.72), 0.30, m("plain", "#e0dcc8", 0.3), "Head", seg=20)
        b.sphere((0.72 * s, -2.26, 5.74), 0.15, cl, "Head", seg=16)
        b.box((0.70 * s, -2.02, 6.0), (0.62, 0.56, 0.16), g, "Head", bevel=0.06, rot=(0.1, 0.16 * s, 0))
        t = np.linspace(0, 2 * PI, 28)                                               # glasses
        Z.tube(b, np.stack([0.42 * s + np.cos(t) * 0.30, np.full(28, -2.95), 5.62 + np.sin(t) * 0.26], -1), 0.045, metal(BRASS), "Head", seg=6)
        Z.tube(b, [(0.72 * s, -2.95, 5.64), (0.90 * s, -2.5, 5.66), (0.98 * s, -1.6, 5.5)], 0.035, metal(BRASS), "Head", seg=6)
        for i in range(3):                                                           # the professor's side tufts
            b.cyl((1.10 * s, -0.85 + 0.25 * i, 5.55 + 0.05 * i), 0.20, 0.95, wh, "Head", radius2=0.0, seg=8, rot=(0.3 - 0.2 * i, 1.1 * s, 0))
    Z.tube(b, [(-0.12, -2.97, 5.64), (0.12, -2.97, 5.64)], 0.04, metal(BRASS), "Head", seg=6)
    for i, (y, h) in enumerate(((-2.0, 0.5), (-1.55, 0.85), (-1.05, 1.0), (-0.6, 0.8))):
        b.box((0, y, 5.72 + h * 0.4), (0.18, 0.50, h), gr if i % 2 == 0 else wh, "Head", bevel=0.06, rot=(0.45, 0, 0))
    for s, arm, leg in SIDES:
        b.box((1.18 * s, -1.05, 3.72), (0.34, 0.40, 0.72), g, arm, bevel=0.10, seg=4, rot=(0.4, 0, 0))
        b.box((1.18 * s, -1.34, 3.34), (0.30, 0.66, 0.28), g, arm, bevel=0.09, seg=4)
        for q in (-0.08, 0.08):
            b.cyl((1.18 * s + q, -1.74, 3.32), 0.06, 0.22, cl, arm, radius2=0.0, seg=8, rot=X90)
        b.box((1.18 * s, -0.92, 3.90), (0.50, 0.58, 0.40), m("canvas", "#c4c0b2", 0.95), arm, bevel=0.10)     # what is left of the sleeves
        b.box((0.86 * s, 0.30, 1.90), (0.98, 1.50, 1.55), g, leg, bevel=0.30, seg=5)
        b.box((0.86 * s, 0.42, 0.85), (0.66, 0.74, 1.0), g, leg, bevel=0.16, seg=4)
        b.box((0.86 * s, -0.05, 0.22), (0.92, 1.55, 0.42), dk, leg, bevel=0.14, seg=4)
        for q in (-0.28, 0, 0.28):
            b.cyl((0.86 * s + q, -0.92, 0.18), 0.11, 0.34, cl, leg, radius2=0.0, seg=8, rot=X90)
    F.sheet(b, lambda u, v: ((u - 0.5) * (1.7 + 0.5 * v), 0.05 + 1.9 * v, 4.62 - 1.15 * v + 0.10 * math.sin(u * 14) * v - 0.9 * abs(u - 0.5) ** 2 * 2), 16, 10, m("canvas", "#c4c0b2", 0.95), "Torso", th=0.06)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "benny": (benny, "anime_gust", "#c89a4a", "#4ae0a0", "#f2c29a"), "jax": (jax, "anime_firework", "#d8261c", "#ffc832", "#c88a5c"), "ruby": (ruby, "anime_umbrella", "#ff6aa0", "#ffc4d8", "#f6d0b4"),
    "pim": (pim, "anime_popup", "#8a5426", None, "#e8b088"), "plumber": (plumber, "anime_bigwave", "#1a7ac8", "#e0f6ff", "#8a5a3c"), "prof": (prof, "anime_dino", "#ece8f0", "#8ae06a", "#eebc98"),
    "folka": (folka, "anime_popup", "#4a3020", None, "#d8a078"), "folkb": (folkb, "anime_umbrella", "#6a3a20", None, "#ecc09c"), "folkc": (folkc, "anime_gust", "#2a2020", None, "#a8704a"), "uncle": (uncle, "anime_popup", "#a87a3a", None, "#ecba94"),
    "fur": (fur, "anime_gust", "#6a4426", None, "#d8a078"), "furg": (furg, "anime_gust", "#2a2a2c", None, "#dca888"), "knight": (knight, None, "", None, "#e0ac84"), "knightg": (knightg, None, "", None, "#dca888"), "soldier": (soldier, None, "", None, "#d8a078"),
    "rex": (rex, None, "", None, "#4a8a4a"),
    "grim": (grim, "anime_officer", "#5a5a60", None, "#e0ac88"), "zgrim": (zgrim, "anime_rotten", "#2a2c26", None, "#7d9166"), "zgrim2": (zgrim2, "anime_rotten", "#2a2c26", None, "#7d9166"),
}


def main(names):
    for w in names or CAST:
        L.reset()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        if w != "rex":
            b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        if "grim" in w or w in ("furg", "knightg"):
            moustache(b, L.mat("hair_mou", "#3a3836" if w == "grim" else "#262620", 0.5))
        if st:
            H.add(rig, st, L.mat("hair_main", col, 0.42), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        C.finish(b, rig, "Outfit")
        if w.startswith("folk"):
            for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
                md = ob.modifiers.new("Lite", "DECIMATE")
                md.ratio = 0.35
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.modifier_move_to_index(modifier="Lite", index=0)
                bpy.ops.object.modifier_apply(modifier="Lite")
        L.export_glb(os.path.join(OUT, f"nk_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
