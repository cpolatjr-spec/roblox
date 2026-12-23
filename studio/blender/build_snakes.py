"""The snakes and the animals of "In This Town, the Snake Counts Every SIP".

Run: .venv/bin/python blender/build_snakes.py [bronze silver king cat camel]
Snake heads (sn_*.glb): objects SnakeSkull > DragonJaw > SnakeTongue. Neck radius 0.62, about 3.6 long, jaw.rotation.x opens the mouth
(dressBeast in shared/beast.js finds the jaw by its name). The bodies are made in the page (films/snake-pyramid/snakes.js).
Animals: sp_cat.glb (CatBody, CatHead, CatTail) and sp_camel.glb (a camel lying down; its saddle is part of the page).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
EYE = np.array([0.50, 0.66, 0.24])
EYE_R = 0.17
HINGE = (0, -0.35, -0.12)


def mix(a, b, k):
    k = np.asarray(k)
    return a * (1 - k[:, None]) + b * k[:, None]


def snake(kind):
    """kind: bronze (blind, broad, crusted), silver (slim and sharp), king (cobra: heavy brow, ridges, long fangs)."""
    L.reset()
    wide = {"bronze": 1.12, "silver": 0.86, "king": 1.0}[kind]
    blind = kind == "bronze"

    def lipz(f):
        return -0.13 - 0.045 * np.sin(np.clip(f + 0.3, 0, 3) * 2.6) + 0.05 * S.ss(1.2, 1.75, f)

    def skull(p):
        q = S.mirror(p)
        q = np.stack([q[..., 0] / wide, q[..., 1], q[..., 2]], -1)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, -0.10, 0.12), (0.66, 0.90, 0.40))
        d = S.smin(d, S.ell(q, (0.46, -0.22, 0.02), (0.40, 0.66, 0.30)), 0.16)                    # poison glands: the back of the head is broad
        d = S.smin(d, S.cap(q, (0, 0.45, 0.08), (0, 1.42, 0.02), 0.44, 0.31), 0.20)               # snout
        d = S.smin(d, S.cap(q, (0.22, 0.6, 0.0), (0.18, 1.52, -0.02), 0.24, 0.17), 0.10)
        d = S.smin(d, S.ell(q, (0.10, 1.55, 0.10), (0.20, 0.18, 0.16)), 0.09)                     # blunt nose
        d = S.smax(d, -S.ell(q, (0.20, 1.69, 0.15), (0.05, 0.09, 0.04)), 0.03)
        d = S.smax(d, -S.ell(q, (0.50, 1.12, 0.08), (0.12, 0.11, 0.07)), 0.05)                    # heat pit
        brow = 0.13 if kind == "king" else 0.10
        d = S.smin(d, S.cap(q, (0.24, 1.10, 0.27), (0.50, 0.66, 0.43), 0.07, brow), 0.06)
        d = S.smin(d, S.cap(q, (0.50, 0.66, 0.43), (0.60, 0.12, 0.34), brow, 0.08), 0.07)
        d = S.smin(d, S.cap(q, (0.0, -0.35, 0.06), (0, -1.80, -0.02), 0.50, 0.62), 0.22)          # neck
        d = S.smax(d, np.minimum(lipz(f) - z, (f + 0.30) * 0.8), 0.05)                            # mouth line, far back
        d = S.smin(d, S.cap(q, (0.52, -0.10, -0.10), (0.27, 1.40, -0.09), 0.055, 0.05), 0.05)     # lip
        if blind:                                                                                # where the eyes were: crusted, scarred plates
            for a, b, r in (((0.40, 0.84, 0.32), (0.62, 0.46, 0.16), 0.085), ((0.60, 0.80, 0.18), (0.50, 0.48, 0.33), 0.07), ((0.52, 0.94, 0.20), (0.62, 0.60, 0.26), 0.06)):
                d = S.smin(d, S.cap(q, a, b, r), 0.05)
            return d
        rr = np.linalg.norm(q - EYE, axis=-1)
        d = S.smax(d, -S.ell(q, (0.66, 0.68, 0.23), (0.17, 0.20, 0.14)), 0.06)
        d = S.smin(d, rr - (EYE_R + 0.03), 0.04)
        u = (f - EYE[1]) * 0.94 + (z - EYE[2]) * -0.34
        v = (z - EYE[2]) * 0.94 + (f - EYE[1]) * 0.34
        al = np.hypot(u / 0.165, (v + 0.01) / np.where(v > -0.01, 0.085, 0.11))
        d = S.smax(d, np.minimum((1 - al) * 0.06, (s - EYE[0]) * 0.8), 0.014)
        return np.maximum(d, -(rr - EYE_R - 0.003))

    def jaw(p):
        q = S.mirror(p)
        q = np.stack([q[..., 0] / wide, q[..., 1], q[..., 2]], -1)
        f, z = q[..., 1], q[..., 2]
        d = S.cap(q, (0.50, -0.30, -0.22), (0.17, 1.36, -0.27), 0.15, 0.11)
        d = S.smin(d, S.cap(q, (0, 0.1, -0.42), (0, 1.36, -0.34), 0.28, 0.13), 0.18)
        d = S.smin(d, S.ell(q, (0, 1.42, -0.30), (0.19, 0.15, 0.10)), 0.08)
        d = S.smin(d, S.ell(q, (0.50, -0.25, -0.20), (0.17, 0.34, 0.18)), 0.08)
        d = S.smax(d, -S.ell(q, (0, 0.55, -0.12), (0.27, 0.95, 0.20)), 0.05)
        return S.smax(d, z - lipz(f) + 0.02 - 0.05 * S.ss(-0.1, -0.4, f), 0.04)

    pal = {"bronze": ("#4a2c12", "#a8662a", "#d8a860", "#2f8a78"), "silver": ("#5a6a84", "#b8c8de", "#eef4ff", "#7fa8e0"), "king": ("#06100e", "#0e2a22", "#c89a3c", "#1f9a62")}[kind]
    top, side, belly, spot = [S.lin(c) for c in pal]
    inner = S.lin({"bronze": "#5a2418", "silver": "#4a2a5a", "king": "#5a0f20"}[kind])

    def col_skull(v, n):
        s, f, z = np.abs(v[:, 0]) / wide, v[:, 1], v[:, 2]
        c = mix(np.tile(side, (len(v), 1)), top, S.ss(0.10, 0.36, z + 0.08 * S.noise3(v, 3, 4)))
        if kind == "bronze":
            c = mix(c, spot, S.ss(0.10, 0.55, S.noise3(v, 2.6, 6)) * 0.85)                        # green patina of old bronze
        if kind == "silver":
            c = mix(c, spot, 0.8 * np.exp(-((s - 0.30 + 0.12 * f) / 0.07) ** 2) * S.ss(0.1, 0.3, z))
        if kind == "king":
            for a in (0.12, 0.34):                                                               # emerald stripes from the nose over the head
                c = mix(c, spot, 0.9 * np.exp(-((s - a - 0.10 * (0.8 - f) * (a > 0.2)) / 0.035) ** 2) * S.ss(0.12, 0.3, z))
        c = mix(c, belly, S.ss(-0.1, -0.6, n[:, 2]) * S.ss(-0.3, -0.8, f))
        c = mix(c, belly, 0.7 * S.ss(0.02, -0.08, z) * S.ss(-0.4, 0.2, f))
        if not blind:
            c = mix(c, S.lin("#050808"), S.ss(0.06, 0.0, np.linalg.norm(np.c_[s, f, z] - EYE, axis=1) - EYE_R - 0.012))
        ins = S.ss(-0.55, -0.85, n[:, 2]) * S.ss(-0.3, -0.2, f)
        c = mix(c, inner, ins)
        em = {"bronze": 0.0, "silver": 0.25, "king": 0.8}[kind] * S.ss(1.2, -0.4, f) * (0.5 + 0.5 * S.noise3(v, 3, 8))
        return c, ins, np.clip(em, 0, 1)

    def col_jaw(v, n):
        f, z = v[:, 1], v[:, 2]
        c = mix(np.tile(side, (len(v), 1)), belly, S.ss(-0.20, -0.36, z))
        ins = S.ss(0.35, 0.7, n[:, 2]) * S.ss(-0.4, -0.2, f)
        return mix(c, inner, ins), ins, 0 * f

    def skin(name, field, lo, hi, size_f, colour, res=0.0155, seed=1, **k):
        v, f = S.polygonise(field, lo, hi, res)
        n = S.field_normals(field, v)
        ao = S.cavity(field, v, n)
        size = size_f(v)
        e, rn, ctr = S.scales(v, size, seed)
        q = S.mirror(v) / [wide, 1, 1]
        smooth = 1 if blind else np.clip((np.linalg.norm(q - EYE, axis=1) - EYE_R) / 0.07, 0.12, 1)
        plate = S.ss(0.0, 0.26, e)
        dome = np.clip((v - ctr) @ np.array([0, 0.9, 0.35]) / size, -1, 1)
        h = size * smooth * (0.15 * plate + 0.09 * plate * dome + 0.05 * (rn - 0.5) * plate)
        c, ins, ember = colour(v, n)
        v2 = v + n * (h * (1 - ins))[:, None]
        f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
        groove = (0.25 + 0.75 * plate) * (1 - ins) + ins
        rim = 1 + 0.55 * np.exp(-((e - 0.28) / 0.10) ** 2) * (1 - ins)
        c = c * (ao * groove * rim * (1 + 0.4 * (rn - 0.5) * (1 - ins)))[:, None] * (1 + 0.10 * S.noise3(v, 30, 9))[:, None]
        glow = ember * (1 - S.ss(0.0, 0.20, e)) * (1 - ins)
        print(kind, name, len(v))
        return S.add_mesh(name, v2, f, L.mat("beast_hide", "#ffffff", 0.5), np.c_[c, 1 - np.clip(glow, 0, 1)], normals=S.mesh_normals(v2, f), **k)

    size_s = lambda v: 0.085 + 0.09 * S.ss(1.0, -0.8, v[:, 1]) + 0.03 * S.ss(0.5, 1.4, v[:, 1])
    head = skin("SnakeSkull", skull, (-1.2, -1.95, -0.85), (1.2, 1.9, 0.75), size_s, col_skull)
    jw = skin("DragonJaw", jaw, (-1.0, -0.8, -0.85), (1.0, 1.7, 0.1), lambda v: 0.10 + 0.05 * S.ss(1.2, 0.0, v[:, 1]), col_jaw, seed=2, parent=head, origin=HINGE)

    tooth, horn, flesh = L.mat("tooth", "#ffffff", 0.22), L.mat("horn_dark", "#ffffff", 0.35), L.mat("beast_flesh", "#ffffff", 0.28)
    T = S.Tubes()
    fl = {"bronze": 0.50, "silver": 0.62, "king": 0.66}[kind]
    x = 0.21 * wide
    T.pair([(x, 1.36, -0.12), (x + 0.02, 1.42, -0.12 - fl * 0.55), (x, 1.20, -0.12 - fl)], 0.072, "#c8b890", "#fffdf2", n=30, seg=12)
    for i, f in enumerate(np.linspace(0.15, 1.12, 8)):
        T.pair([((0.44 - 0.16 * f) * wide, f, -0.12), ((0.44 - 0.16 * f) * wide, f - 0.02, -0.21), ((0.43 - 0.16 * f) * wide, f - 0.07, -0.29)], 0.028, "#a89870", "#f0e8d0", n=12, seg=8)
    T.build("SnakeFangs", tooth, parent=head)
    T = S.Tubes()
    T.pair([(0.12 * wide, 1.36, -0.20), (0.12 * wide, 1.36, -0.05), (0.11 * wide, 1.28, 0.10)], 0.045, "#c8b890", "#fffdf2", n=20, seg=10)
    for i, f in enumerate(np.linspace(0.2, 1.15, 7)):
        T.pair([((0.42 - 0.17 * f) * wide, f, -0.22), ((0.42 - 0.17 * f) * wide, f - 0.02, -0.13), ((0.41 - 0.17 * f) * wide, f - 0.06, -0.06)], 0.026, "#a89870", "#f0e8d0", n=12, seg=8)
    T.build("SnakeTeethLow", tooth, parent=jw, origin=HINGE)

    H = S.Tubes()
    hc = {"bronze": ("#3a2410", "#d8a050"), "silver": ("#8898b8", "#ffffff"), "king": ("#0a0f0c", "#e0b050")}[kind]
    if kind == "king":                                                                           # a row of golden-tipped ridges behind the brows
        for t in np.linspace(0, 1, 5):
            a = np.array([0.50, 0.50, 0.44]) * (1 - t) + np.array([0.70, -0.70, 0.22]) * t
            H.pair([a, a + [0.10, -0.12, 0.10 + 0.06 * t], a + [0.20 + 0.10 * t, -0.42 - 0.20 * t, 0.16]], 0.075, *hc, n=24, seg=12, rings=5)
        H.horn([(0, 1.36, 0.22), (0, 1.38, 0.36), (0, 1.26, 0.50)], 0.07, *hc, n=20, seg=12)
    elif kind == "silver":                                                                       # swept-back blades: made for speed
        for a, b_ in (((0.46, 0.30, 0.36), (0.80, -1.05, 0.52)), ((0.62, 0.0, 0.10), (1.06, -1.15, 0.12))):
            a, b_ = np.array(a) * [wide, 1, 1], np.array(b_) * [wide, 1, 1]
            H.pair([a, (a + b_) / 2 + [0.06, 0, 0.05], b_], 0.10, *hc, n=30, seg=12, flat=0.35)
    else:                                                                                        # worn knobs, one row is broken off
        for t in np.linspace(0, 1, 6):
            a = np.array([0.30, 1.0, 0.28]) * (1 - t) + np.array([0.62, -0.75, 0.30]) * t
            H.pair([a, a + [0.04, -0.03, 0.10], a + [0.07, -0.10, 0.17]], 0.085, *hc, n=16, seg=10)
    for i, f in enumerate(np.linspace(0.55, -1.5, 8)):                                            # ridge over the middle
        zs = np.linspace(1.0, -0.6, 300)
        z = zs[np.argmax(skull(np.stack([np.zeros(300), np.full(300, f), zs], -1)) < 0)]
        H.horn([(0, f, z - 0.04), (0, f - 0.05, z + 0.08), (0, f - 0.20, z + 0.13)], 0.075, *hc, n=14, seg=10, flat=0.6)
    H.build("SnakeRidges", horn, parent=head)

    def tongue(p):                                                                                # forked, long: the page slides it in and out
        q = S.mirror(p)
        d = S.smin(S.cap(q, (0, 0.1, -0.24), (0, 1.55, -0.20), 0.075, 0.055), S.cap(q, (0.01, 1.52, -0.20), (0.20, 2.15, -0.12), 0.045, 0.010), 0.03)
        return d
    v, f = S.polygonise(tongue, (-0.35, 0.0, -0.4), (0.35, 2.25, 0.05), 0.016)
    n = S.field_normals(tongue, v)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    S.add_mesh("SnakeTongue", v, f, flesh, np.tile(S.lin({"bronze": "#7a3a28", "silver": "#5a6ad0", "king": "#d02848"}[kind]), (len(v), 1)), parent=jw, origin=HINGE, normals=n)
    if not blind:
        for s in (1, -1):
            S.eyeball(f"SnakeEye{'L' if s > 0 else 'R'}", EYE * [s * wide, 1, 1], EYE_R, (0.72 * s, 0.70, -0.06), L.mat("eye_slit", "#ffffff", 0.05), parent=head)
    L.export_glb(os.path.join(OUT, f"sn_{kind}.glb"))


def furry(name, field, lo, hi, colour, res=0.02, parent=None, origin=(0, 0, 0), bump=0.012, freq=26):
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v)
    ao = S.cavity(field, v, n)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    st = S.noise3(v * [1, 0.35, 0.5], freq, 3)                                                    # hair runs along the body
    v2 = v + n * (bump * st)[:, None]
    c = colour(v, n) * (ao * (1 + 0.22 * st))[:, None]
    return S.add_mesh(name, v2, f, L.mat("beast_fur", "#ffffff", 0.9), c, normals=S.mesh_normals(v2, f), parent=parent, origin=origin)


def cat():
    """A sitting ginger cat, about 2.1 high. Head and tail turn on their own."""
    L.reset()
    org, dk, cream = S.lin("#d07a2a"), S.lin("#8a3f12"), S.lin("#f4e2c4")

    def body(p):
        q = S.mirror(p)
        d = S.smin(S.ell(q, (0, -0.22, 0.52), (0.46, 0.58, 0.52)), S.cap(q, (0, 0.02, 0.6), (0, 0.24, 1.18), 0.40, 0.27), 0.16)
        d = S.smin(d, S.ell(q, (0.34, -0.18, 0.34), (0.24, 0.44, 0.34)), 0.08)
        d = S.smin(d, S.cap(q, (0.17, 0.30, 0.95), (0.15, 0.44, 0.12), 0.15, 0.10), 0.07)
        d = S.smin(d, S.ell(q, (0.15, 0.52, 0.09), (0.12, 0.17, 0.09)), 0.05)
        d = S.smin(d, S.ell(q, (0.40, 0.22, 0.08), (0.12, 0.24, 0.08)), 0.05)
        return S.smax(d, -p[..., 2] + 0.005, 0.02)

    def head(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 0.34, 1.55), (0.47, 0.42, 0.40))
        d = S.smin(d, S.ell(q, (0.13, 0.70, 1.43), (0.16, 0.12, 0.11)), 0.06)
        d = S.smin(d, S.ell(q, (0.30, 0.45, 1.40), (0.19, 0.22, 0.17)), 0.08)
        ear = S.cap(q, (0.28, 0.28, 1.82), (0.38, 0.22, 2.14), 0.17, 0.02)
        ear = S.smax(ear, -S.cap(q, (0.29, 0.42, 1.82), (0.38, 0.34, 2.08), 0.11, 0.01), 0.02)
        d = S.smin(d, ear, 0.05)
        return S.smax(d, -S.ell(q, (0.20, 0.735, 1.62), (0.125, 0.09, 0.125)), 0.02)

    def tail(p):
        d = 9.0
        P = [(0, -0.72, 0.16), (0.42, -0.72, 0.13), (0.72, -0.32, 0.12), (0.70, 0.14, 0.13), (0.48, 0.42, 0.15)]
        for a, b in zip(P, P[1:]):
            d = np.minimum(d, S.cap(p, a, b, 0.12)) if np.isscalar(d) else S.smin(d, S.cap(p, a, b, 0.12), 0.05)
        return d

    def col(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        c = mix(np.tile(org, (len(v), 1)), dk, S.ss(0.35, 0.75, np.sin((f * 0.8 - z * 0.5) * 17 + S.noise3(v, 3, 2) * 1.2)) * S.ss(0.05, 0.3, s + 0.6 * (z > 1.75)) * 0.85)
        c = mix(c, cream, np.maximum(S.ss(0.22, 0.10, s) * S.ss(0.25, 0.42, f) * S.ss(1.25, 1.1, z), S.ss(1.50, 1.38, z) * S.ss(0.52, 0.64, f) * (z > 1.2)))
        c = mix(c, S.lin("#e8907a"), S.ss(0.05, 0.02, np.linalg.norm(np.c_[s, f - 0.815, z - 1.50], axis=1) - 0.02))
        return mix(c, S.lin("#e0988a"), S.ss(0.10, 0.04, np.abs(s - 0.33)) * (z > 1.84) * S.ss(0.30, 0.36, f))
    root = furry("CatBody", body, (-0.8, -1.0, -0.05), (0.8, 0.9, 1.5), col)
    hd = furry("CatHead", head, (-0.7, -0.2, 1.0), (0.7, 1.0, 2.3), col, parent=root, origin=(0, 0.22, 1.25))
    furry("CatTail", tail, (-0.3, -1.0, -0.05), (1.0, 0.7, 0.4), lambda v, n: mix(np.tile(org, (len(v), 1)), dk, S.ss(0.2, 0.6, np.sin(np.arctan2(v[:, 1], v[:, 0] - 0.2) * 9))), parent=root, origin=(0, -0.7, 0.15))
    for s in (1, -1):
        S.eyeball(f"CatEye{'L' if s > 0 else 'R'}", (0.20 * s, 0.655, 1.62), 0.115, (0.12 * s, 1, 0), L.mat("eye_slit", "#ffffff", 0.05), parent=hd)
    W = S.Tubes()
    for k in range(3):
        W.pair([(0.18, 0.78, 1.45 - 0.03 * k), (0.50, 0.80, 1.47 - 0.07 * k), (0.78, 0.66, 1.44 - 0.13 * k)], 0.010, "#ffffff", "#ffffff", n=16, seg=5)
    W.build("CatWhiskers", L.mat("tooth", "#ffffff", 0.3), parent=hd)
    L.export_glb(os.path.join(OUT, "sp_cat.glb"))


def camel():
    """A camel asleep with its legs folded, about 6 long. The saddle comes on top of the hump."""
    L.reset()
    sand, dk, lt = S.lin("#c08a50"), S.lin("#6a4020"), S.lin("#e8c898")

    def field(p):
        q = S.mirror(p)
        d = S.ell(q, (0, -0.4, 1.25), (0.95, 2.05, 0.95))
        d = S.smin(d, S.ell(q, (0, -0.45, 2.15), (0.55, 0.85, 0.85)), 0.35)                       # hump
        d = S.smin(d, S.ell(q, (0.55, -1.75, 0.80), (0.55, 0.95, 0.70)), 0.25)                    # hind legs, folded
        d = S.smin(d, S.cap(q, (0.72, -1.2, 0.35), (0.72, 0.1, 0.22), 0.27, 0.20), 0.12)
        d = S.smin(d, S.cap(q, (0.60, 1.1, 0.75), (0.66, 1.75, 0.28), 0.36, 0.24), 0.15)          # front legs, folded
        d = S.smin(d, S.cap(q, (0.62, 1.75, 0.24), (0.60, 0.7, 0.16), 0.22, 0.17), 0.08)
        neck = [(0, 1.35, 1.35), (0, 2.15, 1.05), (0, 2.75, 1.55), (0, 2.85, 2.35)]
        for i, (a, b) in enumerate(zip(neck, neck[1:])):
            d = S.smin(d, S.cap(q, a, b, 0.58 - 0.11 * i, 0.47 - 0.10 * i), 0.18)
        d = S.smin(d, S.cap(q, (0, 2.80, 2.50), (0, 3.45, 2.28), 0.34, 0.25), 0.12)               # head
        d = S.smin(d, S.ell(q, (0.09, 3.62, 2.17), (0.20, 0.22, 0.20)), 0.08)
        d = S.smax(d, -S.ell(q, (0, 3.60, 2.06), (0.30, 0.34, 0.018)), 0.02)                      # mouth
        d = S.smax(d, -S.ell(q, (0.11, 3.82, 2.26), (0.03, 0.05, 0.05)), 0.02)
        d = S.smin(d, S.ell(q, (0.27, 2.98, 2.56), (0.09, 0.17, 0.10)), 0.05)                     # closed, heavy eyelids
        d = S.smax(d, -S.cap(q, (0.375, 2.86, 2.51), (0.36, 3.10, 2.49), 0.016), 0.012)
        d = S.smin(d, S.ell(q, (0.30, 2.62, 2.80), (0.06, 0.10, 0.17)), 0.04)
        return S.smax(d, -p[..., 2] + 0.01, 0.03)

    def col(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        c = mix(np.tile(sand, (len(v), 1)), dk, 0.8 * S.ss(2.3, 2.9, z) * (f < 1) + 0.5 * S.ss(0.4, 0.8, S.noise3(v, 1.4, 5)))
        c = mix(c, lt, S.ss(0.9, 0.3, z) * 0.6 + 0.6 * S.ss(3.4, 3.7, f))
        return mix(c, S.lin("#1a0c06"), S.ss(0.05, 0.015, np.hypot(z - 2.50, np.maximum(0, np.abs(f - 2.98) - 0.11))) * (s > 0.30))
    furry("Camel", field, (-1.4, -3.0, -0.05), (1.4, 4.0, 3.2), col, res=0.036, bump=0.03, freq=11)
    W = S.Tubes()
    for k in range(6):
        W.pair([(0.36, 2.86 + 0.045 * k, 2.50), (0.42, 2.86 + 0.05 * k, 2.44), (0.47, 2.86 + 0.055 * k, 2.42)], 0.012, "#1a0c06", "#1a0c06", n=8, seg=5)
    W.build("CamelLashes", L.mat("horn_dark", "#ffffff", 0.6))
    L.export_glb(os.path.join(OUT, "sp_camel.glb"))


if __name__ == "__main__":
    for w in sys.argv[1:] or ["bronze", "silver", "king", "cat", "camel"]:
        snake(w) if w in ("bronze", "silver", "king") else globals()[w]()
