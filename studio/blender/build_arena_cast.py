"""The cast of "My Village Is a Battle ARENA": a village where every child makes a suit of armour from things in the kitchen and the shed.
Milo wears his father's coat (far too big) and a pot lid; Rico a polished tray with a sun on it; Grandma slippers, a cardigan and huge glasses.

Run: .venv/bin/python blender/build_arena_cast.py [names]  -> assets/ar_<name>.glb   (names: see CAST)
"""
import math
import os
import random
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import samurai as Z  # noqa: E402
from clothes import SIDES, m, shade  # noqa: E402
from build_fish_cast import rope, hands, feather, X90, Y90  # noqa: E402
import build_giant_cast  # noqa: E402,F401  (its hairstyles)

PI = math.pi
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
metal = lambda c, r=0.35: m("metal", c, r, 1.0)
BRASS, TIN, IRON, COPPER = "#c8923a", "#aeb4bc", "#4e525c", "#c06a3c"
A = lambda *p: np.array(p, float)


# ---------- hair of this film ----------
def anime_sandstorm(h):
    """Milo: small dark mop, cut by his mother with the kitchen scissors; three tufts never lie down."""
    line = H.hairline(0.40, 0.0, -0.36)
    h.cap(line, off=0.08)
    H.sides(h, 0.08, line, w=0.36, sw=0.20)
    for az, s0, up, ln, w in ((3.1, 0.48, 0.35, 0.50, 0.54), (2.3, 0.50, 0.30, 0.56, 0.54), (-2.3, 0.50, 0.35, 0.52, 0.54), (1.55, 0.52, 0.40, 0.50, 0.52), (-1.55, 0.52, 0.40, 0.48, 0.52),
                              (2.7, 0.26, 0.95, 0.60, 0.54), (-2.6, 0.28, 0.95, 0.56, 0.54), (1.4, 0.28, 1.0, 0.56, 0.52), (-1.3, 0.28, 1.1, 0.54, 0.52), (0.1, 0.16, 1.4, 0.52, 0.48)):
        h.spike(az, s0, H.rad(az, up) + [-0.15, 0, 0], ln, w, bend=(-0.16, -0.06, 0.06), th=w * 0.62)
    for a, l_ in ((0.5, 0.95), (-0.3, 0.80), (2.6, 0.88)):
        h.spike(a, 0.10, H.rad(a, 1.7), l_, 0.36, bend=(0.22 * math.sin(a * 3), -0.1, -0.12), th=0.26)
    h.bangs(((0.0, -0.95, 0.02, 0.32), (-0.1, -0.60, 0.16, 0.34), (-0.05, -0.26, 0.08, 0.34), (0.02, 0.10, 0.19, 0.34), (0.10, 0.46, 0.05, 0.36), (0.30, 0.88, 0.10, 0.32)))


def anime_corona(h):
    """Rico: gold, thick and swept up, every lock like a ray of the sun."""
    line = H.hairline(0.44, -0.02, -0.48)
    h.cap(line, off=0.075)
    H.sides(h, 0.20, line, w=0.38, sw=0.08)
    for ring, (s0, up, ln, cnt) in enumerate(((0.50, 0.30, 0.74, 9), (0.32, 0.95, 0.88, 8), (0.12, 2.0, 0.98, 5))):
        for i in range(cnt):
            az = -PI + 2 * PI * (i + 0.5 * (ring % 2)) / cnt
            if ring == 0 and abs(az) < 1.0:
                continue
            h.spike(az, s0, H.rad(az, up, back=0.25), ln * (0.9 + 0.2 * (i % 2)), 0.54, bend=(0.10 * math.sin(az), -0.10, 0.20), th=0.32)
    h.bangs(((-0.15, -0.95, -0.10, 0.32), (-0.30, -0.62, 0.16, 0.34), (-0.35, -0.20, 0.24, 0.32), (0.30, 0.20, 0.22, 0.32), (0.30, 0.62, 0.12, 0.34), (0.15, 0.98, -0.14, 0.32)))
    h.streak(lambda: [h.spike(a, 0.24, H.rad(a, 1.5, back=0.2), 1.0, 0.30, bend=(0, -0.1, 0.2), th=0.22) for a in (-2.2, -0.9, 0.9, 2.2)])


def anime_bolt(h):
    """The lightning boy: everything stands on end, in zigzags."""
    line = H.hairline(0.42, 0.0, -0.34)
    h.cap(line, off=0.075)
    H.sides(h, 0.04, line, w=0.34, sw=0.05)
    r = random.Random(4)
    for ring, (s0, up, cnt) in enumerate(((0.46, 0.7, 10), (0.26, 1.5, 9), (0.08, 3.0, 5))):
        for i in range(cnt):
            az = -PI + 2 * PI * (i + 0.5 * ring) / cnt
            if ring == 0 and abs(az) < 0.8:
                continue
            h.spike(az, s0, H.rad(az, up), 0.75 + 0.3 * r.random(), 0.42, bend=(0.25 * (-1) ** i, 0.0, 0.1), th=0.26)
    h.bangs(((-0.1, -0.7, 0.26, 0.28), (0.0, -0.25, 0.32, 0.28), (0.0, 0.2, 0.28, 0.28), (0.1, 0.7, 0.24, 0.28)))


def anime_granny(h):
    """Grandma: soft white hair pulled into a round bun on top, with two loose curls."""
    line = H.hairline(0.44, 0.04, -0.34)
    h.cap(line, off=0.06)
    H.pulled(h, PI, 0.12, 30, line)
    top = H.scalp(PI, 0.10, 0.10)
    for k in range(4):
        t = np.linspace(0, 1, 30)
        g = t * 2 * PI * 1.15 + k * 1.57
        r = 0.34 * (1 - 0.35 * t)
        h.lock(np.stack([top[0] + np.cos(g) * r, top[1] + np.sin(g) * r, top[2] + 0.10 + 0.34 * t], -1), 0.26, th=0.18, full=0.5, tip=0.2, n=36, centre=top + [0, 0, 0.2])
    for s in (1, -1):
        h.curl(H.scalp(1.0 * s, H.z_to_s(0.12), 0.08), [0, 0, -1], 0.09, 0.42, 2.2, w=0.06)


H.STYLES.update(anime_sandstorm=anime_sandstorm, anime_corona=anime_corona, anime_bolt=anime_bolt, anime_granny=anime_granny)


# ---------- things from the kitchen and the shed ----------
def lid(b, p, r, col, bone="Torso", y=-1, knob="#6a4326", dent=True):
    """A pot lid worn as a shield: rim, dome, rings, a wooden knob."""
    x, yy, z = p
    mt = metal(col, 0.38)
    b.cyl((x, yy, z), r, 0.07, mt, bone, rot=X90, seg=36)
    b.sphere((x, yy, z), r * 0.88, mt, bone, scale=(1, 0.34, 1), seg=26)
    t = np.linspace(0, 2 * PI, 34)
    for q, w in ((1.0, 0.045), (0.72, 0.022), (0.46, 0.022)):
        Z.tube(b, np.stack([x + np.cos(t) * r * q, np.full(34, yy + y * r * 0.88 * 0.34 * math.sqrt(max(0, 1 - q * q))), z + np.sin(t) * r * q], -1), w, metal(shade(col, 0.8), 0.4), bone, seg=6)
    b.cyl((x, yy + y * (r * 0.30 + 0.06), z), r * 0.13, 0.14, m("wood", knob, 0.8), bone, rot=X90, seg=14)
    b.sphere((x, yy + y * (r * 0.30 + 0.17), z), r * 0.19, m("wood", knob, 0.8), bone, scale=(1, 0.6, 1), seg=14)
    for k in range(6):
        a = k * PI / 3 + 0.3
        b.sphere((x + math.cos(a) * r * 0.9, yy + y * 0.05, z + math.sin(a) * r * 0.9), 0.032, metal(BRASS), bone, seg=8)


def spoon(b, p, d, ln, mt, bone="Torso", bowl=0.13):
    p, d = A(*p), A(*d)
    d /= np.linalg.norm(d)
    Z.tube(b, [tuple(p), tuple(p + d * ln * 0.75)], 0.035, mt, bone, seg=7)
    b.sphere(tuple(p + d * ln * 0.88), bowl, mt, bone, scale=(0.8, 0.35, 1.25), seg=14)


def fork(b, p, s, mt, bone, h=0.5):
    x, y, z = p
    b.box((x, y, z), (0.06, 0.04, h * 0.5), mt, bone, bevel=0.01, seg=1)
    b.box((x, y, z + h * 0.28), (0.22 * s, 0.04, 0.07), mt, bone, bevel=0.01, seg=1)
    for k in range(4):
        b.box((x + (k - 1.5) * 0.06 * s, y, z + h * 0.46), (0.03, 0.035, h * 0.34), mt, bone, bevel=0.005, seg=1)


def strap(b, p0, p1, col, bone="Torso", w=0.16, y=-0.60, buckle=True):
    """A leather strap across the chest, over the shoulder and down the back."""
    le = m("leather", col, 0.6)
    (x0, z0), (x1, z1) = p0, p1
    a = math.atan2(z1 - z0, x1 - x0)
    for q in (y, -y):
        b.box(((x0 + x1) / 2, q, (z0 + z1) / 2), (math.hypot(x1 - x0, z1 - z0), 0.07, w), le, bone, bevel=0.02, rot=(0, -a, 0), seg=2)
    b.box((x1, 0, z1 + 0.02), (w * 1.3, abs(y) * 2 + 0.08, 0.07), le, bone, bevel=0.02)
    if buckle:
        cx, cz = x0 * 0.62 + x1 * 0.38, z0 * 0.62 + z1 * 0.38
        b.box((cx, y - 0.05, cz), (0.24, 0.05, 0.24), metal(BRASS), bone, bevel=0.03, rot=(0, -a, 0))
        b.box((cx, y - 0.07, cz), (0.13, 0.05, 0.13), le, bone, bevel=0.01, rot=(0, -a, 0), seg=1)


def patch(b, p, s, col, bone="Torso", rot=0.0, out=-1, thread="#f0e2c4"):
    x, y, z = p
    b.box((x, y, z), (s, 0.05, s * 0.92), m("cloth", col, 0.9), bone, bevel=0.02, rot=(0, rot, 0), seg=2)
    for q in range(4):
        a = rot + q * PI / 2
        e = lambda t: (x + s * 0.42 * math.cos(a) - t * math.sin(a), y + 0.035 * out, z - s * 0.42 * math.sin(a) - t * math.cos(a))
        C.stitches(b, e(-s * 0.40), e(s * 0.40), m("cloth", thread, 0.9), bone, 5, r=0.014)


def shirt(b, col, skin=None, kind="cloth", cuff=None, short=False, w=2.02):
    mt = m(kind, col, 0.9)
    b.box((0, 0, 3.0), (w, 1.06, 2.0), mt, "Torso", bevel=0.10, seg=4)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        if short:
            b.box((x, 0, 3.42), (1.05, 1.06, 1.16), mt, arm, bevel=0.12, seg=4)
            b.box((x, 0, 2.86), (1.10, 1.11, 0.14), m(kind, cuff or shade(col, 0.8), 0.9), arm, bevel=0.04)
            b.box((x, 0, 2.45), (0.90, 0.90, 1.0), skin, arm, bevel=0.1)
        else:
            b.box((x, 0, 3.12), (1.03, 1.04, 1.76), mt, arm, bevel=0.13, seg=4)
            for k in range(3):
                b.box((x, 0, 2.84 + 0.12 * k), (1.055, 1.065, 0.05), m(kind, shade(col, 0.82), 0.9), arm, bevel=0.02, rot=(0.05 * (-1) ** k, 0.06 * (-1) ** k, 0), seg=2)
            b.box((x, 0, 2.34), (1.10, 1.11, 0.24), m(kind, cuff or shade(col, 0.75), 0.9), arm, bevel=0.05)


def legs(b, col, boot, kind="canvas", h=0.8, wraps=None):
    C.trousers(b, col, kind)
    C.boots(b, boot, top=h, trim=shade(boot, 1.4))
    if wraps:
        for s, _, leg in SIDES:
            for k in range(5):
                b.box((0.5 * s, 0, 0.92 + 0.13 * k), (1.03, 1.05, 0.10), m("canvas", wraps, 0.95), leg, bevel=0.03, rot=(0.10 * (-1) ** k, 0.05, 0), seg=2)


def tiles(b, arm, s, cols, rows=3, z=3.95, bone=None):
    """Roof tiles tied together as a shoulder piece."""
    for j in range(rows):
        for k in range(4 - (j == 0)):
            y = (k - (3 - (j == 0)) / 2) * 0.33
            c = m("stone", cols[(j + k) % len(cols)], 0.8)
            x = 1.5 * s + s * (0.10 + 0.17 * j)
            b.cyl((x + 0.12 * s, y, z - 0.22 * j), 0.17, 0.46, c, arm, rot=(0, s * (0.9 + 0.12 * j), 0), seg=12)
        rope(b, [(1.5 * s + s * (0.10 + 0.17 * j), -0.70, z - 0.22 * j), (1.5 * s + s * (0.18 + 0.17 * j), 0, z + 0.14 - 0.22 * j), (1.5 * s + s * (0.10 + 0.17 * j), 0.70, z - 0.22 * j)], 0.03, bone=arm)


def quilt(b, col, z0=2.15, z1=3.95, w=2.12, d=1.18):
    """Padded vest, stitched in diamonds."""
    mt, st = m("cloth", col, 0.9), m("cloth", shade(col, 1.45), 0.9)
    b.box((0, 0, (z0 + z1) / 2), (w, d, z1 - z0), mt, "Torso", bevel=0.13, seg=4)
    for y in (-1, 1):
        for k in range(-3, 4):
            for q in (1, -1):
                x0 = k * 0.42
                pts = [(x0 + q * t * 0.55, z0 + 0.1 + t * (z1 - z0 - 0.2)) for t in np.linspace(0, 1, 9)]
                pts = [p for p in pts if abs(p[0]) < w / 2 - 0.1]
                if len(pts) > 1:
                    Z.tube(b, [(px, y * (d / 2 + 0.005), pz) for px, pz in pts], 0.014, st, "Torso", seg=4)


# ---------- people ----------
def milo(b, skin, rig=None):
    """Father's coat, far too big: the sleeves cover his hands, the hem hangs at his knees. On it a pot lid, a wooden spoon, one soup-ladle shoulder."""
    co, li = "#8a6238", "#c8463a"
    mt, dk, cr = m("canvas", co, 0.9), m("canvas", shade(co, 0.70), 0.9), m("cloth", "#efe2c6", 0.9)
    b.box((0, 0, 3.0), (2.10, 1.14, 2.0), mt, "Torso", bevel=0.12, seg=4)
    for y in (-0.59,):
        b.box((0, y, 3.55), (0.50, 0.06, 0.80), cr, "Torso", bevel=0.03, seg=2)
        for s in (1, -1):                                                                 # lapels
            b.box((0.40 * s, y - 0.04, 3.62), (0.34, 0.08, 0.72), dk, "Torso", bevel=0.03, rot=(0, 0.42 * s, 0), seg=2)
        b.box((0.02, y - 0.01, 2.70), (0.06, 0.08, 1.05), dk, "Torso", bevel=0.01, seg=1)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.02), (1.13, 1.14, 1.96), mt, arm, bevel=0.15, seg=4)
        for k in range(4):
            b.box((x, 0, 2.62 + 0.15 * k), (1.155, 1.165, 0.06), dk, arm, bevel=0.025, rot=(0.06 * (-1) ** k, 0.07 * (-1) ** k, 0), seg=2)
        b.box((x, 0, 2.18), (1.26, 1.27, 0.36), dk, arm, bevel=0.08)
        b.box((x, 0, 2.02), (1.16, 1.17, 0.10), m("cloth", li, 0.85), arm, bevel=0.04)
        b.box((x, 0, 1.94), (0.78, 0.78, 0.26), skin, arm, bevel=0.1)
        for k in range(2):
            b.cyl((x + 0.64 * s, 0, 2.12 + 0.13 * k), 0.055, 0.05, m("wood", "#e0c088", 0.7), arm, rot=Y90, seg=10)

        def sk(v0, v1, off, s=s):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = 2 * PI * u
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                k = 1 + 0.16 * v + 0.04 * v * math.sin(a * 5 + s)
                return (0.53 * s + math.sin(a) * q * (0.57 + off) * k, -math.cos(a) * q * (0.60 + off) * k, 2.20 - 1.16 * v + 0.04 * math.sin(a * 3 + s) * v)
            return f
        F.sheet(b, sk(0, 1, 0), 44, 8, mt, leg, th=0.07)
        F.sheet(b, sk(0.86, 0.97, 0.014), 44, 2, dk, leg, th=0.06)
        C.stitches(b, (0.9 * s, -0.74, 1.12), (0.2 * s, -0.74, 1.12), m("cloth", "#e8c878", 0.9), leg, 9, r=0.016)
        b.box((0.62 * s, -0.66, 1.72), (0.52, 0.08, 0.16), dk, leg, bevel=0.03)
        for k in range(3):                                                                   # striped socks
            b.box((0.5 * s, 0, 0.98 - 0.17 * k), (0.90, 0.92, 0.18), m("knit", ("#c8463a", "#efe2c6")[k % 2], 0.95), leg, bevel=0.05)
        bo = m("leather", "#6a3f26", 0.45)
        b.box((0.5 * s, 0.02, 0.44), (0.98, 1.00, 0.52), bo, leg, bevel=0.10, seg=4)
        b.box((0.5 * s, -0.22, 0.27), (0.98, 1.22, 0.38), bo, leg, bevel=0.16, seg=4)
        b.box((0.5 * s, -0.14, 0.07), (1.05, 1.44, 0.14), m("plain", "#2a1c14", 0.8), leg, bevel=0.05)
        la = m("cloth", "#f4ead0", 0.85)
        for k in range(3):
            Z.tube(b, [(0.5 * s - 0.20, -0.46 - 0.13 * k, 0.64 - 0.09 * k), (0.5 * s + 0.20, -0.52 - 0.13 * k, 0.61 - 0.09 * k)], 0.032, la, leg, seg=6)
        if s > 0:                                                                            # tied
            for q in (1, -1):
                Z.tube(b, [(0.5, -0.50, 0.68), (0.5 + 0.20 * q, -0.60, 0.76), (0.5 + 0.26 * q, -0.60, 0.64), (0.5, -0.50, 0.68)], 0.030, la, leg, seg=6)
        else:                                                                                # and the one that never is
            Z.tube(b, [(-0.5, -0.50, 0.68), (-0.74, -0.66, 0.60), (-0.98, -0.82, 0.30), (-1.12, -1.00, 0.06), (-1.02, -1.22, 0.04), (-0.80, -1.30, 0.05), (-0.86, -1.52, 0.04)], 0.034, la, leg, seg=7)
            Z.tube(b, [(-0.5, -0.50, 0.68), (-0.34, -0.74, 0.58), (-0.22, -0.98, 0.20), (-0.30, -1.16, 0.05), (-0.50, -1.34, 0.04)], 0.034, la, leg, seg=7)
    patch(b, (0.70, -0.60, 2.52), 0.40, "#3f7a86", rot=0.12)
    patch(b, (-0.62, 0.60, 3.30), 0.46, "#c8463a", rot=-0.2, out=1)
    patch(b, (0.42, 0.60, 2.62), 0.38, "#d8a23c", rot=0.25, out=1)
    lid(b, (-0.12, -0.72, 3.04), 0.56, TIN)
    strap(b, (-0.98, 2.42), (0.78, 4.00), "#5a3420", buckle=False)
    strap(b, (0.98, 2.42), (-0.78, 4.00), "#5a3420", buckle=False)
    rope(b, [(math.sin(a) * 1.12, -math.cos(a) * 0.68, 2.22 + 0.03 * math.sin(a * 5)) for a in np.linspace(0, 2 * PI, 30)], 0.06)
    for q in (1, -1):
        rope(b, [(0.36, -0.70, 2.24), (0.36 + 0.10 * q, -0.76, 2.02), (0.36 + 0.14 * q, -0.76, 1.80)], 0.05)
    spoon(b, (0.98, -0.45, 1.75), (0.02, -0.1, 1), 1.35, m("wood", "#c8965a", 0.8), bowl=0.17)
    b.sphere((-1.62, 0, 3.92), 0.66, metal(COPPER, 0.4), "RightArm", scale=(1.0, 1.0, 0.50), seg=26, cut_below=-0.02)      # a copper bowl on one shoulder
    Z.tube(b, [(-1.62 + math.cos(t) * 0.66, math.sin(t) * 0.66, 3.92) for t in np.linspace(0, 2 * PI, 30)], 0.045, metal(shade(COPPER, 0.8), 0.4), "RightArm", seg=6)
    strap_ = m("leather", "#5a3420", 0.6)
    b.box((-1.5, 0, 3.30), (1.17, 1.18, 0.13), strap_, "RightArm", bevel=0.03)
    C.scarf(b, "#c8463a", "#d8a23c", tail=1.0)


def rico(b, skin, rig=None):
    """The most popular boy in the village: a white tunic, a polished breakfast tray with a hammered sun, lamellar of brass spoon backs, a white cape lined with orange."""
    wh, go, gd, orr = m("cloth", "#ece6d8", 0.7), metal("#e0a83c", 0.28), metal("#a8742a", 0.35), m("cloth", "#e8762a", 0.8)
    b.box((0, 0, 3.0), (2.02, 1.05, 2.0), wh, "Torso", bevel=0.10, seg=4)
    b.cyl((0, -0.60, 3.16), 0.74, 0.10, go, "Torso", rot=X90, seg=44)
    t = np.linspace(0, 2 * PI, 46)
    Z.tube(b, np.stack([np.cos(t) * 0.74, np.full(46, -0.64), 3.16 + np.sin(t) * 0.74], -1), 0.05, gd, "Torso", seg=7)
    b.sphere((0, -0.64, 3.16), 0.24, orr, "Torso", scale=(1, 0.42, 1), seg=20)
    for k in range(16):
        a = k * PI / 8
        r1 = 0.62 if k % 2 == 0 else 0.48
        Z.tube(b, [(math.cos(a) * 0.29, -0.66, 3.16 + math.sin(a) * 0.29), (math.cos(a + 0.10 * (k % 2)) * r1, -0.655, 3.16 + math.sin(a + 0.10 * (k % 2)) * r1)], lambda u: 0.055 * (1 - 0.9 * u), gd if k % 2 else m("gloss", "#ffcf5a", 0.2), "Torso", seg=6)
    strap(b, (-0.95, 2.60), (0.80, 4.00), "#8a4a24", w=0.14, buckle=False)
    strap(b, (0.95, 2.60), (-0.80, 4.00), "#8a4a24", w=0.14, buckle=False)
    F.scales(b, [go, gd], "Torso", 0, 1.03, 0.555, 2.24, 2.62, step=0.24)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.10), (1.03, 1.04, 1.78), wh, arm, bevel=0.13, seg=4)
        b.box((x, 0, 2.54), (1.11, 1.12, 0.62), m("leather", "#8a4a24", 0.5), arm, bevel=0.07)
        for k in range(3):
            b.box((x, 0, 2.36 + 0.18 * k), (1.14, 1.15, 0.06), go, arm, bevel=0.02, seg=2)
        for j in range(3):                                                                 # shoulder: three rows of plates
            b.sphere((x + 0.06 * s, 0, 3.94 - 0.24 * j), 0.68 + 0.03 * j, (go, m("gloss", "#f4ecdc", 0.25), go)[j], arm, scale=(0.98, 1.0, 0.42), seg=28, cut_below=-0.10)
            for k in range(9):
                a = 2 * PI * k / 9
                b.sphere((x + 0.06 * s + math.cos(a) * (0.66 + 0.03 * j), math.sin(a) * (0.66 + 0.03 * j), 3.90 - 0.24 * j), 0.045, gd, arm, seg=8)
        F.scales(b, [go, m("gloss", "#f0e6d0", 0.25), gd], leg, 0.5 * s, 0.56, 0.60, 1.52, 2.10, step=0.27)
        b.box((0.5 * s, 0, 1.2), (0.93, 0.95, 1.5), m("canvas", "#d8c8a8", 0.9), leg, bevel=0.09)
        b.box((0.5 * s, 0, 0.62), (1.0, 1.02, 0.94), m("leather", "#8a4a24", 0.4), leg, bevel=0.12, seg=4)
        b.box((0.5 * s, -0.55, 0.82), (0.62, 0.08, 0.60), go, leg, bevel=0.05)
        b.box((0.5 * s, 0, 1.12), (1.08, 1.10, 0.14), go, leg, bevel=0.05)
        b.box((0.5 * s, -0.24, 0.27), (0.99, 1.10, 0.34), m("leather", "#8a4a24", 0.4), leg, bevel=0.15, seg=4)
        b.box((0.5 * s, -0.12, 0.07), (1.04, 1.36, 0.14), m("plain", "#3a2216", 0.7), leg, bevel=0.05)
    b.box((0, 0, 2.18), (2.12, 1.16, 0.24), orr, "Torso", bevel=0.05)
    for q in (1, -1):
        Z.tube(b, [(0.1 * q, -0.66, 2.16), (0.22 * q, -0.74, 1.86), (0.20 * q, -0.72, 1.42)], lambda u: 0.12 + 0.05 * u, orr, "Torso", seg=8, flat=0.3)
    b.cyl((0, -0.63, 2.18), 0.17, 0.10, go, "Torso", rot=X90, seg=20)
    F.cloak(b, "#ece6d8", lining="#e8762a", hem="#e0a83c", top=1.05, bottom=2.0, z1=0.25)
    for s in (1, -1):
        b.cyl((0.86 * s, -0.50, 3.92), 0.19, 0.09, go, "Torso", rot=X90, seg=22)
    C.hands(b, skin)


def grandma(b, skin, rig=None):
    """Sixty years in a chair: a lavender cardigan over a flowered dress, a shawl she made herself, enormous glasses, needles in her bun, pink slippers."""
    la, cr = "#8f7ab8", "#f2e8d4"
    mt, dr = m("knit", la, 0.95), m("cloth", "#5a4a78", 0.9)
    b.box((0, 0, 3.0), (2.04, 1.12, 2.0), mt, "Torso", bevel=0.14, seg=4)
    b.sphere((0, -0.24, 2.60), 0.92, mt, "Torso", scale=(1.02, 0.56, 0.72), seg=26)
    b.box((0, -0.60, 3.62), (0.52, 0.07, 0.72), m("cloth", cr, 0.9), "Torso", bevel=0.03)
    for k in range(4):
        b.sphere((0.05, -0.62 - (0.14 if k < 2 else 0.02), 3.34 - 0.34 * (3 - k) + 0.2), 0.065, m("gloss", "#e8b040", 0.2), "Torso", scale=(1, 0.5, 1), seg=10)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.10), (1.06, 1.07, 1.80), mt, arm, bevel=0.16, seg=4)
        C.ribs(b, mt, arm, 1.5 * s, 2.34, 1.12, 1.13, 0.26, 7)
        b.box((1.5 * s, 0, 2.08), (0.86, 0.86, 0.42), skin, arm, bevel=0.12)
        for k in range(3):
            b.sphere((0.42 * s + 0.0 * k, 0, 0), 0.01, mt, "Torso", seg=4)
        sl, po = m("knit", "#e87a9a", 0.95), m("knit", "#fff2e8", 0.95)
        b.box((0.5 * s, 0, 0.42), (0.80, 0.82, 0.66), m("knit", "#d8c8b0", 0.95), leg, bevel=0.10)
        b.box((0.5 * s, -0.20, 0.23), (0.98, 1.28, 0.44), sl, leg, bevel=0.18, seg=5)
        b.box((0.5 * s, -0.12, 0.05), (1.02, 1.32, 0.10), m("plain", "#8a5a4a", 0.8), leg, bevel=0.04)
        for k in range(10):
            a = k * 0.628
            b.sphere((0.5 * s + math.cos(a) * 0.12, -0.72 + math.sin(a) * 0.10, 0.50 + 0.04 * (k % 3)), 0.10, po, leg, seg=8)
    F.skirt(b, "#5a4a78", 2.16, 0.62, x=0.56, y=0.60, flare=0.30)
    r = random.Random(3)
    for s, _, leg in SIDES:                                                                # flowers on the dress
        for k in range(12):
            a, z = r.uniform(-1.4, 1.4), r.uniform(0.85, 1.95)
            rr = 0.60 * (1 + 0.30 * (2.16 - z) / 1.54)
            x, y = 0.56 * s + math.sin(a) * rr, -math.cos(a) * (rr + 0.05)
            for q in range(5):
                w = q * 1.257
                b.sphere((x + 0.055 * math.cos(w), y, z + 0.055 * math.sin(w)), 0.042, m("cloth", ("#f0a0b8", "#f0d070", "#e8e0f0")[k % 3], 0.9), leg, scale=(1, 0.4, 1), seg=6)
    for y in (-1, 1):                                                                         # shawl with fringe
        for j in range(5):
            for k in range(15 - 2 * j):
                x = (k - (14 - 2 * j) / 2) * 0.155
                b.sphere((x, y * (0.63 - 0.015 * j), 3.96 - 0.14 * j), 0.092, m("knit", (cr, "#e8b8a0")[j % 2], 0.95), "Torso", scale=(1, 0.42, 0.95), seg=8)
        for k in range(9):
            x = (k - 4) * 0.23
            z = 3.40 - 0.02 * abs(k - 4) + 0.15 * abs(k - 4) * 0.8
            Z.tube(b, [(x, y * 0.62, z), (x + 0.02, y * 0.66, z - 0.2)], 0.024, m("knit", cr, 0.95), "Torso", seg=5)
    for s, arm, _ in SIDES:
        b.sphere((1.5 * s, 0, 3.80), 0.68, m("knit", cr, 0.95), arm, scale=(1, 1, 0.52), seg=24, cut_below=-0.15)
    fr, gl = m("gloss", "#c84a3a", 0.15), None
    for s in (1, -1):                                                                          # the glasses
        t = np.linspace(0, 2 * PI, 40)
        P = np.stack([0.265 * s + np.cos(t) * 0.255, -0.74 + 0.10 * (0.265 * s + np.cos(t) * 0.255) ** 2, 4.66 + np.sin(t) * 0.265], -1)
        Z.tube(b, P, 0.042, fr, "Head", seg=8)
        Z.tube(b, [(0.50 * s, -0.71, 4.72), (0.66 * s, -0.40, 4.74), (0.69 * s, 0.05, 4.70)], 0.030, fr, "Head", seg=6)
        b.sphere((0.31 * s, -0.66, 4.30), 0.12, m("skin", "#f0a898", 0.6), "Head", scale=(1.2, 0.35, 0.8), seg=10)
    Z.tube(b, [(-0.02, -0.745, 4.70), (0, -0.77, 4.74), (0.02, -0.745, 4.70)], 0.040, fr, "Head", seg=6)
    for q, c in ((1, "#e8b040"), (-1, "#58a8b8")):                                              # needles in the bun
        Z.tube(b, [(-0.75 * q, 0.10, 5.62), (0.75 * q, 0.02, 5.90)], 0.028, metal("#c8ccd4"), "Head", seg=6)
        b.sphere((0.78 * q, 0.02, 5.91), 0.085, m("gloss", c, 0.2), "Head", seg=10)


def mom(b, skin, rig=None):
    """Mom: a moss-green dress with rolled sleeves, a white apron with embroidered chickens, a kerchief, flour on her cheek."""
    gr, cr = "#5a7a48", "#f2e8d4"
    mt, ap, re = m("cloth", gr, 0.9), m("canvas", cr, 0.95), m("cloth", "#c8503c", 0.85)
    b.box((0, 0, 3.0), (2.0, 1.04, 2.0), mt, "Torso", bevel=0.10, seg=4)
    F.skirt(b, gr, 2.16, 0.55, x=0.56, y=0.58, flare=0.36, hem=None)
    b.box((0, -0.56, 3.05), (1.20, 0.06, 1.40), ap, "Torso", bevel=0.03)
    for s in (1, -1):
        b.box((0.52 * s, -0.55, 3.88), (0.18, 0.07, 0.34), ap, "Torso", bevel=0.02, seg=1)
        b.box((0.42 * s, 0.55, 3.35), (0.16, 0.05, 1.5), ap, "Torso", bevel=0.02, rot=(0, 0.35 * s, 0), seg=1)
    b.box((0, 0, 2.20), (2.08, 1.13, 0.22), re, "Torso", bevel=0.05)
    for q in (1, -1):
        b.sphere((0.22 * q, 0.70, 2.24), 0.22, re, "Torso", scale=(1.2, 0.5, 0.8), seg=12)
        Z.tube(b, [(0.05 * q, 0.68, 2.2), (0.24 * q, 0.84, 1.8), (0.30 * q, 0.90, 1.3)], 0.10, re, "Torso", seg=7, flat=0.4)
    for k in range(5):                                                                          # chickens on the apron
        x, z = -0.44 + 0.22 * k, 2.62 + 0.05 * (k % 2)
        b.sphere((x, -0.60, z), 0.085, m("cloth", "#d8903a", 0.9), "Torso", scale=(1.2, 0.3, 0.9), seg=8)
        b.sphere((x + 0.08, -0.60, z + 0.09), 0.045, m("cloth", "#d8903a", 0.9), "Torso", scale=(1, 0.4, 1), seg=7)
        b.sphere((x + 0.08, -0.61, z + 0.14), 0.025, re, "Torso", seg=5)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.36), (1.05, 1.06, 1.28), mt, arm, bevel=0.14, seg=4)
        for k in range(3):
            b.box((1.5 * s, 0, 2.72 + 0.10 * k), (1.15, 1.16, 0.10), m("cloth", shade(gr, 1.25), 0.9), arm, bevel=0.04)
        b.box((1.5 * s, 0, 2.30), (0.88, 0.88, 0.86), skin, arm, bevel=0.1)
        b.box((0.32 * s, -0.84, 1.40), (0.68, 0.05, 1.40), ap, leg, bevel=0.02, rot=(-0.12, 0, 0), seg=2)
        for k in range(4):
            b.box((0.08 * s + 0.17 * k * s, -0.955, 0.84), (0.09, 0.03, 0.09), re, leg, bevel=0.01, rot=(0, 0.78, 0), seg=1)
        b.box((0.5 * s, -0.08, 0.30), (0.88, 1.10, 0.60), m("leather", "#7a4630", 0.5), leg, bevel=0.14)
    b.sphere((0, 0.05, 5.02), 0.755, re, "Head", scale=(1.03, 1.04, 0.66), cut_below=0.12, seg=30)
    for k in range(26):
        a = k * 2.4
        q = 0.70 * math.sqrt((k + 0.5) / 26)
        b.sphere((math.cos(a) * q, 0.05 + math.sin(a) * q, 5.02 + 0.50 * math.sqrt(max(0, 1 - (q / 0.76) ** 2))), 0.04, ap, "Head", seg=6)
    for s in (1, -1):
        b.sphere((0.16 * s, 0.80, 4.96), 0.17, re, "Head", scale=(1.2, 0.5, 0.8), seg=10)
    C.hands(b, skin)


def nia(b, skin, rig=None):
    """Nia: a terracotta poncho with a woven border, roof tiles on her shoulders, a bread board on her back, leather leg wraps."""
    te, sa = "#c0603a", "#e0c08a"
    shirt(b, "#e8d8b4", skin, "canvas", cuff="#8a4a2c")
    legs(b, "#6a5a3c", "#5a3524", wraps="#d8c090")

    def pon(v0, v1, off):
        def f(u, v):
            v = v0 + (v1 - v0) * v
            a = 2 * PI * u
            q = (abs(math.cos(a)) ** 3 + abs(math.sin(a)) ** 3) ** (-1 / 3)
            pt = max(abs(math.cos(a)), 0) ** 6
            r = 0.48 + 0.72 * min(1, v * 1.5)
            return (math.sin(a) * q * (r * 0.96 + off), -math.cos(a) * q * (r * 0.60 + off) - 0.04 * math.cos(a), 4.08 - 0.05 * v - v * (0.62 + 0.72 * pt) + 0.04 * math.sin(a * 9) * v)
        return f
    F.sheet(b, pon(0, 1, 0), 60, 12, m("cloth", te, 0.9), th=0.06)
    F.sheet(b, pon(0.74, 0.84, 0.02), 60, 2, m("cloth", "#f0d890", 0.9), th=0.07)
    F.sheet(b, pon(0.88, 0.94, 0.02), 60, 2, m("cloth", "#2f6a70", 0.9), th=0.07)
    e = pon(1, 1, 0)
    for k in range(48):
        p = A(*e(k / 48, 0))
        Z.tube(b, [tuple(p), tuple(p - A(0, 0, 0.16))], 0.022, m("cloth", "#f0d890", 0.9), "Torso", seg=4)
    for s, arm, _ in SIDES:
        tiles(b, arm, s, ("#b8502e", "#c86a3e", "#a04426"))
    b.box((0, 0, 2.20), (2.10, 1.14, 0.22), m("leather", "#5a3524", 0.6), "Torso", bevel=0.05)
    b.cyl((0, -0.62, 2.20), 0.17, 0.08, metal(BRASS), "Torso", rot=X90, seg=18)
    b.box((0.05, 0.86, 3.05), (1.15, 0.14, 1.7), m("wood", "#c89a5e", 0.8), "Torso", bevel=0.07, rot=(0, 0.12, 0))
    b.cyl((0.16, 0.86, 4.04), 0.20, 0.13, m("wood", "#c89a5e", 0.8), "Torso", rot=X90, seg=18)
    for k in range(5):
        x = -0.44 + 0.22 * k
        b.sphere((x, -0.70, 3.55 + 0.10 * abs(k - 2)), 0.07, m("gloss", ("#2f8a90", "#e0a83c", "#c84a3a")[k % 3], 0.2), "Torso", seg=10)


def bo(b, skin, rig=None):
    """Bo and his twin: a barrel with the bottom knocked out, on braces, over a striped jumper."""
    for k in range(10):
        b.box((0, 0, 2.10 + 0.20 * k), (2.0, 1.04, 0.202), m("knit", ("#e8dcc0", "#3a6a8a")[k % 2], 0.95), "Torso", bevel=0.03 if 0 < k < 9 else 0.09, seg=2)
    for s, arm, leg in SIDES:
        for k in range(7):
            b.box((1.62 * s, 0, 2.60 + 0.21 * k), (1.03, 1.04, 0.212), m("knit", ("#e8dcc0", "#3a6a8a")[k % 2], 0.95), arm, bevel=0.03 if k < 6 else 0.12, seg=2)
        b.box((1.62 * s, 0, 2.20), (0.92, 0.92, 0.74), skin, arm, bevel=0.1)
        b.box((0.62 * s, 0, 4.05), (0.22, 1.5, 0.08), m("leather", "#5a3420", 0.6), "Torso", bevel=0.02)
        for y in (-1, 1):
            b.box((0.62 * s, y * 0.74, 3.80), (0.22, 0.08, 0.50), m("leather", "#5a3420", 0.6), "Torso", bevel=0.02)
            b.cyl((0.62 * s, y * 0.80, 3.62), 0.075, 0.06, metal(BRASS), "Torso", rot=X90, seg=12)
    n = 20
    for k in range(n):
        a = 2 * PI * k / n
        for z, h, r in ((2.20, 0.48, 0.98), (2.66, 0.48, 1.06), (3.12, 0.48, 1.06), (3.54, 0.42, 0.98)):
            b.box((math.sin(a) * r * 1.06, -math.cos(a) * r * 0.80, z), (0.33, 0.11, h), m("wood", ("#a8703c", "#96622f", "#b87e48")[k % 3], 0.8), "Torso", bevel=0.025, rot=(0, 0, a * 0.94), seg=1)
    t = np.linspace(0, 2 * PI, 50)
    for z, r in ((2.22, 1.06), (2.88, 1.13), (3.50, 1.06)):
        Z.tube(b, np.stack([np.sin(t) * r * 1.06, -np.cos(t) * r * 0.82, np.full(50, z)], -1), 0.062, metal(IRON, 0.5), "Torso", seg=6, flat=1.0)
    legs(b, "#5a5240", "#4a3020", h=0.7)


def tim(b, skin, rig=None):
    """Tim: a quilted vest the colour of cheese, a colander for a helmet, a napkin round his neck."""
    shirt(b, "#f0e6d0", skin, cuff="#c8a040")
    quilt(b, "#dca83c")
    legs(b, "#7a5a3a", "#5a3a28", wraps="#e8d8b0")
    for x, z, r in ((-0.5, 3.4, 0.16), (0.42, 3.55, 0.12), (0.55, 2.7, 0.17), (-0.3, 2.6, 0.12), (0.05, 3.0, 0.14)):
        b.sphere((x, -0.59, z), r, m("cloth", "#a87820", 0.95), "Torso", scale=(1, 0.25, 1), seg=14)
    ti = metal(TIN, 0.42)
    b.sphere((0, 0, 5.02), 0.80, ti, "Head", scale=(1, 1, 0.74), cut_below=0.0, seg=34)
    Z.tube(b, [(math.cos(q) * 0.82, math.sin(q) * 0.82, 5.02) for q in np.linspace(0, 2 * PI, 36)], 0.055, ti, "Head", seg=7)
    for j in range(4):
        for k in range(14 - 3 * j):
            a, e = 2 * PI * k / (14 - 3 * j) + j * 0.2, 0.22 + 0.32 * j
            b.sphere((math.cos(a) * 0.80 * math.cos(e), math.sin(a) * 0.80 * math.cos(e), 5.02 + 0.60 * math.sin(e)), 0.042, m("plain", "#22242a", 0.9), "Head", seg=6)
    for s in (1, -1):
        Z.tube(b, [(0.80 * s, -0.16, 5.04), (1.06 * s, -0.12, 5.08), (1.06 * s, 0.12, 5.08), (0.80 * s, 0.16, 5.04)], 0.045, ti, "Head", seg=6)
        Z.tube(b, [(0.72 * s, -0.10, 4.98), (0.66 * s, -0.28, 4.40), (0.0, -0.46, 4.04)], 0.035, m("leather", "#5a3420", 0.6), "Head", seg=6)
    C.scarf(b, "#f4ece0", "#c84a3a", tail=0.6)


def zap(b, skin, rig=None):
    """The boy with the lightning: a night-blue coat, forks for epaulettes, copper wire round everything, a jagged yellow bolt on his chest."""
    nb = "#2f3f7a"
    shirt(b, nb, skin, cuff="#d8c040")
    legs(b, "#2a3050", "#3a2a24", wraps="#8a9ac8")
    ye, cu = m("cloth", "#f4d040", 0.6), metal(COPPER, 0.3)
    for y in (-1, 1):
        pts = [(0.30, 3.90), (-0.22, 3.18), (0.06, 3.18), (-0.30, 2.40), (0.36, 3.30), (0.08, 3.30), (0.52, 3.90)]
        for a_, b_ in zip(pts[:3], pts[1:4]):
            Z.tube(b, [(a_[0], y * 0.56, a_[1]), (b_[0], y * 0.57, b_[1])], lambda t: 0.15 - 0.06 * t, ye, "Torso", seg=6, flat=0.35)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        lid(b, (x, -0.0, 3.0), 0.01, TIN, arm, dent=False) if False else None
        b.sphere((x, 0, 3.92), 0.64, metal(IRON, 0.4), arm, scale=(1, 1, 0.45), seg=24, cut_below=-0.05)
        for k in range(5):
            fork(b, (x + 0.10 * s, -0.44 + 0.22 * k, 4.28), 1.0, metal("#c8ccd4", 0.25), arm, h=0.62)
        Z.tube(b, [(x + math.cos(q) * 0.60, math.sin(q) * 0.60, 2.55 + 0.055 * q) for q in np.linspace(0, 2 * PI * 3, 60)], 0.034, cu, arm, seg=5)
    b.box((0, 0, 2.18), (2.10, 1.14, 0.22), m("leather", "#6a4326", 0.6), "Torso", bevel=0.05)
    Z.tube(b, [(math.sin(q) * 1.10, -math.cos(q) * 0.62, 2.28 + 0.02 * q) for q in np.linspace(0, 2 * PI * 3, 70)], 0.03, cu, "Torso", seg=5)
    F.mantle(b, "#24305e", drop=0.5, hem="#d8b040")


def wyn(b, skin, rig=None):
    """The girl with the dragon: plum tunic, a skirt of overlapping spoon backs, an oven mitt for a claw, a quilted collar."""
    pl = "#7a2f4a"
    shirt(b, pl, skin, cuff="#e0a040")
    legs(b, "#3a2430", "#6a3024", wraps="#c8504a")
    cp = [metal(COPPER, 0.3), metal("#d8903c", 0.3), metal("#a8502c", 0.35)]
    F.scales(b, cp, "Torso", 0, 1.02, 0.55, 2.30, 3.40, step=0.27)
    for s, arm, leg in SIDES:
        F.scales(b, cp, leg, 0.5 * s, 0.57, 0.60, 1.45, 2.10, step=0.27)
        for j in range(3):
            b.sphere((1.5 * s + 0.08 * s, 0, 3.92 - 0.22 * j), 0.66 + 0.03 * j, cp[j], arm, scale=(1, 1, 0.42), seg=24, cut_below=-0.10)
        for k in range(3):
            Z.tube(b, [(1.62 * s, 0.30 - 0.3 * k, 4.12), (1.84 * s, 0.30 - 0.3 * k, 4.42), (2.02 * s, 0.32 - 0.3 * k, 4.52)], lambda t: 0.10 * (1 - 0.9 * t), m("gloss", "#f0dcb0", 0.3), arm, seg=8)
    b.box((-1.5, 0, 2.30), (1.14, 1.15, 0.80), m("cloth", "#e0a040", 0.95), "RightArm", bevel=0.2, seg=5)
    b.box((0, 0, 2.18), (2.12, 1.16, 0.24), m("leather", "#4a2620", 0.6), "Torso", bevel=0.05)
    F.mantle(b, "#d8903c", drop=0.45)


def otto(b, skin, rig=None):
    """Otto, twelve since sixty years: a boy of long ago, short trousers on braces, a flat cap, a wooden sword and a breastplate made of a cake tin."""
    shirt(b, "#e8dcc4", skin, cuff="#d0c0a0", short=False)
    br = m("leather", "#5a3420", 0.6)
    for s, arm, leg in SIDES:
        b.box((0.5 * s, 0, 1.62), (1.03, 1.05, 0.96), m("canvas", "#5a6248", 0.95), leg, bevel=0.10, seg=4)
        b.box((0.5 * s, 0, 1.18), (1.08, 1.10, 0.14), m("canvas", "#4a5238", 0.95), leg, bevel=0.04)
        b.box((0.5 * s, 0, 0.92), (0.88, 0.90, 0.50), skin, leg, bevel=0.10)
        b.box((0.5 * s, 0, 0.56), (0.93, 0.95, 0.56), m("knit", "#c8b890", 0.95), leg, bevel=0.10)
        b.box((0.5 * s, 0, 0.80), (0.98, 1.0, 0.12), m("knit", "#a83a30", 0.95), leg, bevel=0.03)
        b.box((0.5 * s, -0.18, 0.24), (0.98, 1.20, 0.36), br, leg, bevel=0.15, seg=4)
        for y in (-1, 1):
            b.box((0.55 * s, y * 0.57, 3.1), (0.16, 0.06, 1.8), br, "Torso", bevel=0.02, seg=1)
        b.sphere((1.5 * s, 0, 3.90), 0.62, metal(TIN, 0.4), arm, scale=(1, 1, 0.5), seg=24, cut_below=-0.05)
        b.box((1.5 * s, 0, 2.62), (1.08, 1.09, 0.42), br, arm, bevel=0.05)
    lid(b, (0, -0.68, 3.02), 0.60, "#b8a078", knob="#a83a30")
    b.box((0, 0, 2.18), (2.10, 1.14, 0.20), br, "Torso", bevel=0.05)
    ca = m("cloth", "#8a6a42", 0.95)
    b.sphere((0, 0.10, 5.10), 0.86, ca, "Head", scale=(1.04, 1.04, 0.44), seg=30, cut_below=-0.10)
    b.sphere((0, -0.62, 4.98), 0.46, ca, "Head", scale=(1.15, 0.9, 0.16), seg=20)
    b.sphere((0, 0.10, 5.48), 0.08, ca, "Head", seg=8)
    C.hands(b, skin)


def post(b, skin, rig=None):
    """The postman: a red coat with brass buttons and white piping, a stiff cap, a bag bursting with letters."""
    re = "#b8382e"
    shirt(b, re, skin, cuff="#22304e")
    wh, br = m("cloth", "#f2ead8", 0.9), metal(BRASS)
    for s in (1, -1):
        for k in range(4):
            b.sphere((0.34 * s, -0.56, 2.62 + 0.36 * k), 0.075, br, "Torso", scale=(1, 0.5, 1), seg=12)
        b.box((0.58 * s, -0.545, 3.1), (0.045, 0.03, 1.7), wh, "Torso", bevel=0.01, seg=1)
        b.box((1.5 * s, 0, 4.0), (1.0, 0.9, 0.12), m("cloth", "#22304e", 0.8), "LeftArm" if s > 0 else "RightArm", bevel=0.05)
    legs(b, "#22304e", "#241a18", kind="cloth", h=1.0)
    b.box((0, 0, 2.18), (2.10, 1.14, 0.22), m("leather", "#3a2418", 0.6), "Torso", bevel=0.05)
    b.box((0, -0.60, 2.18), (0.30, 0.06, 0.26), br, "Torso", bevel=0.03)
    strap(b, (1.0, 2.35), (-0.72, 4.02), "#6a4326", w=0.15, buckle=False)
    b.box((1.20, 0.05, 2.02), (0.46, 1.10, 0.92), m("leather", "#8a5a34", 0.6), "Torso", bevel=0.10)
    b.box((1.45, 0.05, 2.16), (0.08, 1.04, 0.66), m("leather", "#6a4326", 0.6), "Torso", bevel=0.04)
    for k in range(6):
        b.box((1.16 + 0.03 * (k % 2), -0.36 + 0.16 * k, 2.56 + 0.05 * (k % 3)), (0.04, 0.26, 0.44), wh, "Torso", bevel=0.01, rot=(0.25 * (-1) ** k, 0.1, 0.4 * (k % 2)), seg=1)
        b.sphere((1.19 + 0.03 * (k % 2), -0.36 + 0.16 * k, 2.62), 0.035, m("gloss", "#c82a2a", 0.3), "Torso", seg=6)
    nb = m("cloth", "#22304e", 0.8)
    b.cyl((0, 0, 5.16), 0.72, 0.30, nb, "Head", seg=36)
    b.cyl((0, 0.02, 5.40), 0.90, 0.20, m("cloth", re, 0.85), "Head", radius2=0.84, seg=36)
    b.cyl((0, 0, 5.08), 0.735, 0.08, wh, "Head", seg=36)
    b.sphere((0, -0.62, 5.02), 0.44, m("gloss", "#16161c", 0.2), "Head", scale=(1.25, 0.9, 0.12), seg=20)
    b.box((0, -0.73, 5.22), (0.30, 0.05, 0.20), br, "Head", bevel=0.03)


def folka(b, skin, rig=None):
    """A villager (man): linen shirt, waistcoat, rolled sleeves, a sash."""
    shirt(b, "#e8d8b8", skin, "canvas", short=True, cuff="#d0b88c")
    mt = m("leather", "#7a4a2c", 0.7)
    for s in (1, -1):
        b.box((0.66 * s, 0, 3.02), (0.74, 1.14, 1.86), mt, "Torso", bevel=0.09)
        for k in range(3):
            b.sphere((0.36 * s, -0.60, 2.55 + 0.36 * k), 0.055, metal(BRASS), "Torso", seg=8)
    b.box((0, 0, 2.18), (2.10, 1.16, 0.28), m("cloth", "#a83a30", 0.85), "Torso", bevel=0.06)
    Z.tube(b, [(0.7, -0.62, 2.2), (0.86, -0.74, 1.8), (0.84, -0.72, 1.4)], 0.12, m("cloth", "#a83a30", 0.85), "Torso", seg=7, flat=0.35)
    legs(b, "#5a4a3a", "#4a3020", h=0.8)


def folkb(b, skin, rig=None):
    """A villager (woman): laced bodice, wide skirt with a striped hem, a shawl."""
    bl, cr = "#3f6a8a", "#f0e4cc"
    b.box((0, 0, 3.0), (2.0, 1.04, 2.0), m("cloth", cr, 0.9), "Torso", bevel=0.10, seg=4)
    b.box((0, 0, 2.82), (2.05, 1.10, 1.30), m("cloth", "#6a3a4a", 0.85), "Torso", bevel=0.08)
    for k in range(5):
        for q in (1, -1):
            Z.tube(b, [(-0.18 * q, -0.57, 2.36 + 0.24 * k), (0.18 * q, -0.57, 2.52 + 0.24 * k)], 0.024, m("cloth", cr, 0.9), "Torso", seg=5)
    F.skirt(b, bl, 2.16, 0.50, x=0.56, y=0.58, flare=0.38)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.30), (1.10, 1.11, 1.40), m("cloth", cr, 0.9), arm, bevel=0.22, seg=5)
        b.box((1.5 * s, 0, 2.62), (0.98, 0.99, 0.16), m("cloth", "#6a3a4a", 0.85), arm, bevel=0.05)
        b.box((1.5 * s, 0, 2.25), (0.88, 0.88, 0.74), skin, arm, bevel=0.1)
        b.box((0.5 * s, -0.08, 0.30), (0.88, 1.10, 0.60), m("leather", "#5a3a2c", 0.5), leg, bevel=0.14)
    F.mantle(b, "#c8904a", drop=0.45)


def kid(b, skin, rig=None):
    """One of the forty: a padded jacket, a plank for a breastplate, a pan lid on one arm, knee pads made of cups, a bucket-strap belt."""
    shirt(b, "#b8763c", skin, cuff="#6a4a30")
    for k in range(4):
        b.box((-0.51 + 0.34 * k, -0.62, 3.06), (0.32, 0.12, 1.30 - 0.14 * (k % 2)), m("wood", ("#a8783f", "#96682f")[k % 2], 0.8), "Torso", bevel=0.03, seg=1)
    for z in (2.72, 3.40):
        b.box((0, 0, z), (2.10, 1.40, 0.13), m("leather", "#5a3420", 0.6), "Torso", bevel=0.03)
    strap(b, (0.62, 3.6), (0.70, 4.02), "#5a3420", buckle=False)
    strap(b, (-0.62, 3.6), (-0.70, 4.02), "#5a3420", buckle=False)
    b.sphere((1.56, 0, 3.92), 0.64, metal(TIN, 0.42), "LeftArm", scale=(1, 1, 0.5), seg=20, cut_below=-0.04)
    b.sphere((-1.56, 0, 3.92), 0.64, metal(COPPER, 0.42), "RightArm", scale=(1, 1, 0.5), seg=20, cut_below=-0.04)
    legs(b, "#5a5a4a", "#4a3020", wraps="#d8c49a")
    for s, _, leg in SIDES:
        b.sphere((0.5 * s, -0.50, 1.26), 0.30, metal(TIN, 0.42), leg, scale=(1, 0.5, 1), seg=14)
    b.box((0, 0, 2.18), (2.10, 1.14, 0.22), m("leather", "#6a4326", 0.6), "Torso", bevel=0.05)
    C.hands(b, skin)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "milo": (milo, "anime_sandstorm", "#2c2024", None, "#eeb48c"), "rico": (rico, "anime_corona", "#e8a828", "#ffe08a", "#eebc8c"), "grandma": (grandma, "anime_granny", "#e8e4ec", None, "#f0c4a4"),
    "mom": (mom, "anime_sidebraid", "#3a2620", None, "#e8b08a"), "nia": (nia, "anime_puffbuns", "#241a1c", None, "#9a6242"), "bo": (bo, "anime_crop", "#a84a24", None, "#f2c09c"), "tim": (tim, "anime_bob", "#7a5a34", None, "#f0c4a0"),
    "zap": (zap, "anime_bolt", "#f0d050", "#fff4b0", "#e8b088"), "wyn": (wyn, "anime_twintails", "#b8342c", "#f08a3a", "#f2c8a4"), "otto": (otto, "anime_bob", "#8a5a30", None, "#eebc94"), "post": (post, "anime_crop", "#6a4a34", None, "#e4a880"),
    "folka": (folka, "anime_storm", "#5a3a2a", None, "#dca47c"), "folkb": (folkb, "anime_hime", "#8a4a2a", None, "#eab894"), "kid": (kid, "anime_comet", "#5a3a26", None, "#e8b08a"), "crowd": (kid, "anime_bob", "#4a3428", None, "#e4b08a"),
}


def main(names):
    import build_sword_cast  # noqa: F401  (anime_sidebraid)
    for w in names or CAST:
        L.reset()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c8322c", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        C.finish(b, rig, "Outfit")
        lite = {"crowd": 0.11, "bo": 0.7}.get(w)
        if lite:
            for ob in [o for o in bpy.data.objects if o.type == "MESH" and (w == "crowd" or o.name == "Outfit")]:
                md = ob.modifiers.new("Lite", "DECIMATE")
                md.ratio = lite
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.modifier_move_to_index(modifier="Lite", index=0)
                bpy.ops.object.modifier_apply(modifier="Lite")
        L.export_glb(os.path.join(OUT, f"ar_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
