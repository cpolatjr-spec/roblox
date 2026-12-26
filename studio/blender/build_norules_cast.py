"""The cast of "In This Town, Tonight Has NO Rules": a steep street of dark green iron houses, one night a year without rules.
The hero wears a long blue coat with rows of tiny good behavior badges, laid over each other like samurai armor.
The Taker wears a brass mask with a keyhole for a mouth and a coat of 1,500 silver keys (materials metal_key*: the page can let them fly off).

Run: .venv/bin/python blender/build_norules_cast.py [names]  -> assets/nr_<name>.glb   (names: see CAST)
"""
import math
import os
import random
import sys

import bpy
import bmesh  # noqa: E402  (after bpy)
import numpy as np
from mathutils import Euler, Matrix, Vector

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
brass, steel = G.brass, G.steel


# ---------- hair for this film ----------
def anime_combed(h):
    """The best behaved hair in town: a ruler-straight parting, every lock combed the same way, one neat wave."""
    line = H.hairline(0.40, 0.02, -0.40)
    h.cap(line, off=0.06)
    H.sides(h, 0.02, line, w=0.36, sw=0.05)
    for k in range(9):                                                                  # combed back from the parting, all the way round
        az = -2.6 + 0.65 * k
        h.over(az, 0.10, H.z_to_s(-0.36 if abs(az) > 1.5 else -0.05), 0.10, 0.05, sw=0.10, lift=0.05, w=0.42)
    h.bangs(((0.72, -1.02, 0.02, 0.34), (0.72, -0.70, 0.17, 0.36), (0.72, -0.36, 0.25, 0.36), (0.74, -0.02, 0.29, 0.36), (0.78, 0.34, 0.30, 0.32), (0.95, 0.98, 0.08, 0.30)), s0=0.16, off=0.12)
    h.streak(lambda: h.bangs(((0.70, -0.52, 0.24, 0.20),), s0=0.14, off=0.17))


def anime_loose(h):
    """The same hair after a fight with a giant: every lock has its own plan."""
    H.anime_hero(h)
    h.streak(lambda: [h.spike(az, s0, H.rad(az, up) + [0.16, -0.05, 0], ln, 0.36, bend=(0.26, -0.10, 0.06), th=0.24) for az, s0, up, ln in ((0.2, 0.20, 1.9, 0.80), (1.2, 0.26, 1.3, 0.92), (-1.0, 0.28, 1.5, 0.74), (2.4, 0.30, 0.9, 0.92))])


def anime_dad(h):
    """Short and swept up, always a bit windy: he lives in the air."""
    line = H.hairline(0.42, 0.04, -0.34)
    h.cap(line, off=0.06)
    H.sides(h, 0.10, line, w=0.32)
    for az, s0, up, ln, w in ((-2.8, 0.45, 0.6, 0.44, 0.46), (2.8, 0.45, 0.6, 0.44, 0.46), (-1.8, 0.45, 0.9, 0.46, 0.46), (1.8, 0.45, 0.9, 0.46, 0.46), (3.1, 0.2, 1.4, 0.52, 0.46), (-1.2, 0.28, 1.6, 0.52, 0.44), (1.2, 0.28, 1.6, 0.52, 0.44), (-0.4, 0.30, 2.2, 0.58, 0.44), (0.4, 0.30, 2.2, 0.60, 0.44), (0.0, 0.10, 2.6, 0.60, 0.44)):
        h.spike(az, s0, H.rad(az, up), ln, w, bend=(0.05, 0.05, 0.12), th=w * 0.6)
    h.bangs(((0.0, -0.75, 0.24, 0.28), (0.1, -0.3, 0.27, 0.26)))


H.STYLES.update({"anime_combed": anime_combed, "anime_loose": anime_loose, "anime_dad": anime_dad})
H.STYLES.setdefault("anime_crop", G.anime_crop)


# ---------- keys ----------
def key_mesh(t, M, k=1.0, fancy=False):
    """One key hanging from its ring: ring at the top, shaft down, two teeth. Added to bmesh t with matrix M."""
    seg, ring = (18, 6) if fancy else (8, 4)
    rr, r = 0.085 * k, (0.022 if not fancy else 0.024) * k
    vs = [[t.verts.new(M @ Vector(((rr + r * math.cos(b)) * math.sin(a), r * math.sin(b) * 1.1, (rr + r * math.cos(b)) * math.cos(a)))) for b in np.linspace(0, 2 * PI, ring, endpoint=False)] for a in np.linspace(0, 2 * PI, seg, endpoint=False)]
    for i in range(seg):
        for j in range(ring):
            t.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % ring], vs[i][(j + 1) % ring]))

    def bx(c, s):
        q = [t.verts.new(M @ Vector((c[0] * k + x * s[0] * k / 2, c[1] * k + y * s[1] * k / 2, c[2] * k + z * s[2] * k / 2))) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            t.faces.new([q[i] for i in f])
    bx((0, 0, -0.24), (0.036, 0.036, 0.30))
    bx((0, 0, -0.115), (0.062, 0.055, 0.03))
    bx((0.052, 0, -0.365), (0.075, 0.03, 0.042))
    bx((0.045, 0, -0.295), (0.06, 0.03, 0.036))
    if fancy:
        bx((0.085, 0, -0.33), (0.03, 0.03, 0.11))
        bx((0, 0, -0.15), (0.075, 0.07, 0.022))


def key_rows(b, bone, cx, hw, hd, zs, step, mts, k=1.0, flare=lambda z: 1.0, seed=1, skip=lambda x, y, z: False):
    """Rows of keys around a body part, like the scales of a fish."""
    r = random.Random(seed)
    T = [bmesh.new() for _ in mts]
    for j, z in enumerate(zs):
        f = flare(z)
        W, D = hw * f, hd * f
        per = 4 * (W + D)
        n = int(per / step)
        for i in range(n):
            s = ((i + 0.5 * (j % 2)) / n * per) % per
            if s < 2 * W: x, y, a = -W + s, -D, 0
            elif s < 2 * W + 2 * D: x, y, a = W, -D + (s - 2 * W), PI / 2
            elif s < 4 * W + 2 * D: x, y, a = W - (s - 2 * W - 2 * D), D, PI
            else: x, y, a = -W, D - (s - 4 * W - 2 * D), -PI / 2
            if skip(cx + x, y, z): continue
            o = 0.035 + 0.05 * r.random()
            p = Vector((cx + x + math.sin(a) * o, y - math.cos(a) * o, z + 0.03 * (r.random() - 0.5)))
            M = Matrix.Translation(p) @ Euler((0, 0, a)).to_matrix().to_4x4() @ Euler((-0.10 - 0.12 * r.random(), 0.34 * (r.random() - 0.5), 0.9 * (r.random() - 0.5))).to_matrix().to_4x4()
            key_mesh(T[r.choices(range(len(mts)), weights=[7, 3, 1.2][:len(mts)])[0]], M, k * (0.85 + 0.35 * r.random()))
    for t, mt in zip(T, mts):
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        b._merge(t, mt, bone, False)


def big_key(b, p, rot, k, mt, bone, gem=None):
    t = bmesh.new()
    M = Matrix.Translation(Vector(p)) @ Euler(rot).to_matrix().to_4x4()
    key_mesh(t, M, k, fancy=True)
    for a in (-1, 1):                                                                   # a clover of rings
        key = Matrix.Translation(Vector((0.11 * k * a, 0, 0.02 * k)))
        seg, ring = 14, 5
        vs = [[t.verts.new(M @ key @ Vector(((0.055 + 0.018 * math.cos(q)) * k * math.sin(c), 0.018 * k * math.sin(q), (0.055 + 0.018 * math.cos(q)) * k * math.cos(c)))) for q in np.linspace(0, 2 * PI, ring, endpoint=False)] for c in np.linspace(0, 2 * PI, seg, endpoint=False)]
        for i in range(seg):
            for j in range(ring):
                t.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % ring], vs[i][(j + 1) % ring]))
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    b._merge(t, mt, bone, True)


def padlock(b, p, k, bone, rot=(0, 0, 0)):
    br, dk, st = m("metal", "#b07a2a", 0.34, 1.0), m("cloth", "#0c0a0c", 1.0), m("metal", "#8a94a4", 0.3, 1.0)
    x, y, z = p
    b.box(p, (0.42 * k, 0.20 * k, 0.36 * k), br, bone, bevel=0.05 * k, seg=3)
    b.box((x, y - 0.105 * k, z + 0.11 * k), (0.36 * k, 0.02, 0.03 * k), m("metal", "#e0b050", 0.25, 1.0), bone, bevel=0.005, seg=1)
    b.cyl((x, y - 0.11 * k, z), 0.055 * k, 0.03, dk, bone, rot=X90, seg=12)
    b.box((x, y - 0.11 * k, z - 0.08 * k), (0.05 * k, 0.03, 0.11 * k), dk, bone, bevel=0.005, seg=1)
    Z.tube(b, [(x - 0.13 * k, y, z + 0.14 * k), (x - 0.13 * k, y, z + 0.34 * k), (x, y, z + 0.44 * k), (x + 0.13 * k, y, z + 0.34 * k), (x + 0.13 * k, y, z + 0.14 * k)], 0.035 * k, st, bone, seg=8)
    for q in (-1, 1):
        for w in (-1, 1):
            b.sphere((x + 0.17 * k * q, y - 0.10 * k, z + 0.14 * k * w), 0.022 * k, st, bone, seg=6)


# ---------- people ----------
BADGE = ["#e2483c", "#f08a2c", "#f4c63a", "#58b85a", "#3aa8c8", "#4a6ad8", "#9a58c8"]


def badge(b, p, r, row, bone, a=0.0, tilt=0.0):
    """A tiny enamel shield with a gold rim and a star. a = the way it faces (0 = front)."""
    go, en, wh = m("metal", "#e0aa3c", 0.25, 1.0), L.mat(f"gloss_badge{row}", BADGE[row % 7], 0.25), m("plain", "#fff6e0", 0.5)
    n = Vector((math.sin(a), -math.cos(a), 0))
    q = Vector(p)
    rot = (tilt, 0, a)
    b.box(tuple(q), (r * 1.86, 0.05, r * 1.75), go, bone, bevel=r * 0.42, rot=rot, seg=2)
    b.box(tuple(q + n * 0.026), (r * 1.52, 0.05, r * 1.42), en, bone, bevel=r * 0.34, rot=rot, seg=2)
    s = q + n * 0.055
    b.box(tuple(s), (r * 0.62, 0.02, r * 0.20), wh, bone, bevel=0.004, rot=(tilt, 0.0, a), seg=1)
    b.box(tuple(s), (r * 0.20, 0.02, r * 0.66), wh, bone, bevel=0.004, rot=(tilt, 0.0, a), seg=1)


def hero(b, skin, rig=None):
    """The best behaved kid in town: a long dark blue coat buttoned to the chin, white collar, a red bow tie, and a hundred badges."""
    b.skin = skin
    main = "#24366e"
    mt, dk, li, go, wh = m("cloth", main, 0.85), m("cloth", shade(main, 0.66), 0.85), m("cloth", "#e9dcc0", 0.85), m("metal", "#e0aa3c", 0.25, 1.0), m("cloth", "#f6f2e8", 0.8)
    b.box((0, 0, 3.0), (2.04, 1.07, 2.0), mt, "Torso", bevel=0.10, seg=4)
    for z in range(5):                                                                 # five overlapping rows of badges, front and back
        zz = 2.40 + 0.29 * z
        for i in range(6):
            x = -0.80 + 0.32 * i + (0.08 if z % 2 else -0.08) * (0 if i in (0, 5) else 1)
            if abs(x) < 0.12 and z == 4: continue
            for a, y in ((0, -0.575), (PI, 0.575)):
                badge(b, (x, y - 0.016 * math.cos(a), zz), 0.165, z, "Torso", a, -0.13 * (1 if a == 0 else -1))
        for s in (1, -1):
            for i in range(3):
                badge(b, (1.055 * s, -0.30 + 0.30 * i, zz), 0.155, z, "Torso", PI / 2 * s, 0)
    b.box((0, -0.60, 3.0), (0.11, 0.07, 1.94), dk, "Torso", bevel=0.02)
    for k in range(5):
        C.button(b, 0, -0.655, 2.30 + 0.33 * k, go, r=0.062)
    for s in (1, -1):                                                                  # a starched white collar, and the bow tie
        b.box((0.30 * s, -0.56, 3.98), (0.50, 0.13, 0.26), wh, "Torso", bevel=0.05, rot=(0.25, 0.42 * s, 0.10 * s))
        b.sphere((0.19 * s, -0.68, 3.90), 0.17, m("cloth", "#d8322c", 0.7), "Torso", scale=(1.25, 0.55, 0.85), seg=14)
        b.box((0.52 * s, 0.10, 4.02), (0.60, 1.0, 0.10), wh, "Torso", bevel=0.04)
    b.sphere((0, -0.72, 3.90), 0.08, m("cloth", "#a8221f", 0.7), "Torso", seg=10)
    b.box((0, 0, 2.17), (2.13, 1.15, 0.20), m("leather", "#5a3420", 0.55), "Torso", bevel=0.05)
    G.buckle(b, (0, -0.60, 2.17), go, w=0.30, h=0.22)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.04, 1.04, 1.76), mt, arm, bevel=0.13, seg=4)
        for z in range(4):                                                             # samurai sleeves made of badges
            zz = 2.98 + 0.29 * z
            for i in range(3):
                badge(b, (x + (-0.30 + 0.30 * i), -0.545, zz), 0.155, z + 3, arm, 0, -0.13)
                badge(b, (x + (-0.30 + 0.30 * i), 0.545, zz), 0.155, z + 3, arm, PI, 0.13)
                badge(b, (x + 0.55 * s, -0.30 + 0.30 * i, zz), 0.155, z + 3, arm, PI / 2 * s, 0)
        b.box((x, 0, 4.0), (1.10, 1.10, 0.09), go, arm, bevel=0.035, seg=2)
        for z in (2.66, 2.80):
            b.box((x, 0, z), (1.075, 1.085, 0.04), dk, arm, bevel=0.015, seg=2)
        b.box((x, 0, 2.42), (1.12, 1.12, 0.30), dk, arm, bevel=0.06)
        b.box((x, 0, 2.27), (1.05, 1.05, 0.08), wh, arm, bevel=0.03)
        b.box((x, 0, 2.56), (1.14, 1.14, 0.04), go, arm, bevel=0.015, seg=2)
        for k in range(3):
            b.sphere((x + 0.57 * s, -0.26 + 0.26 * k, 2.42), 0.045, go, arm, seg=8)
        b.box((x, 0, 2.13), (0.88, 0.88, 0.32), skin, arm, bevel=0.1)
    F.skirt(b, main, 2.16, 1.02, x=0.545, y=0.56, flare=0.14)
    for s, _, leg in SIDES:
        x = 0.52 * s
        for z in range(3):                                                             # the skirt of the armor
            zz = 1.95 - 0.29 * z
            f = 1 + 0.045 * z
            for i in range(3):
                badge(b, (x + (-0.30 + 0.30 * i) * f, -0.605 * f, zz), 0.155, 6 - z, leg, 0, -0.10)
                badge(b, (x + (-0.30 + 0.30 * i) * f, 0.605 * f, zz), 0.155, 6 - z, leg, PI, 0.10)
                badge(b, (x + 0.60 * s * f, -0.30 + 0.30 * i, zz), 0.155, 6 - z, leg, PI / 2 * s, 0)
        x = 0.5 * s
        b.box((x, 0, 0.98), (0.94, 0.95, 1.2), m("canvas", "#cfc4ae", 0.9), leg, bevel=0.08, seg=4)
        b.box((x, -0.485, 1.0), (0.05, 0.03, 1.1), m("canvas", "#a89c84", 0.9), leg, bevel=0.01, seg=1)
        b.box((x, 0, 0.44), (0.90, 0.92, 0.14), wh, leg, bevel=0.04)
        sh = m("gloss", "#2a1a14", 0.2)
        b.box((x, -0.10, 0.07), (0.98, 1.26, 0.14), m("plain", "#140c0a", 0.7), leg, bevel=0.04)
        b.box((x, 0.02, 0.27), (0.94, 1.00, 0.32), sh, leg, bevel=0.11, seg=4)
        b.sphere((x, -0.40, 0.20), 0.46, sh, leg, scale=(1.0, 0.64, 0.5), seg=20, cut_below=-0.12)
        for k in range(3):
            b.cyl((x, -0.44 + k * 0.12, 0.40 + 0.03 * k), 0.022, 0.34, wh, leg, rot=(0, PI / 2, 0), seg=6)


def tess(b, skin, rig=None):
    """The little sister: lilac pajamas with yellow stars, bunny slippers."""
    b.skin = skin
    mt, tr, st = m("cloth", "#8a74d0", 0.9), m("cloth", "#f2ecff", 0.9), m("cloth", "#ffd85a", 0.8)
    b.box((0, 0, 3.0), (2.04, 1.07, 2.0), mt, "Torso", bevel=0.13, seg=4)
    F.skirt(b, "#8a74d0", 2.20, 1.55, x=0.56, y=0.58, flare=0.20)
    r = random.Random(4)
    for k in range(9):
        x, z = -0.75 + 0.19 * k, 2.35 + 1.3 * r.random()
        C.star(b, (x, -0.545, z), 0.10, st, y=-1)
        C.star(b, (x, 0.545, 2.35 + 1.3 * r.random()), 0.10, st, y=1)
    for k in range(4):
        C.button(b, 0, -0.56, 2.45 + 0.34 * k, tr, r=0.07)
    for s in (1, -1):
        b.box((0.32 * s, -0.55, 3.94), (0.54, 0.12, 0.20), tr, "Torso", bevel=0.06, rot=(0, 0.3 * s, 0))
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.06, 1.06, 1.76), mt, arm, bevel=0.15, seg=4)
        b.box((x, 0, 2.36), (1.12, 1.12, 0.20), tr, arm, bevel=0.07)
        b.box((x, 0, 2.15), (0.88, 0.88, 0.30), skin, arm, bevel=0.1)
        for k in range(3):
            C.star(b, (x - 0.2 + 0.2 * k, -0.535, 2.75 + 0.36 * k), 0.10, st, arm, y=-1)
        x = 0.5 * s
        b.box((x, 0, 1.2), (0.98, 1.0, 1.62), mt, leg, bevel=0.10, seg=4)
        b.box((x, 0, 0.56), (1.03, 1.05, 0.18), tr, leg, bevel=0.06)
        C.star(b, (x, -0.505, 1.25), 0.12, st, leg, y=-1)
        fu = m("knit", "#fbf6f0", 1.0)
        b.box((x, -0.12, 0.22), (1.02, 1.28, 0.42), fu, leg, bevel=0.18, seg=4)
        for q in (1, -1):
            b.sphere((x + 0.20 * q, -0.50, 0.52), 0.13, fu, leg, scale=(0.7, 0.5, 2.0), rot=(0.5, 0.25 * q, 0), seg=12)
            b.sphere((x + 0.16 * q, -0.76, 0.30), 0.045, m("plain", "#241c24", 0.3), leg, seg=8)
        b.sphere((x, -0.78, 0.20), 0.05, m("plain", "#e88aa0", 0.5), leg, seg=8)


def mom(b, skin, rig=None):
    """Mom: a mustard cardigan over a cream blouse, a plum skirt, the end of Dad's rope always round her wrist."""
    b.skin = skin
    G.vest(b, "#d09a2c", "#f4ecdc", "#7a4a1c", chain=False, sleeves=2.50)
    F.skirt(b, "#6a3050", 2.16, 0.70, x=0.56, y=0.58, flare=0.32)
    kn = m("knit", "#d8a234", 0.95)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.42), (1.10, 1.10, 1.18), kn, arm, bevel=0.14, seg=4)
        b.box((1.5 * s, 0, 2.86), (1.14, 1.14, 0.12), m("knit", "#a87820", 0.95), arm, bevel=0.04)
        b.box((0.5 * s, 0, 0.62), (0.80, 0.82, 1.0), m("knit", "#4a3a5a", 0.95), leg, bevel=0.1)
        b.box((0.5 * s, -0.10, 0.17), (0.94, 1.18, 0.34), m("leather", "#5a2c24", 0.5), leg, bevel=0.11, seg=4)
        b.box((0.46 * s, -0.63, 2.62), (0.42, 0.06, 0.40), m("knit", "#c08c24", 0.95), "Torso", bevel=0.03)
    b.box((0, 0, 2.20), (2.14, 1.18, 0.18), m("knit", "#a87820", 0.95), "Torso", bevel=0.05)
    ro = m("cloth", "#e0c08a", 0.95)
    for k in range(4):
        t = np.linspace(0, 2 * PI, 18)
        Z.tube(b, np.stack([-1.5 + np.sin(t) * 0.52, np.cos(t) * 0.52, np.full(18, 2.42 + 0.07 * k)], -1), 0.045, ro, "RightArm", seg=6)
    for k in range(9):                                                                 # a pearl necklace
        a = (k - 4) * 0.22
        b.sphere((math.sin(a) * 0.55, -0.60, 3.94 - 0.22 * math.cos(a)), 0.05, m("gloss", "#fff6ea", 0.15), "Torso", seg=8)


def dad(b, skin, rig=None):
    """Dad: an untucked checked shirt, braces, tartan slippers, and a rope with a sailor's knot round his waist."""
    b.skin = skin
    sh, dk, li = m("cloth", "#c8503a", 0.9), m("cloth", "#8a2c24", 0.9), m("cloth", "#f0d8b8", 0.9)
    b.box((0, 0, 3.0), (2.04, 1.08, 2.0), sh, "Torso", bevel=0.10, seg=4)
    for y in (-1, 1):
        for k in range(5):
            b.box((-0.76 + 0.38 * k, 0.545 * y, 3.0), (0.07, 0.012, 1.90), dk if k % 2 else li, "Torso", bevel=0.003, seg=1)
        for k in range(5):
            b.box((0, 0.548 * y, 2.28 + 0.38 * k), (1.92, 0.012, 0.07), li if k % 2 else dk, "Torso", bevel=0.003, seg=1)
    br, le = brass(), m("leather", "#3c2a20", 0.6)
    for s in (1, -1):
        for y in (-1, 1):
            b.box((0.52 * s, 0.575 * y, 3.08), (0.16, 0.04, 1.86), le, "Torso", bevel=0.015, seg=2)
        b.box((0.52 * s, 0, 4.02), (0.16, 1.14, 0.05), le, "Torso", bevel=0.015, seg=2)
        G.buckle(b, (0.52 * s, -0.60, 2.62), br, w=0.24, h=0.17)
        b.box((0.28 * s, -0.55, 3.94), (0.48, 0.12, 0.22), sh, "Torso", bevel=0.05, rot=(0.2, 0.4 * s, 0))
    ro = m("cloth", "#e0c08a", 0.95)
    for k in range(3):                                                                 # the rope
        t = np.linspace(0, 2 * PI, 40)
        q = (np.abs(np.cos(t)) ** 5 + np.abs(np.sin(t)) ** 5) ** (-1 / 5)
        Z.tube(b, np.stack([np.sin(t) * q * 1.08, -np.cos(t) * q * 0.60, 2.30 + 0.11 * k + 0.02 * np.sin(t * 3 + k)], -1), 0.065, ro, "Torso", seg=7)
    for a in (0, 1, 2):
        t = np.linspace(0, 2 * PI, 18)
        Z.tube(b, np.stack([0.30 + np.sin(t) * 0.14 * (1 + 0.2 * a), -0.68 - 0.05 * np.cos(t + a), 2.42 + np.cos(t) * 0.16], -1), 0.055, ro, "Torso", seg=7)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.30), (1.06, 1.06, 1.40), sh, arm, bevel=0.13, seg=4)
        for k in range(3):
            b.box((x, 0, 2.80 + 0.36 * k), (1.075, 1.075, 0.06), dk if k % 2 else li, arm, bevel=0.01, seg=1)
        b.box((x, 0, 2.62), (1.12, 1.12, 0.20), li, arm, bevel=0.06)
        b.box((x, 0, 2.28), (0.90, 0.90, 0.62), skin, arm, bevel=0.1)
        x = 0.5 * s
        b.box((x, 0, 1.22), (0.98, 1.0, 1.58), m("denim", "#3c4c72", 0.9), leg, bevel=0.08, seg=4)
        C.folds(b, m("denim", "#3c4c72", 0.9), leg, x, (0.62, 0.80, 1.2), 0.8)
        b.box((x, 0, 0.50), (0.90, 0.92, 0.14), m("knit", "#e8e0d0", 0.95), leg, bevel=0.04)
        sl, s2 = m("knit", "#3a7a5a", 1.0), m("knit", "#e0a83a", 1.0)                  # slippers
        b.box((x, -0.10, 0.06), (1.02, 1.32, 0.12), m("plain", "#e6d6b8", 0.8), leg, bevel=0.04)
        b.box((x, -0.32, 0.27), (1.00, 0.86, 0.36), sl, leg, bevel=0.15, seg=4)
        b.box((x, -0.30, 0.30), (1.02, 0.09, 0.32), s2, leg, bevel=0.03, seg=2)
        b.box((x, -0.34, 0.30), (0.10, 0.88, 0.32), s2, leg, bevel=0.03, seg=2)
        b.sphere((x, -0.70, 0.42), 0.12, s2, leg, seg=12)
    ha = m("hair_main", "#8a3e1c", 0.45)
    for k in range(9):                                                                 # a five-day beard in little tufts
        a = (k - 4) * 0.24
        b.sphere((math.sin(a) * 0.655, -math.cos(a) * 0.655, 4.12 + 0.05 * abs(k - 4) ** 1.2 * 0.6), 0.10, ha, "Head", scale=(1, 0.5, 0.9), seg=10)


def uncle(b, skin, rig=None):
    """Uncle: a striped dressing gown, curlers of sleepless hair, a lampshade for a mask (worn on top of his head)."""
    b.skin = skin
    main = "#3a6a72"
    mt, st, tr = m("cloth", main, 0.95), m("cloth", "#d8b878", 0.95), m("cloth", "#22444a", 0.95)
    b.box((0, 0, 3.0), (2.10, 1.12, 2.0), mt, "Torso", bevel=0.14, seg=4)
    b.sphere((0, -0.26, 2.68), 0.96, mt, "Torso", scale=(1.02, 0.62, 0.80), seg=28)
    for k in range(8):
        x = -0.91 + 0.26 * k
        for y in (-1, 1):
            if y < 0 and abs(x) < 0.6: continue
            b.box((x, 0.565 * y, 3.0), (0.06, 0.02, 1.9), st, "Torso", bevel=0.005, seg=1)
    b.box((0, -0.58, 3.55), (0.52, 0.06, 0.84), m("cloth", "#f0e8d8", 0.9), "Torso", bevel=0.02)
    for s in (1, -1):
        b.box((0.34 * s, -0.66, 3.40), (0.24, 0.12, 1.20), tr, "Torso", bevel=0.05, rot=(0.05, 0.30 * s, 0))
        b.sphere((0.16 * s, -0.90, 2.28), 0.16, tr, "Torso", scale=(1.4, 0.6, 0.9), seg=12)
        Z.tube(b, [(0.05 * s, -0.90, 2.24), (0.14 * s, -0.94, 1.95), (0.20 * s, -0.86, 1.62)], 0.05, tr, "Torso", seg=6)
    b.box((0, -0.05, 2.28), (2.18, 1.28, 0.22), tr, "Torso", bevel=0.07)
    F.skirt(b, main, 2.18, 0.78, x=0.57, y=0.60, flare=0.16)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.16), (1.10, 1.10, 1.68), mt, arm, bevel=0.15, seg=4)
        for k in range(3):
            b.box((x - 0.28 + 0.28 * k, 0, 3.2), (0.06, 1.115, 1.40), st, arm, bevel=0.005, seg=1)
        b.box((x, 0, 2.46), (1.18, 1.18, 0.30), tr, arm, bevel=0.08)
        b.box((x, 0, 2.18), (0.90, 0.90, 0.36), skin, arm, bevel=0.1)
        x = 0.5 * s
        b.box((x, 0, 0.74), (0.86, 0.88, 0.9), m("cloth", "#e8dcc4", 0.9), leg, bevel=0.1)
        b.box((x, -0.12, 0.20), (1.02, 1.26, 0.38), m("knit", "#a8442c", 1.0), leg, bevel=0.16, seg=4)
    hm = m("hair_main", "#8a8078", 0.5)
    r = random.Random(8)
    for k in range(26):                                                                # nine years without a pillow
        a = k / 26 * 2 * PI
        if abs(math.sin(a / 2)) < 0.30: continue
        z = 4.80 + 0.22 * r.random()
        Z.tube(b, [(math.sin(a) * 0.60, -math.cos(a) * 0.60, z), (math.sin(a) * 0.86, -math.cos(a) * 0.86, z + 0.10), (math.sin(a) * 1.02, -math.cos(a) * 1.02, z + 0.34 * r.random())], lambda t: 0.11 * (1 - 0.85 * t), hm, "Head", seg=6)
    for s in (1, -1):                                                                  # the moustache, and the bags under his eyes
        for j in range(3):
            Z.tube(b, [(0.02 * s, -0.70, 4.40), (0.22 * s, -0.76, 4.36 - 0.05 * j), (0.44 * s, -0.66, 4.30 - 0.06 * j)], lambda t: 0.075 * (1 - 0.8 * t) + 0.01, hm, "Head", seg=7)
        b.sphere((0.24 * s, -0.655, 4.46), 0.11, m("skin", "#b07a72", 0.7) if False else L.mat("plain_bag", "#a86a72", 0.8), "Head", scale=(1.1, 0.25, 0.38), seg=12)


def teacher(b, skin, rig=None):
    """The teacher: a violet twinset with a brooch, a pleated grey skirt, chalk behind her ear."""
    b.skin = skin
    main = "#6a4a9a"
    G.vest(b, main, "#f4eefc", "#3c2a5a", chain=False, sleeves=2.42)
    kn = m("knit", main, 0.95)
    for s, arm, leg in SIDES:
        b.box((1.5 * s, 0, 3.24), (1.08, 1.08, 1.52), kn, arm, bevel=0.14, seg=4)
        C.ribs(b, m("knit", "#4e3476", 0.95), arm, 1.5 * s, 2.50, 1.10, 1.10, 0.20, 10)
        b.box((0.5 * s, 0, 0.62), (0.76, 0.78, 1.0), m("knit", "#3a3448", 0.95), leg, bevel=0.1)
        b.box((0.5 * s, -0.10, 0.16), (0.90, 1.16, 0.32), m("gloss", "#2c1a34", 0.25), leg, bevel=0.11, seg=4)
        b.box((0.5 * s, 0.34, 0.10), (0.5, 0.32, 0.30), m("gloss", "#2c1a34", 0.25), leg, bevel=0.05)
    F.skirt(b, "#7c7890", 2.16, 0.86, x=0.56, y=0.58, flare=0.20)
    for s, _, leg in SIDES:
        for k in range(12):
            a = k / 12 * 2 * PI
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
            Z.tube(b, [(0.52 * s + math.sin(a) * q * 0.585 * (1 + 0.2 * v), -math.cos(a) * q * 0.605 * (1 + 0.2 * v), 2.12 - 1.24 * v) for v in (0, 0.33, 0.66, 1)], 0.028, m("cloth", "#5c5870", 0.9), leg, seg=5)
    b.sphere((0.46, -0.62, 3.55), 0.13, m("gloss", "#9ae0c8", 0.15), "Torso", scale=(1, 0.5, 1.2), seg=14)
    t = np.linspace(0, 2 * PI, 22)
    Z.tube(b, np.stack([0.46 + np.sin(t) * 0.15, np.full(22, -0.61), 3.55 + np.cos(t) * 0.18], -1), 0.03, brass(), "Torso", seg=6)
    gl = m("metal", "#d8b050", 0.25, 1.0)                                               # glasses
    for s in (1, -1):
        Z.tube(b, np.stack([0.27 * s + np.sin(t) * 0.215, -0.72 + 0.06 * np.abs(np.sin(t)), 4.68 + np.cos(t) * 0.215], -1), 0.026, gl, "Head", seg=6)
        Z.tube(b, [(0.48 * s, -0.68, 4.72), (0.64 * s, -0.40, 4.74), (0.68 * s, 0.02, 4.72)], 0.022, gl, "Head", seg=6)
    b.box((0, -0.735, 4.70), (0.12, 0.03, 0.035), gl, "Head", bevel=0.01, seg=1)
    b.cyl((0.74, -0.22, 4.88), 0.05, 0.5, m("plain", "#ffffff", 0.9), "Head", rot=(1.35, 0, 0), seg=10)


def clock_hand(b, p, ln, ang, mt, bone, y=-1, w=0.07):
    """A stitched golden clock hand: a needle with a heart at the end and a ring at the turning point."""
    x, yy, z = p
    d = (math.sin(ang), math.cos(ang))
    q = lambda k: (x + d[0] * ln * k, yy, z + d[1] * ln * k)
    b.box(q(0.45), (w * 0.62, 0.03, ln * 0.9), mt, bone, bevel=0.01, rot=(0, ang, 0), seg=1)
    b.box(q(0.74), (w * 2.0, 0.035, w * 2.0), mt, bone, bevel=0.012, rot=(0, ang + PI / 4, 0), seg=1)
    b.box(q(0.98), (w * 0.9, 0.035, w * 0.9), mt, bone, bevel=0.01, rot=(0, ang + PI / 4, 0), seg=1)
    b.cyl((x, yy, z), w * 0.95, 0.04, mt, bone, rot=X90, seg=12)


def blake(b, skin, rig=None):
    """Blake: the coolest kid in school. A white coat with gold clock hands stitched all over it, a black polo neck, collar up."""
    b.skin = skin
    wh, sd, go, bk, gt = m("cloth", "#f2efe8", 0.7), m("cloth", "#cfcac0", 0.75), m("metal", "#e8b440", 0.24, 1.0), m("knit", "#16151c", 0.95), m("cloth", "#d8a02c", 0.6)
    b.box((0, 0, 3.0), (1.98, 1.02, 2.0), bk, "Torso", bevel=0.10, seg=4)
    t = np.linspace(0, 2 * PI, 30)
    for k in range(3):
        Z.tube(b, np.stack([np.sin(t) * 0.60, -np.cos(t) * 0.52, np.full(30, 3.98 + 0.08 * k)], -1), 0.075, bk, "Torso", seg=8)
    for s in (1, -1):
        b.box((0.70 * s, -0.02, 3.0), (0.72, 1.12, 2.02), wh, "Torso", bevel=0.11, seg=4)
        b.box((0.36 * s, -0.585, 3.05), (0.10, 0.07, 1.96), go, "Torso", bevel=0.02, seg=2)
        b.box((0.47 * s, -0.62, 3.56), (0.30, 0.07, 0.80), sd, "Torso", bevel=0.03, rot=(0, 0.34 * s, 0), seg=3)
    b.box((0, 0.10, 3.0), (2.10, 0.96, 2.02), wh, "Torso", bevel=0.11, seg=4)
    r = random.Random(12)
    for (x, z, ln, an) in ((0.76, 2.40, 0.62, 0.3), (0.66, 2.42, 0.42, -0.9), (-0.74, 2.42, 0.66, -0.35), (-0.62, 2.50, 0.40, 0.8), (0.86, 3.0, 0.50, -0.2), (-0.86, 3.05, 0.52, 0.15)):
        clock_hand(b, (x, -0.605, z), ln, an, go, "Torso")
    for k in range(12):                                                                # the back is one whole clock face
        a = k * PI / 6
        b.box((math.sin(a) * 0.74, 0.60, 3.02 + math.cos(a) * 0.74), (0.07, 0.03, 0.20 if k % 3 else 0.30), go, "Torso", bevel=0.01, rot=(0, a, 0), seg=1)
    Z.tube(b, np.stack([np.sin(t) * 0.92, np.full(30, 0.60), 3.02 + np.cos(t) * 0.92], -1), 0.03, go, "Torso", seg=6)
    clock_hand(b, (0, 0.62, 3.02), 0.70, 0.5, go, "Torso", w=0.10)
    clock_hand(b, (0, 0.63, 3.02), 0.48, -1.1, go, "Torso", w=0.12)

    def col(off, top):
        def f(u, v):
            a = PI * (0.24 + 1.52 * u)
            q = 0.86 + 0.20 * v + off
            return (math.sin(a) * q, -math.cos(a) * q * 0.78 + 0.02, 3.88 + top * v * (0.70 + 0.30 * math.cos(a + PI)))
        return f
    F.sheet(b, col(0, 0.66), 30, 5, wh, "Torso", th=0.07)
    F.sheet(b, col(-0.07, 0.62), 30, 5, gt, "Torso", th=0.03)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.05, 1.05, 1.76), wh, arm, bevel=0.13, seg=4)
        b.box((x, 0, 2.48), (1.15, 1.15, 0.34), sd, arm, bevel=0.07)
        for z in (2.34, 2.62):
            b.box((x, 0, z), (1.17, 1.17, 0.05), go, arm, bevel=0.02, seg=2)
        b.box((x, 0, 2.17), (0.88, 0.88, 0.36), skin, arm, bevel=0.1)
        for (dx, z, ln, an) in ((-0.2, 2.78, 0.60, 0.25), (0.18, 2.86, 0.44, -0.7), (0.05, 3.44, 0.42, 0.5)):
            clock_hand(b, (x + dx, -0.54, z), ln, an, go, arm)


        def sk(v0, v1, off, s=s):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = PI * (0.16 + 1.68 * u)
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                k = 1 + 0.26 * v + 0.05 * v * math.sin(a * 5 + s)
                return (0.52 * s + math.sin(a) * q * (0.565 + off) * k, -math.cos(a) * q * (0.57 + off) * k, 2.16 - 1.62 * v)
            return f
        F.sheet(b, sk(0, 1, 0), 40, 9, wh, leg, th=0.06)
        F.sheet(b, sk(0.92, 0.99, 0.014), 40, 2, go, leg, th=0.06)
        for (dx, z, ln, an) in ((0.1, 1.2, 0.62, 0.2), (-0.15, 1.3, 0.42, -0.6)):
            clock_hand(b, (0.52 * s + dx, 0.74, z), ln, an, go, leg)
        x = 0.5 * s
        b.box((x, 0, 1.2), (0.92, 0.94, 1.6), m("denim", "#2a2a3a", 0.9), leg, bevel=0.08, seg=4)
        sn = m("leather", "#f4f0e6", 0.45)
        b.box((x, -0.10, 0.08), (1.02, 1.30, 0.16), m("plain", "#ffffff", 0.6), leg, bevel=0.05)
        b.box((x, 0.0, 0.40), (0.96, 1.02, 0.52), sn, leg, bevel=0.13, seg=4)
        b.sphere((x, -0.42, 0.26), 0.46, sn, leg, scale=(1.0, 0.64, 0.56), seg=20, cut_below=-0.12)
        b.box((x, 0, 0.44), (0.99, 0.34, 0.12), go, leg, bevel=0.03, seg=2)


def grandma(b, skin, rig=None):
    """Grandma: a coral dress with white daisies, a crocheted shawl, striped stockings, pearl earrings."""
    b.skin = skin
    G.vest(b, "#e0604a", "#e0604a", "#8a2c30", chain=False, sleeves=2.75)
    F.skirt(b, "#e0604a", 2.16, 0.92, x=0.57, y=0.60, flare=0.34)
    wh, ye = m("plain", "#fffaf0", 0.7), m("plain", "#ffc83a", 0.6)
    r = random.Random(2)

    def daisy(p, bone, y=-1, s=0.075):
        for k in range(6):
            a = k * PI / 3
            b.sphere((p[0] + math.sin(a) * s, p[1], p[2] + math.cos(a) * s), s * 0.62, wh, bone, scale=(1, 0.3, 1), seg=7)
        b.sphere((p[0], p[1] + 0.012 * y, p[2]), s * 0.55, ye, bone, scale=(1, 0.4, 1), seg=7)
    for k in range(9):
        daisy((-0.8 + 0.2 * k, -0.585, 2.42 + 0.75 * r.random()), "Torso")
    for s, arm, leg in SIDES:
        for k in range(8):
            v = 0.15 + 0.75 * r.random()
            daisy((0.52 * s + 0.40 * (r.random() * 2 - 1), -0.60 * (1 + 0.34 * v) - 0.04, 2.16 - 1.24 * v), leg, s=0.085)
        for k in range(5):
            b.box((0.5 * s, 0, 0.42 + 0.15 * k), (0.80, 0.82, 0.155), m("knit", "#fbf2e2" if k % 2 else "#5a8a6a", 0.95), leg, bevel=0.03, seg=2)
        b.box((0.5 * s, -0.10, 0.17), (0.92, 1.18, 0.34), m("leather", "#6a2430", 0.5), leg, bevel=0.12, seg=4)
        b.sphere((0.69 * s, 0, 4.38), 0.08, m("gloss", "#fff6ea", 0.12), "Head", seg=10)
    F.mantle(b, "#7fb8a4", x=1.15, y=0.73, drop=0.80, hem="#fbf2e2", kind="knit")
    for s in (1, -1):
        b.sphere((0.17 * s, -0.82, 3.86), 0.13, m("knit", "#fbf2e2", 0.9), "Torso", scale=(1.3, 0.6, 0.9), seg=10)


def mayor(b, skin, rig=None):
    """The mayor: a cream suit with a wide green sash, a chain of office, and a very friendly moustache."""
    b.skin = skin
    main = "#e4d4b0"
    G.vest(b, main, main, "#b89a5a", belly=0.92, tie="#2c6a4a", chain=False, sleeves=2.36)
    go, gr = m("metal", "#e8b440", 0.24, 1.0), m("cloth", "#1f6a48", 0.7)
    b.box((0.10, -0.72, 3.06), (0.42, 0.10, 2.30), gr, "Torso", bevel=0.03, rot=(0.0, -0.62, 0), seg=2)
    b.box((0.10, 0.62, 3.06), (0.42, 0.08, 2.30), gr, "Torso", bevel=0.03, rot=(0.0, 0.62, 0), seg=2)
    for k in range(15):                                                                # the chain of office
        a = (k - 7) * 0.20
        b.cyl((math.sin(a) * 0.74, -0.66 - 0.18 * math.cos(a), 3.98 - 0.72 * math.cos(a)), 0.085, 0.05, go, "Torso", rot=X90, seg=12)
    b.cyl((0, -0.92, 3.10), 0.21, 0.07, go, "Torso", rot=X90, seg=24)
    b.box((0, -0.96, 3.10), (0.09, 0.04, 0.24), m("gloss", "#1f6a48", 0.2), "Torso", bevel=0.02, seg=2)
    G.legs(b, "#d8c69c", "#4a2f20", "#b89a5a", knee=False, harness=False)
    G.hands(b, skin, z=2.2, h=0.4)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.44), (1.12, 1.12, 0.16), m("cloth", "#ffffff", 0.8), arm, bevel=0.05)
    face_mayor(b)
    ha = m("cloth", "#2c4a3c", 0.7)                                                     # a tall iron-green hat
    b.cyl((0, 0, 5.18), 1.02, 0.09, ha, "Head", seg=40)
    b.cyl((0, 0, 5.62), 0.66, 0.90, ha, "Head", radius2=0.74, seg=40)
    b.cyl((0, 0, 5.32), 0.70, 0.18, go, "Head", seg=40)


def face_mayor(b):
    mo = m("hair_main", "#a8642c", 0.5)
    for s in (1, -1):
        for j in range(5):
            Z.tube(b, [(0.02 * s, -0.70, 4.44 - 0.02 * j), (0.26 * s, -0.82 + 0.02 * j, 4.38 - 0.045 * j), (0.52 * s, -0.74 + 0.03 * j, 4.36 - 0.02 * j), (0.70 * s, -0.62, 4.52 + 0.02 * j), (0.62 * s, -0.60, 4.62)],
                   lambda t: 0.085 * (1 - 0.75 * t) + 0.012, mo, "Head", seg=8)
        for k in range(5):
            b.sphere((0.68 * s, -0.26 + 0.12 * k, 4.66 - 0.05 * k), 0.15, mo, "Head", scale=(0.55, 1, 1.3), seg=10)
    for k in range(9):
        a = PI + (k - 4) * 0.30
        b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.66, 4.62 - 0.05 * (k % 2)), 0.18, mo, "Head", scale=(1, 0.7, 1.5), seg=10)


def mayorp(b, skin, rig=None):
    """The mayor at bedtime: sky blue pajamas with little keys printed on them, and a nightcap."""
    b.skin = skin
    main = "#7ab0d8"
    mt, tr, pr = m("cloth", main, 0.95), m("cloth", "#f6f2e8", 0.9), m("cloth", "#e0a83a", 0.8)
    b.box((0, 0, 3.0), (2.06, 1.10, 2.0), mt, "Torso", bevel=0.13, seg=4)
    b.sphere((0, -0.28, 2.70), 0.94, mt, "Torso", scale=(1.02, 0.62, 0.84), seg=28)
    t = bmesh.new()
    r = random.Random(9)
    for k in range(16):
        x, z = -0.86 + 0.115 * k, 2.45 + 1.35 * r.random()
        y = -0.60 - max(0, 0.58 * math.sqrt(max(0, 1 - (x / 0.96) ** 2 - ((z - 2.7) / 0.79) ** 2)) - 0.28)
        for yy, a in ((y, 0), (0.56, PI)):
            key_mesh(t, Matrix.Translation(Vector((x, yy, z))) @ Euler((0, r.random() * 6, a)).to_matrix().to_4x4() @ Matrix.Diagonal((1, 0.5, 1, 1)), 0.62)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    b._merge(t, pr, "Torso", False)
    for s, arm, leg in SIDES:
        b.box((0.30 * s, -0.58, 3.92), (0.50, 0.12, 0.24), tr, "Torso", bevel=0.06, rot=(0, 0.35 * s, 0))
        b.box((1.5 * s, 0, 3.12), (1.07, 1.07, 1.76), mt, arm, bevel=0.15, seg=4)
        b.box((1.5 * s, 0, 2.38), (1.13, 1.13, 0.20), tr, arm, bevel=0.07)
        b.box((1.5 * s, 0, 2.16), (0.88, 0.88, 0.32), skin, arm, bevel=0.1)
        b.box((0.5 * s, 0, 1.18), (1.0, 1.02, 1.66), mt, leg, bevel=0.11, seg=4)
        b.box((0.5 * s, 0, 0.52), (1.05, 1.07, 0.18), tr, leg, bevel=0.06)
        b.box((0.5 * s, -0.10, 0.20), (0.84, 1.04, 0.40), skin, leg, bevel=0.14, seg=4)
    face_mayor(b)
    ca = m("knit", "#5a90c0", 0.95)
    Z.tube(b, [(0, 0.02, 5.08), (0.02, 0.05, 5.62), (0.28, 0.10, 6.0), (0.72, 0.12, 6.0), (1.0, 0.10, 5.66)], lambda q: 0.70 * (1 - 0.86 * q) + 0.02, ca, "Head", seg=22)
    q = np.linspace(0, 2 * PI, 30)
    Z.tube(b, np.stack([np.sin(q) * 0.70, -np.cos(q) * 0.70, np.full(30, 5.10)], -1), 0.13, m("knit", "#f6f2e8", 1.0), "Head", seg=10)
    b.sphere((1.06, 0.10, 5.52), 0.20, m("knit", "#f6f2e8", 1.0), "Head", seg=14)


def taker(b, skin, rig=None):
    """The Taker: a brass mask with a keyhole for a mouth, a crown of great keys, padlocks on his shoulders, and the coat."""
    bk, li, br, bd = m("cloth", "#12141e", 0.9), m("cloth", "#3a1218", 0.9), m("metal", "#c08a34", 0.30, 1.0), m("metal", "#7a5420", 0.4, 1.0)
    K = [L.mat("metal_key", "#c4ccd8", 0.22, 1.0), L.mat("metal_keyd", "#7c8698", 0.28, 1.0), L.mat("metal_keyb", "#d8a646", 0.25, 1.0)]
    b.box((0, 0, 3.0), (2.10, 1.12, 2.02), bk, "Torso", bevel=0.08, seg=3)
    b.box((0, -0.57, 3.0), (0.30, 0.06, 1.95), li, "Torso", bevel=0.015)
    gap = lambda x, y, z: y < 0 and abs(x) < 0.17 + 0.05 * max(0, 2.2 - z)
    key_rows(b, "Torso", 0, 1.06, 0.57, np.arange(3.98, 2.30, -0.165), 0.150, K, 1.0, seed=3, skip=gap)
    for s in (1, -1):                                                                  # chains across the chest
        for j in range(2):
            P = [np.array((0.95 * s, -0.66, 3.80 - 0.32 * j)), np.array((0.45 * s, -0.86, 3.30 - 0.36 * j)), np.array((0, -0.88, 3.10 - 0.36 * j))]
            for k in range(8):
                u = k / 7.5
                p = P[0] * (1 - u) ** 2 + P[1] * 2 * u * (1 - u) + P[2] * u * u
                t = np.linspace(0, 2 * PI, 12)
                Z.tube(b, np.stack([p[0] + np.sin(t) * 0.09, p[1] + (np.cos(t) * 0.05 if k % 2 else 0 * t), p[2] + np.cos(t) * (0.055 if k % 2 == 0 else 0.03)], -1), 0.022, br, "Torso", seg=6)
    padlock(b, (0, -0.92, 2.76), 1.25, "Torso")

    def col(off, top):
        def f(u, v):
            a = PI * (0.17 + 1.66 * u)
            q = 0.90 + 0.34 * v + off
            return (math.sin(a) * q, -math.cos(a) * q * 0.80 + 0.04, 3.90 + top * v * (0.66 + 0.34 * math.cos(a + PI)))
        return f
    F.sheet(b, col(0, 1.0), 34, 7, bk, "Torso", th=0.08)
    F.sheet(b, col(-0.09, 0.96), 34, 7, li, "Torso", th=0.03)
    for k in range(17):                                                                # big keys along the edge of the collar
        a = PI * (0.17 + 1.66 * k / 16)
        big_key(b, (math.sin(a) * 1.28, -math.cos(a) * 1.02 + 0.04, 3.90 + 1.0 * (0.66 + 0.34 * math.cos(a + PI)) + 0.02), (0, 0, a), 1.15, K[k % 2], "Torso")
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.04, 1.04, 1.76), bk, arm, bevel=0.10, seg=3)
        key_rows(b, arm, x, 0.545, 0.545, np.arange(3.94, 2.62, -0.165), 0.150, K, 0.98, seed=5 + s)
        b.box((x, 0, 2.38), (1.16, 1.16, 0.34), br, arm, bevel=0.07)                    # brass cuffs with rivets
        for z in (2.24, 2.52):
            b.box((x, 0, z), (1.22, 1.22, 0.06), bd, arm, bevel=0.02, seg=2)
        for k in range(12):
            a = k / 12 * 2 * PI
            q = (abs(math.cos(a)) ** 8 + abs(math.sin(a)) ** 8) ** (-1 / 8)
            b.sphere((x + math.sin(a) * q * 0.585, math.cos(a) * q * 0.585, 2.38), 0.04, bd, arm, seg=7)
        for k in range(3):                                                             # shoulders: three heavy padlocks
            padlock(b, (x + 0.12 * s + 0.20 * (k - 1) * s, -0.36 + 0.36 * k, 4.14 - 0.05 * abs(k - 1)), 1.45, arm)
        F.skirt(b, "#12141e", 2.18, 0.10, x=0.555, y=0.575, flare=0.22)if s > 0 else None
        key_rows(b, leg, 0.52 * s, 0.565, 0.585, np.arange(2.22, 0.42, -0.165), 0.152, K, 1.05, flare=lambda z: 1 + 0.22 * (2.18 - z) / 2.08, seed=11 + s, skip=lambda x, y, z, s=s: x * s < -0.02 or gap(x, y, z))
        b.box((0.5 * s, -0.10, 0.18), (0.98, 1.34, 0.36), bd, leg, bevel=0.12, seg=3)
        b.box((0.5 * s, -0.46, 0.28), (0.80, 0.62, 0.30), br, leg, bevel=0.11, seg=3)
        for k in range(3):
            b.sphere((0.5 * s - 0.24 + 0.24 * k, -0.76, 0.32), 0.05, bd, leg, seg=8)
        for k in range(3):
            big_key(b, (0.5 * s - 0.3 + 0.3 * k, -0.80, 1.05), (0, 0.1 * (k - 1), 0), 1.6, K[k % 3], leg)
    # ---- the mask ----
    t = np.linspace(0, 2 * PI, 44)
    for z, r, w in ((5.14, 0.685, 0.05), (4.10, 0.69, 0.055)):
        Z.tube(b, np.stack([np.sin(t) * r, -np.cos(t) * r, np.full(44, z)], -1), w, bd, "Head", seg=8)
    for k in range(20):
        a = k / 20 * 2 * PI
        for z in (5.06, 4.20):
            b.sphere((math.sin(a) * 0.685, -math.cos(a) * 0.685, z), 0.034, bd, "Head", seg=7)
    b.box((0, -0.70, 4.97), (0.12, 0.10, 0.46), br, "Head", bevel=0.035)                # nose ridge and scrolls on the cheeks
    for s in (1, -1):
        Z.tube(b, [(0.03 * s, -0.71, 4.96), (0.24 * s, -0.71, 5.05), (0.46 * s, -0.58, 4.99), (0.60 * s, -0.38, 4.86)], 0.05, br, "Head", seg=8)
        for q, z in ((0.17, 4.36), (0.10, 4.27)):
            u = np.linspace(0, 4.2, 26)
            an = 0.78 * s + (0.05 + 0.055 * u / 1.4) * np.cos(u) * s * 1.4
            Z.tube(b, np.stack([np.sin(an) * 0.69, -np.cos(an) * 0.69, z + (0.03 + 0.045 * u / 1.4) * np.sin(u)], -1), 0.022, bd, "Head", seg=6)
        b.box((0.68 * s, 0.02, 4.62), (0.10, 0.42, 0.80), bd, "Head", bevel=0.04)      # hinges
        for z in (4.36, 4.62, 4.88):
            b.cyl((0.74 * s, -0.02, z), 0.07, 0.16, br, "Head", seg=12)
        padlock(b, (0.80 * s, 0.10, 4.16), 0.62, "Head")
    b.cyl((0, -0.67, 4.30), 0.235, 0.12, br, "Head", rot=X90, seg=36)                   # the keyhole mouth on its own plate
    b.box((0, -0.67, 4.12), (0.34, 0.11, 0.30), br, "Head", bevel=0.05)
    Z.tube(b, np.stack([np.sin(t) * 0.235, np.full(44, -0.725), 4.30 + np.cos(t) * 0.235], -1), 0.03, bd, "Head", seg=7)
    ho = L.mat("glow_mouth", "#ff2414", 1.0)
    b.cyl((0, -0.725, 4.34), 0.115, 0.03, ho, "Head", rot=X90, seg=24)
    b.box((0, -0.725, 4.19), (0.115, 0.03, 0.26), ho, "Head", bevel=0.012, seg=1)
    for k in range(4):
        a = PI / 4 + k * PI / 2
        b.sphere((math.sin(a) * 0.185, -0.735, 4.30 + math.cos(a) * 0.185), 0.024, bd, "Head", seg=7)
    for k in range(11):                                                                # the crown: a fan of great keys
        a = (k - 5) * 0.29
        ln = 3.0 if k % 2 == 0 else 2.2
        d = np.array((math.sin(a), 0, math.cos(a)))
        big_key(b, tuple(np.array((0, 0.10, 4.66)) + d * (0.62 + 0.375 * ln)), (0, a, 0), ln, K[2] if k % 2 == 0 else K[0], "Head")
    b.sphere((0, 0.04, 5.04), 0.68, bd, "Head", scale=(1, 1, 0.42), cut_below=-0.02, seg=30)


def folka(b, skin, rig=None):
    """Townsman: a rust-red work jacket, a scarf and iron-toed boots."""
    b.skin = skin
    G.vest(b, "#a8482c", "#e4dccb", "#4a2418", chain=False, sleeves=2.45)
    G.legs(b, "#4a4a52", "#3a2a20", "#2c1f18", knee=False, harness=False)
    C.scarf(b, "#e0a02a", "#f0e4c8", tail=0.8)


def folkb(b, skin, rig=None):
    """Townswoman: a teal dungaree dress over a striped jumper."""
    b.skin = skin
    G.vest(b, "#2c7a80", "#f4e6d0", "#1c4a4e", chain=False, sleeves=2.45)
    for s, arm, _ in SIDES:
        for k in range(4):
            b.box((1.5 * s, 0, 2.86 + 0.28 * k), (1.075, 1.075, 0.12), m("cloth", "#d8602c", 0.9), arm, bevel=0.02, seg=2)
    G.dress(b, "#2c7a80", "#f4e6d0", "#d8602c", "#f4e6d0")


def tin(b, glow="#ffb040"):
    """A cake tin as a mask: fluted, dented, two eye holes and a zigzag mouth cut out with scissors; light from the inside."""
    st, dk, gl = m("metal", "#aab4c0", 0.32, 1.0), m("metal", "#6a7482", 0.4, 1.0), L.mat("glow_mask", glow, 1.0)
    b.cyl((0, 0, 4.72), 0.80, 1.02, st, "Head", radius2=0.72, seg=30)
    b.cyl((0, 0, 4.22), 0.88, 0.07, dk, "Head", seg=30)
    b.cyl((0, 0, 5.24), 0.76, 0.06, dk, "Head", seg=30)
    for k in range(26):
        a = k / 26 * 2 * PI
        if abs(a) < 0.75 or abs(a - 2 * PI) < 0.75: continue
        Z.tube(b, [(math.sin(a) * 0.82, -math.cos(a) * 0.82, 4.26), (math.sin(a) * 0.735, -math.cos(a) * 0.735, 5.20)], 0.05, st, "Head", seg=6)
    for s in (1, -1):
        b.cyl((0.27 * s, -0.755, 4.86), 0.13, 0.08, gl, "Head", rot=X90, seg=18)
    for k in range(5):
        b.box((-0.30 + 0.15 * k, -0.775, 4.50 + (0.05 if k % 2 else -0.05)), (0.13, 0.08, 0.08), gl, "Head", bevel=0.01, rot=(0, 0.6 * (-1) ** k, 0), seg=1)


def crowd(b, skin, rig=None):
    """One masked neighbour, only for the crowd far away."""
    folka(b, skin, rig)
    tin(b)


HAIR = "#b85a24"
CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_combed", HAIR, "#e89048", "#f2bd94"), "herol": (hero, "anime_loose", HAIR, "#f0a050", "#f2bd94"), "tess": (tess, "anime_twintails", HAIR, None, "#f6c8a2"),
    "mom": (mom, "anime_hanabun", "#8a3e1c", "#c86a30", "#eeb88e"), "dad": (dad, "anime_dad", "#8a3e1c", None, "#e4a87c"), "uncle": (uncle, None, None, None, "#e8b48c"),
    "teacher": (teacher, "anime_buns", "#2c2234", "#8a5ac8", "#dca47c"), "blake": (blake, "anime_storm", "#c8d0dc", "#ffffff", "#f4c8a8"), "grandma": (grandma, "anime_bob", "#e4e0ea", None, "#eec0a0"),
    "mayor": (mayor, None, None, None, "#f0b896"), "mayorp": (mayorp, None, None, None, "#f0b896"), "taker": (taker, None, None, None, None),
    "folka": (folka, "anime_crop", "#4a2c1c", None, "#d89c74"), "folkb": (folkb, "anime_bob", "#c8883a", None, "#f0bc94"), "crowd": (crowd, None, None, None, "#d89c74"),
}


def main(names):
    for w in names or CAST:
        L.reset()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        skin = L.mat("skin", sk, 0.55) if sk else L.mat("metal_mask", "#b98434", 0.30, 1.0)
        fn(b, skin, rig)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        if st:
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#f0c04a", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        C.finish(b, rig, "Outfit")
        if w == "crowd":
            for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
                md = ob.modifiers.new("Lite", "DECIMATE")
                md.ratio = 0.22
                bpy.context.view_layer.objects.active = ob
                bpy.ops.object.modifier_move_to_index(modifier="Lite", index=0)
                bpy.ops.object.modifier_apply(modifier="Lite")
        L.export_glb(os.path.join(OUT, f"nr_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
