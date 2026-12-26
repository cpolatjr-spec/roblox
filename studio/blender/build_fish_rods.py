"""The five rods of "In This Town, You Can Fish for ANYTHING" (the showpieces). -> assets/fr_rods.glb
Every rod lies along +Z (page: +y), the hand at 0, the tip at TIP; it bends towards +X (page shader). Reels are own objects (axis = Blender Y) so they can turn.
Objects: rod1..rod5, reel1..reel5, hook4 (gold), hook5 (red claw).
"""
import math
import os
import random
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import samurai as Z  # noqa: E402
from clothes import m, shade  # noqa: E402

PI, OUT = math.pi, os.path.join(os.path.dirname(__file__), "..", "assets")
metal = lambda c, r=0.3: m("metal", c, r, 1.0)
glow = lambda c: L.mat("glow_" + c[1:], c, 0.4)
gloss = lambda c: m("gloss", c, 0.12)
TIP = 7.4


def rod(b, r0, r1, z0, z1, mt, n=60, f=lambda t: 1.0, wob=0.0, seg=14, x=0, y=0):
    t = np.linspace(0, 1, n)
    P = np.stack([x + wob * np.sin(t * 17) * (1 - t), y + wob * np.cos(t * 13) * (1 - t), z0 + (z1 - z0) * t], -1)
    Z.tube(b, P, lambda u: (r0 + (r1 - r0) * u) * f(u), mt, None, seg=seg)


def ring(b, z, R, r, mt, x=0.0, up=True, seg=18):
    t = np.linspace(0, 2 * PI, seg + 1)
    P = np.stack([x + np.cos(t) * R, np.sin(t) * R, np.full(seg + 1, z)], -1)
    Z.tube(b, P, r, mt, None, seg=7)


def guides(b, mt, r=0.09, zs=(2.2, 3.5, 4.7, 5.7, 6.5, 7.1), stem=None):
    for i, z in enumerate(zs):
        k = r * (1.5 - 0.12 * i)
        ring(b, z, k, k * 0.2, mt, x=k + 0.10)
        Z.tube(b, [(0.03, 0, z - 0.16), (0.08, 0, z), (0.03, 0, z + 0.16)], k * 0.22, stem or mt, None, seg=6)


def wraps(b, z0, z1, r, cols):
    n = int((z1 - z0) / 0.075)
    for i in range(n):
        z = z0 + (z1 - z0) * (i + 0.5) / n
        b.cyl((0, 0, z), r * (1 + 0.04 * (i % 2)), 0.078, cols[i % len(cols)], None, rot=(0.10, 0.06, 0), seg=16)


def spiral(b, z0, z1, R, turns, r, mt, ph=0.0, n=160, taper=0.7):
    t = np.linspace(0, 1, n)
    a = t * turns * 2 * PI + ph
    k = R * (1 - taper * t)
    Z.tube(b, np.stack([np.cos(a) * k, np.sin(a) * k, z0 + (z1 - z0) * t], -1), lambda u: r * (1 - taper * u) if not callable(r) else r(u), mt, None, seg=7)


def crystal(b, p, d, ln, r, mt):
    p, d = np.array(p, float), np.array(d, float)
    d /= np.linalg.norm(d)
    P = [p, p + d * ln * 0.12, p + d * ln * 0.72, p + d * ln]
    Z.tube(b, [tuple(q) for q in P], lambda u: r * (0.75 if u < 0.1 else 1.0 if u < 0.8 else 0.02), mt, None, seg=6)


def coral(b, p, d, ln, r, mt, tip, depth, R):
    p, d = np.array(p, float), np.array(d, float)
    d /= np.linalg.norm(d)
    q = p + d * ln
    Z.tube(b, [tuple(p), tuple((p + q) / 2 + np.array([R.uniform(-1, 1), R.uniform(-1, 1), 0]) * ln * 0.10), tuple(q)], lambda t: r * (1 - 0.35 * t), mt, None, seg=8)
    b.sphere(tuple(q), r * 0.85, tip if depth <= 1 else mt, None, seg=9)
    if depth > 1:
        for k in range(2):
            coral(b, q, d + np.array([R.uniform(-0.8, 0.8), R.uniform(-0.8, 0.8), R.uniform(0.0, 0.5)]), ln * R.uniform(0.6, 0.8), r * 0.68, mt, tip, depth - 1, R)


def hook(b, r, w, mt, tip=None, barb=True):
    a = np.linspace(0, 1.2 * PI, 26)
    P = [(0, 0, 0), (0, 0, -r * 1.2), (0, 0, -r * 2.2)] + [(r - r * math.cos(q), 0, -r * 2.2 - r * math.sin(q)) for q in a[1:]]
    Z.tube(b, P, lambda t: w * (1 + 0.4 * math.sin(PI * t)) * (1 - 0.92 * max(0, (t - 0.82) / 0.18)), mt, None, seg=12)
    e = P[-1]
    if barb:
        Z.tube(b, [(e[0] + r * 0.02, 0, e[2] - r * 0.40), (e[0] - r * 0.30, 0, e[2] - r * 0.62)], lambda t: w * 0.7 * (1 - t) + 0.004, mt, None, seg=8)
    t = np.linspace(0, 2 * PI, 22)
    Z.tube(b, np.stack([np.cos(t) * r * 0.26, np.zeros(22), r * 0.24 + np.sin(t) * r * 0.26], -1), w * 0.5, mt, None, seg=8)


def emit(b, name, parent=None, loc=(0, 0, 0)):
    o = b.to_object(name)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def main():
    L.reset()
    B = L.Builder
    brass, iron = metal("#c8923a"), metal("#5a5e68")
    # 1 COMMON: bamboo, string, a rusty bell, a cork float
    b = B()
    ba, bd, st = m("bread", "#c8a052", 0.7), m("bread", "#8a6a30", 0.7), m("canvas", "#e8dcc0", 0.95)
    rod(b, 0.15, 0.05, -1.3, TIP, ba, f=lambda t: 1 + 0.10 * abs(math.cos(t * PI * 9)) ** 14)
    for k in range(10):
        z = -1.3 + (TIP + 1.3) * k / 9
        b.cyl((0, 0, z), 0.165 - 0.0117 * k, 0.05, bd, None, seg=14)
    wraps(b, -1.0, 0.75, 0.175, [m("cloth", "#a83a28", 0.9), m("cloth", "#8a2c20", 0.9)])
    for z in (2.6, 4.4, 6.2):
        wraps(b, z, z + 0.32, 0.12 - 0.008 * z, [st])
    ring(b, TIP - 0.05, 0.09, 0.022, iron, x=0.10)
    ru, rd = metal("#9a5a34", 0.7), metal("#6a3a20", 0.8)                                       # the bell
    Z.tube(b, [(0.05, 0, 6.72), (0.30, 0, 6.66), (0.36, 0, 6.42)], 0.03, iron, None, seg=7)
    for z, r, h in ((6.33, 0.10, 0.10), (6.22, 0.17, 0.16), (6.08, 0.20, 0.14), (5.98, 0.25, 0.08)):
        b.cyl((0.36, 0, z), r, h, ru if h > 0.08 else rd, None, radius2=r * 0.82, seg=20)
    b.sphere((0.36, 0, 5.92), 0.075, rd, None, seg=12)
    b.cyl((0.0, 0.0, 0.95), 0.19, 0.12, brass, None, seg=16)
    b.box((0.17, 0, 1.15), (0.16, 0.16, 0.7), m("wood", "#6a4226", 0.8), None, bevel=0.03)
    r1 = emit(b, "rod1")
    b = B()
    wd = m("wood", "#a8743c", 0.8)
    for y in (-0.17, 0.17):
        b.cyl((0, y, 0), 0.36, 0.06, wd, None, rot=(PI / 2, 0, 0), seg=28)
        for k in range(5):
            a = k * 2 * PI / 5
            b.cyl((math.cos(a) * 0.22, y * 1.16, math.sin(a) * 0.22), 0.05, 0.05, bd, None, rot=(PI / 2, 0, 0), seg=10)
    for k in range(5):
        ring_ = np.linspace(0, 2 * PI, 24)
        Z.tube(b, np.stack([np.cos(ring_) * 0.25, np.full(24, -0.12 + 0.06 * k), np.sin(ring_) * 0.25], -1), 0.035, st, None, seg=6)
    b.box((0.13, -0.24, 0.0), (0.34, 0.05, 0.08), iron, None, bevel=0.015)
    b.cyl((0.27, -0.34, 0.0), 0.05, 0.2, wd, None, rot=(PI / 2, 0, 0), seg=10)
    emit(b, "reel1", r1, (0.52, 0, 1.15))

    # 2 RARE: blue glass with a frozen wave inside
    b = B()
    gl, gd, wh = L.mat("ice_rod", "#3aa8f0", 0.05), gloss("#1c5aa8"), gloss("#eaf6ff")
    rod(b, 0.19, 0.055, -0.2, TIP, gl, f=lambda t: 1 + 0.10 * math.sin(t * 40) * (1 - t))
    spiral(b, 0.9, 6.6, 0.155, 9, 0.045, wh, taper=0.72)
    spiral(b, 0.9, 6.6, 0.165, 9, 0.028, glow("#8ae0ff"), ph=0.7, taper=0.72)
    rod(b, 0.20, 0.17, -1.3, 0.8, gd)
    si = metal("#c8d8e8", 0.2)
    for z in (-1.3, -0.62, 0.05, 0.75):
        b.cyl((0, 0, z), 0.235, 0.12, si, None, seg=24)
        ring(b, z + 0.09, 0.22, 0.03, glow("#8ae0ff"))
    for k in range(5):                                                                            # a crest of foam: the wave that curls round the reel seat
        a = np.linspace(-0.3, 4.4, 26)
        rr = 0.62 * np.exp(-0.30 * a) * (1 - 0.10 * k)
        Z.tube(b, np.stack([0.22 + 0.42 - np.cos(a) * rr * 0.9, np.full(26, (k - 2) * 0.085), 2.25 + np.sin(a) * rr], -1), lambda t: 0.075 * (1 - t) + 0.012, (gl, gloss("#5ac0f4"), wh, gloss("#5ac0f4"), gl)[k], None, seg=8)
    for k in range(9):
        a = k * 0.7
        b.sphere((0.60 + 0.30 * math.cos(a), 0.10 * (-1) ** k, 2.62 + 0.22 * math.sin(a)), 0.045 + 0.015 * (k % 3), wh, None, seg=8)
    guides(b, si)
    b.cyl((0, 0, -1.42), 0.13, 0.14, si, None, seg=18)
    b.sphere((0, 0, -1.58), 0.16, glow("#8ae0ff"), None, seg=16)
    b.box((0.20, 0, 1.15), (0.18, 0.18, 0.8), si, None, bevel=0.03)
    r2 = emit(b, "rod2")
    b = B()
    for y in (-0.20, 0.20):
        b.cyl((0, y, 0), 0.42, 0.06, si, None, rot=(PI / 2, 0, 0), seg=32)
        b.cyl((0, y * 1.2, 0), 0.30, 0.04, gl, None, rot=(PI / 2, 0, 0), seg=30)
        for k in range(8):                                                                         # a small storm: spiral arms
            a = np.linspace(0, 1.6, 12) + k * PI / 4
            rr = np.linspace(0.04, 0.32, 12)
            Z.tube(b, np.stack([np.cos(a) * rr, np.full(12, y * 1.32), np.sin(a) * rr], -1), 0.018, wh if k % 2 else glow("#8ae0ff"), None, seg=5)
    b.cyl((0, 0, 0), 0.30, 0.36, gd, None, rot=(PI / 2, 0, 0), seg=26)
    b.box((0.15, -0.31, 0), (0.40, 0.05, 0.09), si, None, bevel=0.02)
    b.sphere((0.33, -0.40, 0), 0.09, gl, None, seg=14)
    emit(b, "reel2", r2, (0.60, 0, 1.15))

    # 3 EPIC: twisted black wood, purple crystals, the star map
    b = B()
    bk, bk2, pu, pd, go = m("wood", "#2a2230", 0.7), m("wood", "#3a2c44", 0.7), glow("#a850ff"), gloss("#6a2ac0"), metal("#d8b050", 0.25)
    for k in range(3):
        spiral(b, -1.3, TIP, 0.11, 4.2, 0.115, (bk, bk2, bk)[k], ph=k * 2 * PI / 3, n=200, taper=0.72)
    rod(b, 0.10, 0.035, -1.3, TIP, pu, seg=8)
    R = random.Random(5)
    for z, n, s in ((1.95, 7, 0.62), (3.1, 6, 0.46), (4.2, 5, 0.36), (5.2, 5, 0.28), (6.1, 4, 0.22), (-1.35, 6, 0.30)):
        for k in range(n):
            a = 2 * PI * k / n + z
            d = (math.cos(a), math.sin(a), 0.7 * (1 if z > 0 else -1) + R.uniform(0, 0.5))
            crystal(b, (math.cos(a) * 0.08, math.sin(a) * 0.08, z), d, s * R.uniform(0.7, 1.15), 0.075 * s / 0.45, pu if k % 3 == 0 else pd)
    wraps(b, -0.95, 0.7, 0.225, [m("leather", "#4a2a6a", 0.6), m("leather", "#3a2054", 0.6)])
    for z in (-0.98, 0.74):
        b.cyl((0, 0, z), 0.27, 0.10, go, None, seg=22)
    guides(b, go)
    b.box((0.20, 0, 1.15), (0.18, 0.18, 0.7), go, None, bevel=0.03)
    r3 = emit(b, "rod3")
    b = B()
    nv = gloss("#141034")
    b.cyl((0, 0, 0), 0.46, 0.30, nv, None, rot=(PI / 2, 0, 0), seg=36)
    for y in (-0.17, 0.17):
        t = np.linspace(0, 2 * PI, 40)
        for rr, w in ((0.47, 0.045), (0.32, 0.012), (0.19, 0.012)):
            Z.tube(b, np.stack([np.cos(t) * rr, np.full(40, y), np.sin(t) * rr], -1), w, go, None, seg=6)
        Q = [(R.uniform(0.05, 0.42), R.uniform(0, 2 * PI)) for _ in range(16)]
        for j, (rr, a) in enumerate(Q):
            b.sphere((rr * math.cos(a), y, rr * math.sin(a)), 0.026 if j % 4 else 0.045, glow("#fff0b0") if j % 3 else pu, None, seg=7)
        for j in range(0, 10, 2):
            (r_, a_), (r2_, a2_) = Q[j], Q[j + 1]
            Z.tube(b, [(r_ * math.cos(a_), y, r_ * math.sin(a_)), (r2_ * math.cos(a2_), y, r2_ * math.sin(a2_))], 0.007, go, None, seg=4)
    b.sphere((0.32, -0.20, 0.0), 0.07, glow("#fff0b0"), None, seg=12)
    b.box((0.17, -0.25, 0), (0.44, 0.05, 0.08), go, None, bevel=0.02)
    b.sphere((0.36, -0.33, 0), 0.085, pd, None, seg=12)
    emit(b, "reel3", r3, (0.68, 0, 1.15))

    # 4 LEGENDARY: the spine of a golden dragon
    b = B()
    g1, g2, iv, re = metal("#f0b838", 0.22), metal("#a86a1c", 0.32), gloss("#f4e4c0"), glow("#ff6a20")
    rod(b, 0.10, 0.03, -1.2, TIP, re, seg=8)
    z, k = 1.75, 0
    while z < TIP - 0.1:
        s = 1 - 0.80 * (z - 1.75) / (TIP - 1.75)
        b.sphere((0, 0, z), 0.17 * s + 0.03, g1, None, scale=(1, 1, 0.82), seg=14)
        b.cyl((0, 0, z + 0.13 * s), 0.12 * s + 0.02, 0.10 * s, g2, None, seg=12)
        Z.tube(b, [(-0.08 * s, 0, z), (-0.30 * s, 0, z + 0.12 * s), (-0.52 * s, 0, z + 0.40 * s)], lambda t, s=s: 0.095 * s * (1 - t) + 0.006, iv if k % 2 else g1, None, seg=8, flat=0.55)     # back spikes
        for q in (1, -1):
            Z.tube(b, [(0, 0.08 * s * q, z), (0.10 * s, 0.27 * s * q, z + 0.05 * s), (0.26 * s, 0.30 * s * q, z + 0.20 * s)], lambda t, s=s: 0.055 * s * (1 - t) + 0.005, g2, None, seg=7)         # ribs
        z += 0.27 * s + 0.055
        k += 1
    for j in range(9):                                                                               # the grip: gold scales
        for q in range(8):
            a = 2 * PI * (q + 0.5 * (j % 2)) / 8
            b.sphere((math.cos(a) * 0.17, math.sin(a) * 0.17, -0.95 + 0.20 * j), 0.105, g1 if (q + j) % 3 else g2, None, scale=(0.5, 0.95, 1.2), rot=(0, 0, a), seg=9)
    Z.tube(b, [(0, 0, -1.1), (0.05, 0, -1.4), (0.24, 0, -1.65), (0.46, 0, -1.62), (0.52, 0, -1.42)], lambda t: 0.16 * (1 - t) + 0.02, g1, None, seg=12)            # tail
    b.cyl((0, 0, 0.86), 0.24, 0.12, g2, None, seg=22)
    guides(b, g1, r=0.10)
    # the dragon's head bites the reel: skull, horns, open jaws around x = 0.70
    for q in (1, -1):
        Z.tube(b, [(0.05, 0.13 * q, 1.62), (0.35, 0.20 * q, 1.80), (0.80, 0.17 * q, 1.78), (1.20, 0.07 * q, 1.60)], lambda t: 0.16 - 0.07 * t, g1, None, seg=10)
        Z.tube(b, [(0.05, 0.13 * q, 0.92), (0.35, 0.19 * q, 0.62), (0.80, 0.16 * q, 0.52), (1.14, 0.06 * q, 0.62)], lambda t: 0.12 - 0.05 * t, g2, None, seg=10)
        Z.tube(b, [(0.12, 0.16 * q, 1.86), (-0.22, 0.30 * q, 2.10), (-0.40, 0.36 * q, 2.52), (-0.30, 0.34 * q, 2.86)], lambda t: 0.085 * (1 - t) + 0.008, iv, None, seg=9)
        b.sphere((0.42, 0.24 * q, 1.86), 0.085, re, None, scale=(1.3, 0.7, 0.8), seg=12)
        Z.tube(b, [(0.26, 0.20 * q, 2.00), (0.44, 0.27 * q, 1.98), (0.62, 0.22 * q, 1.88)], 0.045, g2, None, seg=7)
        for j in range(5):
            x = 0.45 + 0.17 * j
            Z.tube(b, [(x, 0.15 * q * (1 - 0.13 * j), 1.68 - 0.02 * j), (x + 0.02, 0.14 * q * (1 - 0.13 * j), 1.48 - 0.04 * (j == 3))], lambda t: 0.042 * (1 - t) + 0.004, iv, None, seg=7)
            Z.tube(b, [(x - 0.03, 0.14 * q * (1 - 0.13 * j), 0.62), (x, 0.13 * q * (1 - 0.13 * j), 0.80)], lambda t: 0.038 * (1 - t) + 0.004, iv, None, seg=7)
    b.sphere((1.18, 0, 1.64), 0.12, g1, None, seg=12)
    r4 = emit(b, "rod4")
    b = B()
    for y in (-0.13, 0.13):
        b.cyl((0, y, 0), 0.32, 0.05, g1, None, rot=(PI / 2, 0, 0), seg=30)
        for j in range(6):
            a = j * PI / 3
            b.sphere((0.21 * math.cos(a), y * 1.25, 0.21 * math.sin(a)), 0.05, re, None, seg=8)
    for j in range(4):
        t = np.linspace(0, 2 * PI, 26)
        Z.tube(b, np.stack([np.cos(t) * 0.24, np.full(26, -0.09 + 0.06 * j), np.sin(t) * 0.24], -1), 0.036, glow("#ffd060"), None, seg=6)
    b.box((0.13, -0.22, 0), (0.36, 0.05, 0.08), g2, None, bevel=0.02)
    b.sphere((0.28, -0.30, 0), 0.085, re, None, seg=12)
    emit(b, "reel4", r4, (0.74, 0, 1.15))

    # 5 MYTHIC: red coral
    b = B()
    rc, rl = gloss("#d82a3a"), glow("#ff5a6a")
    R = random.Random(9)
    rod(b, 0.20, 0.06, -1.3, TIP, rc, wob=0.05, f=lambda t: 1 + 0.12 * math.sin(t * 55) * (1 - t))
    for z in np.arange(1.6, 6.9, 0.42):
        s = 1 - 0.70 * (z - 1.6) / 5.3
        a = z * 2.7
        coral(b, (0, 0, z), (math.cos(a), math.sin(a), 0.8), 0.46 * s, 0.075 * s, rc, rl, 3 if s > 0.55 else 2, R)
    for k in range(5):
        a = 2 * PI * k / 5
        coral(b, (0, 0, -1.2), (math.cos(a), math.sin(a), -0.7), 0.24, 0.07, rc, rl, 2, R)
    pe = gloss("#f0e4ea")
    for k in range(10):
        a = k * 1.9
        b.sphere((0.21 * math.cos(a), 0.21 * math.sin(a), -0.9 + 0.17 * k), 0.07, pe, None, seg=10)
    guides(b, metal("#a8b4c4"))
    b.box((0.20, 0, 1.15), (0.18, 0.18, 0.6), rc, None, bevel=0.05)
    r5 = emit(b, "rod5")
    b = B()                                                                                          # a nautilus
    a = np.linspace(0, 4.6 * PI, 90)
    rr = 0.045 * np.exp(0.155 * a)
    Z.tube(b, np.stack([np.cos(a) * rr, np.zeros(90), np.sin(a) * rr], -1), lambda t: 0.028 * math.exp(0.155 * 4.6 * PI * t) * 1.05, pe, None, seg=14, flat=1.0)
    for k in range(20):
        q = 2.2 * PI + k * 0.37
        r_ = 0.045 * math.exp(0.155 * q)
        for y in (1, -1):
            b.sphere((math.cos(q) * r_, y * 0.030 * math.exp(0.155 * q), math.sin(q) * r_), 0.05 + 0.02 * r_, rl if k % 2 else rc, None, scale=(1, 0.35, 1), seg=8)
    emit(b, "reel5", r5, (0.72, 0, 1.15))

    b = B()
    hook(b, 0.5, 0.10, g1)
    for k in range(4):
        b.cyl((0, 0, -0.18 - 0.16 * k), 0.15, 0.05, g2, None, seg=14)
    emit(b, "hook4")
    b = B()                                                                                            # the king's hook: three red claws
    for k in range(3):
        c = 2 * PI * k / 3
        q = np.linspace(0, 1.05 * PI, 24)
        P = [(0, 0, 0), (0, 0, -0.6)] + [((0.62 - 0.62 * math.cos(s)) * math.cos(c), (0.62 - 0.62 * math.cos(s)) * math.sin(c), -0.9 - 0.75 * math.sin(s)) for s in q]
        Z.tube(b, P, lambda t: 0.17 * (1 - 0.95 * t ** 1.6) + 0.004, rc, None, seg=10)
        coral(b, (0.25 * math.cos(c), 0.25 * math.sin(c), -1.35), (math.cos(c + 1), math.sin(c + 1), -0.6), 0.22, 0.05, rc, rl, 2, R)
    b.sphere((0, 0, 0.05), 0.20, rl, None, seg=14)
    emit(b, "hook5")
    L.export_glb(os.path.join(OUT, "fr_rods.glb"))


main()
