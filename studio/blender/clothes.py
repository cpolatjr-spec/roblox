"""Outfits for the blocky characters (R6 body: torso z 2..4, arms at x = +-1.5, legs at x = +-0.5; the face looks along -Y).

In a character builder:   import clothes as C;  C.hoodie(b, skin, main="#3a4a6a")      # instead of the torso/arm/leg boxes
Then b.head(...), hair.add(...). Every outfit dresses the whole body; colours are arguments, so one outfit gives many looks.
Outfits: hoodie, raincoat, varsity, sweater, toggle_coat, toy_soldier.
Test models: .venv/bin/python blender/clothes.py -> assets/outfit_<name>.glb (with a head and a matching hairstyle)
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import numpy as np  # noqa: E402
import hair as H  # noqa: E402

X90 = (math.pi / 2, 0, 0)
Y90 = (0, math.pi / 2, 0)
SIDES = ((1, "LeftArm", "LeftLeg"), (-1, "RightArm", "RightLeg"))


def shade(h, k):
    return "#" + "".join(f"{max(0, min(255, round(int(h[i:i + 2], 16) * k))):02x}" for i in (1, 3, 5))


def m(kind, color, rough=0.8, metal=0.0, emit=0.0):
    """Material named <texture kind>_<colour>, so every colour gets its own."""
    return L.mat(f"{kind}_{color[1:]}", color, rough, metal, emit)


def stitches(b, p0, p1, mt, bone, n, r=0.016):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = (p1 - p0) / n
    ln = np.linalg.norm(d) * 0.6
    rot = (0, math.atan2(d[0], d[2]), 0)
    for i in range(n):
        b.cyl(tuple(p0 + d * (i + 0.5)), r, ln, mt, bone, rot=rot, seg=6)


def folds(b, mt, bone, x, zs, w, y=-0.5, rnd=random.Random(2)):
    """Soft creases where cloth bunches up (elbows, waist, ankles)."""
    for z in zs:
        for s in (-1, 1):
            b.sphere((x + rnd.uniform(-0.08, 0.08), s * abs(y), z + rnd.uniform(-0.03, 0.03)), 0.5, mt, bone, scale=(w, 0.09, 0.09), rot=(0, rnd.uniform(-0.22, 0.22), 0), seg=14)


def ribs(b, mt, bone, x, z, w, d, h, n):
    """Ribbed cuff or hem: a band with vertical ridges all around."""
    b.box((x, 0, z), (w, d, h), mt, bone, bevel=0.05)
    for i in range(n):
        u = -w / 2 + (i + 0.5) * w / n
        for s in (-1, 1):
            b.cyl((x + u, s * d / 2, z), w / n * 0.36, h * 0.92, mt, bone, seg=8)
    k = max(3, round(n * d / w))
    for i in range(k):
        u = -d / 2 + (i + 0.5) * d / k
        for s in (-1, 1):
            b.cyl((x + s * w / 2, u, z), d / k * 0.36, h * 0.92, mt, bone, seg=8)


def star(b, p, r, mt, bone="Torso", y=1):
    """Five-pointed star on the chest (y=1) or the back (y=-1)."""
    for k in range(5):
        a = 2 * math.pi * k / 5
        b.cyl((p[0] + math.sin(a) * r * 0.5, p[1], p[2] + math.cos(a) * r * 0.5), r * 0.36, r, mt, bone, rot=(0, a, 0), seg=4, radius2=0.005)
    b.sphere(p, r * 0.42, mt, bone, scale=(1, 0.6, 1), seg=12)


def hands(b, skin):
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.13), (0.88, 0.88, 0.3), skin, arm, bevel=0.1)


def button(b, x, y, z, mt, bone="Torso", r=0.07):
    b.cyl((x, y, z), r, 0.05, mt, bone, rot=X90, seg=18)
    b.cyl((x, y - 0.025, z), r * 0.72, 0.03, mt, bone, rot=X90, seg=18)


def sneakers(b, main, sole="#cfcabd", lace="#d6d2c8"):
    mt, so, la, dk = m("leather", main, 0.5), m("plain", sole, 0.7), m("cloth", lace, 0.8), m("leather", shade(main, 0.6), 0.5)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, -0.08, 0.08), (1.0, 1.26, 0.16), so, leg, bevel=0.05)
        b.box((x, -0.08, 0.13), (1.02, 1.28, 0.035), dk, leg, bevel=0.01)
        b.box((x, 0.02, 0.33), (0.92, 1.02, 0.38), mt, leg, bevel=0.12, seg=4)
        b.sphere((x, -0.42, 0.24), 0.44, so, leg, scale=(1.0, 0.62, 0.5), seg=20, cut_below=-0.1)                  # toe cap
        b.box((x, -0.32, 0.48), (0.42, 0.45, 0.12), dk, leg, bevel=0.04, rot=(0.5, 0, 0))                         # tongue
        for k in range(3):
            for r in (0.55, -0.55):
                b.cyl((x, -0.52 + k * 0.13, 0.42 + k * 0.075), 0.026, 0.42, la, leg, rot=(0, Y90[1], r), seg=8)
        for q in (-1, 1):
            b.box((x + 0.47 * q, -0.02, 0.33), (0.03, 0.5, 0.1), so, leg, bevel=0.01, rot=(0.5, 0, 0))              # side stripe


def boots(b, main, sole="#17120e", trim=None, top=0.95):
    mt, so = m("leather", main, 0.4), m("plain", sole, 0.8)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, -0.06, 0.09), (1.04, 1.22, 0.18), so, leg, bevel=0.04)
        for k in range(5):
            b.box((x, -0.56 + k * 0.25, 0.03), (1.07, 0.12, 0.09), so, leg, bevel=0.02)
        b.box((x, 0.02, top / 2 + 0.08), (0.99, 1.02, top - 0.12), mt, leg, bevel=0.07)
        b.sphere((x, -0.36, 0.33), 0.48, mt, leg, scale=(1, 0.62, 0.62), seg=20)
        if trim:
            b.box((x, 0.0, top), (1.08, 1.1, 0.14), m("leather", trim, 0.4), leg, bevel=0.05)


def trousers(b, main, kind="denim", stitch=None, z0=0.42, cuff=None, cargo=False, patch=None):
    mt = m(kind, main, 0.9)
    dk = m(kind, shade(main, 0.8), 0.9)
    st = m("cloth", stitch or shade(main, 1.5), 0.8)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, 0, (z0 + 2.0) / 2), (0.99, 1.0, 2.0 - z0), mt, leg, bevel=0.06)
        folds(b, mt, leg, x, (z0 + 0.16, z0 + 0.32), 0.8)
        folds(b, mt, leg, x, (1.12,), 0.7)
        for y in (-0.507, 0.507):
            stitches(b, (x + 0.40 * s, y, z0 + 0.1), (x + 0.40 * s, y, 1.95), st, leg, 20, 0.011)
        b.box((x + 0.2 * s, -0.505, 1.68), (0.5, 0.03, 0.05), dk, leg, bevel=0.01, rot=(0, 0.5 * s, 0))               # front pocket
        stitches(b, (x + 0.02 * s, -0.51, 1.84), (x + 0.42 * s, -0.51, 1.60), st, leg, 7, 0.01)
        b.box((x, 0.51, 1.55), (0.56, 0.04, 0.5), dk, leg, bevel=0.02)                                              # back pocket
        if cuff:
            b.box((x, 0, z0 + 0.09), (1.06, 1.07, 0.2), m(kind, cuff, 0.9), leg, bevel=0.05)
        if cargo:
            b.box((x + 0.52 * s, 0, 1.12), (0.13, 0.62, 0.62), mt, leg, bevel=0.05)
            b.box((x + 0.56 * s, 0, 1.38), (0.13, 0.68, 0.2), dk, leg, bevel=0.04)
            b.cyl((x + 0.63 * s, 0, 1.36), 0.05, 0.04, m("metal", "#8a8a90", 0.4, 1.0), leg, rot=Y90, seg=12)
    if patch:
        p = m("cloth", patch, 0.9)
        b.box((-0.5, -0.555, 1.12), (0.46, 0.06, 0.42), p, "RightLeg", bevel=0.01, rot=(0, 0.1, 0))
        for a, c in (((-0.71, 0.93), (-0.71, 1.31)), ((-0.29, 0.93), (-0.29, 1.31)), ((-0.7, 0.92), (-0.3, 0.92)), ((-0.7, 1.32), (-0.3, 1.32))):
            stitches(b, (a[0], -0.59, a[1]), (c[0], -0.59, c[1]), st, "RightLeg", 6, 0.012)


def zipper(b, z0, z1, y, mt, pull):
    for i in range(int((z1 - z0) / 0.045)):
        b.box(((-1) ** i * 0.018, y, z0 + i * 0.045), (0.06, 0.03, 0.028), mt, "Torso", bevel=0.004, seg=1)
    b.box((0, y - 0.03, z1), (0.08, 0.04, 0.1), pull, "Torso", bevel=0.015)
    b.box((0, y - 0.05, z1 - 0.12), (0.05, 0.02, 0.16), pull, "Torso", bevel=0.01)


def hood(b, mt, inner, y=0.0):
    """A folded-down hood: a thick roll around the neck and the bag on the back."""
    n = 26
    for i in range(n):
        a = math.pi * 2 * i / n
        f = 0.5 - 0.5 * math.cos(a)                                                 # 0 = front, 1 = back
        b.sphere((math.sin(a) * 0.74, -math.cos(a) * 0.52 + 0.06 + 0.14 * f, 3.98 + 0.12 * f), 0.2, mt, "Torso", scale=(1.0, 0.9, 0.85 + 0.35 * f), seg=12)
    b.sphere((0, 0.64, 3.62), 0.66, mt, "Torso", scale=(1.15, 0.52, 0.85), seg=24)
    b.sphere((0, 0.42, 4.05), 0.55, inner, "Torso", scale=(1.05, 0.5, 0.3), seg=20)


def hoodie(b, skin, main="#3a4a6a", pants="#4a4436", shoe="#c8302c", accent="#f0b030"):
    """Big hoodie with drawstrings, pouch pocket, ribbed cuffs, a lightning patch; cargo trousers and sneakers."""
    mt, dk, ac = m("knit", main, 0.9), m("knit", shade(main, 0.72), 0.9), m("cloth", accent, 0.7)
    met = m("metal", "#b8b8c0", 0.3, 1.0)
    b.box((0, 0, 3.05), (2.06, 1.08, 1.9), mt, "Torso", bevel=0.12, seg=4)
    ribs(b, dk, "Torso", 0, 2.14, 2.04, 1.06, 0.24, 26)
    hood(b, mt, dk)
    b.box((0, -0.57, 2.62), (1.2, 0.1, 0.62), mt, "Torso", bevel=0.05)                                              # pouch
    for s in (1, -1):
        b.box((0.55 * s, -0.625, 2.64), (0.06, 0.03, 0.5), dk, "Torso", bevel=0.01, rot=(0, -0.28 * s, 0))
        b.cyl((0.24 * s, -0.60, 3.72), 0.05, 0.03, met, "Torso", rot=X90, seg=14)
        b.cyl((0.25 * s, -0.63, 3.43), 0.028, 0.56 + 0.08 * s, ac, "Torso", rot=(0.02, 0.05 * s, 0), seg=8)
        b.cyl((0.27 * s, -0.63, 3.13 - 0.04 * s), 0.04, 0.12, met, "Torso", seg=10)
    folds(b, mt, "Torso", 0, (2.34, 2.42), 1.5, y=-0.53)
    for p, sz, r in (((0.62, -0.555, 3.42), (0.12, 0.04, 0.3), 0.5), ((0.60, -0.555, 3.24), (0.24, 0.04, 0.08), 0.1), ((0.58, -0.555, 3.08), (0.1, 0.04, 0.28), 0.5)):
        b.box(p, sz, ac, "Torso", bevel=0.01, rot=(0, r, 0))
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 3.2), (1.05, 1.05, 1.6), mt, arm, bevel=0.14, seg=4)
        folds(b, mt, arm, 1.5 * s, (2.92, 3.05, 2.55), 0.92, y=-0.51)
        ribs(b, dk, arm, 1.5 * s, 2.36, 0.94, 0.94, 0.24, 12)
        b.box((1.5 * s + 0.53 * s, 0, 3.35), (0.03, 0.34, 0.9), ac, arm, bevel=0.01)
    hands(b, skin)
    trousers(b, pants, "canvas", cargo=True)
    sneakers(b, shoe)


def raincoat(b, skin, main="#f2b21c", pants="#2c3448", boot="#b8201c"):
    """Glossy yellow raincoat with hood, storm flap, snaps and flap pockets; rubber boots."""
    mt, dk = m("vinyl", main, 0.22), m("vinyl", shade(main, 0.78), 0.25)
    met, st = m("metal", "#d8d8e0", 0.25, 1.0), m("cloth", shade(main, 0.6), 0.7)
    trousers(b, pants, "denim", z0=0.9)
    boots(b, boot, trim="#cfc9ba")
    b.box((0, 0, 3.0), (2.08, 1.1, 2.0), mt, "Torso", bevel=0.10, seg=4)
    for s, arm, leg in SIDES:                                                                                      # the skirt of the coat, split per leg
        b.box((0.53 * s, 0, 1.62), (1.08, 1.16, 0.86), mt, leg, bevel=0.07)
        b.box((0.53 * s, 0, 1.24), (1.12, 1.2, 0.1), dk, leg, bevel=0.03)
        b.box((1.5 * s, 0, 3.12), (1.08, 1.08, 1.76), mt, arm, bevel=0.12, seg=4)
        folds(b, mt, arm, 1.5 * s, (2.9, 3.06), 0.92, y=-0.525)
        b.box((1.5 * s, 0, 2.32), (1.14, 1.14, 0.2), dk, arm, bevel=0.05)
        button(b, 1.5 * s + 0.25 * s, -0.58, 2.32, met, arm, 0.05)
        b.box((0.58 * s, -0.6, 2.52), (0.62, 0.1, 0.42), mt, "Torso", bevel=0.04)                                  # pockets
        b.box((0.58 * s, -0.63, 2.72), (0.7, 0.1, 0.2), dk, "Torso", bevel=0.04)
        button(b, 0.58 * s, -0.69, 2.70, met, r=0.05)
    b.box((0.06, -0.575, 2.95), (0.42, 0.08, 1.9), dk, "Torso", bevel=0.03)                                         # storm flap
    for k in range(5):
        button(b, 0.06, -0.63, 2.2 + k * 0.38, met, r=0.06)
    for x in (-0.12, 0.24):
        stitches(b, (x, -0.625, 2.05), (x, -0.625, 3.85), st, "Torso", 24, 0.01)
    b.box((0, -0.02, 3.55), (2.12, 1.14, 0.05), dk, "Torso", bevel=0.02)                                            # yoke seam
    hood(b, mt, dk)
    hands(b, skin)


def varsity(b, skin, main="#1f3a78", sleeve="#cdbf9f", pants="#3e5a86", shoe="#b8342c", letter="#f0b030"):
    """Varsity jacket: wool body, leather sleeves, striped ribbing, chenille star, snaps; rolled jeans."""
    mt, sl, ac = m("knit", main, 0.95), m("leather", sleeve, 0.5), m("cloth", letter, 0.8)
    tee, met = m("cloth", "#cfccc4", 0.9), m("metal", "#e0c070", 0.3, 1.0)
    b.box((0, 0, 3.0), (1.96, 0.98, 1.96), tee, "Torso", bevel=0.08)
    for s in (1, -1):
        b.box((0.60 * s, -0.03, 3.05), (0.90, 1.08, 1.9), mt, "Torso", bevel=0.08, seg=4)                             # open front
        b.box((0.17 * s, -0.575, 3.0), (0.07, 0.05, 1.7), ac, "Torso", bevel=0.015)
        for k in range(5):
            button(b, 0.27 * s, -0.585, 2.36 + k * 0.34, met, r=0.05)
        b.box((0.66 * s, -0.58, 2.6), (0.07, 0.05, 0.5), sl, "Torso", bevel=0.02, rot=(0, 0.35 * s, 0))                # slanted pocket
        ribs(b, mt, "Torso", 0.60 * s, 2.14, 0.92, 1.08, 0.26, 12)
        b.box((0.60 * s, 0, 2.18), (0.98, 1.16, 0.05), ac, "Torso", bevel=0.01)
        b.box((0.60 * s, 0, 2.08), (0.98, 1.16, 0.05), ac, "Torso", bevel=0.01)
    b.box((0, 0.5, 3.0), (1.9, 0.12, 1.9), mt, "Torso", bevel=0.04)
    for i in range(24):                                                                                            # ribbed collar
        a = 0.5 + (2 * math.pi - 1.0) * i / 23
        b.cyl((math.sin(a) * 0.72, -math.cos(a) * 0.5 + 0.04, 4.04), 0.085, 0.24, mt if i % 6 not in (2, 3) else ac, "Torso", seg=8)
    b.cyl((0.62, -0.57, 3.42), 0.29, 0.05, sl, "Torso", rot=X90, seg=30)                                             # star patch
    star(b, (0.62, -0.60, 3.42), 0.23, ac)
    b.cyl((0, 0.57, 3.15), 0.64, 0.05, sl, "Torso", rot=X90, seg=36)
    star(b, (0, 0.60, 3.15), 0.54, ac)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 3.2), (1.04, 1.04, 1.6), sl, arm, bevel=0.14, seg=4)
        folds(b, sl, arm, 1.5 * s, (2.9, 3.04, 2.58), 0.9, y=-0.51)
        ribs(b, mt, arm, 1.5 * s, 2.36, 0.94, 0.94, 0.26, 12)
        b.box((1.5 * s, 0, 2.36), (1.02, 1.02, 0.06), ac, arm, bevel=0.01)
        for z in (3.45, 3.3):
            b.box((1.5 * s, 0, z), (1.07, 1.07, 0.07), ac if z > 3.4 else mt, arm, bevel=0.015)
    hands(b, skin)
    trousers(b, pants, "denim", stitch="#d8a050", cuff=shade(pants, 1.35), patch="#c84a30")
    sneakers(b, shoe, lace="#f0b030")


def sweater(b, skin, main="#b8222a", pants="#3a4a3c", boot="#6a4024", light="#d8d0c0", green="#2e7a44"):
    """Christmas sweater: knitted bands with a tree, snowflakes and zigzags made of stitches, and a long scarf."""
    mt, wh, gr, dk = m("knit", main, 0.95), m("knit", light, 0.95), m("knit", green, 0.95), m("knit", shade(main, 0.7), 0.95)
    b.box((0, 0, 3.05), (2.06, 1.08, 1.9), mt, "Torso", bevel=0.11, seg=4)
    ribs(b, dk, "Torso", 0, 2.13, 2.06, 1.08, 0.22, 26)
    wh, gr, ye, br = (m("plain", x, 0.95) for x in (light, green, "#f0c040", "#6a4024"))
    c = 0.075                                                                                                      # one stitch

    def px(u, z, mm, bone="Torso", x0=0.0, y=-0.548):
        for s in (-1, 1):
            b.sphere((x0 + u, s * abs(y), z), c * 0.62, mm, bone, scale=(1.05, 0.42, 0.95), seg=8)
    for z0, mm in ((3.70, wh), (2.42, wh)):                                                                         # zigzag bands
        for i in range(-13, 14):
            px(i * c, z0 + abs((i % 6) - 3) * c * 0.9, mm)
            if i % 6 == 3:
                px(i * c, z0 + 3.2 * c, gr)
    for r_, wd in enumerate((0, 1, 2, 1, 2, 3, 2, 3, 4)):                                                             # tree
        for i in range(-wd, wd + 1):
            px(i * c, 3.52 - r_ * c, gr if (i * 3 + r_) % 5 else ye)
    px(0, 3.60, ye)
    for k in range(2):
        px(0, 3.52 - (9 + k) * c, br)
    for sx in (-1, 1):                                                                                              # snowflakes
        for k in range(8):
            a = k * math.pi / 4
            for r_ in (1, 2) if k % 2 else (1, 2, 3):
                px(sx * 0.66 + math.cos(a) * r_ * c, 3.14 + math.sin(a) * r_ * c, wh)
        px(sx * 0.66, 3.14, wh)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 3.2), (1.05, 1.05, 1.6), mt, arm, bevel=0.13, seg=4)
        ribs(b, dk, arm, 1.5 * s, 2.36, 0.94, 0.94, 0.24, 12)
        for i in range(-6, 7):
            px(i * c, 3.2 + abs((i % 6) - 3) * c, wh, arm, 1.5 * s, -0.535)
            px(i * c, 2.98, gr if i % 2 else wh, arm, 1.5 * s, -0.535)
    scarf(b, green, light)
    hands(b, skin)
    trousers(b, pants, "canvas", z0=0.8)
    boots(b, boot, trim=light, top=0.85)


def scarf(b, c1="#c8202c", c2="#d8d0c0", tail=1.25):
    """Thick knitted scarf: two wraps around the neck, a striped tail with fringe."""
    a_, b_ = m("knit", c1, 0.95), m("knit", c2, 0.95)
    n = 34
    for ring, (r, z) in enumerate(((0.80, 3.98), (0.86, 4.13))):
        for i in range(n):
            a = 2 * math.pi * i / n
            b.sphere((math.sin(a) * r, -math.cos(a) * r * 0.76 + 0.02, z + 0.04 * math.sin(a * 2 + ring)), 0.155, a_ if (i // 4) % 3 else b_, "Torso", scale=(0.95, 0.95, 0.8), seg=10)
    k = int(tail / 0.13)
    for i in range(k):
        b.box((0.74 + 0.02 * math.sin(i), -0.69 + 0.02 * math.cos(i * 1.3), 3.84 - i * 0.13), (0.42, 0.13, 0.15), a_ if (i // 2) % 3 else b_, "Torso", bevel=0.045, rot=(0, 0.04 * math.sin(i * 1.7), 0))
    for i in range(7):
        b.cyl((0.57 + i * 0.057, -0.69, 3.84 - k * 0.13 - 0.06), 0.022, 0.2, b_ if i % 2 else a_, "Torso", rot=(0, (i - 3) * 0.05, 0), seg=6)


def fur(points, normals, size=0.16, seed=5):
    """Fluffy trim: pointed tufts at the points. Returns (verts, faces, colours) for sculpt.add_mesh."""
    h = H.Hair(seed)
    for p, n in zip(points, normals):
        p, n = np.array(p, float), np.array(n, float)
        for _ in range(9):
            d = n + h.r.normal(0, 0.5, 3)
            d /= np.linalg.norm(d)
            q = p + h.r.normal(0, 0.05, 3)
            h.lock([q - d * 0.03, q + d * size * 0.6, q + d * size + [0, 0, -size * 0.25]], size * 0.36, seg=5, n=5, root=0.9, centre=p - n, shade=h.u(0.82, 1.0), full=0.3, grooves=1)
    return h.mesh()


def toggle_coat(b, skin, main="#3c5a7c", pants="#33302e", boot="#4a2c1a", lining="#d6ccb8", rig=None):
    """Winter duffle coat with wooden toggles, rope loops, flap pockets and fluffy trim on hood, cuffs and hem."""
    mt, dk = m("canvas", main, 0.95), m("canvas", shade(main, 0.75), 0.95)
    rope, wood = m("cloth", "#d8c090", 0.8), m("wood", "#8a5428", 0.6)
    trousers(b, pants, "canvas", z0=0.9)
    boots(b, boot, trim=lining)
    b.box((0, 0, 3.0), (2.1, 1.12, 2.0), mt, "Torso", bevel=0.10, seg=4)
    b.box((0, -0.575, 2.95), (0.5, 0.06, 1.95), dk, "Torso", bevel=0.02)
    for k in range(4):                                                                                             # toggles
        z = 2.3 + k * 0.44
        b.cyl((0.02, -0.68, z), 0.06, 0.34, wood, "Torso", rot=Y90, seg=12, radius2=0.045)
        for s in (1, -1):
            for q in (0.05, -0.05):
                b.cyl((0.27 * s, -0.625, z + q), 0.022, 0.42, rope, "Torso", rot=(0, Y90[1] + q * s * 1.5, 0), seg=8)
            b.box((0.52 * s, -0.60, z), (0.17, 0.05, 0.2), m("leather", "#6a4024", 0.5), "Torso", bevel=0.03)
    P, N, bones = [], [], []
    for s, arm, leg in SIDES:
        b.box((0.54 * s, 0, 1.55), (1.10, 1.18, 1.0), mt, leg, bevel=0.07)
        b.box((0.68 * s, -0.62, 1.86), (0.62, 0.09, 0.18), dk, leg, bevel=0.03)
        b.box((1.5 * s, 0, 3.12), (1.1, 1.1, 1.76), mt, arm, bevel=0.13, seg=4)
        folds(b, mt, arm, 1.5 * s, (2.9, 3.06), 0.94, y=-0.535)
        for cx, z, hw, hd, bone in ((1.5 * s, 2.32, 0.56, 0.56, arm), (0.54 * s, 1.08, 0.56, 0.6, leg)):
            b.box((cx, 0, z), (hw * 2, hd * 2, 0.2), m("plain", lining, 0.95), bone, bevel=0.06)
            pp, nn = [], []
            for i in range(44):
                a = 2 * math.pi * i / 44
                q = max(abs(math.cos(a)), abs(math.sin(a)))
                pp.append((cx + math.cos(a) / q * hw, -math.sin(a) / q * hd * -1, z + 0.05 * math.sin(i * 2.1)))
                nn.append((math.cos(a), math.sin(a), 0))
            P.append(pp); N.append(nn); bones.append(bone)
    hood(b, mt, m("plain", lining, 0.95))
    pp = [(math.sin(a) * 0.86, -math.cos(a) * 0.64 + 0.10 + 0.07 * (1 - math.cos(a)), 4.08 + 0.05 * (1 - math.cos(a))) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)]
    P.append(pp); N.append([(math.sin(a), -math.cos(a), 0.6) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)]); bones.append("Torso")
    hands(b, skin)
    b.fur = [(bone, fur([(x, -y, z) for x, y, z in p], [(x, -y, z) for x, y, z in n], 0.17), lining) for p, n, bone in zip(P, N, bones)]


def toy_soldier(b, skin, main="#c01c28", pants="#22356e", gold="#f0b838", boot="#17151c"):
    """Nutcracker uniform: braided front, epaulettes with fringe, sash, belt and shiny knee boots."""
    mt, dk = m("plain", main, 0.35), m("plain", shade(main, 0.7), 0.4)
    go, wh = m("metal", gold, 0.28, 1.0), m("plain", "#cfcac0", 0.4)
    gc = m("cloth", gold, 0.6)
    trousers(b, pants, "plain", z0=0.95)
    for s, _, leg in SIDES:
        b.box((0.5 * s + 0.505 * s, 0, 1.35), (0.03, 0.2, 1.3), gc, leg, bevel=0.008)
    boots(b, boot, trim=gold, top=1.0)
    b.box((0, 0, 3.0), (2.06, 1.08, 2.0), mt, "Torso", bevel=0.09, seg=4)
    b.box((0, -0.55, 3.08), (0.96, 0.05, 1.6), dk, "Torso", bevel=0.02)
    for k in range(5):                                                                                             # braid + buttons
        z = 2.52 + k * 0.31
        for s in (1, -1):
            for q in (0.045, -0.045):
                b.cyl((0.24 * s, -0.59, z + q), 0.026, 0.46, gc, "Torso", rot=Y90, seg=8)
            b.sphere((0.50 * s, -0.59, z), 0.075, gc, "Torso", scale=(1, 0.5, 1.2), seg=12)
        b.sphere((0, -0.61, z), 0.072, go, "Torso", seg=16)
    b.box((0, 0, 2.18), (2.12, 1.14, 0.28), wh, "Torso", bevel=0.03)
    b.box((0, -0.59, 2.18), (0.44, 0.08, 0.38), go, "Torso", bevel=0.03)
    b.box((0, -0.64, 2.18), (0.26, 0.05, 0.2), dk, "Torso", bevel=0.02)
    b.box((0, 0, 4.0), (1.3, 0.98, 0.26), dk, "Torso", bevel=0.05)
    for z in (3.9, 4.1):
        b.box((0, 0, z), (1.34, 1.02, 0.05), gc, "Torso", bevel=0.01)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.03, 1.03, 1.76), mt, arm, bevel=0.1, seg=4)
        b.box((x, 0, 2.42), (1.1, 1.1, 0.36), dk, arm, bevel=0.04)
        for z in (2.25, 2.6):
            b.box((x, 0, z), (1.13, 1.13, 0.06), gc, arm, bevel=0.012)
        b.box((x, 0, 2.13), (0.92, 0.92, 0.3), wh, arm, bevel=0.1)                                                  # white gloves
        b.cyl((x, 0, 4.04), 0.52, 0.12, go, arm, seg=30)                                                            # epaulette
        b.sphere((x, 0, 4.09), 0.42, gc, arm, scale=(1, 1, 0.22), seg=20)
        for i in range(30):
            a = 2 * math.pi * i / 30
            b.cyl((x + math.cos(a) * 0.52, math.sin(a) * 0.52, 3.88), 0.035, 0.3, gc, arm, seg=6)
            b.sphere((x + math.cos(a) * 0.52, math.sin(a) * 0.52, 3.73), 0.045, go, arm, seg=8)


OUTFITS = dict(hoodie=hoodie, raincoat=raincoat, varsity=varsity, sweater=sweater, toggle_coat=toggle_coat, toy_soldier=toy_soldier)


def finish(b, rig, name):
    """Turn the builder into an object and add the fluffy trim, if the outfit has any."""
    import sculpt as S
    ob = b.to_object(name, rig)
    for i, (bone, (v, f, c), col) in enumerate(getattr(b, "fur", [])):
        o = S.add_mesh(f"Fur{i}", v, f, L.mat("hair_fur" + col[1:], col, 0.8), c)
        for g in L.BONES:
            vg = o.vertex_groups.new(name=g)
            if g == bone:
                vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
        o.parent = rig
        o.modifiers.new("Armature", "ARMATURE").object = rig
    return ob


if __name__ == "__main__":
    looks = dict(hoodie=("anime_storm", "#e8eef8", "#4a7ad0", "#f0c8a0"), raincoat=("anime_ghost", "#7f97a8", "#d8eef4", "#b9c0bd"), varsity=("anime_shadow", "#3a3858", "#d02840", "#c88c64"),
                 sweater=("anime_buns", "#a8381e", "#fbf4ea", "#f4d0b0"), toggle_coat=("anime_hero", "#c87830", None, "#f0c8a0"), toy_soldier=("anime_villain", "#3a2418", None, "#8a5638"))
    for w in sys.argv[1:] or OUTFITS:
        L.reset()
        rig = L.make_rig("OutfitRig")
        b = L.Builder(L.BONES)
        st, col, col2, sk = looks[w]
        skin = L.mat("skin", sk, 0.55)
        OUTFITS[w](b, skin)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#2e9a50", 0.7), streak=L.mat("streak_main", col2, 0.42) if col2 else None)
        finish(b, rig, "Outfit")
        L.export_glb(os.path.join(os.path.dirname(__file__), "..", "assets", f"outfit_{w}.glb"))
        print("outfit", w)
