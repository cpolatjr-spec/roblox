"""The people of "Every Kid Gets a DEMON": a poor mountain town in late autumn. Patched coats, thick knitted collars, little bells on the belts.

Run: .venv/bin/python blender/build_blood_cast.py [names]  -> assets/kp_<name>.glb   (names: see CAST)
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
import build_arena_cast as AR  # noqa: E402
import build_sword_cast  # noqa: E402,F401  (anime_sidebraid)
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
metal = AR.metal


def collar(b, c1, c2=None, r=0.86, rows=3, z=3.96):
    """a thick knitted collar: fat ribs in rings round the neck"""
    for k in range(rows):
        mt = m("knit", c2 if c2 and k == 1 else c1, 0.95)
        t = np.linspace(0, 2 * PI, 60)
        rr = r - 0.07 * k
        Z.tube(b, np.stack([np.sin(t) * rr, -np.cos(t) * rr * 0.74 + 0.02, z + 0.155 * k + 0.03 * np.sin(t * 2 + k)], -1), 0.135, mt, "Torso", seg=10)
        for i in range(44):
            a = 2 * PI * i / 44
            b.sphere((math.sin(a) * (rr + 0.06), -math.cos(a) * (rr + 0.06) * 0.74 + 0.02, z + 0.155 * k + 0.03 * math.sin(a * 2 + k)), 0.082, mt, "Torso", scale=(0.62, 0.62, 1.1), seg=7)


def bells(b, col="#4a3020", z=2.18, n=7, bell="#b8863a"):
    """a belt with little bells"""
    b.box((0, 0, z), (2.16, 1.22, 0.20), m("leather", col, 0.6), "Torso", bevel=0.05)
    for k in range(n):
        x = (k - (n - 1) / 2) * 0.28
        if abs(x) < 0.1:
            b.box((x, -0.64, z), (0.30, 0.07, 0.28), metal(bell), "Torso", bevel=0.04)
            continue
        y = -0.66
        b.cyl((x, y, z - 0.10), 0.022, 0.12, m("leather", col, 0.6), "Torso", seg=6)
        b.sphere((x, y - 0.01, z - 0.22), 0.082, metal(bell), "Torso", seg=12)
        b.box((x, y - 0.075, z - 0.245), (0.09, 0.03, 0.016), m("plain", "#100a06", 0.9), "Torso", bevel=0.0)


def longcoat(b, col, lining, z1=0.62, flare=0.42, hem=None, torn=0.0, op=0.16):
    """the skirts of a long coat, open at the front, half on each leg"""
    for s, _, leg in SIDES:
        def fn(off, s=s):
            def f(u, v):
                a = -PI + (2 * PI - 0.0) * u
                q = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** (-1 / 5)
                k = 1 + flare * v ** 1.2 + 0.05 * v * math.sin(a * 7 + s)
                x = 0.54 * s + math.sin(a) * q * (0.56 + off) * k
                if s * x < op * (0.3 + v) and math.cos(a) > 0:
                    x = s * op * (0.3 + v)
                return (x, -math.cos(a) * q * (0.62 + off) * k, 2.24 + (z1 - 2.24) * v + torn * v * (math.sin(a * 13 + s) + math.sin(a * 29)) * 0.5)
            return f
        F.sheet(b, fn(0), 56, 12, m("cloth", col, 0.9), leg, th=0.06)
        F.sheet(b, fn(-0.05), 56, 12, m("cloth", lining, 0.9), leg, th=0.03)
        if hem:
            g = fn(0.03)
            F.sheet(b, lambda u, v, g=g: g(u, 0.91 + 0.06 * v), 56, 2, m("cloth", hem, 0.8), leg, th=0.05)


def theo(b, skin, rig=None):
    """Theo: an old yellow raincoat that was somebody else's, patched with sailcloth, a thick brown collar, boots that don't match."""
    C.raincoat(b, skin, main="#c8901c", pants="#3a3230", boot="#5a2c1e")
    collar(b, "#7a4a30", "#a8784a", rows=2, r=0.84)
    bells(b, n=5)
    AR.patch(b, (-0.58, -0.66, 3.16), 0.44, "#5a6a5c", rot=0.14)
    AR.patch(b, (0.52, 0.61, 3.10), 0.56, "#8a4a30", rot=-0.2, out=1)
    AR.patch(b, (0.62, -0.63, 1.62), 0.40, "#6a5a7a", bone="LeftLeg", rot=0.2)
    AR.patch(b, (-1.5, -0.60, 3.10), 0.38, "#8a4a30", bone="RightArm", rot=-0.1)


def ollie(b, skin, rig=None):
    """Ollie: round and soft, a rust-brown duffle coat, a knitted hat with ear flaps that his mother made."""
    C.toggle_coat(b, skin, main="#7a3f24", pants="#3c3428", boot="#3a2418", lining="#c8b898")
    b.sphere((0, -0.20, 2.62), 1.02, m("canvas", "#7a3f24", 0.95), "Torso", scale=(1.0, 0.56, 0.72), seg=28)
    collar(b, "#c8a050", "#8a5a2c", rows=2, r=0.88)
    hk, h2 = m("knit", "#4a6a58", 0.95), m("knit", "#c8a050", 0.95)
    b.sphere((0, 0.05, 5.02), 0.80, hk, "Head", scale=(1.02, 1.03, 0.80), cut_below=0.02, seg=32)
    t = np.linspace(0, 2 * PI, 50)
    for k in range(2):
        Z.tube(b, np.stack([np.sin(t) * 0.82, -np.cos(t) * 0.83 + 0.05, 5.04 + 0.13 * k + 0 * t], -1), 0.085, (h2, hk)[k], "Head", seg=8)
    for s in (1, -1):
        b.box((0.74 * s, 0.05, 4.70), (0.14, 0.52, 0.62), hk, "Head", bevel=0.06)
        Z.tube(b, [(0.76 * s, 0.05, 4.42), (0.80 * s, -0.10, 4.10), (0.72 * s, -0.42, 3.72)], 0.045, h2, "Head", seg=7)
        b.sphere((0.72 * s, -0.44, 3.62), 0.11, h2, "Head", seg=10)
    b.sphere((0, 0.05, 5.74), 0.19, h2, "Head", seg=14)


def dante(b, skin, rig=None):
    """Dante: a long dark red coat with a high collar, black underneath, silver clasps, one glove."""
    re, bk, si = "#5c1018", "#17141a", "#a8aab4"
    mt = m("cloth", re, 0.85)
    b.box((0, 0, 3.0), (2.0, 1.04, 2.0), m("cloth", bk, 0.85), "Torso", bevel=0.10, seg=4)
    for s in (1, -1):
        b.box((0.66 * s, 0, 3.0), (0.82, 1.20, 2.02), mt, "Torso", bevel=0.10, seg=4)
        b.box((0.36 * s, -0.63, 3.42), (0.26, 0.07, 1.10), m("cloth", shade(re, 1.5), 0.8), "Torso", bevel=0.03, rot=(0, 0.20 * s, 0), seg=2)
        b.box((0.60 * s, -0.20, 4.18), (0.14, 0.86, 0.56), mt, "Torso", bevel=0.05, rot=(0.0, 0.22 * s, 0.25 * s))
    b.box((0, 0.48, 4.22), (1.30, 0.13, 0.66), mt, "Torso", bevel=0.05, rot=(-0.14, 0, 0))
    b.box((0, 0.57, 3.0), (1.9, 0.08, 1.96), mt, "Torso", bevel=0.03)
    for k in range(3):
        z = 2.52 + 0.34 * k
        b.box((0, -0.64, z), (0.62, 0.05, 0.05), metal(si), "Torso", bevel=0.01)
        for s in (1, -1):
            b.sphere((0.33 * s, -0.66, z), 0.085, metal(si), "Torso", scale=(1, 0.5, 1), seg=12)
    longcoat(b, re, "#1c1018", z1=0.52, flare=0.50, hem="#2a080c", torn=0.05)
    C.trousers(b, bk, "cloth")
    C.boots(b, "#141014", trim="#3a3038", top=1.1)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.10), (1.08, 1.09, 1.84), mt, arm, bevel=0.13, seg=4)
        C.folds(b, mt, arm, x, (2.72, 2.90), 0.92, y=-0.53)
        b.box((x, 0, 2.36), (1.20, 1.21, 0.34), m("cloth", shade(re, 0.6), 0.85), arm, bevel=0.06)
        for k in range(2):
            b.sphere((x + 0.61 * s, 0.18 - 0.36 * k, 2.36), 0.07, metal(si), arm, seg=10)
        b.box((x, 0, 3.96), (1.14, 1.15, 0.16), m("cloth", shade(re, 0.6), 0.85), arm, bevel=0.05)
    bells(b, "#1c1418", n=5, bell=si)
    b.box((-1.5, 0, 2.08), (0.98, 0.98, 0.26), m("leather", "#1a1418", 0.5), "RightArm", bevel=0.08)
    C.hands(b, skin)


def runner(b, skin, rig=None):
    """The girl who is faster than the wind: everything she wears has faded to grey, straps and wraps, one red ribbon she cannot see."""
    g1, g2, g3 = "#7c8288", "#4c5258", "#b4b8ba"
    AR.shirt(b, g3, skin, "canvas", cuff=g2)
    AR.quilt(b, g1)
    AR.legs(b, g2, "#34363a", wraps=g3, h=0.7)
    collar(b, g3, g1, rows=2, r=0.82)
    bells(b, "#2c2e32", n=5, bell="#9a9ca0")
    F.skirt(b, g1, 2.2, 1.36, x=0.55, y=0.58, flare=0.22)
    AR.patch(b, (0.56, -0.66, 2.66), 0.36, g2, rot=0.15, thread="#d8d8d8")
    for k in range(6):
        b.box((1.5, 0, 2.30 + 0.13 * k), (1.10, 1.11, 0.09), m("canvas", (g3, g1)[k % 2], 0.95), "LeftArm", bevel=0.03, rot=(0.08 * (-1) ** k, 0.05, 0), seg=2)
    re = m("cloth", "#b81c22", 0.8)
    b.box((-1.5, 0, 2.86), (1.12, 1.13, 0.16), re, "RightArm", bevel=0.04)
    for q in (1, -1):
        Z.tube(b, [(-2.06, 0.0, 2.86), (-2.22, 0.14 * q + 0.1, 2.70), (-2.30, 0.30 * q + 0.3, 2.30 + 0.1 * q)], lambda u: 0.07 + 0.05 * u, re, "RightArm", seg=7, flat=0.3)
    C.hands(b, skin)


def fist(b, skin, rig=None):
    """The boy with the lightning fists: a smith's son. Leather apron, sleeves torn off, chains and rags round his hands, burned at the edges."""
    le, sh = "#5a3a28", "#3c4a5a"
    b.box((0, 0, 3.0), (2.04, 1.06, 2.0), m("cloth", sh, 0.9), "Torso", bevel=0.10, seg=4)
    b.box((0, -0.58, 2.92), (1.56, 0.10, 1.70), m("leather", le, 0.6), "Torso", bevel=0.04)
    AR.strap(b, (0.62, 3.70), (0.72, 4.02), le, buckle=False)
    AR.strap(b, (-0.62, 3.70), (-0.72, 4.02), le, buckle=False)
    b.box((0, -0.64, 2.52), (0.80, 0.08, 0.50), m("leather", shade(le, 0.75), 0.6), "Torso", bevel=0.03)
    AR.spoon(b, (0.16, -0.72, 2.5), (0.1, 0, 1), 0.62, metal("#8a8c94"), bowl=0.09)
    AR.legs(b, "#2e2c34", "#2a1c16", kind="canvas")
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.72), (1.10, 1.10, 0.62), m("cloth", sh, 0.9), arm, bevel=0.12, seg=4)
        for k in range(9):
            b.box((x + (k - 4) * 0.115, -0.54, 3.38 - 0.05 * (k % 3)), (0.10, 0.03, 0.16), m("cloth", sh, 0.9), arm, bevel=0.005, rot=(0, 0.3 * (-1) ** k, 0), seg=1)
        b.box((x, 0, 3.02), (0.94, 0.94, 1.10), skin, arm, bevel=0.1)
        for k in range(7):
            b.box((x, 0, 1.98 + 0.13 * k), (1.06 + 0.02 * (k % 2), 1.07, 0.12), m("canvas", ("#c8b898", "#a89878", "#4a4038")[(k * 2 + (s > 0)) % 3], 0.95), arm, bevel=0.04, rot=(0.10 * (-1) ** k, 0.07 * (-1) ** k, 0), seg=2)
        t = np.linspace(0, 2 * PI, 15)[:-1]
        for i, a in enumerate(t):                                                               # a chain round the forearm
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6) * 0.60
            b.sphere((x + math.cos(a) * q, math.sin(a) * q, 2.66 + 0.10 * math.sin(a * 2)), 0.095, metal("#7c8088", 0.35), arm, scale=(1, 1, 0.6) if i % 2 else (0.6, 0.6, 1.1), seg=8)
        b.box((0.5 * s, -0.56, 1.50), (0.84, 0.08, 1.00), m("leather", le, 0.6), leg, bevel=0.03)
        b.box((x, 0, 1.94), (0.90, 0.90, 0.16), skin, arm, bevel=0.06)
    collar(b, "#8a3424", "#c8863c", rows=2, r=0.84)
    bells(b, n=5)


def mayor(b, skin, rig=None):
    """The mayor: nine years awake. A dark green coat with a fur collar, the chain of his office, a tall hat, a pocket watch that stands still."""
    gr, bk, go = "#26382e", "#1a1a1e", "#c8963c"
    mt = m("cloth", gr, 0.85)
    b.box((0, 0, 3.0), (2.10, 1.16, 2.0), mt, "Torso", bevel=0.12, seg=4)
    b.box((0, -0.59, 3.20), (0.72, 0.07, 1.50), m("cloth", "#6a2a30", 0.8), "Torso", bevel=0.03)
    b.box((0, -0.62, 3.78), (0.42, 0.07, 0.40), m("cloth", "#d8d0c0", 0.9), "Torso", bevel=0.03)
    for k in range(4):
        b.sphere((0, -0.65, 2.66 + 0.26 * k), 0.058, metal(go), "Torso", scale=(1, 0.5, 1), seg=10)
    longcoat(b, gr, "#4a2226", z1=0.50, flare=0.34, hem="#16221c")
    C.trousers(b, bk, "cloth")
    C.boots(b, "#1c1412", top=0.9)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 3.10), (1.08, 1.09, 1.84), mt, arm, bevel=0.13, seg=4)
        C.folds(b, mt, arm, 1.5 * s, (2.72, 2.90), 0.92, y=-0.53)
        b.box((1.5 * s, 0, 2.36), (1.18, 1.19, 0.34), m("cloth", "#16221c", 0.85), arm, bevel=0.06)
        for k in range(3):
            b.sphere((1.5 * s + 0.60 * s, 0.22 - 0.22 * k, 2.36), 0.055, metal(go), arm, seg=10)
    P = [(math.sin(a) * 0.88, -math.cos(a) * 0.68 + 0.06, 4.00 + 0.07 * (1 - math.cos(a))) for a in np.linspace(0, 2 * PI, 80, endpoint=False)]
    N = [(math.sin(a), -math.cos(a), 0.5) for a in np.linspace(0, 2 * PI, 80, endpoint=False)]
    b.fur = [("Torso", C.fur([(x, -y, z) for x, y, z in P], [(x, -y, z) for x, y, z in N], 0.30), "#6a5240")]
    for k in range(17):                                                                            # the chain of office
        u = (k - 8) / 8
        x, z = u * 0.72, 3.74 - 0.66 * (1 - u * u)
        b.cyl((x, -0.66 - 0.03 * (1 - u * u), z), 0.085, 0.05, metal(go), "Torso", rot=(PI / 2, 0, 0), seg=14)
    b.cyl((0, -0.72, 2.90), 0.20, 0.07, metal(go), "Torso", rot=(PI / 2, 0, 0), seg=24)
    b.cyl((0, -0.76, 2.90), 0.14, 0.03, m("gloss", "#efe6d0", 0.2), "Torso", rot=(PI / 2, 0, 0), seg=24)
    hat = m("cloth", "#1c1e20", 0.7)
    b.cyl((0, 0.02, 5.16), 1.06, 0.09, hat, "Head", seg=44)
    b.cyl((0, 0.05, 5.76), 0.68, 1.18, hat, "Head", radius2=0.76, seg=44)
    b.cyl((0, 0.03, 5.34), 0.705, 0.24, m("cloth", "#6a2a30", 0.8), "Head", seg=44)
    C.hands(b, skin)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "theo": (theo, "anime_sandstorm", "#6e2c18", None, "#eeb890"), "ollie": (ollie, "anime_crop", "#4a3220", None, "#f0c09a"), "dante": (dante, "anime_ghost", "#b8bcc8", "#e8ecf4", "#e8c0a4"),
    "runner": (runner, "anime_twintails", "#1e1c22", None, "#c08a64"), "fist": (fist, "anime_bolt", "#22283a", "#58c8f0", "#a86a48"), "mayor": (mayor, "anime_crop", "#8a8a90", None, "#dcb496"),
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
        H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#8a2420", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"kp_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
