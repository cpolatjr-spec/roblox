"""Cast and weapons of "I Summoned the DEMON KING" (outfits in fantasy.py / clothes.py building blocks, anime hair, weapons).

Run: .venv/bin/python blender/build_demonking.py [name ...]  -> assets/dk_<name>.glb
Cast: hero, kai, king, oldking, wolfkid, sharkkid, birdkid, folka, folkb     Weapons: blade, lightsword, spear, claw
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
import sculpt as S  # noqa: E402
from clothes import SIDES, X90, m, shade  # noqa: E402

PI = math.pi
A = np.array


def bolt(b, p, h, mt, bone="Torso", y=1):
    """A lightning sign made of two slanted bars."""
    x, yy, z = p
    b.box((x + 0.05 * h, yy, z + 0.24 * h), (0.17 * h, 0.06, 0.62 * h), mt, bone, bevel=0.012, rot=(0, 0.42, 0))
    b.box((x - 0.05 * h, yy, z - 0.24 * h), (0.17 * h, 0.06, 0.62 * h), mt, bone, bevel=0.012, rot=(0, 0.42, 0))
    b.box((x, yy, z), (0.46 * h, 0.06, 0.13 * h), mt, bone, bevel=0.012, rot=(0, -0.25, 0))


def rune_ring(b, p, r, mt, bone="Torso"):
    """Summoning circle: ring, triangle and a dot."""
    x, y, z = p
    N.tube(b, [(x + math.sin(a) * r, y, z + math.cos(a) * r) for a in np.linspace(0, 2 * PI, 40)], r * 0.10, mt, bone, seg=6)
    c = [(x + math.sin(a) * r * 0.86, y, z + math.cos(a) * r * 0.86) for a in (0, 2 * PI / 3, 4 * PI / 3, 2 * PI)]
    for p0, p1 in zip(c, c[1:]):
        N.tube(b, [p0, p1], r * 0.075, mt, bone, seg=6)
    b.sphere((x, y, z), r * 0.2, mt, bone, seg=10)


def tunic(b, main, trim, inner, z1=1.18, kind="cloth"):
    """Long tunic with a slanted front flap, trimmed edges and side slits."""
    ma, tr = m(kind, main, 0.85), m("cloth", trim, 0.7)
    F.body(b, ma)
    b.box((0, 0, 3.06), (2.07, 1.09, 1.78), ma, "Torso", bevel=0.10, seg=4)
    b.box((0.10, -0.575, 3.10), (0.10, 0.05, 1.72), tr, "Torso", bevel=0.015, rot=(0, -0.30, 0))
    b.box((0, -0.55, 3.72), (0.60, 0.06, 0.42), m("cloth", inner, 0.85), "Torso", bevel=0.03)
    b.cyl((0, 0, 4.05), 0.70, 0.30, ma, "Torso", seg=28, radius2=0.64)
    b.cyl((0, 0, 4.19), 0.675, 0.06, tr, "Torso", seg=28)
    F.skirt(b, main, 2.05, z1, flare=0.13, kind=kind)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 2.62), (1.09, 1.09, 0.12), tr, arm, bevel=0.03)
        b.box((0.52 * s, -0.655, 1.24), (0.98, 0.05, 0.08), tr, leg, bevel=0.015, rot=(-0.06, 0, 0))
        b.box((0.52 * s, 0.655, 1.24), (0.98, 0.05, 0.08), tr, leg, bevel=0.015, rot=(0.06, 0, 0))


def hero(b, skin, rig=None):
    """The summoner apprentice: charcoal tunic with violet trim, torn half cape, bandaged arm, spell book and chalk pouches."""
    C.trousers(b, "#2a2734", "canvas", z0=0.95)
    C.boots(b, "#3a2a24", trim="#6a4a34", top=1.05)
    tunic(b, "#2c2838", "#9a4cff", "#d8d0c4")
    le, me, gl = m("leather", "#5a3a26", 0.5), m("metal", "#b0a4c0", 0.35, 1.0), m("glow", "#a050ff", 0.4, emit=1.2)
    F.belt(b, le, me)
    N.torn_cape(b, m("cloth", "#4a2a78", 0.9), m("cloth", "#8a5ad0", 0.8), top=0.95, bottom=1.55, z1=0.85, seed=5, sway=0.0, band=0.09)
    F.mantle(b, "#4a2a78", x=1.16, y=0.74, drop=0.42)
    C.hood(b, m("cloth", "#4a2a78", 0.9), m("canvas", "#1c1428", 0.9))
    b.cyl((0, -0.84, 3.80), 0.17, 0.07, me, "Torso", rot=X90, seg=24)
    b.sphere((0, -0.88, 3.80), 0.105, gl, "Torso", scale=(1, 0.6, 1), seg=16)
    rune_ring(b, (0, 1.10, 2.75), 0.42, gl)
    b.box((0, -0.60, 3.0), (0.19, 0.06, 2.0), le, "Torso", bevel=0.02, rot=(0, 0.70, 0))                            # strap
    bk, pg = m("leather", "#5a1f3a", 0.5), m("paper", "#d8c8a0", 0.9)                                               # spell book at the hip
    b.box((1.16, -0.05, 1.95), (0.30, 0.74, 0.92), bk, "Torso", bevel=0.05)
    b.box((1.17, -0.09, 1.95), (0.22, 0.74, 0.84), pg, "Torso", bevel=0.02)

    for z in (1.62, 2.28):
        b.box((1.16, -0.05, z), (0.34, 0.78, 0.10), me, "Torso", bevel=0.02)
    ba = m("canvas", "#cfc4b0", 0.9)                                                                                # bandaged left arm
    for k in range(6):
        b.box((1.5, 0, 2.38 + 0.13 * k), (1.075, 1.075, 0.115), ba, "LeftArm", bevel=0.03, rot=(0.05 * (-1) ** k, 0.07 * (-1) ** k, 0))
    b.box((-1.5, 0, 2.56), (1.09, 1.09, 0.50), le, "RightArm", bevel=0.06)                                         # glove cuff
    for z in (2.40, 2.72):
        b.box((-1.5, 0, z), (1.12, 1.12, 0.06), me, "RightArm", bevel=0.02)
    C.hands(b, skin)


def academy(b, skin, main, trim, boot, metal="#c8ccd8"):
    """Uniform of the summoning school: fitted coat with a high collar, two rows of buttons, tier-coloured trim, sash and boots."""
    C.trousers(b, shade(main, 0.45), "canvas", z0=0.95)
    C.boots(b, boot, trim=trim, top=1.10)
    co, tr, me = m("cloth", main, 0.85), m("cloth", trim, 0.6), m("metal", metal, 0.3, 1.0)
    F.body(b, co)
    b.box((0, 0, 3.05), (2.07, 1.10, 1.82), co, "Torso", bevel=0.10, seg=4)
    b.cyl((0, 0, 4.10), 0.72, 0.42, co, "Torso", seg=30, radius2=0.66)
    b.cyl((0, 0, 4.30), 0.69, 0.07, tr, "Torso", seg=30)
    for s, arm, leg in SIDES:
        b.box((0.42 * s, -0.565, 3.05), (0.07, 0.05, 1.70), tr, "Torso", bevel=0.015, rot=(0, 0.09 * s, 0))
        for k in range(4):
            C.button(b, 0.24 * s, -0.575, 2.55 + 0.32 * k, me, r=0.075)
        b.box((1.5 * s, 0, 2.46), (1.09, 1.09, 0.40), tr, arm, bevel=0.06)
        b.box((1.5 * s, 0, 2.70), (1.12, 1.12, 0.07), me, arm, bevel=0.02)
        b.box((1.0 * s * 1.42, 0, 4.03), (0.82, 0.86, 0.09), tr, arm, bevel=0.03)
        b.box((0.52 * s, -0.63, 1.30), (0.94, 0.05, 0.09), tr, leg, bevel=0.015)
    F.skirt(b, main, 2.05, 1.20, flare=0.10)
    b.box((0, 0, 2.20), (2.13, 1.15, 0.30), tr, "Torso", bevel=0.05)
    b.cyl((0, -0.61, 2.20), 0.21, 0.08, me, "Torso", rot=X90, seg=6)
    C.hands(b, skin)
    return co, tr, me


def kai(b, skin, rig=None):
    """The rival: violet coat, silver storm pauldrons with spikes, lightning crest, long lined cape."""
    co, tr, me = academy(b, skin, "#5a2a9a", "#e8c860", "#1c1428")
    F.pauldron(b, m("metal", "#8a7cb0", 0.32, 1.0), m("metal", "#e8c860", 0.3, 1.0), spike=m("metal", "#d8d0f0", 0.25, 1.0))
    F.bracers(b, m("metal", "#8a7cb0", 0.35, 1.0), m("metal", "#e8c860", 0.3, 1.0))
    b.cyl((0, -0.60, 3.36), 0.36, 0.06, m("metal", "#3a2068", 0.4, 1.0), "Torso", rot=X90, seg=6)
    bolt(b, (0, -0.66, 3.36), 0.52, m("glow", "#ffe060", 0.4, emit=1.2))
    F.cloak(b, "#3a1a70", "#c8a040", hem="#e8c860", bottom=2.1)
    bolt(b, (0, 1.06, 2.6), 1.3, m("metal", "#e8c860", 0.3, 1.0))
    for _, _, leg in SIDES:
        pass


def wolfkid(b, skin, rig=None):
    academy(b, skin, "#5c6470", "#c8ccd4", "#2a2420", "#9aa0a8")
    aa = np.linspace(0, 2 * PI, 70, endpoint=False)
    b.fur = [("Torso", C.fur([(math.sin(a) * 1.05, math.cos(a) * 0.66, 3.98) for a in aa], [(math.sin(a), math.cos(a), 0.5) for a in aa], 0.30), "#4a4e58")]
    N.torn_cape(b, m("cloth", "#3a3e48", 0.9), m("cloth", "#8a9098", 0.8), top=0.95, bottom=1.5, z1=1.0, seed=8, sway=0.0, band=0.07)
    for k in range(5):                                                                                              # tooth necklace
        a = (k - 2) * 0.30
        b.cyl((math.sin(a) * 0.52, -0.66, 3.55 - 0.16 * math.cos(a)), 0.06, 0.26, m("metal", "#c4ccd8", 0.25, 1.0), "Torso", radius2=0.005, rot=(PI, 0, 0), seg=8)


def sharkkid(b, skin, rig=None):
    co, tr, me = academy(b, skin, "#1f5cb0", "#7fe0ff", "#14263c")
    F.cloak(b, "#123c80", "#4ac0f0", hem="#a8d8e8", bottom=1.9, z1=0.8)
    F.mantle(b, "#123c80", drop=0.36, hem="#a8d8e8")
    b.cyl((0, -0.88, 3.70), 0.15, 0.07, m("glow", "#40d8ff", 0.3, emit=1.0), "Torso", rot=X90, seg=20)
    for s, arm, leg in SIDES:                                                                                       # fins on the forearms
        for k in range(3):
            b.cyl(((1.5 + 0.60) * s, 0.05, 2.85 - 0.26 * k), 0.17, 0.52, tr, arm, radius2=0.01, seg=4, rot=(0, 1.0 * s, 0))


def birdkid(b, skin, rig=None):
    co, tr, me = academy(b, skin, "#c07a18", "#fff0c0", "#5a2414", "#f0c040")
    go = m("metal", "#f0c040", 0.3, 1.0)
    F.cloak(b, "#a8321a", "#f0a030", hem="#f0c040", bottom=2.0, z1=0.7)
    for s, arm, _ in SIDES:                                                                                         # feather shoulders
        for j in range(3):
            for k in range(6):
                a = (k - 2.5) * 0.42
                b.sphere(((1.55 + 0.30 * math.cos(a) + 0.12 * j) * s, math.sin(a) * 0.62, 4.02 - 0.17 * j), 0.24, go if (j + k) % 2 else m("cloth", "#e85a1c", 0.6), arm, scale=(0.55, 0.45, 1.25), rot=(0, (-0.75 + 0.1 * j) * s, 0), seg=12)
    b.sphere((0, -0.60, 3.35), 0.20, m("glow", "#ff8a20", 0.3, emit=1.0), "Torso", scale=(1, 0.5, 1.3), seg=16)
    for s in (1, -1):
        for k in range(3):
            b.sphere((0.30 * s + 0.10 * k * s, -0.60, 3.38 + 0.10 * k), 0.17, go, "Torso", scale=(1.3, 0.25, 0.4), rot=(0, -0.45 * s - 0.2 * k * s, 0), seg=12)


def sunmark(b, p, r, mt, bone="Torso", back=1):
    """The golden mark: a closed eye in a ring of eight rays (it burns on the giant and shines on the king's sword)."""
    x, y, z = p
    N.tube(b, [(x + math.sin(a) * r, y, z + math.cos(a) * r) for a in np.linspace(0, 2 * PI, 48)], r * 0.09, mt, bone, seg=6)
    for q in (1, -1):
        N.tube(b, [(x + r * 0.72 * u, y, z + q * r * 0.36 * (1 - u * u)) for u in np.linspace(-1, 1, 20)], r * 0.07, mt, bone, seg=6)
    b.sphere((x, y, z), r * 0.17, mt, bone, seg=12)
    for k in range(8):
        a = k * PI / 4
        N.tube(b, [(x + math.sin(a) * r * 1.18, y, z + math.cos(a) * r * 1.18), (x + math.sin(a) * r * (1.62 if k % 2 == 0 else 1.40), y, z + math.cos(a) * r * (1.62 if k % 2 == 0 else 1.40))], lambda u: r * 0.10 * (1 - 0.8 * u), mt, bone, seg=6)


def royal(b, skin, steel, gold, cape, cloth, lining, furc, dull):
    s0 = F.sword
    F.sword = lambda *a, **k: None                                                                                  # his sword is a prop
    F.knight(b, skin, steel=steel, gold=gold, cape=cape, cloth=cloth)
    F.sword = s0
    F.cloak(b, cape, lining, hem=gold, top=1.05, bottom=2.5, z1=0.05)
    sunmark(b, (0, 1.20, 2.45), 0.40, m("metal", gold, 0.3, 1.0))
    aa = np.linspace(0, 2 * PI, 84, endpoint=False)
    b.fur = [("Torso", C.fur([(math.sin(a) * 1.10, math.cos(a) * 0.72, 4.05) for a in aa], [(math.sin(a), math.cos(a), 0.4) for a in aa], 0.27), furc)]
    si, ge = m("metal", dull, 0.25, 1.0), m("gloss", "#3a7ad8", 0.2)                                                # winged silver diadem (never a gold crown)
    N.tube(b, [(math.sin(a) * 0.74, -math.cos(a) * 0.74, 5.02 + 0.10 * math.cos(a)) for a in np.linspace(0, 2 * PI, 60)], 0.055, si, "Head", seg=8)
    b.sphere((0, -0.79, 5.16), 0.13, ge, "Head", scale=(0.8, 0.6, 1.3), seg=14)
    for s in (1, -1):
        for k in range(4):
            b.sphere((0.80 * s, -0.10 + 0.13 * k, 5.10 + 0.17 * k), 0.30 - 0.03 * k, si, "Head", scale=(0.16, 0.45, 1.15), rot=(-0.9 + 0.22 * k, 0, 0), seg=12)


def king(b, skin, rig=None):
    royal(b, skin, "#d8d4cc", "#d8a840", "#d8d8e4", "#2f5ac0", "#2f5ac0", "#e8e4dc", "#d8dce8")


def oldking(b, skin, rig=None):
    royal(b, skin, "#6a6864", "#7a6a48", "#8a8884", "#4a4e5c", "#4a4e5c", "#9a9690", "#7c7e84")
    h = H.Hair(4)
    for s in (1, -1):
        for i in range(8):
            a = s * (0.08 + 0.13 * i)
            p = A([math.sin(a) * 0.70, math.cos(a) * 0.70, -0.31 + 0.030 * i])
            e = A([math.sin(a) * 0.34, 0.80, -1.85 + 0.15 * i])
            h.lock([p, (p + e) / 2 + [math.sin(a) * 0.12, math.cos(a) * 0.14, 0], e], 0.25, seg=10, n=12, root=0.8, full=0.4, grooves=2)
        h.lock([[0.03 * s, 0.76, -0.26], [0.25 * s, 0.84, -0.26], [0.50 * s, 0.76, -0.44], [0.62 * s, 0.80, -1.0]], 0.15, seg=10, n=14, root=0.6, full=0.3, grooves=2)
        h.lock([[0.10 * s, 0.72, 0.20], [0.28 * s, 0.77, 0.29], [0.50 * s, 0.66, 0.22], [0.62 * s, 0.62, 0.0]], 0.13, seg=8, n=10, root=0.6, full=0.4, grooves=2)
    v, f, c = h.mesh()
    b.fur.append(("Head", (v + A([0, 0, 4.62]), f, c), "#d8d4cc"))


def folka(b, skin, rig=None):
    """Townsman: tunic, leather vest, rolled sleeves, belt with a pouch."""
    C.trousers(b, "#4a4236", "canvas", z0=0.8)
    C.boots(b, "#4a3020", trim="#6a4a30", top=0.9)
    cl, le = m("cloth", "#3a6a86", 0.9), m("leather", "#5a3c24", 0.6)
    F.body(b, cl)
    F.skirt(b, "#3a6a86", 2.05, 1.40, flare=0.10)
    for s, arm, _ in SIDES:
        b.box((0.72 * s, 0, 3.18), (0.66, 1.14, 1.62), le, "Torso", bevel=0.07)
        b.box((1.5 * s, 0, 2.66), (1.09, 1.09, 0.18), m("cloth", "#d0c4a8", 0.9), arm, bevel=0.05)
        for k in range(3):
            b.cyl((0.0, -0.575, 2.75 + 0.3 * k), 0.022, 0.75, m("cloth", "#d0c4a8", 0.9), "Torso", rot=(0, PI / 2 + 0.3 * s, 0), seg=8)
    b.box((0, 0.5, 3.18), (1.6, 0.16, 1.62), le, "Torso", bevel=0.05)
    F.belt(b, le, m("metal", "#a89060", 0.4, 1.0))
    F.mantle(b, "#7a4a2a", drop=0.30)
    C.hands(b, skin)


def folkb(b, skin, rig=None):
    """Townswoman: laced dress with an apron and a shawl."""
    C.boots(b, "#5a3a28", top=0.6)
    dr, ap = m("cloth", "#8a3a4a", 0.9), m("canvas", "#cfc4ac", 0.9)
    F.body(b, m("canvas", "#cfc4ac", 0.9))
    F.skirt(b, "#8a3a4a", 2.10, 0.42, x=0.575, y=0.585, flare=0.18)
    b.box((0, 0, 2.80), (2.08, 1.12, 1.25), dr, "Torso", bevel=0.08)
    for k in range(4):
        for q in (1, -1):
            b.cyl((0, -0.585, 2.55 + k * 0.22), 0.022, 0.42, ap, "Torso", rot=(0, PI / 2 + 0.42 * q, 0), seg=8)
    b.box((0, 0, 2.18), (2.13, 1.16, 0.22), m("leather", "#5a3a28", 0.5), "Torso", bevel=0.04)
    for s, _, leg in SIDES:
        b.box((0.36 * s, -0.70, 1.35), (0.66, 0.06, 1.25), ap, leg, bevel=0.02, rot=(-0.07, 0, 0))
    F.mantle(b, "#4a6a4a", drop=0.40)
    C.hands(b, skin)


# name: builder, hairstyle, hair colour, streak colour, skin
CAST = dict(hero=(hero, "anime_shadow", "#1c1826", "#9a4cff", "#f0c8a0"), kai=(kai, "anime_villain", "#7a3ac8", "#e0c0ff", "#f0cdb0"), king=(king, "anime_storm", "#f0d890", "#fff4d0", "#f0cdb0"),
            oldking=(oldking, "anime_storm", "#c8c4bc", "#e8e4dc", "#d0b09a"), wolfkid=(wolfkid, "anime_wolf", "#8a9098", None, "#c88c64"), sharkkid=(sharkkid, "anime_bob", "#2f8ae0", None, "#8a5638"),
            birdkid=(birdkid, "anime_twintails", "#f0a030", None, "#f4d0b0"), folka=(folka, "anime_hero", "#5a3a22", None, "#e8bc94"), folkb=(folkb, "anime_hime", "#7a3420", None, "#f0c8a4"))


# ---------- weapons: hand at the origin, blade along +z ----------
def blade(b):
    """The demon king's sword: a huge cracked black blade with violet light in its heart."""
    N.riftblade(b, m("toon", "#141018", 0.2), m("glow", "#a040ff", 0.3, emit=1.0), m("toon", "#2a1a3a", 0.5), m("toonmetal", "#6a5a88", 0.3), m("aura", "#8020ff", 0.5), ln=5.6)
    h = m("toon", "#1c1424", 0.3)
    for s in (1, -1):                                                                                               # horns as the guard
        N.horn(b, [(0.35 * s, 0, 0.55), (0.95 * s, 0, 0.62), (1.35 * s, 0, 1.05), (1.30 * s, 0, 1.70)], 0.20, 4, h, m("glow", "#a040ff", 0.3, emit=1.0), None, tip_part=0.30)
    b.sphere((0, -0.10, 0.62), 0.20, m("glow", "#d080ff", 0.3, emit=1.0), None, seg=16)


def lightsword(b):
    """The king's sword of light. The blade is a horn: ridged and curved, only painted in gold light."""
    go, wh, gl = m("metal", "#e0b048", 0.28, 1.0), m("metal", "#e8e4dc", 0.3, 1.0), m("glow", "#ffc850", 0.3, emit=1.0)
    n, P, R = 90, [], []
    for i in range(n):
        u = i / (n - 1)
        P.append((0.34 * math.sin(u * 2.9) - 0.16 * u, 0, 0.62 + 5.0 * u))
        R.append(0.27 * (1 - u) ** 0.62 * (1 + 0.13 * abs(math.sin(u * 15 * PI)) ** 0.6 * (1 - u)) + 0.004)
    N.tube(b, P, lambda u: float(np.interp(u, np.linspace(0, 1, n), R)), gl, None, seg=18)
    for k in range(9):                                                                                              # dark horn shows between the ridges
        i = 5 + 8 * k
        x, _, z = P[i]
        b.cyl((x, 0, z), R[i] * 1.10, 0.045, m("horn", "#5a3c20", 0.4), None, seg=20)
    b.cyl((0, 0, -0.1), 0.11, 1.05, m("leather", "#2f4a9a", 0.5), None, seg=14)
    for k in range(5):
        b.cyl((0, 0, -0.5 + 0.2 * k), 0.128, 0.04, go, None, seg=14)
    for s in (1, -1):                                                                                               # winged guard
        for k in range(4):
            b.sphere(((0.42 + 0.22 * k) * s, 0, 0.52 + 0.11 * k), 0.34 - 0.04 * k, wh if k % 2 else go, None, scale=(1.1, 0.30, 0.42), rot=(0, -0.55 * s, 0), seg=14)
    b.cyl((0, 0, 0.52), 0.36, 0.26, go, None, rot=X90, seg=26)
    for y in (-0.16, 0.16):
        sunmark(b, (0, y, 0.52), 0.20, m("glow", "#ffe8a0", 0.3, emit=1.0), None)
    b.sphere((0, 0, -0.72), 0.17, go, None, seg=16)


def spear(b):
    """Kai's spear: a silver shaft with a zigzag head of lightning."""
    si, go, gl = m("metal", "#a89cd0", 0.3, 1.0), m("metal", "#e8c860", 0.3, 1.0), m("glow", "#ffe870", 0.3, emit=1.0)
    b.cyl((0, 0, 0.4), 0.085, 5.2, si, None, seg=14)
    for z in (-2.1, -0.6, 0.6, 2.6, 3.0):
        b.cyl((0, 0, z), 0.13, 0.12, go, None, seg=14)
    b.cyl((0, 0, -2.45), 0.12, 0.6, go, None, radius2=0.01, seg=8, rot=(PI, 0, 0))
    z = [(0.0, 3.0, 0.30), (0.30, 3.55, 0.30), (-0.16, 3.65, 0.30), (0.20, 4.35, 0.26), (-0.12, 4.42, 0.22), (0.05, 5.4, 0.02)]
    N.tube(b, [(x, 0, zz) for x, zz, _ in z], lambda u: 0.17 * (1 - u) + 0.01, gl, None, seg=6)
    for s in (1, -1):
        N.tube(b, [(0.05 * s, 0, 2.95), (0.62 * s, 0, 3.15), (0.42 * s, 0, 3.50), (0.95 * s, 0, 4.05)], lambda u: 0.10 * (1 - u) + 0.006, gl, None, seg=6)


def claw(b):
    N.claw_arm(b, -1, m("lava", "#1c0c30", 0.6), m("toon", "#1a1024", 0.3), m("glow", "#c060ff", 0.4, emit=1.0), None)


WEAPONS = dict(blade=blade, lightsword=lightsword, spear=spear, claw=claw)

if __name__ == "__main__":
    for w in sys.argv[1:] or [*CAST, *WEAPONS]:
        L.reset()
        if w in CAST:
            fn, st, col, col2, sk = CAST[w]
            rig = L.make_rig("CastRig")
            b = L.Builder(L.BONES)
            skin = L.mat("skin", sk, 0.55)
            fn(b, skin, rig)
            b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#e8c860", 0.7), streak=L.mat("streak_main", col2, 0.42) if col2 else None)
            C.finish(b, rig, "Outfit")
        else:
            b = L.Builder()
            WEAPONS[w](b)
            b.to_object("Weapon")
        L.export_glb(os.path.join(os.path.dirname(__file__), "..", "assets", f"dk_{w}.glb"))
        print("exported dk_" + w, flush=True)
