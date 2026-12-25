"""Olly the giant from "Nobody Is Ever SAD": a little boy in old pajamas who cried for a whole town for a hundred years. Completely blue, as big as a mountain.

Run: .venv/bin/python blender/build_lake_giant.py   -> assets/ns_giant.glb
Parts (pivots at the joints, stands about 8.5 high): GTorso > GHead (faces GFaceSad / GFaceOh / GFaceLaugh, one visible at a time) + GHair,
GArmL/R > GForeL/R > GHandL/R > GF<side><0-4>A > ...B, GThighL/R > GShinL/R. The head keeps the shape of the small Olly's blocky head, so it is clearly the same boy.
The colour alpha marks the glowing freckles.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402
import hair as H  # noqa: E402
import build_lake_cast  # noqa: E402,F401  (registers anime_drip)
from build_turtle_beasts import hide, mix  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
K, HC = 1.9, np.array([0, 0.05, 4.72])                                               # size and place of the head
EYE, ER = np.array([0.265, 0.47, 0.10]), 0.205
BASE, DEEP, PALE, PINK = [S.lin(c) for c in ("#4a90e8", "#2a56b8", "#8cc4fa", "#7a7af0")]
PJ, STR, PJD = S.lin("#5a8cc8"), S.lin("#c4dcf0"), S.lin("#2f5a98")


def spots(v, seed, dens=0.55, r=0.055, cell=0.34):
    """glowing freckles: 0..1 per vertex"""
    q = v / cell
    i = np.floor(q)
    h = np.abs(np.sin(i @ np.array([12.98, 78.23, 37.72]) + seed) * 43758.5) % 1
    c = np.stack([(np.abs(np.sin(i @ np.array(k) + seed) * 9631.7) % 1) * 0.5 + 0.25 for k in ((3.1, 7.7, 1.9), (9.2, 2.3, 5.5), (4.4, 6.1, 8.8))], -1)
    d = np.linalg.norm((q - i - c) * cell, axis=1)
    return S.ss(r, r * 0.45, d) * (h < dens)


def skin(v, n, dark=0.0):
    c = mix(np.tile(BASE, (len(v), 1)), DEEP, S.ss(-0.1, 0.7, S.noise3(v, 1.4, 3)) * 0.55 + dark)
    return mix(c, PALE, S.ss(0.35, 0.75, S.noise3(v, 2.1, 8)) * 0.35)


def glow(c, g):
    c = mix(c, S.lin("#c8f4ff"), g * 0.7)
    return np.c_[c, 1 - 0.85 * g]


def hide2(name, field, lo, hi, colour, res, bump=0.012, g=None, mat="beast_skin", **k):
    """hide() with glowing freckles in the alpha"""
    o = hide(name, field, lo, hi, colour, res, bump=bump, mat=mat, **k)
    if g is not None:
        me = o.data
        co, c = np.zeros(len(me.vertices) * 3, np.float32), np.zeros(len(me.vertices) * 4, np.float32)
        me.vertices.foreach_get("co", co)
        a = me.color_attributes["Col"]
        a.data.foreach_get("color", c)
        co, c = co.reshape(-1, 3) * [1, -1, 1] + np.array(k.get("origin", (0, 0, 0))), c.reshape(-1, 4)
        c = glow(c[:, :3].astype(float), g(co))
        a.data.foreach_set("color", np.clip(c, 0, 1).astype(np.float32).ravel())
    return o


def cloth(v, axis=0, w=0.21, c0=0.0):
    """faded stripes, darker where it is worn"""
    u = v[:, axis] - c0 + 0.03 * S.noise3(v, 1.6, 4)
    k = S.ss(0.30, 0.42, np.abs(((u / w) % 1) - 0.5) * 2 * 0.5 + 0.0)
    c = mix(np.tile(PJ, (len(v), 1)), STR, k * 0.85)
    c = mix(c, PJD, S.ss(0.15, 0.8, S.noise3(v, 1.1, 12)) * 0.5)
    return mix(c, S.lin("#2f7a62"), S.ss(0.45, 0.8, S.noise3(v, 1.7, 21)) * 0.55)       # algae


# ---------- the head ----------
def head_field(mouth):
    def fn(p):
        p = (p - HC) / K
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        r = np.hypot(s, f)
        d = np.hypot(np.maximum(r - 0.40, 0), np.maximum(np.abs(z) - 0.36, 0)) - 0.26 + np.minimum(np.maximum(r - 0.40, np.abs(z) - 0.36), 0)
        puff = 0.05 if mouth == "laugh" else 0.0
        d = S.smin(d, S.ell(q, (0.36, 0.42 + puff * 0.5, -0.17 + puff), (0.21, 0.21, 0.17 + puff * 0.4)), 0.10)   # cheeks
        d = S.smin(d, S.ell(q, (0, 0.67, -0.035), (0.085, 0.085, 0.075)), 0.05)                 # button nose
        d = S.smin(d, S.ell(q, (0, 0.52, -0.46), (0.22, 0.16, 0.13)), 0.10)                     # chin
        ear = S.ell(q, (0.69, 0.0, 0.0), (0.075, 0.13, 0.16))
        d = S.smin(d, S.smax(ear, -S.ell(q, (0.755, 0.04, 0.0), (0.05, 0.075, 0.10)), 0.02), 0.03)
        rr = np.linalg.norm(q - EYE, axis=-1)
        d = S.smin(d, rr - (ER + 0.03), 0.05)
        d = S.smax(d, np.minimum((1 - np.hypot((s - EYE[0]) / 0.180, (z - EYE[2]) / 0.190)) * 0.09, (f - EYE[1]) * 0.8), 0.012)
        d = np.maximum(d, -(rr - ER - 0.003))
        if mouth == "sad":                                                                    # a wobbling frown with a pushed-up lower lip
            zc = -0.285 - 1.9 * s ** 2 + 0.012 * np.sin(p[..., 0] * 42)
            d = S.smin(d, S.smax(S.ell(q, (0, 0.655, -0.345), (0.13, 0.07, 0.045)), -f, 0.01), 0.04)
            d = S.smax(d, -(np.hypot((z - zc) * 0.75, np.maximum(0.0, 0.60 - f)) - 0.020 + 0.9 * np.maximum(s - 0.17, 0)), 0.014)
        elif mouth == "oh":
            d = S.smin(d, S.ell(q, (0, 0.62, -0.30), (0.12, 0.07, 0.12)), 0.05)
            d = S.smax(d, -S.ell(q, (0, 0.66, -0.30), (0.070, 0.24, 0.082)), 0.02)
        else:
            up = z - (-0.165 + 0.75 * s ** 2)
            cav = S.smax(S.ell(q, (0, 0.52, -0.165), (0.30, 0.34, 0.31)), up, 0.02)
            d = S.smax(d, -cav, 0.02)
        return d * K * 0.92
    return fn


def head_col(mouth):
    def fn(v, n):
        q = np.abs((v - HC) / K * [1, 0, 0]) + (v - HC) / K * [0, 1, 1]
        s, f, z = q[:, 0], q[:, 1], q[:, 2]
        c = skin(v, n)
        c = mix(c, PINK, S.ss(0.20, 0.05, np.linalg.norm(q - [0.38, 0.55, -0.15], axis=1)) * 0.75)
        r = np.linalg.norm(q - EYE, axis=1) - ER
        c = mix(c, S.lin("#c84a78"), S.ss(0.085, 0.012, r) * 0.80)                            # red from crying
        c = mix(c, S.lin("#0a0c1c"), S.ss(0.018, 0.0, r))
        ins = 0 * s
        if mouth == "laugh":
            ins = S.ss(0.012, -0.004, z - (-0.165 + 0.75 * s ** 2)) * (np.linalg.norm((q - [0, 0.52, -0.165]) / [0.30, 0.34, 0.31], axis=1) < 1.045) * (s < 0.31)
        elif mouth == "oh":
            ins = (np.linalg.norm((q - [0, 0.66, -0.30]) / [0.070, 0.24, 0.082], axis=1) < 1.06) * 1.0
        else:
            ins = S.ss(0.035, 0.018, np.abs(z - (-0.285 - 1.9 * s ** 2))) * (s < 0.185) * (f > 0.5) * 0.9
        return mix(c, S.lin("#5a1c4a"), ins), np.clip(ins, 0, 1)
    return fn


def main():
    L.reset()
    p_ = lambda *a: np.array(a, float)

    # ---------- body ----------
    def torso(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0.02, 2.05), (1.12, 0.80, 1.30))
        d = S.smin(d, S.ell(q, (0, 0.10, 1.10), (1.10, 0.86, 1.00)), 0.35)                       # round belly
        d = S.smin(d, S.ell(q, (0.92, 0, 2.95), (0.50, 0.50, 0.42)), 0.25)
        d = S.smin(d, S.cap(q, (0, -0.02, 3.0), (0, 0.0, 3.75), 0.42, 0.40), 0.12)
        hem = S.smax(S.ell(q, (0, 0.05, 0.55), (1.28, 1.02, 0.75)), S.smax(0.28 + 0.05 * np.sin(np.arctan2(s, f) * 9) - z, z - 0.95, 0.05), 0.05)
        d = S.smin(d, hem, 0.12)
        lap = S.smax(np.abs(np.hypot(s - 0.02, (z - 3.25) * 1.0) - 0.60) - 0.10, S.ell(q, (0, 0.05, 3.1), (1.0, 0.92, 0.7)), 0.05)
        d = S.smin(d, S.smax(lap, 2.65 - z, 0.04), 0.06)                                         # collar
        for zz in (0.95, 1.55, 2.15, 2.72):                                                      # buttons
            d = S.smin(d, S.ell(q, (0, 0.98 - 0.10 * abs(zz - 1.3) ** 1.6, zz), (0.13, 0.07, 0.13)), 0.02)
        for i in range(5):                                                                       # wet folds
            zz = 0.75 + 0.42 * i
            band = np.abs(z - zz - 0.30 * s * (1 if i % 2 else -1) - 0.05 * np.sin(s * 5 + i)) - 0.035
            d = S.smin(d, S.smax(d - 0.05, band, 0.05), 0.07)
        return d

    def ct(v, n):
        s, z, f = np.abs(v[:, 0]), v[:, 2], v[:, 1]
        c = cloth(v, 0, 0.30)
        c = mix(c, PJD, S.ss(0.16, 0.13, s) * (f > 0) * 0.8)
        for zz in (0.95, 1.55, 2.15, 2.72):
            c = mix(c, S.lin("#fff0d0"), S.ss(0.15, 0.12, np.hypot(v[:, 0], z - zz)) * (f > 0.5))
        for x, zz, w, col in ((-0.62, 1.05, 0.26, "#e0b050"), (0.66, 1.9, 0.24, "#d8785a")):       # patches with stitches
            e = np.maximum(np.abs(v[:, 0] - x), np.abs(z - zz)) - w
            c = mix(c, S.lin(col), S.ss(0.02, 0.0, e) * (f > 0.2))
            c = mix(c, S.lin("#fff0d0"), S.ss(0.018, 0.008, np.abs(e + 0.045)) * (f > 0.2) * (np.sin((v[:, 0] + z) * 46) > 0))
        neck = S.ss(3.22, 3.34, z + 0.25 * s * (f > 0))
        return mix(c, skin(v, n), neck), 0 * s
    tor = hide2("GTorso", torso, (-1.75, -1.25, -0.4), (1.75, 1.35, 4.1), ct, 0.036, bump=0.022, mat="beast_cloth")

    # ---------- faces ----------
    hd = None
    nk = p_(0, -0.05, 3.55)
    for w, nm in (("sad", "GFaceSad"), ("oh", "GFaceOh"), ("laugh", "GFaceLaugh")):
        g = lambda v: spots(v, 2.0, 0.6, 0.05, 0.30) * S.ss(0.20, 0.30, np.linalg.norm(S.mirror((v - HC) / K) - EYE, axis=1)) * (np.abs((v - HC)[:, 2] / K + 0.12) < 0.30)
        o = hide2(nm, head_field(w), HC + p_(-1.65, -1.45, -1.45), HC + p_(1.65, 1.75, 1.35), head_col(w), 0.030, bump=0.010, g=g, parent=hd or tor, origin=nk)
        hd = hd or o
    me = o                                                                                       # tongue and teeth belong to the laughing face
    at = lambda *a: HC + p_(*a) * K
    v, f = S.polygonise(lambda p: S.smax(S.ell(p, at(0, 0.44, -0.40), (0.19 * K, 0.17 * K, 0.10 * K)), -(np.hypot(p[..., 0], (p[..., 2] - at(0, 0, -0.29)[2])) - 0.03), 0.03), at(-0.3, 0.1, -0.6), at(0.3, 0.8, -0.2), 0.03)
    S.add_mesh("GTongue", v, f[:, ::-1], L.mat("beast_flesh", "#ffffff", 0.3), np.tile(S.lin("#e0709a"), (len(v), 1)), parent=me, origin=nk)

    def teeth(p):
        d = np.full(p.shape[:-1], 9.0)
        for x, w, h in ((-0.052, 0.050, 0.075), (0.056, 0.046, 0.060), (0.150, 0.040, 0.050), (-0.150, 0.040, 0.050)):       # one front tooth is still growing
            c = at(x, 0.60 - 0.9 * x * x, -0.185 + 0.75 * x * x - h * 0.4)
            e = np.abs(p - c) - p_(w * 0.8, 0.018, h * 0.8) * K
            d = np.minimum(d, np.linalg.norm(np.maximum(e, 0), axis=-1) + np.minimum(e.max(-1), 0) - 0.02 * K * 0.5)
        return d
    v, f = S.polygonise(teeth, at(-0.3, 0.4, -0.34), at(0.3, 0.72, -0.08), 0.018)
    S.add_mesh("GTeeth", v, f[:, ::-1], L.mat("tooth", "#ffffff", 0.25), np.tile(S.lin("#fff6e4"), (len(v), 1)), parent=me, origin=nk)
    for s in (1, -1):
        S.eyeball(f"GEye{'L' if s > 0 else 'R'}", at(EYE[0] * s, EYE[1], EYE[2]), ER * K, (0.20 * s, 1.0, 0.0), L.mat("eye_slit", "#ffffff", 0.05), parent=hd)
    h = H.Anime(5)                                                                               # the same hairstyle as the small Olly
    H.STYLES["anime_drip"](h)
    v, f, c = h.mesh()
    S.add_mesh("GHair", v * [1, 1, 1] * K * 1.02 + HC, f, L.mat("hair_giant", "#ffffff", 0.35), c[:, :1] * S.lin("#2c58c0")[None] * 1.25, parent=hd, origin=nk)

    def bar(o, name, P, r, col, n=30, par=None):
        T = S.Tubes()
        T.horn(P, r, col, col, n=n, seg=12, power=0.45)
        return T.build(name, L.mat("hair_giant", "#ffffff", 0.35), parent=par or hd, origin=o)
    for s, n_ in ((1, "L"), (-1, "R")):                                                          # brows, pivot in the middle
        c = at(0.27 * s, 0.655, 0.345)
        bar(c, "GBrow" + n_, [c + p_(-0.16 * s, 0.015, -0.01) * K, c + p_(0, 0.02, 0.025) * K, c + p_(0.17 * s, -0.07, -0.01) * K], 0.075, "#1c3a8c")

    # ---------- arms with real fingers, legs ----------
    for s, n_ in ((1, "L"), (-1, "R")):
        sh, el, wr = p_(1.16 * s, 0, 2.92), p_(1.50 * s, -0.04, 1.62), p_(1.60 * s, 0.06, 0.40)

        def sleeve(a, b, ra, rb, open_=False):
            def fn(p):
                d = S.cap(p, a, b, ra, rb)
                t = ((p - a) @ (b - a)) / ((b - a) @ (b - a))
                d = d - 0.030 * np.sin(t * 26 + 2 * np.sin(np.arctan2(p[..., 1], p[..., 0] - a[0]))) * S.ss(0.1, 0.5, t)
                if open_:                                                                        # a turned-up cuff
                    cuff = S.smax(S.cap(p, a, b, rb + 0.09, rb + 0.09), np.maximum(0.82 - t, t - 1.02) * np.linalg.norm(b - a), 0.04)
                    d = S.smin(S.smax(d, (t - 0.98) * np.linalg.norm(b - a), 0.02), cuff, 0.03)
                    d = S.smax(d, -S.smax(S.cap(p, a, b, rb - 0.03, rb - 0.03), (0.9 - t) * np.linalg.norm(b - a), 0.02), 0.02)
                return d
            return fn
        cc = lambda v, n, x0: (mix(cloth(v, 0, 0.27, x0), PJD, 0 * v[:, 0]), 0 * v[:, 0])
        arm = hide2("GArm" + n_, sleeve(sh, el, 0.46, 0.42), np.minimum(sh, el) - 0.62, np.maximum(sh, el) + 0.62, lambda v, n, x=el[0]: cc(v, n, x), 0.036, bump=0.02, mat="beast_cloth", parent=tor, origin=sh)
        fo = hide2("GFore" + n_, sleeve(el, wr, 0.42, 0.40, True), np.minimum(el, wr) - 0.66, np.maximum(el, wr) + 0.62, lambda v, n, x=wr[0]: cc(v, n, x), 0.036, bump=0.02, mat="beast_cloth", parent=arm, origin=el)
        pc = wr + p_(0, 0.02, -0.52)

        def palm(p, s=s, pc=pc, wr=wr):
            d = S.cap(p, wr + p_(0, 0, 0.25), wr + p_(0, 0, -0.2), 0.27, 0.27)
            d = S.smin(d, S.ell(p, pc, (0.44, 0.22, 0.44)), 0.14)
            for k in range(4):
                d = S.smin(d, S.ell(p, pc + p_((k - 1.5) * 0.225, -0.02, -0.30 - 0.03 * (1.5 - abs(k - 1.5))), (0.15, 0.17, 0.17)), 0.07)
            d = S.smin(d, S.ell(p, pc + p_(-0.30 * s, 0.10, 0.06), (0.20, 0.18, 0.28)), 0.10)     # ball of the thumb
            for a, b in (((-0.30, 0.215, -0.10), (0.28, 0.225, -0.20)), ((-0.26, 0.225, 0.02), (0.30, 0.20, -0.02))):   # lines of the hand
                d = S.smax(d, -S.cap(p, pc + p_(a[0] * s, a[1], a[2]), pc + p_(b[0] * s, b[1], b[2]), 0.018), 0.03)
            return d
        ha = hide2("GHand" + n_, palm, pc - p_(0.75, 0.5, 0.75), pc + p_(0.75, 0.6, 1.1), lambda v, n: (mix(skin(v, n), PALE, S.ss(0.3, 0.8, n[:, 1]) * 0.55), 0 * v[:, 0]), 0.024, g=lambda v: spots(v, 5.0, 0.4, 0.045, 0.30) * (v[:, 1] < pc[1]), parent=fo, origin=wr)
        for k in range(5):
            if k < 4:
                a = pc + p_((k - 1.5) * 0.235, 0.0, -0.40 - 0.03 * (1.5 - abs(k - 1.5)))
                ln = (0.40, 0.46, 0.44, 0.34)[k if s < 0 else 3 - k] if True else 0
                b, c, r = a + p_((k - 1.5) * 0.03, 0.02, -ln), None, 0.135
                c = b + p_((k - 1.5) * 0.02, 0.05, -ln * 0.86)
            else:
                a = pc + p_(-0.42 * s, 0.12, 0.02)
                b, r = a + p_(-0.25 * s, 0.10, -0.26), 0.145
                c = b + p_(-0.10 * s, 0.05, -0.30)
            col = lambda v, n: (mix(skin(v, n), PALE, S.ss(0.3, 0.8, n[:, 1]) * 0.55), 0 * v[:, 0])
            A = hide2(f"GF{n_}{k}A", lambda p, a=a, b=b, r=r: S.smin(S.cap(p, a, b, r, r * 0.95), S.ell(p, b, (r * 1.10,) * 3), 0.05), np.minimum(a, b) - 0.22, np.maximum(a, b) + 0.22, col, 0.024, parent=ha, origin=a)

            def tip(p, b=b, c=c, r=r):
                d = S.smin(S.cap(p, b, c, r * 0.96, r * 0.84), S.ell(p, b, (r * 1.08,) * 3), 0.05)
                return S.smin(d, S.ell(p, c + p_(0, -r * 0.62, 0.02), (r * 0.62, r * 0.30, r * 0.80)), 0.012)   # nail
            hide2(f"GF{n_}{k}B", tip, np.minimum(b, c) - 0.22, np.maximum(b, c) + 0.22, lambda v, n, c=c, r=r: (mix(col(v, n)[0], S.lin("#c4e4ff"), S.ss(0.03, 0.0, np.linalg.norm((v - c - p_(0, -r * 0.62, 0.02)) / [r * 0.62, r * 0.30, r * 0.80], axis=1) - 1.05)), 0 * v[:, 0]), 0.022, parent=A, origin=b)
        hp, kn, an = p_(0.56 * s, 0.0, 0.42), p_(0.62 * s, 0.10, -1.02), p_(0.62 * s, -0.02, -2.25)
        th = hide2("GThigh" + n_, sleeve(hp, kn, 0.56, 0.46), np.minimum(hp, kn) - 0.68, np.maximum(hp, kn) + 0.68, lambda v, n, x=kn[0]: cc(v, n, x), 0.038, bump=0.02, mat="beast_cloth", parent=tor, origin=hp)
        sn = hide2("GShin" + n_, sleeve(kn, an, 0.46, 0.42, True), np.minimum(kn, an) - 0.68, np.maximum(kn, an) + 0.66, lambda v, n, x=an[0]: cc(v, n, x), 0.038, bump=0.02, mat="beast_cloth", parent=th, origin=kn)

        def foot(p, an=an, s=s):
            d = S.cap(p, an + p_(0, 0, 0.3), an + p_(0, 0, -0.1), 0.26, 0.28)
            d = S.smin(d, S.cap(p, an + p_(0, -0.05, -0.22), an + p_(0.05 * s, 0.62, -0.30), 0.27, 0.28), 0.12)
            for k in range(5):
                x = (k - 2) * 0.135 * s
                d = S.smin(d, S.ell(p, an + p_(x + 0.05 * s, 0.94 - 0.06 * k, -0.40), (0.10 - 0.012 * k + 0.02 * (k == 0), 0.16, 0.12)), 0.03)
            return S.smax(d, an[2] - 0.52 - p[..., 2], 0.03)
        hide2("GFoot" + n_, foot, an - p_(0.6, 0.5, 0.7), an + p_(0.6, 1.3, 0.5), lambda v, n: (skin(v, n), 0 * v[:, 0]), 0.032, g=lambda v: spots(v, 7.0, 0.4, 0.05, 0.32), parent=sn, origin=kn)

    # ---------- a hundred years under water: barnacles, weed, a starfish ----------
    r = np.random.default_rng(4)
    B, W = S.Tubes(), S.Tubes()
    for i in range(46):
        side = 1 if i % 2 else -1
        a, e = r.random() * 6.28, r.random() * 0.9
        n = p_(np.sin(a) * np.cos(e) * 0.8, np.cos(a) * np.cos(e) * 0.8, np.sin(e) + 0.25)
        c = p_(0.92 * side, 0, 2.95) + n * [0.50, 0.50, 0.40]
        z = 0.05 + 0.07 * r.random()
        B.horn([c - n * 0.03, c + n * z, c + n * z * 2.0], z, "#8a9ab8", "#eef2ff", n=8, seg=9, power=0.35)
    for i in range(20):
        side = 1 if i % 2 else -1
        c = p_(side * (0.62 + 0.62 * r.random()), 0.42 - 0.8 * r.random() * (i % 3 > 0), 3.10 + 0.15 * r.random())
        ln = 0.5 + 0.9 * r.random()
        t = np.linspace(0, 1, 9)
        fwd = 1 if c[1] > 0 else -1
        W.horn(np.stack([c[0] + side * 0.12 * t + 0.05 * np.sin(t * 9 + i), c[1] + fwd * (0.52 * np.sin(t * 1.6)), c[2] - ln * t ** 1.5], -1), 0.05, "#1f7a58", "#7ad08a", n=22, seg=7, flat=0.4, power=0.5)
    B.build("GBarn", L.mat("horn_shell", "#ffffff", 0.6), parent=tor)
    W.build("GWeed", L.mat("beast_weed", "#ffffff", 0.5), parent=tor)
    L.export_glb(os.path.join(OUT, "ns_giant.glb"))


if __name__ == "__main__":
    main()
