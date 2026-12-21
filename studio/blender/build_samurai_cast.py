"""The rest of the cast of "Your Sword Makes You FORGET": Grandpa, the baker, his wife, two villagers and the oni.

Run: .venv/bin/python blender/build_samurai_cast.py [names]
-> assets/cast_<grandpa|baker|wife|villa|villb>.glb, assets/oni.glb (body with rig), assets/onihead.glb (sculpted head with
DragonJaw, see shared/beast.js), assets/kanabo.glb (spiked club, grip at the origin, pointing up).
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
import samurai as Z  # noqa: E402
import sculpt as S  # noqa: E402
from clothes import SIDES, X90, m, shade  # noqa: E402

PI = math.pi
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


# ---------- townspeople ----------
def grandpa(b, skin, rig=None):
    """Old samurai at home: moss kimono with a dark vest, grey hakama, long white beard, moustache and bushy brows."""
    Z.kimono(b, "#6f7a52", "#3a3226", trim="#3a3226")
    Z.sandals(b, strap="#5a4632")
    Z.hakama(b, "#4e4a48", z1=0.36, flare=0.20, stripe="#6a6460")
    Z.obi(b, "#8a5a2c", h=0.34, knot="#8a5a2c")
    ve, tr = m("cloth", "#3c2e2a", 0.85), m("cloth", "#c89a4a", 0.8)
    for s in (1, -1):                                                              # open vest
        b.box((0.80 * s, 0, 3.30), (0.52, 1.20, 1.50), ve, "Torso", bevel=0.06)
        b.box((0.54 * s, -0.61, 3.30), (0.07, 0.05, 1.46), tr, "Torso", bevel=0.02)
        for k in range(3):
            Z.blossom(b, (0.80 * s, -0.64, 2.86 + 0.42 * k), 0.10, tr, tr, "Torso", a0=k)
    b.box((0, 0.5, 3.30), (1.7, 0.24, 1.50), ve, "Torso", bevel=0.06)
    h = H.Hair(4)
    for s in (1, -1):
        for i in range(8):                                                         # beard
            a = s * (0.08 + 0.13 * i)
            p = np.array([math.sin(a) * 0.70, math.cos(a) * 0.70, -0.31 + 0.030 * i])
            e = np.array([math.sin(a) * 0.30, 0.78, -1.45 + 0.11 * i])
            h.lock([p, (p + e) / 2 + [math.sin(a) * 0.12, math.cos(a) * 0.12, 0], e], 0.24, seg=10, n=12, root=0.8, full=0.4, grooves=2)
        h.lock([[0.03 * s, 0.76, -0.26], [0.25 * s, 0.84, -0.26], [0.50 * s, 0.76, -0.44], [0.62 * s, 0.80, -0.86]], 0.15, seg=10, n=14, root=0.6, full=0.3, grooves=2)
        h.lock([[0.10 * s, 0.72, 0.20], [0.28 * s, 0.77, 0.29], [0.50 * s, 0.66, 0.22], [0.62 * s, 0.62, 0.05]], 0.12, seg=8, n=10, root=0.6, full=0.4, grooves=2)
    v, f, c = h.mesh()
    b.fur = [("Head", (v + np.array([0, 0, 4.62]), f, c), "#d2ccc2")]
    C.hands(b, skin)


def baker(b, skin, rig=None):
    """The baker: rust kimono with tied-up sleeves, a floury apron with a rice-cake mark, rolled headband, the Epic sword on his belt."""
    Z.kimono(b, "#a8522c", "#f0dcb0", sleeve=0.18, sleeve_z=2.95, trim="#f0dcb0")
    Z.sandals(b, strap="#c8783a")
    Z.hakama(b, "#4a3428", z1=0.36, flare=0.16)
    ap, st = m("cloth", "#cfc8b6", 0.9), m("cloth", "#8a3a22", 0.85)
    b.box((0, -0.60, 3.02), (1.30, 0.10, 1.30), ap, "Torso", bevel=0.04)
    F.sheet(b, lambda u, v: ((2 * u - 1) * (0.78 + 0.08 * v), -0.665 - 0.12 * v + 0.03 * math.sin(u * 16) * v, 2.42 - 1.42 * v), 26, 10, ap, "Torso", th=0.06)
    b.box((0, 0, 2.36), (2.16, 1.26, 0.20), st, "Torso", bevel=0.05)
    b.cyl((0, -0.67, 3.20), 0.30, 0.05, st, "Torso", rot=X90, seg=30)
    for k in range(3):                                                             # three rice cakes
        b.sphere(((k - 1) * 0.15 if k != 1 else 0, -0.71, 3.13 + (0.15 if k == 1 else 0)), 0.095, ap, "Torso", scale=(1, 0.4, 0.8), seg=14)
    for s in (1, -1):
        b.box((0.44 * s, -0.05, 3.62), (0.13, 1.22, 0.9), ap, "Torso", bevel=0.03)
    band = m("cloth", "#d8d0c0", 0.85)
    Z.tube(b, [(math.sin(a) * 0.715, -math.cos(a) * 0.715, 4.98 + 0.03 * math.sin(a * 9)) for a in np.linspace(0, 2 * PI, 60)], 0.075, band, "Head", seg=8)
    for q in (1, -1):
        Z.tube(b, [(0.50, -0.56, 5.00), (0.50 + 0.12, -0.70, 5.0 + 0.14 * q), (0.70, -0.66, 5.0 + 0.30 * q)], lambda u: 0.07 * (1 - 0.6 * u), band, "Head", seg=8)
    Z.worn(b, "epic", rig=rig)
    C.hands(b, skin)


def wife(b, skin, rig=None):
    Z.hana(b, skin, rig, main="#3f8f8a", under="#22484c", obi_c="#e8a86a")


def villa(b, skin, rig=None):
    Z.kimono(b, "#3a5a86", "#c8d4e0", trim="#c8d4e0")
    Z.sandals(b)
    Z.hakama(b, "#2a3450", z1=0.36, flare=0.18)
    Z.obi(b, "#d8a23c", h=0.32, knot="#d8a23c")
    C.hands(b, skin)


def villb(b, skin, rig=None):
    Z.kimono(b, "#7a4a86", "#f0d8c0", sleeve=0.42, trim="#f0d8c0")
    Z.sandals(b, strap="#e8a040")
    F.skirt(b, "#5a3468", 2.05, 0.42, flare=0.10)
    F.skirt(b, "#7a4a86", 2.10, 0.62, x=0.575, y=0.585, flare=0.12)
    Z.obi(b, "#e0c060", h=0.56, knot="#d8483a")
    C.hands(b, skin)


def brother(b, skin, rig=None):
    """The big brother without his armour (in the memories and at the table)."""
    Z.kimono(b, "#2c3a62", "#b3221f", trim="#b3221f")
    Z.sandals(b, strap="#b3221f")
    Z.hakama(b, "#1d1f2c", z1=0.36, flare=0.22, stripe="#3a4060")
    Z.obi(b, "#cfa24a", h=0.36, knot="#cfa24a")
    for x, z, r in ((0.72, 3.60, 0.15), (-0.72, 3.60, 0.15)):
        Z.blossom(b, (x, -0.56, z), r, m("cloth", "#cfc8b8", 0.8), m("metal", "#e8b040", 0.3, 1.0), "Torso")
    Z.tube(b, [(math.sin(a) * 0.52, -0.655, 3.96 - 0.56 * math.cos(a)) for a in np.linspace(-1, 1, 24)], 0.025, m("wood", "#4a2a18", 0.6), "Torso", seg=6)
    Z.half_charm(b, (-0.02, -0.72, 3.26), -1, "Torso")
    C.hands(b, skin)


CAST = dict(brother=(brother, "anime_shadow", "#17141a", "#e8e4ea", "#e6c0a0"), grandpa=(grandpa, "anime_topknot", "#cfc9c0", None, "#dcae88"), baker=(baker, "anime_storm", "#4a2c1c", None, "#e2b48c"), wife=(wife, "anime_hime", "#2a1a18", None, "#f2cdb0"),
            villa=(villa, "anime_hero", "#3a2a22", None, "#e8bc94"), villb=(villb, "anime_bob", "#241a20", None, "#f0c8a4"))


# ---------- the oni ----------
EYE, EYE_R = np.array([0.30, 0.55, 0.12]), 0.135
HINGE = (0, -0.05, -0.20)


def lip(s):
    return -0.36 - 0.30 * s * s                                                     # a grim, down-turned mouth


def full(p):
    q = S.mirror(p)
    s, f, z = q[..., 0], q[..., 1], q[..., 2]
    d = S.ell(q, (0, 0.0, 0.10), (0.74, 0.72, 0.72))
    d = S.smin(d, S.ell(q, (0.30, 0.26, -0.44), (0.42, 0.44, 0.34)), 0.18)           # broad jaw
    d = S.smin(d, S.ell(q, (0, 0.52, -0.70), (0.26, 0.20, 0.17)), 0.10)               # chin
    d = S.smin(d, S.cap(q, (0.24, 0.68, -0.14), (0.62, 0.34, 0.00), 0.10, 0.10), 0.09)  # cheekbones
    d = S.smax(d, -S.ell(q, (0.30, 0.78, 0.11), (0.21, 0.19, 0.15)), 0.06)
    d = S.smin(d, S.cap(q, (0.05, 0.74, 0.19), (0.54, 0.56, 0.46), 0.115, 0.095), 0.05)  # huge angry brow
    d = S.smin(d, S.cap(q, (0.52, 0.56, 0.46), (0.66, 0.36, 0.62), 0.095, 0.03), 0.05)
    d = S.smin(d, S.cap(q, (0, 0.70, 0.16), (0, 0.92, -0.10), 0.07, 0.13), 0.07)       # snub nose, wide nostrils
    d = S.smin(d, S.ell(q, (0.15, 0.84, -0.12), (0.105, 0.11, 0.085)), 0.05)
    d = S.smax(d, -S.ell(q, (0.15, 0.93, -0.15), (0.045, 0.06, 0.04)), 0.02)
    d = S.smin(d, S.cap(q, (0.70, 0.0, 0.06), (1.10, -0.20, 0.34), 0.14, 0.02), 0.06)   # pointed ears
    d = S.smax(d, -S.cap(q, (0.80, 0.09, 0.12), (1.0, -0.06, 0.28), 0.05, 0.015), 0.04)
    for k in range(4):                                                              # wrinkles: nose, forehead, mouth folds
        d = d + 0.018 * np.exp(-((z - 0.10 - k * 0.055 - 0.3 * s) / 0.013) ** 2) * S.ss(0.62, 0.72, f) * (s < 0.2)
        d = d + 0.016 * np.exp(-((z - 0.50 - k * 0.07 - 0.10 * np.cos(s * 5)) / 0.015) ** 2) * S.ss(0.2, 0.4, f)
        d = d + 0.018 * np.exp(-((np.hypot(s - 0.05, z + 0.34) - 0.46 - k * 0.06) / 0.014) ** 2) * S.ss(0.3, 0.5, f) * (z < 0.0) * (s > 0.25)
    d = S.smin(d, S.cap(q, (0.05, 0.71, -0.29), (0.46, 0.52, -0.36), 0.05, 0.04), 0.05)  # lips
    rr = np.linalg.norm(q - EYE, axis=-1)
    d = S.smin(d, rr - (EYE_R + 0.03), 0.03)
    u, v = (s - EYE[0]) * 0.95 + (z - EYE[2]) * 0.3, (z - EYE[2]) * 0.95 - (s - EYE[0]) * 0.3
    al = np.hypot(u / 0.135, v / np.where(v > 0, 0.055, 0.08))
    d = S.smax(d, np.minimum((1 - al) * 0.05, (f - EYE[1]) * 0.8), 0.012)
    return np.maximum(d, -(rr - EYE_R - 0.003))


def mouth_cut(q, gap):
    s, f, z = q[..., 0], q[..., 1], q[..., 2]
    return np.maximum(np.maximum(np.abs(z - lip(s)) - gap, s - 0.46), 0.15 - f)


def skull(p):
    q = S.mirror(p)
    d = S.smax(full(p), -mouth_cut(q, 0.09), 0.02)
    return S.smax(d, np.where(q[..., 1] > 0.08, lip(q[..., 0]) - q[..., 2], -0.80 - q[..., 2]), 0.015)


def jaw(p):
    q = S.mirror(p)
    d = S.smax(full(p), -mouth_cut(q, 0.09), 0.02)
    return S.smax(S.smax(d, q[..., 2] - lip(q[..., 0]), 0.015), 0.06 - q[..., 1], 0.02)


def oni_skin(name, field, lo, hi, mt, seed, **k):
    v, f = S.polygonise(field, lo, hi, 0.0105)
    n = S.field_normals(field, v)
    ao = S.cavity(field, v, n)
    q = S.mirror(v)
    e, rn, _ = S.scales(v, np.full(len(v), 0.055), seed)                                # leathery pores
    ins = S.ss(0.05, 0.0, np.maximum(np.abs(v[:, 2] - lip(q[:, 0])) - 0.075, 0)) * S.ss(0.62, 0.56, v[:, 1]) * (q[:, 0] < 0.48) * (v[:, 1] > 0.12)
    near = np.clip((np.linalg.norm(q - EYE, axis=1) - EYE_R - 0.02) / 0.05, 0, 1)
    v2 = v + n * (0.006 * S.ss(0, 0.4, e) * near * (1 - ins) + 0.006 * S.noise3(v, 9, 5))[:, None]
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    n2 = S.mesh_normals(v2, f)
    mix = lambda c, b, t: c * (1 - t[:, None]) + b * t[:, None]
    c = np.tile(S.lin("#a8241c"), (len(v), 1))
    c = mix(c, S.lin("#5c0f14"), 0.8 * S.ss(0.0, 0.6, S.noise3(v, 2.6, 8)))
    c = mix(c, S.lin("#d8583a"), 0.6 * S.ss(0.45, 0.9, v[:, 1]))
    c = mix(c, S.lin("#1c0608"), 0.9 * np.exp(-((np.linalg.norm(q - EYE, axis=1) - 0.15) / 0.05) ** 2))
    stripe = np.exp(-((q[:, 0] - 0.52 - 0.10 * np.sin(v[:, 2] * 7)) / 0.045) ** 2) * S.ss(0.0, 0.2, v[:, 1])          # war paint
    c = mix(c, S.lin("#120c10"), 0.75 * stripe)
    c = mix(c, S.lin("#2a0608"), ins)
    c = c * (ao ** 1.2 * (0.72 + 0.28 * S.ss(0, 0.3, e)))[:, None] * (1 + 0.12 * S.noise3(v, 30, 9))[:, None]
    ob = S.add_mesh(name, v2, f, mt, c, normals=n2, **k)
    print(name, len(v), "vertices")
    return ob


def onihead():
    L.reset()
    hide, tooth, eye, horn = L.mat("beast_hide", "#ffffff", 0.5), L.mat("tooth", "#ffffff", 0.22), L.mat("eye_slit", "#ffb828", 0.05), L.mat("horn_dark", "#ffffff", 0.35)
    head = oni_skin("OniSkull", skull, (-1.2, -0.85, -0.95), (1.2, 1.15, 0.95), hide, 1)
    jw = oni_skin("DragonJaw", jaw, (-0.9, -0.1, -1.0), (0.9, 0.95, 0.0), hide, 2, parent=head, origin=HINGE)
    h = S.Tubes()
    h.pair([(0.36, 0.30, 0.58), (0.58, 0.42, 0.98), (0.80, 0.30, 1.42), (0.72, 0.18, 1.95)], 0.19, "#2a1a14", "#e0c8a0", rings=13, n=90, seg=20)
    h.build("OniHorns", horn, parent=head)
    r = np.random.default_rng(4)
    for name, sgn, par, org in (("TeethUp", -1, head, (0, 0, 0)), ("TeethLow", 1, jw, HINGE)):
        T = S.Tubes()
        for i, s in enumerate(np.linspace(0.04, 0.42, 6)):
            tusk = (i == 4 and sgn > 0) or (i == 3 and sgn < 0)
            fy = 0.62 - 0.36 * s * s + (0.05 if tusk else 0)
            z0, ln = lip(s) - sgn * 0.10, (0.40 if sgn > 0 else 0.27) if tusk else 0.12 * r.uniform(0.85, 1.15)
            T.pair([(s, fy, z0), (s + 0.02, fy + 0.03, z0 + sgn * ln * 0.55), (s + 0.01, fy, z0 + sgn * ln)], 0.062 if tusk else 0.04, "#8a7444", "#e6dcc0", n=16, seg=10)
        T.build(name, tooth, parent=par, origin=org)
    M = S.Tubes()                                                                      # wild black mane
    rnd = np.random.default_rng(9)
    for _ in range(150):
        a, e = rnd.uniform(-1.9, 1.9), rnd.uniform(-0.3, 1.15)
        d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e) * 0.9 - 0.12, math.sin(e)])
        p = np.array([0, 0.0, 0.12]) + d * [0.68, 0.66, 0.66]
        ln = rnd.uniform(0.45, 0.95)
        M.horn([p, p + d * ln * 0.5 + [0, -0.05, 0.10], p + d * ln * 0.9 + [0, -0.12, -0.10], p + d * ln + [0, -0.18, -0.42]], rnd.uniform(0.07, 0.12), "#141014", "#4a2020", n=14, seg=7)
    M.build("OniMane", L.mat("horn_mane", "#ffffff", 0.5), parent=head)
    for s in (1, -1):
        S.eyeball(f"Eye{s}", EYE * [s, 1, 1], EYE_R, (0.05 * s, 1.0, -0.02), eye, parent=head)
    L.export_glb(os.path.join(OUT, "onihead.glb"))


def oni(b, skin):
    """Oni body: hulking red torso with muscles, tiger-skin kilt, spiked iron shoulders, a necklace of beads and chains."""
    ir, br, dk = m("metal", "#3a3640", 0.4, 1.0), m("metal", "#a87a34", 0.36, 1.0), m("leather", "#2c1a14", 0.6)
    b.box((0, 0, 3.05), (2.10, 1.10, 1.95), skin, "Torso", bevel=0.22, seg=5)
    for s, arm, leg in SIDES:
        b.sphere((0.50 * s, -0.42, 3.52), 0.50, skin, "Torso", scale=(1.0, 0.46, 0.66), seg=26)       # chest
        for k in range(3):
            b.sphere((0.24 * s, -0.50, 3.02 - 0.27 * k), 0.24, skin, "Torso", scale=(1.0, 0.42, 0.56), seg=20)
        b.sphere((0.82 * s, -0.20, 2.80), 0.40, skin, "Torso", scale=(0.62, 0.9, 1.3), seg=20)
        x = 1.58 * s
        b.box((x, 0, 3.05), (1.06, 1.04, 1.95), skin, arm, bevel=0.26, seg=5)                          # huge arms
        b.sphere((x + 0.06 * s, 0, 3.72), 0.70, skin, arm, scale=(1.0, 0.95, 0.80), seg=26)
        b.sphere((x, -0.26, 3.20), 0.46, skin, arm, scale=(1.0, 0.86, 0.9), seg=22)
        b.box((x, 0, 2.52), (1.16, 1.14, 0.62), ir, arm, bevel=0.08)
        for z in (2.24, 2.80):
            b.box((x, 0, z), (1.22, 1.20, 0.09), br, arm, bevel=0.03)
        for k in range(3):
            b.cyl((x + 0.66 * s, (k - 1) * 0.36, 2.52), 0.09, 0.26, br, arm, radius2=0.005, seg=10, rot=(0, PI / 2 * s, 0))
        for k in range(4):
            b.box((x - 0.36 + 0.24 * k, -0.24, 2.02), (0.22, 0.66, 0.42), skin, arm, bevel=0.09)
            b.cyl((x - 0.36 + 0.24 * k, -0.56, 1.92), 0.055, 0.24, dk, arm, radius2=0.005, seg=8, rot=(2.4, 0, 0))
        b.sphere((x + 0.05 * s, 0, 3.86), 0.80, ir, arm, scale=(1, 0.98, 0.62), seg=28, cut_below=0.0)     # shoulder iron
        for a, c in ((0, 0), (0.7, 0.4), (-0.7, 0.4), (0.0, 0.75)):
            d = np.array([math.sin(c) * 0.9 * s + 0.35 * s, math.sin(a) * 0.8, 0.8])
            d /= np.linalg.norm(d)
            b.cyl(tuple(np.array([x + 0.05 * s, 0, 3.86]) + d * [0.86, 0.84, 0.62]), 0.11, 0.36, br, arm, radius2=0.005, seg=12, rot=(-math.asin(d[1]), math.atan2(d[0], d[2]), 0))
        b.box((0.54 * s, 0, 1.05), (0.98, 1.02, 1.95), skin, leg, bevel=0.20, seg=5)
        b.sphere((0.54 * s, 0.22, 0.95), 0.44, skin, leg, scale=(1, 0.9, 1.4), seg=20)
        b.box((0.54 * s, -0.02, 0.62), (1.06, 1.10, 0.46), ir, leg, bevel=0.07)
        b.box((0.54 * s, -0.02, 0.87), (1.12, 1.16, 0.09), br, leg, bevel=0.03)
        for k in range(3):
            b.sphere((0.54 * s + (k - 1) * 0.32, -0.62, 0.16), 0.20, skin, leg, scale=(0.9, 1.3, 0.8), seg=14)
            b.cyl((0.54 * s + (k - 1) * 0.32, -0.92, 0.13), 0.07, 0.24, dk, leg, radius2=0.005, seg=8, rot=(PI / 2, 0, 0))
    ti, bl = m("cloth", "#d8902c", 0.9), m("cloth", "#1c1210", 0.9)
    F.skirt(b, "#d8902c", 2.20, 1.05, x=0.60, y=0.62, flare=0.16)
    rnd = random.Random(3)
    for s, _, leg in SIDES:                                                         # tiger stripes
        for k in range(12):
            a, z = 2 * PI * k / 12, rnd.uniform(1.45, 2.0)
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
            Z.tube(b, [(0.54 * s + math.sin(a + 0.25 * (u - 0.5)) * q * (0.70 - 0.06 * u), -math.cos(a + 0.25 * (u - 0.5)) * q * (0.73 - 0.06 * u), z - 0.36 + 0.5 * u) for u in np.linspace(0, 1, 6)], lambda u: 0.075 * math.sin(PI * min(1, u + 0.08)) + 0.005, bl, leg, seg=6)
    b.box((0, 0, 2.20), (2.24, 1.28, 0.30), dk, "Torso", bevel=0.05)
    b.cyl((0, -0.68, 2.20), 0.34, 0.12, br, "Torso", rot=X90, seg=8)
    b.sphere((0, -0.75, 2.20), 0.17, m("glow", "#ff5a1c", 0.3), "Torso", scale=(1, 0.5, 1), seg=16)
    for i in range(15):                                                             # skull-sized prayer beads
        a = -1.25 + 2.5 * i / 14
        b.sphere((math.sin(a) * 0.86, -0.70 + 0.05 * abs(a), 4.02 - 0.72 * math.cos(a)), 0.13, m("wood", "#3a1c14", 0.4) if i % 3 else br, "Torso", seg=14)


def kanabo(b):
    ir, br, le = m("metal", "#38343e", 0.4, 1.0), m("metal", "#a87a34", 0.36, 1.0), m("leather", "#5a2418", 0.6)
    b.cyl((0, 0, 0), 0.15, 1.5, le, seg=16)
    for k in range(9):
        b.cyl((0, 0, -0.66 + k * 0.165), 0.175, 0.05, m("cloth", "#8a2018", 0.8), seg=16)
    b.cyl((0, 0, -0.80), 0.26, 0.16, br, seg=20)
    b.cyl((0, 0, 0.80), 0.30, 0.14, br, seg=20)
    b.cyl((0, 0, 2.70), 0.26, 3.70, ir, radius2=0.56, seg=8, smooth=False)
    b.cyl((0, 0, 4.60), 0.60, 0.18, br, seg=8, smooth=False)
    for r in range(6):
        z = 1.25 + 0.56 * r
        rad = 0.26 + 0.30 * (z - 0.85) / 3.7
        for k in range(8):
            a = 2 * PI * (k + 0.5 * (r % 2)) / 8
            b.cyl((math.cos(a) * (rad + 0.08), math.sin(a) * (rad + 0.08), z), 0.12, 0.30, br, radius2=0.005, seg=10, rot=(0, PI / 2, a))


def main(names):
    for w in names or [*CAST, "oni", "onihead", "kanabo"]:
        if w == "onihead":
            onihead()
        elif w == "kanabo":
            L.reset(); b = L.Builder(); kanabo(b); b.to_object("Kanabo"); L.export_glb(os.path.join(OUT, "kanabo.glb"))
        else:
            L.reset()
            rig = L.make_rig("CastRig")
            b = L.Builder(L.BONES)
            if w == "oni":
                oni(b, L.mat("beastskin_red", "#9c241c", 0.55))
                b.to_object("Oni", rig)
                L.export_glb(os.path.join(OUT, "oni.glb"))
            else:
                fn, st, col, streak, sk = CAST[w]
                skin = L.mat("skin", sk, 0.55)
                fn(b, skin, rig)
                b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
                H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c8283a", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
                C.finish(b, rig, "Outfit")
                L.export_glb(os.path.join(OUT, f"cast_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
