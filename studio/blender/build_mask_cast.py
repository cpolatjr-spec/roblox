"""The cast of "In This Town, You Pick a MASK at 12": a mountain ninja village. The masks themselves are built in the
page (films/mask-village/masks.js), so every head here is bare.

Run: .venv/bin/python blender/build_mask_cast.py [names]  -> assets/mk_<hero|mika|frog|oni|dragon|master|folka|folkb>.glb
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
import neon as N  # noqa: E402
import samurai as Z  # noqa: E402
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


# ---------- ninja clothing blocks ----------
def wrapped(b, main, trim, inner="#1d1b24", sleeve=0.9):
    """Ninja jacket: a tight wrap over a dark undershirt, thick quilted collar, short cap sleeves, stitched seams."""
    mt, tr, un = m("cloth", main, 0.88), m("cloth", trim, 0.8), m("knit", inner, 0.9)
    b.box((0, 0, 3.0), (2.03, 1.05, 2.0), mt, "Torso", bevel=0.09, seg=4)
    b.box((0, -0.53, 3.74), (0.62, 0.05, 0.50), un, "Torso", bevel=0.01)
    for s, y in ((-1, 0.0), (1, -0.04)):                                            # crossing collar, quilted in short pads
        for k in range(7):
            v = k / 6
            b.box(((0.62 - 1.02 * v) * s, -0.565 + y, 3.98 - 1.46 * v), (0.27, 0.10, 0.27), tr, "Torso", bevel=0.045, rot=(0, 0.60 * s, 0))
        C.stitches(b, (0.80 * s, -0.60 + y, 3.90), (-0.22 * s, -0.60 + y, 2.44), m("cloth", shade(trim, 0.6), 0.8), "Torso", 14, 0.014)
    for i in range(13):
        a = PI + (i - 6) * 0.30
        b.sphere((math.sin(a) * 0.78, -math.cos(a) * 0.52, 4.02), 0.14, tr, "Torso", scale=(1.1, 1.0, 0.9), seg=10)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        z0 = 4.0 - sleeve
        b.box((x, 0, (4.0 + z0) / 2), (1.07, 1.07, sleeve), mt, arm, bevel=0.12, seg=4)
        b.box((x, 0, z0 + 0.04), (1.13, 1.13, 0.13), tr, arm, bevel=0.05)
        b.box((x, 0, (z0 + 2.2) / 2), (0.98, 0.98, z0 - 2.2), un, arm, bevel=0.08)
        net(b, x, z0, arm)


def net(b, x, z1, arm, z0=2.98):
    """Net shirt showing on the upper arm."""
    st = m("metal", "#8d93a6", 0.4, 1.0)
    for k in range(int((z1 - z0) / 0.14)):
        z = z1 - 0.10 - 0.14 * k
        for i in range(6):
            u = -0.42 + 0.168 * i
            for q in (1, -1):
                b.box((x + u, -0.50, z), (0.022, 0.02, 0.20), st, arm, bevel=0, seg=1, rot=(0, 0.88 * q, 0))
                b.box((x + (0.50 if x > 0 else -0.50), u, z), (0.02, 0.022, 0.20), st, arm, bevel=0, seg=1, rot=(0.88 * q, 0, 0))


def bandages(b, col, bone_i, x, z0, z1, w=1.02):
    """Cloth strips wound around a forearm or a shin, each a little crooked."""
    rnd = random.Random(int(abs(x) * 10 + z0 * 7))
    n = int((z1 - z0) / 0.125)
    for k in range(n):
        b.box((x, 0, z0 + (k + 0.5) * (z1 - z0) / n), (w + 0.03 * (k % 2), w + 0.03 * (k % 2), 0.135), m("cloth", col if k % 3 else shade(col, 0.86), 0.9), bone_i, bevel=0.03, rot=(rnd.uniform(-0.07, 0.07), rnd.uniform(-0.07, 0.07), 0))


def trousers(b, main, wrap, shoe="#23202a", tie="#c8a050", puff=0.12):
    """Baggy ninja trousers tucked into wound leggings, split-toe boots with a tie."""
    mt, sh, ti = m("cloth", main, 0.9), m("cloth", shoe, 0.85), m("cloth", tie, 0.8)
    for s, _, leg in SIDES:
        x = 0.51 * s

        def fn(u, v, s=s):
            a = 2 * PI * u
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
            k = 0.52 + puff * math.sin(PI * min(1, v * 1.02)) ** 0.7 + 0.03 * math.sin(a * 7 + v * 5) * v
            return (0.51 * s + math.sin(a) * q * k, -math.cos(a) * q * k, 2.12 - 1.10 * v - 0.05 * math.sin(a * 3))
        F.sheet(b, fn, 56, 14, mt, leg, th=0.05)
        bandages(b, wrap, leg, x, 0.42, 1.12, 0.98)
        b.box((x, -0.06, 0.24), (0.98, 1.14, 0.40), sh, leg, bevel=0.11, seg=4)
        b.box((x, -0.06, 0.05), (1.02, 1.20, 0.10), m("leather", "#14121a", 0.7), leg, bevel=0.04)
        for q, w, xx in ((1, 0.58, -0.17), (-1, 0.34, 0.29)):
            b.sphere((x + xx * s, -0.52, 0.22), 0.5 * w, sh, leg, scale=(1, 0.9, 0.62), seg=14)
        for z in (0.46, 1.10):
            b.box((x, 0, z), (1.05, 1.05, 0.09), ti, leg, bevel=0.03)
        for q in (1, -1):
            b.sphere((x + 0.13 * q, -0.56, 1.10), 0.10, ti, leg, scale=(1.3, 0.5, 0.7), rot=(0, 0.3 * q, 0), seg=10)


def star4(b, p, r, mt, bone="Torso", rot=0.4):
    """Throwing star with a hole."""
    for k in range(4):
        a = rot + k * PI / 2
        b.cyl((p[0] + math.sin(a) * r * 0.55, p[1], p[2] + math.cos(a) * r * 0.55), r * 0.30, r * 0.95, mt, bone, rot=(0, a, 0), seg=4, radius2=0.004)
    b.cyl(p, r * 0.34, 0.06, mt, bone, rot=(PI / 2, 0, 0), seg=16)
    b.cyl((p[0], p[1] - 0.01, p[2]), r * 0.14, 0.07, m("cloth", "#0c0a10", 0.9), bone, rot=(PI / 2, 0, 0), seg=12)


def kunai(b, p, mt, wrap, bone, ln=0.5, rot=(0, 0, 0)):
    b.cyl(p, 0.09, ln, mt, bone, radius2=0.004, seg=4, rot=rot)
    b.box((p[0], p[1], p[2] - ln * 0.72), (0.07, 0.07, ln * 0.5), wrap, bone, bevel=0.02, rot=rot)


def sash(b, main, z=2.24, h=0.40, tails=0.0, side=1):
    """Wound sash with a knot at the hip and two long tails."""
    Z.obi(b, main, z=z, h=h)
    mt = m("cloth", main, 0.8)
    b.sphere((0.62 * side, -0.68, z), 0.20, mt, "Torso", scale=(1, 0.7, 1), seg=14)
    for k in range(2):
        def fn(u, v, k=k):
            w = 0.15 + 0.05 * v
            return (0.62 * side + (0.10 + 0.22 * k) * side * v + (u * 2 - 1) * w, -0.74 - 0.10 * math.sin(v * 3 + k), z - 0.10 - (0.85 + tails - 0.25 * k) * v + 0.03 * math.sin(u * 6))
        F.sheet(b, fn, 6, 14, mt, "LeftLeg" if side > 0 else "RightLeg", th=0.05)


# ---------- the cast ----------
def hero(b, skin, rig=None):
    """The apprentice: charcoal wrap with saffron quilting, one bare shoulder pad, wooden practice sword on the back, long saffron sash."""
    wrapped(b, "#34323f", "#e9a21c")
    trousers(b, "#2a2833", "#d9cdb2", tie="#e9a21c")
    sash(b, "#e9a21c", tails=0.55)
    for s, arm, _ in SIDES:
        bandages(b, "#d9cdb2", arm, 1.5 * s, 2.32, 3.0)
    wd, br, le = m("wood", "#b98a50", 0.6), m("metal", "#d9a441", 0.3, 1.0), m("leather", "#5a3a24", 0.6)
    for k in range(3):                                                             # one layered wooden shoulder pad: he is still a pupil
        b.box((1.62, 0, 4.02 - 0.20 * k), (1.10 + 0.06 * k, 1.16 + 0.04 * k, 0.17), wd, "LeftArm", bevel=0.05, rot=(0, 0.16, 0))
        for q in (1, -1):
            b.sphere((1.62 + 0.36 * q, -0.60 - 0.02 * k, 4.00 - 0.20 * k), 0.045, br, "LeftArm", seg=8)
    b.box((0, -0.02, 3.2), (0.20, 1.17, 2.45), le, "Torso", bevel=0.03, rot=(0, 0.72, 0))   # strap
    for k in range(4):
        b.box((-0.62 + 0.42 * k, -0.62, 2.62 + 0.46 * k), (0.24, 0.10, 0.16), le, "Torso", bevel=0.03, rot=(0, 0.72, 0))
    star4(b, (-0.52, -0.66, 3.42), 0.20, m("metal", "#aab2c4", 0.3, 1.0))
    r = (0, 0.62, 0)
    b.box((0.05, 0.68, 3.45), (0.17, 0.10, 3.3), wd, "Torso", bevel=0.05, rot=r)          # practice sword
    b.box((0.84, 0.68, 4.55), (0.55, 0.16, 0.12), le, "Torso", bevel=0.04, rot=r)
    for k in range(6):
        b.box((0.95 + 0.075 * k, 0.68, 4.70 + 0.105 * k), (0.20, 0.14, 0.09), m("cloth", "#d9cdb2" if k % 2 else "#e9a21c", 0.9), "Torso", bevel=0.03, rot=r)
    C.hands(b, skin)


def fur_ruff(b, col, tip, n=26, r=0.92, z=3.98, ln=0.62):
    h = H.Hair(5)
    for ring in range(2):
        for i in range(n):
            a = 2 * PI * (i + 0.5 * ring) / n
            q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
            p = np.array([math.sin(a) * q * r * 0.72, math.cos(a) * q * r * 0.50, z + 0.10 - 0.12 * ring - 4.62])
            e = np.array([math.sin(a) * q * (r + ln * 0.55), math.cos(a) * q * (r * 0.62 + ln * 0.50), z - 0.30 - 0.16 * ring - 4.62])
            h.lock([p, (p + e) / 2 + [0, 0, 0.16], e], 0.30, seg=8, n=8, root=0.8, full=0.4, grooves=2)
    v, f, c = h.mesh()
    b.fur = getattr(b, "fur", []) + [("Torso", (v + np.array([0, 0, 4.62]), f, c), col)]


def mika(b, skin, rig=None):
    """The fox: vermilion wrap with cream fur, a big fox tail, claw gauntlets, bells on the sash."""
    wrapped(b, "#b8301c", "#f0e2c4", inner="#2a1418")
    trousers(b, "#7a1c14", "#f0e2c4", shoe="#2a1418", tie="#f2b134")
    sash(b, "#f0e2c4", h=0.44, tails=0.25, side=-1)
    fur_ruff(b, "#efe2ca", None)
    F.skirt(b, "#b8301c", 2.12, 1.42, x=0.58, y=0.58, flare=0.22, hem="#f2b134")
    go, st = m("metal", "#f2b134", 0.28, 1.0), m("metal", "#d8dce6", 0.25, 1.0)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 2.66), (1.09, 1.09, 0.62), m("leather", "#3a1a18", 0.6), arm, bevel=0.07)
        for z in (2.38, 2.66, 2.94):
            b.box((x, 0, z), (1.13, 1.13, 0.06), go, arm, bevel=0.02)
        for k in range(3):
            b.cyl((x - 0.28 + 0.28 * k, -0.52, 1.86), 0.055, 0.62, st, arm, radius2=0.004, seg=6, rot=(0.35 + PI, 0, 0))
    for k in (0, 1):
        b.sphere((-0.30 + 0.34 * k, -0.70, 2.02), 0.12, go, "Torso", seg=16)
        b.box((-0.30 + 0.34 * k, -0.80, 1.98), (0.15, 0.03, 0.03), m("cloth", "#2a1418", 0.9), "Torso", bevel=0)
    # the tail
    h = H.Hair(9)
    for layer, (cnt, k0, k1, w) in enumerate(((14, 0.0, 0.72, 0.46), (12, 0.30, 0.90, 0.50), (9, 0.60, 1.0, 0.44))):
        for i in range(cnt):
            a = 2 * PI * (i + 0.4 * layer) / cnt
            t = np.linspace(k0, k1, 14)
            cy, cz = 0.42 + 1.75 * np.sin(t * 1.35), 1.95 - 0.55 * np.sin(t * PI) + 1.35 * t ** 2
            rr = 0.10 + 0.40 * np.sin(np.clip((t - k0) / (k1 - k0), 0, 1) * PI) ** 0.8 * (0.7 + 0.5 * k0)
            h.lock(np.stack([np.cos(a) * rr, cy, cz + np.sin(a) * rr - 4.62], -1), w, seg=8, n=14, root=0.4, full=0.45, grooves=3)
    v, f, c = h.mesh()
    tip = v[:, 1] > 1.80
    ft = tip[np.asarray(f)].all(1)
    keep = np.asarray(f)
    b.fur += [("Torso", (v + np.array([0, 0, 4.62]), keep[~ft], c), "#c23a1e"), ("Torso", (v + np.array([0, 0, 4.62]), keep[ft], c), "#f2e8d4")]
    C.hands(b, skin)


def frog(b, skin, rig=None):
    """The frog: moss jacket with round bumps, webbed gloves, a big scroll across the back."""
    wrapped(b, "#3f7a34", "#d7e28a", inner="#1c2a1a", sleeve=1.1)
    trousers(b, "#2c4f2a", "#c9c08a", shoe="#1e2c1a", tie="#e08a2a", puff=0.20)
    sash(b, "#e08a2a", tails=0.1)
    rnd = random.Random(6)
    for s, arm, _ in SIDES:
        for k in range(12):
            b.sphere((1.5 * s + rnd.uniform(-0.42, 0.42), rnd.choice((-0.52, 0.52)), rnd.uniform(3.1, 3.9)), rnd.uniform(0.07, 0.13), m("gloss", "#7ab648", 0.3), arm, scale=(1, 0.5, 1), seg=10)
        b.box((1.5 * s, 0, 2.62), (1.08, 1.08, 0.66), m("leather", "#5c8a34", 0.5), arm, bevel=0.1)
        for k in range(4):
            b.sphere((1.5 * s - 0.36 + 0.24 * k, -0.40, 1.98), 0.15, m("gloss", "#a4d65a", 0.3), arm, scale=(1, 1.1, 0.7), seg=12)
    pa, wd = m("canvas", "#e6d6a8", 0.9), m("wood", "#8a4a24", 0.6)
    b.cyl((0, 0.92, 3.1), 0.40, 2.5, pa, "Torso", rot=(0, PI / 2 - 0.35, 0), seg=28)
    for q in (1, -1):
        b.cyl((1.32 * q * math.cos(0.35), 0.92, 3.1 + 1.32 * q * math.sin(0.35)), 0.46, 0.16, wd, "Torso", rot=(0, PI / 2 - 0.35, 0), seg=28)
        b.cyl((1.48 * q * math.cos(0.35), 0.92, 3.1 + 1.48 * q * math.sin(0.35)), 0.16, 0.24, m("metal", "#d9a441", 0.3, 1.0), "Torso", rot=(0, PI / 2 - 0.35, 0), seg=16)
    b.cyl((0, 0.92, 3.1), 0.43, 0.30, m("cloth", "#c8402a", 0.8), "Torso", rot=(0, PI / 2 - 0.35, 0), seg=28)
    C.hands(b, skin)


def oni(b, skin, rig=None):
    """The oni: a mountain of a man painted blue, bare arms with war paint, thick temple rope, prayer beads, iron and tiger-striped cloth."""
    pa, dk, st = m("skin", "#3f6fb8", 0.55), m("cloth", "#1c2348", 0.88), m("metal", "#6f7890", 0.4, 1.0)
    b.box((0, 0, 3.0), (2.10, 1.12, 2.0), pa, "Torso", bevel=0.14, seg=5)
    for s in (1, -1):                                                              # chest and belly
        b.sphere((0.50 * s, -0.40, 3.46), 0.52, pa, "Torso", scale=(1, 0.48, 0.66), seg=24)
        for k in range(2):
            b.sphere((0.24 * s, -0.50, 2.94 - 0.30 * k), 0.20, pa, "Torso", scale=(1.1, 0.5, 0.75), seg=14)
    wh = m("cloth", "#dfe8f6", 0.8)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.1), (1.12, 1.12, 1.86), pa, arm, bevel=0.17, seg=5)
        b.sphere((x + 0.04 * s, 0, 3.72), 0.64, pa, arm, scale=(1, 1, 0.80), seg=26)
        b.sphere((x, -0.20, 3.06), 0.50, pa, arm, scale=(0.95, 1.0, 0.80), seg=22)
        for k in range(4):                                                         # white paint: rising strokes
            Z.tube(b, [(x - 0.46 * s, -0.60, 2.98 + 0.20 * k), (x - 0.05 * s, -0.71, 3.10 + 0.20 * k), (x + 0.42 * s, -0.60, 3.32 + 0.20 * k)], lambda u: 0.055 * math.sin(PI * min(1, u + 0.05)) + 0.008, wh, arm, seg=6, flat=0.4)
        b.box((x, 0, 2.50), (1.20, 1.20, 0.60), m("leather", "#2a2230", 0.6), arm, bevel=0.08)
        for z in (2.26, 2.74):
            b.box((x, 0, z), (1.27, 1.27, 0.12), st, arm, bevel=0.04)
        for k in range(4):
            for yaw in (0, PI / 2 * s):
                u = -0.42 + 0.28 * k
                b.cyl((x + math.cos(yaw) * u + math.sin(yaw) * 0.68, math.sin(yaw) * u - math.cos(yaw) * 0.68, 2.50), 0.10, 0.24, st, arm, radius2=0.01, seg=8, rot=(PI / 2, 0, yaw))
        b.box((x, 0, 2.10), (1.06, 1.06, 0.36), pa, arm, bevel=0.12)
    be = m("gloss", "#5a1e14", 0.25)
    for i in range(22):                                                            # beads
        a = PI + (i - 10.5) * 0.285
        dn = max(0, math.cos(a)) ** 2
        b.sphere((math.sin(a) * 0.92, -math.cos(a) * (0.62 + 0.10 * dn), 4.02 - 0.78 * dn), 0.17, be if i % 5 else m("metal", "#d9a441", 0.3, 1.0), "Torso", seg=14)
    F.skirt(b, "#d08a24", 2.10, 1.10, x=0.62, y=0.64, flare=0.20)
    rnd = random.Random(3)
    for s, _, leg in SIDES:                                                        # tiger stripes
        for k in range(9):
            u, z = rnd.uniform(-0.45, 0.45), rnd.uniform(1.25, 1.95)
            for yv in (-1, 1):
                Z.tube(b, [(0.52 * s + u - 0.16, yv * 0.735, z + 0.05), (0.52 * s + u, yv * 0.765, z - 0.02), (0.52 * s + u + 0.17, yv * 0.745, z + 0.06)], lambda t: 0.05 * math.sin(PI * min(1, t + 0.04)) + 0.006, m("cloth", "#1a1210", 0.9), leg, seg=6, flat=0.5)
        b.box((0.52 * s, 0, 1.0), (1.04, 1.04, 0.95), dk, leg, bevel=0.10)
        bandages(b, "#8a8478", leg, 0.52 * s, 0.38, 0.98, 1.10)
        b.box((0.52 * s, -0.06, 0.20), (1.16, 1.30, 0.40), pa, leg, bevel=0.13, seg=4)
        for k in range(3):
            b.sphere((0.52 * s - 0.34 + 0.34 * k, -0.70, 0.16), 0.20, pa, leg, seg=12)
    ro = m("canvas", "#d8bc80", 0.95)
    for ph in (0, PI):                                                             # twisted temple rope with paper strips
        t = np.linspace(0, 2 * PI, 150)
        q = (np.abs(np.cos(t)) ** 5 + np.abs(np.sin(t)) ** 5) ** (-1 / 5)
        g = t * 11 + ph
        Z.tube(b, np.stack([np.sin(t) * q * (1.16 + 0.12 * np.cos(g)), -np.cos(t) * q * (0.70 + 0.12 * np.cos(g)), 2.16 + 0.12 * np.sin(g)], -1), 0.13, ro, "Torso", seg=8)
    for x in (-0.62, 0.0, 0.62):
        for k in range(3):
            b.box((x + 0.07 * (-1) ** k, -0.98, 1.92 - 0.20 * k), (0.24, 0.03, 0.24), wh, "Torso", bevel=0.005, rot=(0.1, 0.5 * (-1) ** k, 0))
    b.fur = []


def dragon(b, skin, rig=None):
    """The dragon: night-black silk under rows of gold scales, spined shoulders, a ragged ember cape."""
    wrapped(b, "#17141f", "#c8922a", inner="#0f0c14", sleeve=1.0)
    trousers(b, "#17141f", "#3a2a20", shoe="#0f0c14", tie="#e8a62c")
    g1, g2, hot = m("metal", "#e8b03c", 0.28, 1.0), m("metal", "#a8701e", 0.35, 1.0), m("glow", "#ff6a14", 0.4, emit=1.5)
    F.scales(b, [g1, g2, g1], "Torso", 0, 1.03, 0.55, 2.42, 3.34, step=0.25)
    for s, arm, leg in SIDES:
        F.scales(b, [g2, g1], arm, 1.5 * s, 0.53, 0.53, 2.40, 2.98, step=0.22)
        F.scales(b, [g1, g2], leg, 0.52 * s, 0.56, 0.56, 1.28, 2.0, step=0.25)
        for k in range(4):                                                         # horned shoulders
            a = -0.55 + 0.37 * k
            p = np.array([1.62 * s, a * 1.0, 4.0])
            Z.tube(b, [p, p + [0.30 * s, a * 0.25, 0.30], p + [0.46 * s, a * 0.6, 0.78 - 0.10 * abs(k - 1.5)]], lambda u: 0.15 * (1 - u) + 0.006, g1, arm, seg=8)
        b.sphere((1.56 * s, 0, 3.86), 0.68, g2, arm, scale=(1, 1, 0.62), seg=26, cut_below=0.0)
        for k in range(3):
            b.cyl((1.5 * s - 0.28 + 0.28 * k, -0.40, 1.90), 0.09, 0.42, g1, arm, radius2=0.005, seg=7, rot=(PI + 0.3, 0, 0))
    b.sphere((0, -0.60, 3.52), 0.20, hot, "Torso", scale=(1, 0.5, 1.2), seg=20)
    for k in range(10):
        a = 2 * PI * k / 10
        b.cyl((math.sin(a) * 0.32, -0.60, 3.52 + math.cos(a) * 0.36), 0.08, 0.22, g1, "Torso", radius2=0.004, seg=5, rot=(0, a, 0))
    Z.obi(b, "#7a1c14", h=0.36)
    N.torn_cape(b, m("cloth", "#1f1a28", 0.9), m("glow", "#ff6a14", 0.4, emit=1.1), seed=8, sway=0.0, band=0.09, bottom=1.9)
    C.hands(b, m("leather", "#17141f", 0.6))


def master(b, skin, rig=None):
    """The Mask Master: layered ink-black robes with a silver hem, a stole of small wooden masks, a rope of keys, a long white beard."""
    Z.kimono(b, "#1b1a22", "#4a4658", inner="#8a8698", sleeve=0.62, sleeve_z=2.42, trim="#6a6680")
    F.skirt(b, "#121118", 2.10, 0.06, x=0.56, y=0.57, flare=0.22, hem="#8d8aa0")
    F.skirt(b, "#23212c", 2.14, 0.62, x=0.60, y=0.61, flare=0.20)
    F.mantle(b, "#15141b", x=1.18, y=0.74, drop=0.55, hem="#8d8aa0")
    Z.obi(b, "#5b1830", h=0.44, knot="#5b1830")
    F.cloak(b, "#121118", "#5b1830", bottom=1.7, z1=0.12)
    wd = [m("wood", c, 0.6) for c in ("#a8784a", "#7a3a2a", "#5c5a4a", "#c8b48a")]
    ink = m("cloth", "#0c0a10", 0.9)
    for s in (1, -1):                                                              # stole of little masks, each with two eye holes
        b.box((0.52 * s, -0.68, 3.02), (0.36, 0.04, 1.66), m("cloth", "#5b1830", 0.85), "Torso", bevel=0.01)
        for k in range(5):
            p = (0.52 * s, -0.73, 3.70 - 0.33 * k)
            b.sphere(p, 0.15, wd[(k + (s > 0) * 2) % 4], "Torso", scale=(0.92, 0.45, 1.0), seg=16)
            for q in (1, -1):
                b.sphere((p[0] + 0.055 * q, p[1] - 0.055, p[2] + 0.02), 0.03, ink, "Torso", scale=(1.2, 0.6, 0.7), seg=8)
                b.cyl((p[0] + 0.08 * q, p[1], p[2] + 0.15), 0.035, 0.12, wd[(k + 1) % 4], "Torso", radius2=0.004, seg=6)
    h = H.Hair(4)
    for s in (1, -1):
        for i in range(7):
            a = s * (0.08 + 0.12 * i)
            p = np.array([math.sin(a) * 0.72, math.cos(a) * 0.72, -0.36 + 0.03 * i])
            e = np.array([math.sin(a) * 0.22, 0.86, -1.95 + 0.17 * i])
            h.lock([p, (p + e) / 2 + [math.sin(a) * 0.10, 0.14, 0], e], 0.24, seg=8, n=12, root=0.8, full=0.4, grooves=2)
    v, f, c = h.mesh()
    b.fur = [("Head", (v + np.array([0, 0, 4.62]), f, c), "#d9d7de")]
    C.hands(b, skin)


def folka(b, skin, rig=None):
    """Villager: work coat with a geometric hem, rolled sleeves, a rope belt, leggings."""
    wrapped(b, "#4a6a8a", "#e4dcc6", inner="#6a5a4a", sleeve=1.2)
    F.skirt(b, "#4a6a8a", 2.14, 1.34, x=0.58, y=0.58, flare=0.16)
    trousers(b, "#4a4038", "#a89a80", shoe="#3a3028", tie="#8a6a40")
    wh = m("cloth", "#e4dcc6", 0.85)
    for s, _, leg in SIDES:
        for k in range(4):
            for q in (1, -1):
                b.box((0.52 * s - 0.42 + 0.28 * k + 0.07 * q, -0.695, 1.50), (0.03, 0.03, 0.22), wh, leg, bevel=0, seg=1, rot=(0, 0.65 * q, 0))
    for z in (2.18, 2.30):
        b.box((0, 0, z), (2.12, 1.15, 0.10), m("canvas", "#c8a868", 0.95), "Torso", bevel=0.045)
    C.hands(b, skin)


def folkb(b, skin, rig=None):
    """Villager: long wrap dress with an apron, wide sash with a flat bow, shawl."""
    Z.kimono(b, "#7a4a86", "#f0dcc0", sleeve=0.16, sleeve_z=2.80, trim="#f0dcc0")
    Z.sandals(b, strap="#c8683a")
    F.skirt(b, "#4a3050", 2.05, 0.40, flare=0.12)
    F.skirt(b, "#7a4a86", 2.10, 0.66, x=0.575, y=0.585, flare=0.13)
    Z.obi(b, "#d8a44c", h=0.52)
    ap = m("cloth", "#e6dcc8", 0.9)
    for s, _, leg in SIDES:
        b.box((0.40 * s, -0.72, 1.44), (0.78, 0.05, 1.14), ap, leg, bevel=0.02, rot=(-0.05, 0, 0))
        for k in range(3):
            C.star(b, (0.22 * s + 0.28 * k * s, -0.78, 1.02), 0.09, m("cloth", "#c8683a", 0.85), leg)
    F.mantle(b, "#c8683a", x=1.10, y=0.68, drop=0.48, kind="knit")
    for q in (1, -1):
        b.sphere((0.36 * q, 0.74, 2.32), 0.36, m("cloth", "#d8a44c", 0.8), "Torso", scale=(1.2, 0.35, 0.8), rot=(0, 0.35 * q, 0), seg=18)
    C.hands(b, skin)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_wolf", "#2b2536", "#e9a21c", "#eab68e"), "mika": (mika, "anime_twintails", "#6a2418", "#f0d8b0", "#eab68e"),
    "frog": (frog, "anime_topknot", "#24301c", "#7ab648", "#d8a070"), "oni": (oni, "anime_storm", "#e8ecf6", None, "#3f6fb8"),
    "dragon": (dragon, "anime_shadow", "#1a1420", "#ff7a1c", "#c89068"), "master": (master, "anime_ghost", "#d9d7de", None, "#b89a86"),
    "folka": (folka, "anime_topknot", "#3a2820", None, "#dca880"), "folkb": (folkb, "anime_buns", "#4a2c1c", None, "#e8bc96"),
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
        H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#e9a21c", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"mk_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
