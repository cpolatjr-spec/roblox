"""General Grim after he jumped into the green stuff with his old sandwich in his hand ("We Got NUKED... Now We Have Powers"): a giant, moldy,
mutant zombie. Skin of mold and melted cheese, lettuce for hair, mushrooms on his shoulders, medals as big as wheels, and still the same mustache.
Creepy but funny: no wounds, no blood. (Skeleton, head and hands of build_wall_giant.py: same parts, same pivots.)

Run: .venv/bin/python blender/build_nuked_zombie.py   -> assets/nz_zombie.glb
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
EYE, ER = P(0.255, 0.50, 0.17), 0.145
PIV = P(0, -0.05, -0.16)                                                              # the hinge of the jaw


def arc(a, r=0.0):
    """the line of the teeth: 0 = front middle"""
    return math.sin(a) * (0.43 + r), 0.26 + math.cos(a) * (0.44 + r)


TITAN = dict(skin=("#7c9a44", "#3c5a30", "#b8c464", "#5a4468"), cloth=("#4a525c", "#23282e", "#7a848e"), patch=("#5a4a30", "#8a7a3c"), legs=("#3a4038", "#20241e"),
             hair=("#2c5a1c", "#a8d850"), nose=(0.105, 0.17, 0.125), nosez=0.0, ear=(0.08, 0.13, 0.17), beard=False, teeth="#e0d08a", res=0.92, tooth=(0.098, 0.175), gap=0.012, tusk=0)


def build(name, c):
    L.reset()
    BASE, DEEP, PALE, RED = [S.lin(x) for x in c["skin"]]
    CL, CLD, CLL = [S.lin(x) for x in c["cloth"]]
    LG, LGD = [S.lin(x) for x in c["legs"]]
    INS, R = S.lin("#7a1c28"), c["res"]

    def skin(v, n):
        q = mix(np.tile(BASE, (len(v), 1)), DEEP, S.ss(-0.1, 0.7, S.noise3(v, 1.4, 3)) * 0.50)
        q = mix(q, PALE, S.ss(0.3, 0.75, S.noise3(v, 2.1, 8)) * 0.40)
        q = mix(q, S.lin("#e8a828"), S.ss(0.34, 0.44, S.noise3(v, 1.15, 41)) * 0.95)          # melted cheese
        m = S.noise3(v, 2.6, 23)
        q = mix(q, S.lin("#d8e0d0"), S.ss(0.38, 0.46, m))                                     # mold: a pale ring, a blue-green heart
        return mix(q, S.lin("#2c6a66"), S.ss(0.47, 0.56, m) * 0.95)

    def cloth(v, base=CL, dark=CLD, light=CLL):
        """coarse woven wool"""
        w = 0.5 + 0.5 * np.sin(v[:, 2] * 62) * np.sin((v[:, 0] + v[:, 1]) * 62)
        q = mix(np.tile(base, (len(v), 1)), light, w * 0.35)
        return mix(q, dark, S.ss(-0.1, 0.8, S.noise3(v, 1.2, 12)) * 0.75)

    # ---------- body ----------
    def torso(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0.02, 2.35), (1.35, 0.92, 1.05))
        d = S.smin(d, S.ell(q, (0, 0.20, 1.30), (1.30, 1.12, 1.05)), 0.35)
        d = S.smin(d, S.ell(q, (1.05, 0, 2.95), (0.58, 0.55, 0.48)), 0.25)
        d = S.smin(d, S.cap(q, (0, -0.02, 3.0), (0, 0.05, 3.9), 0.55, 0.50), 0.18)
        an = np.arctan2(s, f)
        hem = S.smax(S.ell(q, (0, 0.10, 0.55), (1.42, 1.22, 0.85)), S.smax(0.16 + 0.10 * np.abs(np.sin(an * 5)) - z, z - 0.98, 0.05), 0.05)
        d = S.smin(d, hem, 0.12)
        front = f > 0                                                                     # the coat: an overlapping front edge, two pocket flaps, heavy folds
        edge = np.where(front, np.abs(p[..., 0] - 0.16 - 0.03 * np.sin(z * 3)) - 0.05, 9.0)
        d = S.smin(d, S.smax(d - 0.06, edge, 0.03), 0.03)
        flap = np.where(front, np.maximum(np.abs(s - 0.78) - 0.27, np.abs(z - 1.62 + 0.05 * s) - 0.13), 9.0)
        d = S.smin(d, S.smax(d - 0.075, flap, 0.03), 0.03)
        d = d + 0.035 * np.sin(z * 7 + 3 * np.sin(an * 2)) * S.ss(0.3, 1.2, np.abs(an)) * S.ss(3.2, 2.4, z)
        rope = np.abs(z - 1.06 - 0.05 * np.cos(an)) - 0.12
        d = S.smin(d, S.smax(d - 0.13 - 0.035 * np.sin(an * 34 + z * 26), rope, 0.05), 0.02)
        return d

    def ct(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        q = cloth(v)
        an = np.arctan2(s, f)
        r = np.abs(z - 1.06 - 0.05 * np.cos(an))
        q = mix(q, S.lin("#7a4a2c") * (0.7 + 0.3 * np.sin(an * 34 + z * 26))[:, None], S.ss(0.15, 0.12, r))
        for x, zz, w, col in ((-0.60, 1.80, 0.27, c["patch"][0]), (0.72, 2.45, 0.24, c["patch"][1]), (0.50, 0.55, 0.20, c["patch"][0])):
            e = np.maximum(np.abs(v[:, 0] - x), np.abs(z - zz)) - w
            q = mix(q, S.lin(col), S.ss(0.02, 0.0, e) * (f > 0.2))
            q = mix(q, S.lin("#fff0d0"), S.ss(0.020, 0.008, np.abs(e + 0.045)) * (f > 0.2) * (np.sin((v[:, 0] + z) * 46) > 0))
        if False:
            pass
        return mix(q, skin(v, n), S.ss(3.28, 3.42, z + 0.25 * s * (f > 0))), 0 * s
    tor = hide("GTorso", torso, (-1.95, -1.35, -0.5), (1.95, 1.75, 4.3), ct, 0.038 * R, bump=0.022, mat="beast_cloth")

    # ---------- head ----------
    def lip(p, z0, r, dz=0.0):
        """a rounded lip along the arc"""
        s, f = np.abs(p[..., 0]), p[..., 1] - 0.26
        a = np.clip(np.arctan2(s, f), 0, 1.45)
        g = np.sqrt((s - np.sin(a) * 0.47) ** 2 + (f - np.cos(a) * 0.49) ** 2 + (p[..., 2] - z0 - dz * a * a) ** 2)
        return g - r * (1 - 0.25 * (a / 1.45) ** 2)

    def full(q):
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, -0.02, 0.20), (0.62, 0.60, 0.52))
        d = S.smin(d, S.ell(q, (0, 0.10, -0.10), (0.64, 0.56, 0.42)), 0.12)
        d = S.smin(d, S.ell(q, (0.40, 0.42, -0.02), (0.20, 0.20, 0.17)), 0.10)                  # cheeks
        d = S.smin(d, S.cap(q, (0.05, 0.57, 0.36), (0.42, 0.44, 0.38), 0.085, 0.07), 0.07)       # brow ridge
        d = S.smin(d, S.cap(q, (0, 0.50, 0.32), (0, 0.66, 0.10), 0.07, 0.10), 0.08)              # bridge of the nose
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
        w = mix(w, RED, S.ss(0.24, 0.05, np.linalg.norm(q - [0.40, 0.52, -0.03], axis=1)) * 0.75)
        w = mix(w, RED, S.ss(0.03, -0.01, lip(q, -0.150, 0.062, -0.03)) * 0.6)
        r = np.linalg.norm(q - EYE, axis=1) - ER
        w = mix(w, S.lin("#7a2c1c"), S.ss(0.07, 0.012, r) * 0.7)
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
            q = mix(np.tile(S.lin(c["teeth"]), (len(v), 1)), S.lin("#b8803a"), S.ss(0.06, 0.0, z) * 0.8)
            q = mix(q, S.lin("#fffdf0"), S.ss(th * 0.4, th * 0.9, z) * 0.6)
            return mix(q, S.lin("#a87a3a"), S.ss(0.45, 0.75, S.noise3(v * [1, 1, 0.25], 7, 5)) * 0.35), 0 * v[:, 0]
        lo, hi = at(-0.52, 0.10, z0 - (0.32 if up else 0.08)), at(0.52, 0.76, z0 + (0.08 if up else 0.25))
        hide(nm, fld, lo, hi, col, 0.013 * R, bump=0.003, mat="tooth", parent=par, origin=org)

        def gum(p):
            q = (p - HC) / K
            s, f = q[..., 0], q[..., 1] - 0.26
            a = np.clip(np.arctan2(s, f), -1.4, 1.4)
            g = np.sqrt((s - np.sin(a) * 0.40) ** 2 + (f - np.cos(a) * 0.41) ** 2 + ((q[..., 2] - z0 + sg * 0.005 + 0.012 * np.cos(a * 0.44 / tw * 6.28)) * 1.1) ** 2)
            return (g - 0.062) * K
        hide(nm + "G", gum, at(-0.55, 0.10, z0 - 0.12), at(0.55, 0.80, z0 + 0.12), lambda v, n: (mix(np.tile(S.lin("#d8606a"), (len(v), 1)), S.lin("#a83848"), S.ss(-0.2, 0.6, S.noise3(v, 4, 2)) * 0.6), 0 * v[:, 0]), 0.020 * R, bump=0.006, mat="beast_flesh", parent=par, origin=org)
    teeth("GTeethU", True, hd, nk)
    teeth("GTeethL", False, jw, at(*PIV))
    v, f = S.polygonise(lambda p: S.smax(S.ell(p, at(0, 0.24, -0.36), (0.27 * K, 0.36 * K, 0.10 * K)), -(np.hypot(p[..., 0], p[..., 2] - at(0, 0, -0.245)[2]) - 0.035), 0.04), at(-0.4, -0.2, -0.6), at(0.4, 0.75, -0.15), 0.035)
    S.add_mesh("GTongue", v, f[:, ::-1], L.mat("beast_flesh", "#ffffff", 0.3), np.tile(S.lin("#d8606e"), (len(v), 1)), parent=jw, origin=at(*PIV))
    if c["tusk"]:
        T = S.Tubes()
        x, y = arc(0.72, 0.0)
        T.pair([at(x, y, -0.27), at(x * 1.06, y + 0.05, -0.18), at(x * 1.10, y + 0.06, -0.27 + c["tusk"] + 0.10)], 0.10, "#d8c080", "#fffdf0", n=26, seg=14)
        T.build("GTusk", L.mat("tooth", "#ffffff", 0.3), parent=jw, origin=at(*PIV))
    for s in (1, -1):
        S.eyeball(f"GEye{'L' if s > 0 else 'R'}", at(EYE[0] * s, EYE[1], EYE[2]), ER * K, (0.10 * s, 1.0, 0.0), L.mat("eye_slit", "#ffffff", 0.05), parent=hd)

    # ---------- hair, brows, moustache, beard ----------
    HR0, HR1 = c["hair"]
    hm = L.mat("hair_giant", "#ffffff", 0.45)
    rn = np.random.default_rng(6)
    H = S.Tubes()
    for i in range(120):                                                                  # lank strands, parted in the middle, down to the shoulders
        a = rn.uniform(-2.55, 2.55) + math.pi if i > 60 else rn.choice([1, -1]) * rn.uniform(0.55, 1.2)
        z = rn.uniform(0.18, 0.60)
        q = math.sqrt(max(0.05, 1 - ((z - 0.1) / 0.64) ** 2))
        b = P(math.sin(a) * 0.61 * q, math.cos(a) * 0.59 * q - 0.02, z)
        o = P(math.sin(a), math.cos(a), 0)
        ln = rn.uniform(0.75, 1.45) if i > 60 else rn.uniform(0.6, 1.0)
        top = P(0.05 * np.sign(b[0]), -0.05 + 0.12 * math.cos(a), 0.735)
        w = 0.70 if i > 60 else 0.66
        H.horn([at(*top), at(*(b + o * 0.05 + P(0, 0, 0.05))), at(*(P(math.sin(a) * w, math.cos(a) * w * 0.95, z - 0.30))), at(*(P(math.sin(a) * (w + 0.05), math.cos(a) * w, z - 0.30 - ln * 0.6) + P(rn.uniform(-0.05, 0.05), 0, 0))), at(*(P(math.sin(a) * (w + 0.12), math.cos(a) * (w + 0.02), z - 0.30 - ln) + P(rn.uniform(-0.08, 0.08), 0, 0)))],
               0.20, HR0, HR1, n=20, seg=8, flat=0.22, power=0.40)
    if c["beard"]:
        for s in (1, -1):                                                                     # whiskers in front of the ears hide the corners of the mouth
            for i in range(26):
                u = i / 25
                b = P((0.60 - 0.05 * u) * s, 0.02 + 0.36 * u, 0.12 - 0.20 * u + rn.uniform(-0.05, 0.05))
                H.horn([at(*b), at(*(b + P(0.10 * s, 0.05, -0.18))), at(*(b + P(0.05 * s, 0.06, -0.62))), at(*(b + P(0.02 * s, 0.10 + 0.05 * u, -0.95 - 0.2 * rn.random())))], 0.16, HR0, HR1, n=18, seg=7, flat=0.6, power=0.55)
    for i in range(34):                                                                   # big curly lettuce leaves with a pale rib
        a = (i / 34) * 6.283 + rn.uniform(-0.1, 0.1)
        if math.cos(a) > 0.72:
            continue
        z = rn.uniform(0.30, 0.62)
        o = P(math.sin(a), math.cos(a), 0)
        b = P(math.sin(a) * 0.50, math.cos(a) * 0.48 - 0.03, z + 0.06)
        ln = rn.uniform(0.35, 0.8)
        t = P(math.cos(a), -math.sin(a), 0)
        for w in (-0.13, 0, 0.13):
            pts = [b + t * w * 0.3, b + o * 0.20 + t * w + P(0, 0, 0.06), b + o * 0.34 + t * w * 1.5 + P(0, 0, -ln * 0.5 + 0.03 * math.sin(i + w * 20)), b + o * (0.46 if w else 0.38) + t * w * 1.7 + P(0, 0, -ln)]
            H.horn([at(*q) for q in pts], 0.30 if w else 0.15, "#3f7a1e" if w else "#c8e088", "#b8e84a" if w else "#e8f4b8", n=18, seg=10, flat=0.16 if w else 0.5, power=0.35)
    H.build("GHair", hm, parent=hd, origin=nk)
    for s, n_ in ((1, "L"), (-1, "R")):
        B, o = S.Tubes(), at(0.25 * s, 0.60, 0.385)
        for i in range(15):
            u = i / 14 - 0.5
            b = P((0.25 + 0.34 * u) * s, 0.60 - 0.22 * u * u - 0.09 * max(0, u), 0.385 - 0.05 * (2 * u) ** 2)
            B.horn([at(*b), at(*(b + P((0.05 + 0.08 * u) * s, 0.08, 0.03))), at(*(b + P((0.13 + 0.12 * u) * s, 0.10, -0.01 - 0.04 * u)))], 0.10, HR0, HR1, n=12, seg=7, flat=0.7, power=0.55)
        B.build("GBrow" + n_, hm, parent=hd, origin=o)
        if True:
            M, o = S.Tubes(), at(0.06 * s, 0.76, -0.09)
            for i in range(20):
                u = i / 19
                b = P((0.03 + 0.20 * u) * s, 0.78 - 0.10 * u, -0.075 - 0.02 * u + 0.03 * math.sin(i * 2.4))
                t = rn.uniform(0.85, 1.1)
                M.horn([at(*b), at(*(b + P(0.18 * s, 0.06, 0.005) * t)), at(*(b + P(0.40 * s, -0.04, -0.09) * t)), at(*(b + P(0.55 * s, -0.12, -0.05) * t)), at(*(b + P(0.62 * s, -0.14, 0.05) * t))], 0.125, "#1c1a18", "#4a443c", n=22, seg=8, flat=0.75, power=0.5)
            M.build("GMou" + n_, L.mat("hair_mou", "#ffffff", 0.5), parent=hd, origin=o)
    if c["beard"]:
        def beard(p):
            q = (p - HC) / K
            s, f, z = q[..., 0], q[..., 1], q[..., 2]
            k = np.clip((-0.42 - z) / 1.55, 0, 1)                                            # 0 at the chin, 1 at the tip
            w, dp = 0.50 * (1 - k ** 2.2) ** 0.7 + 0.03, 0.26 * (1 - k ** 2) ** 0.6 + 0.03
            wv = 0.05 * np.sin(k * 8 + s * 3)
            fc = 0.52 + 0.16 * np.sin(k * 2.6)
            d = (np.sqrt(((s + wv) / w) ** 2 + ((f - fc) / dp) ** 2 + 1e-9) - 1) * np.minimum(w, dp)
            d = S.smax(d, np.maximum(z + 0.40 + 0.05 * np.cos(s * 6), -2.00 - z), 0.08)
            g = (s + wv) / np.maximum(w, 0.05)
            d = d + 0.020 * np.cos(g * 26 + 2.5 * np.sin(k * 9 + g * 2)) + 0.010 * np.cos(g * 61 + 3 * np.sin(k * 12))
            return S.smax(d, -S.ell(q, (0, 0.36, -0.36), (0.40, 0.42, 0.16)), 0.03) * K * 0.55

        def bc(v, n):
            q = (v - HC) / K
            k = np.clip((-0.42 - q[:, 2]) / 1.55, 0, 1)
            w = 0.50 * (1 - k ** 2.2) ** 0.7 + 0.03
            g = (q[:, 0] + 0.05 * np.sin(k * 8 + q[:, 0] * 3)) / w
            r = np.cos(g * 26 + 2.5 * np.sin(k * 9 + g * 2)) * 0.6 + np.cos(g * 61 + 3 * np.sin(k * 12)) * 0.4
            o = mix(np.tile(S.lin(HR0), (len(v), 1)), S.lin(HR1), np.clip(0.50 - 0.45 * r, 0, 1))
            return mix(o, S.lin("#f8b45a"), k ** 3 * 0.6), 0 * k
        pb = at(0, 0.45, -0.42)
        bd = hide("GBeard", beard, at(-0.68, 0.0, -2.12), at(0.68, 1.05, -0.28), bc, 0.034, bump=0.010, mat="hair_giant", parent=jw, origin=pb)
        T = S.Tubes()
        for i in range(46):                                                                   # loose locks along the edge
            s = 1 if i % 2 else -1
            k = rn.uniform(0.02, 0.92)
            w = 0.50 * (1 - k ** 2.2) ** 0.7
            b = P(s * w * rn.uniform(0.75, 0.98), 0.52 + 0.16 * math.sin(k * 2.6) + rn.uniform(-0.05, 0.12), -0.42 - 1.55 * k)
            T.horn([at(*b), at(*(b + P(0.10 * s, 0.05, -0.14))), at(*(b + P(0.07 * s, 0.07, -0.34))), at(*(b + P(0.14 * s, 0.10, -0.46)))], 0.12, HR0, HR1, n=16, seg=7, flat=0.6, power=0.55)
        for i in range(34):                                                                   # autumn leaves caught in the beard
            k, g = rn.uniform(0.05, 0.85), rn.uniform(-0.8, 0.8)
            w, dp = 0.50 * (1 - k ** 2.2) ** 0.7, 0.26 * (1 - k ** 2) ** 0.6
            b = P(g * w, 0.52 + 0.16 * math.sin(k * 2.6) + dp * math.sqrt(1 - g * g) + 0.03, -0.42 - 1.55 * k)
            col = ("#ffd23c", "#f05a28", "#c83228", "#f8a030")[i % 4]
            a = rn.uniform(0, 6.28)
            dr = P(math.cos(a) * 0.07, 0.015, math.sin(a) * 0.07)
            T.horn([at(*(b - dr)), at(*b), at(*(b + dr))], 0.085, col, col, n=8, seg=8, flat=0.18, power=0.5)
        T.build("GLocks", hm, parent=bd, origin=pb)

    # ---------- arms with real fingers, legs ----------
    for s, n_ in ((1, "L"), (-1, "R")):
        sh, el, wr = P(1.32 * s, 0, 2.95), P(1.72 * s, -0.04, 1.62), P(1.82 * s, 0.08, 0.36)
        lo = lambda a, b, r: (np.minimum(a, b) - r, np.maximum(a, b) + r)

        def sleeve(p, a=sh, b=el):
            t = ((p - a) @ (b - a)) / ((b - a) @ (b - a))
            d = S.cap(p, a, b, 0.56, 0.50) - 0.030 * np.sin(t * 24 + 2 * np.sin(np.arctan2(p[..., 1], p[..., 0] - a[0]))) * S.ss(0.1, 0.5, t)
            cu = S.smax(S.cap(p, a, b, 0.60, 0.60), np.maximum(0.72 - t, t - 0.95) * np.linalg.norm(b - a), 0.04)
            return S.smin(S.smax(d, (t - 0.9) * np.linalg.norm(b - a), 0.03), cu, 0.03)
        arm = hide("GArm" + n_, sleeve, *lo(sh, el, 0.78), lambda v, n: (cloth(v), 0 * v[:, 0]), 0.040 * R, bump=0.02, mat="beast_cloth", parent=tor, origin=sh)

        def fore(p, a=el, b=wr):
            t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
            d = S.cap(p, a, b, 0.42, 0.36) - 0.07 * np.sin(np.clip(t * 1.5, 0, 1) * math.pi)
            wrap = S.smax(d - 0.05 - 0.02 * np.sin(t * 60), np.maximum(0.55 - t, t - 0.92), 0.03)      # leather strips round the wrist
            return S.smin(d, wrap, 0.01)

        def fc(v, n, a=el, b=wr):
            t = np.clip(((v - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
            return mix(skin(v, n), S.lin("#6a3e22") * (0.75 + 0.35 * np.sin(t * 60))[:, None], S.ss(0.53, 0.56, t) * S.ss(0.95, 0.92, t)), 0 * t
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
            hide(f"GF{n_}{k}B", tip, *lo(b, e, 0.24), lambda v, n, e=e, r=r: (mix(fcol(v, n)[0], S.lin("#c8a468"), S.ss(0.03, 0.0, np.linalg.norm((v - e - P(0, -r * 0.62, 0.02)) / [r * 0.66, r * 0.32, r * 0.85], axis=1) - 1.05)), 0 * v[:, 0]), 0.025 * R, bump=0.010, parent=A_, origin=b)
        hp, kn, an = P(0.66 * s, 0.0, 0.42), P(0.76 * s, 0.10, -1.02), P(0.76 * s, -0.02, -2.25)

        def leg(a, b, ra, rb, cut):
            def fn(p):
                t = ((p - a) @ (b - a)) / ((b - a) @ (b - a))
                d = S.cap(p, a, b, ra, rb) - 0.03 * np.sin(t * 22 + 3 * p[..., 0])
                an_ = np.arctan2(p[..., 0] - b[0], p[..., 1] - b[1])
                return S.smax(d, (t - cut - 0.05 * np.abs(np.sin(an_ * 4))) * np.linalg.norm(b - a), 0.03) if cut < 1 else d
            return fn
        lc = lambda v, n: (cloth(v, LG, LGD, LG * 1.3), 0 * v[:, 0])
        thg = hide("GThigh" + n_, leg(hp, kn, 0.68, 0.56, 2), *lo(hp, kn, 0.84), lc, 0.042 * R, bump=0.02, mat="beast_cloth", parent=tor, origin=hp)
        sn = hide("GShin" + n_, lambda p, f1=leg(kn, an, 0.56, 0.54, 0.62), a=kn, b=an: S.smin(f1(p), S.cap(p, a, b, 0.40, 0.36), 0.01), *lo(kn, an, 0.72),
                  lambda v, n, a=kn, b=an: (mix(lc(v, n)[0], skin(v, n), S.ss(0.455, 0.44, np.hypot(v[:, 0] - a[0], v[:, 1] - 0.04)) * S.ss(0.5, 0.66, ((v - a) @ (b - a)) / ((b - a) @ (b - a)))), 0 * v[:, 0]), 0.042 * R, bump=0.02, mat="beast_cloth", parent=thg, origin=kn)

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
            return S.smax(d, -S.ell(p, an + P(-0.14 * s, 0.28, -0.62), (0.28, 0.36, 0.14)), 0.06)          # arch of the sole

        def fcl(v, n, an=an, s=s):
            q = skin(v, n)
            q = mix(q, PALE * 0.9, S.ss(-0.3, -0.8, n[:, 2]) * 0.7)
            for k in range(5):
                r = 0.150 - 0.014 * k + 0.045 * (k == 0)
                c0 = an + P((k - 2) * 0.185 * s + 0.05 * s, 1.27 - 0.07 * k, -0.40 + r * 0.62)
                q = mix(q, S.lin("#d8b478"), S.ss(0.05, 0.0, np.linalg.norm((v - c0) / [r * 0.62, 0.10, 0.05], axis=1) - 1.1))
            return mix(q, S.lin("#6a4a30"), S.ss(0.1, 0.7, S.noise3(v, 3, 31)) * S.ss(-0.3, -0.8, n[:, 2]) * 0.6), 0 * v[:, 0]
        hide("GFoot" + n_, foot, an - P(0.75, 0.6, 0.75), an + P(0.75, 1.6, 0.6), fcl, 0.032 * R, bump=0.012, parent=sn, origin=an)

    if c["beard"]:                                                                            # a fur collar, and little pines that grow on the shoulders
        T, G = S.Tubes(), S.Tubes()
        for i in range(170):
            a = rn.uniform(0, 6.283)
            b = P(math.sin(a) * rn.uniform(0.72, 1.18), math.cos(a) * rn.uniform(0.55, 0.80), 3.42 - 0.18 * abs(math.sin(a)))
            o = P(math.sin(a), math.cos(a), 0)
            T.horn([b - o * 0.1, b + o * 0.22 + P(0, 0, 0.10), b + o * 0.42 + P(0, 0, -0.16)], 0.13, "#5a4030", "#e8c898", n=10, seg=6, flat=0.6, power=0.5)
        for x, y, z, h in ((1.12, 0.10, 3.36, 0.62), (1.42, -0.18, 3.22, 0.46), (-1.20, -0.05, 3.34, 0.55), (-1.45, 0.16, 3.18, 0.38), (1.30, 0.32, 3.18, 0.32)):
            G.horn([P(x, y, z - 0.1), P(x, y, z + h * 0.4)], 0.04, "#5a3a24", "#5a3a24", n=6, seg=6)
            for j in range(3):
                G.horn([P(x, y, z + h * (0.18 + 0.24 * j)), P(x, y, z + h * (0.42 + 0.27 * j)), P(x, y, z + h * (0.62 + 0.27 * j))], h * (0.34 - 0.08 * j), "#1c4a34", "#5a9a52", n=10, seg=9, power=0.9)
        T.build("GFur", L.mat("hair_giant", "#ffffff", 0.7), parent=tor)
        G.build("GPines", L.mat("beast_weed", "#ffffff", 0.7), parent=tor)
        # ---------- buttons and a torn collar ----------
    B = S.Tubes()
    for i in range(5):
        z = 1.42 + 0.44 * i
        g = np.linspace(0, 2 * math.pi, 26)
        y = 1.02 + 0.26 * math.sqrt(max(0, 1 - ((z - 1.45) / 1.5) ** 2)) - 0.10 * max(0, z - 2.4)
        for r, h, w in ((0.155, 0.0, 0.050), (0.105, 0.012, 0.060), (0.05, 0.012, 0.055)):
            B.horn(np.stack([0.02 + np.cos(g) * r, np.full(26, y + h), z + np.sin(g) * r], -1), w, "#d8a23c", "#a8702a", n=30, seg=8, power=0.0)
    B.build("GButtons", L.mat("beast_brass", "#ffffff", 0.3), parent=tor)
    T = S.Tubes()
    for i in range(44):
        a = i / 44 * 6.283
        b = P(math.sin(a) * 0.80, math.cos(a) * 0.66 + 0.05, 3.42)
        o = P(math.sin(a), math.cos(a), 0)
        T.horn([b - P(0, 0, 0.2), b + o * 0.10 + P(0, 0, 0.16), b + o * (0.20 + 0.06 * (i % 3)) + P(0, 0, 0.30 + 0.05 * (i % 2))], 0.16, c["cloth"][1], c["cloth"][2], n=10, seg=7, flat=0.35, power=0.35)
    T.build("GCollar", L.mat("beast_cloth", "#ffffff", 0.9), parent=tor)

    # ---------- mushrooms, dripping cheese, medals, a slice of bread on one shoulder ----------
    rn = np.random.default_rng(21)
    SH = [(1.10, 0.05, 3.28, 0.50), (1.45, -0.15, 3.10, 0.34), (1.32, 0.34, 3.10, 0.26), (-1.15, 0.0, 3.28, 0.42), (-1.46, 0.18, 3.08, 0.28), (-0.95, -0.42, 3.36, 0.30), (0.82, -0.40, 3.36, 0.24)]
    for j, (x, y, z, h) in enumerate(SH):
        lean = P(0.25 * np.sign(x) * h, 0.1 * h, 0)
        top = P(x, y, z + h * 1.5) + lean

        def mush(p, x=x, y=y, z=z, h=h, top=top):
            st = S.cap(p, P(x, y, z - 0.2), top, h * 0.26, h * 0.18)
            cp = S.smax(S.ell(p, top, (h * 0.85, h * 0.85, h * 0.62)), top[2] - 0.02 - p[..., 2], 0.05)
            return S.smin(st, cp, 0.04)

        def mc(v, n, top=top, h=h, j=j):
            cap_ = S.ss(-0.06, 0.02, v[:, 2] - top[2])
            q = mix(np.tile(S.lin("#d8ccb0"), (len(v), 1)), S.lin(("#b8452c", "#8a5a9a", "#c8742c")[j % 3]), cap_)
            return mix(q, S.lin("#f4ecd8"), S.ss(0.36, 0.44, S.noise3(v, 4.5 / max(h, 0.25) * 0.5, 7 + j)) * cap_), 0 * v[:, 0]
        hide(f"GMush{j}", mush, np.minimum(P(x, y, z - 0.3), top) - h, np.maximum(P(x, y, z), top) + h, mc, 0.024, bump=0.008, parent=tor)
    # melted cheese: one thick slab over the shoulders that runs down in round drips, and some from the chin
    DR = []
    for i in range(17):
        a = (i / 16 - 0.5) * 3.9 + rn.uniform(-0.06, 0.06)
        DR.append((a, rn.uniform(0.15, 0.55) + (0.55 if i % 4 == 1 else 0.0), rn.uniform(0.085, 0.14)))

    def cheese(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 0.06, 3.10), (1.22, 0.92, 0.52))
        d = S.smin(d, S.ell(q, (1.05, 0.02, 3.02), (0.62, 0.62, 0.46)), 0.15)
        d = S.smax(d, 2.98 - p[..., 2] + 0.05 * np.sin(p[..., 0] * 7), 0.12)
        d = S.smax(d, -(S.ell(p, (0, 0.08, 3.5), (0.66, 0.58, 0.9))), 0.06)
        for a, ln, r in DR:
            sx, cy = math.sin(a) * 1.30, math.cos(a) * 0.98 + 0.06
            top, end = P(sx * 0.96, cy * 0.96, 3.08), P(sx * 1.04, cy * 1.10 + 0.05, 2.95 - ln)
            d = S.smin(d, S.cap(p, top, end, r * 0.95, r * 0.80), 0.12)
            d = S.smin(d, S.ell(p, end, (r * 1.18, r * 1.18, r * 1.35)), 0.05)
        return d

    def chc(v, n):
        q = mix(np.tile(S.lin("#f0a81c"), (len(v), 1)), S.lin("#ffcf4a"), S.ss(-0.2, 0.6, S.noise3(v, 1.6, 9)) * 0.7)
        return mix(q, S.lin("#5a8a5c"), S.ss(0.44, 0.52, S.noise3(v, 2.2, 33)) * 0.85), 0 * v[:, 0]
    hide("GCheese", cheese, (-2.0, -1.4, 1.4), (2.0, 1.9, 3.8), chc, 0.034, bump=0.006, mat="beast_cheese", parent=tor)

    def chin(p):
        q = (p - HC) / K
        d = S.ell(q, (0.06, 0.66, -0.50), (0.26, 0.10, 0.07))
        for x, ln, r in ((-0.14, 0.10, 0.040), (0.00, 0.24, 0.046), (0.13, 0.14, 0.038), (0.25, 0.30, 0.040)):
            d = S.smin(d, S.cap(q, (x, 0.69 - abs(x) * 0.25, -0.50), (x, 0.70 - abs(x) * 0.25, -0.50 - ln), r * 0.8, r * 0.7), 0.04)
            d = S.smin(d, S.ell(q, (x, 0.70 - abs(x) * 0.25, -0.50 - ln), (r, r, r * 1.3)), 0.02)
        return d * K
    hide("GCheeseJ", chin, at(-0.45, 0.35, -1.0), at(0.5, 0.95, -0.35), chc, 0.020, bump=0.004, mat="beast_cheese", parent=jw, origin=at(*PIV))
    G, RB = S.Tubes(), S.Tubes()
    for i, (x, z, rr) in enumerate(((0.52, 2.62, 0.17), (0.92, 2.55, 0.15), (0.55, 2.12, 0.15), (0.95, 2.06, 0.13))):
        y = 0.92 * math.sqrt(max(0.05, 1 - (x / 1.45) ** 2)) + 0.16
        an = np.linspace(0, 2 * math.pi, 26)
        for q, w in ((1.0, 0.055), (0.62, 0.070), (0.25, 0.075)):
            G.horn(np.stack([x + np.cos(an) * rr * q, np.full(26, y + 0.03 * (1 - q)), z - 0.18 + np.sin(an) * rr * q], -1), w, "#e0b040", "#a87828", n=30, seg=8, power=0.0)
        RB.horn([P(x, y - 0.02, z + 0.26), P(x, y, z + 0.1), P(x, y, z - 0.06)], 0.11, ("#8a2430", "#2c4a7a", "#8a2430", "#3a6a3a")[i], ("#c83a48", "#4a78b8", "#c83a48", "#5a9a5a")[i], n=8, seg=6, flat=0.25, power=0.0)
    G.build("GMedals", L.mat("beast_brass", "#ffffff", 0.3), parent=tor)
    RB.build("GRibbons", L.mat("beast_cloth", "#ffffff", 0.9), parent=tor)
    L.export_glb(os.path.join(OUT, "nz_zombie.glb"))


if __name__ == "__main__":
    build("zombie", TITAN)
