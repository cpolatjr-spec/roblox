"""The Stone Emperor of "My Village Is a Battle ARENA": a marble ruler as big as a hill. Carved curls and beard, a laurel of stone leaves, bare chest,
a toga with deep folds, a cloak of stone overgrown with ivy, sandals. (Skeleton and hands of build_wall_giant.py; everything you see is new.)

Run: .venv/bin/python blender/build_emperor.py   -> assets/ar_emperor.glb
Parts as in build_wall_giant.py plus GCloak, GIvy, GLaurel. The veins and the glowing cracks are drawn by films/arena/emperor.js.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402
from build_turtle_beasts import hide, mix  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
K, HC = 1.9, np.array([0, 0.18, 4.72])
P = lambda *a: np.array(a, float)
at = lambda *a: HC + P(*a) * K
EYE, ER = P(0.245, 0.47, 0.15), 0.125
PIV = P(0, -0.05, -0.16)


def arc(a, r=0.0):
    return math.sin(a) * (0.40 + r), 0.26 + math.cos(a) * (0.42 + r)


STONE = dict(skin=("#d9d2c6", "#8f8a86", "#f6f1e6", "#b7ada2"), cloth=("#c9c0b2", "#6f6a68", "#efe8da"), legs=("#c4bbae", "#77716c"), nose=(0.085, 0.17, 0.125), nosez=0.02, ear=(0.06, 0.12, 0.15), teeth="#e8e2d6", res=0.92, tooth=(0.10, 0.15), gap=0.0)


def build(c):
    L.reset()
    name = "emperor"
    BASE, DEEP, PALE, RED = [S.lin(x) for x in c["skin"]]
    CL, CLD, CLL = [S.lin(x) for x in c["cloth"]]
    LG, LGD = [S.lin(x) for x in c["legs"]]
    INS, R = S.lin("#1a1210"), c["res"]

    def skin(v, n):
        q = mix(np.tile(BASE, (len(v), 1)), DEEP, S.ss(0.0, 0.8, S.noise3(v, 1.1, 3)) * 0.35)
        q = mix(q, PALE, S.ss(0.2, 0.75, S.noise3(v, 1.7, 8)) * 0.45)
        q = mix(q, S.lin("#7c8a5a"), S.ss(0.45, 0.85, S.noise3(v, 1.9, 21)) * S.ss(0.1, 0.8, n[:, 2]) * 0.55)        # moss where the rain stays
        return mix(q, S.lin("#5c5650"), S.ss(0.5, 0.9, S.noise3(v * [1, 1, 0.25], 5.0, 17)) * 0.30)                  # streaks of rain

    def cloth(v, base=CL, dark=CLD, light=CLL):
        q = mix(np.tile(base, (len(v), 1)), light, S.ss(0.0, 0.8, S.noise3(v, 1.6, 4)) * 0.5)
        return mix(q, dark, S.ss(0.1, 0.9, S.noise3(v * [1, 1, 0.3], 2.2, 12)) * 0.5)

    # ---------- body ----------
    SH0, SH1 = P(1.05, 0.0, 3.55), P(-1.25, 0.15, 1.35)                                   # the toga runs from his left shoulder to his right hip

    def torso(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0.0, 2.55), (1.30, 0.80, 0.95))
        d = S.smin(d, S.ell(q, (0, 0.05, 1.45), (1.08, 0.80, 0.95)), 0.30)
        d = S.smin(d, S.ell(q, (1.08, 0, 2.98), (0.60, 0.58, 0.52)), 0.22)
        d = S.smin(d, S.cap(q, (0, -0.05, 3.0), (0, 0.05, 3.9), 0.56, 0.48), 0.16)
        d = S.smin(d, S.cap(q, (0.2, -0.05, 3.62), (1.0, -0.05, 3.25), 0.26, 0.24), 0.14)
        d = S.smin(d, S.ell(q, (0.50, 0.56, 2.74), (0.52, 0.32, 0.40)), 0.07)                # chest
        for k in range(3):                                                                    # stomach
            d = S.smin(d, S.ell(q, (0.24, 0.70 - 0.02 * k, 2.12 - 0.33 * k), (0.22, 0.16, 0.16)), 0.05)
        d = S.smax(d, -S.cap(q, (0, 0.92, 2.9), (0, 0.92, 1.3), 0.05), 0.06)
        an = np.arctan2(s, f)
        hem = S.smax(S.ell(q, (0, 0.10, 0.60), (1.36, 1.10, 0.90)), S.smax(0.10 + 0.10 * np.sin(an * 7) - z, z - 1.12, 0.05), 0.05)
        d = S.smin(d, hem + 0.05 * np.sin(np.arctan2(p[..., 0], f) * 15 + z * 1.5), 0.05)
        # the toga: a wide band of folds across the chest, over the left shoulder
        u = (p[..., 0] - SH1[0]) / (SH0[0] - SH1[0])
        zc = SH1[2] + u * (SH0[2] - SH1[2])
        w = 0.50 + 0.22 * np.clip(1 - u, 0, 1)
        off = (p[..., 2] - zc)
        band = np.abs(off) - w
        fold = 0.12 + 0.055 * np.sin(off * 17 + 2.2 * np.sin(u * 3.0)) + 0.02 * np.sin(off * 39 + u * 5)
        d = S.smin(d, S.smax(d - fold, band, 0.05), 0.02)
        belt = np.abs(z - 1.10) - 0.13
        return S.smin(d, S.smax(d - 0.12 - 0.02 * np.sin(an * 40), belt, 0.04), 0.02)

    def ct(v, n):
        u = (v[:, 0] - SH1[0]) / (SH0[0] - SH1[0])
        band = np.abs(v[:, 2] - (SH1[2] + u * (SH0[2] - SH1[2]))) - (0.50 + 0.22 * np.clip(1 - u, 0, 1))
        k = np.maximum(S.ss(0.04, 0.0, band), S.ss(1.26, 1.22, v[:, 2]))
        q = mix(skin(v, n), cloth(v), k)
        return mix(q, S.lin("#8a7c5a"), S.ss(0.15, 0.12, np.abs(v[:, 2] - 1.10)) * 0.7), 0 * k
    tor = hide("GTorso", torso, (-1.95, -1.35, -0.5), (1.95, 1.75, 4.3), ct, 0.036 * R, bump=0.010, mat="beast_hide")

    # ---------- head ----------
    def lip(p, z0, r, dz=0.0):
        """a rounded lip along the arc"""
        s, f = np.abs(p[..., 0]), p[..., 1] - 0.26
        a = np.clip(np.arctan2(s, f), 0, 1.45)
        g = np.sqrt((s - np.sin(a) * 0.47) ** 2 + (f - np.cos(a) * 0.49) ** 2 + (p[..., 2] - z0 - dz * a * a) ** 2)
        return g - r * (1 - 0.25 * (a / 1.45) ** 2)

    def full(q):
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, -0.02, 0.22), (0.56, 0.60, 0.54))
        d = S.smin(d, S.ell(q, (0, 0.10, -0.10), (0.53, 0.54, 0.42)), 0.12)
        d = S.smin(d, S.ell(q, (0.38, 0.40, 0.00), (0.17, 0.17, 0.11)), 0.08)                  # cheeks
        d = S.smin(d, S.cap(q, (0.06, 0.60, 0.285), (0.42, 0.44, 0.36), 0.10, 0.075), 0.05)       # brow ridge
        d = S.smin(d, S.cap(q, (0, 0.54, 0.34), (0, 0.70, 0.08), 0.075, 0.095), 0.05)              # bridge of the nose
        return d

    def eyes(d, q):
        rr = np.linalg.norm(q - EYE, axis=-1)
        d = S.smin(d, rr - (ER + 0.045), 0.05)
        d = S.smax(d, np.minimum((1 - np.hypot((q[..., 0] - EYE[0]) / 0.140, (q[..., 2] - EYE[2]) / 0.135)) * 0.09, (q[..., 1] - EYE[1]) * 0.8), 0.012)
        return np.maximum(d, -(rr - ER - 0.003))

    CAV = lambda q: S.ell(q, (0, 0.24, -0.20), (0.45, 0.47, 0.27))

    def head(p):
        q = S.mirror((p - HC) / K)
        d = full(q)
        d = np.maximum(d, -S.smax(q[..., 2] + 0.17 - 0.06 * q[..., 0], -0.02 - q[..., 1], 0.05))    # everything below the upper lip is jaw
        d = S.smin(d, lip(q, -0.150, 0.062, -0.03), 0.05)
        ex, ey, ez = c["ear"]
        ear = S.ell(q, (0.62 + ex, -0.02, 0.06 + (0.05 if ex > 0.15 else 0)), (ex, ey, ez))
        d = S.smin(d, S.smax(ear, -S.ell(q, (0.64 + ex, 0.05, 0.06), (ex * 0.7, ey * 0.6, ez * 0.62)), 0.02), 0.04)
        d = eyes(d, q)
        for i in range(3):                                                                    # wrinkles on the forehead
            d = S.smax(d, -(np.hypot(q[..., 2] - 0.50 - 0.075 * i - 0.05 * q[..., 0] ** 2 + 0.01 * np.sin(q[..., 0] * 20 + i), np.maximum(0, 0.30 - q[..., 1])) - 0.012), 0.03)
        return S.smax(d, -CAV(q), 0.015) * K * 0.9

    def hc(v, n):
        q = np.abs((v - HC) / K * [1, 0, 0]) + (v - HC) / K * [0, 1, 1]
        w = skin(v, n)
        w = mix(w, DEEP, S.ss(0.24, 0.05, np.linalg.norm(q - [0.40, 0.52, -0.03], axis=1)) * 0.2)
        w = mix(w, RED, S.ss(0.03, -0.01, lip(q, -0.150, 0.062, -0.03)) * 0.6)
        r = np.linalg.norm(q - EYE, axis=1) - ER
        w = mix(w, S.lin("#3a322c"), S.ss(0.07, 0.012, r) * 0.7)
        w = mix(w, S.lin("#140808"), S.ss(0.018, 0.0, r))
        ins = S.ss(0.02, -0.004, CAV(q) - 0.012) * (q[:, 2] < 0.06) * (lip(q, -0.150, 0.062, -0.03) > 0.004)
        return mix(w, INS, ins), ins
    nk = P(0, 0.02, 3.70)
    hd = hide("GHead", head, at(-1.15, -0.80, -0.75), at(1.15, 0.95, 0.90), hc, 0.030 * R, bump=0.014, parent=tor, origin=nk)

    def jaw(p):
        q = S.mirror((p - HC) / K)
        d = S.ell(q, (0, 0.20, -0.34), (0.53, 0.50, 0.33))
        d = S.smin(d, S.ell(q, (0, 0.62, -0.52), (0.20, 0.14, 0.13)), 0.10)
        d = S.smax(d, q[..., 2] + 0.245, 0.03)
        d = S.smin(d, lip(q, -0.262, 0.070 if name == "giant" else 0.060, 0.02), 0.05)
        return S.smax(d, -CAV(q), 0.015) * K * 0.9

    def jc(v, n):
        q = np.abs((v - HC) / K * [1, 0, 0]) + (v - HC) / K * [0, 1, 1]
        w = mix(skin(v, n), RED, S.ss(0.03, -0.01, lip(q, -0.262, 0.070, 0.02)) * 0.7)
        ins = S.ss(0.02, -0.004, CAV(q) - 0.012) * (lip(q, -0.262, 0.070, 0.02) > 0.004)
        return mix(w, INS, ins), ins
    jw = hide("GJaw", jaw, at(-0.70, -0.45, -0.80), at(0.70, 0.95, -0.12), jc, 0.026 * R, bump=0.012, parent=hd, origin=at(*PIV))

    # nose on its own, so it can twitch
    nx, ny, nz = c["nose"]
    nc = P(0, 0.60 + ny * 0.62, c["nosez"])

    def nose(p):
        q = S.mirror((p - HC) / K)
        d = S.ell(q, nc, (nx, ny, nz))
        if ny > 0.3:
            d = S.smin(d, S.ell(q, nc + P(0, ny * 0.72, -0.05), (nx * 1.0, nx * 1.05, nx * 1.0)), 0.06)
        d = S.smin(d, S.ell(q, nc + P(nx * 0.80, -ny * 0.30, -nz * 0.25), (nx * 0.50, ny * 0.45, nz * 0.55)), 0.04)
        d = S.smax(d, -S.ell(q, nc + P(nx * 0.50, ny * 0.10 - (0.10 if ny > 0.3 else 0), -nz * 0.95), (nx * 0.27, ny * 0.30, nz * 0.40)), 0.02)
        return d * K
    hide("GNose", nose, at(-0.35, 0.30, -0.28), at(0.35, 1.25, 0.25), lambda v, n: (mix(skin(v, n), RED, 0.55 * S.ss(0.55, 0.85, ((v - HC) / K)[:, 1]) + 0 * v[:, 0]), 0 * v[:, 0]), 0.022 * R, bump=0.012, parent=hd, origin=at(0, 0.55, 0.08))

    # teeth: big worn slabs with a gap in the middle (the bell sits there), gums above them
    tw, th = c["tooth"]

    def teeth(nm, up, par, org):
        z0, sg = (-0.165, -1) if up else (-0.275, 1)
        rn = np.random.default_rng(3 if up else 8)
        T, a = [], (c["gap"] / 2 + tw * 0.5) / 0.44 if up else 0.0
        while a < 1.28:
            w = tw * (1.0 if a < 0.6 else 0.86) * (0.92 + 0.12 * rn.random())
            h = (th if up else th * 0.66) * (0.86 + 0.22 * rn.random()) * (1.0 if a < 0.9 else 0.8)
            for s in ((1, -1) if a > 0.01 else (1,)):
                T.append((a * s, w * 0.47, h, rn.uniform(-0.05, 0.05)))
            a += (w + 0.010) / 0.44

        def fld(p):
            q = (p - HC) / K
            d = np.full(p.shape[:-1], 9.0)
            for an, w, h, tl in T:
                x, y = arc(an, -0.035)
                u = q - P(x, y, z0 + sg * h * 0.42)
                ca, sa = math.cos(an), math.sin(an)
                lx, ly, lz = u[..., 0] * ca - u[..., 1] * sa, u[..., 0] * sa + u[..., 1] * ca, u[..., 2]
                lx = lx + tl * lz
                k = np.clip(0.5 + sg * lz / h, 0, 1)                                          # 0 at the root, 1 at the biting edge
                e = np.stack([np.abs(lx) - w * (0.80 + 0.20 * np.sin(k * 2.4)), np.abs(ly + 0.012 * k) - (0.050 - 0.028 * k), np.abs(lz) - h * 0.60], -1) + 0.020
                g = np.linalg.norm(np.maximum(e, 0), axis=-1) + np.minimum(e.max(-1), 0) - 0.020
                d = np.minimum(d, g)
            return d * K

        def col(v, n):
            z = sg * (((v - HC) / K)[:, 2] - z0)
            q = mix(np.tile(S.lin(c["teeth"]), (len(v), 1)), S.lin("#8a8278"), S.ss(0.06, 0.0, z) * 0.8)
            q = mix(q, S.lin("#f4eee2"), S.ss(th * 0.4, th * 0.9, z) * 0.6)
            return mix(q, S.lin("#8a8278"), S.ss(0.45, 0.75, S.noise3(v * [1, 1, 0.25], 7, 5)) * 0.35), 0 * v[:, 0]
        lo, hi = at(-0.52, 0.10, z0 - (0.32 if up else 0.08)), at(0.52, 0.76, z0 + (0.08 if up else 0.25))
        hide(nm, fld, lo, hi, col, 0.013 * R, bump=0.003, mat="tooth", parent=par, origin=org)

        def gum(p):
            q = (p - HC) / K
            s, f = q[..., 0], q[..., 1] - 0.26
            a = np.clip(np.arctan2(s, f), -1.4, 1.4)
            g = np.sqrt((s - np.sin(a) * 0.40) ** 2 + (f - np.cos(a) * 0.41) ** 2 + ((q[..., 2] - z0 + sg * 0.005 + 0.012 * np.cos(a * 0.44 / tw * 6.28)) * 1.1) ** 2)
            return (g - 0.062) * K
        hide(nm + "G", gum, at(-0.55, 0.10, z0 - 0.12), at(0.55, 0.80, z0 + 0.12), lambda v, n: (mix(np.tile(S.lin("#4a423c"), (len(v), 1)), S.lin("#2a2420"), S.ss(-0.2, 0.6, S.noise3(v, 4, 2)) * 0.6), 0 * v[:, 0]), 0.020 * R, bump=0.006, mat="beast_hide", parent=par, origin=org)
    teeth("GTeethU", True, hd, nk)
    teeth("GTeethL", False, jw, at(*PIV))
    v, f = S.polygonise(lambda p: S.smax(S.ell(p, at(0, 0.24, -0.36), (0.27 * K, 0.36 * K, 0.10 * K)), -(np.hypot(p[..., 0], p[..., 2] - at(0, 0, -0.245)[2]) - 0.035), 0.04), at(-0.4, -0.2, -0.6), at(0.4, 0.75, -0.15), 0.035)
    S.add_mesh("GTongue", v, f[:, ::-1], L.mat("beast_flesh", "#ffffff", 0.3), np.tile(S.lin("#4a3c36"), (len(v), 1)), parent=jw, origin=at(*PIV))
    for s in (1, -1):
        S.eyeball(f"GEye{'L' if s > 0 else 'R'}", at(EYE[0] * s, EYE[1], EYE[2]), ER * K, (0.10 * s, 1.0, 0.0), L.mat("eye_slit", "#ffffff", 0.05), parent=hd)

    # ---------- curls, beard, brows, laurel ----------
    HR0, HR1 = "#a39a8e", "#efe8dc"
    hm = L.mat("hair_giant", "#ffffff", 0.6)
    rn = np.random.default_rng(6)

    def curl(T, b, o, r, w, turns=1.35, up=None, seg=7):
        """a carved snail curl lying on the head: b = centre, o = outwards"""
        o = o / np.linalg.norm(o)
        a = np.cross(o, [0, 0, 1.0] if up is None else up)
        a /= np.linalg.norm(a) + 1e-9
        e = np.cross(a, o)
        t = np.linspace(0, 1, 14)
        g = t * turns * 2 * math.pi + rn.uniform(0, 6.28)
        rr = r * (1 - 0.78 * t)
        T.horn(b + a * (np.cos(g) * rr)[:, None] + e * (np.sin(g) * rr)[:, None] + o * (0.35 * w + 0.5 * w * t)[:, None], w, HR0, HR1, n=26, seg=seg, power=0.18)
    H = S.Tubes()
    rows = [(0.66, 7), (0.52, 13), (0.36, 17), (0.18, 19), (-0.02, 17), (-0.20, 15)]
    for j, (z, cnt) in enumerate(rows):
        q = math.sqrt(max(0.03, 1 - ((z - 0.18) / 0.60) ** 2))
        for i in range(cnt):
            a = 2 * math.pi * (i + 0.5 * (j % 2)) / cnt
            if math.cos(a) > (0.35 if z < 0.45 else 0.99) and z < 0.45:
                continue
            o = P(math.sin(a) * q, math.cos(a) * q, max(-0.2, (z - 0.18)) * 1.1)
            curl(H, at(math.sin(a) * 0.585 * q, math.cos(a) * 0.61 * q - 0.02, z), o, 0.20 * K * 0.52, 0.105)
    for i in range(11):                                                                    # the row over the forehead
        a = -1.0 + 0.2 * i
        curl(H, at(math.sin(a) * 0.55, math.cos(a) * 0.55 + 0.01, 0.53 - 0.05 * abs(a)), P(math.sin(a), math.cos(a), 0.5), 0.17, 0.10)
    H.build("GHair", hm, parent=hd, origin=nk)
    for s, n_ in ((1, "L"), (-1, "R")):
        B, o = S.Tubes(), at(0.25 * s, 0.60, 0.33)
        for i in range(9):
            u = i / 8 - 0.5
            b = P((0.25 + 0.36 * u) * s, 0.665 - 0.24 * u * u - 0.11 * max(0, u), 0.33 - 0.05 * (2 * u) ** 2)
            B.horn([at(*b), at(*(b + P((0.05 + 0.08 * u) * s, 0.06, 0.03))), at(*(b + P((0.15 + 0.12 * u) * s, 0.05, 0.01 - 0.02 * u)))], 0.115, HR0, HR1, n=12, seg=7, flat=0.7, power=0.4)
        B.build("GBrow" + n_, hm, parent=hd, origin=o)
        M, o = S.Tubes(), at(0.06 * s, 0.72, -0.09)                                          # moustache
        for i in range(8):
            u = i / 7
            b = P((0.03 + 0.16 * u) * s, 0.755 - 0.08 * u, -0.085 - 0.01 * u)
            M.horn([at(*b), at(*(b + P(0.13 * s, 0.03, -0.02))), at(*(b + P(0.26 * s, -0.06, -0.10))), at(*(b + P(0.30 * s, -0.12, -0.20 + 0.05 * u)))], 0.10, HR0, HR1, n=18, seg=8, flat=0.8, power=0.45)
        M.build("GMou" + n_, hm, parent=hd, origin=o)
    B = S.Tubes()                                                                          # a beard of long corkscrew locks, squared off like an old statue
    for j in range(3):
        for i in range(13 - j):
            a = (i - (12 - j) / 2) * 0.205
            x, y = math.sin(a) * (0.50 - 0.05 * j), 0.20 + math.cos(a) * (0.46 - 0.10 * j)
            top = -0.30 - 0.03 * j - 0.10 * math.cos(a) + (0.20 if abs(a) > 1.0 else 0)
            ln = (0.72 - 0.20 * abs(a)) * (1.12 - 0.12 * j)
            t = np.linspace(0, 1, 30)
            g = t * 6.28 * 2.6 + i
            pts = np.stack([x + 0.035 * np.cos(g) + 0.02 * a * t, y + 0.035 * np.sin(g) + 0.05 * np.sin(t * 3), top - ln * t], -1)
            B.horn(HC + pts * K, 0.115, HR0, HR1, n=44, seg=8, power=0.10)
    B.build("GBeard", hm, parent=jw, origin=at(0, 0.45, -0.42))
    G = S.Tubes()                                                                          # the laurel: stone leaves in pairs, open over the forehead
    for s in (1, -1):
        for i in range(13):
            a = s * (0.16 + 0.21 * i)
            z = 0.50 - 0.018 * i
            for k in (1, -1):
                b = P(math.sin(a) * 0.66, math.cos(a) * 0.68 - 0.02, z)
                d_ = P(-math.cos(a) * s * 0.17, math.sin(a) * s * 0.17, 0.11 * k) + P(math.sin(a), math.cos(a), 0) * 0.07
                G.horn([at(*b), at(*(b + d_ * 0.55)), at(*(b + d_ * 1.2))], 0.13, "#8f8a80", "#e6dfd0", n=12, seg=9, flat=0.30, power=0.55)
    G.build("GLaurel", hm, parent=hd, origin=nk)

    # ---------- arms with real fingers, legs ----------
    for s, n_ in ((1, "L"), (-1, "R")):
        sh, el, wr = P(1.32 * s, 0, 2.95), P(1.72 * s, -0.04, 1.62), P(1.82 * s, 0.08, 0.36)
        lo = lambda a, b, r: (np.minimum(a, b) - r, np.maximum(a, b) + r)

        def upper(p, a=sh, b=el):
            t = ((p - a) @ (b - a)) / ((b - a) @ (b - a))
            d = S.cap(p, a, b, 0.52, 0.42)
            d = S.smin(d, S.ell(p, a + (b - a) * 0.52 + P(0, 0.12, 0), (0.44, 0.46, 0.52)), 0.12)
            return S.smin(d, S.smax(d - 0.07 - 0.02 * np.sin(np.arctan2(p[..., 1], p[..., 0] - a[0]) * 12), np.abs(t - 0.62) * np.linalg.norm(b - a) - 0.11, 0.03), 0.01)
        arm = hide("GArm" + n_, upper, *lo(sh, el, 0.78), lambda v, n: (skin(v, n), 0 * v[:, 0]), 0.040 * R, bump=0.010, mat="beast_hide", parent=tor, origin=sh)

        def fore(p, a=el, b=wr):
            t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
            d = S.cap(p, a, b, 0.42, 0.36) - 0.07 * np.sin(np.clip(t * 1.5, 0, 1) * math.pi)
            wrap = S.smax(d - 0.05 - 0.02 * np.sin(t * 60), np.maximum(0.55 - t, t - 0.92), 0.03)      # leather strips round the wrist
            return S.smin(d, wrap, 0.01)

        def fc(v, n, a=el, b=wr):
            t = np.clip(((v - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
            return mix(skin(v, n), S.lin("#8a7c5a") * (0.75 + 0.35 * np.sin(t * 60))[:, None], S.ss(0.53, 0.56, t) * S.ss(0.95, 0.92, t)), 0 * t
        fo = hide("GFore" + n_, fore, *lo(el, wr, 0.70), fc, 0.036 * R, bump=0.016, parent=arm, origin=el)
        pc = wr + P(0, 0.02, -0.52)

        def palm(p, s=s, pc=pc, wr=wr):
            d = S.cap(p, wr + P(0, 0, 0.25), wr + P(0, 0, -0.2), 0.30, 0.30)
            d = S.smin(d, S.ell(p, pc, (0.50, 0.25, 0.47)), 0.14)
            for k in range(4):
                d = S.smin(d, S.ell(p, pc + P((k - 1.5) * 0.245, -0.03, -0.32 - 0.03 * (1.5 - abs(k - 1.5))), (0.165, 0.19, 0.18)), 0.07)
            d = S.smin(d, S.ell(p, pc + P(-0.33 * s, 0.10, 0.06), (0.22, 0.20, 0.30)), 0.10)
            for a, b in (((-0.32, 0.24, -0.10), (0.30, 0.25, -0.20)), ((-0.28, 0.25, 0.02), (0.32, 0.22, -0.02)), ((-0.12, 0.26, 0.22), (-0.20, 0.25, -0.12))):
                d = S.smax(d, -S.cap(p, pc + P(a[0] * s, a[1], a[2]), pc + P(b[0] * s, b[1], b[2]), 0.018), 0.03)
            return d
        fcol = lambda v, n: (mix(skin(v, n), PALE, S.ss(0.3, 0.8, n[:, 1]) * 0.55), 0 * v[:, 0])
        ha = hide("GHand" + n_, palm, pc - P(0.82, 0.55, 0.80), pc + P(0.82, 0.65, 1.1), fcol, 0.027 * R, bump=0.012, parent=fo, origin=wr)
        for k in range(5):
            if k < 4:
                a = pc + P((k - 1.5) * 0.255, 0.0, -0.43 - 0.03 * (1.5 - abs(k - 1.5)))
                ln = (0.44, 0.52, 0.49, 0.38)[k if s < 0 else 3 - k]
                b, r = a + P((k - 1.5) * 0.03, 0.02, -ln), 0.150
                e = b + P((k - 1.5) * 0.02, 0.05, -ln * 0.86)
            else:
                a = pc + P(-0.46 * s, 0.12, 0.02)
                b, r = a + P(-0.27 * s, 0.10, -0.28), 0.160
                e = b + P(-0.10 * s, 0.05, -0.32)
            A_ = hide(f"GF{n_}{k}A", lambda p, a=a, b=b, r=r: S.smin(S.cap(p, a, b, r, r * 0.92), S.ell(p, b, (r * 1.12,) * 3), 0.05), *lo(a, b, 0.24), fcol, 0.027 * R, bump=0.012, parent=ha, origin=a)

            def tip(p, b=b, e=e, r=r):
                d = S.smin(S.cap(p, b, e, r * 0.94, r * 0.86), S.ell(p, b, (r * 1.08,) * 3), 0.05)
                return S.smin(d, S.ell(p, e + P(0, -r * 0.62, 0.02), (r * 0.66, r * 0.32, r * 0.85)), 0.012)
            hide(f"GF{n_}{k}B", tip, *lo(b, e, 0.24), lambda v, n, e=e, r=r: (mix(fcol(v, n)[0], S.lin("#efe8dc"), S.ss(0.03, 0.0, np.linalg.norm((v - e - P(0, -r * 0.62, 0.02)) / [r * 0.66, r * 0.32, r * 0.85], axis=1) - 1.05)), 0 * v[:, 0]), 0.025 * R, bump=0.010, parent=A_, origin=b)
        hp, kn, an = P(0.66 * s, 0.0, 0.42), P(0.76 * s, 0.10, -1.02), P(0.76 * s, -0.02, -2.25)

        def leg(a, b, ra, rb, cut):
            def fn(p):
                t = ((p - a) @ (b - a)) / ((b - a) @ (b - a))
                d = S.cap(p, a, b, ra, rb) - 0.03 * np.sin(t * 22 + 3 * p[..., 0])
                an_ = np.arctan2(p[..., 0] - b[0], p[..., 1] - b[1])
                return S.smax(d, (t - cut - 0.05 * np.abs(np.sin(an_ * 4))) * np.linalg.norm(b - a), 0.03) if cut < 1 else d
            return fn
        lc = lambda v, n: (cloth(v, LG, LGD, LG * 1.3), 0 * v[:, 0])
        thg = hide("GThigh" + n_, leg(hp, kn, 0.70, 0.60, 2), *lo(hp, kn, 0.86), lc, 0.042 * R, bump=0.02, mat="beast_cloth", parent=tor, origin=hp)

        def shin(p, a=kn, b=an):                                                                    # bare: a kneecap, a calf, a shin bone; the laces of the sandal cross over it
            t = ((p - a) @ (b - a)) / ((b - a) @ (b - a))
            d = S.smin(S.cap(p, a, b, 0.50, 0.33), S.ell(p, a + (b - a) * 0.36 + P(0, -0.16, 0), (0.44, 0.42, 0.52)), 0.14)
            d = S.smin(d, S.ell(p, a + P(0, 0.30, -0.04), (0.30, 0.24, 0.30)), 0.10)
            an_ = np.arctan2(p[..., 0] - b[0], p[..., 1] - b[1])
            lace = S.smax(d - 0.045, np.minimum(np.abs(np.sin(t * 9.0 + an_ * 0.5)), np.abs(np.sin(t * 9.0 - an_ * 0.5))) * 0.24 - 0.035 + 2.0 * np.maximum(0, 0.42 - t), 0.02)
            return S.smin(d, lace, 0.01)
        sn = hide("GShin" + n_, shin, *lo(kn, an, 0.74), lambda v, n: (skin(v, n), 0 * v[:, 0]), 0.036 * R, bump=0.012, mat="beast_hide", parent=thg, origin=kn)

        def foot(p, an=an, s=s):
            d = S.cap(p, an + P(0, 0, 0.3), an + P(0, 0, -0.1), 0.34, 0.36)
            d = S.smin(d, S.cap(p, an + P(0, -0.12, -0.24), an + P(0.05 * s, 0.70, -0.30), 0.34, 0.38), 0.12)
            for k in range(5):
                x = (k - 2) * 0.185 * s
                r = 0.150 - 0.014 * k + 0.045 * (k == 0)
                c0 = an + P(x + 0.05 * s, 1.12 - 0.07 * k, -0.40)
                d = S.smin(d, S.ell(p, c0, (r, 0.24, r * 1.02)), 0.03)
                d = S.smin(d, S.ell(p, c0 + P(0, 0.15, r * 0.62), (r * 0.62, 0.10, 0.05)), 0.01)
            d = S.smax(d, an[2] - 0.55 - p[..., 2], 0.05)
            for y, h in ((0.02, 0.10), (0.42, 0.05), (0.78, 0.0)):                                 # sandal straps
                d = S.smin(d, S.smax(d - 0.045, np.abs(p[..., 1] - an[1] - y + 0.25 * (p[..., 2] - an[2])) - 0.075, 0.02), 0.01)
            sole = S.smax(S.ell(p, an + P(0.03 * s, 0.42, -0.60), (0.56, 1.06, 0.40)), np.abs(p[..., 2] - an[2] + 0.60) - 0.085, 0.03)
            return S.smin(d, sole, 0.01)

        def fcl(v, n, an=an, s=s):
            q = skin(v, n)
            q = mix(q, PALE * 1.0, S.ss(-0.3, -0.8, n[:, 2]) * 0.7)
            for k in range(5):
                r = 0.150 - 0.014 * k + 0.045 * (k == 0)
                c0 = an + P((k - 2) * 0.185 * s + 0.05 * s, 1.27 - 0.07 * k, -0.40 + r * 0.62)
                q = mix(q, S.lin("#f4eee2"), S.ss(0.05, 0.0, np.linalg.norm((v - c0) / [r * 0.62, 0.10, 0.05], axis=1) - 1.1))
            return mix(q, S.lin("#8a7c5a"), S.ss(-0.48, -0.52, v[:, 2] - an[2])), 0 * v[:, 0]
        hide("GFoot" + n_, foot, an - P(0.80, 0.80, 0.80), an + P(0.75, 1.6, 0.6), fcl, 0.032 * R, bump=0.012, parent=sn, origin=an)

    # ---------- the cloak of stone, and the ivy that grows on it ----------
    nu, nv = 120, 80

    def ck(u, v):
        a = (u - 0.5) * 3.9
        w = 1.30 + 0.62 * v
        fo = (0.05 + 0.17 * v) * np.sin(u * 46 + 2.0 * np.sin(v * 3 + u * 6)) + 0.05 * np.sin(u * 91 + v * 4)
        return np.stack([np.sin(a) * (w + fo), -0.12 - np.cos(a) * (0.80 + 0.45 * v + fo) + 0.0 * v, 3.62 - 0.22 * np.abs(np.sin(a)) - 5.4 * v + 0.10 * np.sin(u * 23) * v], -1)
    uu, vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    V0 = ck(uu, vv).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    F0 = np.stack([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1], -1).reshape(-1, 4)
    sh_ = (0.5 + 0.5 * np.sin(uu * 46 + 2.0 * np.sin(vv * 3 + uu * 6))).reshape(-1)
    cc = cloth(V0) * (0.45 + 0.6 * sh_)[:, None]
    S.add_mesh("GCloak", V0, F0, L.mat("beast_cloth", "#ffffff", 0.9), cc, parent=tor, origin=P(0, 0, 3.4))
    I = S.Tubes()
    gr = ("#3f6a2c", "#5c8a38", "#2f5426", "#7a9a44")
    for k in range(15):
        u, v = rn.uniform(0.05, 0.95), rn.uniform(0.0, 0.25)
        pts = []
        for n in range(26):
            b = ck(np.array(u), np.array(v))
            o = b - P(0, -0.1, b[2])
            o = o / (np.linalg.norm(o) + 1e-9)
            pts.append(b + o * 0.05)
            for q_ in range(2):
                an_ = rn.uniform(0, 6.28)
                t1 = np.cross(o, [0, 0, 1.0])
                d_ = (t1 * math.cos(an_) + P(0, 0, 1) * math.sin(an_)) * rn.uniform(0.13, 0.22)
                cl = gr[rn.integers(4)]
                I.horn([b + o * 0.05, b + o * 0.13 + d_ * 0.6, b + o * 0.06 + d_ * 1.35], 0.115, cl, cl, n=8, seg=7, flat=0.22, power=0.55)
            u = min(0.98, max(0.02, u + rn.uniform(-0.022, 0.022)))
            v += rn.uniform(0.012, 0.036)
            if v > 0.98:
                break
        if len(pts) > 3:
            I.horn(np.array(pts), 0.035, "#4a3a26", "#5a6a30", n=60, seg=6, power=0.1)
    for k in range(120):                                                                     # over the left shoulder
        a, z = rn.uniform(-1.6, 1.6), rn.uniform(-0.35, 0.55)
        o = P(0.45 + 0.5 * math.cos(a), math.sin(a), 0.8)
        o /= np.linalg.norm(o)
        b = P(1.12, 0, 2.98) + o * P(0.66, 0.66, 0.60)
        d_ = np.cross(o, rn.normal(size=3))
        d_ = d_ / np.linalg.norm(d_) * rn.uniform(0.12, 0.2)
        cl = gr[rn.integers(4)]
        I.horn([b, b + o * 0.09 + d_ * 0.6, b + d_ * 1.3], 0.11, cl, cl, n=8, seg=7, flat=0.22, power=0.55)
    I.build("GIvy", L.mat("beast_weed", "#ffffff", 0.8), parent=tor)
    L.export_glb(os.path.join(OUT, "ar_emperor.glb"))


if __name__ == "__main__":
    build(STONE)
