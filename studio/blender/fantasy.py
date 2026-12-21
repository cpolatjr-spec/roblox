"""Epic-fantasy outfits for the blocky characters, made to go with the anime hairstyles. Original designs, no film costumes.

Same use as clothes.py:   import fantasy as F;  F.ranger(b, skin);  b.head(...);  hair.add(...);  C.finish(b, rig, name)
Outfits: ranger, elf, knight, dwarf, dark_lord, sorceress. Colours are arguments.
Test models: .venv/bin/python blender/fantasy.py -> assets/outfit_<name>.glb (with a head and an anime hairstyle)
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
import clothes as C  # noqa: E402
import hair as H  # noqa: E402
from clothes import SIDES, X90, Y90, m, shade  # noqa: E402

PI = math.pi


# ---------- building blocks ----------
def sheet(b, fn, nu, nv, mt, bone="Torso", th=0.05):
    """Cloth: fn(u, v) -> point, u and v from 0 to 1. Gets a thickness, so it shows from both sides."""
    t = bmesh.new()
    g = [[t.verts.new(fn(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            t.faces.new((g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1]))
    t.normal_update()
    bmesh.ops.solidify(t, geom=list(t.faces), thickness=th)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    b._merge(t, mt, bone, smooth=True)


def cloak(b, main, lining=None, hem=None, top=0.95, bottom=1.95, z1=0.35, torn=0.0, seed=1):
    """Long cloak hanging behind the body with deep folds; torn > 0 gives a ragged edge. lining = inner colour, hem = edge trim."""
    rnd = random.Random(seed)
    jag = [rnd.uniform(0, 1) for _ in range(61)]

    def fn(off, v0=0.0, v1=1.0):
        def f(u, v):
            v = v0 + (v1 - v0) * v
            a = u * 2 - 1
            e = v ** 0.8
            w = top + (bottom - top) * e
            fold = 0.13 * e * math.sin(a * 13 + 0.6) + 0.05 * e * math.sin(a * 29)
            z = 4.05 - (4.05 - z1 - torn * jag[round(u * 60)] * v ** 6) * v
            y = 0.50 + 0.22 * min(1, v * 6) + 0.42 * v ** 1.6 + fold - 0.30 * e * abs(a) ** 3
            return (a * w, y + off, z)
        return f
    sheet(b, fn(0.03), 60, 26, m("cloth", main, 0.9), th=0.05)
    if lining:
        sheet(b, fn(-0.035), 60, 26, m("canvas", lining, 0.9), th=0.03)
    if hem:
        sheet(b, fn(0.03, 0.93, 0.985), 60, 2, m("metal", hem, 0.35, 1.0), th=0.13)


def mantle(b, main, x=1.12, y=0.70, drop=0.62, hem=None, kind="cloth"):
    """Cloth collar lying over chest and shoulders."""
    def fn(v0, v1, off):
        def f(u, v):
            v = v0 + (v1 - v0) * v
            a = 2 * PI * u
            q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
            k = min(1, v * 2.2)
            r = 0.62 + 0.38 * k
            fold = 1 + 0.035 * v * math.sin(a * 11)
            return (math.sin(a) * q * (x + off) * r * fold, -math.cos(a) * q * (y + off) * (0.70 + 0.30 * k) * fold, 4.16 - 0.10 * k - drop * max(0, v - 0.35) / 0.65)
        return f
    sheet(b, fn(0, 1, 0), 56, 10, m(kind, main, 0.9), th=0.05)
    if hem:
        sheet(b, fn(0.90, 0.99, 0.012), 56, 2, m("metal", hem, 0.35, 1.0), th=0.09)


def skirt(b, main, z0, z1, x=0.55, y=0.55, flare=0.10, hem=None, kind="cloth", gap=False):
    """Robe or tunic skirt, half on each leg so the character can walk."""
    for s, _, leg in SIDES:
        def fn(v0, v1, off):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = 2 * PI * u
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                k = 1 + flare * v + 0.05 * v * math.sin(a * 9 + s)
                return (0.52 * s + math.sin(a) * q * (x + off) * k, -math.cos(a) * q * (y + off) * k, z0 + (z1 - z0) * v)
            return f
        sheet(b, fn(0, 1, 0), 48, 10, m(kind, main, 0.9), leg, th=0.05)
        if hem:
            sheet(b, fn(0.90, 0.99, 0.012), 48, 2, m("metal", hem, 0.35, 1.0), leg, th=0.08)


def around(cx, hw, hd, z0, z1, step, row):
    """Staggered points on the four sides of a box: (point, yaw) for scales, rings and studs."""
    out = []
    for j in range(int((z1 - z0) / row) + 1):
        z = z1 - j * row
        for yaw, ln, dp in ((0, hw, hd), (PI / 2, hd, hw), (PI, hw, hd), (-PI / 2, hd, hw)):
            n = int(2 * ln / step)
            for i in range(n):
                u = -ln + (i + 0.5 + 0.5 * (j % 2)) * 2 * ln / n
                if u < ln:
                    out.append(((cx + math.cos(yaw) * u + math.sin(yaw) * dp, math.sin(yaw) * u - math.cos(yaw) * dp, z), yaw))
    return out


def mail(b, mt, bone, cx, hw, hd, z0, z1, step=0.15):
    """Chain mail: small overlapping rings all around."""
    for (x, y, z), yaw in around(cx, hw, hd, z0, z1, step, step * 0.72):
        t = bmesh.new()
        R, r, n = step * 0.44, step * 0.13, 10
        g = [[t.verts.new(((R + r * math.cos(q * PI / 2)) * math.sin(2 * PI * i / n), r * math.sin(q * PI / 2), (R + r * math.cos(q * PI / 2)) * math.cos(2 * PI * i / n))) for q in range(4)] for i in range(n)]
        for i in range(n):
            for q in range(4):
                t.faces.new((g[i][q], g[i][(q + 1) % 4], g[(i + 1) % n][(q + 1) % 4], g[(i + 1) % n][q]))
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        b._place(t, (x, y, z), (0.35, 0, yaw))
        b._merge(t, mt, bone, smooth=True)


def scales(b, mts, bone, cx, hw, hd, z0, z1, step=0.25):
    """Overlapping leaf-shaped scales all around."""
    for i, ((x, y, z), yaw) in enumerate(around(cx, hw, hd, z0, z1, step, step * 0.62)):
        b.sphere((x, y, z), step * 0.62, mts[i * 7 % len(mts)], bone, scale=(0.84, 0.20, 1.15), rot=(-0.20, 0, yaw), seg=10)


def pauldron(b, mt, trim, layers=3, r=0.66, spike=None):
    """Layered shoulder plates on both arms."""
    for s, arm, _ in SIDES:
        x = 1.5 * s
        for k in range(layers):
            z, rr = 3.84 - 0.22 * (layers - 1 - k), r * (1.06 - 0.045 * k)                                             # lowest plate first, each one overlaps it
            b.sphere((x + 0.05 * s, 0, z), rr, mt, arm, scale=(1.0, 1.0, 0.66), seg=36, cut_below=0.0, rot=(0, 0.16 * s, 0))

            def rim(u, v, x=x, z=z, rr=rr, s=s):
                a, q = 2 * PI * u, 2 * PI * v
                k_ = rr + 0.045 * math.cos(q)
                return (x + 0.05 * s + math.cos(a) * k_, math.sin(a) * k_, z - math.cos(a) * k_ * 0.16 * s + 0.045 * math.sin(q))
            sheet(b, rim, 48, 8, trim, arm, th=0.005)
        if spike:
            for k, (a, ln) in enumerate(((-0.5, 0.55), (0.1, 0.8), (0.7, 0.6))):
                b.cyl((x + 0.34 * s + 0.10 * k * s, (k - 1) * 0.34, 4.28), 0.12, ln, spike, arm, radius2=0.005, seg=10, rot=(-a * 0.5, 0.65 * s, 0))


def bracers(b, mt, trim, z0=2.32, z1=2.95):
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, (z0 + z1) / 2), (1.08, 1.08, z1 - z0), mt, arm, bevel=0.08)
        for z in (z0 + 0.03, z1 - 0.03):
            b.box((x, 0, z), (1.13, 1.13, 0.08), trim, arm, bevel=0.03)
        for k in range(3):
            b.box((x, -0.555, z0 + 0.16 + k * 0.16), (0.46, 0.04, 0.05), trim, arm, bevel=0.015, rot=(0, 0.5 * (-1) ** k, 0))


def belt(b, mt, buckle, z=2.18, h=0.24, pouches=True):
    b.box((0, 0, z), (2.12, 1.14, h), mt, "Torso", bevel=0.04)
    b.cyl((0, -0.60, z), h * 0.82, 0.07, buckle, "Torso", rot=X90, seg=24)
    b.cyl((0, -0.63, z), h * 0.55, 0.07, mt, "Torso", rot=X90, seg=24)
    if pouches:
        for x in (0.62, -0.66):
            b.box((x, -0.64, z - 0.05), (0.34, 0.2, 0.36), mt, "Torso", bevel=0.06)
            b.box((x, -0.67, z + 0.07), (0.38, 0.2, 0.16), mt, "Torso", bevel=0.05)
            b.sphere((x, -0.78, z + 0.02), 0.035, buckle, "Torso", seg=10)


def sword(b, x, blade_col, grip, bone="Torso", gem=None, y=0.10):
    """Sheathed sword hanging from the belt."""
    met, gr = m("metal", blade_col, 0.3, 1.0), m("leather", grip, 0.5)
    r = (0.35, 0, 0)
    up = np.array([0, -math.sin(0.35), math.cos(0.35)])
    p0 = np.array([x, y - 0.25, 2.25])
    b.box(tuple(p0 - up * 0.95), (0.13, 0.26, 1.8), gr, bone, bevel=0.05, rot=r)
    b.box(tuple(p0 - up * 1.80), (0.16, 0.29, 0.22), met, bone, bevel=0.05, rot=r)
    b.box(tuple(p0 - up * 0.10), (0.16, 0.29, 0.16), met, bone, bevel=0.04, rot=r)
    b.box(tuple(p0 + up * 0.04), (0.16, 0.74, 0.11), met, bone, bevel=0.04, rot=r)
    b.cyl(tuple(p0 + up * 0.30), 0.065, 0.46, gr, bone, rot=(-0.35 + 0.7, 0, 0), seg=12)
    b.sphere(tuple(p0 + up * 0.58), 0.11, m("glow", gem, 0.3, emit=1.0) if gem else met, bone, seg=14)


def body(b, mt, bone_mt=None, z0=2.0):
    b.box((0, 0, (z0 + 4.0) / 2), (2.02, 1.04, 4.0 - z0), mt, "Torso", bevel=0.09, seg=4)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 3.14), (1.02, 1.02, 1.72), bone_mt or mt, arm, bevel=0.12, seg=4)
        C.folds(b, bone_mt or mt, arm, 1.5 * s, (3.02, 3.14), 0.9, y=-0.5)


# ---------- outfits ----------
def ranger(b, skin, main="#6a4526", cloth="#48583a", cape="#34482f", metal="#a89060"):
    """Forest ranger: hooded cloak, laced leather jerkin, bracers, strap, quiver with arrows and a bow on the back."""
    le, dk, cl = m("leather", main, 0.6), m("leather", shade(main, 0.6), 0.6), m("canvas", cloth, 0.9)
    me, wd = m("metal", metal, 0.4, 1.0), m("wood", "#7a4c26", 0.6)
    C.trousers(b, "#4a4032", "canvas", z0=0.95)
    C.boots(b, shade(main, 0.8), trim=shade(main, 1.2), top=1.05)
    body(b, cl)
    b.box((0, 0, 3.0), (2.08, 1.10, 1.72), le, "Torso", bevel=0.07)
    b.box((0, -0.555, 3.06), (0.34, 0.03, 1.5), cl, "Torso", bevel=0.01)
    for k in range(6):                                                                                              # lacing
        for q in (1, -1):
            b.cyl((0, -0.585, 2.46 + k * 0.22), 0.022, 0.42, m("cloth", "#cbb48a", 0.8), "Torso", rot=(0, Y90[1] + 0.42 * q, 0), seg=8)
        for s in (1, -1):
            b.sphere((0.21 * s, -0.575, 2.37 + k * 0.22), 0.035, me, "Torso", seg=10)
    for s, _, leg in SIDES:
        for k in range(2):                                                                                          # leather tassets
            b.box((0.53 * s, -0.02, 1.86 - 0.22 * k), (1.08 + 0.03 * k, 1.12 + 0.04 * k, 0.30), le if k else dk, leg, bevel=0.06)
    skirt(b, cloth, 1.95, 1.25, flare=0.08, kind="canvas")
    belt(b, dk, me)
    bracers(b, le, dk)
    b.box((0.0, -0.60, 3.10), (0.20, 0.06, 2.15), dk, "Torso", bevel=0.02, rot=(0, -0.72, 0))                        # strap
    cloak(b, cape, shade(cape, 0.65))
    mantle(b, cape, drop=0.36)
    C.hood(b, m("cloth", cape, 0.9), m("canvas", shade(cape, 0.65), 0.9))
    b.cyl((0, -0.80, 3.84), 0.13, 0.07, me, "Torso", rot=X90, seg=20)                                                 # feather clasp
    for k in range(7):
        b.sphere((0.05 + 0.035 * k, -0.84, 3.80 - 0.05 * k), 0.10, me, "Torso", scale=(0.32, 0.25, 0.9), rot=(0, 0.9 * (-1) ** k + 0.6, 0), seg=10)
    q = np.array([math.sin(-0.45), 0, math.cos(-0.45)])                                                              # quiver over the right shoulder
    c = np.array([-0.72, 1.0, 3.85])
    b.cyl(tuple(c), 0.25, 1.7, le, "Torso", rot=(0, -0.45, 0), seg=20)
    for z in (-0.6, 0.0, 0.8):
        b.cyl(tuple(c + q * z), 0.275, 0.1, dk, "Torso", rot=(0, -0.45, 0), seg=20)
    for k in range(6):
        a = k * PI / 3
        p = c + q * (1.22 + 0.07 * (k % 3)) + np.array([math.cos(a) * 0.12, math.sin(a) * 0.12, 0])
        b.cyl(tuple(p - q * 0.2), 0.02, 0.8, wd, "Torso", rot=(0, -0.45, 0), seg=6)
        for w in (0, PI / 2):
            b.box(tuple(p + q * 0.10), (0.17, 0.015, 0.30), m("cloth", "#b8442e" if k % 2 else "#cfc6ae", 0.8), "Torso", bevel=0.004, seg=1, rot=(0, -0.45, w))
    P = [np.array([0.35 + 0.55 * math.cos(t) * 1.3, 1.35, 3.0 + 1.9 * math.sin(t)]) for t in np.linspace(-1.45, 1.45, 17)]   # bow
    for i in range(16):
        d = P[i + 1] - P[i]
        ln = float(np.linalg.norm(d))
        b.cyl(tuple((P[i] + P[i + 1]) / 2), 0.05 + 0.035 * math.sin(PI * i / 15), ln * 1.15, wd if abs(i - 7.5) > 2 else dk, "Torso", rot=(0, math.atan2(d[0], d[2]), 0), seg=10)
    C.hands(b, skin)


def elf(b, skin, main="#dfe4da", under="#5f8f86", gold="#d8b45a", cape="#7fa79a"):
    """Moon elf: long layered robe with golden vine embroidery, scale corset, wide sleeves, crescent circlet and pointed ears."""
    ro, un = m("cloth", main, 0.8), m("cloth", under, 0.8)
    go = m("metal", gold, 0.3, 1.0)
    C.boots(b, shade(under, 0.7), sole="#3a3024", trim=gold, top=0.7)
    body(b, ro)
    skirt(b, under, 2.05, 0.42, flare=0.16)
    skirt(b, main, 2.10, 0.85, x=0.575, y=0.60, flare=0.16, hem=gold)
    scales(b, [m("metal", c, 0.35, 1.0) for c in ("#9fc4b4", "#86b0a2", "#b6d2bc")], "Torso", 0, 1.0, 0.53, 2.38, 3.12, 0.24)
    b.box((0, 0, 3.22), (2.10, 1.13, 0.08), go, "Torso", bevel=0.03)
    belt(b, un, go, pouches=False)
    b.box((0, -0.66, 1.62), (0.40, 0.05, 1.1), un, "Torso", bevel=0.02)                                               # sash end
    for s, arm, _ in SIDES:
        x = 1.5 * s

        def fn(u, v, x=x):                                                                                           # trumpet sleeve
            a = 2 * PI * u
            q = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** -0.2
            k = 0.53 + 0.17 * v ** 2
            return (x + math.sin(a) * q * k, -math.cos(a) * q * k, 3.1 - v * (0.82 + 0.22 * math.cos(a + PI)))
        sheet(b, fn, 40, 8, ro, arm, th=0.05)
        sheet(b, lambda u, v, fn=fn: tuple(np.array(fn(u, 0.90 + 0.09 * v))), 40, 1, go, arm, th=0.10)
        b.box((x, 0, 3.32), (1.07, 1.07, 0.07), go, arm, bevel=0.02)
        t = np.linspace(0, 1, 26)                                                                                    # vines on the chest
        for i in range(25):
            u = t[i]
            p = (s * (0.12 + 0.72 * u), -0.55, 3.40 + 0.34 * u + 0.09 * math.sin(u * 13))
            b.sphere(p, 0.028, go, "Torso", seg=8)
            if i % 4 == 2:
                b.sphere((p[0], -0.56, p[2] + 0.09 * (-1) ** (i // 4)), 0.09, go, "Torso", scale=(0.42, 0.25, 1), rot=(0, 0.7 * s, 0), seg=10)
        b.cyl((0.84 * s, 0.10, 4.72), 0.13, 0.62, skin, "Head", radius2=0.01, seg=14, rot=(-0.35, 1.05 * s, 0))        # ears
    cloak(b, cape, shade(main, 0.9), hem=gold, z1=0.25)
    mantle(b, cape, drop=0.30, hem=gold)
    for i in range(15):                                                                                             # crescent clasp
        a = -2.2 + 4.4 * i / 14
        b.sphere((math.sin(a) * 0.15, -0.80, 3.74 - math.cos(a) * 0.15), 0.052 * (1.05 - (a / 2.4) ** 2) + 0.008, go, "Torso", seg=10)
    b.sphere((0, -0.80, 3.77), 0.05, m("glow", "#bfe8ff", 0.3, emit=1.2), "Torso", seg=12)
    C.hands(b, skin)


def knight(b, skin, steel="#aab2bc", gold="#d8a840", cape="#24408a", cloth="#2c4c9c"):
    """Sun knight: layered plate armour with golden edges, sunburst breastplate, plated legs, long cape and a sword."""
    st, sd, go = m("metal", steel, 0.44, 1.0), m("metal", shade(steel, 0.62), 0.5, 1.0), m("metal", gold, 0.3, 1.0)
    body(b, sd)
    mail(b, sd, "Torso", 0, 1.02, 0.53, 2.1, 2.5, 0.16)
    b.box((0, 0, 3.26), (2.10, 1.14, 1.42), st, "Torso", bevel=0.14, seg=4)
    b.sphere((0, -0.30, 3.28), 0.80, st, "Torso", scale=(1.15, 0.52, 0.82), seg=36)
    for s in (1, -1):
        for k in range(2):
            b.box((0, 0, 2.62 - 0.17 * k), (2.13 - 0.03 * k, 1.17, 0.16), st, "Torso", bevel=0.05)
        b.box((0.80 * s, -0.575, 3.30), (0.05, 0.05, 1.2), go, "Torso", bevel=0.015, rot=(0, 0.10 * s, 0))
    b.cyl((0, -0.725, 3.32), 0.17, 0.06, go, "Torso", rot=X90, seg=26)                                                # sunburst
    for k in range(12):
        a = k * PI / 6
        ln = 0.34 if k % 2 else 0.22
        b.cyl((math.sin(a) * (0.17 + ln / 2), -0.70, 3.32 + math.cos(a) * (0.17 + ln / 2)), 0.05, ln, go, "Torso", radius2=0.004, seg=6, rot=(0, a, 0))
    b.cyl((0, 0, 4.03), 0.66, 0.26, st, "Torso", seg=30, radius2=0.60)
    b.cyl((0, 0, 4.15), 0.63, 0.06, go, "Torso", seg=30)
    pauldron(b, st, go)
    bracers(b, st, go, z1=3.0)
    for s, arm, leg in SIDES:
        x = 0.5 * s
        b.cyl((1.5 * s + 0.50 * s, 0, 3.02), 0.24, 0.12, go, arm, rot=Y90, seg=20)                                    # elbow
        b.box((1.5 * s, 0, 2.14), (0.95, 0.95, 0.34), sd, arm, bevel=0.1)
        for k in range(3):
            b.box((1.5 * s, -0.40, 2.26 - 0.10 * k), (0.86, 0.24, 0.1), st, arm, bevel=0.04)
        b.box((x, 0, 1.2), (0.97, 0.98, 1.6), sd, leg, bevel=0.05)
        b.box((x, 0, 0.72), (1.03, 1.06, 0.90), st, leg, bevel=0.10)
        b.box((x, 0, 1.60), (1.04, 1.06, 0.55), st, leg, bevel=0.10)
        b.box((x, -0.55, 0.72), (0.07, 0.06, 0.8), go, leg, bevel=0.02)
        b.sphere((x, -0.40, 1.24), 0.30, st, leg, scale=(1.15, 0.8, 0.95), seg=22)                                    # knee
        b.cyl((x, -0.65, 1.24), 0.10, 0.05, go, leg, rot=X90, seg=16)
        b.box((x, -0.10, 0.14), (1.02, 1.26, 0.28), sd, leg, bevel=0.08)
        for k in range(4):
            b.box((x, -0.20 - 0.13 * k, 0.38 - 0.065 * k), (0.94, 0.26, 0.13), st, leg, bevel=0.05, rot=(0.3, 0, 0))
        b.box((x + 0.02 * s, -0.60, 1.70), (0.80, 0.09, 0.66), st, leg, bevel=0.04, rot=(-0.10, 0, 0.05 * s))         # tassets
        b.box((x + 0.02 * s, -0.625, 1.40), (0.82, 0.09, 0.07), go, leg, bevel=0.02)
    b.box((0, -0.62, 1.72), (0.36, 0.05, 0.95), m("cloth", cloth, 0.9), "Torso", bevel=0.02)                          # tabard
    belt(b, m("leather", "#4a2c1a", 0.5), go, pouches=False)
    cloak(b, cape, shade(cape, 0.6), hem=gold)
    sword(b, 1.08, gold, "#3a2418", gem="#ffb030")


def dwarf(b, skin, metal="#8f9298", bronze="#b8783a", cloth="#7a2f22", beard="#c8642a", rig=None):
    """Mountain dwarf: chain mail, square bronze plates, broad belt, fur collar, braided beard with rings and an axe on the back."""
    ma, br, dk = m("metal", metal, 0.42, 1.0), m("metal", bronze, 0.36, 1.0), m("metal", "#4c4a4c", 0.5, 1.0)
    le = m("leather", "#5a3820", 0.5)
    C.trousers(b, "#3e362e", "canvas", z0=0.95)
    C.boots(b, "#5a3820", trim=bronze, top=1.05)
    body(b, dk, m("canvas", cloth, 0.9))
    mail(b, ma, "Torso", 0, 1.03, 0.54, 2.3, 3.6)
    for s, arm, leg in SIDES:
        b.box((0.52 * s, 0, 1.70), (1.03, 1.06, 0.70), dk, leg, bevel=0.05)
        mail(b, ma, leg, 0.52 * s, 0.53, 0.55, 1.42, 1.98)
        for q in (0, 1):                                                                                            # toe and knee plates
            b.box((0.5 * s, -0.56, 0.30 + 0.72 * q), (0.62, 0.12, 0.34), br, leg, bevel=0.04)
            b.box((0.5 * s, -0.62, 0.30 + 0.72 * q), (0.34, 0.06, 0.16), dk, leg, bevel=0.03)
        x = 1.5 * s                                                                                                 # square shoulder plates
        for k in range(3):
            b.box((x + 0.05 * s, 0, 3.98 - 0.23 * k), (1.22 - 0.04 * k, 1.24 - 0.04 * k, 0.26), br if k % 2 == 0 else ma, arm, bevel=0.07)
            for u in (-0.4, 0, 0.4):
                b.sphere((x + u, -0.62 + 0.02 * k, 3.98 - 0.23 * k), 0.05, dk if k % 2 == 0 else br, arm, seg=10)
    bracers(b, br, dk)
    b.box((0, 0, 2.16), (2.18, 1.20, 0.42), le, "Torso", bevel=0.05)
    for z in (1.99, 2.33):
        b.box((0, 0, z), (2.22, 1.24, 0.07), br, "Torso", bevel=0.02)
    b.box((0, -0.64, 2.16), (0.66, 0.12, 0.54), br, "Torso", bevel=0.05)
    for k in range(3):                                                                                              # mountain sign
        b.cyl(((k - 1) * 0.15, -0.71, 2.12 + (0.05 if k == 1 else 0)), 0.11, 0.24 + (0.1 if k == 1 else 0), dk, "Torso", radius2=0.005, seg=4)
    # beard: one thick braid, two thin ones and a moustache
    h = H.Hair(4)
    for s in (1, -1):
        for i in range(9):
            a = s * (0.10 + 0.13 * i)
            p = np.array([math.sin(a) * 0.70, math.cos(a) * 0.70, -0.30 + 0.035 * i])
            e = np.array([math.sin(a) * 0.40, 0.76, -0.92 + 0.03 * i])
            h.lock([p, (p + e) / 2 + [math.sin(a) * 0.12, math.cos(a) * 0.12, 0], e], 0.24, seg=10, n=10, root=0.8, full=0.4, grooves=2)
        h.lock([[0.03 * s, 0.76, -0.27], [0.25 * s, 0.84, -0.27], [0.46 * s, 0.76, -0.42], [0.58 * s, 0.80, -0.62]], 0.17, seg=10, n=12, root=0.6, full=0.3, grooves=2)
        h.braid(np.array([[0.40 * s, 0.76, -0.75], [0.42 * s, 0.80, -1.10], [0.42 * s, 0.80, -1.50]]), 0.17, 4)
    h.braid(np.array([[0, 0.80, -0.80], [0, 0.90, -1.20], [0, 0.88, -1.85]]), 0.34, 4)
    v, f, c = h.mesh()
    v = v + np.array([0, 0, 4.62])
    b.fur = [("Head", (v, f, c), beard)]
    for x, z, r in ((0, 2.90, 0.16), (0.42, 3.22, 0.09), (-0.42, 3.22, 0.09)):
        b.cyl((x, -0.88 if x == 0 else -0.80, z), r, 0.12, br, "Head", seg=18)
    aa = np.linspace(0, 2 * PI, 70, endpoint=False)                                                                  # fur collar
    b.fur.append(("Torso", C.fur([(math.sin(a) * 0.95, math.cos(a) * 0.60 - 0.06, 4.02) for a in aa], [(math.sin(a), math.cos(a), 0.5) for a in aa], 0.24), "#5c4632"))
    r_ = (0, 0.6, 0)                                                                                                # axe
    u = np.array([math.sin(0.6), 0, math.cos(0.6)])
    w = np.array([math.cos(0.6), 0, -math.sin(0.6)])
    c0 = np.array([0.2, 0.85, 3.3])
    b.cyl(tuple(c0), 0.07, 3.6, m("wood", "#6a4424", 0.6), "Torso", rot=r_, seg=12)
    hd = c0 + u * 1.45
    b.box(tuple(hd), (0.30, 0.24, 0.44), br, "Torso", bevel=0.05, rot=r_)
    for q in (1, -1):                                                                                               # curved blades
        for x0, x1, mm, th in ((0.0, 1.0, ma, 0.10), (0.80, 1.0, m("metal", "#c9ced4", 0.3, 1.0), 0.13)):
            def blade(e, v, q=q, x0=x0, x1=x1, th=th):
                e, v = x0 + (x1 - x0) * e, 2 * v - 1
                return tuple(hd + w * q * (0.12 + 0.52 * e * (1 - 0.22 * v * v)) + u * v * (0.17 + 0.42 * e ** 1.7) + [0, -th / 2 * q, 0])
            sheet(b, blade, 10, 14, mm, th=th)
    C.hands(b, skin)


def dark_lord(b, skin, metal="#2c2a34", ember="#ff5a1c", cape="#3a0f16"):
    """Dark lord: cracked black armour with embers glowing inside, horned shoulders, clawed gloves and a torn cape."""
    bk, md, gl = m("metal", metal, 0.38, 1.0), m("metal", shade(metal, 1.9), 0.4, 1.0), m("glow", ember, 0.5, emit=2.2)
    horn = m("plain", "#17141a", 0.35)
    rnd = random.Random(8)
    body(b, bk)
    b.box((0, 0, 3.28), (2.12, 1.14, 1.36), bk, "Torso", bevel=0.13, seg=4)
    for s in (1, -1):                                                                                               # chest plates
        b.box((0.46 * s, -0.56, 3.40), (0.86, 0.16, 0.82), md, "Torso", bevel=0.07, rot=(0.06, 0.10 * s, 0.10 * s))
        for k in range(4):
            b.box((0.34 * s, -0.57, 2.86 - 0.17 * k), (0.62 - 0.04 * k, 0.12, 0.15), md, "Torso", bevel=0.04, rot=(0, 0.28 * s, 0))

    def crack(p, d, n, bone, y):
        x, z = p
        a = d
        for i in range(n):
            a += rnd.uniform(-0.75, 0.75)
            ln = rnd.uniform(0.11, 0.2)
            nx, nz = x + math.sin(a) * ln, z + math.cos(a) * ln
            b.box(((x + nx) / 2, y, (z + nz) / 2), (0.045 * (1 - 0.6 * i / n), 0.05, ln * 1.15), gl, bone, bevel=0.008, seg=1, rot=(0, a, 0))
            x, z = nx, nz
    for k in range(6):
        crack((0, 3.42), k * PI / 3 + 0.3, 4, "Torso", -0.665)
    b.sphere((0, -0.62, 3.42), 0.15, gl, "Torso", scale=(0.8, 0.6, 1.3), seg=16)
    b.box((0, -0.62, 3.42), (0.40, 0.10, 0.09), md, "Torso", bevel=0.03, rot=(0, 0.6, 0))
    b.box((0, -0.62, 3.42), (0.40, 0.10, 0.09), md, "Torso", bevel=0.03, rot=(0, -0.6, 0))
    pauldron(b, bk, md, spike=horn)
    bracers(b, md, bk, z1=3.0)
    for i in range(11):                                                                                             # high collar of blades
        a = PI + (i - 5) * 0.27
        b.cyl((math.sin(a) * 0.86, -math.cos(a) * 0.66, 4.30), 0.15, 0.75 - 0.05 * abs(i - 5), bk, "Torso", radius2=0.01, seg=4, rot=(-0.22 * -math.cos(a), 0.22 * math.sin(a), 0))
    for s, arm, leg in SIDES:
        x = 0.5 * s
        b.box((1.5 * s, 0, 2.13), (0.92, 0.92, 0.34), bk, arm, bevel=0.1)
        for k in range(4):
            b.cyl((1.5 * s - 0.33 + 0.22 * k, -0.42, 1.90), 0.08, 0.34, md, arm, radius2=0.005, seg=8, rot=(PI + 0.25, 0, 0))
        crack((1.5 * s, 2.45), 0.2, 3, arm, -0.56)
        b.box((x, 0, 1.15), (0.98, 0.99, 1.7), bk, leg, bevel=0.06)
        for z, h_ in ((1.62, 0.5), (0.72, 0.8)):
            b.box((x, -0.03, z), (1.04, 1.06, h_), md if z > 1 else bk, leg, bevel=0.09)
        crack((x, 0.42), 0.0, 5, leg, -0.565)
        b.cyl((x, -0.60, 1.26), 0.20, 0.42, md, leg, radius2=0.01, seg=6, rot=(PI / 2 - 0.5, 0, 0))                    # knee spike
        b.box((x, -0.10, 0.13), (1.04, 1.24, 0.26), bk, leg, bevel=0.06)
        for k in range(3):
            b.cyl((x - 0.28 + 0.28 * k, -0.78, 0.12), 0.11, 0.32, md, leg, radius2=0.005, seg=8, rot=(PI / 2, 0, 0))
    skirt(b, cape, 2.0, 1.05, x=0.57, y=0.60, flare=0.12)
    belt(b, md, bk, pouches=False)
    b.sphere((0, -0.66, 2.18), 0.09, gl, "Torso", seg=14)
    cloak(b, cape, "#160a0e", bottom=2.2, torn=1.5, z1=0.1)


def sorceress(b, skin, main="#4a2a78", trim="#d8b45a", inner="#c4577c", gem="#7fe8ff"):
    """Star sorceress: long robe with stars and moons, high collar, jewelled belt and a crystal staff in the hand."""
    ro, go, inn = m("cloth", main, 0.8), m("metal", trim, 0.3, 1.0), m("cloth", inner, 0.8)
    ge = m("glow", gem, 0.3, emit=1.6)
    C.boots(b, shade(main, 0.6), trim=trim, top=0.6)
    body(b, ro)
    skirt(b, inner, 2.05, 0.40, flare=0.15)
    skirt(b, main, 2.10, 0.62, x=0.575, y=0.60, flare=0.20, hem=trim)
    b.box((0, -0.54, 3.1), (0.62, 0.06, 1.75), inn, "Torso", bevel=0.02)
    for s, arm, leg in SIDES:
        b.box((0.33 * s, -0.56, 3.1), (0.07, 0.07, 1.78), go, "Torso", bevel=0.02)
        x = 1.5 * s

        def fn(u, v, x=x):
            a = 2 * PI * u
            q = (abs(math.cos(a)) ** 5 + abs(math.sin(a)) ** 5) ** -0.2
            k = 0.53 + 0.21 * v ** 1.6
            return (x + math.sin(a) * q * k, -math.cos(a) * q * k, 3.25 - v * (0.95 + 0.2 * math.cos(a + PI)))
        sheet(b, fn, 40, 8, ro, arm, th=0.05)
        sheet(b, lambda u, v, fn=fn: fn(u, 0.89 + 0.10 * v), 40, 1, go, arm, th=0.10)
        for (px, pz, r, bone, y) in ((0.68 * s, 3.05, 0.13, "Torso", -0.54), (0.60 * s, 2.62, 0.08, "Torso", -0.54), (x, 3.62, 0.14, arm, -0.53), (0.42 * s, 1.35, 0.13, leg, -0.69), (0.78 * s, 1.02, 0.09, leg, -0.71)):
            C.star(b, (px, y, pz), r, go, bone)
    for k in range(5):
        b.sphere((0, -0.585, 2.56 + 0.30 * k), 0.055, go, "Torso", seg=12)
    belt(b, m("leather", shade(main, 0.5), 0.5), go, pouches=False)
    b.sphere((0, -0.68, 2.18), 0.11, ge, "Torso", scale=(1, 0.7, 1), seg=16)

    def collar(u, v):                                                                                               # standing collar, open in front
        a = 0.75 + (2 * PI - 1.5) * u
        r = 0.70 + 0.26 * v
        return (math.sin(a) * r * 1.1, -math.cos(a) * r * 0.86 + 0.04, 3.95 + (0.30 + 0.34 * (0.5 - 0.5 * math.cos(a))) * v)
    sheet(b, collar, 40, 6, ro, th=0.05)
    sheet(b, lambda u, v: collar(u, 0.93 + 0.07 * v), 40, 1, go, th=0.09)
    cloak(b, shade(main, 0.75), inner, hem=trim)
    mantle(b, shade(main, 0.75), drop=0.22, hem=trim)
    wd = m("wood", "#7a5230", 0.6)                                                                                  # staff in the right hand
    x, y = -1.5, -0.60
    b.cyl((x, y, 2.75), 0.085, 5.2, wd, "RightArm", seg=14)
    for z in (0.2, 1.5, 3.4, 4.9):
        b.cyl((x, y, z), 0.12, 0.10, go, "RightArm", seg=16)
    for k in range(3):                                                                                              # claws that hold the crystal
        a = k * 2 * PI / 3 + 0.4
        for i in range(26):
            u = i / 25
            r = 0.10 + 0.26 * math.sin(PI * min(1, u * 1.05))
            b.sphere((x + math.cos(a + u) * r, y + math.sin(a + u) * r, 5.3 + 0.85 * u), 0.075 * (1.1 - 0.75 * u), go if k == 0 else wd, "RightArm", seg=10)
    b.cyl((x, y, 5.88), 0.19, 0.38, ge, "RightArm", radius2=0.01, seg=6)
    b.cyl((x, y, 5.55), 0.01, 0.28, ge, "RightArm", radius2=0.19, seg=6)
    b.box((x, 0, 2.13), (0.88, 0.88, 0.3), skin, "RightArm", bevel=0.1)
    b.box((x, -0.55, 2.16), (0.44, 0.34, 0.30), skin, "RightArm", bevel=0.09)
    b.box((1.5, 0, 2.13), (0.88, 0.88, 0.3), skin, "LeftArm", bevel=0.1)


OUTFITS = dict(ranger=ranger, elf=elf, knight=knight, dwarf=dwarf, dark_lord=dark_lord, sorceress=sorceress)
# outfit: hairstyle, hair colour, streak colour, skin
LOOKS = dict(ranger=("anime_wolf", "#5a3a22", None, "#e8bc94"), elf=("anime_hime", "#cfd6dc", None, "#f0d0b0"), knight=("anime_storm", "#e0b04a", "#fff0c8", "#f0c8a0"),
             dwarf=("anime_topknot", "#c8642a", "#e8a850", "#dca882"), dark_lord=("anime_shadow", "#25222e", "#e04a1c", "#b9b2b4"), sorceress=("anime_twintails", "#d86a9c", None, "#a8704c"))

if __name__ == "__main__":
    for w in sys.argv[1:] or OUTFITS:
        L.reset()
        rig = L.make_rig("OutfitRig")
        b = L.Builder(L.BONES)
        st, col, col2, sk = LOOKS[w]
        skin = L.mat("skin", sk, 0.55)
        OUTFITS[w](b, skin)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c8a050", 0.7), streak=L.mat("streak_main", col2, 0.42) if col2 else None)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(os.path.dirname(__file__), "..", "assets", f"outfit_{w}.glb"))
        print("outfit", w)
