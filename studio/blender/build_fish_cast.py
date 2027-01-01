"""The cast of "In This Town, You Can Fish for ANYTHING": a sunny harbor town where everybody wears short oilskin, cork floats, hooks and rope.
Finn (the boy who makes the lures) carries his whole workshop on his coat; Prince Leo wears white and gold scale plates; the Fisher King and the queen are
beautiful from the front and EMPTY from the back: hollow shells with a line running out of them.

Run: .venv/bin/python blender/build_fish_cast.py [names]  -> assets/fr_<name>.glb   (names: see CAST)
Some materials are hidden until a shot asks for them (engine.js, def.show): metal_medal + cloth_medal, knit_sock, hair_brow.
"""
import math
import os
import random
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import samurai as Z  # noqa: E402
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
X90, Y90 = (PI / 2, 0, 0), (0, PI / 2, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
GOLD, BRASS, IRON = "#e2ac3c", "#c8923a", "#4a4e58"
metal = lambda c, r=0.3: m("metal", c, r, 1.0)
cork = lambda: m("bread", "#c89058", 0.9)
glass = lambda c: m("gloss", c, 0.08)


# ---------- hair of this film ----------
def anime_driftwood(h):
    """Finn: a dark mop that the sea wind never leaves alone; everything blows to one side, two tufts stand up."""
    line = H.hairline(0.40, 0.0, -0.38)
    h.cap(line, off=0.085)
    H.sides(h, 0.12, line, w=0.36, sw=0.16)
    for az, s0, up, ln, w in ((-2.9, 0.50, 0.15, 0.62, 0.56), (2.9, 0.48, 0.20, 0.66, 0.56), (-2.2, 0.54, 0.25, 0.58, 0.54), (2.2, 0.52, 0.30, 0.72, 0.58), (-1.5, 0.54, 0.35, 0.50, 0.50), (1.5, 0.52, 0.35, 0.74, 0.56),
                              (3.1, 0.28, 0.75, 0.72, 0.56), (-2.1, 0.32, 0.9, 0.62, 0.54), (2.1, 0.30, 0.8, 0.84, 0.58), (-1.1, 0.30, 1.2, 0.58, 0.50), (1.1, 0.28, 0.9, 0.84, 0.54), (0.3, 0.18, 1.3, 0.70, 0.48), (1.8, 0.05, 1.6, 0.90, 0.54)):
        h.spike(az, s0, H.rad(az, up) + [0.50, -0.10, 0], ln, w, bend=(0.34, -0.10, -0.16), th=w * 0.6)
    h.bangs(((0.05, -0.98, 0.00, 0.32), (0.20, -0.62, 0.14, 0.34), (0.32, -0.22, 0.07, 0.36), (0.36, 0.18, 0.19, 0.34), (0.40, 0.56, 0.09, 0.34), (0.45, 0.96, -0.08, 0.32)))
    H.ahoge(h)


def anime_prince(h):
    """Prince Leo: not one hair out of place. A long silky sweep over one eye, layered feathers that end in one perfect curve."""
    line = H.hairline(0.42, -0.06, -0.50)
    h.cap(line, off=0.075)
    H.sides(h, 0.26, line, w=0.40, sw=0.05)
    for i in range(9):
        az = -PI + 2 * PI * i / 9 + 0.2
        h.spike(az, 0.40, H.rad(az, 0.35), 0.52, 0.52, bend=(0, 0, -0.62), th=0.26)
    for i in range(6):
        az = -2.6 + 1.04 * i
        h.spike(az, 0.16, H.rad(az, 1.1) + [0.25, -0.2, 0], 0.62, 0.52, bend=(0.30, -0.15, -0.55), th=0.28)
    for k in range(5):                                                                  # the sweep
        h.over(-0.35 + 0.13 * k, 0.10, H.z_to_s(-0.02 - 0.09 * k), 0.10 + 0.012 * k, 0.09, sw=0.85, lift=0.13 - 0.01 * k, flick=0.10, w=0.36)
    h.bangs(((-0.35, -0.55, 0.10, 0.32), (-0.45, -0.98, -0.16, 0.30)))
    for s in (1, -1):
        h.over(1.12 * s, 0.30, H.z_to_s(-0.62), 0.11, 0.07, sw=0.06 * s, lift=0.06, flick=0.10, w=0.30)
    h.streak(lambda: [h.over(0.10, 0.10, H.z_to_s(-0.24), 0.155, 0.13, sw=0.72, lift=0.12, flick=0.10, w=0.17), h.over(-1.3, 0.3, H.z_to_s(-0.40), 0.12, 0.09, sw=0.0, lift=0.05, flick=0.1, w=0.16)])


def long_waves(h, n, z0, front=0.40, wave=0.16):
    """Long hair that rolls down like surf (king and queen)."""
    line = H.hairline(front, -0.2, -0.5)
    h.cap(line, off=0.07)
    for i in range(n):
        az = 1.15 + (2 * PI - 2.3) * i / (n - 1)
        t = np.linspace(0, 1, 26)
        a = az if az <= PI else az - 2 * PI
        x, y = math.sin(a), math.cos(a)
        r = 0.72 + 0.34 * t + 0.05 * np.sin(t * 13 + i)
        P = np.stack([x * r + wave * 0.5 * np.sin(t * 9 + i * 0.7) * t, y * r * 0.92 + np.minimum(0, 0.0 * t), 0.42 + (z0 * h.u(0.85, 1.05) - 0.42) * t ** 1.05], -1)
        P[:4] = H.scalp(a, 0.25 + 0.06 * np.arange(4), 0.09)
        h.lock(P, 0.44, th=0.24, full=0.25, tip=0.12, n=40)
    for i in range(12):
        az = -PI + 2 * PI * i / 12
        h.over(az, 0.05, H.z_to_s(0.0), 0.09, 0.12, sw=0.12, lift=0.06, w=0.40)


def anime_tide(h):
    """The queen: shoulder-long rolling waves, a curved fringe."""
    long_waves(h, 17, -1.15)
    h.bangs(((0.0, -1.0, -0.30, 0.32), (0.06, -0.62, 0.10, 0.34), (0.10, -0.2, 0.17, 0.34), (0.12, 0.22, 0.17, 0.34), (0.10, 0.62, 0.10, 0.34), (0.1, 1.0, -0.30, 0.32)))
    h.streak(lambda: [h.over(s * 1.05, 0.2, H.z_to_s(-0.75), 0.13, 0.10, sw=0.05 * s, lift=0.05, w=0.20) for s in (1, -1)])


def anime_foam(h):
    """The king: long white hair combed back."""
    long_waves(h, 15, -0.62, front=0.46, wave=0.10)
    for i in range(7):
        h.over(-0.9 + 0.3 * i, H.z_to_s(0.42), 0.05, 0.10, 0.14, sw=0.0, lift=0.10, w=0.30)


H.STYLES.update(anime_driftwood=anime_driftwood, anime_prince=anime_prince, anime_tide=anime_tide, anime_foam=anime_foam)


# ---------- small things ----------
def hook(b, p, r, mt, bone="Torso", y=-1, flip=1):
    """A fishing hook hanging at p (its eye); the bend opens to one side, with a barb."""
    x, yy, z = p
    a = np.linspace(0, 1.18 * PI, 14)
    P = [(x, yy, z), (x, yy, z - r * 2.0)] + [(x + flip * (r * 0.62 - r * 0.62 * math.cos(q)), yy, z - r * 2.0 - r * 0.62 * math.sin(q)) for q in a[1:]]
    Z.tube(b, P, lambda t: r * 0.13 * (1 - 0.7 * max(0, t - 0.7) / 0.3), mt, bone, seg=6)
    e = P[-1]
    b.cyl((e[0] - flip * r * 0.10, yy, e[2] - r * 0.10), r * 0.10, r * 0.34, mt, bone, radius2=0.004, rot=(0, flip * 2.4, 0), seg=6)
    t = np.linspace(0, 2 * PI, 12)
    Z.tube(b, np.stack([x + np.cos(t) * r * 0.2, np.full(12, yy), z + r * 0.18 + np.sin(t) * r * 0.2], -1), r * 0.07, mt, bone, seg=5)


def feather(b, p, d, ln, col, bone="Torso", w=0.30):
    p, d = np.array(p, float), np.array(d, float)
    d /= np.linalg.norm(d)
    Z.tube(b, [tuple(p + d * ln * t + np.array([0.06 * math.sin(3 * t), 0, 0.10 * t * t * ln])) for t in np.linspace(0, 1, 9)], lambda t: w * ln * 0.55 * max(0.06, math.sin(PI * min(1, 0.12 + 0.88 * t)) ** 0.7) * (1 if t > 0.12 else 0.2), m("cloth", col, 0.8), bone, seg=6, flat=0.10)
    Z.tube(b, [tuple(p), tuple(p + d * ln * 0.95 + np.array([0, 0, 0.09 * ln]))], 0.012, m("cloth", "#f4ead8", 0.8), bone, seg=4)


def minnow(b, p, ln, col, bone="Torso", y=-1, rot=0.0, eye="#fff4d0"):
    """A tiny painted lure fish that hangs nose up: body, belly, tail, eye, beads, a hook."""
    x, yy, z = p
    b.sphere((x, yy, z - ln * 0.5), ln * 0.5, glass(col), bone, scale=(0.42, 0.30, 1), seg=14)
    b.sphere((x, yy + 0.02 * y, z - ln * 0.52), ln * 0.46, glass("#f4e4b8"), bone, scale=(0.26, 0.32, 0.9), seg=12)
    for s in (1, -1):
        b.box((x + s * ln * 0.14, yy, z - ln * 1.08), (ln * 0.10, 0.02, ln * 0.34), glass(shade(col, 0.8)), bone, bevel=0.005, rot=(0, -s * 0.55, 0), seg=1)
    b.sphere((x, yy + 0.05 * y * (ln / 0.3), z - ln * 0.24), ln * 0.09, glass(eye), bone, seg=8)
    b.sphere((x, yy, z + ln * 0.06), ln * 0.08, metal(GOLD), bone, seg=8)
    hook(b, (x, yy + 0.03 * y, z - ln * 1.0), ln * 0.24, metal("#c8ccd4"), bone, flip=1 if rot >= 0 else -1)


def rope(b, P, r=0.05, col="#d8c090", bone="Torso"):
    """Laid rope: two strands round each other."""
    P = np.asarray(P, float)
    t = np.linspace(0, 1, len(P))
    n = max(16, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / (r * 1.3)))
    u = np.linspace(0, 1, n)
    Q = np.stack([np.interp(u, t, P[:, i]) for i in range(3)], -1)
    for _ in range(4):
        Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    A = np.cross(T, [0.3, 0.9, 0.3])
    A /= np.linalg.norm(A, axis=1, keepdims=True)
    B = np.cross(T, A)
    for k in (0, PI):
        g = np.arange(n) * 1.25 + k
        Z.tube(b, Q + (A * np.cos(g)[:, None] + B * np.sin(g)[:, None]) * r * 0.55, r * 0.68, m("canvas", col, 0.95), bone, seg=5)


def float_(b, p, r, bone="Torso", col=None):
    """A cork float, or a glass ball in a rope net."""
    x, y, z = p
    if col is None:
        b.cyl(p, r, r * 1.3, cork(), bone, seg=14)
        for q in (1, -1):
            b.cyl((x, y, z + q * r * 0.3), r * 1.03, r * 0.16, m("cloth", "#c8402c", 0.8), bone, seg=14)
        return
    b.sphere(p, r, glass(col), bone, seg=16)
    t = np.linspace(0, 2 * PI, 18)
    for a in (0, PI / 3, 2 * PI / 3):
        Z.tube(b, np.stack([x + np.cos(t) * r * 1.03 * math.cos(a), y + np.cos(t) * r * 1.03 * math.sin(a), z + np.sin(t) * r * 1.03], -1), r * 0.08, m("canvas", "#d8c090", 0.95), bone, seg=4)
    Z.tube(b, np.stack([x + np.cos(t) * r * 1.03, y + np.sin(t) * r * 1.03, np.full(18, z)], -1), r * 0.08, m("canvas", "#d8c090", 0.95), bone, seg=4)


def shell(b, p, r, mt, bone="Torso", y=-1):
    """A scallop: ribs in a fan."""
    x, yy, z = p
    for k in range(9):
        a = (k - 4) * 0.26
        Z.tube(b, [(x, yy, z - r * 0.75), (x + math.sin(a) * r * 0.6, yy + 0.16 * r * y, z - r * 0.75 + math.cos(a) * r * 0.9), (x + math.sin(a) * r * 1.05, yy, z - r * 0.75 + math.cos(a) * r * 1.62)], lambda t: r * (0.05 + 0.125 * t), mt, bone, seg=8)
    b.box((x, yy, z - r * 0.78), (r * 0.62, r * 0.2, r * 0.2), mt, bone, bevel=0.02)


def medal(b, z=3.32, y=-0.80):
    """The winner's medal: a golden fish hook on a disc (hidden until a shot shows it)."""
    g, c = L.mat("metal_medal", "#ffcf4a", 0.22, 1.0), L.mat("cloth_medal", "#c8322c", 0.8)
    for s in (1, -1):
        Z.tube(b, [(0.52 * s, -0.35, 4.02), (0.42 * s, y + 0.12, 3.86), (0.05 * s, y, z + 0.26)], 0.065, c, "Torso", seg=6, flat=0.4)
    b.cyl((0, y - 0.02, z), 0.30, 0.09, g, "Torso", rot=X90, seg=30)
    t = np.linspace(0, 2 * PI, 30)
    Z.tube(b, np.stack([np.cos(t) * 0.29, np.full(30, y - 0.07), z + np.sin(t) * 0.29], -1), 0.035, g, "Torso", seg=6)
    hook(b, (-0.04, y - 0.09, z + 0.14), 0.11, g)


def oilskin(b, main, trim, lining, bottom=1.55, scales=None, patches=(), buttons="cork", collar=True, sleeve=True, kind="leather", belly=0.0):
    """A short oilskin: storm flap closed with cork toggles on rope loops, a cape of scale plates on the shoulders, a flared hem with a rope edge."""
    mt, tr, li, dk = m(kind, main, 0.5), m("leather", trim, 0.6), m("cloth", lining, 0.85), m(kind, shade(main, 0.70), 0.6)
    b.box((0, 0, 3.0), (2.06, 1.09, 2.0), mt, "Torso", bevel=0.10, seg=4)
    if belly:
        b.sphere((0, -0.28, 2.72), belly, mt, "Torso", scale=(1.02, 0.66, 0.84), seg=28)
    yb = lambda z: -0.575 - (max(0, belly * 0.66 * math.sqrt(max(0, 1 - ((z - 2.72) / (belly * 0.84)) ** 2)) - 0.27) if belly else 0)
    for k in range(7):                                                                   # the flap follows the belly
        z = 2.16 + 0.28 * k
        b.box((0.10, yb(z) - 0.02, z), (0.44, 0.10, 0.31), mt, "Torso", bevel=0.03, seg=2)
        b.box((0.33, yb(z) - 0.03, z), (0.05, 0.11, 0.30), dk, "Torso", bevel=0.015, seg=1)
    for k in range(4):
        z = 2.36 + 0.44 * k
        rope(b, [(0.34, yb(z) - 0.10, z), (0.12, yb(z) - 0.13, z + 0.05), (-0.14, yb(z) - 0.10, z), (0.12, yb(z) - 0.13, z - 0.05), (0.34, yb(z) - 0.10, z)], 0.026)
        b.cyl((0.0, yb(z) - 0.15, z), 0.055, 0.26, cork() if buttons == "cork" else metal(BRASS), "Torso", rot=(0, PI / 2 + 0.2, 0), seg=10)
    for s in (1, -1):                                                                     # pockets with flaps
        b.box((0.66 * s, yb(2.5) - 0.02, 2.52), (0.56, 0.09, 0.50), dk, "Torso", bevel=0.04)
        b.box((0.66 * s, yb(2.5) - 0.06, 2.72), (0.60, 0.08, 0.20), mt, "Torso", bevel=0.03)
        b.box((1.035 * s, 0, 3.0), (0.03, 0.05, 1.9), dk, "Torso", bevel=0.01, seg=1)
    if scales:                                                                             # small plates like fish scales, row over row
        mts = [metal(c, 0.34) for c in scales]
        for s, arm, _ in SIDES:
            F.scales(b, mts, arm, 1.5 * s + 0.02 * s, 0.57, 0.58, 3.36, 3.98, step=0.27)
            b.sphere((1.5 * s, 0, 3.96), 0.62, mts[0], arm, scale=(1.0, 1.0, 0.42), seg=24, cut_below=0.0)
            for k in range(9):
                a = 2 * PI * k / 9
                b.sphere((1.5 * s + math.cos(a) * 0.42, math.sin(a) * 0.42, 4.10), 0.17, mts[k % len(mts)], arm, scale=(1, 1, 0.45), seg=10)
        for y in (-1, 1):
            for j in range(3):
                for k in range(8 - j):
                    b.sphere(((k - (7 - j) / 2) * 0.25, y * 0.575, 3.93 - 0.17 * j), 0.155, mts[(k + j) % len(mts)], "Torso", scale=(0.86, 0.28, 1.1), seg=9)
    if collar:
        def col(off, top):
            def f(u, v):
                a = PI * (0.17 + 1.66 * u)
                r = 0.90 + 0.18 * v + off
                return (math.sin(a) * r, -math.cos(a) * r * 0.76 + 0.02, 3.92 + top * v * (0.70 + 0.30 * math.cos(a + PI)))
            return f
        F.sheet(b, col(0, 0.46), 30, 5, mt, "Torso", th=0.07)
        F.sheet(b, col(-0.07, 0.44), 30, 5, li, "Torso", th=0.03)
    for i, (x, y, z, c, rz) in enumerate(patches):
        b.box((x, y, z), (0.38, 0.05, 0.36), m("cloth", c, 0.9), "Torso", bevel=0.02, rot=(0, rz, 0), seg=2)
        for q in range(4):
            a = rz + q * PI / 2
            C.stitches(b, (x + 0.16 * math.cos(a) - 0.15 * math.sin(a), y + 0.03 * np.sign(y), z - 0.16 * math.sin(a) - 0.15 * math.cos(a)), (x + 0.16 * math.cos(a) + 0.15 * math.sin(a), y + 0.03 * np.sign(y), z - 0.16 * math.sin(a) + 0.15 * math.cos(a)), m("cloth", "#f4ead8", 0.9), "Torso", 4, r=0.014)
    for s, arm, leg in SIDES:
        x = 1.5 * s

        def sk(v0, v1, off, s=s):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = 2 * PI * u
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                k = 1 + 0.20 * v + 0.035 * v * math.sin(a * 5 + s)
                return (0.52 * s + math.sin(a) * q * (0.56 + off) * k, -math.cos(a) * q * (0.57 + off) * k, 2.16 + (bottom - 2.16) * v)
            return f
        F.sheet(b, sk(0, 1, 0), 44, 6, mt, leg, th=0.06)
        F.sheet(b, sk(0.80, 0.98, 0.014), 44, 2, dk, leg, th=0.05)
        fe = sk(1.0, 1.0, 0.0)
        rope(b, [fe(u, 0) for u in np.linspace(0, 1, 33)], 0.038, bone=leg)
        if sleeve:
            b.box((x, 0, 3.10), (1.05, 1.06, 1.80), mt, arm, bevel=0.13, seg=4)
            for k in range(3):
                b.box((x, 0, 2.84 + 0.12 * k), (1.075, 1.085, 0.05), dk, arm, bevel=0.02, rot=(0.05 * (-1) ** k, 0.06 * (-1) ** k, 0), seg=2)
            b.box((x, 0, 2.40), (1.15, 1.16, 0.30), li, arm, bevel=0.06)
            b.box((x, 0, 2.56), (1.12, 1.13, 0.06), tr, arm, bevel=0.02, seg=2)
            for k in range(2):
                b.cyl((x + 0.59 * s, 0, 2.34 + 0.13 * k), 0.05, 0.05, metal(BRASS), arm, rot=Y90, seg=10)


def belt(b, col, floats=("#2a9aa8", None, "#d8a030"), z=2.16, coil=True):
    le = m("leather", col, 0.6)
    b.box((0, 0, z), (2.15, 1.18, 0.22), le, "Torso", bevel=0.05)
    hook(b, (-0.05, -0.62, z + 0.10), 0.12, metal(BRASS))
    for s, c in zip((-0.86, 0.90, -1.12), floats):
        y = -0.70 if abs(s) < 1.0 else 0.25
        float_(b, (s, y, z - 0.10), 0.15, col=c)
    if coil:                                                                              # a coil of rope on the hip
        for k in range(4):
            t = np.linspace(0, 2 * PI, 22)
            Z.tube(b, np.stack([np.full(22, 1.10 + 0.05 * k), 0.12 + np.cos(t) * (0.26 + 0.015 * k), z - 0.22 + np.sin(t) * (0.34 - 0.01 * k)], -1), 0.045, m("canvas", "#d8c090", 0.95), "Torso", seg=6)
        b.box((1.18, 0.12, z + 0.06), (0.24, 0.12, 0.26), le, "Torso", bevel=0.03)


def waders(b, trousers, boot, turn=None, h=1.05, rolled=False):
    tr, bo, so = m("canvas", trousers, 0.9), m("leather", boot, 0.35), m("gloss", "#1c1714", 0.6)
    tu = m("leather", turn or shade(boot, 1.35), 0.5)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, 0, 1.40), (0.97, 0.99, 1.25), tr, leg, bevel=0.09, seg=4)
        for k in range(3):
            b.box((x, 0, 1.34 + 0.13 * k), (0.99, 1.01, 0.045), m("canvas", shade(trousers, 0.78), 0.9), leg, bevel=0.02, rot=(0.05 * (-1) ** k, 0, 0), seg=1)
        b.box((x, 0, h / 2 + 0.10), (1.00, 1.02, h - 0.1), bo, leg, bevel=0.12, seg=4)
        b.box((x, 0, h + 0.02), (1.10, 1.12, 0.26), tu, leg, bevel=0.08)
        b.box((x, -0.10, 0.09), (1.04, 1.32, 0.18), so, leg, bevel=0.05)
        b.box((x, -0.24, 0.30), (0.99, 1.08, 0.34), bo, leg, bevel=0.15, seg=4)
        b.box((x, 0, 0.62), (1.04, 1.06, 0.07), tu, leg, bevel=0.02, seg=2)
        b.box((x + 0.30 * s, -0.53, 0.62), (0.20, 0.06, 0.18), metal(BRASS), leg, bevel=0.02, seg=2)


def hands(b, skin, z=2.10, h=0.44):
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, z), (0.90, 0.90, h), skin, arm, bevel=0.1)


def beard(b, col, ln, w=0.62, n=11, wave=0.10, seed=2, col2=None):
    r = random.Random(seed)
    for k in range(n):
        u = (k - (n - 1) / 2) / ((n - 1) / 2)
        x = u * w
        L_ = ln * (1 - 0.45 * abs(u) ** 1.6) * r.uniform(0.9, 1.05)
        P = [(x * 1.02, -0.60 + 0.26 * u * u, 4.36 + 0.16 * abs(u)), (x * 1.0 + 0.04, -0.80 + 0.22 * u * u, 4.18), (x * 0.86 - wave * math.sin(k), -0.86 + 0.12 * u * u, 4.12 - 0.45 * L_), (x * 0.60 + wave * math.sin(k * 2), -0.80, 4.12 - L_)]
        Z.tube(b, np.stack([np.interp(np.linspace(0, 1, 16), np.linspace(0, 1, 4), np.array(P)[:, i]) for i in range(3)], -1), lambda t: 0.17 * (1 - t ** 1.8) * (0.55 + 0.45 * min(1, t * 4)) + 0.012, m("hair_main" if False else "hair", col if k % 2 or not col2 else col2, 0.5), "Head", seg=8, flat=0.62)
    for s in (1, -1):                                                                      # the moustache over it
        for j in range(3):
            Z.tube(b, [(0.03 * s, -0.71, 4.47 - 0.03 * j), (0.26 * s, -0.84, 4.44 - 0.05 * j), (0.52 * s, -0.78, 4.34 - 0.06 * j), (0.70 * s, -0.66, 4.24 - 0.02 * j)], lambda t: 0.075 * (1 - 0.8 * t) + 0.01, m("hair", col, 0.5), "Head", seg=7)


def brows(b, col, name="hair"):
    """Big bushy 3D eyebrows."""
    mt = L.mat("hair_brow", col, 0.6) if name == "brow" else m("hair", col, 0.6)
    for s in (1, -1):
        for k in range(6):
            u = k / 5
            b.sphere((s * (0.09 + 0.26 * u), -0.655 + 0.07 * u * u, 4.955 + 0.05 * math.sin(PI * u) + 0.02 * (k % 2)), 0.072, mt, "Head", scale=(1.15, 0.7, 0.72), rot=(0, 0.4 * s, 0), seg=9)


# ---------- people ----------
def finn(b, skin, rig=None):
    """A yellow oilskin two sizes too big and patched, and on it everything a lure can be made of."""
    oilskin(b, "#e6a52a", "#5a3420", "#2f6f78", bottom=1.42, patches=((0.62, -0.60, 3.22, "#2f7f8a", 0.12), (-0.70, 0.575, 2.70, "#c8402c", -0.2), (0.45, 0.575, 3.10, "#3a5a8a", 0.15)))
    belt(b, "#5a3420")
    waders(b, "#2c4a6a", "#a83a28", "#e8dcc0")
    hands(b, skin)
    for x, z, c, ln in ((-0.86, 3.72, "#e8463a", 0.30), (-0.60, 3.76, "#2ab0b8", 0.36), (-0.36, 3.70, "#8a5ac8", 0.27), (0.64, 3.80, "#58b84a", 0.28)):
        minnow(b, (x, -0.64, z), ln, c, rot=x)
    rope(b, [(-1.0, -0.60, 3.80), (-0.6, -0.62, 3.80), (-0.24, -0.62, 3.82)], 0.028)
    for k, c in enumerate(("#e8463a", "#f4ead8", "#2ab0b8", "#f0c040", "#e8463a", "#f4ead8", "#2ab0b8")):   # a string of beads from the pocket
        b.sphere((0.44 + 0.075 * k, -0.72, 2.50 - 0.05 * math.sin(k * 0.52) - 0.16 * math.sin(PI * k / 6)), 0.052, glass(c), "Torso", seg=8)
    for i, (d, c) in enumerate((((0.5, -0.1, 1.0), "#e8463a"), ((0.15, -0.1, 1.1), "#2ab0b8"), ((0.85, -0.05, 0.7), "#f4ead8"))):
        feather(b, (-0.74 + 0.10 * i, -0.66, 2.74), d, 0.78, c)
    for k in range(3):
        hook(b, (0.88 - 0.17 * k, -0.67, 3.50), 0.10, metal("#c8ccd4"))
    feather(b, (0.70, 0.02, 4.86), (0.35, 0.55, 0.75), 0.85, "#e8463a", "Head", w=0.26)
    feather(b, (0.72, 0.06, 4.80), (0.55, 0.65, 0.35), 0.65, "#2ab0b8", "Head", w=0.26)
    b.sphere((0.72, -0.02, 4.80), 0.07, glass("#f0c040"), "Head", seg=8)
    b.box((1.5, -0.57, 2.95), (0.46, 0.05, 0.42), m("cloth", "#c8402c", 0.9), "LeftArm", bevel=0.02, rot=(0, 0.15, 0), seg=2)
    b.box((0.30, -0.665, 4.50), (0.24, 0.03, 0.08), m("cloth", "#f4d8b0", 0.9), "Head", bevel=0.015, rot=(0, 0.35, 0.42), seg=2)
    medal(b)


def leo(b, skin, rig=None):
    """The most popular boy in town: hundreds of white and gold scale plates, a shell clasp, a long white cape with a gold hem."""
    wh, go, gd, iv = m("cloth", "#e4ddcf", 0.55), metal(GOLD, 0.24), metal("#b87f24", 0.3), m("gloss", "#ece6da", 0.22)
    pl = [iv, m("gloss", "#dcd4c6", 0.25), iv, m("gloss", "#f0ebe2", 0.2)]
    b.box((0, 0, 3.0), (2.02, 1.05, 2.0), wh, "Torso", bevel=0.10, seg=4)
    F.scales(b, pl, "Torso", 0, 1.02, 0.545, 2.44, 3.96, step=0.30)
    for y in (-1, 1):                                                                       # a gold V of plates
        for s in (1, -1):
            for k in range(7):
                b.sphere((s * (0.92 - 0.135 * k), y * 0.625, 3.86 - 0.20 * k), 0.165, go if k % 2 else gd, "Torso", scale=(0.86, 0.26, 1.15), rot=(0, -s * 0.5, 0), seg=12)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.10), (1.03, 1.04, 1.78), wh, arm, bevel=0.13, seg=4)
        F.scales(b, pl, arm, x, 0.52, 0.53, 2.90, 3.60, step=0.29)
        b.box((x, 0, 2.52), (1.14, 1.15, 0.50), go, arm, bevel=0.08)
        for k in range(3):
            b.box((x, 0, 2.36 + 0.16 * k), (1.18, 1.19, 0.05), gd, arm, bevel=0.02, seg=2)
        Z.waves(b, x - 0.40, x + 0.40, 2.44, 2.62, -0.60, 0.022, iv, arm)
        F.skirt(b, "#e4ddcf", 2.18, 1.28, x=0.56, y=0.57, flare=0.22, hem=GOLD) if s > 0 else None
        F.scales(b, pl, leg, 0.5 * s, 0.56, 0.60, 1.62, 2.12, step=0.29)
        b.box((0.5 * s, 0, 1.2), (0.92, 0.94, 1.6), m("cloth", "#2f6f9a", 0.7), leg, bevel=0.09)
        b.box((0.5 * s, 0, 0.66), (1.0, 1.02, 1.0), m("leather", "#e0d6c4", 0.35), leg, bevel=0.12, seg=4)
        b.box((0.5 * s, 0, 1.16), (1.09, 1.11, 0.16), go, leg, bevel=0.05)
        b.box((0.5 * s, -0.10, 0.08), (1.03, 1.30, 0.16), gd, leg, bevel=0.05)
        b.box((0.5 * s, -0.24, 0.28), (0.99, 1.08, 0.32), m("leather", "#e0d6c4", 0.35), leg, bevel=0.14, seg=4)
        shell(b, (0.5 * s, -0.60, 0.98), 0.17, go, leg)
    F.pauldron(b, iv, go, layers=3, r=0.68)
    b.box((0, 0, 2.18), (2.14, 1.18, 0.26), go, "Torso", bevel=0.06)
    b.cyl((0, -0.61, 2.18), 0.25, 0.08, gd, "Torso", rot=X90, seg=26)
    shell(b, (0, -0.68, 2.20), 0.17, iv)
    F.cloak(b, "#ece6da", lining="#2f7f9a", hem=GOLD, top=1.05, bottom=1.85, z1=0.30)
    for y, z, r in ((-0.72, 3.94, 0.27),):                                                    # the shell clasp
        shell(b, (0, y, z), r, go)
        b.sphere((0, y - 0.09, z - 0.17), 0.075, m("gloss", "#fff6ea", 0.05), "Torso", seg=14)
    for s in (1, -1):
        Z.tube(b, [(0.95 * s, -0.30, 4.06), (0.62 * s, -0.62, 3.98), (0.20 * s, -0.72, 3.86)], 0.05, go, "Torso", seg=8)

    def hc(u, v):
        a = PI * (0.24 + 1.52 * u)
        r = 0.86 + 0.22 * v
        return (math.sin(a) * r, -math.cos(a) * r * 0.78 + 0.03, 3.92 + 0.62 * v * (0.66 + 0.34 * math.cos(a + PI)))
    F.sheet(b, hc, 32, 6, wh, "Torso", th=0.08)
    F.sheet(b, lambda u, v: tuple(np.array(hc(u, 0.90 + 0.12 * v)) * [1.01, 1.01, 1]), 32, 2, go, "Torso", th=0.11)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.08), (0.93, 0.93, 0.42), m("leather", "#f0e8da", 0.5), arm, bevel=0.10)
    medal(b, z=3.02, y=-0.84)


def grandpa(b, skin, rig=None):
    """A knitted fisherman's jumper full of anchors, braces, a dark green sou'wester, a white beard; trousers rolled up, one red sock."""
    kn, kd, gr = m("knit", "#2f4a78", 0.95), m("knit", "#e8e0d0", 0.95), m("leather", "#3f6a48", 0.5)
    b.box((0, 0, 3.0), (2.06, 1.10, 2.0), kn, "Torso", bevel=0.12, seg=4)
    b.sphere((0, -0.30, 2.64), 0.92, kn, "Torso", scale=(1.02, 0.60, 0.80), seg=26)
    for z in (3.66, 3.42):
        b.box((0, 0, z), (2.09, 1.13, 0.10), kd, "Torso", bevel=0.03)
    for k in range(9):                                                                       # little white anchors knitted across the chest
        x = -0.88 + 0.22 * k
        b.box((x, -0.58, 3.55), (0.035, 0.04, 0.14), kd, "Torso", bevel=0.01, seg=1)
        b.box((x, -0.58, 3.50), (0.12, 0.04, 0.035), kd, "Torso", bevel=0.01, seg=1)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.10), (1.06, 1.07, 1.80), kn, arm, bevel=0.14, seg=4)
        C.ribs(b, kn, arm, 1.5 * s, 2.36, 1.10, 1.11, 0.28, 7)
        for k in range(7):
            z = 2.2 + 0.30 * k
            b.box((0.62 * s, -0.60 - (0.24 * max(0, math.sin((z - 1.9) / 1.6 * PI)) if z < 3.5 else 0), z), (0.17, 0.05, 0.33), m("leather", "#8a3a24", 0.6), "Torso", bevel=0.015, seg=1, rot=(0.0, 0, 0))
        tr = m("canvas", "#a08458", 0.95)
        b.box((0.5 * s, 0, 1.55), (1.04, 1.06, 1.1), tr, leg, bevel=0.10, seg=4)
        b.box((0.5 * s, 0, 1.02), (1.12, 1.14, 0.22), m("canvas", "#c0a478", 0.95), leg, bevel=0.06)
        b.box((0.5 * s, 0, 0.60), (0.84, 0.86, 0.9), skin, leg, bevel=0.10)
        b.box((0.5 * s, -0.20, 0.16), (0.86, 1.20, 0.30), skin, leg, bevel=0.12)
        for k in range(4):
            b.sphere((0.5 * s + (k - 1.5) * 0.20, -0.80, 0.14), 0.12, skin, leg, seg=10)
    so, sw = L.mat("knit_sock", "#d83a2c", 0.95), L.mat("knit_sockw", "#f4ead8", 0.95)              # the sock sits over the left foot
    b.box((0.5, 0, 0.60), (0.92, 0.94, 0.78), so, "LeftLeg", bevel=0.11)
    b.box((0.5, -0.22, 0.18), (0.95, 1.32, 0.36), so, "LeftLeg", bevel=0.15)
    b.box((0.5, 0, 0.98), (0.98, 1.0, 0.16), sw, "LeftLeg", bevel=0.05)
    b.box((0.5, 0, 0.62), (0.95, 0.97, 0.12), sw, "LeftLeg", bevel=0.03)
    b.box((0, 0, 2.14), (2.12, 1.16, 0.18), m("leather", "#5a3420", 0.6), "Torso", bevel=0.05)
    hands(b, skin, z=2.08)
    b.sphere((0, 0.02, 5.02), 0.80, gr, "Head", scale=(1, 1.02, 0.64), cut_below=-0.05, seg=34)       # sou'wester: a low crown and a brim that runs long down the neck

    def brim(u, v):
        a = 2 * PI * u
        k = 0.78 + v * (0.30 + 0.42 * max(0, -math.cos(a)) ** 1.5)
        return (math.sin(a) * k, -math.cos(a) * k, 5.02 - 0.05 * v - 0.42 * v * max(0, -math.cos(a)) + 0.10 * v * max(0, math.cos(a)))
    F.sheet(b, brim, 44, 5, gr, "Head", th=0.05)
    for k in range(5):
        a = -0.9 + 0.45 * k
        Z.tube(b, [(math.sin(a) * 0.80, -math.cos(a) * 0.80 * 0.2 + 0.1, 5.06), (math.sin(a) * 0.45, 0.05, 5.42), (0, 0.05, 5.53)], 0.02, m("leather", "#2c4a34", 0.5), "Head", seg=5)
    hook(b, (0.35, -0.84, 5.20), 0.11, metal(BRASS), "Head")
    beard(b, "#ece6da", 0.95, n=11, wave=0.05)
    brows(b, "#ece6da")


def baker(b, skin, rig=None):
    """The baker: white double-breasted jacket with fish-shaped buttons, a floury apron with a wave, a tall puffed hat; eyebrows like two loaves (for now)."""
    wh, ap, bl = m("canvas", "#ece4d6", 0.9), m("cloth", "#f4eee2", 0.95), m("cloth", "#2f8a98", 0.85)
    b.box((0, 0, 3.0), (2.06, 1.10, 2.0), wh, "Torso", bevel=0.12, seg=4)
    b.sphere((0, -0.30, 2.70), 1.0, wh, "Torso", scale=(1.02, 0.64, 0.86), seg=28)
    yb = lambda z: -0.60 - max(0, 0.64 * math.sqrt(max(0, 1 - ((z - 2.7) / 0.86) ** 2)) - 0.27)
    for s in (1, -1):
        for k in range(4):
            z = 2.62 + 0.32 * k
            b.sphere((0.30 * s, yb(z) + 0.05 - 0.02, z), 0.085, metal(BRASS), "Torso", scale=(1.3, 0.5, 0.8), seg=10)
            b.box((0.30 * s + 0.12 * s, yb(z) + 0.05, z), (0.07, 0.04, 0.12), metal(BRASS), "Torso", bevel=0.01, seg=1)
    for k in range(3):
        Z.tube(b, [(-0.62 + 0.10 * k, -0.52, 4.02 - 0.03 * k), (0, -0.80 - 0.03 * k, 3.84 - 0.05 * k), (0.62 - 0.10 * k, -0.52, 4.02 - 0.03 * k)], 0.10, bl, "Torso", seg=8, flat=0.6)
    b.sphere((0, -0.86, 3.72), 0.11, bl, "Torso", seg=10)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.24), (1.07, 1.08, 1.52), wh, arm, bevel=0.14, seg=4)
        for k in range(3):
            b.box((1.5 * s, 0, 2.62 + 0.12 * k), (1.15 - 0.02 * k, 1.16 - 0.02 * k, 0.12), wh, arm, bevel=0.04)
        b.box((1.5 * s, 0, 2.30), (0.90, 0.90, 0.80), skin, arm, bevel=0.1)
        b.box((0.36 * s, -0.68, 1.56), (0.78, 0.07, 1.10), ap, leg, bevel=0.03, seg=2)
        for k in range(4):
            Z.tube(b, [(0.06 * s + 0.19 * k * s, -0.73, 1.16), (0.15 * s + 0.19 * k * s, -0.74, 1.27), (0.24 * s + 0.19 * k * s if k < 3 else 0.72 * s, -0.73, 1.16)], 0.03, bl, leg, seg=6)
    b.box((0, 0, 2.20), (2.18, 1.22, 0.18), bl, "Torso", bevel=0.05)
    waders(b, "#6a7c94", "#5a3c2a", h=0.7)
    b.cyl((0, 0, 5.24), 0.71, 0.34, wh, "Head", seg=36)
    b.cyl((0, 0, 5.12), 0.735, 0.12, bl, "Head", seg=36)
    for k in range(9):
        a = k / 9 * 2 * PI
        b.sphere((math.sin(a) * 0.50, math.cos(a) * 0.50, 5.76 + 0.05 * (k % 2)), 0.42, wh, "Head", seg=16)
    b.sphere((0, 0, 5.98), 0.54, wh, "Head", seg=18)
    b.cyl((-0.90, 0.60, 2.62), 0.11, 1.1, m("wood", "#c8965a", 0.8), "Torso", rot=(0, 0.35, 0), seg=14)
    brows(b, "#4a2c1c", "brow")


def uncle(b, skin, rig=None):
    """My uncle: a barrel of a man in a night-blue quilted coat stitched with stars, a knitted cap, a brass telescope on his belt."""
    nb, st, ls = m("cloth", "#2c2a58", 0.8), m("gloss", "#f0d890", 0.3), m("cloth", "#6a4a9a", 0.85)
    oilskin(b, "#34315f", "#5a3420", "#7a5ab0", bottom=1.45, belly=1.02, scales=("#6a5aa8", "#8a78c8", "#54488a"), kind="cloth", buttons="brass")
    r = random.Random(7)
    for k in range(20):                                                                        # stitched stars and the lines between them
        x, z, y = r.uniform(-0.9, 0.9), r.uniform(2.1, 3.3), 0.565
        for q in range(4):
            b.box((x, y, z), (0.022, 0.02, 0.17 if k % 3 else 0.28), st, "Torso", bevel=0.004, rot=(0, q * PI / 4, 0), seg=1)
    for s, arm, _ in SIDES:
        for k in range(7):
            x, z = 1.5 * s + r.uniform(-0.40, 0.40), r.uniform(2.75, 3.25)
            for q in range(4):
                b.box((x, -0.545, z), (0.02, 0.02, 0.15), st, arm, bevel=0.004, rot=(0, q * PI / 4, 0), seg=1)
    belt(b, "#5a3420", floats=("#9a6ad8", "#e8c050", None), coil=False)
    for k, (y, rr, ln) in enumerate(((0.45, 0.13, 0.5), (0.05, 0.11, 0.42), (-0.30, 0.09, 0.36))):
        b.cyl((-1.20, y, 2.02 - 0.05 * k), rr, ln, metal(BRASS), "Torso", rot=(PI / 2 + 0.12, 0, 0), seg=16)
        b.cyl((-1.20, y - ln / 2, 2.02 - 0.05 * k), rr + 0.02, 0.05, metal("#8a5a24"), "Torso", rot=(PI / 2 + 0.12, 0, 0), seg=16)
    waders(b, "#4a4668", "#3a2c4a", "#8a78c8")
    hands(b, skin)
    ca = m("knit", "#c8923a", 0.95)
    b.sphere((0, 0.05, 5.02), 0.79, ca, "Head", scale=(1.02, 1.06, 0.80), cut_below=-0.06, seg=32)
    b.cyl((0, 0.02, 5.02), 0.80, 0.26, m("knit", "#a8702c", 0.95), "Head", seg=36)
    for k in range(18):
        a = 2 * PI * k / 18
        b.cyl((math.sin(a) * 0.80, 0.02 + math.cos(a) * 0.80, 5.02), 0.045, 0.27, ca, "Head", seg=6)
    b.sphere((0, 0.10, 5.72), 0.20, m("knit", "#f0e4cc", 0.95), "Head", seg=14)


def half_head(b, skin, inner):
    """A head without a back: the front half of the classic head as a shell."""
    for mt, r, th in ((skin, 0.66, 0.05), (inner, 0.60, 0.02)):
        t = bmesh.new()
        bmesh.ops.create_cone(t, cap_ends=True, cap_tris=False, segments=40, radius1=r, radius2=r, depth=1.24 - (0.66 - r))
        t.normal_update()
        rims = list({e for f in t.faces if abs(f.normal.z) > 0.9 for e in f.edges})
        bmesh.ops.bevel(t, geom=rims, offset=0.24, segments=5, profile=0.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.bisect_plane(t, geom=list(t.verts) + list(t.edges) + list(t.faces), plane_co=(0, 0.16, 0), plane_no=(0, 1, 0), clear_outer=True)
        t.normal_update()
        bmesh.ops.solidify(t, geom=list(t.faces), thickness=th)
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        b._place(t, (0, 0, 4.62), None)
        b._merge(t, mt, "Head", smooth=True)


def coral(b, p, d, ln, r, mt, tip, bone, depth=3, rnd=None):
    """A branching piece of coral with bright tips."""
    p, d = np.array(p, float), np.array(d, float)
    d /= np.linalg.norm(d)
    q = p + d * ln + np.array([rnd.uniform(-0.06, 0.06), rnd.uniform(-0.05, 0.05), 0.04]) * ln
    Z.tube(b, [tuple(p), tuple((p + q) / 2 + np.array([rnd.uniform(-0.08, 0.08), rnd.uniform(-0.05, 0.05), 0]) * ln), tuple(q)], lambda t: r * (1 - 0.35 * t), mt, bone, seg=8)
    b.sphere(tuple(q), r * 0.78, tip if depth <= 1 else mt, bone, seg=8)
    if depth > 1:
        for k in range(2 if rnd.random() < 0.7 else 3):
            a = rnd.uniform(0.35, 0.75) * (1 if k % 2 else -1)
            x = np.array([math.cos(a) * d[0] + math.sin(a) * d[2], d[1] + rnd.uniform(-0.25, 0.25), -math.sin(a) * d[0] + math.cos(a) * d[2]])
            coral(b, q, x, ln * rnd.uniform(0.55, 0.78), r * 0.68, mt, tip, bone, depth - 1, rnd)


def royal(b, skin, pearl, trim, inner, crownc, glowc, scarf, gown=False):
    """The lure: a coat of a thousand pearl scales, front only. Behind it: nothing. A dark hollow with ribs like a mould, a glowing seam, and the ring where the line is tied."""
    mts = [m("gloss", c, 0.12) for c in pearl]
    ho, gl, tr = m("cloth", "#0d1626", 0.95), L.mat("glow_" + glowc[1:], glowc, 0.4), metal(trim, 0.25)
    li = m("gloss", inner, 0.3)

    def body(off):
        def f(u, v):                                                                          # torso: open at the back
            a = -2.05 + 4.10 * u
            q = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** (-1 / 5)
            w = 1.0 - (0.20 if gown else 0.10) * math.sin(PI * v) + off
            return (math.sin(a) * q * 1.02 * w, -math.cos(a) * q * 0.56 * w, 4.02 - 1.92 * v)
        return f
    F.sheet(b, body(0), 44, 12, li, "Torso", th=0.05)
    F.sheet(b, body(-0.075), 44, 12, ho, "Torso", th=0.03)
    for j in range(13):                                                                          # pearl scales, row over row, every one a little different
        v = 0.03 + j * 0.075
        n = 21
        for i in range(n):
            u = (i + 0.5 * (j % 2)) / n
            if not 0.10 < u < 0.90:
                continue
            p, q = np.array(body(0.035)(u, v)), np.array(body(0.035)(u + 0.01, v))
            yaw = math.atan2(q[1] - p[1], q[0] - p[0])
            b.sphere(tuple(p), 0.150, mts[(i * 5 + j * 3) % len(mts)], "Torso", scale=(0.86, 0.26, 1.18), rot=(-0.18, 0, yaw), seg=9)
    for k in range(8):                                                                             # ribs inside
        z = 2.28 + 0.22 * k
        Z.tube(b, [tuple(np.array(body(-0.12)(u, 0)) * [1, 1, 0] + [0, 0, z]) for u in np.linspace(0.02, 0.98, 21)], 0.03, m("gloss", "#2a4a6a", 0.4), "Torso", seg=6)
    Z.tube(b, [(0, -0.40, 3.95), (0.05, -0.36, 3.2), (-0.04, -0.38, 2.6), (0, -0.40, 2.12)], 0.05, gl, "Torso", seg=6)
    for s in (1, -1):
        for k in range(6):
            Z.tube(b, [(0, -0.38, 2.40 + 0.26 * k), (0.34 * s, -0.40, 2.52 + 0.26 * k), (0.72 * s, -0.36, 2.44 + 0.27 * k)], lambda t: 0.022 * (1 - t) + 0.006, gl, "Torso", seg=5)
    t = np.linspace(0, 2 * PI, 26)                                                                  # the ring for the line
    Z.tube(b, np.stack([np.cos(t) * 0.24, np.full(26, 0.10), 3.20 + np.sin(t) * 0.24], -1), 0.06, metal("#8a94a8"), "Torso", seg=8)
    Z.tube(b, [(0, -0.42, 3.20), (0, -0.14, 3.20)], 0.09, metal("#8a94a8"), "Torso", seg=10)
    for s, arm, leg in SIDES:
        x = 1.5 * s

        def sl(off, s=s, x=x):
            def f(u, v):
                a = 2 * PI * u
                k = 0.50 + (0.42 if gown else 0.30) * v ** 1.6 + off
                return (x + math.sin(a) * k, math.cos(a) * k, 3.98 - 1.62 * v - 0.30 * v * v * max(0, math.cos(a)))
            return f
        F.sheet(b, sl(0), 34, 9, li, arm, th=0.05)
        F.sheet(b, lambda u, v, f=sl(0.015): f(u, 0.93 + 0.08 * v), 34, 2, tr, arm, th=0.07)
        b.box((x, 0, 3.40), (0.86, 0.86, 1.1), ho, arm, bevel=0.1)
        F.scales(b, mts, arm, x, 0.50, 0.50, 2.88, 3.86, step=0.27)
        b.box((x, 0, 2.55), (0.80, 0.82, 0.9), m("gloss", scarf, 0.3), arm, bevel=0.1)
        b.box((x, 0, 2.10), (0.90, 0.90, 0.44), skin, arm, bevel=0.1)
        for k in range(3):
            b.sphere((x + 0.47 * s * 0, -0.46, 2.0 + 0.0 * k), 0.05, gl, arm, seg=6)

        def robe(off, s=s):
            def f(u, v):                                                                             # one half of the robe per leg, again without a back
                a = (-0.15 + 2.20 * u) * s
                k = 1 + (0.55 if gown else 0.34) * v + 0.05 * v * math.sin(a * 9)
                q = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** (-1 / 5)
                return (math.sin(a) * q * (1.05 + off) * k, -math.cos(a) * q * (0.60 + off) * k, 2.18 - 1.98 * v)
            return f
        F.sheet(b, robe(0), 26, 12, li, leg, th=0.05)
        F.sheet(b, robe(-0.05), 26, 12, ho, leg, th=0.02)
        F.sheet(b, lambda u, v, f=robe(0.02): f(u, 0.93 + 0.07 * v), 26, 2, tr, leg, th=0.07)
        for j in range(12):
            for i in range(9):
                u = (i + 0.5 * (j % 2)) / 9
                p = np.array(robe(0.03)(u, 0.05 + j * 0.076))
                q = np.array(robe(0.03)(u + 0.01, 0.05 + j * 0.076))
                b.sphere(tuple(p), 0.165, mts[(i * 3 + j * 5) % len(mts)], leg, scale=(0.86, 0.24, 1.2), rot=(-0.18, 0, math.atan2(q[1] - p[1], q[0] - p[0])), seg=8)
        b.box((0.5 * s, -0.30, 0.16), (0.70, 0.90, 0.30), m("gloss", scarf, 0.3), leg, bevel=0.12)
        F.scales(b, mts[:2], arm, x, 0.02, 0.02, 3.9, 3.9, step=0.3)
        for k in range(7):                                                                            # shoulder fins
            a = -1.1 + 0.37 * k
            Z.tube(b, [(x + 0.10 * s, math.sin(a) * 0.35, 4.02), (x + 0.42 * s, math.sin(a) * 0.65, 4.22), (x + 0.86 * s, math.sin(a) * 0.95, 4.30 + 0.10 * math.cos(a))], lambda t: 0.10 * (1 - t) + 0.012, li if k % 2 else tr, arm, seg=6, flat=0.4)
    # sash, collar of fins, pearls
    F.sheet(b, lambda u, v: tuple(np.array(body(0.07)(0.02 + 0.96 * u, 0.86 + 0.13 * v))), 40, 3, tr, "Torso", th=0.07)
    shell(b, (0, -0.72, 2.24), 0.24, m("gloss", pearl[0], 0.1))
    for k in range(13):
        a = -1.9 + 3.8 * k / 12
        Z.tube(b, [(math.sin(a) * 0.70, -math.cos(a) * 0.52, 3.96), (math.sin(a) * 1.0, -math.cos(a) * 0.80, 4.16), (math.sin(a) * 1.24, -math.cos(a) * 1.02 + 0.1, 4.46 if abs(a) > 0.6 else 4.20)], lambda t: 0.12 * (1 - t) + 0.012, li if k % 2 else m("gloss", pearl[1], 0.12), "Torso", seg=6, flat=0.4)
    for k in range(15):
        a = -1.25 + 2.5 * k / 14
        b.sphere((math.sin(a) * 0.80, -math.cos(a) * 0.80, 3.88 - 0.30 * math.cos(a * 1.15)), 0.075, m("gloss", "#fdf4ea", 0.05), "Torso", seg=10)
    # the crown of coral: pale, and it glows at the tips
    co, r = m("gloss", crownc, 0.4), random.Random(11)
    tt = np.linspace(0, 2 * PI, 34)
    for z, rr, k in ((5.20, 0.72, 0.08), (5.30, 0.70, 0.05)):
        Z.tube(b, np.stack([np.sin(tt) * rr, np.cos(tt) * rr, z + 0.03 * np.sin(tt * 7)], -1), k, co, "Head", seg=8)
    for k in range(11):
        a = 2 * PI * k / 11
        ln = 0.46 if k % 2 else 0.30
        coral(b, (math.sin(a) * 0.70, -math.cos(a) * 0.70, 5.26), (math.sin(a) * 0.30, -math.cos(a) * 0.30, 1.0), ln * (1.35 if k == 0 else 1), 0.075, co, gl, "Head", 3, r)
    b.sphere((0, -0.76, 5.22), 0.11, gl, "Head", seg=12)
    half_head(b, skin, ho)


def king(b, skin, rig=None):
    royal(b, skin, ("#cfe2ee", "#b8d4ea", "#e6dcee", "#c4e6e2", "#dde6f2", "#a8c4e2"), "#a9bccb", "#8fb0cc", "#e8dce2", "#4ad0ff", "#3a5a8a")
    beard(b, "#e6e8ec", 1.75, w=0.60, n=13, wave=0.09, col2="#cfd8e2")
    brows(b, "#e6e8ec")


def queen(b, skin, rig=None):
    royal(b, skin, ("#f2c8d6", "#e8a8c0", "#f6dcc8", "#d8b8e8", "#fbe4e0", "#e090b0"), "#e8c8b0", "#d890ac", "#f4e6dc", "#ff7ac0", "#8a3a68", gown=True)


def judge(b, skin, rig=None):
    """The judge: a red and white striped blazer, a bow tie, a straw boater, a tape measure round his neck."""
    rd, wh, br = m("cloth", "#c8362c", 0.85), m("cloth", "#ece4d4", 0.85), metal(BRASS)
    b.box((0, 0, 3.0), (2.0, 1.05, 2.0), wh, "Torso", bevel=0.10, seg=4)
    for y in (-1, 1):
        for k in range(8):
            x = -0.875 + 0.25 * k
            if y < 0 and abs(x) < 0.2:
                continue
            b.box((x, y * 0.53, 2.98), (0.25, 0.10, 1.96), rd if k % 2 else wh, "Torso", bevel=0.02, seg=1)
    for s, arm, leg in SIDES:
        for k in range(4):
            b.box((1.5 * s - 0.39 + 0.26 * k, 0, 3.10), (0.262, 1.07, 1.80), rd if (k + (s > 0)) % 2 else wh, arm, bevel=0.03 if 0 < k < 3 else 0.10, seg=2)
        b.box((1.5 * s, 0, 2.30), (1.08, 1.10, 0.16), wh, arm, bevel=0.04)
        b.box((0.30 * s, -0.60, 3.50), (0.24, 0.07, 1.0), rd, "Torso", bevel=0.02, rot=(0, 0.30 * s, 0))
        b.sphere((0.17 * s, -0.66, 3.86), 0.16, m("cloth", "#2f7f8a", 0.7), "Torso", scale=(1.25, 0.5, 0.85), seg=12)
        F.sheet(b, lambda u, v, s=s: (0.52 * s + math.sin(2 * PI * u) * 0.56 * (1 + 0.1 * v), -math.cos(2 * PI * u) * 0.60 * (1 + 0.1 * v), 2.14 - 0.5 * v), 26, 3, rd, leg, th=0.06)
    Z.tube(b, [(0.72, 0.30, 4.0), (0.78, -0.40, 3.96), (0.62, -0.66, 3.5), (0.58, -0.70, 2.5)], 0.075, m("gloss", "#f4cc3a", 0.4), "Torso", seg=6, flat=0.3)
    Z.tube(b, [(-0.72, 0.30, 4.0), (-0.78, -0.40, 3.96), (-0.62, -0.66, 3.5), (-0.60, -0.70, 2.7)], 0.075, m("gloss", "#f4cc3a", 0.4), "Torso", seg=6, flat=0.3)
    for k in range(9):
        b.box((0.60, -0.725, 2.6 + 0.1 * k), (0.10 if k % 2 else 0.14, 0.02, 0.015), m("cloth", "#2a2420", 0.9), "Torso", bevel=0.003, seg=1)
    for k in range(3):
        b.sphere((0, -0.58, 2.5 + 0.34 * k), 0.06, br, "Torso", seg=8)
    waders(b, "#e0d6c0", "#4a3024", h=0.6)
    hands(b, skin)
    st = m("bread", "#e8c878", 0.8)
    b.cyl((0, 0, 5.12), 1.04, 0.07, st, "Head", seg=40)
    b.cyl((0, 0, 5.32), 0.70, 0.40, st, "Head", seg=36)
    b.cyl((0, 0, 5.24), 0.715, 0.18, m("cloth", "#2f7f8a", 0.8), "Head", seg=36)
    for k in range(5):
        t = np.linspace(0, 2 * PI, 40)
        Z.tube(b, np.stack([np.sin(t) * (0.76 + 0.07 * k), np.cos(t) * (0.76 + 0.07 * k), np.full(40, 5.165)], -1), 0.016, m("bread", "#c8a050", 0.8), "Head", seg=4)


def folka(b, skin, rig=None):
    """A fisherman: striped shirt, a cork life vest, rolled trousers."""
    st, wh = m("knit", "#c8402c", 0.95), m("knit", "#ece4d4", 0.95)
    for k in range(10):
        b.box((0, 0, 2.10 + 0.20 * k), (2.0, 1.04, 0.202), st if k % 2 else wh, "Torso", bevel=0.03 if 0 < k < 9 else 0.09, seg=2)
    for s, arm, leg in SIDES:
        for k in range(7):
            b.box((1.5 * s, 0, 2.60 + 0.21 * k), (1.03, 1.04, 0.212), st if k % 2 else wh, arm, bevel=0.03 if k < 6 else 0.12, seg=2)
        b.box((1.5 * s, 0, 2.20), (0.90, 0.90, 0.74), skin, arm, bevel=0.1)
        for k in range(4):                                                                        # cork vest: bars tied with tape
            for y in (-1, 1):
                b.box((0.36 * s + 0.0 * k, y * 0.60, 2.46 + 0.36 * k), (0.56, 0.20, 0.31), cork(), "Torso", bevel=0.06, seg=2)
        for y in (-1, 1):
            b.box((0.36 * s, y * 0.71, 3.0), (0.09, 0.04, 1.55), m("cloth", "#f4ead8", 0.9), "Torso", bevel=0.01, seg=1)
        b.box((0.62 * s, 0, 4.02), (0.24, 1.30, 0.08), m("cloth", "#f4ead8", 0.9), "Torso", bevel=0.02, seg=1)
    rope(b, [(-0.10, -0.74, 2.95), (0, -0.78, 2.85), (0.10, -0.74, 2.95)], 0.035)
    waders(b, "#3a5a8a", "#6a4a34", h=0.85)
    belt(b, "#5a3420", floats=(None, "#d8a030", "#2a9aa8"), coil=False)
    medal(b)


def folkb(b, skin, rig=None):
    """A fishwife: a teal dress with a net shawl full of tiny floats, a cream apron."""
    te, cr = "#2f8a8c", "#f0e6d2"
    mt, ap = m("cloth", te, 0.85), m("canvas", cr, 0.95)
    b.box((0, 0, 3.0), (2.0, 1.04, 2.0), mt, "Torso", bevel=0.10, seg=4)
    F.skirt(b, te, 2.16, 0.62, x=0.56, y=0.58, flare=0.36)
    b.box((0, -0.58, 2.70), (1.10, 0.06, 0.9), ap, "Torso", bevel=0.03)
    b.box((0, 0, 2.20), (2.10, 1.14, 0.18), ap, "Torso", bevel=0.05)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.30), (1.05, 1.06, 1.40), mt, arm, bevel=0.14, seg=4)
        b.box((1.5 * s, 0, 2.62), (1.12, 1.13, 0.16), ap, arm, bevel=0.05)
        b.box((1.5 * s, 0, 2.25), (0.88, 0.88, 0.74), skin, arm, bevel=0.1)
        b.box((0.32 * s, -0.82, 1.44), (0.66, 0.05, 1.26), ap, leg, bevel=0.02, rot=(-0.10, 0, 0), seg=2)
        for k in range(3):
            shell(b, (0.12 * s + 0.20 * k * s, -0.91, 0.98), 0.075, m("cloth", "#e08a4a", 0.8), leg)
        b.box((0.5 * s, -0.08, 0.30), (0.88, 1.10, 0.60), m("leather", "#8a4a34", 0.5), leg, bevel=0.14)
    for y in (-1, 1):                                                                                # the shawl: a net across chest and back
        for k in range(11):
            x = -1.0 + 0.2 * k
            Z.tube(b, [(x, y * 0.55, 4.02), (x * 0.86, y * 0.62, 3.70), (x * 0.60, y * 0.63, 3.42 - 0.18 * (1 - abs(x)))], 0.018, m("canvas", "#e8d4a0", 0.95), "Torso", seg=4)
        for j in range(4):
            Z.tube(b, [(-1.0 + 0.13 * j, y * 0.60, 3.92 - 0.10 * j), (0, y * 0.64, 3.86 - 0.17 * j), (1.0 - 0.13 * j, y * 0.60, 3.92 - 0.10 * j)], 0.018, m("canvas", "#e8d4a0", 0.95), "Torso", seg=4)
        for k in range(7):
            float_(b, (-0.60 + 0.2 * k, y * 0.68, 3.40 - 0.17 * (1 - abs(-1 + k / 3))), 0.07, col=("#e8b040", "#e8604a", "#58b8d8")[k % 3])
    b.sphere((0, 0.06, 5.00), 0.76, m("cloth", "#e08a4a", 0.85), "Head", scale=(1.04, 1.06, 0.66), cut_below=0.10, seg=28)
    for s in (1, -1):
        b.sphere((0.18 * s, 0.86, 4.95), 0.18, m("cloth", "#e08a4a", 0.85), "Head", scale=(1.2, 0.5, 0.8), seg=10)
    medal(b)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (finn, "anime_driftwood", "#3a2a26", None, "#eeb48c"), "leo": (leo, "anime_prince", "#d4dbe6", "#f8fbff", "#f6cda8"), "grandpa": (grandpa, None, "#ece6da", None, "#e8a888"),
    "baker": (baker, None, "#4a2c1c", None, "#eeb490"), "uncle": (uncle, None, "#5a3a28", None, "#e0a07a"), "king": (king, "anime_foam", "#e6e8ec", None, "#d8dce8"), "queen": (queen, "anime_tide", "#c8486a", "#ffb0c8", "#f2dce4"),
    "judge": (judge, None, "#8a5a34", None, "#eab894"), "folka": (folka, "anime_storm", "#5a3a2a", None, "#dca47c"), "folkb": (folkb, "anime_hime", "#8a4a2a", None, "#eab894"), "crowd": (folka, "anime_bob", "#4a3428", None, "#e4b08a"),
}


def main(names):
    for w in names or CAST:
        L.reset()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        face = L.mat("face", "#ffffff", 0.6)
        if w in ("king", "queen"):                                                                    # only the face shell: the head behind it is hollow
            b2 = L.Builder(L.BONES)
            b2.head((0, 0, 4.62), 0.665, 1.24, skin, face)
            fi = b2.mats.index(face)
            bmesh.ops.delete(b2.bm, geom=[f for f in b2.bm.faces if f.material_index != fi], context="FACES")
            b2.to_object("Face", rig)
        else:
            b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
        if st:
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c8322c", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        elif col:
            hm = L.mat("hair_main", col, 0.42)
            for s in (1, -1):
                b.box((0.66 * s, 0.02, 4.84), (0.10, 0.40, 0.42), hm, "Head", bevel=0.045)
            for k in range(9):
                a = PI + (k - 4) * 0.27
                b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.72 - 0.05 * (k % 2)), 0.17, hm, "Head", scale=(1, 0.7, 1.7), seg=10)
        C.finish(b, rig, "Outfit")
        lite = {"crowd": 0.13, "leo": 0.36, "king": 0.6, "queen": 0.6}.get(w)
        if lite:
            for ob in [o for o in bpy.data.objects if o.type == "MESH" and (w == "crowd" or o.name == "Outfit")]:
                md = ob.modifiers.new("Lite", "DECIMATE")
                md.ratio = lite
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.modifier_move_to_index(modifier="Lite", index=0)
                bpy.ops.object.modifier_apply(modifier="Lite")
        L.export_glb(os.path.join(OUT, f"fr_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
