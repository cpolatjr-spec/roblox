"""The cast of "Once a Year, We FORGET Each Other": a steep town of red clay roofs in purple flower fields.
Everybody wears worn, embroidered folk clothes with rope belts and patches. The glowing scarves are not in the models: the page makes them (scarf.js).

Run: .venv/bin/python blender/build_forget_cast.py [names]  -> assets/fy_<name>.glb   (names: see CAST)
"""
import math
import os
import random
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import build_giant_cast as G  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import r6lib as L  # noqa: E402
import samurai as Z  # noqa: E402
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
X90, Y90 = (PI / 2, 0, 0), (0, PI / 2, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
brass = G.brass
PAINT = ["#ff5a4a", "#ffc23a", "#3ac8b0", "#4a8aff", "#ff7ac0", "#a86aff"]


# ---------- pieces of the town's clothes ----------
def flower(b, p, r, col, bone="Torso", y=-1, heart="#ffd24a"):
    """One stitched flower: five petals and a heart, lying flat on the cloth. y = -1 front, 1 back."""
    mt, ce = m("cloth", col, 0.8), m("cloth", heart, 0.8)
    for k in range(5):
        a = 2 * PI * k / 5
        dot(b, (p[0] + math.sin(a) * r * 0.62, p[1], p[2] + math.cos(a) * r * 0.62), r * 0.50, mt, bone, (1, 0.32, 1))
    dot(b, (p[0], p[1] + 0.015 * y, p[2]), r * 0.36, ce, bone, (1, 0.5, 1))


def dot(b, p, r, mt, bone, scale=(1, 1, 1), rot=None):
    """A small low-poly bead (petals, paint drops): there are thousands of them."""
    import bmesh
    t = bmesh.new()
    bmesh.ops.create_icosphere(t, subdivisions=1, radius=r)
    b._place(t, p, rot, scale)
    b._merge(t, mt, bone, smooth=True)


def leafy(b, p, r, col, bone="Torso"):
    """A stitched twig: a stem with pairs of leaves."""
    mt = m("cloth", col, 0.85)
    b.box(p, (r * 0.10, 0.025, r * 2.0), mt, bone, bevel=0.004, seg=1)
    for k in range(3):
        for s in (1, -1):
            dot(b, (p[0] + s * r * 0.26, p[1], p[2] - r * 0.6 + k * r * 0.62), r * 0.28, mt, bone, (1.2, 0.25, 0.5), (0, -0.7 * s, 0))


def band(b, bone, x0, x1, z, y, base, cols, h=0.22):
    """An embroidered band on the front or the back: a ribbon, stitches on both edges, a row of flowers and leaves."""
    s = 1 if y > 0 else -1
    b.box(((x0 + x1) / 2, y, z), (x1 - x0, 0.05, h), m("cloth", base, 0.85), bone, bevel=0.015, seg=2)
    th = m("cloth", cols[-1], 0.8)
    n = max(3, int((x1 - x0) / 0.12))
    for q in (-1, 1):
        C.stitches(b, (x0 + 0.03, y + 0.03 * s, z + q * h * 0.40), (x1 - 0.03, y + 0.03 * s, z + q * h * 0.40), th, bone, n, 0.012)
    k = max(2, int((x1 - x0) / 0.30))
    for i in range(k):
        x = x0 + (i + 0.5) * (x1 - x0) / k
        flower(b, (x, y + 0.035 * s, z), h * 0.30, cols[i % (len(cols) - 1)], bone, s)


def cuffs(b, base, cols, z=2.50, w=1.10):
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, z), (w, w, 0.26), m("cloth", base, 0.85), arm, bevel=0.05)
        for i in range(3):
            for y in (-1, 1):
                flower(b, (x - 0.30 + 0.30 * i, y * (w / 2 + 0.012), z), 0.075, cols[i % len(cols)], arm, y)
        for q in (-1, 1):
            b.box((x, 0, z + 0.13 * q), (w + 0.03, w + 0.03, 0.04), m("cloth", cols[-1], 0.8), arm, bevel=0.012, seg=1)


def rope(b, z=2.24, turns=3, x=1.08, y=0.60, r=0.06, col="#d8b478", knot=0.34, tail=0.7):
    """A rope belt: a few turns, a fat knot and two frayed ends."""
    ro = m("canvas", col, 0.95)
    for k in range(turns):
        t = np.linspace(0, 2 * PI, 44)
        q = (np.abs(np.cos(t)) ** 5 + np.abs(np.sin(t)) ** 5) ** (-1 / 5)
        Z.tube(b, np.stack([np.sin(t) * q * x, -np.cos(t) * q * y, z + 0.105 * k + 0.018 * np.sin(t * 3 + k)], -1), r, ro, "Torso", seg=8)
    for a in (0, 1, 2):
        t = np.linspace(0, 2 * PI, 18)
        Z.tube(b, np.stack([knot + np.sin(t) * 0.13 * (1 + 0.2 * a), -y - 0.08 - 0.05 * np.cos(t + a), z + 0.1 + np.cos(t) * 0.15], -1), r * 0.9, ro, "Torso", seg=7)
    for s in (1, -1):
        e = (knot + 0.13 * s, -y - 0.10, z - tail)
        Z.tube(b, [(knot, -y - 0.10, z + 0.05), (knot + 0.10 * s, -y - 0.17, z - tail * 0.45), e], r * 0.85, ro, "Torso", seg=7)
        b.cyl((e[0], e[1], e[2] - 0.05), 0.085, 0.15, m("canvas", shade(col, 1.12), 1.0), "Torso", radius2=0.05, seg=9)


def patch(b, p, size, col, bone, st="#f4e4c0", rot=0.0, side=0):
    """A sewn-on patch with big stitches. side = 0 front, 1 = back."""
    x, y, z = p
    b.box(p, (size, 0.05, size * 0.92), m("canvas", col, 0.95), bone, bevel=0.012, rot=(0, rot, 0), seg=1)
    t, k = m("cloth", st, 0.9), size / 2 * 0.92
    yy = y + (0.035 if side else -0.035)
    for a, c in (((-k, -k), (-k, k)), ((k, -k), (k, k)), ((-k, -k), (k, -k)), ((-k, k), (k, k))):
        C.stitches(b, (x + a[0], yy, z + a[1]), (x + c[0], yy, z + c[1]), t, bone, 4, 0.014)


def pants(b, main, shoe, sock=None, patches=(), kind="canvas", cuff=None):
    """Loose trousers that bunch up at the knee, tucked into soft boots with laces."""
    mt, sh = m(kind, main, 0.92), m("leather", shoe, 0.6)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, 0, 1.40), (1.00, 1.02, 1.26), mt, leg, bevel=0.10, seg=4)
        C.folds(b, mt, leg, x, (0.86, 1.02, 1.30), 0.84)
        if cuff:
            b.box((x, 0, 0.86), (1.05, 1.07, 0.16), m("cloth", cuff, 0.85), leg, bevel=0.05)
        if sock:
            for k in range(3):
                b.box((x, 0, 0.60 + 0.09 * k), (0.90, 0.92, 0.095), m("knit", sock if k % 2 else shade(sock, 0.75), 0.95), leg, bevel=0.03, seg=2)
        b.box((x, -0.10, 0.07), (1.00, 1.30, 0.14), m("plain", "#241610", 0.85), leg, bevel=0.05)
        b.box((x, 0.04, 0.38), (0.96, 1.00, 0.52), sh, leg, bevel=0.10, seg=4)
        b.sphere((x, -0.38, 0.26), 0.47, sh, leg, scale=(1.0, 0.68, 0.56), seg=20, cut_below=-0.2)
        for k in range(3):
            for r in (0.45, -0.45):
                b.cyl((x, -0.50 + 0.02 * k, 0.42 + k * 0.08), 0.026, 0.44, m("canvas", "#e8d4a8", 0.9), leg, rot=(0, PI / 2, r), seg=6)
    for x, z, q, c, bone in patches:
        patch(b, (x, -0.525, z), q, c, bone, rot=0.12)


def shirt(b, main, skin, cuffz=2.45, puff=True):
    """A wide linen shirt with bunched sleeves."""
    mt = m("canvas", main, 0.95)
    b.box((0, 0, 3.0), (2.02, 1.06, 2.0), mt, "Torso", bevel=0.10, seg=4)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.22), (1.06 if puff else 1.0, 1.06 if puff else 1.0, 1.56), mt, arm, bevel=0.16, seg=4)
        for k in range(3):
            b.sphere((x, 0, cuffz + 0.16 + 0.12 * k), 0.60, mt, arm, scale=(0.93 - 0.03 * k, 0.93 - 0.03 * k, 0.14), seg=20)
        b.box((x, 0, 2.26), (0.90, 0.90, 0.56), skin, arm, bevel=0.1)


def jacket(b, main, lining, trim, cols, open_=0.30, bottom=1.74, sleeves=True):
    """A short embroidered jacket: open front with an embroidered edge, a band on the back, a flared hem."""
    mt, li = m("canvas", main, 0.9), m("cloth", lining, 0.9)
    b.box((0, 0.05, 3.02), (2.10, 1.10, 1.98), mt, "Torso", bevel=0.11, seg=4)
    b.box((0, -0.515, 3.02), (open_ * 2, 0.04, 1.96), li, "Torso", bevel=0.01, seg=1)
    for s in (1, -1):
        x = (open_ + 0.10) * s
        b.box((x, -0.535, 3.02), (0.20, 0.08, 1.98), m("cloth", trim, 0.85), "Torso", bevel=0.02)
        for k in range(6):
            flower(b, (x, -0.585, 2.24 + 0.31 * k), 0.072, cols[k % len(cols)], "Torso", -1)
        for k in range(5):
            C.stitches(b, (x + 0.13 * s, -0.525, 2.12 + 0.38 * k), (x + 0.13 * s, -0.525, 2.42 + 0.38 * k), m("cloth", cols[-1], 0.8), "Torso", 3, 0.012)
        leafy(b, (0.78 * s, -0.525, 3.35), 0.26, cols[1 % len(cols)])
        flower(b, (0.78 * s, -0.54, 3.72), 0.13, cols[0])
    for x, z, r, c in ((0, 3.30, 0.30, 0), (-0.46, 3.02, 0.17, 1), (0.46, 3.02, 0.17, 2), (-0.40, 3.62, 0.13, 3), (0.40, 3.62, 0.13, 4)):
        flower(b, (x, 0.625, z), r, cols[c % len(cols)], "Torso", 1)
    band(b, "Torso", -0.98, 0.98, 2.48, 0.62, trim, cols)
    F.skirt(b, main, 2.18, bottom, x=0.56, y=0.60, flare=0.22, kind="canvas")
    if sleeves:
        for s, arm, _ in SIDES:
            x = 1.5 * s
            b.box((x, 0, 3.26), (1.10, 1.10, 1.50), mt, arm, bevel=0.15, seg=4)
            for k in range(3):
                b.box((x, 0, 2.84 + 0.12 * k), (1.12, 1.12, 0.05), m("canvas", shade(main, 0.78), 0.9), arm, bevel=0.02, rot=(0.05 * (-1) ** k, 0.06 * (-1) ** k, 0), seg=2)
            flower(b, (x, -0.565, 3.55), 0.16, cols[k % len(cols)], arm, -1)


def splats(b, seed, n=26):
    """Drops of dried paint all over somebody who paints."""
    r = random.Random(seed)
    for _ in range(n):
        c, q = m("gloss", r.choice(PAINT), 0.3), 0.03 + 0.07 * r.random() ** 2
        k = r.random()
        if k < 0.45:
            b.sphere((r.uniform(-0.95, 0.95), -0.585, r.uniform(2.5, 3.8)), q, c, "Torso", scale=(1, 0.35, 1.0 + r.random()), seg=8)
        elif k < 0.75:
            s, arm, _ = r.choice(SIDES)
            b.sphere((1.5 * s + r.uniform(-0.4, 0.4), -0.56, r.uniform(2.6, 3.8)), q, c, arm, scale=(1, 0.35, 1.3), seg=8)
        else:
            s, _, leg = r.choice(SIDES)
            b.sphere((0.5 * s + r.uniform(-0.35, 0.35), -0.53, r.uniform(0.9, 1.8)), q, c, leg, scale=(1, 0.35, 1.3), seg=8)


# ---------- hair ----------
def anime_painter(h):
    """Wild dark hair that never saw a comb: big spikes in every direction, with locks dipped in paint."""
    H.anime_hero(h)
    for az, s0, up, ln in ((2.6, 0.30, 0.9, 0.86), (-2.5, 0.30, 1.0, 0.90), (1.6, 0.24, 1.3, 0.80), (-1.5, 0.24, 1.4, 0.84), (0.6, 0.18, 2.1, 0.74), (-0.5, 0.16, 2.3, 0.70)):
        h.spike(az, s0, H.rad(az, up), ln, 0.40, bend=(0.10 * math.sin(az), 0.08, 0.10), th=0.26)
    h.streak(lambda: [h.spike(az, s0, H.rad(az, up), ln, 0.24, bend=(0.12, -0.05, 0.08), th=0.18) for az, s0, up, ln in ((0.3, 0.17, 2.0, 0.86), (-1.9, 0.27, 1.3, 0.98), (2.1, 0.27, 1.2, 0.98))])


def anime_curl(h):
    """The baby: a little cap of fluff and one proud curl."""
    h.cap(H.hairline(0.50, 0.20, -0.10), off=0.05)
    for az in (-0.6, 0.0, 0.6):
        h.spike(az, 0.12, H.rad(az, 2.4), 0.36, 0.24, bend=(0.20, -0.30, -0.10), th=0.2)


def anime_prince(h):
    """Silver, swept to one side, one long lock over the eye: he practises it every morning."""
    H.anime_storm(h)


H.STYLES.update(anime_painter=anime_painter, anime_curl=anime_curl, anime_prince=anime_prince)
H.STYLES.setdefault("anime_crop", G.anime_crop)


# ---------- people ----------
def hero(b, skin, rig=None):
    """Toby: an indigo jacket covered in stitched flowers and dried paint, a rope belt, trousers that are mostly patches."""
    shirt(b, "#f0e4cc", skin)
    jacket(b, "#33427e", "#f0e4cc", "#e8d8b4", ["#ff7a5a", "#ffc23a", "#6ad0b8", "#ff9ac0", "#8ab4ff"])
    cuffs(b, "#e8d8b4", ["#ff7a5a", "#ffc23a", "#33427e"])
    rope(b)
    pants(b, "#a87a48", "#5a3824", sock="#e8684a", patches=((-0.62, 1.42, 0.40, "#4a7a8a", "RightLeg"), (0.42, 1.12, 0.46, "#c85a4a", "LeftLeg"), (0.66, 1.72, 0.28, "#e0a83a", "LeftLeg"), (-0.30, 0.98, 0.26, "#7a5aa0", "RightLeg")), cuff="#8a6038")
    patch(b, (0.62, -0.56, 2.62), 0.36, "#b8503e", "Torso", rot=-0.1)
    patch(b, (-1.50, -0.58, 3.02), 0.34, "#e0a83a", "RightArm", rot=0.15)
    splats(b, 4, 34)
    for k, c in enumerate(PAINT[:5]):                                                  # little paint pots on the rope
        x = -0.92 + 0.25 * k
        if x > 0.05: continue
        b.cyl((x, -0.72, 2.12), 0.095, 0.20, m("leather", "#6a4428", 0.6), "Torso", seg=14)
        b.cyl((x, -0.72, 2.225), 0.078, 0.03, m("gloss", c, 0.15), "Torso", seg=14)


def mom(b, skin, rig=None):
    """Mom: a warm red dress with stitched flowers, a floury cream apron, rolled sleeves, sheepskin slippers."""
    b.skin = skin
    shirt(b, "#f6ecd8", skin, cuffz=2.62)
    mt = m("canvas", "#b8443a", 0.9)
    b.box((0, 0, 2.86), (2.08, 1.12, 1.72), mt, "Torso", bevel=0.11, seg=4)
    for s in (1, -1):
        for y in (-1, 1):
            b.box((0.62 * s, 0.56 * y, 3.76), (0.34, 0.07, 0.56), mt, "Torso", bevel=0.03)
        b.box((0.62 * s, 0, 4.02), (0.34, 1.12, 0.06), mt, "Torso", bevel=0.02)
    F.skirt(b, "#b8443a", 2.18, 0.62, x=0.57, y=0.60, flare=0.34, kind="canvas")
    ap, tr = m("canvas", "#fbf2de", 0.95), ["#ff8a5a", "#ffc23a", "#6ab89a", "#d86a8a", "#e0a03a"]
    b.box((0, -0.585, 3.02), (1.06, 0.06, 1.10), ap, "Torso", bevel=0.03)
    band(b, "Torso", -0.50, 0.50, 3.48, -0.625, "#f0dcb4", tr, h=0.24)
    flower(b, (0, -0.64, 2.98), 0.24, "#d8503e")
    for s in (1, -1):
        leafy(b, (0.36 * s, -0.63, 2.96), 0.20, "#5a9a7a")
    for s, _, leg in SIDES:
        b.box((0.34 * s, -0.82, 1.44), (0.70, 0.05, 1.30), ap, leg, bevel=0.02, rot=(-0.11, 0, 0), seg=2)
        for i in range(2):
            flower(b, ((0.20 + 0.32 * i) * s, -0.93, 0.98), 0.10, tr[(i + (s > 0)) % 4], leg, -1)
        b.box((0.34 * s, -0.905, 0.84), (0.70, 0.05, 0.07), m("cloth", "#e0a03a", 0.8), leg, bevel=0.01, seg=1)
        b.box((0.5 * s, 0, 0.62), (0.78, 0.80, 0.9), m("knit", "#f0dcc0", 0.95), leg, bevel=0.1)
        fu, sl = m("knit", "#fff8ea", 1.0), m("knit", "#c8845a", 1.0)                 # the slippers
        b.box((0.5 * s, -0.10, 0.07), (1.02, 1.34, 0.14), m("plain", "#a8744a", 0.8), leg, bevel=0.05)
        b.box((0.5 * s, -0.26, 0.28), (1.00, 1.0, 0.36), sl, leg, bevel=0.16, seg=4)
        for k in range(11):
            a = k / 11 * 2 * PI
            b.sphere((0.5 * s + math.sin(a) * 0.42, 0.06 - math.cos(a) * 0.40, 0.50), 0.13, fu, leg, seg=9)
        b.sphere((0.5 * s, -0.70, 0.40), 0.13, fu, leg, seg=10)
    rope(b, z=2.16, turns=2, x=1.10, y=0.63, r=0.05, knot=-0.52, tail=0.5)
    cuffs(b, "#f0dcb4", ["#d8503e", "#ffc23a", "#5a9a7a"], z=2.62, w=1.12)
    r = random.Random(3)
    for _ in range(12):                                                                # flour on the apron
        b.sphere((r.uniform(-0.45, 0.45), -0.622, r.uniform(2.55, 3.35)), 0.05 + 0.06 * r.random(), m("plain", "#ffffff", 1.0), "Torso", scale=(1, 0.2, 0.8), seg=8)


def prince(b, skin, rig=None):
    """The prince: white and gold, far too many buttons, epaulettes, a gold sash and boots he can see himself in."""
    G.coat(b, "#f6f2ea", "#e8b848", "#fffaf0", plate="#e0aa3c", rows=0, bottom=1.16, emblem=None, high=True, pads=False, kind="cloth", cuff="#e8b848")
    b.skin = skin
    go, gd, wh = m("metal", "#e8b040", 0.24, 1.0), m("cloth", "#e8b848", 0.7), m("cloth", "#ffffff", 0.75)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 2.14), (0.92, 0.92, 0.36), wh, arm, bevel=0.11)
        b.box((1.42 * s, 0, 4.03), (1.18, 0.98, 0.13), go, arm, bevel=0.05)
        for k in range(15):
            a = -PI / 2 + PI * k / 14
            b.cyl((1.42 * s + 0.63 * math.cos(a) * s, 0.51 * math.sin(a), 3.84), 0.05, 0.40, gd, arm, seg=8)
        for k in range(6):
            x, z = (0.36 + 0.05 * k) * s, 2.42 + 0.27 * k
            b.sphere((x, -0.60, z), 0.075, go, "Torso", scale=(1, 0.6, 1), seg=12)
            Z.tube(b, [(0.10 * s, -0.60, z), (x, -0.62, z)], 0.028, go, "Torso", seg=6)
            Z.tube(b, [(x, -0.62, z), (x + 0.16 * s, -0.61, z + 0.05), (x + 0.26 * s, -0.60, z)], 0.022, go, "Torso", seg=5)
        for k in range(3):                                                             # gold vines on the coat tails
            t = np.linspace(0, 1, 14)
            Z.tube(b, np.stack([(0.24 + 0.24 * k + 0.05 * np.sin(t * 9 + k)) * s, np.full(14, -0.665) - 0.05 * t, 1.28 + 0.34 * t], -1), 0.020, go, leg, seg=5)
            b.sphere(((0.24 + 0.24 * k) * s, -0.70, 1.66), 0.055, go, leg, seg=8)
        x = 0.5 * s
        b.box((x, 0, 1.40), (0.94, 0.96, 1.2), wh, leg, bevel=0.09, seg=4)
        bo = m("gloss", "#2a2438", 0.14)
        b.box((x, 0, 0.66), (0.98, 1.00, 1.02), bo, leg, bevel=0.10, seg=4)
        b.box((x, 0, 1.18), (1.06, 1.08, 0.14), go, leg, bevel=0.05)
        b.box((x, -0.10, 0.08), (1.02, 1.30, 0.16), m("plain", "#141018", 0.6), leg, bevel=0.05)
        b.sphere((x, -0.38, 0.28), 0.48, bo, leg, scale=(1.0, 0.66, 0.58), seg=22, cut_below=-0.2)
        b.sphere((x, -0.52, 1.02), 0.10, go, leg, seg=10)

    def sash(u, v):
        return (-0.92 + 1.85 * v + 0.16 * (u - 0.5), -0.655 - 0.04 * math.sin(PI * v), 3.98 - 1.75 * v + 0.42 * (u - 0.5))
    F.sheet(b, sash, 5, 20, gd, "Torso", th=0.05)
    C.star(b, (-0.46, -0.72, 3.52), 0.24, go, y=-1)
    b.sphere((-0.46, -0.76, 3.52), 0.09, m("gloss", "#3a8aff", 0.05), "Torso", seg=12)
    b.box((0, 0, 2.16), (2.14, 1.17, 0.20), gd, "Torso", bevel=0.05)
    C.star(b, (0, -0.66, 2.16), 0.22, go, y=-1)
    for k in range(3):                                                                 # cords from the shoulder
        Z.tube(b, [(0.98, -0.50, 3.96), (0.84 - 0.12 * k, -0.74, 3.58 - 0.14 * k), (0.42, -0.74, 3.36 - 0.16 * k), (0.26, -0.64, 3.70)], 0.030, go, "Torso", seg=6)
    go2 = m("metal", "#f0c050", 0.2, 1.0)                                              # a thin circlet, not a crown
    t = np.linspace(-1.35, 1.35, 26)
    Z.tube(b, np.stack([np.sin(t) * 0.80, -np.cos(t) * 0.80, 4.98 + 0.05 * np.cos(t * 2)], -1), 0.035, go2, "Head", seg=7)


def baby(b, skin, rig=None):
    """The baby: a butter-yellow romper with a stitched duck, a frilly bonnet, knitted booties."""
    mt, wh = m("knit", "#ffd36a", 0.95), m("cloth", "#fff8e8", 0.9)
    b.box((0, 0, 3.0), (2.02, 1.12, 2.0), mt, "Torso", bevel=0.24, seg=5)
    b.sphere((0, -0.24, 2.66), 0.88, mt, "Torso", scale=(1.04, 0.62, 0.86), seg=26)
    b.sphere((0, -0.70, 2.86), 0.34, wh, "Torso", scale=(1.1, 0.35, 0.9), seg=18)        # the duck
    b.sphere((0.24, -0.76, 3.14), 0.18, wh, "Torso", scale=(1, 0.4, 1), seg=14)
    b.sphere((0.45, -0.77, 3.12), 0.09, m("cloth", "#ff8a3a", 0.8), "Torso", scale=(1.4, 0.4, 0.6), seg=8)
    b.sphere((0.28, -0.83, 3.18), 0.03, m("plain", "#1a1a1a", 0.4), "Torso", seg=6)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.20), (1.04, 1.04, 1.60), mt, arm, bevel=0.24, seg=5)
        b.box((1.5 * s, 0, 2.44), (1.08, 1.08, 0.16), wh, arm, bevel=0.06)
        b.box((1.5 * s, 0, 2.20), (0.90, 0.90, 0.42), skin, arm, bevel=0.16, seg=4)
        b.box((0.5 * s, 0, 1.24), (1.02, 1.08, 1.54), mt, leg, bevel=0.22, seg=5)
        b.box((0.5 * s, 0, 0.56), (1.02, 1.04, 0.14), wh, leg, bevel=0.05)
        bt = m("knit", "#5ac0d0", 1.0)
        b.box((0.5 * s, -0.12, 0.27), (1.02, 1.26, 0.50), bt, leg, bevel=0.22, seg=5)
        b.sphere((0.5 * s, -0.62, 0.52), 0.13, wh, leg, seg=10)
    bo = m("canvas", "#fff4e0", 0.95)                                                  # the bonnet
    b.sphere((0, 0.10, 4.72), 0.86, bo, "Head", scale=(1.0, 1.0, 0.98), rot=(-0.95, 0, 0), cut_below=0.16, seg=30)
    for k in range(20):
        a = -2.05 + 4.1 * k / 19
        b.sphere((math.sin(a) * 0.90, -0.34, 4.74 + math.cos(a) * 0.86), 0.135, m("cloth", "#ff9ac0" if k % 2 else "#fff8e8", 0.9), "Head", seg=9)
    for s in (1, -1):
        b.sphere((0.17 * s, -0.66, 4.00), 0.15, m("cloth", "#ff9ac0", 0.8), "Torso", scale=(1.25, 0.5, 0.85), seg=12)


def moustache(b, col, w=0.62, y=-0.70, z=4.44):
    mo = m("hair_main", col, 0.5)
    for s in (1, -1):
        for j in range(4):
            Z.tube(b, [(0.02 * s, y, z - 0.02 * j), (0.3 * s * w / 0.62, y - 0.10, z - 0.03 - 0.04 * j), (w * s, y + 0.03, z + 0.05 - 0.02 * j), (w * 1.12 * s, y + 0.10, z + 0.20)], lambda t: 0.075 * (1 - 0.8 * t) + 0.008, mo, "Head", seg=7)


def hub(b, skin, rig=None, main="#4a7a5a"):
    """The neighbor: a moss-green waistcoat, a big soft moustache, a handkerchief that is always in use."""
    b.skin = skin
    shirt(b, "#f2e6cc", skin)
    jacket(b, main, "#f2e6cc", "#e8c878", ["#ffb03a", "#f4ecd8", "#d8603e", "#ffd87a", "#f4ecd8"], open_=0.40, bottom=1.86, sleeves=False)
    rope(b, turns=2)
    pants(b, "#6a5844", "#3e2a1c", sock="#e0a83a", patches=((0.5, 1.30, 0.42, "#8a7a5a", "LeftLeg"),))
    moustache(b, "#8a4a24")
    b.box((-0.66, -0.62, 3.40), (0.30, 0.06, 0.26), m("cloth", "#ffffff", 0.9), "Torso", bevel=0.03, rot=(0, 0.3, 0))


def groom(b, skin, rig=None):
    """The neighbor on a wedding day: cream suit, a flower as big as a fist, the same tears."""
    b.skin = skin
    shirt(b, "#ffffff", skin)
    jacket(b, "#4a5a8a", "#ffffff", "#f0dca8", ["#ff9ab0", "#ffe08a", "#ffffff", "#ff9ab0", "#ffe08a"], open_=0.34, bottom=1.60)
    pants(b, "#e8dcc4", "#2c1f1a", cuff="#c8b48c")
    moustache(b, "#8a4a24")
    flower(b, (0.66, -0.66, 3.44), 0.30, "#ff5a7a")
    for s in (1, -1):
        b.sphere((0.17 * s, -0.66, 3.86), 0.17, m("cloth", "#d8485a", 0.75), "Torso", scale=(1.25, 0.5, 0.85), seg=12)


def wife(b, skin, rig=None, main="#c87a2e", bride=False):
    """The neighbor's wife: an apricot dress, a shawl with a fringe."""
    b.skin = skin
    ap, cols = "#f8ecd4", ["#d8503e", "#4a8a7a", "#ffc23a", "#c85a8a", "#8a3a2a"]
    if bride:
        ap, cols = "#ffffff", ["#ff9ab0", "#ffd86a", "#ffffff", "#ff9ab0", "#e8c060"]
    shirt(b, "#fff6e4", skin)
    mt = m("canvas", main, 0.9)
    b.box((0, 0, 2.90), (2.08, 1.12, 1.80), mt, "Torso", bevel=0.11, seg=4)
    F.skirt(b, main, 2.18, 0.42, x=0.57, y=0.60, flare=0.46 if bride else 0.36, kind="canvas")
    for z, y in ((3.40, -0.59), (2.50, -0.59), (3.40, 0.59)):
        band(b, "Torso", -0.92, 0.92, z, y, ap, cols, h=0.26)
    for s, _, leg in SIDES:
        for i in range(4):
            flower(b, ((0.06 + 0.30 * i) * s, -0.80, 0.72 + 0.05 * (i % 2)), 0.12, cols[i % 4], leg, -1)
        b.box((0.5 * s, -0.10, 0.17), (0.92, 1.20, 0.34), m("leather", "#7a3a2a" if not bride else "#f0dcc0", 0.55), leg, bevel=0.12, seg=4)
    if bride:                                                                          # veil and a ring of flowers
        F.sheet(b, lambda u, v: ((u - 0.5) * (1.5 + 1.1 * v) + 0.05 * math.sin(v * 7 + u * 9), 0.70 + 0.55 * v + 0.10 * math.sin(u * 14) * v, 5.16 - 3.5 * v), 26, 20, m("cloth", "#fffaf4", 0.6), "Head", th=0.03)
        for k in range(15):
            a = k / 15 * 2 * PI
            flower(b, (math.sin(a) * 0.80, -math.cos(a) * 0.80, 5.02), 0.15, cols[k % 2], "Head", -1)
    else:
        F.mantle(b, "#e8d4a8", x=1.16, y=0.74, drop=0.72, kind="knit")
        for k in range(26):
            a = k / 26 * 2 * PI
            q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
            b.cyl((math.sin(a) * q * 1.16, -math.cos(a) * q * 0.76, 3.32), 0.035, 0.22, m("canvas", "#c85a3a", 0.95), "Torso", seg=6)


def bride(b, skin, rig=None):
    wife(b, skin, rig, main="#fdf6ec", bride=True)


def strong(b, skin, rig=None):
    """The man who lifts a horse: a sleeveless sheepskin, arms like bridges, a very small hat."""
    b.skin = skin
    sh, fu = m("canvas", "#d8c49c", 0.95), m("knit", "#f4ead4", 1.0)
    b.box((0, 0, 3.0), (2.16, 1.20, 2.0), sh, "Torso", bevel=0.14, seg=4)
    b.sphere((0, -0.22, 2.70), 0.98, sh, "Torso", scale=(1.04, 0.66, 0.84), seg=28)
    for s, arm, _ in SIDES:
        b.box((0.80 * s, 0, 3.10), (0.66, 1.32, 1.84), m("leather", "#8a5a34", 0.7), "Torso", bevel=0.10, seg=4)
        band(b, "Torso", 0.50 * s if s > 0 else -1.10, 1.10 if s > 0 else -0.50, 2.70, -0.69, "#e8d4a0", ["#d8503e", "#4a8a7a", "#ffc23a"], h=0.24)
        for k in range(9):
            b.sphere(((0.48) * s, -0.66, 2.26 + 0.21 * k), 0.13, fu, "Torso", seg=9)
        for k in range(12):
            a = k / 12 * 2 * PI
            b.sphere((1.5 * s + math.sin(a) * 0.52, math.cos(a) * 0.54, 3.74), 0.17, fu, arm, seg=9)
        b.box((1.5 * s, 0, 2.92), (1.08, 1.08, 1.70), skin, arm, bevel=0.20, seg=5)
        b.box((1.5 * s, 0, 2.52), (1.16, 1.16, 0.34), m("leather", "#5a3420", 0.6), arm, bevel=0.06)
        G.buckle(b, (1.5 * s, -0.60, 2.52), brass(), arm, w=0.26, h=0.20)
    rope(b, x=1.16, y=0.74, turns=3, r=0.07)
    pants(b, "#5a4a3a", "#3a2618", sock="#c85a3a", patches=((0.5, 1.24, 0.46, "#8a6a44", "LeftLeg"),))
    ha = m("canvas", "#c8a05a", 0.95)
    b.cyl((0.10, 0, 5.42), 0.42, 0.34, ha, "Head", radius2=0.36, seg=26)
    b.cyl((0.10, 0, 5.27), 0.66, 0.06, ha, "Head", seg=30)
    b.cyl((0.10, 0, 5.34), 0.44, 0.10, m("cloth", "#d8503e", 0.8), "Head", seg=26)
    moustache(b, "#3a2418", w=0.70)


def jumper(b, skin, rig=None):
    """The post girl who jumps over houses: sky-blue jacket, goggles, a bag of letters, striped socks."""
    shirt(b, "#fff2dc", skin)
    jacket(b, "#2f8aa8", "#fff2dc", "#ffd87a", ["#ff7a5a", "#fff2dc", "#ffc23a", "#ff9ab0", "#fff2dc"], open_=0.24)
    cuffs(b, "#ffd87a", ["#ff7a5a", "#2f8aa8", "#fff2dc"])
    pants(b, "#e8d4b0", "#8a4a2a", sock="#ff7a4a", cuff="#c8a878")
    le = m("leather", "#8a5430", 0.6)
    b.box((0.92, 0.44, 2.30), (0.74, 0.56, 0.86), le, "Torso", bevel=0.10, seg=4)
    b.box((0.92, 0.12, 2.44), (0.80, 0.10, 0.52), m("leather", "#6a3c20", 0.6), "Torso", bevel=0.04)
    for k in range(4):
        b.box((0.72 + 0.13 * k, 0.40, 2.78 + 0.05 * (k % 2)), (0.05, 0.40, 0.34), m("plain", "#fff8ea", 0.9), "Torso", bevel=0.01, rot=(0, 0.1 * (k - 1), 0), seg=1)
    for y in (-1, 1):
        b.box((-0.05, 0.64 * y, 3.16), (0.16, 0.05, 2.35), le, "Torso", bevel=0.015, rot=(0, -0.66 * -y * -1 if y < 0 else -0.66, 0), seg=2)
    br, gl = brass(), m("gloss", "#7ae0ff", 0.05)
    for s in (1, -1):
        b.cyl((0.30 * s, -0.80, 5.16), 0.24, 0.16, br, "Head", rot=X90, seg=22)
        b.cyl((0.30 * s, -0.89, 5.16), 0.18, 0.04, gl, "Head", rot=X90, seg=22)
    t = np.linspace(0, 2 * PI, 30)
    Z.tube(b, np.stack([np.sin(t) * 0.84, -np.cos(t) * 0.84, np.full(30, 5.16)], -1), 0.06, le, "Head", seg=6)


def bolt(b, skin, rig=None):
    """The coolest girl in school: a plum uniform with gold piping, a pleated skirt, one sock down."""
    b.skin = skin
    shirt(b, "#fffaf0", skin)
    jacket(b, "#5a3a8a", "#fffaf0", "#ffd05a", ["#ffd05a", "#c89aff", "#ffffff", "#ffd05a", "#c89aff"], open_=0.28, bottom=1.95)
    cuffs(b, "#ffd05a", ["#5a3a8a", "#ffffff", "#5a3a8a"])
    for s, _, leg in SIDES:
        for k in range(12):                                                            # pleats
            a = 2 * PI * k / 12
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
            b.box((0.52 * s + math.sin(a) * q * 0.58, -math.cos(a) * q * 0.60, 1.62), (0.27, 0.05, 0.80), m("cloth", "#3c2a62" if k % 2 else "#4a3474", 0.85), leg, bevel=0.01, rot=(0.12 * math.cos(a), 0.12 * math.sin(a), a), seg=1)
        b.box((0.5 * s, 0, 1.10), (0.88, 0.90, 0.8), skin, leg, bevel=0.1)
        top = 0.92 if s > 0 else 0.66
        b.box((0.5 * s, 0, top / 2 + 0.1), (0.92, 0.94, top - 0.1), m("knit", "#fffaf0", 0.95), leg, bevel=0.05)
        b.box((0.5 * s, 0, top + 0.04), (0.98, 1.0, 0.10), m("knit", "#ffd05a", 0.95), leg, bevel=0.03)
        b.box((0.5 * s, -0.10, 0.17), (0.96, 1.24, 0.34), m("gloss", "#2a1a3a", 0.18), leg, bevel=0.12, seg=4)
    for s in (1, -1):
        b.sphere((0.22 * s, -0.68, 3.78), 0.19, m("cloth", "#ffd05a", 0.7), "Torso", scale=(1.3, 0.5, 0.9), seg=12)


def fisher(b, skin, rig=None):
    """The old fisherman: a mustard oilskin, a net over one shoulder, a pipe, a white beard."""
    b.skin = skin
    ye = m("leather", "#d8a02e", 0.42)
    b.box((0, 0, 3.0), (2.12, 1.14, 2.0), ye, "Torso", bevel=0.12, seg=4)
    F.skirt(b, "#d8a02e", 2.18, 1.0, x=0.58, y=0.62, flare=0.26, kind="leather")
    b.box((0.05, -0.60, 3.0), (0.14, 0.05, 1.9), m("leather", "#a87818", 0.5), "Torso", bevel=0.01, seg=1)
    for k in range(4):
        b.cyl((0.24, -0.64, 2.35 + 0.42 * k), 0.05, 0.28, m("wood", "#6a4426", 0.7), "Torso", rot=(0, PI / 2, 0), seg=10)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 3.18), (1.10, 1.10, 1.66), ye, arm, bevel=0.15, seg=4)
        b.box((1.5 * s, 0, 2.44), (1.16, 1.16, 0.22), m("knit", "#2f4a6a", 0.95), arm, bevel=0.06)
        b.box((1.5 * s, 0, 2.18), (0.90, 0.90, 0.40), skin, arm, bevel=0.1)
    pants(b, "#3a4a5a", "#3a2a1c")
    ha = m("leather", "#d8a02e", 0.42)
    b.sphere((0, 0.05, 5.02), 0.80, ha, "Head", scale=(1.03, 1.08, 0.72), cut_below=-0.08, seg=28)
    F.sheet(b, lambda u, v: (math.sin(2 * PI * u) * (0.80 + 0.46 * v), -math.cos(2 * PI * u) * (0.84 + (0.34 if math.cos(2 * PI * u) > 0 else 0.62) * v), 5.02 - 0.20 * v - (0.16 * v if math.cos(2 * PI * u) < 0 else 0)), 40, 5, ha, "Head", th=0.05)
    wb = m("hair_main", "#f0ece4", 0.6)
    r = random.Random(2)
    for j in range(4):
        for k in range(11):
            a = (k - 5) * 0.23
            b.sphere((math.sin(a) * (0.68 - 0.05 * j), -math.cos(a) * (0.70 - 0.03 * j) - 0.04 * j, 4.26 - 0.17 * j + 0.03 * abs(k - 5) * (1 - j * 0.2)), 0.16 - 0.01 * j, wb, "Head", scale=(1, 0.7, 1.35), seg=9)
    moustache(b, "#ffffff", w=0.40, z=4.40)
    Z.tube(b, [(0.30, -0.80, 4.30), (0.40, -1.10, 4.22), (0.42, -1.18, 4.34)], 0.045, m("wood", "#4a2c18", 0.6), "Head", seg=7)
    b.cyl((0.42, -1.18, 4.42), 0.11, 0.20, m("wood", "#6a4024", 0.6), "Head", seg=14)
    ne = m("canvas", "#c8b88a", 1.0)
    for k in range(7):
        Z.tube(b, [(-1.0 + 0.16 * k, -0.62, 3.95 - 0.10 * k), (-0.70 + 0.22 * k, -0.74, 3.30 - 0.12 * k), (-0.30 + 0.20 * k, -0.68, 2.62 - 0.04 * k)], 0.022, ne, "Torso", seg=5)
        Z.tube(b, [(-0.98 + 0.05 * k, -0.68, 3.62 - 0.16 * k), (0.0, -0.76, 3.62 - 0.18 * k), (0.62 - 0.02 * k, -0.68, 3.16 - 0.12 * k)], 0.020, ne, "Torso", seg=5)
    for p in ((-0.62, 3.1), (0.20, 2.66), (-0.12, 3.44)):
        b.sphere((p[0], -0.82, p[1]), 0.11, m("gloss", "#e8503a", 0.3), "Torso", seg=12)


def opera(b, skin, rig=None):
    """The opera singer: crimson velvet down to the floor, a feather boa, pearls, a chest full of high notes."""
    b.skin = skin
    ve, go = m("cloth", "#a81f3e", 0.7), m("metal", "#e8b040", 0.24, 1.0)
    b.box((0, 0, 3.0), (2.10, 1.14, 2.0), ve, "Torso", bevel=0.13, seg=4)
    b.sphere((0, -0.30, 3.34), 0.80, ve, "Torso", scale=(1.16, 0.60, 0.70), seg=26)
    F.skirt(b, "#a81f3e", 2.20, 0.08, x=0.58, y=0.64, flare=0.62, hem="#e8b040")
    for z in (2.2, 2.5):
        b.box((0, 0, z), (2.16, 1.20, 0.07), go, "Torso", bevel=0.02, seg=2)
    for s, arm, _ in SIDES:
        b.sphere((1.5 * s, 0, 3.66), 0.74, ve, arm, scale=(0.95, 0.95, 0.72), seg=24)
        b.box((1.5 * s, 0, 2.66), (0.98, 0.98, 1.30), m("cloth", "#f8f0e4", 0.6), arm, bevel=0.13, seg=4)
        b.box((1.5 * s, 0, 3.22), (1.04, 1.04, 0.09), go, arm, bevel=0.03, seg=2)
    r = random.Random(8)
    for k in range(60):                                                                # the boa
        a = k / 60 * 2 * PI
        for j in range(2):
            b.sphere((math.sin(a) * (1.02 + 0.1 * r.random()), -math.cos(a) * (0.72 + 0.1 * r.random()), 3.90 + 0.16 * r.random()), 0.16, m("knit", "#ffd8e0" if (k + j) % 3 else "#ff9ab4", 1.0), "Torso", scale=(1, 1, 0.9), seg=7)
    for k in range(13):
        a = (k - 6) * 0.17
        b.sphere((math.sin(a) * 0.62, -0.80, 3.78 - 0.30 * math.cos(a)), 0.075, m("gloss", "#fffaf0", 0.1), "Torso", seg=10)
    for s in (1, -1):
        b.sphere((0.74 * s, -0.06, 4.36), 0.10, go, "Head", seg=10)


def folka(b, skin, rig=None):
    """Townsman: a brick-red embroidered jacket, rope belt, patched trousers, a felt cap."""
    b.skin = skin
    shirt(b, "#ecdcbc", skin)
    jacket(b, "#a84a34", "#ecdcbc", "#e8c878", ["#ffc23a", "#f4ecd8", "#4a8a8a", "#ffc23a", "#f4ecd8"], open_=0.32)
    cuffs(b, "#e8c878", ["#a84a34", "#4a8a8a", "#f4ecd8"])
    rope(b, turns=2)
    pants(b, "#6a5a4a", "#3e2a1c", sock="#c8a03a", patches=((0.5, 1.28, 0.40, "#8a7454", "LeftLeg"),))


def folkb(b, skin, rig=None):
    """Townswoman: a teal embroidered dress with a cream apron and a kerchief round the shoulders."""
    wife(b, skin, rig, main="#2f7a7a")


def crowd(b, skin, rig=None):
    folka(b, skin, rig)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_painter", "#2a2030", "#3ac8b0", "#f2bd94"), "mom": (mom, "anime_hanabun", "#3a2836", "#6a4458", "#f0b890"), "prince": (prince, "anime_prince", "#d4dcec", "#ffffff", "#f6ccac"),
    "baby": (baby, "anime_curl", "#c87a34", None, "#f8c8a4"), "hub": (hub, "anime_crop", "#8a4a24", None, "#e8ac80"), "wife": (wife, "anime_hime", "#5a2e20", "#8a4a30", "#d8986c"),
    "groom": (groom, "anime_crop", "#8a4a24", None, "#e8ac80"), "bride": (bride, "anime_hime", "#5a2e20", "#8a4a30", "#d8986c"), "strong": (strong, "anime_crop", "#3a2418", None, "#d89464"),
    "jumper": (jumper, "anime_bob", "#e8843a", "#ffb060", "#f4c49c"), "bolt": (bolt, "anime_twintails", "#2c2440", "#a86aff", "#e8b088"), "fisher": (fisher, None, None, None, "#d8946a"),
    "opera": (opera, "anime_buns", "#c8442a", "#ff7a4a", "#f4cba8"), "folka": (folka, "anime_crop", "#4a2c1c", None, "#d89c74"), "folkb": (folkb, "anime_bob", "#c8883a", None, "#f0bc94"),
    "crowd": (crowd, "anime_crop", "#4a2c1c", None, "#d89c74"),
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
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#f0c04a", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        C.finish(b, rig, "Outfit")
        if w == "crowd":
            for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
                md = ob.modifiers.new("Lite", "DECIMATE")
                md.ratio = 0.16
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.modifier_move_to_index(modifier="Lite", index=0)
                bpy.ops.object.modifier_apply(modifier="Lite")
        L.export_glb(os.path.join(OUT, f"fy_{w}.glb"))
        print("cast:", w, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
