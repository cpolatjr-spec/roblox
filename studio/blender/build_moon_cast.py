"""Cast of "In This Town, the Moon Is a PRISON" (outfits from the fantasy.py / clothes.py / neon.py building blocks, anime hair).

Run: .venv/bin/python blender/build_moon_cast.py [name ...]  -> assets/mp_<name>.glb
Cast: boy, mom, baker, hunter, folka, folkb, king. Theme: midnight blue, moon silver and chains. The king is black armour with an eclipse inside
(his ring of light is made on the page).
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
from clothes import SIDES, X90, m  # noqa: E402

PI = math.pi
A = np.array


# ---------- moon hunter signs ----------
def crescent(b, p, r, mt, bone="Torso", y=1, tilt=0.5, thick=0.34):
    """Crescent moon lying in the x-z plane: a tube that is fat in the middle and pointed at both ends."""
    x, yy, z = p
    pts = [(x + math.sin(a + tilt) * r, yy, z + math.cos(a + tilt) * r) for a in np.linspace(0.75, 2 * PI - 0.75, 34)]
    N.tube(b, pts, lambda u: r * thick * math.sin(PI * min(1, max(0, u))) ** 0.8 + 0.004, mt, bone, seg=10)


def links(b, P, mt, bone="Torso", size=0.15):
    """A chain of real links along the points P."""
    P = A(P, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(2, int(d[-1] / (size * 1.25)))
    at = lambda s: np.stack([np.interp(s, d, P[:, i]) for i in range(3)], -1)
    for k in range(n):
        s = (k + 0.5) / n * d[-1]
        c, t = at(s), at(min(d[-1], s + 0.02)) - at(max(0, s - 0.02))
        t = t / (np.linalg.norm(t) + 1e-9)
        u = np.cross(t, [0.1, 1, 0.05]); u /= np.linalg.norm(u)
        w = np.cross(t, u)
        side = u if k % 2 else w
        N.tube(b, [c + t * math.cos(a) * size * 0.85 + side * math.sin(a) * size * 0.52 for a in np.linspace(0, 2 * PI, 13)], size * 0.17, mt, bone, seg=6)


def coat(b, main, trim, lining, z1=1.0, kind="leather"):
    """Long hunter's coat, open at the front, with wide lapels, silver edges and a high collar."""
    co, tr, li = m(kind, main, 0.6), m("metal", trim, 0.35, 1.0), m("cloth", lining, 0.85)
    F.body(b, co)
    b.box((0, 0, 3.02), (2.07, 1.09, 1.86), co, "Torso", bevel=0.10, seg=4)
    b.box((0, -0.555, 3.16), (0.62, 0.05, 1.56), li, "Torso", bevel=0.02)
    for s, arm, leg in SIDES:
        b.box((0.46 * s, -0.60, 3.36), (0.36, 0.08, 1.02), co, "Torso", bevel=0.03, rot=(0.03, 0.30 * s, 0.10 * s))
        b.box((0.335 * s, -0.625, 3.36), (0.05, 0.07, 1.04), tr, "Torso", bevel=0.015, rot=(0.03, 0.30 * s, 0))
        b.box((0.40 * s, -0.30, 4.20), (0.60, 0.52, 0.40), co, "Torso", bevel=0.05, rot=(0.25, -0.30 * s, 0.55 * s))
        b.box((1.5 * s, 0, 2.52), (1.12, 1.12, 0.46), li, arm, bevel=0.06)
        for z in (2.30, 2.76):
            b.box((1.5 * s, 0, z), (1.15, 1.15, 0.06), tr, arm, bevel=0.02)
        for k in range(3):
            b.sphere((1.5 * s + (0.24 * (k - 1)), -0.58, 2.53), 0.055, tr, arm, seg=10)
    b.cyl((0, 0.06, 4.14), 0.74, 0.36, co, "Torso", seg=30, radius2=0.80)
    b.cyl((0, 0.06, 4.32), 0.81, 0.05, tr, "Torso", seg=30)
    F.skirt(b, main, 2.08, z1, flare=0.16, hem=trim, kind=kind)
    return co, tr, li


def boy(b, skin, rig=None):
    """The hero: a hunter's coat that was cut down from a bigger one, patched elbows, long pale scarf, chain over the chest."""
    C.trousers(b, "#262b40", "canvas", z0=0.95)
    C.boots(b, "#3a2a22", trim="#8a94a8", top=1.10)
    co, tr, li = coat(b, "#24386e", "#c4ccdc", "#8d97b4", z1=1.12, kind="cloth")
    le, si, gl = m("leather", "#5c3c26", 0.55), m("metal", "#d4dcec", 0.28, 1.0), m("glow", "#6ec4ff", 0.4, emit=1.2)
    F.belt(b, le, si)
    links(b, [(-1.04, -0.30, 3.98), (-0.62, -0.62, 3.70), (0.0, -0.70, 3.05), (0.62, -0.64, 2.52), (1.02, -0.36, 2.30)], si, size=0.17)
    links(b, [(1.02, 0.36, 2.30), (0.5, 0.64, 2.75), (-0.5, 0.64, 3.5), (-1.04, 0.30, 3.98)], si, size=0.17)
    crescent(b, (0.0, -0.76, 3.62), 0.20, si, thick=0.42)
    b.sphere((0.03, -0.76, 3.62), 0.075, gl, "Torso", seg=14)
    for s, arm, _ in SIDES:                                                                                        # patches with stitches
        b.box((1.5 * s + 0.50 * s, 0.05, 3.10), (0.06, 0.56, 0.52), m("canvas", "#6a5a86", 0.9), arm, bevel=0.02)
        C.stitches(b, (1.5 * s + 0.555 * s, -0.24, 3.34), (1.5 * s + 0.555 * s, -0.24, 2.86), si, arm, 5)
        b.sphere((1.5 * s, 0, 3.90), 0.60, m("leather", "#5c3c26", 0.55), arm, scale=(1.0, 1.0, 0.55), seg=30, cut_below=0.0)
        b.cyl((1.5 * s, 0, 3.90), 0.62, 0.06, si, arm, seg=30)
    crescent(b, (1.56, -0.62, 3.98), 0.15, si, "LeftArm", thick=0.4)
    sc = m("knit", "#d8dcec", 0.95)                                                                               # mom's scarf, far too long for him
    for k in range(3):
        N.tube(b, [(math.sin(a) * (0.78 - 0.03 * k), -math.cos(a) * (0.72 - 0.03 * k), 4.02 + 0.13 * k + 0.05 * math.sin(a * 2 + k)) for a in np.linspace(0, 2 * PI, 40)], 0.135, sc, "Torso", seg=10)
    for q, ln in ((-0.30, 2.5), (0.22, 1.9)):
        def tail(u, v, q=q, ln=ln):
            return (q + (u - 0.5) * 0.52 + 0.10 * math.sin(v * 7 + q * 5), 0.66 + 0.55 * v + 0.10 * math.sin(v * 9 + q * 9), 4.10 - ln * v)
        F.sheet(b, tail, 6, 24, sc, th=0.07)
        for k in range(5):
            x, y, z = tail(k / 4, 1.0)
            b.cyl((x, y, z - 0.10), 0.045, 0.26, m("knit", "#7e9ad8", 0.95), "Torso", seg=6)
    for k in range(2):
        b.box((-0.34, 0.68 + 0.35, 2.55 - 0.18 * k), (0.56, 0.16, 0.07), m("knit", "#7e9ad8", 0.95), "Torso", bevel=0.02, rot=(-0.2, 0, 0))
    C.hands(b, skin)


def mom(b, skin, rig=None):
    """The best Moon Hunter: long night coat, layered silver shoulders with crescents, chain wound round her arms, torn cape."""
    C.trousers(b, "#1c2036", "canvas", z0=0.95)
    C.boots(b, "#241c24", trim="#c4ccdc", top=1.30)
    co, tr, li = coat(b, "#1c2650", "#dfe6f4", "#5a4a8a", z1=0.72)
    le, si, dk, gl = m("leather", "#3a2430", 0.5), m("metal", "#dce4f4", 0.25, 1.0), m("metal", "#6c7690", 0.38, 1.0), m("glow", "#7ecbff", 0.4, emit=1.3)
    N.torn_cape(b, m("cloth", "#32407c", 0.9), m("cloth", "#aab6dc", 0.8), top=0.98, bottom=1.70, z1=0.40, seed=11, sway=0.10, band=0.08)
    F.pauldron(b, si, dk, layers=4)
    F.belt(b, le, si)
    b.box((0, -0.60, 3.05), (1.18, 0.10, 0.62), dk, "Torso", bevel=0.05)
    b.box((0, -0.62, 3.70), (1.40, 0.12, 0.56), si, "Torso", bevel=0.06)
    crescent(b, (0, -0.72, 3.68), 0.22, gl, thick=0.40)
    for k in range(4):
        b.box((0, -0.655, 2.80 + 0.16 * k), (0.92, 0.05, 0.05), si, "Torso", bevel=0.015)
    for s, arm, leg in SIDES:
        P = [(1.5 * s + math.cos(a) * 0.62, math.sin(a) * 0.62, 2.28 + 0.16 * a / (2 * PI) * 1.4) for a in np.linspace(0, 2 * PI * 3, 60)]
        links(b, P, si, arm, size=0.15)
        crescent(b, (1.60 * s, -0.68, 3.86), 0.18, dk, arm, thick=0.42)
        b.box((0.5 * s, -0.58, 1.18), (0.66, 0.12, 0.42), si, leg, bevel=0.05)
        b.box((0.5 * s, -0.57, 0.70), (0.58, 0.10, 0.56), dk, leg, bevel=0.05)
    links(b, [(1.05, -0.2, 2.10), (0.95, -0.72, 1.78), (0.4, -0.86, 1.66), (0.0, -0.72, 1.98)], si, size=0.15)
    C.hands(b, skin)


def baker(b, skin, rig=None):
    """The baker: striped shirt with rolled sleeves, a big floury apron with a pretzel on it, soft hat, moustache and a rolling pin in the belt."""
    C.trousers(b, "#6a4a34", "canvas", z0=0.6)
    C.boots(b, "#4a2e1e", top=0.7)
    sh, st, ap, br = m("cloth", "#e8dcc8", 0.9), m("cloth", "#c4523c", 0.9), m("canvas", "#f0ece4", 0.95), m("plain", "#c07a34", 0.6)
    F.body(b, sh)
    for s, arm, leg in SIDES:
        for k in range(5):
            b.box((1.5 * s, 0, 2.95 + 0.22 * k), (1.05, 1.05, 0.09), st, arm, bevel=0.03)
        b.box((1.5 * s, 0, 2.72), (1.13, 1.13, 0.22), sh, arm, bevel=0.07)
        b.box((1.5 * s, 0, 2.38), (0.98, 0.98, 0.52), skin, arm, bevel=0.10)
        b.box((0.52 * s, -0.68, 1.42), (1.02, 0.07, 1.30), ap, leg, bevel=0.03, rot=(-0.06, 0, 0))
        b.box((0.62 * s, -0.30, 3.98), (0.18, 0.86, 0.10), ap, "Torso", bevel=0.03)
    b.sphere((0, -0.10, 2.72), 1.0, sh, "Torso", scale=(1.06, 0.80, 0.86), seg=36)                                   # a good round belly
    b.sphere((0, -0.16, 2.72), 1.0, ap, "Torso", scale=(0.94, 0.82, 0.94), seg=36)
    b.box((0, -0.62, 3.55), (1.30, 0.10, 0.80), ap, "Torso", bevel=0.04)
    b.box((0, -0.20, 2.22), (2.16, 1.36, 0.16), st, "Torso", bevel=0.05)
    pz = [(0.34 * math.sin(a) * (1 + 0.25 * math.cos(2 * a)), -0.985 + 0.10 * abs(math.cos(a)), 2.92 + 0.26 * math.cos(a) - 0.10 * math.cos(2 * a)) for a in np.linspace(0, 2 * PI, 40)]
    N.tube(b, pz, 0.062, br, "Torso", seg=8)
    N.tube(b, [(-0.20, -0.99, 2.70), (0.10, -1.03, 2.95), (0.24, -0.96, 3.08)], 0.055, br, "Torso", seg=8)
    N.tube(b, [(0.20, -0.99, 2.70), (-0.10, -1.03, 2.95), (-0.24, -0.96, 3.08)], 0.055, br, "Torso", seg=8)
    b.cyl((1.12, -0.10, 2.35), 0.13, 1.05, m("wood", "#a8744a", 0.6), "Torso", seg=16, rot=(0.25, 0, 0))
    for z in (1.70, 3.00):
        b.cyl((1.12, -0.10 + (2.35 - z) * 0.25, z), 0.06, 0.28, m("wood", "#7a4c2c", 0.6), "Torso", seg=12, rot=(0.25, 0, 0))
    h = m("canvas", "#f4f0e8", 0.95)                                                                             # baker's hat
    b.cyl((0, 0.02, 5.36), 0.70, 0.36, h, "Head", seg=30)
    for k in range(9):
        a = k / 9 * 2 * PI
        b.sphere((math.sin(a) * 0.46, 0.02 + math.cos(a) * 0.46, 5.82 + 0.05 * math.sin(k * 2.4)), 0.40, h, "Head", seg=18)
    b.sphere((0, 0.02, 6.02), 0.52, h, "Head", scale=(1, 1, 0.7), seg=20)
    q = H.Hair(4)                                                                                                 # moustache
    for s in (1, -1):
        q.lock([[0.02 * s, 0.76, -0.24], [0.26 * s, 0.86, -0.27], [0.50 * s, 0.78, -0.30], [0.68 * s, 0.70, -0.10]], 0.20, seg=10, n=14, root=0.6, full=0.45, grooves=2)
    v, f, c = q.mesh()
    b.fur = [("Head", (v + A([0, 0, 4.62]), f, c), "#8a4a24")]
    C.hands(b, skin)


def hunter(b, skin, rig=None):
    """Town Moon Hunter: chain mail under a steel-blue tabard with a big silver crescent, winged half-helmet, round shield on the back."""
    C.trousers(b, "#2a2c38", "canvas", z0=0.95)
    C.boots(b, "#3a2c26", trim="#9aa4b8", top=1.10)
    ma, si, ta, le = m("metal", "#8a94a4", 0.42, 1.0), m("metal", "#c8d0e0", 0.3, 1.0), m("cloth", "#3c4f8e", 0.9), m("leather", "#4a3226", 0.55)
    F.body(b, m("metal", "#4a505e", 0.5, 1.0))
    for s, arm, leg in SIDES:
        F.mail(b, ma, arm, 1.5 * s, 0.53, 0.53, 2.98, 3.62, step=0.19)
    b.box((0, 0, 3.0), (1.56, 1.14, 1.96), ta, "Torso", bevel=0.06)
    F.skirt(b, "#3c4f8e", 2.08, 1.15, flare=0.12, hem="#c8d0e0")
    crescent(b, (0, -0.62, 3.20), 0.42, si, thick=0.36)
    F.pauldron(b, si, ma, layers=2)
    F.bracers(b, le, si)
    F.belt(b, le, si)
    links(b, [(-1.02, -0.3, 2.12), (-0.92, -0.74, 1.72), (-0.4, -0.84, 1.62), (0.0, -0.74, 2.02)], si, size=0.16)
    b.cyl((0, 0.74, 3.05), 1.02, 0.12, m("wood", "#54688f", 0.6), "Torso", rot=X90, seg=40)                          # shield
    b.cyl((0, 0.80, 3.05), 1.08, 0.08, si, "Torso", rot=X90, seg=40)
    b.cyl((0, 0.82, 3.05), 0.94, 0.09, m("cloth", "#26305c", 0.8), "Torso", rot=X90, seg=40)
    crescent(b, (0, 0.90, 3.05), 0.52, si, thick=0.34)
    b.sphere((0, 0.0, 4.98), 0.76, si, "Head", scale=(1, 1, 0.82), seg=34, cut_below=0.0)
    b.cyl((0, 0, 4.98), 0.785, 0.12, ma, "Head", seg=34)
    b.box((0, -0.77, 4.86), (0.15, 0.09, 0.36), si, "Head", bevel=0.03)
    for s in (1, -1):
        for k in range(4):
            b.sphere((0.80 * s, 0.06 + 0.13 * k, 5.12 + 0.15 * k), 0.28 - 0.03 * k, ma if k % 2 else si, "Head", scale=(0.16, 0.45, 1.15), rot=(-0.9 + 0.22 * k, 0, 0), seg=12)
    crescent(b, (0, -0.02, 5.80), 0.24, si, "Head", tilt=0, thick=0.34)
    C.hands(b, skin)


def folka(b, skin, rig=None):
    """Townsman in a night watch coat: waistcoat, neckerchief, lantern on the belt."""
    C.trousers(b, "#4c4238", "canvas", z0=0.8)
    C.boots(b, "#4a3020", trim="#6a4a30", top=0.9)
    cl, ve, si = m("cloth", "#4a6a8a", 0.9), m("leather", "#6a4630", 0.6), m("metal", "#b0b8c8", 0.4, 1.0)
    F.body(b, cl)
    F.skirt(b, "#4a6a8a", 2.05, 1.50, flare=0.08)
    for s, arm, _ in SIDES:
        b.box((0.62 * s, 0, 3.10), (0.80, 1.14, 1.70), ve, "Torso", bevel=0.07)
        b.box((1.5 * s, 0, 2.62), (1.10, 1.10, 0.24), m("cloth", "#d8ccb0", 0.9), arm, bevel=0.06)
        for k in range(4):
            C.button(b, 0.24 * s, -0.585, 2.45 + 0.34 * k, si, r=0.06)
    F.belt(b, m("leather", "#3e2a1c", 0.5), si)
    N.tube(b, [(math.sin(a) * 0.72, -math.cos(a) * 0.66, 4.08 - 0.10 * math.cos(a)) for a in np.linspace(0, 2 * PI, 30)], 0.12, m("cloth", "#c8503c", 0.9), "Torso", seg=8)
    b.cyl((0, -0.80, 3.80), 0.02, 0.40, m("cloth", "#c8503c", 0.9), "Torso", radius2=0.18, seg=8)
    b.box((1.20, -0.2, 1.82), (0.30, 0.30, 0.46), m("glow", "#ffc060", 0.4, emit=1.0), "Torso", bevel=0.04)
    for z in (1.58, 2.06):
        b.box((1.20, -0.2, z), (0.38, 0.38, 0.08), si, "Torso", bevel=0.02)
    C.hands(b, skin)


def folkb(b, skin, rig=None):
    """Townswoman in a layered dress with star embroidery, a wool shawl and a laced bodice."""
    C.boots(b, "#5a3a28", top=0.6)
    dr, ap, si = m("cloth", "#7a4a86", 0.9), m("canvas", "#dcd2ba", 0.9), m("metal", "#d0c8b0", 0.35, 1.0)
    F.body(b, ap)
    F.skirt(b, "#7a4a86", 2.10, 0.42, x=0.575, y=0.585, flare=0.18, hem="#d0c8b0")
    b.box((0, 0, 2.80), (2.08, 1.12, 1.25), dr, "Torso", bevel=0.08)
    for k in range(4):
        for q in (1, -1):
            b.cyl((0, -0.585, 2.55 + k * 0.22), 0.022, 0.42, ap, "Torso", rot=(0, PI / 2 + 0.42 * q, 0), seg=8)
    b.box((0, 0, 2.18), (2.13, 1.16, 0.22), m("leather", "#5a3a28", 0.5), "Torso", bevel=0.04)
    rnd = random.Random(4)
    for s, _, leg in SIDES:
        for k in range(5):
            C.star(b, (0.52 * s + rnd.uniform(-0.3, 0.3), -0.70 - 0.02 * k, 1.75 - 0.26 * k), 0.09, si, leg)
    F.mantle(b, "#c89a4a", drop=0.52, kind="knit")
    C.hands(b, skin)


def king(b, skin, rig=None):
    """The Eclipse King: cracked black plates with ember light inside, huge curved horns, prison shackles with snapped chains, a ragged cape."""
    F.dark_lord(b, skin, metal="#1c1a26", ember="#ff6a1a", cape="#1a0c1c")
    dk, md, tip, gl, st = m("plain", "#0e0b12", 0.3), m("metal", "#3c3850", 0.36, 1.0), m("glow", "#ff7a20", 0.4, emit=1.2), m("glow", "#ff5a10", 0.4, emit=1.6), m("metal", "#7a7684", 0.45, 1.0)
    for s in (1, -1):
        N.horn(b, [(0.50 * s, 0.05, 4.98), (1.05 * s, 0.12, 5.30), (1.52 * s, 0.10, 5.95), (1.42 * s, -0.05, 6.75), (0.95 * s, -0.22, 7.35)], 0.30, 9, dk, tip, "Head", tip_part=0.22, step=0.22)
        N.horn(b, [(0.58 * s, 0.25, 4.78), (1.00 * s, 0.42, 4.80), (1.32 * s, 0.40, 5.15), (1.36 * s, 0.25, 5.55)], 0.17, 5, dk, tip, "Head", tip_part=0.25)
    b.cyl((0, 0.03, 5.12), 0.73, 0.40, dk, "Head", seg=30, radius2=0.66)                                             # helm band (black iron, no crown)
    b.sphere((0, 0.03, 5.30), 0.67, md, "Head", scale=(1, 1, 0.52), seg=30, cut_below=0.0)
    b.box((0, -0.70, 5.12), (0.24, 0.10, 0.52), md, "Head", bevel=0.03)
    for s in (1, -1):
        b.box((0.71 * s, -0.12, 4.52), (0.10, 0.56, 0.74), md, "Head", bevel=0.04, rot=(0.15, 0, 0))
        b.box((0.62 * s, -0.46, 4.26), (0.12, 0.30, 0.42), dk, "Head", bevel=0.04, rot=(0, 0, 0.5 * s))
    ring = [(math.sin(a) * 0.46, -0.735, 3.42 + math.cos(a) * 0.46) for a in np.linspace(0, 2 * PI, 44)]              # eclipse on the chest
    N.tube(b, ring, 0.055, gl, "Torso", seg=8)
    b.cyl((0, -0.70, 3.42), 0.42, 0.12, dk, "Torso", rot=X90, seg=36)
    for k in range(12):
        a = k * PI / 6
        r1 = 0.78 if k % 3 == 0 else 0.64
        N.tube(b, [(math.sin(a) * 0.52, -0.74, 3.42 + math.cos(a) * 0.52), (math.sin(a) * r1, -0.72, 3.42 + math.cos(a) * r1)], lambda u: 0.045 * (1 - 0.85 * u), gl, "Torso", seg=6)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 2.42), (1.26, 1.26, 0.34), st, arm, bevel=0.06)                                                # shackles
        for q in (-1, 1):
            b.cyl((x + 0.36 * q, -0.64, 2.42), 0.09, 0.08, dk, arm, rot=X90, seg=12)
        links(b, [(x + 0.10 * s, -0.66, 2.36), (x + 0.16 * s, -0.86, 1.95), (x + 0.12 * s, -0.80, 1.35), (x + 0.20 * s, -0.84, 0.95)], st, arm, size=0.24)
        for k in range(4):
            N.horn(b, [(x + 0.42 * s, 0.34 - 0.24 * k, 3.98), (x + 0.86 * s, 0.38 - 0.26 * k, 4.42), (x + (1.02 - 0.05 * k) * s, 0.34 - 0.26 * k, 5.05 - 0.16 * k)], 0.17, 3, dk, tip, arm, tip_part=0.30)


# name: builder, hairstyle, hair colour, streak colour, skin
CAST = dict(boy=(boy, "anime_storm", "#26346e", "#dfe8ff", "#f0c8a0"), mom=(mom, "anime_ghost", "#26346e", "#dfe8ff", "#f0c8a0"), baker=(baker, None, "#8a4a24", None, "#f0c4a0"),
            hunter=(hunter, "anime_wolf", "#5a3a22", None, "#e8bc94"), folka=(folka, "anime_hero", "#6a4a2a", None, "#e8bc94"), folkb=(folkb, "anime_buns", "#8a3a24", None, "#f0c8a4"),
            king=(king, None, "#0a080c", None, "#4a4458"))

if __name__ == "__main__":
    for w in sys.argv[1:] or CAST:
        L.reset()
        fn, st, col, col2, sk = CAST[w]
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        if st:
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#dfe8ff", 0.7), streak=L.mat("streak_main", col2, 0.42) if col2 else None)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(os.path.dirname(__file__), "..", "assets", f"mp_{w}.glb"))
        print("exported mp_" + w, flush=True)
