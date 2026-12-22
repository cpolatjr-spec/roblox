"""The cast of "In This Town, Never Fight a LEVEL 0": the sweeper boy, Voss, his mom, the baker, villagers, champions,
the goblin, the frost ogre, a horse, the violet dragon (head + wing), and the props (broom, rusty sword, hammer, ice club).

Run: .venv/bin/python blender/build_zero_cast.py [names]   -> assets/z_<name>.glb
Bodies have the usual rig. gobhead / ogrehead: sculpted head with a DragonJaw child (shared/beast.js).
Hand props: grip at the origin, pointing up.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import build_beasts as BB  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import neon as N  # noqa: E402
import samurai as Z  # noqa: E402
import sculpt as S  # noqa: E402
from clothes import SIDES, X90, m, shade  # noqa: E402

PI = math.pi
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
A = np.array


# ---------- people ----------
def patch(b, x, y, z, w, h, col, bone, rot=0.0):
    """Sewn-on patch with visible stitches."""
    b.box((x, y, z), (w, 0.05, h), m("cloth", col, 0.9), bone, bevel=0.012, rot=(0, rot, 0))
    st = m("cloth", "#e8dcc0", 0.8)
    for q in (1, -1):
        for a, c in (((-w / 2 + .03, q * (h / 2 - .035)), (w / 2 - .03, q * (h / 2 - .035))), ((q * (w / 2 - .035), -h / 2 + .03), (q * (w / 2 - .035), h / 2 - .03))):
            r = lambda p: (x + p[0] * math.cos(rot) + p[1] * math.sin(rot), y - 0.035, z - p[0] * math.sin(rot) + p[1] * math.cos(rot))
            C.stitches(b, r(a), r(c), st, bone, 5, 0.013)


def boy(b, skin, rig=None):
    """Level 0: a skinny sweeper in a too-big linen shirt, patched vest and trousers, rope belt with a brush, red neckerchief."""
    li, ld, ve, tr = m("canvas", "#d8ccb0", 0.9), m("canvas", "#b8a888", 0.9), m("cloth", "#3f6276", 0.9), m("canvas", "#6b5236", 0.9)
    dk, ro, bo, re = m("cloth", "#2c4656", 0.9), m("canvas", "#c8a468", 0.8), m("leather", "#5a3a22", 0.6), m("cloth", "#c8322c", 0.85)
    b.box((0, 0, 3.02), (1.66, 0.86, 1.96), li, "Torso", bevel=0.10, seg=4)
    for s in (1, -1):                                                                   # open vest, stitched edges
        b.box((0.60 * s, -0.02, 3.18), (0.50, 0.98, 1.50), ve, "Torso", bevel=0.05)
        b.box((0.36 * s, -0.50, 3.18), (0.06, 0.05, 1.44), dk, "Torso", bevel=0.015)
        C.stitches(b, (0.45 * s, -0.515, 2.50), (0.45 * s, -0.515, 3.86), ro, "Torso", 12, 0.014)
        for k in range(3):
            C.button(b, 0.36 * s, -0.53, 2.72 + 0.42 * k, m("wood", "#8a5a30", 0.5), r=0.055)
    b.box((0, 0.42, 3.18), (1.60, 0.16, 1.50), ve, "Torso", bevel=0.05)
    patch(b, 0.62, -0.525, 2.80, 0.32, 0.30, "#b87a3c", "Torso", 0.12)
    b.box((0.0, 0.52, 3.3), (0.6, 0.05, 0.5), m("cloth", "#7a4a5c", 0.9), "Torso", bevel=0.01, rot=(0, 0.1, 0))
    for k in range(4):                                                                  # shirt lacing
        b.cyl((0, -0.445, 3.32 + 0.13 * k), 0.018, 0.24, bo, "Torso", rot=(0, PI / 2 + 0.5 * (-1) ** k, 0), seg=6)
    for z in (2.16, 2.28):                                                              # rope belt with a knot
        b.box((0, 0, z), (1.76, 0.96, 0.10), ro, "Torso", bevel=0.045)
    b.sphere((0.24, -0.52, 2.22), 0.13, ro, "Torso", seg=12)
    for q in (0, 1):
        Z.tube(b, [(0.24, -0.54, 2.2), (0.26 + 0.12 * q, -0.60, 2.0), (0.22 + 0.2 * q, -0.60, 1.72 + 0.12 * q)], 0.042, ro, "Torso", seg=7)
    b.box((-0.62, -0.56, 1.98), (0.34, 0.14, 0.20), m("wood", "#a87440", 0.6), "Torso", bevel=0.04)       # hand brush
    for k in range(5):
        b.box((-0.74 + 0.06 * k, -0.56, 1.80), (0.045, 0.11, 0.22), m("canvas", "#d8b870", 0.9), "Torso", bevel=0.01)
    b.box((0.80, -0.30, 1.86), (0.10, 0.34, 0.62), m("cloth", "#c8c0b4", 0.9), "Torso", bevel=0.03, rot=(0.05, 0, 0.1))  # cleaning rag
    for s, arm, leg in SIDES:
        x = 1.36 * s
        b.box((x, 0, 3.44), (0.80, 0.82, 1.12), li, arm, bevel=0.14, seg=4)
        C.folds(b, li, arm, x, (3.12, 3.30, 3.6), 0.70, y=-0.40)
        b.box((x, 0, 2.93), (0.88, 0.90, 0.24), ld, arm, bevel=0.07)                    # rolled-up sleeve
        b.box((x, 0, 2.46), (0.60, 0.62, 0.92), skin, arm, bevel=0.10, seg=4)
        b.box((x, 0, 2.10), (0.70, 0.72, 0.34), skin, arm, bevel=0.10)
        q = 0.44 * s
        b.box((q, 0, 1.32), (0.80, 0.84, 1.40), tr, leg, bevel=0.08)
        C.folds(b, tr, leg, q, (0.86, 1.02), 0.66, y=-0.42)
        b.box((q, 0, 0.64), (0.88, 0.92, 0.20), m("canvas", "#54402a", 0.9), leg, bevel=0.05)
        b.box((q, -0.02, 0.34), (0.72, 0.80, 0.62), bo, leg, bevel=0.08)
        b.sphere((q, -0.34, 0.24), 0.40, bo, leg, scale=(1.0, 0.72, 0.60), seg=20)
        b.box((q, -0.10, 0.06), (0.84, 1.06, 0.12), m("plain", "#2a1c12", 0.8), leg, bevel=0.03)
        for k in range(3):
            b.cyl((q, -0.45 + 0.06 * k, 0.40 + 0.11 * k), 0.022, 0.40, ro, leg, rot=(0, PI / 2 + 0.3 * (-1) ** k, 0), seg=6)
    patch(b, 0.46, -0.445, 1.22, 0.42, 0.38, "#8a3a34", "LeftLeg", -0.1)
    patch(b, -0.42, -0.445, 1.52, 0.34, 0.30, "#5a7a4c", "RightLeg", 0.14)

    def ker(u, v):                                                                      # neckerchief
        a = 2 * PI * u
        return (math.sin(a) * (0.60 + 0.16 * v), -math.cos(a) * (0.52 + 0.14 * v), 4.10 - 0.22 * v - 0.30 * v * max(0, math.cos(a)) ** 3)
    F.sheet(b, ker, 40, 6, re, "Torso", th=0.06)
    b.sphere((0, -0.66, 3.74), 0.11, re, "Torso", seg=12)
    for q in (1, -1):
        b.box((0.13 * q, -0.68, 3.58), (0.15, 0.05, 0.34), re, "Torso", bevel=0.02, rot=(0, -0.45 * q, 0))
    b.box((-0.40, -0.61, 4.60), (0.32, 0.05, 0.11), m("cloth", "#e8dcc4", 0.9), "Head", bevel=0.015, rot=(0, 0.15, 0.45))  # plaster on the cheek


def voss(b, skin, rig=None):
    """The champion, level 999: golden plate, crimson cape with fur, lion-sized shoulders with ruby spikes, a sun on the chest."""
    keep, F.sword = F.sword, lambda *a, **k: None
    F.knight(b, skin, steel="#e2a83a", gold="#fff0c4", cape="#a4161e", cloth="#8a1018")
    F.sword = keep
    go, wh, ru = m("metal", "#e2a83a", 0.34, 1.0), m("metal", "#fff0c4", 0.3, 1.0), m("glow", "#ff3040", 0.3, emit=1.0)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.sphere((x + 0.12 * s, 0, 3.98), 0.92, go, arm, scale=(1.0, 0.98, 0.62), seg=36, cut_below=0.0, rot=(0, 0.18 * s, 0))
        for k in range(5):                                                              # crown of spikes on the shoulder
            a = (k - 2) * 0.42
            b.cyl((x + 0.55 * s, math.sin(a) * 0.62, 4.42), 0.13, 0.85 - 0.1 * abs(k - 2), wh, arm, radius2=0.005, seg=8, rot=(-a * 0.6, 0.55 * s, 0))
        b.sphere((x, -0.80, 4.16), 0.17, ru, arm, scale=(1, 0.6, 1), seg=16)
        b.cyl((x, -0.76, 4.16), 0.24, 0.10, wh, arm, rot=X90, seg=20)
        b.sphere((0.5 * s, -0.68, 1.24), 0.09, ru, leg, scale=(1, 0.6, 1), seg=12)
        b.box((x, 0, 2.62), (1.18, 1.18, 0.44), go, arm, bevel=0.09)
        b.sphere((x, -0.60, 2.62), 0.12, ru, arm, scale=(1, 0.5, 1), seg=12)
    b.sphere((0, -0.76, 3.32), 0.16, ru, "Torso", scale=(1, 0.6, 1), seg=18)
    aa = np.linspace(0, 2 * PI, 90, endpoint=False)
    b.fur = [("Torso", C.fur([(math.sin(a) * 1.12, math.cos(a) * 0.72 + 0.10, 4.12) for a in aa], [(math.sin(a), math.cos(a), 0.55) for a in aa], 0.30), "#efe6d6")]


def vossplain(b, skin, rig=None):
    """Voss without his level: a simple shirt, braces and rolled trousers."""
    li, br = m("canvas", "#cbb894", 0.9), m("leather", "#6a4022", 0.6)
    C.trousers(b, "#4c4a58", "canvas", z0=0.9, patch="#8a3a34")
    C.boots(b, "#6a4426", trim="#8a5c34", top=0.92)
    F.body(b, li)
    for s, arm, _ in SIDES:
        b.box((0.52 * s, 0, 3.05), (0.17, 1.10, 1.94), br, "Torso", bevel=0.03)
        b.cyl((0.52 * s, -0.57, 2.34), 0.08, 0.05, m("metal", "#c89a48", 0.4, 1.0), "Torso", rot=X90, seg=16)
        b.box((1.5 * s, 0, 2.48), (0.92, 0.94, 0.44), skin, arm, bevel=0.08)
        b.box((1.5 * s, 0, 2.74), (1.08, 1.08, 0.24), m("canvas", "#ab9874", 0.9), arm, bevel=0.07)
    for k in range(4):
        b.cyl((0, -0.54, 3.36 + 0.14 * k), 0.02, 0.28, br, "Torso", rot=(0, PI / 2 + 0.5 * (-1) ** k, 0), seg=6)
    F.belt(b, m("leather", "#3c2616", 0.6), m("metal", "#b88a40", 0.4, 1.0), pouches=False)
    patch(b, 0.0, -0.545, 2.72, 0.40, 0.36, "#a04a3a", "Torso", 0.1)
    C.hands(b, skin)


def dress(b, skin, main, under, apron, shawl, trim):
    ma, un, ap = m("cloth", main, 0.9), m("cloth", under, 0.9), m("canvas", apron, 0.9)
    C.boots(b, "#4a2e1c", top=0.6)
    F.body(b, un)
    b.box((0, 0, 2.98), (2.07, 1.09, 1.42), ma, "Torso", bevel=0.08)
    F.skirt(b, under, 2.05, 0.40, flare=0.20)
    F.skirt(b, main, 2.10, 0.62, x=0.575, y=0.60, flare=0.24)
    F.sheet(b, lambda u, v: ((2 * u - 1) * (0.72 + 0.14 * v), -0.72 - 0.16 * v + 0.03 * math.sin(u * 17) * v, 2.20 - 1.36 * v), 26, 10, ap, "Torso", th=0.05)
    b.box((0, -0.57, 2.86), (1.04, 0.07, 1.10), ap, "Torso", bevel=0.03)
    for k in range(7):                                                                  # embroidered hem of the bib
        Z.blossom(b, (-0.42 + 0.14 * k, -0.62, 3.32), 0.062, m("cloth", trim, 0.8), m("cloth", "#f0d060", 0.8), "Torso", a0=k)
    b.box((0, 0, 2.18), (2.14, 1.18, 0.20), m("cloth", trim, 0.85), "Torso", bevel=0.05)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.66), (1.09, 1.09, 0.28), ap, arm, bevel=0.08)
        b.box((1.5 * s, 0, 2.38), (0.90, 0.92, 0.40), skin, arm, bevel=0.07)
    F.mantle(b, shawl, x=1.08, y=0.68, drop=0.56)
    b.sphere((0, -0.80, 3.72), 0.10, m("metal", "#d8a848", 0.35, 1.0), "Torso", scale=(1, 0.6, 1), seg=14)
    C.hands(b, skin)


def mom(b, skin, rig=None):
    dress(b, skin, "#8a4a5c", "#d8c8a8", "#e4dac4", "#4a6a72", "#c8783a")


def baker(b, skin, rig=None):
    """The baker: striped shirt, floury apron, rolled sleeves, a tall soft hat and a rolling pin in the belt."""
    wh, sh, st = m("canvas", "#dcd4c4", 0.9), m("cloth", "#b8683c", 0.9), m("cloth", "#e8d0a8", 0.9)
    C.trousers(b, "#4a5260", "canvas", z0=0.9)
    C.boots(b, "#5a3c26", top=0.9)
    F.body(b, sh)
    for k in range(6):
        b.box((0, 0, 2.30 + 0.30 * k), (2.05, 1.07, 0.10), st, "Torso", bevel=0.02)
    b.sphere((0, -0.28, 2.80), 0.92, wh, "Torso", scale=(0.98, 0.56, 0.86), seg=34)      # belly under the apron
    b.box((0, -0.56, 3.44), (1.10, 0.10, 0.76), wh, "Torso", bevel=0.04)
    F.sheet(b, lambda u, v: ((2 * u - 1) * (0.88 + 0.10 * v), -0.70 - 0.12 * v + 0.03 * math.sin(u * 16) * v, 2.44 - 1.5 * v), 26, 10, wh, "Torso", th=0.06)
    for s, arm, _ in SIDES:
        b.box((0.44 * s, -0.02, 3.66), (0.14, 1.16, 0.72), wh, "Torso", bevel=0.03)
        b.box((1.5 * s, 0, 2.90), (1.09, 1.09, 0.26), st, arm, bevel=0.08)
        b.box((1.5 * s, 0, 2.52), (0.90, 0.92, 0.60), skin, arm, bevel=0.08)
    F.belt(b, m("leather", "#5a3820", 0.6), m("metal", "#c89a48", 0.4, 1.0), z=2.30, pouches=False)
    b.cyl((0.78, -0.78, 2.28), 0.13, 1.0, m("wood", "#d0a068", 0.6), "Torso", rot=(0, 0.35, 0), seg=16)
    for z, x in ((1.72, 0.59), (2.84, 0.97)):
        b.cyl((x, -0.78, z), 0.06, 0.24, m("wood", "#8a5a30", 0.6), "Torso", rot=(0, 0.35, 0), seg=10)
    b.cyl((0, 0.02, 5.52), 0.74, 0.40, wh, "Head", seg=34)                                # hat
    for k in range(9):
        a = 2 * PI * k / 9
        b.sphere((math.sin(a) * 0.46, 0.02 + math.cos(a) * 0.46, 5.98), 0.44, wh, "Head", seg=18)
    b.sphere((0, 0.02, 6.14), 0.56, wh, "Head", seg=22)
    C.hands(b, skin)


def villa(b, skin, rig=None):
    """Townsman: belted tunic with a hood lying on the shoulders, wool leggings."""
    C.trousers(b, "#4e4438", "canvas", z0=0.9)
    C.boots(b, "#5a3c24", trim="#7a5634", top=0.9)
    F.body(b, m("cloth", "#3f7a5a", 0.9))
    F.skirt(b, "#3f7a5a", 2.02, 1.20, flare=0.14)
    F.mantle(b, "#c88a3c", drop=0.50)
    F.belt(b, m("leather", "#4a2e1c", 0.6), m("metal", "#b89048", 0.4, 1.0))
    F.bracers(b, m("leather", "#6a4428", 0.6), m("leather", "#4a2e1c", 0.6))
    C.hands(b, skin)


def villb(b, skin, rig=None):
    dress(b, skin, "#4a6aa0", "#d8ccb0", "#e0d8c8", "#c8a04c", "#b84a5a")


def champ(kind):
    """The town's champions: kits of fantasy.py in this film's own colours."""
    fn, kw = dict(steelk=(F.knight, dict(steel="#8fa4c0", gold="#48c8e8", cape="#1c4c78", cloth="#2470a0")), elf=(F.elf, dict(main="#d8e8d0", under="#3c8a5c", cape="#58a070")),
                  dwarf=(F.dwarf, dict(bronze="#c87838", cloth="#3c4a7a", beard="#e08a3a")), witch=(F.sorceress, dict(main="#6a2a5c", inner="#e8a040", gem="#ffd060")))[kind]

    def f(b, skin, rig=None):
        fn(b, skin, **kw)
    return f


# name: outfit, hairstyle, hair colour, streak, skin, hair scale
CAST = dict(boy=(boy, "anime_hero", "#c9d2de", None, "#f0c8a4", 1.0), voss=(voss, "anime_storm", "#f0a020", "#fff0b0", "#e8b48c", 1.55), vossplain=(vossplain, "anime_storm", "#f0a020", "#fff0b0", "#e8b48c", 1.55),
            mom=(mom, "anime_bob", "#8a4426", None, "#f0c8a4", 1.0), baker=(baker, "anime_hero", "#5a3420", None, "#d8a47c", 0.96), villa=(villa, "anime_wolf", "#3a2a22", None, "#e8bc94", 1.0),
            villb=(villb, "anime_hime", "#c88a3c", None, "#f0c8a4", 1.0), steelk=(champ("steelk"), "anime_shadow", "#2c4a86", "#80d8f0", "#e0b088", 1.05), elf=(champ("elf"), "anime_hime", "#e8dca0", None, "#f0d0b0", 1.0),
            dwarf=(champ("dwarf"), "anime_topknot", "#e08a3a", None, "#dca882", 1.0), witch=(champ("witch"), "anime_twintails", "#e05a50", None, "#a8704c", 1.0))


# ---------- sculpted heads ----------
def beast(name, field, lip, eye, eye_r, hinge, lo, hi, res, paint, eye_col, more, mouth_w=0.46, gap=0.07, jaw_z=-0.80, pores=0.05):
    """A humanoid monster head from one distance field: cut into skull and jaw along lip(s), painted, with eyes."""
    L.reset()
    hide, eyem = L.mat("beast_hide", "#ffffff", 0.5), L.mat("eye_slit", eye_col, 0.05)

    def cut(q, g):
        return np.maximum(np.maximum(np.abs(q[..., 2] - lip(q[..., 0])) - g, q[..., 0] - mouth_w), 0.12 - q[..., 1])

    def skull(p):
        q = S.mirror(p)
        d = S.smax(field(q), -cut(q, gap), 0.02)
        return S.smax(d, np.where(q[..., 1] > 0.05, lip(q[..., 0]) - q[..., 2], jaw_z - q[..., 2]), 0.015)

    def jaw(p):
        q = S.mirror(p)
        d = S.smax(field(q), -cut(q, gap), 0.02)
        return S.smax(S.smax(d, q[..., 2] - lip(q[..., 0]), 0.015), 0.04 - q[..., 1], 0.02)

    def mesh(nm, fl, l, h, seed, **k):
        v, f = S.polygonise(fl, l, h, res)
        n = S.field_normals(fl, v)
        ao = S.cavity(fl, v, n)
        q = S.mirror(v)
        e, _, _ = S.scales(v, np.full(len(v), pores), seed)
        de = np.linalg.norm(q - eye, axis=1) - eye_r
        ins = S.ss(0.05, 0.0, np.maximum(np.abs(v[:, 2] - lip(q[:, 0])) - gap * 0.85, 0)) * (q[:, 0] < mouth_w + 0.02) * S.ss(0.10, 0.16, v[:, 1]) * S.ss(0.04, -0.02, fl(v + n * 0.0) + 0.0)
        ins = ins * S.ss(0.0, -0.05, field(q))                                             # only surfaces cut into the head are inside the mouth
        v2 = v + n * (0.006 * S.ss(0, 0.4, e) * np.clip((de - 0.02) / 0.05, 0, 1) * (1 - ins) + 0.006 * S.noise3(v, 9, 5))[:, None]
        f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
        mix = lambda c, col, t: c * (1 - np.clip(t, 0, 1)[:, None]) + S.lin(col) * np.clip(t, 0, 1)[:, None]
        c = paint(v, q, mix)
        c = mix(c, "#120a08", 0.85 * np.exp(-((de - 0.02) / 0.045) ** 2))
        c = mix(c, "#4a0c14", ins)
        c = c * (ao ** 1.2 * (0.72 + 0.28 * S.ss(0, 0.3, e)))[:, None] * (1 + 0.12 * S.noise3(v, 30, 9))[:, None]
        ob = S.add_mesh(nm, v2, f, hide, c, normals=S.mesh_normals(v2, f), **k)
        print(name, nm, len(v), "vertices")
        return ob
    head = mesh("Skull", skull, lo, hi, 1)
    jw = mesh("DragonJaw", jaw, (-1.0, -0.1, jaw_z - 0.45), (1.0, hi[1], 0.12), 2, parent=head, origin=hinge)
    more(head, jw)
    for s in (1, -1):
        S.eyeball(f"Eye{s}", eye * [s, 1, 1], eye_r, (0.06 * s, 1.0, -0.02), eyem, parent=head)
    L.export_glb(os.path.join(OUT, f"z_{name}.glb"))


def lids(q, d, eye, r, open_up, open_dn, slant):
    """Eyelids around an eyeball: a rim, an almond opening (slant > 0 = angry), and room for the ball itself."""
    rr = np.linalg.norm(q - eye, axis=-1)
    d = S.smin(d, rr - (r + 0.03), 0.03)
    s, z = q[..., 0] - eye[0], q[..., 2] - eye[2]
    c, k = math.cos(slant), math.sin(slant)
    u, v = s * c + z * k, z * c - s * k
    al = np.hypot(u / (r * 0.98), v / np.where(v > 0, open_up, open_dn))
    d = S.smax(d, np.minimum((1 - al) * 0.05, (q[..., 1] - eye[1]) * 0.8), 0.012)
    return np.maximum(d, -(rr - r - 0.003))


def gobhead():
    eye, r = A([0.29, 0.50, 0.14]), 0.185
    lip = lambda s: -0.36 + 0.34 * s * s

    def field(q):
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0.0, 0.12), (0.72, 0.64, 0.56))
        d = S.smin(d, S.ell(q, (0.16, 0.22, -0.38), (0.36, 0.40, 0.26)), 0.16)
        d = S.smin(d, S.cap(q, (0, 0.50, -0.60), (0, 0.66, -0.70), 0.15, 0.08), 0.10)                       # pointed chin
        d = S.smin(d, S.cap(q, (0.30, 0.58, -0.12), (0.60, 0.30, 0.0), 0.11, 0.08), 0.08)
        d = S.smax(d, -S.ell(q, (0.29, 0.78, 0.13), (0.23, 0.20, 0.20)), 0.05)
        d = S.smin(d, S.cap(q, (0.08, 0.68, 0.26), (0.56, 0.44, 0.46), 0.075, 0.085), 0.05)                 # brow
        d = S.smin(d, S.cap(q, (0, 0.62, 0.16), (0, 1.14, -0.12), 0.085, 0.105), 0.06)                       # long nose
        d = S.smin(d, S.ell(q, (0.09, 1.02, -0.13), (0.075, 0.10, 0.06)), 0.04)
        d = S.smin(d, S.ell(q, (0.05, 1.10, 0.02), (0.035, 0.035, 0.035)), 0.02)                              # wart
        for a, b_, w in (((0.62, 0.0, 0.10), (1.05, -0.10, 0.30), (0.17, 0.20)), ((1.05, -0.10, 0.30), (1.72, -0.26, 0.42), (0.20, 0.02))):   # big ears
            g = q * A([1, 2.2, 1])
            d = S.smin(d, S.cap(g, A(a) * [1, 2.2, 1], A(b_) * [1, 2.2, 1], *w) * 0.55, 0.05)
        d = S.smax(d, -S.cap(q * A([1, 1.0, 1]), (0.86, 0.10, 0.22), (1.38, -0.06, 0.37), 0.11, 0.03), 0.04)
        for k in range(4):
            d = d + 0.014 * np.exp(-((z - 0.50 - k * 0.055) / 0.013) ** 2) * S.ss(0.2, 0.4, f)
            d = d + 0.014 * np.exp(-((np.hypot(s, z + 0.30) - 0.56 - k * 0.05) / 0.013) ** 2) * S.ss(0.25, 0.45, f) * (z < -0.02) * (s > 0.3)
        d = S.smin(d, S.cap(q, (0.04, 0.64, -0.34), (0.46, 0.44, -0.29), 0.04, 0.035), 0.04)
        return lids(q, d, eye, r, 0.135, 0.13, 0.25)

    def paint(v, q, mix):
        c = np.tile(S.lin("#5c9a34"), (len(v), 1))
        c = mix(c, "#2c5a22", 0.8 * S.ss(0.0, 0.6, S.noise3(v, 3, 8)))
        c = mix(c, "#a8c84c", 0.6 * S.ss(0.45, 0.9, v[:, 1]))
        c = mix(c, "#c8705a", 0.7 * S.ss(0.95, 1.12, v[:, 1]) + 0.55 * S.ss(0.95, 1.6, q[:, 0]))
        return mix(c, "#24401c", 0.7 * S.ss(0.62, 0.80, np.sin(v[:, 0] * 21 + v[:, 2] * 13) * S.noise3(v, 7, 3) + 0.35))

    def more(head, jw):
        T, J, M = S.Tubes(), S.Tubes(), S.Tubes()
        rn = np.random.default_rng(3)
        for tb, sgn in ((T, -1), (J, 1)):
            for i, s in enumerate(np.linspace(0.05, 0.38, 5)):
                ln = 0.13 * rn.uniform(0.7, 1.4) + (0.12 if i == 3 else 0)
                z0 = lip(s) - sgn * 0.07
                tb.pair([(s, 0.60 - 0.42 * s * s, z0), (s + 0.01, 0.62 - 0.42 * s * s, z0 + sgn * ln * 0.6), (s, 0.60 - 0.42 * s * s, z0 + sgn * ln)], 0.036, "#8a7a3c", "#e4dca8", n=12, seg=8)
        tm = L.mat("tooth", "#ffffff", 0.25)
        T.build("TeethUp", tm, parent=head); J.build("TeethLow", tm, parent=jw, origin=(0, -0.05, -0.22))
        for _ in range(26):                                                                       # a tuft of stiff hair
            a, e = rn.uniform(-0.5, 0.5), rn.uniform(0.9, 1.5)
            d = A([math.sin(a) * math.cos(e), -0.35, math.sin(e)])
            p = A([math.sin(a) * 0.2, -0.05 + rn.uniform(-0.25, 0.2), 0.60])
            M.horn([p, p + d * 0.3, p + d * rn.uniform(0.45, 0.75) + [0, -0.1, 0]], 0.05, "#1c1410", "#7a3018", n=12, seg=6)
        M.build("Mane", L.mat("horn_mane", "#ffffff", 0.5), parent=head)
        R_ = S.Tubes()
        g = np.linspace(0, 2 * PI, 24)
        R_.horn(np.c_[1.30 + 0.12 * np.cos(g), 0 * g + 0.02, 0.24 + 0.12 * np.sin(g)], 0.028, "#e8b040", "#e8b040", n=40, seg=8, power=0.0)
        R_.build("EarRing", L.mat("metal_ring", "#e8b040", 0.3, 1.0), parent=head)
    beast("gobhead", field, lip, eye, r, (0, -0.05, -0.22), (-1.85, -0.75, -0.95), (1.85, 1.35, 0.85), 0.0125, paint, "#ffd020", more, mouth_w=0.42, gap=0.06)


def ogrehead():
    eye, r = A([0.27, 0.60, 0.10]), 0.115
    lip = lambda s: -0.40 - 0.16 * s * s

    def field(q):
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, -0.02, 0.10), (0.72, 0.70, 0.66))
        d = S.smin(d, S.ell(q, (0.30, 0.30, -0.52), (0.52, 0.52, 0.38)), 0.18)                                # huge jaw
        d = S.smin(d, S.ell(q, (0, 0.72, -0.74), (0.34, 0.20, 0.19)), 0.10)
        d = S.smin(d, S.cap(q, (0.24, 0.72, -0.14), (0.66, 0.32, -0.04), 0.12, 0.12), 0.09)
        d = S.smax(d, -S.ell(q, (0.27, 0.86, 0.09), (0.18, 0.20, 0.12)), 0.05)
        d = S.smin(d, S.cap(q, (0.0, 0.78, 0.24), (0.52, 0.58, 0.36), 0.15, 0.12), 0.05)                      # one heavy brow
        d = S.smin(d, S.ell(q, (0, 0.96, -0.10), (0.17, 0.19, 0.15)), 0.07)
        d = S.smin(d, S.ell(q, (0.17, 0.86, -0.14), (0.11, 0.13, 0.10)), 0.05)
        d = S.smax(d, -S.ell(q, (0.13, 1.03, -0.19), (0.045, 0.07, 0.045)), 0.02)
        d = S.smin(d, S.cap(q, (0.70, 0.0, 0.04), (1.02, -0.08, 0.16), 0.17, 0.07), 0.06)
        for k in range(4):
            d = d + 0.02 * np.exp(-((z - 0.46 - k * 0.08 - 0.05 * np.cos(s * 6)) / 0.017) ** 2) * S.ss(0.2, 0.4, f)
            d = d + 0.02 * np.exp(-((np.hypot(s, z + 0.36) - 0.60 - k * 0.07) / 0.016) ** 2) * S.ss(0.3, 0.5, f) * (z < -0.05) * (s > 0.35)
        d = S.smin(d, S.cap(q, (0.05, 0.80, -0.38), (0.50, 0.58, -0.40), 0.06, 0.05), 0.05)
        return lids(q, d, eye, r, 0.062, 0.075, 0.30)

    def paint(v, q, mix):
        c = np.tile(S.lin("#5f93b8"), (len(v), 1))
        c = mix(c, "#2c5480", 0.8 * S.ss(0.0, 0.6, S.noise3(v, 2.6, 8)))
        c = mix(c, "#a8d4e8", 0.65 * S.ss(0.5, 0.95, v[:, 1]))
        c = mix(c, "#e8f6ff", S.ss(0.15, 0.6, S.noise3(v, 5, 4) + 0.9 * (v[:, 2] - 0.55)))                      # frost on the skull
        return mix(c, "#1c3c68", 0.8 * np.exp(-((q[:, 0] - 0.46 - 0.08 * np.sin(v[:, 2] * 8)) / 0.04) ** 2) * S.ss(0.0, 0.2, v[:, 1]) * (v[:, 2] > -0.1))

    def more(head, jw):
        ice, tm = L.mat("ice_horn", "#bfeaff", 0.12), L.mat("tooth", "#ffffff", 0.22)
        h, bd, up, lo = S.Tubes(), S.Tubes(), S.Tubes(), S.Tubes()
        h.pair([(0.44, 0.10, 0.56), (0.90, 0.10, 0.80), (1.22, 0.24, 1.22), (1.20, 0.40, 1.75)], 0.20, "#3c7cae", "#f0fcff", rings=0, n=60, seg=6)
        rn = np.random.default_rng(5)
        for _ in range(46):                                                                       # crown of icicles
            a, e = rn.uniform(-PI, PI), rn.uniform(0.35, 1.45)
            d = A([math.sin(a) * math.cos(e), -abs(math.cos(a)) * math.cos(e) * 0.8, math.sin(e)])
            p = A([0, -0.05, 0.10]) + d * [0.66, 0.62, 0.62]
            h.horn([p, p + d * rn.uniform(0.25, 0.62)], rn.uniform(0.06, 0.11), "#4a90c0", "#f4fdff", n=10, seg=5)
        h.build("IceHorns", ice, parent=head)
        for i in range(34):                                                                       # frozen beard
            a = rn.uniform(-1.05, 1.05)
            p = A([math.sin(a) * 0.62, 0.30 + math.cos(a) * 0.52, -0.66 - rn.uniform(0, 0.16)])
            bd.horn([p, p + [math.sin(a) * 0.06, 0.10, -0.3], p + [math.sin(a) * 0.05, 0.06, -rn.uniform(0.5, 1.05) * (1.15 - 0.6 * abs(a))]], rn.uniform(0.07, 0.12), "#5aa0cc", "#f4fdff", n=12, seg=6)
        bd.build("IceBeard", ice, parent=jw, origin=(0, -0.05, -0.24))
        for tb, sgn in ((up, -1), (lo, 1)):
            for i, s in enumerate(np.linspace(0.05, 0.42, 5)):
                tusk = i == 3 and sgn > 0
                ln, y, z0 = 0.50 if tusk else 0.13, 0.70 - 0.40 * s * s + (0.06 if tusk else 0), lip(s) - sgn * 0.10
                tb.pair([(s, y, z0), (s + 0.03, y + 0.05, z0 + sgn * ln * 0.55), (s + 0.02, y, z0 + sgn * ln)], 0.085 if tusk else 0.045, "#7a7a6c", "#ecf0e4", n=16, seg=10)
        up.build("TeethUp", tm, parent=head); lo.build("TeethLow", tm, parent=jw, origin=(0, -0.05, -0.24))
    beast("ogrehead", field, lip, eye, r, (0, -0.05, -0.24), (-1.2, -0.85, -1.05), (1.2, 1.25, 0.95), 0.0125, paint, "#60f0ff", more, mouth_w=0.48, gap=0.08, jaw_z=-0.90)


# ---------- monster bodies ----------
def goblin(b, skin):
    """Goblin raider: big hands and feet, rags, a crooked leather shoulder, bone necklace, loot bag."""
    le, dk, ra, bn, ir = m("leather", "#6a4424", 0.6), m("leather", "#38220f", 0.6), m("cloth", "#8a4a2c", 0.9), m("plain", "#ddd2ae", 0.5), m("metal", "#8a8078", 0.45, 1.0)
    b.box((0, 0, 3.0), (1.66, 0.90, 1.90), skin, "Torso", bevel=0.18, seg=4)
    b.sphere((0, -0.26, 2.72), 0.72, skin, "Torso", scale=(1.0, 0.60, 0.88), seg=26)
    b.box((0, 0, 3.34), (1.74, 0.98, 1.10), ra, "Torso", bevel=0.09)
    F.skirt(b, "#8a4a2c", 2.10, 1.35, x=0.52, y=0.54, flare=0.18)
    b.box((0, 0, 2.16), (1.86, 1.02, 0.24), dk, "Torso", bevel=0.05)
    b.box((0, -0.56, 2.16), (0.34, 0.08, 0.32), ir, "Torso", bevel=0.04)
    b.box((0, -0.52, 3.20), (0.20, 0.06, 1.9), dk, "Torso", bevel=0.02, rot=(0, 0.72, 0))
    for i in range(9):
        a = -1.1 + 2.2 * i / 8
        b.cyl((math.sin(a) * 0.62, -0.56 + 0.05 * abs(a), 3.92 - 0.46 * math.cos(a)), 0.06, 0.26, bn, "Torso", radius2=0.01, seg=8, rot=(PI, 0.2 * a, 0))
    for s, arm, leg in SIDES:
        x = 1.32 * s
        b.box((x, 0, 3.16), (0.70, 0.72, 1.66), skin, arm, bevel=0.16, seg=4)
        b.box((x, 0, 2.60), (0.80, 0.82, 0.56), le, arm, bevel=0.07)
        for z in (2.42, 2.78):
            b.box((x, 0, z), (0.85, 0.87, 0.07), dk, arm, bevel=0.02)
        for k in range(3):
            b.box((x - 0.26 + 0.26 * k, -0.10, 2.10), (0.24, 0.56, 0.40), skin, arm, bevel=0.08)
            b.cyl((x - 0.26 + 0.26 * k, -0.34, 1.90), 0.05, 0.24, dk, arm, radius2=0.005, seg=8, rot=(2.7, 0, 0))
        q = 0.46 * s
        b.box((q, 0, 1.1), (0.72, 0.74, 1.8), skin, leg, bevel=0.14, seg=4)
        for z in (0.56, 0.78, 1.0):
            b.box((q, 0, z), (0.80, 0.82, 0.13), m("canvas", "#b8a47c", 0.9), leg, bevel=0.04, rot=(0, 0.06 * (-1) ** int(z * 10), 0))
        for k in range(3):
            b.sphere((q + (k - 1) * 0.27, -0.50, 0.15), 0.19, skin, leg, scale=(0.9, 1.7, 0.75), seg=14)
            b.cyl((q + (k - 1) * 0.27, -0.88, 0.12), 0.06, 0.20, dk, leg, radius2=0.005, seg=8, rot=(PI / 2, 0, 0))
    b.sphere((1.36, 0, 3.86), 0.62, le, "LeftArm", scale=(1, 0.95, 0.66), seg=26, cut_below=0.0)
    for k in range(3):
        b.cyl((1.52, (k - 1) * 0.30, 4.28), 0.10, 0.46, bn, "LeftArm", radius2=0.005, seg=8, rot=(-(k - 1) * 0.5, 0.4, 0))
    b.sphere((0.1, 0.80, 3.05), 0.62, m("canvas", "#a88a58", 0.9), "Torso", scale=(1.05, 0.66, 1.1), seg=24)     # loot bag
    for x, z in ((-0.1, 3.72), (0.25, 3.66), (0.05, 3.80)):
        b.cyl((x, 0.80, z), 0.16, 0.05, m("metal", "#e8b440", 0.3, 1.0), "Torso", seg=16, rot=(0.6 + x, 0.4, 0))


def ogre(b, skin):
    """Frost ogre: mountain of a body, blue hide with frost, bear-skin kilt, chains, ice growing out of the shoulders."""
    ir, br, dk = m("metal", "#4a5868", 0.4, 1.0), m("metal", "#a8c4d8", 0.36, 1.0), m("leather", "#33261f", 0.6)
    ice, ho = m("ice", "#bfeaff", 0.12), m("plain", "#dce8ec", 0.4)
    b.box((0, 0, 3.05), (2.24, 1.20, 1.95), skin, "Torso", bevel=0.26, seg=5)
    b.sphere((0, -0.34, 2.70), 0.98, skin, "Torso", scale=(1.0, 0.62, 0.86), seg=30)
    rnd = random.Random(4)

    def crystals(c, n, bone, up, k=1.0):
        for _ in range(n):
            a, e, ln = rnd.uniform(0, 2 * PI), rnd.uniform(0.1, 0.8), rnd.uniform(0.4, 1.0) * k
            r = (math.cos(a) * e, up + math.sin(a) * e, 0)
            t = A([0, 0, 1.0])
            t = A([t[0], -math.sin(r[0]), math.cos(r[0])])
            t = A([math.sin(r[1]) * t[2], t[1], math.cos(r[1]) * t[2]])
            b.cyl(tuple(A(c) + t * ln * 0.45 + [rnd.uniform(-.3, .3), rnd.uniform(-.25, .25), 0]), 0.17 * k, ln, ice, bone, radius2=0.02, seg=6, rot=r, smooth=False)
    for s, arm, leg in SIDES:
        b.sphere((0.54 * s, -0.42, 3.54), 0.54, skin, "Torso", scale=(1.0, 0.50, 0.66), seg=26)
        x = 1.68 * s
        b.box((x, 0, 3.05), (1.16, 1.12, 1.95), skin, arm, bevel=0.30, seg=5)
        b.sphere((x + 0.08 * s, 0, 3.74), 0.80, skin, arm, scale=(1.0, 0.96, 0.84), seg=28)
        b.sphere((x, -0.28, 3.12), 0.52, skin, arm, scale=(1.0, 0.86, 0.95), seg=22)
        b.box((x, 0, 2.50), (1.26, 1.24, 0.60), ir, arm, bevel=0.08)
        for z in (2.22, 2.78):
            b.box((x, 0, z), (1.32, 1.30, 0.10), br, arm, bevel=0.03)
        for k in range(4):
            b.box((x - 0.40 + 0.265 * k, -0.26, 2.00), (0.245, 0.72, 0.44), skin, arm, bevel=0.10)
            b.cyl((x - 0.40 + 0.265 * k, -0.62, 1.90), 0.06, 0.26, dk, arm, radius2=0.005, seg=8, rot=(2.4, 0, 0))
        crystals((x + 0.10 * s, 0.06, 4.16), 9, arm, 0.45 * s, 1.0)
        crystals((x + 0.5 * s, 0, 2.6), 4, arm, 1.2 * s, 0.55)
        q = 0.58 * s
        b.box((q, 0, 1.05), (1.08, 1.12, 1.95), skin, leg, bevel=0.22, seg=5)
        b.box((q, -0.02, 0.62), (1.16, 1.20, 0.46), ir, leg, bevel=0.07)
        b.box((q, -0.02, 0.87), (1.22, 1.26, 0.10), br, leg, bevel=0.03)
        for k in range(3):
            b.sphere((q + (k - 1) * 0.35, -0.68, 0.17), 0.22, skin, leg, scale=(0.9, 1.3, 0.8), seg=14)
            b.cyl((q + (k - 1) * 0.35, -1.00, 0.14), 0.08, 0.26, dk, leg, radius2=0.005, seg=8, rot=(PI / 2, 0, 0))
    crystals((0, 0.62, 3.9), 9, "Torso", 0.0, 1.1)
    F.skirt(b, "#5a4a40", 2.22, 1.02, x=0.64, y=0.68, flare=0.18)
    b.box((0, 0, 2.20), (2.40, 1.44, 0.32), dk, "Torso", bevel=0.05)
    b.cyl((0, -0.80, 2.20), 0.36, 0.12, br, "Torso", rot=X90, seg=6)
    b.cyl((0, -0.88, 2.20), 0.22, 0.10, ice, "Torso", rot=X90, seg=6, smooth=False)
    for i in range(17):                                                                 # chain across the chest
        u = i / 16
        b.cyl((-0.95 + 1.9 * u, -0.78 - 0.12 * math.sin(PI * u), 3.95 - 1.35 * u), 0.13, 0.05, ir if i % 2 else br, "Torso", seg=14, rot=(PI / 2 if i % 2 else 0.5, 0.6, 0))
    aa = np.linspace(0, 2 * PI, 110, endpoint=False)
    b.fur = [("Torso", C.fur([(math.sin(a) * 1.20, math.cos(a) * 0.74, 2.10) for a in aa], [(math.sin(a), math.cos(a), -0.9) for a in aa], 0.42), "#8a7c70"),
             ("Torso", C.fur([(math.sin(a) * 1.05, math.cos(a) * 0.66 + 0.05, 4.02) for a in aa], [(math.sin(a), math.cos(a), 0.3) for a in aa], 0.40), "#d8e4ec")]


# ---------- props ----------
def broom(b):
    wd, st, ro = m("wood", "#a8713c", 0.6), m("canvas", "#d8b058", 0.9), m("cloth", "#c8322c", 0.85)
    Z.tube(b, [(0, 0, -1.1), (0.03, 0.01, 0.6), (-0.02, 0, 2.2), (0, 0, 3.5)], 0.075, wd, seg=10)
    rnd = random.Random(2)
    for k in range(120):
        a, r = rnd.uniform(0, 2 * PI), math.sqrt(rnd.random())
        p = A([math.cos(a) * r * 0.13, math.sin(a) * r * 0.11, 0])
        e = A([math.cos(a) * r * 0.62, math.sin(a) * r * 0.26, 0])
        Z.tube(b, [p + [0, 0, 3.15], p * 1.3 + [0, 0, 3.55], (p + e) * 0.62 + [0, 0, 4.2], e + [0, 0, rnd.uniform(4.95, 5.35)]], 0.034, st if k % 4 else m("canvas", "#b88a3c", 0.9), seg=5)
    for z in (3.28, 3.48, 3.68):
        b.cyl((0, 0, z), 0.20 + (z - 3.28) * 0.15, 0.09, ro, seg=18)


def rusty(b):
    """An old sword: chipped, rusty blade, one side of the guard bent, cloth round the grip."""
    ru, r2, le, cl = m("metal", "#8a4a26", 0.6, 1.0), m("metal", "#b8a89a", 0.45, 1.0), m("leather", "#3c2618", 0.7), m("cloth", "#a89878", 0.9)
    b.cyl((0, 0, 0), 0.10, 0.95, le, seg=12)
    for k in range(5):
        b.cyl((0, 0, -0.34 + 0.17 * k), 0.125, 0.09, cl, seg=12, rot=(0.25, 0.2, 0))
    b.sphere((0, 0, -0.56), 0.17, ru, seg=14)
    b.box((0.36, 0, 0.54), (0.72, 0.20, 0.17), ru, bevel=0.05, rot=(0, -0.10, 0))
    b.box((-0.36, 0, 0.50), (0.74, 0.20, 0.17), ru, bevel=0.05, rot=(0, -0.32, 0))
    rnd = random.Random(6)
    n = 34
    jag = [[rnd.uniform(0, 0.055) * (1 if rnd.random() < 0.6 else 1.9) for _ in range(n + 1)] for _ in range(2)]
    for col, k, th in ((ru, 1.0, 0.085), (r2, 0.52, 0.10)):
        def fn(u, v, k=k):
            i = min(n, round(v * n))
            w = (0.20 * (1 - 0.12 * v) * (1 - max(0, (v - 0.88) / 0.12) ** 1.4)) * k
            x = -w + 2 * w * u
            if k == 1.0:
                x += (jag[0][i] if u < 0.25 else -jag[1][i] if u > 0.75 else 0) * (1 - (v > 0.95))
            return (x, 0.0, 0.58 + 3.7 * v)
        for y in (-0.035, 0.035):
            F.sheet(b, lambda u, v, fn=fn, y=y: (fn(u, v)[0], y, fn(u, v)[2]), 6, n, col, None, th=th * 0.5)


def hammer(b):
    """Voss's hammer: as big as a cart. Grip at the origin."""
    go, st, wh, le, ru = m("metal", "#e2a83a", 0.34, 1.0), m("metal", "#6a7080", 0.42, 1.0), m("metal", "#fff0c4", 0.3, 1.0), m("leather", "#6a2018", 0.6), m("glow", "#ff3040", 0.3, emit=1.0)
    b.cyl((0, 0, 1.3), 0.17, 6.0, m("wood", "#4a2a18", 0.5), seg=16)
    for k in range(16):
        b.cyl((0, 0, -1.3 + 0.17 * k), 0.215, 0.10, le, seg=16, rot=(0.12, 0, 0))
    b.sphere((0, 0, -1.8), 0.36, go, seg=20)
    for z in (1.6, 2.4, 3.0):
        b.cyl((0, 0, z), 0.28, 0.16, go, seg=20)
    b.box((0, 0, 4.6), (3.3, 2.0, 2.0), st, bevel=0.22, seg=4)
    for s in (1, -1):
        b.box((1.80 * s, 0, 4.6), (0.80, 2.5, 2.5), go, bevel=0.22, seg=4)
        b.box((2.22 * s, 0, 4.6), (0.30, 2.1, 2.1), wh, bevel=0.12)
        b.box((1.22 * s, 0, 4.6), (0.22, 2.2, 2.2), wh, bevel=0.06)
        for q in (1, -1):
            b.cyl((0, 1.03 * s, 4.6), 0.62, 0.14, go, rot=X90, seg=30)
            b.sphere((0, 1.10 * s, 4.6), 0.34, ru, scale=(1, 0.5, 1), seg=20)
            for a in range(8):
                t = a * PI / 4
                b.cyl((math.sin(t) * 0.86, 1.02 * s, 4.6 + math.cos(t) * 0.86), 0.10, 0.34, go, radius2=0.005, rot=(0, t, 0), seg=6)
            for z in (3.75, 5.45):
                b.sphere((1.80 * s, q * 0.9, z), 0.15, wh, seg=12)
    b.box((0, 0, 5.75), (0.9, 0.9, 0.4), go, bevel=0.1)
    b.cyl((0, 0, 6.2), 0.30, 0.7, wh, radius2=0.01, seg=8)


def iceclub(b):
    """The ogre's club: a whole tree trunk with iron bands and ice."""
    wd, ir, ice = m("wood", "#5a4030", 0.8), m("metal", "#4a5868", 0.4, 1.0), m("ice", "#bfeaff", 0.12)
    Z.tube(b, [(0, 0, -1.0), (0.05, 0, 0.5), (0, 0.04, 2.4), (0, 0, 4.6), (0, 0, 5.2)], lambda u: 0.17 + 0.62 * u ** 1.4 * (1 if u < 0.93 else 0.86), wd, seg=14)
    for z, r in ((1.6, 0.36), (3.1, 0.62), (4.5, 0.82)):
        b.cyl((0, 0, z), r, 0.24, ir, seg=16)
        for k in range(8):
            a = k * PI / 4
            b.sphere((math.cos(a) * r, math.sin(a) * r, z), 0.075, ir, seg=8)
    rnd = random.Random(3)
    for k in range(34):
        a, z = rnd.uniform(0, 2 * PI), rnd.uniform(2.0, 5.1)
        r, ln = 0.24 + 0.115 * z, rnd.uniform(0.45, 0.95)
        b.cyl((math.cos(a) * (r + ln * 0.3), math.sin(a) * (r + ln * 0.3), z + 0.1), 0.17, ln, ice, radius2=0.015, seg=6, rot=(0, PI / 2 - rnd.uniform(0, 0.5), a), smooth=False)


def horse():
    """A sturdy farm horse, sculpted in one piece, standing (legs a little dangling), with mane, tail, saddle blanket."""
    L.reset()
    hide = L.mat("beast_hide", "#ffffff", 0.6)

    def field(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, -0.95, 3.0), (0.78, 1.0, 0.86))
        d = S.smin(d, S.ell(q, (0, 0.1, 2.95), (0.74, 1.3, 0.80)), 0.3)
        d = S.smin(d, S.ell(q, (0, 1.05, 3.05), (0.70, 0.85, 0.90)), 0.3)
        d = S.smin(d, S.cap(q, (0, 1.35, 3.4), (0, 2.25, 5.0), 0.62, 0.36), 0.3)
        d = S.smin(d, S.cap(q, (0, 2.20, 5.10), (0, 3.15, 4.45), 0.38, 0.235), 0.14)
        d = S.smin(d, S.ell(q, (0.10, 3.20, 4.42), (0.19, 0.22, 0.24)), 0.08)
        d = S.smin(d, S.ell(q, (0.24, 2.30, 5.0), (0.16, 0.30, 0.26)), 0.08)
        d = S.smax(d, -S.ell(q, (0.27, 3.32, 4.50), (0.05, 0.08, 0.06)), 0.03)
        d = S.smin(d, S.cap(q, (0.20, 2.02, 5.40), (0.27, 1.98, 5.85), 0.12, 0.02), 0.05)
        for y, b0, k in ((1.25, 0.10, 1), (-1.35, -0.22, -1)):
            d = S.smin(d, S.cap(q, (0.44, y, 2.7), (0.47, y + b0, 1.45), 0.36, 0.19), 0.16)
            d = S.smin(d, S.cap(q, (0.47, y + b0, 1.45), (0.47, y - 0.05, 0.42), 0.185, 0.14), 0.06)
            d = S.smin(d, S.cap(q, (0.47, y - 0.02, 0.36), (0.47, y + 0.10, 0.08), 0.16, 0.24), 0.05)
        return S.smax(d, -z, 0.02)
    v, f = S.polygonise(field, (-1.1, -2.3, -0.05), (1.1, 3.7, 6.0), 0.045)
    n = S.field_normals(field, v)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    c = np.tile(S.lin("#a8683a"), (len(v), 1)) * (1 + 0.18 * S.noise3(v, 2.2, 3))[:, None]
    mix = lambda c, col, t: c * (1 - t[:, None]) + S.lin(col) * t[:, None]
    c = mix(c, "#e8ddc8", S.ss(0.95, 0.75, v[:, 2]))
    c = mix(c, "#2c1c12", S.ss(0.26, 0.20, v[:, 2]))
    c = mix(c, "#efe6d6", S.ss(0.16, 0.10, np.abs(v[:, 0])) * S.ss(2.35, 2.5, v[:, 1]) * S.ss(4.3, 4.5, v[:, 2]) * (n[:, 2] > 0.1))
    c = mix(c, "#5a3a34", S.ss(3.2, 3.38, v[:, 1]))
    c = c * S.cavity(field, v, n, ((0.1, .7), (0.3, .5)))[:, None]
    body = S.add_mesh("Horse", v, f, hide, c, normals=n)
    h, rn = S.Tubes(), np.random.default_rng(2)
    for k in range(80):
        t = k / 79
        p = A([rn.uniform(-0.08, 0.08), 1.95 - 0.95 * t, 5.40 - 1.55 * t])
        s = 1 if rn.random() < 0.75 else -1
        h.horn([p, p + [0.30 * s, -0.10, 0.06], p + [0.46 * s, -0.12, -0.45], p + [0.44 * s, -0.05, -0.95]], 0.10, "#2c1a10", "#6a4428", n=14, seg=6, flat=0.5)
    for k in range(9):
        p = A([rn.uniform(-0.1, 0.1), 2.2, 5.48])
        h.horn([p, p + [0.05, 0.25, 0.10], p + [rn.uniform(-.15, .15), 0.52, -0.25]], 0.08, "#2c1a10", "#6a4428", n=10, seg=6)
    for k in range(40):
        a = rn.uniform(0, 6.28)
        p = A([math.cos(a) * 0.1, -1.85, 3.45 + math.sin(a) * 0.1])
        h.horn([p, p + [math.cos(a) * 0.1, -0.35, 0.05], p + [math.cos(a) * 0.25, -0.55, -0.9], p + [math.cos(a) * 0.18, -0.45 + math.sin(a) * 0.15, -2.1]], 0.10, "#2c1a10", "#6a4428", n=16, seg=6)
    h.build("HorseMane", L.mat("horn_mane", "#ffffff", 0.5), parent=body)
    for s in (1, -1):
        S.eyeball(f"HorseEye{s}", (0.335 * s, 2.52, 5.02), 0.10, (0.9 * s, 0.45, 0.05), L.mat("horseeye", "#160c08", 0.05), parent=body)
    b = L.Builder()
    bl, tr = m("cloth", "#b03a34", 0.9), m("cloth", "#e8c060", 0.9)
    for x0, x1, mt, k in ((0.0, 1.0, bl, 1.0), (0.90, 0.985, tr, 1.03)):
        def fn(u, v, x0=x0, x1=x1, k=k):
            a = (2 * (x0 + (x1 - x0) * v) - 1) if x0 == 0 else (x0 + (x1 - x0) * v)
            return (math.sin(a * 1.75) * 0.86 * k, 0.55 - 1.3 * u, 3.0 + math.cos(a * 1.75) * 0.90 * k)
        F.sheet(b, fn, 10, 26, mt, None, th=0.05)
        if x0:
            F.sheet(b, lambda u, v, fn=fn: (-fn(u, v)[0], *fn(u, v)[1:]), 10, 4, mt, None, th=0.05)
    b.to_object("Blanket")
    L.export_glb(os.path.join(OUT, "z_horse.glb"))


def dragonhead():
    """The dragon of build_beasts.py in other colours: night violet with a golden belly."""
    pal = {"#3a1216": "#141026", "#7a1f1c": "#3a2a6c", "#c08a50": "#d8a648", "#b8401c": "#8a48b8", "#6a1418": "#6a1838"}
    lin, S.lin = S.lin, lambda h: lin(pal.get(h, h))
    out, BB.OUT = BB.OUT, os.path.join(OUT, "zdragon")
    os.makedirs(BB.OUT, exist_ok=True)
    BB.dragon()
    S.lin, BB.OUT = lin, out
    os.replace(os.path.join(OUT, "zdragon", "dragonhead.glb"), os.path.join(OUT, "z_dragonhead.glb"))
    os.rmdir(os.path.join(OUT, "zdragon"))


def dragonwing():
    L.reset()
    b = L.Builder()
    N.wing(b, L.mat("membrane", "#ffffff", 0.6), L.mat("wingbone", "#241a44", 0.45), L.mat("wingtip", "#d8a648", 0.4), L.mat("wingedge", "#8a6ad0", 0.5))
    b.to_object("Wing")
    L.export_glb(os.path.join(OUT, "z_dragonwing.glb"))


PROPS = dict(broom=broom, rusty=rusty, hammer=hammer, iceclub=iceclub)
HEADS = dict(gobhead=gobhead, ogrehead=ogrehead, horse=horse, dragonhead=dragonhead, dragonwing=dragonwing)
MONSTERS = dict(goblin=(goblin, "#62a038"), ogre=(ogre, "#6a9cc0"))


def main(names):
    for w in names or [*CAST, *PROPS, *HEADS, *MONSTERS]:
        if w in HEADS:
            HEADS[w]()
        elif w in PROPS:
            L.reset(); b = L.Builder(); PROPS[w](b); b.to_object("Prop"); L.export_glb(os.path.join(OUT, f"z_{w}.glb"))
        else:
            L.reset()
            rig = L.make_rig("CastRig")
            b = L.Builder(L.BONES)
            if w in MONSTERS:
                fn, sk = MONSTERS[w]
                fn(b, L.mat("beastskin", sk, 0.55))
            else:
                fn, st, col, streak, sk, k = CAST[w]
                skin = L.mat("skin", sk, 0.55)
                fn(b, skin, rig)
                b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
                H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c8a050", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None, scale=k)
            C.finish(b, rig, "Outfit")
            L.export_glb(os.path.join(OUT, f"z_{w}.glb"))
        print("zero cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
