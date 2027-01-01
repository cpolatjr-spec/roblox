"""The demons of "Every Kid Gets a DEMON": what comes out of the blood portal under the church.

Run: .venv/bin/python blender/build_blood_demons.py [norman ember gale volt noctis chronos collector small]  -> assets/kd_<name>.glb
All are modelled about 3 to 5 units high (feet at z = 0) and scaled on the page. Moving parts are their own objects with the pivot at the joint:
Body > Head, ArmL/R > ForeL/R, LegL/R. Sculpt space: x = side, f = forward, z = up. Colour alpha = ember (cracks that glow).
Materials: beast_* skin and cloth, horn_*, tooth, glow_* (light, colour = the material's colour).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402
from build_demon_beasts import A, U, cap, claws, ell, flat, mix, part, smax, smin, ss  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
PI = math.pi
lin = S.lin


def mats():
    L.reset()
    return L.mat("beast_hide", "#ffffff", 0.5), L.mat("horn_dark", "#ffffff", 0.35), L.mat("tooth", "#ffffff", 0.22)


def save(name):
    L.export_glb(os.path.join(OUT, f"kd_{name}.glb"))
    print("exported", name, flush=True)


def lights(name, pts, r, col, parent, origin, sc=(1, 1, 1)):
    """glowing pupils: small ellipsoids"""
    vs, fs, n = [], [], 0
    for c in pts:
        u, w = np.meshgrid(np.linspace(0, PI, 13), np.linspace(0, 2 * PI, 20, endpoint=False), indexing="ij")
        v = np.stack([np.sin(u) * np.cos(w) * sc[0], np.sin(u) * np.sin(w) * sc[1], np.cos(u) * sc[2]], -1).reshape(-1, 3) * r + A(c, float)
        i, j = np.meshgrid(np.arange(12), np.arange(20), indexing="ij")
        j2 = (j + 1) % 20
        fs.append(np.stack([i * 20 + j, (i + 1) * 20 + j, (i + 1) * 20 + j2, i * 20 + j2], -1).reshape(-1, 4) + n)
        vs.append(v)
        n += len(v)
    return S.add_mesh(name, np.concatenate(vs), np.concatenate(fs), L.mat("glow_" + name.lower(), col, 0.5, emit=1.0), parent=parent, origin=origin)


def sgn(s, a, b):
    return min(a * s, b * s), max(a * s, b * s)


def sockets(d, q, c, r, k=0.03):
    return smax(d, -ell(q, c, r), k)


def hand(q, w, d0, ln=0.30, r=0.030, spread=0.045, n=4, palm=0.085, k=0.025):
    """long fingers from the wrist w, pointing along d0"""
    w, d0 = A(w, float), A(d0, float) / np.linalg.norm(d0)
    d = ell(q, w + d0 * 0.07, (palm * 0.75, palm * 1.0, palm * 1.25))
    for i in range(n):
        o = (i - (n - 1) / 2) * spread
        a = w + d0 * 0.12 + A([0, o, 0])
        m = a + d0 * ln * 0.5 + A([0.02, o * 0.5, 0])
        e = a + d0 * ln + A([-0.03, o * 0.3, 0])
        d = smin(d, cap(q, a, m, r, r * 0.85), k)
        d = smin(d, cap(q, m, e, r * 0.95, r * 0.45), k * 0.4)
    a = w + d0 * 0.04 + A([-0.02, spread * n / 2, 0])
    return smin(d, cap(q, a, a + d0 * ln * 0.55 + A([-0.05, 0.10, 0]), r, r * 0.5), k)


# ---------------- NORMAN: three meters of black suit ----------------
def norman():
    hide, horn, tooth = mats()
    bk, bk2, sh, bone, dk = "#1c1a1c", "#302c2e", "#5a5048", "#6e625a", "#2a2220"

    def suit(v, n, g=0.0):
        c = mix(flat(bk, v), lin(bk2), ss(0.0, 0.7, S.noise3(v * [1, 1, 0.4], 3.0, 4)) * 0.8)
        return mix(c, lin("#6a5a4c"), ss(0.25, 0.8, S.noise3(v, 2.3, 12)) * 0.55)                          # old dust

    def body(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = U(0.16, ell(q, (0, 0.0, 2.72), (0.37, 0.235, 0.42)), ell(q, (0, 0.0, 2.15), (0.265, 0.19, 0.42)), cap(q, (0.10, -0.01, 3.06), (0.42, -0.02, 2.98), 0.15, 0.125))
        an = np.arctan2(s, f)
        fl = 0.235 + 0.15 * ss(2.05, 1.15, z) + 0.016 * np.sin(an * 9 + 1.5 * np.sin(z * 5)) * ss(2.0, 1.4, z)
        skirt = smax(np.hypot(s / 1.12, f / 0.86) - fl, smax(1.16 + 0.05 * np.cos(an) - z, z - 2.1, 0.05), 0.04)
        skirt = smax(skirt, -(cap(q, (0, 0.5, 1.95), (0, 0.5, 1.0), 0.05, 0.30)), 0.02)                    # coat front falls open
        d = smin(d, skirt, 0.07)
        # lapels: a raised band along the V, the shirt lies deeper
        vz = 2.30 + s * 2.9
        d = d + 0.030 * ss(0.03, -0.01, vz - z) * ss(0.04, 0.0, z - 3.02) * ss(0.02, 0.10, f) * 1.0
        lap = np.abs(s - (z - 2.30) / 2.9 - 0.050) - 0.055
        d = d - 0.024 * ss(0.012, -0.012, lap) * ss(2.28, 2.36, z) * ss(3.06, 2.98, z) * ss(0.02, 0.10, f)
        d = d + 0.010 * np.sin(z * 26 + 3 * np.sin(s * 7)) * ss(0.10, 0.0, np.abs(z - 2.06) - 0.10)             # creases at the waist
        for k in range(3):
            d = smin(d, ell(p, (0.035, 0.215 + 0.03 * k, 2.16 - 0.20 * k), (0.022, 0.014, 0.022)), 0.004)
        return d

    def cbody(v, n):
        s, z = np.abs(v[:, 0]), v[:, 2]
        c = suit(v, n)
        vee = ss(0.01, -0.02, 2.30 + s * 2.9 - z) * ss(0.05, 0.12, v[:, 1])
        c = mix(c, lin(sh), vee)
        for k in range(3):
            c = mix(c, lin("#8a7a58"), ss(0.030, 0.018, np.linalg.norm(v - A([0.035, 0.22 + 0.03 * k, 2.16 - 0.20 * k]), axis=1)))
        return c, np.zeros(len(v))
    B = part("Body", body, (-0.75, -0.55, 1.0), (0.75, 0.62, 3.35), hide, cbody, res=0.014, rough=0.004, origin=(0, 0, 2.0))

    EY = A([0.096, 0.205, 3.755])

    def head(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = U(0.07, ell(q, (0, 0.03, 3.80), (0.190, 0.225, 0.215)), ell(q, (0, 0.10, 3.56), (0.125, 0.155, 0.19)), ell(q, (0, 0.16, 3.40), (0.072, 0.085, 0.070)))
        d = smin(d, cap(q, (0, -0.02, 2.95), (0, 0.0, 3.55), 0.085, 0.075), 0.05)
        d = smin(d, cap(q, (0.02, 0.215, 3.855), (0.165, 0.130, 3.870), 0.034, 0.030), 0.03)                   # heavy brow
        d = smin(d, cap(q, (0.155, 0.13, 3.64), (0.085, 0.215, 3.60), 0.026, 0.020), 0.03)                      # cheek bone
        d = sockets(d, q, EY + [0.004, 0.035, -0.006], (0.046, 0.075, 0.036), 0.02)
        d = sockets(d, q, (0.13, 0.20, 3.50), (0.035, 0.10, 0.10), 0.05)                                      # hollow cheeks
        d = smin(d, cap(q, (0, 0.235, 3.78), (0, 0.275, 3.635), 0.022, 0.030), 0.02)                           # narrow nose
        d = sockets(d, q, (0.018, 0.300, 3.615), (0.010, 0.02, 0.018), 0.008)
        mz = 3.475 + 0.012 * np.cos(s * 30)
        d = smax(d, -(np.hypot(z - mz, np.maximum(0, s - 0.060)) - 0.007 - 0.0 * f) * ss(0.1, 0.2, f) - 0.02 * (f < 0.1), 0.008)     # a thin, closed, careful mouth
        col = smax(np.abs(np.hypot(s, f * 1.05 + 0.02) - 0.118) - 0.016, np.abs(z - 3.12 - 0.05 * ss(0.05, -0.1, f)) - 0.075, 0.012)
        return smin(d, col, 0.004)

    def chead(v, n):
        q = S.mirror(v)
        c = mix(flat(bone, v), lin("#857b72"), ss(0.0, 0.7, S.noise3(v, 6.0, 3)) * 0.6)
        c = mix(c, lin(dk), ss(0.045, -0.02, np.linalg.norm((q - EY) / [1, 1.3, 1], axis=1) - 0.042) * 0.9)
        c = mix(c, lin("#06050a"), ss(0.012, -0.012, np.linalg.norm((q - EY - [0.004, 0.0, -0.006]) / [1, 1.6, 0.78], axis=1) - 0.042))
        c = mix(c, lin(dk), ss(0.03, 0.0, np.abs(v[:, 2] - 3.475)) * ss(0.08, 0.06, q[:, 0]) * ss(0.1, 0.2, v[:, 1]) * 0.8)
        crack = ss(0.035, 0.0, np.abs(S.noise3(v, 5.0, 21))) * ss(3.72, 3.85, v[:, 2])
        c = mix(c, lin("#3a302c"), crack * 0.55)
        return mix(c, lin(sh), ss(0.020, 0.0, np.abs(np.hypot(q[:, 0], v[:, 1] * 1.05 + 0.02) - 0.118) - 0.012) * ss(3.24, 3.20, v[:, 2])), np.zeros(len(v))
    o = (0, 0, 3.10)
    H = part("Head", head, (-0.34, -0.30, 2.90), (0.34, 0.40, 4.08), hide, chead, res=0.008, rough=0.002, parent=B, origin=o, ao=((0.015, 0.7), (0.04, 0.7), (0.1, 0.4)))
    lights("Eye", [EY * [s, 1, 1] + [0, -0.018, -0.004] for s in (1, -1)], 0.0185, "#dfe8ff", H, o)
    T = S.Tubes()                                                                                            # long horns, bent like old branches
    T.pair([(0.13, 0.02, 3.93), (0.25, -0.02, 4.20), (0.45, -0.10, 4.42), (0.50, -0.20, 4.74), (0.36, -0.22, 5.02), (0.40, -0.14, 5.34)], 0.066, "#1a1414", "#8a7a68", rings=20, ring_h=0.24, n=150, seg=18, power=0.62)
    T.pair([(0.47, -0.13, 4.50), (0.62, -0.10, 4.66), (0.66, -0.04, 4.86)], 0.032, "#1a1414", "#8a7a68", rings=6, ring_h=0.2, n=50, seg=12)
    T.build("Horns", horn, parent=H, origin=o)
    T = S.Tubes()
    r = np.random.default_rng(6)
    for k in range(190):
        az = r.uniform(0.95, PI) * (1 if k % 2 else -1)
        up = r.uniform(0.0, 1.0)
        a = A([math.sin(az) * 0.17 * (1 - 0.5 * up), 0.03 + math.cos(az) * 0.20 * (1 - 0.5 * up), 3.86 + 0.13 * up])
        d_ = A([math.sin(az), math.cos(az), 0])
        ln = 0.60 + 0.55 * r.random()
        w = r.normal(0, 0.05, 2)
        T.horn([a, a + d_ * 0.085 + [0, 0, -ln * 0.22], a + d_ * 0.12 + [w[0], w[1], -ln * 0.62], a + d_ * 0.16 + [w[0] * 2, w[1] * 2 - 0.02, -ln]], 0.030, "#0c0a0c", "#3c3638", n=26, seg=7, flat=0.45, power=0.5, seed=k)
    T.build("Hair", L.mat("horn_hair", "#ffffff", 0.5), parent=H, origin=o)
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])
        el, wr = (0.60, -0.02, 2.14), (0.60, 0.10, 1.36)

        def arm(p):
            q = p * M
            d = cap(q, (0.46, -0.02, 2.98), el, 0.118, 0.088)
            return d + 0.007 * np.sin(q[..., 2] * 30 + 4 * q[..., 0])

        def fore(p):
            q = p * M
            d = cap(q, el, (0.60, 0.085, 1.46), 0.090, 0.080) + 0.008 * np.sin(q[..., 2] * 34 + 5 * q[..., 1]) * ss(1.5, 1.7, q[..., 2])
            cuff = cap(q, (0.60, 0.085, 1.46), (0.60, 0.095, 1.40), 0.066, 0.066)
            return smin(smin(d, cuff, 0.006), hand(q, wr, (0.0, 0.10, -1), ln=0.40, r=0.024, spread=0.040, palm=0.072), 0.008)

        def cfore(v, n):
            c = suit(v, n)
            c = mix(c, lin(sh), ss(1.452, 1.446, v[:, 2]))
            return mix(c, mix(flat(bone, v), lin("#3a3030"), ss(1.25, 0.92, v[:, 2])), ss(1.358, 1.350, v[:, 2])), np.zeros(len(v))
        x0, x1 = sgn(s, 0.28, 0.82)
        a = part("Arm" + nm, arm, (x0, -0.25, 1.95), (x1, 0.25, 3.2), hide, lambda v, n: (suit(v, n), np.zeros(len(v))), res=0.014, parent=B, origin=(0.46 * s, -0.02, 2.98))
        x0, x1 = sgn(s, 0.42, 0.78)
        part("Fore" + nm, fore, (x0, -0.20, 0.72), (x1, 0.36, 2.28), hide, cfore, res=0.010, parent=a, origin=(el[0] * s, el[1], el[2]))

        def leg(p):
            q = p * M
            d = cap(q, (0.13, 0.0, 1.95), (0.15, -0.02, 0.16), 0.125, 0.088) + 0.008 * np.sin(q[..., 2] * 22 + 3 * q[..., 1]) * ss(0.7, 0.2, q[..., 2])
            sh_ = U(0.05, ell(q, (0.16, 0.05, 0.075), (0.088, 0.20, 0.080)), ell(q, (0.16, 0.20, 0.062), (0.070, 0.14, 0.058)))
            return smax(smin(d, sh_, 0.01), -q[..., 2], 0.01)
        cl = lambda v, n: (mix(suit(v, n), lin("#0c0a0c"), ss(0.15, 0.12, v[:, 2])), np.zeros(len(v)))
        x0, x1 = sgn(s, -0.06, 0.36)
        part("Leg" + nm, leg, (x0, -0.25, -0.02), (x1, 0.42, 2.15), hide, cl, res=0.014, parent=B, origin=(0.13 * s, 0, 1.95))
    save("norman")


# ---------------- EMBER (Common): a small living stove that keeps a child warm ----------------
def ember():
    hide, horn, tooth = mats()
    so, gr, wa = "#2a2422", "#584a42", "#8a5a3c"

    def tone(v, n):
        c = mix(flat(so, v), lin(gr), ss(0.0, 0.7, S.noise3(v, 2.4, 3)) * 0.7)
        return mix(c, lin("#9a8a7c"), ss(0.45, 0.9, n[:, 2]) * ss(0.1, 0.6, S.noise3(v, 3.3, 9)) * 0.5)           # ash on top

    def belly(v):
        return ss(0.62, 0.30, np.hypot(v[:, 0], v[:, 2] - 0.95)) * ss(0.35, 0.6, v[:, 1])

    def body(p):
        q = S.mirror(p)
        d = U(0.24, ell(q, (0, 0.0, 0.95), (0.84, 0.76, 0.74)), ell(q, (0, -0.02, 1.55), (0.62, 0.54, 0.46)))
        r = np.hypot(q[..., 0], q[..., 2] - 0.95)
        d = smin(d, np.hypot(r - 0.50, np.maximum(0, np.abs(q[..., 1] - 0.55) - 0.12)) - 0.060, 0.05)              # the rim of the stove door
        d = smax(d, -smax(r - 0.44, 0.52 - q[..., 1], 0.02), 0.03)
        return d

    def cb(v, n):
        ins = ss(0.45, 0.40, np.hypot(v[:, 0], v[:, 2] - 0.95)) * ss(0.45, 0.50, v[:, 1])
        return mix(tone(v, n), lin("#ff7a1c"), ins * 0.9), np.maximum(ins * 1.0, 0.8 * ss(0.05, 0.4, S.noise3(v, 2.0, 8)))
    B = part("Body", body, (-1.0, -0.9, 0.1), (1.0, 0.95, 2.15), hide, cb, res=0.020, size=0.20, depth=0.16, plain=lambda v: ss(0.60, 0.52, np.hypot(v[:, 0], v[:, 2] - 0.95)) * ss(0.3, 0.45, v[:, 1]), origin=(0, 0, 0.8))
    EY = A([0.30, 0.50, 2.22])

    def head(p):
        q = S.mirror(p)
        d = U(0.14, ell(q, (0, 0.04, 2.20), (0.72, 0.60, 0.52)), ell(q, (0.36, 0.26, 2.02), (0.32, 0.30, 0.24)), ell(q, (0, 0.50, 2.02), (0.26, 0.20, 0.15)))
        d = smin(d, cap(q, (0.08, 0.63, 2.36), (0.54, 0.40, 2.52), 0.085, 0.10), 0.06)
        rr = np.linalg.norm(q - EY, axis=-1)
        d = smax(d, -ell(q, EY + [0.01, 0.03, -0.01], (0.17, 0.17, 0.115)), 0.03)
        mo = np.hypot(q[..., 2] - 1.93 + 0.10 * ss(0.0, 0.3, q[..., 0]) * -1, np.maximum(0, q[..., 0] - 0.26)) - 0.022
        d = smax(d, -np.maximum(mo, 0.45 - q[..., 1]), 0.015)
        return smin(d, cap(q, (0, -0.02, 1.6), (0, 0, 2.0), 0.42, 0.40), 0.12)

    def ch(v, n):
        q = S.mirror(v)
        m_ = ss(0.05, 0.0, np.hypot(v[:, 2] - 1.93 - 0.10 * ss(0.0, 0.3, q[:, 0]), np.maximum(0, q[:, 0] - 0.26)) - 0.02) * (v[:, 1] > 0.4)
        k = ss(0.05, -0.01, np.linalg.norm((q - EY - [0.01, 0.0, -0.01]) / [1, 1.2, 0.72], axis=1) - 0.15)
        return mix(mix(tone(v, n), lin("#0a0504"), k), lin("#ff7a1c"), m_ * 0.8), np.maximum(m_, 0.7 * ss(0.05, 0.4, S.noise3(v, 2.0, 5)) * ss(0.3, -0.1, v[:, 1]))
    o = (0, 0, 1.75)
    H = part("Head", head, (-1.0, -0.8, 1.35), (1.0, 0.95, 2.90), hide, ch, res=0.018, size=0.15, plain=lambda v: ss(0.35, 0.55, v[:, 1]), seed=2, parent=B, origin=o)
    lights("Eye", [EY * [s, 1, 1] for s in (1, -1)], 0.085, "#ff9a30", H, o, (1.15, 0.9, 0.7))
    T = S.Tubes()
    a = np.linspace(0, 1, 12)
    T.pair(np.stack([0.50 + 0.30 * np.sin(a * 4.6) + 0.12 * a, -0.05 - 0.10 * a, 2.56 + 0.34 * (1 - np.cos(a * 4.6)) * 0.9 - 0.12 * a], -1), 0.17, "#1c1614", "#c89a68", rings=12, ring_h=0.24, n=110, seg=20, power=0.55)
    T.build("Horns", horn, parent=H, origin=o)
    T = S.Tubes()                                                                                             # a little chimney of spikes on his back
    for x, f, z, s_ in ((0, -0.48, 1.95, 0.34), (0.22, -0.55, 1.70, 0.28), (-0.22, -0.55, 1.70, 0.28), (0, -0.70, 1.45, 0.30)):
        T.horn([(x, f + 0.1, z - 0.1), (x * 1.3, f - 0.12, z + s_ * 0.5), (x * 1.4, f - 0.2, z + s_)], 0.11, "#1c1614", "#ff8a3a", rings=4, n=30, seg=12)
    T.build("Spikes", horn, parent=B, origin=(0, 0, 0.8))
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])

        def arm(p):
            q = p * M
            d = U(0.08, cap(q, (0.62, 0.05, 1.62), (0.98, 0.20, 1.15), 0.20, 0.17), cap(q, (0.98, 0.20, 1.15), (0.92, 0.56, 0.92), 0.17, 0.20), ell(q, (0.90, 0.68, 0.88), (0.24, 0.22, 0.20)))
            for i in range(3):
                d = smin(d, cap(q, (0.76 + 0.14 * i, 0.82, 0.86), (0.74 + 0.14 * i, 0.96, 0.78), 0.085, 0.06), 0.03)
            return d

        def leg(p):
            q = p * M
            d = U(0.10, cap(q, (0.40, 0.0, 0.55), (0.44, 0.06, 0.20), 0.27, 0.24), ell(q, (0.46, 0.20, 0.14), (0.27, 0.36, 0.15)))
            return smax(d, -q[..., 2], 0.02)
        cl = lambda v, n: (tone(v, n), 0.7 * ss(0.05, 0.4, S.noise3(v, 2.6, 3)))
        x0, x1 = sgn(s, 0.35, 1.25)
        part("Arm" + nm, arm, (x0, -0.25, 0.55), (x1, 1.1, 1.95), hide, cl, res=0.018, size=0.13, parent=B, origin=(0.62 * s, 0.05, 1.62))
        x0, x1 = sgn(s, 0.05, 0.82)
        part("Leg" + nm, leg, (x0, -0.35, -0.03), (x1, 0.65, 0.95), hide, cl, res=0.02, size=0.14, parent=B, origin=(0.4 * s, 0, 0.6))
    save("ember")


# ---------------- GALE (Rare): a pale runner on legs like stilts, its mane always in a wind nobody feels ----------------
def gale():
    hide, horn, tooth = mats()
    pa, gy, dk = "#c9ced2", "#8a949c", "#3c444c"

    def tone(v, n):
        c = mix(flat(pa, v), lin(gy), ss(-0.1, 0.6, S.noise3(v * [1, 0.5, 1], 2.2, 3)) * 0.8)
        return mix(c, lin(dk), ss(0.55, 0.9, np.abs(np.sin(v[:, 1] * 5 + 1.5 * S.noise3(v, 1.3, 7)))) * ss(-0.1, 0.5, n[:, 2]) * 0.55)

    def body(p):
        q = S.mirror(p)
        d = U(0.25, ell(q, (0, 0.55, 2.25), (0.40, 0.62, 0.52)), ell(q, (0, -0.25, 2.25), (0.27, 0.60, 0.33)), ell(q, (0, -0.95, 2.30), (0.36, 0.45, 0.42)))
        d = smin(d, cap(q, (0, 0.85, 2.45), (0, 1.35, 3.25), 0.27, 0.17), 0.18)
        z = q[..., 2]
        return d + 0.016 * np.cos(q[..., 1] * 26) * ss(0.15, 0.3, q[..., 0]) * ss(2.5, 2.3, z)                        # ribs

    B = part("Body", body, (-0.7, -1.6, 1.5), (0.7, 1.75, 3.55), hide, lambda v, n: (tone(v, n), np.zeros(len(v))), res=0.018, fur=0.022, origin=(0, 0, 2.2))
    EY = A([0.135, 1.60, 3.50])

    def head(p):
        q = S.mirror(p)
        d = U(0.10, ell(q, (0, 1.42, 3.45), (0.205, 0.30, 0.22)), cap(q, (0, 1.55, 3.42), (0, 2.12, 3.16), 0.145, 0.075), ell(q, (0.10, 1.40, 3.34), (0.13, 0.20, 0.14)))
        d = smin(d, cap(q, (0.05, 1.74, 3.58), (0.17, 1.50, 3.62), 0.035, 0.045), 0.04)
        d = sockets(d, q, EY + [0.05, 0.02, -0.005], (0.065, 0.11, 0.050), 0.02)
        d = sockets(d, q, (0.05, 2.17, 3.19), (0.02, 0.04, 0.02), 0.01)
        mz = 3.24 - 0.30 * (q[..., 1] - 1.55)
        return smax(d, -(np.maximum(np.abs(q[..., 2] - mz) - 0.010, 1.55 - q[..., 1])), 0.012)

    def ch(v, n):
        q = S.mirror(v)
        c = mix(tone(v, n), lin("#eceae4"), 0.55 * np.ones(len(v)))
        return mix(c, lin("#0a0c10"), ss(0.03, -0.01, np.linalg.norm((q - EY - [0.02, 0.0, 0]) / [1, 1.6, 0.8], axis=1) - 0.055)), np.zeros(len(v))
    o = (0, 1.30, 3.20)
    H = part("Head", head, (-0.45, 0.95, 2.95), (0.45, 2.3, 3.85), hide, ch, res=0.011, rough=0.006, parent=B, origin=o)
    lights("Eye", [EY * [s, 1, 1] + [0.012 * s, 0.01, -0.004] for s in (1, -1)], 0.032, "#9ff4ff", H, o, (1, 1.5, 0.8))
    T = S.Tubes()                                                                                             # horns laid back by the speed
    T.pair([(0.12, 1.35, 3.62), (0.24, 1.05, 3.92), (0.36, 0.45, 4.12), (0.40, -0.25, 4.10), (0.34, -0.85, 4.32)], 0.085, "#3a4048", "#e8f4f8", rings=22, ring_h=0.22, n=170, seg=18, power=0.7)
    T.pair([(0.31, 0.72, 4.05), (0.46, 0.45, 4.34), (0.50, 0.05, 4.46)], 0.040, "#3a4048", "#e8f4f8", rings=7, n=60, seg=12)
    T.build("Horns", horn, parent=H, origin=o)
    r = np.random.default_rng(4)
    T = S.Tubes()                                                                                             # the mane: long flat locks that stream backwards
    for k in range(120):
        u = r.random()
        a = A([0, 1.30, 3.50]) * (1 - u) + A([0, -0.55, 2.55]) * u + A([r.normal(0, 0.09), 0, 0.03])
        ln = 0.9 + 1.1 * r.random()
        w = r.normal(0, 0.16)
        T.horn([a, a + [w * 0.6, -ln * 0.35, 0.22 + 0.12 * r.random()], a + [w * 1.5, -ln * 0.72, 0.16 + 0.1 * r.normal()], a + [w * 2.2, -ln, 0.34 + 0.15 * r.normal()]], 0.060, "#5c6c78", "#f4fbff", n=26, seg=8, flat=0.35, power=0.7, seed=k)
    for k in range(46):                                                                                         # tail
        a = A([0, -1.30, 2.45])
        ln = 1.4 + 0.9 * r.random()
        w, h = r.normal(0, 0.15), r.normal(0, 0.14)
        T.horn([a, a + [w * 0.5, -ln * 0.3, 0.20 + h * 0.4], a + [w, -ln * 0.7, 0.10 + h], a + [w * 1.8, -ln, 0.36 + h * 1.5]], 0.060, "#5c6c78", "#f4fbff", n=26, seg=8, flat=0.35, power=0.7, seed=k)
    T.build("Mane", L.mat("horn_mane", "#ffffff", 0.45), parent=B, origin=(0, 0, 2.2))
    for nm, x, f0, kn, ft in (("FL", 0.24, 0.72, (0.27, 0.98, 1.12), (0.27, 0.82, 0.10)), ("FR", -0.24, 0.72, (-0.27, 0.72, 1.10), (-0.27, 0.62, 0.10)),
                              ("BL", 0.24, -1.0, (0.28, -0.72, 1.30), (0.28, -1.10, 0.10)), ("BR", -0.24, -1.0, (-0.28, -0.92, 1.28), (-0.28, -1.40, 0.10))):
        s = 1 if x > 0 else -1
        mid = A([kn[0], (kn[1] + ft[1]) / 2 - (0.28 if nm[0] == "B" else 0.02), 0.70])

        def leg(p):
            d = U(0.08, cap(p, (x, f0, 2.15), kn, 0.21, 0.085), cap(p, kn, mid, 0.085, 0.055), cap(p, mid, ft, 0.058, 0.055))
            d = smin(d, smax(np.hypot(p[..., 0] - ft[0], p[..., 1] - ft[1] - 0.03) - 0.10 + 0.25 * (p[..., 2] - 0.05), p[..., 2] - 0.16, 0.02), 0.02)
            return smax(d, -p[..., 2], 0.01)
        lo, hi = np.minimum.reduce([kn, ft, mid, A([x, f0, 0])]) - 0.30, np.maximum.reduce([kn, ft, mid, A([x, f0, 2.1])]) + 0.30
        part("Leg" + nm, leg, (lo[0], lo[1], -0.03), (hi[0], hi[1], 2.5), hide, lambda v, n: (mix(tone(v, n), lin("#20262c"), ss(0.9, 0.2, v[:, 2])), np.zeros(len(v))), res=0.014, fur=0.008, parent=B, origin=(x, f0, 2.15))
    save("gale")


# ---------------- VOLT (Epic): a mountain of slate with fists like anvils, lightning in the cracks ----------------
def volt():
    hide, horn, tooth = mats()
    sl, dk, lt = "#3a4658", "#1a2030", "#7c8ca4"

    def tone(v, n):
        c = mix(flat(sl, v), lin(dk), ss(-0.1, 0.6, S.noise3(v, 1.5, 3)) * 0.8)
        return mix(c, lin(lt), ss(0.2, 0.9, n[:, 2]) * 0.35)
    em = lambda v, seed=8, k=1.0: k * ss(0.0, 0.35, S.noise3(v, 1.5, seed))

    def body(p):
        q = S.mirror(p)
        d = U(0.28, ell(q, (0, -0.05, 2.35), (0.95, 0.66, 0.78)), ell(q, (0, 0.0, 1.55), (0.62, 0.50, 0.55)), ell(q, (0.82, -0.08, 2.72), (0.56, 0.52, 0.48)), ell(q, (0, -0.35, 2.85), (0.60, 0.45, 0.42)))
        return smin(d, ell(q, (0.36, 0.42, 2.40), (0.42, 0.26, 0.34)), 0.08)
    B = part("Body", body, (-1.6, -1.0, 0.85), (1.6, 0.95, 3.45), hide, lambda v, n: (tone(v, n), em(v)), res=0.024, size=lambda v: 0.34 + 0.10 * S.noise3(v, 1.1, 2), depth=0.20, origin=(0, 0, 1.4))

    def head(p):
        q = S.mirror(p)
        d = U(0.12, ell(q, (0, 0.50, 2.92), (0.36, 0.38, 0.32)), ell(q, (0, 0.72, 2.70), (0.36, 0.28, 0.20)))
        d = smin(d, cap(q, (0.0, 0.88, 3.03), (0.34, 0.66, 3.10), 0.085, 0.10), 0.05)
        d = sockets(d, q, (0.165, 0.94, 2.925), (0.105, 0.14, 0.040), 0.02)
        d = smax(d, -np.maximum(np.abs(q[..., 2] - 2.66 - 0.05 * np.cos(q[..., 0] * 9)) - 0.014, 0.6 - q[..., 1]), 0.014)
        return d

    def ch(v, n):
        q = S.mirror(v)
        k = ss(0.04, 0.0, np.linalg.norm((q - [0.165, 0.86, 2.925]) / [1, 1.5, 0.5], axis=1) - 0.10)
        return mix(tone(v, n), lin("#04060c"), k), em(v, 5) * ss(0.7, 0.4, v[:, 1])
    o = (0, 0.3, 2.75)
    H = part("Head", head, (-0.6, 0.0, 2.35), (0.6, 1.15, 3.40), hide, ch, res=0.014, size=0.17, depth=0.14, plain=lambda v: 0.5 * ss(0.6, 0.8, v[:, 1]), seed=4, parent=B, origin=o)
    lights("Eye", [(0.165 * s, 0.885, 2.922) for s in (1, -1)], 0.045, "#7ae8ff", H, o, (1.7, 0.8, 0.55))
    T = S.Tubes()
    for x in (0.10, 0.22, 0.32):
        T.pair([(x, 0.98 - x * 0.55, 2.62), (x, 1.03 - x * 0.55, 2.74), (x * 1.05, 1.0 - x * 0.55, 2.86 - 0.12 * (x != 0.22))], 0.045, "#8a8478", "#f0e8d8", n=18, seg=10)
    T.build("Tusks", tooth, parent=H, origin=o)
    T = S.Tubes()                                                                                            # horns like a split bolt
    T.pair([(0.28, 0.42, 3.16), (0.66, 0.34, 3.34), (0.72, 0.30, 3.66), (1.06, 0.20, 3.82), (1.10, 0.14, 4.24)], 0.135, "#141a26", "#bff4ff", rings=9, ring_h=0.3, n=90, seg=6, power=0.6)
    T.build("Horns", horn, parent=H, origin=o)
    T = S.Tubes()
    r = np.random.default_rng(3)
    for k in range(26):                                                                                       # broken crystals on the back and shoulders
        a = r.uniform(-1.25, 1.25)
        b = A([math.sin(a) * 1.02, -0.42 + 0.12 * abs(a), 2.95 + 0.30 * math.cos(a * 1.1) - 0.5 * r.random() * (abs(a) < 0.7)])
        d_ = A([math.sin(a) * 0.5, -0.55, 0.75])
        l_ = 0.25 + 0.55 * r.random()
        T.horn([b - d_ * 0.1, b + d_ * l_ * 0.6, b + d_ * l_], 0.10 + 0.06 * r.random(), "#243250", "#8af0ff", n=12, seg=5, power=0.8)
    T.build("Crystals", horn, parent=B, origin=(0, 0, 1.4))
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])

        def arm(p):
            q = p * M
            return U(0.12, cap(q, (1.12, -0.05, 2.70), (1.50, 0.05, 1.85), 0.34, 0.29), ell(q, (1.15, -0.05, 2.75), (0.42, 0.42, 0.40)))

        def fore(p):
            q = p * M
            d = cap(q, (1.50, 0.05, 1.85), (1.52, 0.42, 1.05), 0.30, 0.46)
            fi = np.maximum(np.maximum(np.abs(q[..., 0] - 1.52) - 0.50, np.abs(q[..., 1] - 0.58) - 0.44), np.abs(q[..., 2] - 0.72) - 0.40)
            d = smin(d, fi - 0.06, 0.18)
            for i in range(4):
                d = smin(d, ell(q, (1.14 + 0.25 * i, 1.00, 0.84), (0.135, 0.13, 0.19)), 0.04)
            return smin(d, cap(q, (1.02, 0.72, 0.92), (1.10, 1.02, 0.60), 0.14, 0.12), 0.05)

        def leg(p):
            q = p * M
            d = U(0.12, cap(q, (0.42, 0.0, 1.35), (0.56, 0.06, 0.35), 0.36, 0.28), ell(q, (0.60, 0.16, 0.20), (0.36, 0.46, 0.21)))
            return smax(d, -q[..., 2], 0.02)
        x0, x1 = sgn(s, 0.6, 2.0)
        a = part("Arm" + nm, arm, (x0, -0.65, 1.4), (x1, 0.6, 3.3), hide, lambda v, n: (tone(v, n), em(v, 3)), res=0.024, size=0.30, depth=0.20, parent=B, origin=(1.12 * s, -0.05, 2.70))
        x0, x1 = sgn(s, 0.75, 2.25)
        part("Fore" + nm, fore, (x0, -0.4, 0.15), (x1, 1.35, 2.25), hide, lambda v, n: (tone(v, n), em(v, 6, 1.0) + 0.5 * ss(0.8, 0.95, v[:, 1])), res=0.024, size=0.30, depth=0.20, parent=a, origin=(1.50 * s, 0.05, 1.85))
        x0, x1 = sgn(s, -0.05, 1.1)
        part("Leg" + nm, leg, (x0, -0.5, -0.03), (x1, 0.75, 1.9), hide, lambda v, n: (tone(v, n), em(v, 9, 0.8)), res=0.024, size=0.28, depth=0.2, parent=B, origin=(0.42 * s, 0, 1.35))
    save("volt")


# ---------------- NOCTIS (Legendary): a hunched raven-dragon wrapped in wings of black fire ----------------
def noctis():
    hide, horn, tooth = mats()
    bk, vi, rd = "#100c14", "#2a1a34", "#7a1420"

    def tone(v, n):
        return mix(flat(bk, v), lin(vi), ss(-0.1, 0.7, S.noise3(v, 2.0, 3)) * 0.8 + 0.2 * ss(0.2, 0.9, n[:, 2]))

    def body(p):
        q = S.mirror(p)
        d = U(0.24, ell(q, (0, -0.05, 2.35), (0.50, 0.44, 0.62)), ell(q, (0, -0.05, 1.60), (0.34, 0.32, 0.50)), ell(q, (0.42, -0.10, 2.70), (0.28, 0.27, 0.26)))
        d = smin(d, cap(q, (0, 0.0, 2.75), (0, 0.50, 3.20), 0.23, 0.17), 0.16)
        return d
    B = part("Body", body, (-0.95, -0.75, 0.95), (0.95, 0.85, 3.5), hide, lambda v, n: (tone(v, n), ss(0.1, 0.45, S.noise3(v, 1.8, 8)) * ss(0.0, 0.3, v[:, 1])), res=0.018, size=0.13, depth=0.2, origin=(0, 0, 1.6))
    EY = A([0.150, 0.80, 3.40])

    def head(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = U(0.10, ell(q, (0, 0.60, 3.34), (0.235, 0.32, 0.235)), cap(q, (0, 0.80, 3.32), (0, 1.25, 3.16), 0.155, 0.085))
        d = smin(d, cap(q, (0, 1.20, 3.18), (0, 1.50, 2.90), 0.090, 0.012), 0.06)                                 # hooked beak
        d = smin(d, cap(q, (0.03, 1.02, 3.44), (0.22, 0.62, 3.55), 0.040, 0.055), 0.04)
        d = sockets(d, q, EY + [0.045, 0.02, 0.0], (0.075, 0.11, 0.050), 0.02)
        ml = 3.17 - 0.26 * (f - 0.75)
        return smax(d, -(np.maximum(np.abs(z - ml) - 0.011, 0.72 - f)), 0.01)

    def ch(v, n):
        q = S.mirror(v)
        c = mix(tone(v, n), mix(flat("#1a1418", v), lin("#6a5a54"), ss(0.0, 0.8, n[:, 2])), ss(0.90, 1.05, v[:, 1]))
        k = ss(0.03, 0.0, np.linalg.norm((q - EY) / [1, 1.5, 0.75], axis=1) - 0.06)
        m_ = ss(0.03, 0.0, np.abs(v[:, 2] - 3.17 + 0.26 * (v[:, 1] - 0.75))) * (v[:, 1] > 0.72)
        return mix(c, lin("#050206"), k), 0.9 * m_
    o = (0, 0.42, 3.15)
    H = part("Head", head, (-0.5, 0.2, 2.75), (0.5, 1.6, 3.75), hide, ch, res=0.011, size=0.085, depth=0.18, plain=lambda v: ss(0.85, 1.0, v[:, 1]), seed=3, parent=B, origin=o)
    lights("Eye", [EY * [s, 1, 1] + [0.014 * s, 0.01, 0] for s in (1, -1)], 0.034, "#ff3a2a", H, o, (0.9, 1.6, 0.8))
    T = S.Tubes()
    T.pair([(0.14, 0.52, 3.54), (0.28, 0.20, 3.82), (0.34, -0.25, 3.92), (0.28, -0.60, 4.16), (0.34, -0.78, 4.50)], 0.080, "#0c080c", "#c83a30", rings=14, ring_h=0.24, n=120, seg=16, power=0.65)
    T.pair([(0.20, 0.56, 3.48), (0.44, 0.40, 3.66), (0.62, 0.18, 3.98)], 0.050, "#0c080c", "#c83a30", rings=8, n=60, seg=14, power=0.7)
    T.build("Horns", horn, parent=H, origin=o)
    r = np.random.default_rng(7)
    fe = L.mat("horn_feather", "#ffffff", 0.45)

    def feathers(T, a, d_, n, ln, w, spread, seed=0, tip="#3a1420", droop=0.3):
        a, d_ = A(a, float), A(d_, float)
        for k in range(n):
            l_ = ln * (0.75 + 0.5 * r.random())
            e = d_ + r.normal(0, spread, 3)
            T.horn([a, a + e * l_ * 0.45 + [0, 0, 0.05], a + e * l_ + [0, 0, -droop * l_]], w, "#0e0a12", tip, n=18, seg=8, flat=0.22, power=0.55, seed=k + seed)
    T = S.Tubes()                                                                                                 # ruff of feathers
    for k in range(150):
        a = r.uniform(-PI, PI)
        z = r.uniform(2.35, 3.0)
        rr = 0.50 * (1.0 - 0.45 * ss(2.6, 3.05, z))
        feathers(T, (math.sin(a) * rr, math.cos(a) * rr * 0.85 - 0.02 + 0.3 * ss(2.7, 3.1, z), z), (math.sin(a) * 0.55, math.cos(a) * 0.40, -0.55), 1, 0.46, 0.085, 0.10, k)
    T.build("Ruff", fe, parent=B, origin=(0, 0, 1.6))
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])
        # wing: a long bent arm, blades of feathers hang from it; the page lets them burn
        J = [A(q, float) for q in ((0.45, -0.28, 2.78), (1.20, -0.55, 3.75), (2.25, -0.50, 4.25), (3.35, -0.45, 3.85))]

        def wing(p):
            q = p * M
            return U(0.06, cap(q, J[0], J[1], 0.15, 0.10), cap(q, J[1], J[2], 0.10, 0.075), cap(q, J[2], J[3], 0.075, 0.035))
        x0, x1 = sgn(s, 0.2, 3.5)
        w = part("Wing" + nm, wing, (x0, -0.85, 2.5), (x1, -0.05, 4.5), hide, lambda v, n: (tone(v, n), 0.6 * ss(0.1, 0.4, S.noise3(v, 2.5, 4))), res=0.020, size=0.12, depth=0.2, parent=B, origin=(J[0][0] * s, J[0][1], J[0][2]))
        T = S.Tubes()
        for row, (ln, wd, dy, cnt) in enumerate(((2.35, 0.13, 0.0, 30), (1.45, 0.12, 0.08, 28), (0.75, 0.10, 0.15, 26))):
            for k in range(cnt):
                u = (k + 0.5) / cnt * 2.9 + 0.1
                i = min(2, int(u))
                a = J[i] * (1 - (u - i)) + J[i + 1] * (u - i)
                out = A([0.10 + 0.40 * (u / 3) ** 1.6, -0.05, -1.0 + 0.55 * (u / 3) ** 3])
                l_ = ln * (0.62 + 0.38 * math.sin(0.5 + 2.1 * u / 3)) * (0.9 + 0.2 * r.random())
                P = A([a + [0, dy, 0.02], a + out * l_ * 0.5 + [0.03 * r.normal(), dy, 0], a + out * l_ + [0.10 * l_ * (u / 3), dy - 0.05, -0.05 * l_]])
                T.horn(P * M, wd, "#0c0810", ("#8a1a1c", "#4a1428", "#2a1630")[row], n=22, seg=8, flat=0.62, power=0.36, seed=k)
        T.horn(A([J[2], J[2] + [0.05, 0.1, 0.25], J[2] + [0.0, 0.3, 0.42]]) * M, 0.055, "#0c080c", "#c83a30", n=16, seg=10)
        T.build("Feathers" + nm, fe, parent=w, origin=(J[0][0] * s, J[0][1], J[0][2]))

        def arm(p):
            q = p * M
            d = U(0.07, cap(q, (0.52, 0.0, 2.55), (0.72, 0.12, 1.95), 0.13, 0.095), cap(q, (0.72, 0.12, 1.95), (0.62, 0.55, 1.72), 0.095, 0.07))
            return smin(d, hand(q, (0.62, 0.57, 1.71), (-0.1, 0.9, -0.35), ln=0.30, r=0.034, spread=0.0, n=1, palm=0.09), 0.03)
        x0, x1 = sgn(s, 0.3, 0.95)
        a = part("Arm" + nm, arm, (x0, -0.25, 1.35), (x1, 1.1, 2.8), hide, lambda v, n: (tone(v, n), 0 * v[:, 0]), res=0.015, size=0.08, depth=0.18, parent=B, origin=(0.52 * s, 0, 2.55))
        T = S.Tubes()
        claws(T, [((0.52 + 0.08 * i) * s, 0.66, 1.70) for i in range(4)], 0.34, 0.040, base="#141014", tip="#a8988c")
        T.build("Claws" + nm, horn, parent=a, origin=(0.52 * s, 0, 2.55))

        def leg(p):
            q = p * M
            d = U(0.09, cap(q, (0.22, -0.02, 1.50), (0.34, 0.24, 0.95), 0.23, 0.13), cap(q, (0.34, 0.24, 0.95), (0.34, -0.12, 0.45), 0.12, 0.075), cap(q, (0.34, -0.12, 0.45), (0.34, 0.02, 0.10), 0.075, 0.075))
            for a_ in (-0.5, 0.0, 0.5):
                d = smin(d, cap(q, (0.34, 0.04, 0.08), (0.34 + 0.34 * math.sin(a_), 0.04 + 0.38 * math.cos(a_), 0.06), 0.070, 0.045), 0.03)
            return smax(d, -q[..., 2], 0.01)
        x0, x1 = sgn(s, -0.05, 0.75)
        g = part("Leg" + nm, leg, (x0, -0.4, -0.02), (x1, 0.6, 1.8), hide, lambda v, n: (tone(v, n), 0 * v[:, 0]), res=0.016, size=0.09, depth=0.2, parent=B, origin=(0.22 * s, 0, 1.5))
        T = S.Tubes()
        for a_ in (-0.5, 0.0, 0.5):
            b = A([0.34 + 0.34 * math.sin(a_), 0.04 + 0.38 * math.cos(a_), 0.07])
            T.horn(A([b, b + [0.10 * math.sin(a_), 0.10, 0.03], b + [0.18 * math.sin(a_), 0.20, -0.06]]) * M, 0.040, "#141014", "#a8988c", n=14, seg=10)
        T.build("Toes" + nm, horn, parent=g, origin=(0.22 * s, 0, 1.5))
    save("noctis")


# ---------------- CHRONOS (Mythic): robed in old gold, a broken clock for a halo, four patient hands ----------------
def chronos():
    hide, horn, tooth = mats()
    go, dg, iv = "#a07a38", "#4a3414", "#d8ccb0"

    def cloth(v, n):
        c = mix(flat("#3a2c4c", v), lin("#1c1428"), ss(-0.2, 0.6, S.noise3(v * [1, 1, 0.3], 2.0, 3)))
        for z in (0.20, 0.34, 2.02):
            c = mix(c, lin(go), ss(0.030, 0.018, np.abs(v[:, 2] - z - 0.02 * np.sin(np.arctan2(v[:, 0], v[:, 1]) * 9))))
        st = ss(0.05, 0.035, np.abs(v[:, 0])) * ss(0.0, 0.1, v[:, 1]) * ss(2.0, 1.96, v[:, 2])
        return mix(c, lin(go), st * 0.9)

    def body(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        an = np.arctan2(s, f)
        R = 0.25 + 0.62 * ss(2.3, 0.0, z) ** 1.25 + 0.045 * np.sin(an * 11 + 1.2 * np.sin(z * 2.5)) * ss(2.1, 0.8, z)
        d = smax((np.hypot(s, f) - R) * 0.75, smax(0.06 + 0.03 * np.sin(an * 7) - z, z - 2.3, 0.1), 0.05)
        d = smin(d, ell(q, (0, 0, 2.55), (0.36, 0.25, 0.48)), 0.16)
        d = smin(d, cap(q, (0.1, 0, 2.90), (0.46, 0, 2.80), 0.15, 0.15), 0.12)
        return smin(d, smax(np.hypot(s, f) - 0.58 + 0.28 * (z - 2.55), np.abs(z - 2.78) - 0.13, 0.05) + 0.015 * np.sin(an * 16), 0.05)     # collar
    B = part("Body", body, (-1.15, -1.1, 0.0), (1.15, 1.1, 3.2), hide, lambda v, n: (cloth(v, n), np.zeros(len(v))), res=0.020, rough=0.005, origin=(0, 0, 2.0))

    def head(p):
        q = S.mirror(p)
        d = U(0.06, ell(q, (0, 0.02, 3.52), (0.205, 0.235, 0.26)), ell(q, (0, 0.10, 3.26), (0.125, 0.14, 0.17)))
        d = smin(d, cap(q, (0, 0, 2.85), (0, 0, 3.3), 0.085, 0.08), 0.04)
        for x, z, a in ((0.095, 3.50, 0.058), (0.055, 3.66, 0.030), (0.145, 3.62, 0.024)):
            d = sockets(d, q, (x, 0.23 - x * 0.5, z), (a * 1.1, 0.06, a * 0.75), 0.015)
        d = smin(d, cap(q, (0, 0.235, 3.50), (0, 0.262, 3.36), 0.018, 0.024), 0.015)
        return smax(d, -np.maximum(np.hypot(q[..., 2] - 3.235, np.maximum(0, q[..., 0] - 0.045)) - 0.007, 0.1 - q[..., 1]), 0.008)

    def ch(v, n):
        q = S.mirror(v)
        c = mix(flat(iv, v), lin(go), ss(0.1, 0.6, S.noise3(v, 4, 3)) * 0.5)
        for x, z, a in ((0.095, 3.50, 0.066), (0.055, 3.66, 0.036), (0.145, 3.62, 0.030)):
            c = mix(c, lin("#120a06"), ss(0.014, -0.01, np.hypot((q[:, 0] - x) / 1.1, (v[:, 2] - z) / 0.78) - a) * (v[:, 1] > 0.05))
        return mix(c, lin(dg), ss(0.04, 0.0, np.abs(S.noise3(v, 5, 11))) * 0.7), np.zeros(len(v))
    o = (0, 0, 3.0)
    H = part("Head", head, (-0.4, -0.35, 2.8), (0.4, 0.42, 3.90), hide, ch, res=0.009, rough=0.003, parent=B, origin=o)
    lights("Eye", [(x * s, 0.205 - x * 0.5, z) for s in (1, -1) for x, z in ((0.095, 3.50),)], 0.030, "#ffd060", H, o, (1.1, 0.7, 0.8))
    lights("Eyeb", [(x * s, 0.205 - x * 0.45, z) for s in (1, -1) for x, z in ((0.055, 3.66), (0.145, 3.62))], 0.015, "#ffd060", H, o)
    gm = L.mat("metal_gold", "#ffffff", 0.3, 1.0)
    T = S.Tubes()

    def bar(a, b, r0, seg=10, c="#c89a48"):
        """a straight rod with an even thickness, closed at both ends"""
        a, b = A(a, float), A(b, float)
        T.horn([a, a + (b - a) * 0.5, b], r0, c, "#f0cc78", n=16, seg=seg, power=0.16)
    C0 = A([0, -0.20, 3.62])
    for R_, r0 in ((1.02, 0.045), (0.80, 0.026), (0.34, 0.022)):                                                   # the halo: rings of a clock, one piece missing
        for k in range(46):
            a0, a1 = 0.95 + k * 2 * PI / 46, 0.95 + (k + 1.15) * 2 * PI / 46
            if R_ == 1.02 and 4 <= k <= 7:
                continue
            bar(C0 + A([math.sin(a0) * R_, 0, math.cos(a0) * R_]), C0 + A([math.sin(a1) * R_, 0, math.cos(a1) * R_]), r0, 8)
    for k in range(12):
        a = k * PI / 6
        big = k % 3 == 0
        bar(C0 + A([math.sin(a), 0, math.cos(a)]) * 0.84, C0 + A([math.sin(a), 0, math.cos(a)]) * 0.99, 0.042 if big else 0.024)
        T.horn([C0 + A([math.sin(a), 0, math.cos(a)]) * 1.02, C0 + A([math.sin(a), 0, math.cos(a)]) * 1.15, C0 + A([math.sin(a), 0, math.cos(a)]) * (1.55 if big else 1.28)], 0.060 if big else 0.035, "#c89a48", "#fff0b8", n=16, seg=4, power=0.9)
    for a, ln, r0 in ((0.62, 0.74, 0.030), (-1.05, 0.56, 0.042)):                                                    # the hands
        bar(C0 + [0, 0.05, 0], C0 + [math.sin(a) * ln, 0.05, math.cos(a) * ln], r0, 4)
    T.build("Halo", gm, parent=H, origin=(0, -0.20, 3.62))
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])
        for low, (sh_, el, wr, dr) in enumerate((((0.46, 0, 2.80), (0.98, 0.05, 2.62), (1.02, 0.42, 3.22), (0.05, 0.15, 1.0)), ((0.34, 0.05, 2.45), (0.74, 0.25, 1.92), (0.34, 0.66, 2.02), (-0.9, 0.35, 0.10)))):
            def arm(p, sh_=sh_, el=el, wr=wr, dr=dr):
                q = p * M
                w_, e_ = A(wr, float), A(el, float)
                m_ = e_ + (w_ - e_) * 0.62
                sl = U(0.05, cap(q, sh_, el, 0.125, 0.115), cap(q, el, m_, 0.115, 0.165)) + 0.008 * np.sin(q[..., 0] * 30 + q[..., 2] * 20)
                return smin(smin(sl, cap(q, m_, wr, 0.040, 0.036), 0.01), hand(q, wr, dr, ln=0.27, r=0.020, spread=0.034, palm=0.058), 0.02)

            def ca(v, n, el=el, wr=wr):
                e_, w_ = A(el) * M, A(wr) * M
                t = ((v - e_) @ (w_ - e_)) / ((w_ - e_) @ (w_ - e_))
                c = mix(cloth(v * [1, 1, 0] + [0, 0, 1.2], n), lin(go), ss(0.10, 0.07, np.abs(t - 0.68)))
                return mix(c, mix(flat(iv, v), lin(go), 0.35 * np.ones(len(v))), ss(0.79, 0.82, t)), np.zeros(len(v))
            lo = np.minimum.reduce([sh_, el, wr]) - 0.45
            hi = np.maximum.reduce([sh_, el, wr]) + 0.45
            x0, x1 = sgn(s, max(-0.10, lo[0]), hi[0])
            part(("Arm", "Brm")[low] + nm, arm, (x0, lo[1], lo[2]), (x1, hi[1], hi[2]), hide, ca, res=0.013, parent=B, origin=tuple(A(sh_) * M))
    save("chronos")


# ---------------- THE COLLECTOR: head, shoulders and hands; the coat of glowing threads is woven on the page ----------------
def collector(small=False):
    hide, horn, tooth = mats()
    sk, dk = ("#8a6a64", "#4a3438") if small else ("#77787a", "#2a2c30")
    EY = A([0.205, 0.425, 3.66]) if not small else A([0.225, 0.43, 3.60])

    def tone(v, n):
        c = mix(flat(sk, v), lin(dk), ss(-0.1, 0.7, S.noise3(v, 2.2, 3)) * 0.8)
        return mix(c, lin("#c8b8a4" if small else "#a8aaa6"), ss(0.3, 0.9, S.noise3(v, 3.1, 8)) * 0.35)

    def head(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        if small:
            d = U(0.12, ell(q, (0, 0.05, 3.62), (0.50, 0.48, 0.46)), ell(q, (0, 0.22, 3.34), (0.34, 0.32, 0.24)))
            d = smin(d, cap(q, (0.46, 0.0, 3.55), (0.80, -0.10, 3.44), 0.11, 0.03), 0.06)
        else:
            d = U(0.14, ell(q, (0, 0.0, 3.72), (0.45, 0.50, 0.50)), ell(q, (0, 0.20, 3.22), (0.27, 0.32, 0.42)), ell(q, (0, 0.36, 2.86), (0.155, 0.16, 0.14)))
            d = smin(d, cap(q, (0.03, 0.50, 3.835), (0.36, 0.28, 3.950), 0.070, 0.050), 0.09)
            d = smin(d, cap(q, (0.37, 0.20, 3.50), (0.20, 0.42, 3.34), 0.050, 0.030), 0.10)
            d = sockets(d, q, (0.31, 0.42, 3.12), (0.085, 0.20, 0.24), 0.10)
            d = smin(d, cap(q, (0, 0.52, 3.70), (0, 0.62, 3.36), 0.045, 0.060), 0.04)
            d = sockets(d, q, (0.045, 0.665, 3.325), (0.022, 0.04, 0.045), 0.015)
        r = (0.130, 0.20, 0.088) if not small else (0.150, 0.16, 0.165)
        d = sockets(d, q, EY + [0.008, 0.06, 0], r, 0.035)
        d = smin(d, cap(q, (0, -0.05, 2.3), (0, 0.02, 3.2), 0.26 if not small else 0.16, 0.19 if not small else 0.15), 0.12)
        mz, mw = (3.045 - 0.10 * ss(0.05, 0.25, s), 0.235) if not small else (3.285 - 0.05 * ss(0.02, 0.12, s), 0.10)
        d = smax(d, -np.maximum(np.hypot(z - mz, np.maximum(0, s - mw)) - 0.014, 0.1 - f), 0.02)
        return d + 0.006 * np.sin(z * 60 + 6 * np.sin(s * 9)) * ss(0.2, 0.4, f) * ss(3.95, 4.05, z)

    def ch(v, n):
        q = S.mirror(v)
        c = tone(v, n)
        r0 = np.linalg.norm((q - EY - [0.008, 0.02, 0]) / ([1, 1.6, 0.72] if not small else [1, 1.4, 1.1]), axis=1)
        c = mix(c, lin(dk), ss(0.20, 0.11, r0) * 0.9)
        c = mix(c, lin("#030204"), ss(0.145, 0.115, r0))
        return c, 0 * r0 if small else 1.0 * ss(0.05, 0.35, S.noise3(v, 2.2, 15)) * ss(3.1, 3.7, v[:, 2])
    o = (0, 0, 2.9)
    H = part("Head", head, (-0.95, -0.65, 2.25), (0.95, 0.85, 4.30), hide, ch, res=0.013, size=None if small else 0.10, depth=0.10, plain=lambda v: 0.75 * ss(0.1, 0.35, v[:, 1]), rough=0.006, origin=o)
    lights("Eye", [EY * [s, 1, 1] + [0.006 * s, 0.01, -0.005] for s in (1, -1)], 0.036 if not small else 0.050, "#ff3010" if not small else "#ffe2a8", H, o)
    T = S.Tubes()
    if small:
        T.pair([(0.24, 0.0, 3.96), (0.36, -0.04, 4.20), (0.42, -0.08, 4.44), (0.34, -0.06, 4.62)], 0.095, "#2a1e1c", "#a88a74", rings=5, n=40, seg=16)
    else:                                                                                                         # horns like church towers: tiers, pinnacles, a spire
        for x, h, f in ((0.30, 2.55, -0.02), (0.60, 1.75, -0.16), (0.84, 1.10, -0.30)):
            z0 = 4.05 - 0.40 * (x - 0.3) / 0.54
            T.pair([(x * 0.86, f, z0 - 0.15), (x * 1.05, f - 0.03, z0 + h * 0.25), (x * 1.13, f - 0.05, z0 + h * 0.6), (x * 1.15, f - 0.05, z0 + h)], 0.19 - 0.08 * (x - 0.3), "#1c1614", "#8a7a6a", rings=7, ring_h=0.42, n=150, seg=8, power=0.62)
            for j in range(3):
                zz = z0 + h * (0.20 + 0.20 * j)
                rr = (0.17 - 0.08 * (x - 0.3)) * (1 - 0.22 * j)
                xx = x * (1.03 + 0.04 * j)
                for k in range(4):
                    a = k * PI / 2 + PI / 4
                    c = A([xx + math.cos(a) * rr, f + math.sin(a) * rr, zz])
                    T.pair([c, c + [0, 0, 0.11], c + [0, 0, 0.30 - 0.05 * j]], 0.035, "#1c1614", "#a08c78", rings=2, n=22, seg=6)
    T.build("Horns", horn, parent=H, origin=o)
    if not small:
        T = S.Tubes()                                                                                                # the mouth is sewn shut with gold thread
        for k in range(9):
            x = (k - 4) * 0.046
            z = 3.045 - 0.10 * float(ss(0.05, 0.25, A([abs(x)]))[0])
            y = 0.500 - 2.9 * x * x
            T.horn([(x - 0.012, y, z + 0.065), (x, y + 0.035, z), (x + 0.012, y, z - 0.065)], 0.013, "#c89a48", "#f0cc78", n=14, seg=8, power=0.15)
        T.build("Stitches", L.mat("glow_stitch", "#ffb040", 0.4, emit=1.0), parent=H, origin=o)
    for s, nm in () if small else ((1, "L"), (-1, "R")):                                                          # hands: 4 joints each, palm down, pointing forward
        M = A([s, 1, 1])

        def hnd(p):
            q = p * M
            d = U(0.06, cap(q, (1.6, -0.9, 1.5), (1.6, 0.10, 1.5), 0.13, 0.12), ell(q, (1.6, 0.30, 1.50), (0.24, 0.30, 0.11)))
            for i, (x, ln, sp) in enumerate(((1.40, 0.78, -0.16), (1.53, 0.90, -0.04), (1.67, 0.86, 0.07), (1.80, 0.68, 0.18))):
                a, b_, c_, e_ = A([x, 0.50, 1.52]), A([x + sp * 0.35, 0.50 + ln * 0.45, 1.64]), A([x + sp * 0.65, 0.50 + ln * 0.80, 1.50]), A([x + sp * 0.75, 0.50 + ln, 1.26])
                d = smin(d, cap(q, a, b_, 0.075, 0.062), 0.04)
                d = smin(d, cap(q, b_, c_, 0.066, 0.050), 0.012)
                d = smin(d, cap(q, c_, e_, 0.053, 0.034), 0.012)
            d = smin(d, cap(q, (1.42, 0.16, 1.48), (1.14, 0.46, 1.44), 0.080, 0.066), 0.05)
            return smin(d, cap(q, (1.14, 0.46, 1.44), (1.16, 0.80, 1.28), 0.066, 0.038), 0.012)
        x0, x1 = sgn(s, 0.95, 2.15)
        hh = part("Hand" + nm, hnd, (x0, -0.95, 1.05), (x1, 1.55, 1.85), hide, lambda v, n: (mix(tone(v, n), lin(dk), ss(0.8, 1.35, v[:, 1]) * 0.7), np.zeros(len(v))), res=0.013, size=None if small else 0.085, depth=0.09, rough=0.005, origin=(1.6 * s, -0.5, 1.5))
        if not small:
            T = S.Tubes()
            for x, ln, sp in ((1.40, 0.78, -0.16), (1.53, 0.90, -0.04), (1.67, 0.86, 0.07), (1.80, 0.68, 0.18)):
                b = A([x + sp * 0.75, 0.50 + ln, 1.27])
                T.horn(A([b, b + [0, 0.07, -0.10], b + [0, 0.06, -0.27]]) * M, 0.040, "#141010", "#7a6a5c", n=16, seg=10)
            T.horn(A([(1.16, 0.80, 1.29), (1.17, 0.88, 1.20), (1.19, 0.90, 1.05)]) * M, 0.042, "#141010", "#7a6a5c", n=16, seg=10)
            T.build("Nails" + nm, horn, parent=hh, origin=(1.6 * s, -0.5, 1.5))
    if small:
        def body(p):
            q = S.mirror(p)
            d = U(0.14, ell(q, (0, 0, 2.45), (0.27, 0.19, 0.36)), ell(q, (0, 0.03, 2.05), (0.25, 0.20, 0.24)), cap(q, (0.08, 0, 2.72), (0.30, 0, 2.66), 0.10, 0.09))
            an = np.arctan2(q[..., 0], q[..., 1])                                                                 # a torn rag round his middle
            rag = smax(np.hypot(q[..., 0] * 0.95, q[..., 1]) - 0.27 - 0.10 * ss(2.4, 1.6, q[..., 2]) - 0.014 * np.sin(an * 9), smax(1.62 + 0.06 * np.sin(an * 9) - q[..., 2], q[..., 2] - 2.58, 0.02), 0.03)
            d = smin(d, rag, 0.02)
            d = smin(d, cap(q, (0.14, 0.0, 1.95), (0.17, 0.10, 1.45), 0.11, 0.075), 0.06)
            d = smin(d, cap(q, (0.17, 0.10, 1.45), (0.17, 0.02, 1.02), 0.075, 0.06), 0.03)
            d = smin(d, ell(q, (0.18, 0.12, 0.99), (0.09, 0.17, 0.065)), 0.04)
            # arms wrapped round himself
            d = smin(d, cap(q, (0.32, 0.0, 2.64), (0.42, 0.16, 2.28), 0.075, 0.065), 0.04)
            return smin(d, cap(q, (0.42, 0.16, 2.28), (0.04, 0.27, 2.38), 0.064, 0.055), 0.03)
        part("Body", body, (-0.6, -0.3, 0.9), (0.6, 0.45, 2.95), hide, lambda v, n: (mix(tone(v, n), mix(flat("#5a4a42", v), lin("#2a2020"), ss(-0.2, 0.5, S.noise3(v * [1, 1, 0.3], 8, 3))), ss(2.62, 2.58, v[:, 2] + 0.05 * np.sin(v[:, 0] * 30)) * ss(1.60, 1.66, v[:, 2] + 0.06 * np.sin(np.arctan2(v[:, 0], v[:, 1]) * 9)) * ss(0.36, 0.33, np.abs(v[:, 0]))), np.zeros(len(v))), res=0.012, rough=0.004, origin=(0, 0, 2.0))
    save("small" if small else "collector")


ALL = dict(norman=norman, ember=ember, gale=gale, volt=volt, noctis=noctis, chronos=chronos, collector=collector, small=lambda: collector(True))

if __name__ == "__main__":
    for w in sys.argv[1:] or ALL:
        ALL[w]()
