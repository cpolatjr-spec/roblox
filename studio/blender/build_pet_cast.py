"""The cast of "In This Town, You Pick a Pet That Will EAT You": a hill town where everybody owns a pet and owns running shoes.

Run: .venv/bin/python blender/build_pet_cast.py [names]  -> assets/pt_<hero|mom|mom2|grandpa|grandpa2|neighbor|folka|folkb>.glb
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
def anime_duckling(h):
    """Bed hair that never lies down: a soft crest of curved spikes, sharp bangs, one stubborn tuft like a duckling's."""
    line = H.hairline(0.38, 0.0, -0.42)
    h.cap(line, off=0.06)
    H.sides(h, 0.06, line, w=0.36, sw=0.20)
    for az, s0, up, ln, w, side in ((0.0, 0.10, 1.2, 0.66, 0.50, 0.3), (-0.7, 0.24, 0.85, 0.70, 0.52, -0.35), (0.7, 0.24, 0.85, 0.72, 0.52, 0.35), (-1.35, 0.34, 0.55, 0.74, 0.52, -0.3), (1.35, 0.34, 0.55, 0.78, 0.52, 0.3),
                                    (-2.0, 0.42, 0.25, 0.80, 0.54, -0.2), (2.0, 0.42, 0.28, 0.82, 0.54, 0.2), (-2.7, 0.44, 0.20, 0.86, 0.56, 0), (2.7, 0.44, 0.22, 0.88, 0.56, 0), (3.1, 0.24, 0.70, 0.86, 0.54, 0)):
        h.spike(az, s0, H.rad(az, up) + [0.2 * side, -0.25, 0.1], ln, w, bend=(side, -0.10, -0.36), th=w * 0.52)
    h.streak(lambda: [h.spike(0.35, 0.05, [0.25, 0.1, 1.2], 0.80, 0.30, bend=(0.7, -0.1, -0.5), th=0.20), h.spike(-0.25, 0.08, [-0.15, 0.0, 1.2], 0.58, 0.26, bend=(-0.5, 0, -0.4), th=0.18)])
    h.bangs(((-0.62, -0.86, 0.10, 0.32), (-0.32, -0.42, 0.10, 0.34), (0.02, 0.10, 0.16, 0.32), (0.34, 0.50, 0.08, 0.34), (0.64, 0.92, 0.06, 0.32)))


H.STYLES.update(anime_duckling=anime_duckling)


# ---------- the cast ----------
def stripes(b, c1, c2, n=9):
    """striped jersey: knitted bands round chest and arms"""
    a, c = m("knit", c1, 0.95), m("knit", c2, 0.95)
    for k in range(n):
        z = 2.12 + (k + 0.5) * 1.88 / n
        b.box((0, 0, z), (2.04, 1.06, 1.88 / n + 0.03), a if k % 2 else c, "Torso", bevel=0.05)
    for s, arm, _ in SIDES:
        for k in range(8):
            b.box((1.5 * s, 0, 2.34 + (k + 0.5) * 0.206), (1.06, 1.06, 0.225), a if k % 2 else c, arm, bevel=0.06)
        C.ribs(b, a, arm, 1.5 * s, 2.28, 0.96, 0.96, 0.20, 12)


def hero(b, skin, rig=None):
    """Denim dungarees over a red and cream striped jersey, brass buckles, a chest pocket with a stitched footprint, a seed pouch on a strap, red high-tops."""
    dn, dk, gold, st = m("denim", "#3f6fae", 0.9), m("denim", "#2f5488", 0.9), m("metal", "#e2a23a", 0.26, 1.0), m("cloth", "#f4c878", 0.8)
    stripes(b, "#d83a34", "#f2e6d0")
    b.box((0, -0.03, 2.72), (1.46, 1.16, 1.20), dn, "Torso", bevel=0.07, seg=4)                       # bib
    b.box((0, 0.03, 2.28), (2.10, 1.14, 0.62), dn, "Torso", bevel=0.08, seg=4)
    b.box((0, 0, 2.05), (2.13, 1.17, 0.16), dk, "Torso", bevel=0.04)
    C.stitches(b, (-0.66, -0.625, 3.24), (0.66, -0.625, 3.24), st, "Torso", 13, 0.013)
    b.box((0, -0.63, 2.78), (0.78, 0.07, 0.62), dk, "Torso", bevel=0.04)
    C.stitches(b, (-0.33, -0.675, 3.02), (0.33, -0.675, 3.02), st, "Torso", 8, 0.013)
    for a in (-0.5, 0, 0.5):                                                                           # a little webbed footprint
        Z.tube(b, [(0, -0.68, 2.62), (0.20 * math.sin(a), -0.685, 2.62 + 0.24 * math.cos(a))], 0.035, m("cloth", "#ffb020", 0.7), "Torso", seg=6)
    b.sphere((0, -0.675, 2.62), 0.055, m("cloth", "#ffb020", 0.7), "Torso", scale=(1, 0.5, 1), seg=10)
    for s in (1, -1):                                                                                  # straps and buckles
        b.box((0.52 * s, -0.56, 3.62), (0.24, 0.08, 0.92), dn, "Torso", bevel=0.03)
        b.box((0.52 * s, 0, 4.03), (0.24, 1.14, 0.08), dn, "Torso", bevel=0.03)
        b.box((0.52 * s, 0.56, 3.2), (0.24, 0.08, 1.7), dn, "Torso", bevel=0.03)
        b.box((0.52 * s, -0.62, 3.26), (0.32, 0.05, 0.26), gold, "Torso", bevel=0.03)
        b.box((0.52 * s, -0.645, 3.26), (0.18, 0.04, 0.12), dk, "Torso", bevel=0.01)
        b.sphere((0.52 * s, -0.665, 3.08), 0.07, gold, "Torso", scale=(1, 0.6, 1), seg=12)
        C.stitches(b, (0.44 * s, -0.605, 3.40), (0.44 * s, -0.605, 4.0), st, "Torso", 6, 0.011)
    b.box((-0.86, -0.42, 2.02), (0.58, 0.56, 0.60), m("leather", "#9a6236", 0.65), "Torso", bevel=0.10)  # seed pouch
    b.box((-0.86, -0.50, 2.22), (0.64, 0.56, 0.24), m("leather", "#6e4322", 0.65), "Torso", bevel=0.07)
    b.sphere((-0.86, -0.80, 2.14), 0.06, gold, "Torso", seg=10)
    C.trousers(b, "#3f6fae", z0=0.98, cuff="#7aa0cc")
    for s, _, leg in SIDES:
        x = 0.51 * s
        C.stitches(b, (x + 0.40 * s, -0.53, 1.2), (x + 0.40 * s, -0.53, 1.95), st, leg, 9, 0.012)
    b.box((0.51, -0.53, 1.50), (0.54, 0.05, 0.44), m("cloth", "#ffb020", 0.85), "LeftLeg", bevel=0.03)
    C.stitches(b, (0.28, -0.565, 1.68), (0.74, -0.565, 1.68), st, "LeftLeg", 6, 0.014)
    C.sneakers(b, "#d83a34", sole="#f2e6d0", lace="#fff4e0")
    C.hands(b, skin)


def cardigan(b, main, trim, blouse, buttons="#e8c060"):
    ca, tr, bl, go = m("knit", main, 0.95), m("knit", trim, 0.95), m("canvas", blouse, 0.9), m("gloss", buttons, 0.3)
    b.box((0, 0, 3.0), (2.0, 1.02, 2.0), bl, "Torso", bevel=0.10, seg=4)
    for s, arm, _ in SIDES:
        b.box((0.64 * s, 0, 2.98), (0.80, 1.14, 2.0), ca, "Torso", bevel=0.10, seg=4)
        b.box((0.26 * s, -0.57, 2.95), (0.13, 0.08, 1.9), tr, "Torso", bevel=0.03)
        for k in range(8):                                                                             # cables
            Z.tube(b, [(0.62 * s + 0.09 * math.sin(k * PI + j * PI / 4), -0.59, 2.18 + 0.21 * k + 0.0525 * j) for j in range(5)], 0.045, ca, "Torso", seg=6)
        b.box((1.5 * s, 0, 3.12), (1.06, 1.06, 1.76), ca, arm, bevel=0.14, seg=4)
        C.ribs(b, tr, arm, 1.5 * s, 2.34, 0.98, 0.98, 0.24, 12)
        b.box((0.66 * s, -0.60, 2.40), (0.46, 0.09, 0.40), ca, "Torso", bevel=0.04)
        b.box((0.66 * s, -0.62, 2.60), (0.50, 0.09, 0.10), tr, "Torso", bevel=0.03)
        b.box((0.24 * s, -0.46, 4.02), (0.44, 0.26, 0.14), bl, "Torso", bevel=0.05, rot=(0.25, 0.3 * s, 0))
    for k in range(5):
        b.sphere((0.26, -0.63, 2.26 + 0.40 * k), 0.065, go, "Torso", scale=(1, 0.5, 1), seg=12)


def mom(b, skin, rig=None, fancy=False):
    """Coral cable cardigan, cream blouse, a green skirt with embroidered daisies, warm tights, clogs."""
    cardigan(b, "#e8705a", "#f6c8a8", "#f6ecd8")
    F.skirt(b, "#2f8a70", 2.10, 0.62, x=0.56, y=0.57, flare=0.20, hem="#f6d080")
    wh, ye = m("cloth", "#fff6e0", 0.85), m("cloth", "#f6b830", 0.85)
    for s, _, leg in SIDES:
        for k in range(3):
            Z.blossom(b, (0.30 * s + 0.24 * k * s, -0.755, 0.98 + 0.12 * (k % 2)), 0.12, wh, ye, leg, a0=k)
        b.box((0.51 * s, 0, 0.50), (0.80, 0.82, 0.6), m("knit", "#7a4a5a", 0.95), leg, bevel=0.10)
        b.box((0.51 * s, -0.08, 0.17), (0.92, 1.14, 0.32), m("leather", "#a8643a", 0.6), leg, bevel=0.14, seg=4)
        b.box((0.51 * s, -0.08, 0.04), (0.96, 1.18, 0.09), m("wood", "#6a4020", 0.8), leg, bevel=0.03)
    C.hands(b, skin)
    if fancy:                                                                                          # what the giant bunny did: a bow as big as her head
        rb, r2 = m("gloss", "#ff5a9a", 0.3), m("gloss", "#ffd0e4", 0.3)
        for s in (1, -1):
            b.sphere((0.52 * s, 0.10, 6.06), 0.44, rb, "Head", scale=(1.05, 0.42, 0.80), seg=26)
            b.sphere((0.54 * s, -0.08, 6.06), 0.24, r2, "Head", scale=(1.0, 0.30, 0.72), seg=20)
        b.sphere((0, 0.02, 6.04), 0.20, r2, "Head", scale=(1, 0.8, 1.1), seg=20)


def tracksuit(b, main, side, legs=True):
    mt, wh = m("cloth", main, 0.7), m("cloth", side, 0.8)
    if legs:
        C.trousers(b, main, "canvas", z0=0.55)
        for s, _, leg in SIDES:
            for k in (-1, 0, 1):
                b.box((0.51 * s + 0.505 * s, 0.17 * k, 1.28), (0.04, 0.09, 1.42), wh, leg, bevel=0.01)
    return mt, wh


def grandpa(b, skin, rig=None):
    """Nine years of running from a snail: a purple retro tracksuit with white stripes, a race number, stopwatch, sweatbands."""
    mt, wh = tracksuit(b, "#6a3fa8", "#f4ecd8")
    ye = m("cloth", "#ffc23a", 0.8)
    b.box((0, 0, 3.0), (2.06, 1.10, 2.0), mt, "Torso", bevel=0.12, seg=4)
    b.sphere((0, -0.26, 2.62), 0.76, mt, "Torso", scale=(1.14, 0.62, 0.72), seg=24)
    for q in (0, 1):
        for s in (1, -1):
            b.box((0.46 * s, -0.575, 3.48 - 0.20 * q), (1.0, 0.05, 0.11), wh if q == 0 else ye, "Torso", bevel=0.01, rot=(0, 0.42 * s, 0))
    b.box((0, -0.59, 3.86), (0.05, 0.06, 0.40), m("metal", "#d8d8e0", 0.3, 1.0), "Torso", bevel=0.01)
    C.ribs(b, wh, "Torso", 0, 2.12, 2.04, 1.06, 0.20, 26)
    b.box((0, 0, 4.04), (1.24, 0.98, 0.20), wh, "Torso", bevel=0.07)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 3.12), (1.06, 1.06, 1.76), mt, arm, bevel=0.14, seg=4)
        for k in (-1, 0, 1):
            b.box((1.5 * s + 0.53 * s, 0.17 * k, 3.16), (0.04, 0.09, 1.6), wh, arm, bevel=0.01)
        b.box((1.5 * s, 0, 2.38), (1.10, 1.10, 0.26), ye, arm, bevel=0.08)
    band(b, "#ffc23a", "#e0383a")
    C.sneakers(b, "#ffc23a", sole="#f4ecd8", lace="#e0383a")
    C.hands(b, skin)


def band(b, c1, c2):
    for k, c in ((0, c1), (1, c2), (2, c1)):
        t = np.linspace(0, 2 * PI, 48)
        Z.tube(b, np.stack([np.sin(t) * 0.745, -np.cos(t) * 0.745, 5.10 + 0.085 * k + 0 * t], -1), 0.062, m("knit", c, 0.95), "Head", seg=8)


def grandpa2(b, skin, rig=None):
    """The same grandpa, nine years of cardio later: a tank top that has given up, arms like tree trunks."""
    tracksuit(b, "#6a3fa8", "#f4ecd8")
    tk, ye = m("cloth", "#f4ecd8", 0.85), m("cloth", "#ffc23a", 0.8)
    b.box((0, 0, 3.06), (2.30, 1.10, 1.86), skin, "Torso", bevel=0.16, seg=4)
    for s in (1, -1):
        b.sphere((0.55 * s, -0.40, 3.52), 0.62, skin, "Torso", scale=(1.0, 0.62, 0.70), seg=26)
        b.sphere((0.55 * s, -0.43, 3.46), 0.64, tk, "Torso", scale=(0.92, 0.62, 0.68), seg=26)
        for k in range(3):
            b.sphere((0.25 * s, -0.56, 2.90 - 0.30 * k), 0.24, tk, "Torso", scale=(1.0, 0.42, 0.62), seg=16)
        b.box((0.52 * s, 0, 3.98), (0.26, 1.16, 0.18), tk, "Torso", bevel=0.05)
        b.sphere((0.98 * s, 0.05, 4.02), 0.42, skin, "Torso", scale=(1.1, 0.9, 0.7), seg=20)
    b.box((0, 0.02, 2.72), (2.10, 1.14, 1.36), tk, "Torso", bevel=0.10, seg=4)
    F.belt(b, m("leather", "#5a3420", 0.6), m("metal", "#ffc23a", 0.25, 1.0), z=2.12, h=0.26, pouches=False)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.sphere((x + 0.10 * s, 0, 3.74), 0.80, skin, arm, scale=(0.98, 0.98, 0.76), seg=28)
        b.sphere((x + 0.08 * s, -0.20, 3.20), 0.66, skin, arm, scale=(0.92, 0.95, 0.92), seg=28)
        b.sphere((x + 0.08 * s, 0.22, 3.16), 0.60, skin, arm, scale=(0.95, 0.90, 1.0), seg=24)
        b.sphere((x, 0, 2.52), 0.60, skin, arm, scale=(0.95, 0.98, 1.0), seg=24)
        b.box((x, 0, 2.22), (1.06, 1.06, 0.28), ye, arm, bevel=0.09)
    band(b, "#ffc23a", "#e0383a")
    C.sneakers(b, "#ffc23a", sole="#f4ecd8", lace="#e0383a")
    C.hands(b, skin)


def neighbor(b, skin, rig=None):
    """The neighbour: a quilted burgundy dressing gown with golden cord, striped pyjamas, fluffy slippers."""
    go, gd, cd = m("cloth", "#8a2a48", 0.8), m("cloth", "#c8485a", 0.8), m("metal", "#e8b84a", 0.35, 0.9)
    py = m("canvas", "#dfe8f4", 0.9)
    b.box((0, 0, 3.0), (2.0, 1.02, 2.0), py, "Torso", bevel=0.08, seg=4)
    for s, arm, leg in SIDES:
        b.box((0.62 * s, 0, 2.98), (0.88, 1.16, 2.02), go, "Torso", bevel=0.12, seg=4)
        for k in range(5):
            for j in range(2):
                b.box((0.46 * s + 0.36 * j * s, -0.585, 2.30 + 0.36 * k), (0.25, 0.07, 0.25), go, "Torso", bevel=0.05, rot=(0, PI / 4, 0))
        b.box((0.24 * s, -0.56, 3.34), (0.26, 0.16, 1.40), gd, "Torso", bevel=0.07, rot=(0, -0.16 * s, 0))
        b.box((1.5 * s, 0, 3.10), (1.12, 1.12, 1.80), go, arm, bevel=0.14, seg=4)
        b.box((1.5 * s, 0, 2.36), (1.18, 1.18, 0.34), gd, arm, bevel=0.09)
        b.box((0.51 * s, 0, 0.70), (0.92, 0.94, 0.9), py, leg, bevel=0.10)
        for k in range(3):
            b.box((0.51 * s - 0.28 + 0.28 * k, 0, 0.70), (0.07, 0.96, 0.92), m("canvas", "#5a80b8", 0.9), leg, bevel=0.01)
        b.sphere((0.51 * s, -0.16, 0.20), 0.56, m("knit", "#6ab0e0", 0.98), leg, scale=(0.92, 1.18, 0.50), seg=22)
        b.sphere((0.51 * s, -0.52, 0.46), 0.17, m("knit", "#ffffff", 0.98), leg, seg=14)
    F.skirt(b, "#8a2a48", 2.12, 0.92, x=0.57, y=0.58, flare=0.10, hem="#c8485a")
    t = np.linspace(0, 2 * PI, 60)
    for k in range(2):
        Z.tube(b, np.stack([np.sin(t) * 1.10, -np.cos(t) * 0.66, 2.12 + 0.10 * k + 0 * t], -1), 0.06, cd, "Torso", seg=8)
    for s in (1, -1):
        Z.tube(b, [(0.06 * s, -0.68, 2.14), (0.16 * s, -0.74, 1.8), (0.13 * s, -0.76, 1.42)], 0.045, cd, "Torso", seg=6)
        b.sphere((0.13 * s, -0.76, 1.32), 0.11, cd, "Torso", scale=(1, 1, 1.4), seg=12)
    C.hands(b, skin)


def folka(b, skin, rig=None):
    """Townsman: knitted slipover with a zigzag, shirt sleeves, bow tie, tweed trousers."""
    tunic(b, "#f0e6d0", sleeve=2.5, cuff="#f0e6d0")
    vs, zz = m("knit", "#3f7a8a", 0.95), m("knit", "#f0c860", 0.95)
    b.box((0, 0, 2.92), (1.86, 1.15, 1.86), vs, "Torso", bevel=0.10, seg=4)
    for q in range(3):
        Z.tube(b, [(-0.88 + 0.22 * k, -0.60, 2.45 + 0.38 * q + 0.14 * (k % 2)) for k in range(9)], 0.045, zz, "Torso", seg=6)
    C.ribs(b, zz, "Torso", 0, 2.08, 1.98, 1.12, 0.16, 24)
    rd = m("cloth", "#d8483a", 0.7)
    for s in (1, -1):
        b.sphere((0.17 * s, -0.62, 3.90), 0.17, rd, "Torso", scale=(1.1, 0.5, 0.8), seg=14)
    b.sphere((0, -0.66, 3.90), 0.08, rd, "Torso", seg=10)
    C.trousers(b, "#6a5a4a", "canvas", z0=0.5)
    C.sneakers(b, "#7a4a2c", sole="#d8c8a8", lace="#f0e6d0")
    C.hands(b, skin)


def folkb(b, skin, rig=None):
    """Townswoman: dotted dress with puff sleeves, white apron with pockets."""
    tunic(b, "#8a5aa0", sleeve=3.2, cuff="#f4ecd8")
    ap = m("canvas", "#f4ecd8", 0.9)
    F.skirt(b, "#8a5aa0", 2.10, 0.70, x=0.57, y=0.58, flare=0.22, hem="#f4ecd8")
    b.box((0, -0.05, 2.75), (1.30, 1.10, 1.30), ap, "Torso", bevel=0.06)
    b.box((0, 0, 2.12), (2.10, 1.14, 0.18), ap, "Torso", bevel=0.05)
    for s, arm, leg in SIDES:
        b.sphere((1.5 * s, 0, 3.66), 0.70, m("cloth", "#8a5aa0", 0.85), arm, scale=(0.95, 0.95, 0.66), seg=22)
        b.box((1.5 * s, 0, 2.75), (0.96, 0.96, 1.2), skin, arm, bevel=0.12)
        b.box((0.56 * s, -0.02, 3.72), (0.20, 1.16, 0.7), ap, "Torso", bevel=0.05)
        diamonds(b, 1.30, ap, 0.44, -0.72, leg, 4, 0.10, 0.48 * s)
        b.box((0.51 * s, 0, 0.55), (0.78, 0.80, 0.6), m("knit", "#e8d8c0", 0.95), leg, bevel=0.10)
        b.box((0.51 * s, -0.08, 0.18), (0.90, 1.12, 0.34), m("leather", "#7a3a30", 0.6), leg, bevel=0.13, seg=4)
    C.hands(b, skin)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_duckling", "#26304e", "#3fb8c0", "#efbd94"), "mom": (mom, "anime_bob", "#26304e", None, "#e9b48c"), "mom2": (lambda b, s, r: mom(b, s, r, True), "anime_hime", "#2c3a66", None, "#e9b48c"),
    "grandpa": (grandpa, None, "#e8e4dc", None, "#dca07c"), "grandpa2": (grandpa2, None, "#e8e4dc", None, "#d8956c"), "neighbor": (neighbor, "messy", "#7a4a2a", None, "#e8b088"),
    "folka": (folka, "spiky", "#3a2418", None, "#d8a078"), "folkb": (folkb, "anime_buns", "#3a2030", None, "#d0987a"),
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
        else:                                                                       # white tufts round a shiny bald head
            hm = L.mat("hair_main", col, 0.42)
            for k in range(22):
                a = PI + (k - 10.5) * 0.205
                for q in range(2):
                    b.sphere((math.sin(a) * (0.72 + 0.05 * (k % 2)), -math.cos(a) * (0.72 + 0.05 * (k % 2)), 4.70 + 0.21 * q - 0.05 * (k % 2)), 0.20, hm, "Head", scale=(1, 1, 1.05), seg=10)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"pt_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
