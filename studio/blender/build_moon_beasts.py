"""The prisoners of "In This Town, the Moon Is a PRISON".

Run: .venv/bin/python blender/build_moon_beasts.py [nib gulp titan bat crab moth]  -> assets/mb_<name>.glb
nib = crescent class (eats sheep), gulp = half moon class (eats houses), titan = full moon class, bat / crab / moth = numbers three, two, one.
Same rules as build_demon_beasts.py: every moving part is its own object with its pivot at the joint; sculpt space x = side, f = forward, z = up.
The sail wings of the bat, the moth's wings and the crab's castle are made on the page (films/moon-prison/beasts.js).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402
from build_demon_beasts import A, OUT, PI, U, cap, claws, ell, flat, mats, mix, part, rbox, smax, smin, ss  # noqa: E402


def save(name):
    L.export_glb(os.path.join(OUT, "mb_" + name + ".glb"))
    print("exported mb_" + name, flush=True)


def slit(col):
    return L.mat("eye_slit", col, 0.05)


def none(v):
    return np.zeros(len(v))


# ---------------- NIB, crescent class: a round furry gremlin whose whole face is a crescent grin ----------------
def nib():
    hide, horn, tooth = mats()
    eye = slit("#8fe8ff")
    dk, md, lt = "#16284e", "#3f78b8", "#a8dcf4"

    def col(v, n):
        c = mix(flat(md, v), S.lin(dk), ss(0.25, -0.75, v[:, 1] + 0.3 * S.noise3(v, 2, 3)))
        c = mix(c, S.lin(lt), 0.85 * ss(0.45, 0.85, v[:, 1]) * ss(1.45, 0.95, v[:, 2]))
        ins = ss(-0.5, -0.85, n[:, 2]) * ss(0.35, 0.5, v[:, 1]) * ss(1.5, 1.7, v[:, 2])
        return mix(c, S.lin("#3a0c2c"), ins), 0.5 * ss(0.15, 0.5, S.noise3(v, 2.2, 8)) * ss(0.2, -0.3, v[:, 1])
    lip = lambda q: 1.42 + 0.55 * np.clip(q[..., 0], 0, 1.2) ** 1.7                                                       # the grin: up at the corners
    EY = A([0.42, 0.98, 2.32])

    def body(p):
        q = S.mirror(p)
        d = U(0.25, ell(q, (0, 0, 1.75), (1.20, 1.10, 1.15)), ell(q, (0, -0.35, 1.2), (0.95, 0.9, 0.7)))
        d = smin(d, cap(q, (0.72, 0.0, 2.65), (1.18, -0.25, 3.45), 0.30, 0.03), 0.10)                                   # ears
        d = smax(d, -cap(q, (0.80, 0.16, 2.75), (1.12, -0.06, 3.25), 0.15, 0.02), 0.05)
        d = smin(d, cap(q, (0.16, 1.02, 2.62), (0.72, 0.82, 2.86), 0.10, 0.13), 0.08)                                   # cross brows
        d = smax(d, np.minimum(lip(q) - q[..., 2], (q[..., 1] - 0.10) * 0.9), 0.05)
        return smax(d, -(np.linalg.norm(q - EY, axis=-1) - 0.235), 0.02)
    B = part("Body", body, (-1.5, -1.6, 0.3), (1.5, 1.5, 3.7), hide, col, res=0.026, fur=0.045, origin=(0, 0, 1.0), plain=lambda v: ss(0.7, 0.95, v[:, 1]) * 0.7)

    def jaw(p):
        q = S.mirror(p)
        d = ell(q, (0, 0.08, 1.30), (1.02, 1.02, 0.72))
        d = smax(d, q[..., 2] - lip(q) + 0.05, 0.04)
        d = smax(d, -ell(q, (0, 0.25, 1.62), (0.74, 0.62, 0.52)), 0.05)
        return smax(d, 0.05 - q[..., 1], 0.05)

    def cjaw(v, n):
        c, e = col(v, n)
        return mix(c, S.lin("#7a1c4c"), ss(0.2, 0.6, n[:, 2]) * ss(0.86, 0.72, np.linalg.norm(v[:, :2] - [0, 0.2], axis=1))), none(v)
    J = part("Jaw", jaw, (-1.2, -0.1, 0.4), (1.2, 1.3, 2.2), hide, cjaw, res=0.022, fur=0.02, parent=B, origin=(0, 0.10, 1.35))
    for nm, dr, par, o in (("TeethUp", -1, B, (0, 0, 1.0)), ("TeethLow", 1, J, (0, 0.10, 1.35))):
        T = S.Tubes()
        for i in range(6):
            a = 0.10 + i * 0.215 + (0.10 if dr > 0 else 0)
            x, f = 0.98 * math.sin(a), 0.10 + 0.96 * math.cos(a)
            z = 1.42 + 0.55 * x ** 1.7 + (0.03 if dr < 0 else -0.03)
            ln = 0.30 - 0.025 * i
            T.pair([(x, f, z), (x * 1.01, f * 1.01, z + dr * ln * 0.55), (x * 0.97, f * 0.97, z + dr * ln)], 0.085, "#c8c8b8", "#fffdf0", n=12, seg=9)
        T.build(nm, tooth, parent=par, origin=o)
    for s in (1, -1):
        S.eyeball("Eye" + ("L" if s > 0 else "R"), EY * [s, 1, 1], 0.245, (0.30 * s, 1.0, 0.05), eye, parent=B)
    T = S.Tubes()                                                                                                 # the crescent on his forehead
    pts = [(0.52 * math.sin(a), 0.42 - 0.1 * abs(math.sin(a)), 3.30 - 0.46 * math.cos(a)) for a in np.linspace(-2.0, 2.0, 40)]
    T.horn(pts[20:], 0.17, "#d8f4ff", "#ffffff", n=30, seg=12, power=0.8); T.horn(pts[:21][::-1], 0.17, "#d8f4ff", "#ffffff", n=30, seg=12, power=0.8)
    T.build("Moon", L.mat("horn_moon", "#ffffff", 0.3), parent=B, origin=(0, 0, 1.0))
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])

        def arm(p):
            q = p * M
            d = U(0.08, cap(q, (1.0, 0.1, 1.75), (1.55, 0.35, 1.25), 0.24, 0.19), ell(q, (1.62, 0.50, 1.15), (0.24, 0.26, 0.20)))
            for i in range(3):
                d = smin(d, cap(q, (1.50 + 0.13 * i, 0.62, 1.12), (1.47 + 0.16 * i, 0.82, 1.04), 0.085, 0.07), 0.04)
            return d

        def leg(p):
            q = p * M
            return smax(U(0.10, cap(q, (0.50, -0.05, 0.95), (0.58, 0.0, 0.30), 0.38, 0.28), ell(q, (0.60, 0.26, 0.17), (0.34, 0.52, 0.19))), -q[..., 2], 0.03)
        lo, hi = (0.7, -0.2, 0.8), (2.1, 1.0, 2.1)
        a = part("Arm" + nm, arm, tuple(np.minimum(A(lo) * M, A(hi) * M)), tuple(np.maximum(A(lo) * M, A(hi) * M)), hide, col, res=0.022, fur=0.03, parent=B, origin=(1.0 * s, 0.1, 1.75))
        T = S.Tubes(); claws(T, [((1.47 + 0.16 * i) * s, 0.86, 1.03) for i in range(3)], 0.24, 0.06, tip="#e8f8ff"); T.build("Claws" + nm, horn, parent=a, origin=(1.0 * s, 0.1, 1.75))
        lo, hi = (0.05, -0.6, -0.05), (1.1, 0.95, 1.5)
        g = part("Leg" + nm, leg, tuple(np.minimum(A(lo) * M, A(hi) * M)), tuple(np.maximum(A(lo) * M, A(hi) * M)), hide, col, res=0.024, fur=0.03, parent=B, origin=(0.5 * s, 0, 0.95))
        T = S.Tubes(); claws(T, [((0.42 + 0.18 * i) * s, 0.72, 0.13) for i in range(3)], 0.20, 0.065, down=0.2, tip="#e8f8ff"); T.build("Toes" + nm, horn, parent=g, origin=(0.5 * s, 0, 0.95))
    tl = lambda p: U(0.1, cap(p, (0, -0.9, 1.2), (0, -1.7, 1.3), 0.26, 0.20), cap(p, (0, -1.7, 1.3), (0, -2.1, 2.1), 0.20, 0.16), ell(p, (0, -2.05, 2.35), (0.30, 0.30, 0.40)))
    part("Tail1", tl, (-0.5, -2.6, 0.7), (0.5, -0.5, 2.9), hide, col, res=0.026, fur=0.07, parent=B, origin=(0, -0.9, 1.2))
    save("nib")


# ---------------- GULP, half moon class: a mountain of a toad; his upper jaw opens like the lid of a chest ----------------
def gulp():
    hide, horn, tooth = mats()
    eye = slit("#ffb040")
    dk, md, lt = "#3a1c14", "#a8542a", "#e8c08c"

    def col(v, n):
        wart = ss(0.35, 0.6, S.noise3(v, 1.6, 6))
        c = mix(flat(md, v), S.lin(dk), ss(0.4, -0.4, n[:, 2]) * 0 + 0.75 * ss(0.05, 0.5, S.noise3(v, 0.9, 3)))
        c = mix(c, S.lin("#d88838"), 0.8 * wart * ss(0.0, 0.5, n[:, 2]))
        c = mix(c, S.lin(lt), ss(1.55, 1.1, v[:, 2]) * ss(-0.2, 0.6, v[:, 1]))
        ins = ss(-0.45, -0.8, n[:, 2]) * ss(-0.3, 0.1, v[:, 1]) * ss(1.7, 1.95, v[:, 2])
        return mix(c, S.lin("#6a1428"), ins), 0.55 * wart * ss(0.3, 0.8, n[:, 2])
    EY = A([1.05, 1.02, 3.62])
    LZ = lambda q: 2.02 + 0.10 * np.cos(q[..., 0] * 2.2) + 0.10 * np.clip(q[..., 0] - 1.2, 0, 1)

    def body(p):                                                                                                  # lower body with the floor of the mouth
        q = S.mirror(p)
        d = U(0.35, ell(q, (0, -0.35, 1.45), (2.05, 1.95, 1.45)), ell(q, (0, 0.75, 1.25), (1.75, 1.25, 0.95)), ell(q, (1.2, -1.1, 1.0), (0.9, 1.1, 0.95)))
        d = smin(d, ell(q, (0, 1.35, 1.05), (1.25, 0.75, 0.62)), 0.25)                                                 # throat sack
        d = smax(d, np.minimum(q[..., 2] - LZ(q), (q[..., 1] + 0.55) * 0.9), 0.06)
        d = smax(d, -ell(q, (0, 0.75, 2.15), (1.42, 1.18, 0.72)), 0.08)
        return smax(d, -q[..., 2], 0.05)
    B = part("Body", body, (-2.5, -2.6, -0.05), (2.5, 2.4, 3.3), hide, col, res=0.05, size=0.30, depth=0.13, rough=0.02, plain=lambda v: ss(1.6, 1.2, v[:, 2]) * ss(0.3, 0.9, v[:, 1]) * 0.8, origin=(0, 0, 1.0))

    def head(p):                                                                                                  # the lid: upper jaw, eyes and back hump
        q = S.mirror(p)
        d = U(0.30, ell(q, (0, 0.55, 2.35), (1.80, 1.50, 1.02)), ell(q, (0, -0.35, 2.6), (1.45, 0.95, 0.80)))
        d = smin(d, ell(q, EY - [0.0, 0.12, 0.05], (0.56, 0.54, 0.52)), 0.14)
        d = smin(d, cap(q, EY + [-0.42, 0.18, 0.44], EY + [0.36, 0.26, 0.22], 0.15, 0.13), 0.08)                          # angry lids
        d = smax(d, -ell(q, (0.26, 2.02, 2.72), (0.09, 0.16, 0.07)), 0.04)
        d = smax(d, LZ(q) + 0.02 - q[..., 2], 0.06)
        d = smax(d, -ell(q, (0, 0.70, 1.95), (1.42, 1.16, 0.55)), 0.08)
        return smax(d, -(np.linalg.norm(q - EY - [0, 0.10, 0], axis=-1) - 0.40), 0.02)
    H_ = part("Head", head, (-2.2, -1.6, 1.8), (2.2, 2.4, 4.5), hide, col, res=0.045, size=0.26, depth=0.13, rough=0.02, plain=lambda v: 0.6 * ss(1.4, 1.8, v[:, 1]), parent=B, origin=(0, -0.75, 2.05), seed=2)
    for s in (1, -1):
        S.eyeball("Eye" + ("L" if s > 0 else "R"), (EY + [0, 0.10, 0]) * [s, 1, 1], 0.41, (0.28 * s, 1.0, -0.05), eye, parent=H_)
    for nm, dr, par, o in (("TeethUp", -1, H_, (0, -0.75, 2.05)), ("TeethLow", 1, B, (0, 0, 1.0))):
        T = S.Tubes()
        for i in range(9):
            a = 0.09 + i * 0.165 + (0.08 if dr > 0 else 0)
            x, f = 1.58 * math.sin(a), 0.70 + 1.24 * math.cos(a)
            ln = (0.62 if i in (1, 4) else 0.36) * (1.0 if dr < 0 else 0.8)
            T.pair([(x, f, 2.10 - 0.04 * dr), (x * 1.01, f + 0.02, 2.10 + dr * ln * 0.5), (x * 0.96, f - 0.05, 2.10 + dr * ln)], 0.125, "#b8a888", "#fff6dc", n=12, seg=9)
        T.build(nm, tooth, parent=par, origin=o)
    tg = lambda p: smin(ell(p, (0, 0.95, 1.86), (0.72, 1.0, 0.20)), ell(p, (0, 1.75, 1.92), (0.60, 0.40, 0.18)), 0.15) + 0.03 * np.exp(-(p[..., 0] / 0.05) ** 2)
    part("Tongue", tg, (-0.9, -0.2, 1.5), (0.9, 2.4, 2.3), hide, lambda v, n: (flat("#d04868", v), none(v)), res=0.03, rough=0.02, parent=B, origin=(0, 0.1, 1.85))
    T = S.Tubes()                                                                                                 # half moon plates down the back
    for i, (f, z, r) in enumerate(((0.35, 3.42, 0.55), (-0.45, 3.36, 0.80), (-1.35, 2.70, 0.75))):
        par_ = [(0, f + math.cos(a) * r, z - 0.05 + math.sin(a) * r) for a in np.linspace(0, PI, 24)]
        T.horn(par_[:13], 0.20, "#5a2a18", "#ffcf7a", n=20, seg=12, flat=0.45, power=0.3); T.horn(par_[::-1][:13], 0.20, "#5a2a18", "#ffcf7a", n=20, seg=12, flat=0.45, power=0.3)
    T.build("Crest", horn, parent=H_, origin=(0, -0.75, 2.05))
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])

        def arm(p):
            q = p * M
            d = U(0.14, cap(q, (1.65, 0.55, 1.45), (2.30, 0.75, 0.95), 0.48, 0.36), cap(q, (2.30, 0.75, 0.95), (2.20, 1.25, 0.25), 0.36, 0.26))
            for i in range(4):
                a = (i - 1.5) * 0.45
                d = smin(d, U(0.05, cap(q, (2.20, 1.30, 0.18), (2.20 + math.sin(a) * 0.75, 1.30 + math.cos(a) * 0.75, 0.12), 0.17, 0.12), ell(q, (2.20 + math.sin(a) * 0.80, 1.30 + math.cos(a) * 0.80, 0.13), (0.19, 0.19, 0.13))), 0.06)
            return smax(d, -q[..., 2], 0.02)

        def leg(p):
            q = p * M
            d = U(0.16, ell(q, (1.75, -1.15, 1.10), (0.62, 1.05, 0.90)), cap(q, (2.05, -0.55, 0.85), (2.25, -1.45, 0.35), 0.40, 0.28), ell(q, (2.30, -0.75, 0.18), (0.42, 0.95, 0.20)))
            for i in range(3):
                d = smin(d, ell(q, (2.08 + 0.24 * i, 0.12, 0.13), (0.17, 0.34, 0.14)), 0.05)
            return smax(d, -q[..., 2], 0.02)
        for nm2, fn, lo, hi, o in (("Arm", arm, (1.0, 0.0, -0.05), (3.3, 2.5, 2.1), (1.65, 0.5, 1.45)), ("Leg", leg, (0.9, -2.5, -0.05), (3.0, 0.7, 2.2), (1.7, -1.1, 1.2))):
            part(nm2 + nm, fn, tuple(np.minimum(A(lo) * M, A(hi) * M)), tuple(np.maximum(A(lo) * M, A(hi) * M)), hide, col, res=0.042, size=0.24, depth=0.11, parent=B, origin=(o[0] * s, o[1], o[2]), seed=4)
    save("gulp")


# ---------------- TITAN, full moon class: a towering shape with antlers, one full-moon eye and arms down to the ground ----------------
def titan():
    hide, horn, tooth = mats()
    dk, md = "#120a18", "#40223c"

    def col(v, n):
        c = mix(flat(md, v), S.lin(dk), ss(-0.3, 0.4, S.noise3(v * A([1, 1, 0.5]), 0.9, 3)))
        c = mix(c, S.lin("#7a3a4a"), 0.5 * ss(0.3, 0.9, n[:, 1]) * ss(0.1, 0.5, S.noise3(v, 1.7, 9)))
        return c, ss(0.12, 0.5, S.noise3(v * A([1.6, 1.6, 0.6]), 0.9, 12)) * 0.95
    kw = dict(res=0.05, size=lambda v: 0.34 + 0.12 * S.noise3(v, 0.8, 5), depth=0.15, rough=0.05, fur=0.04, ao=((0.08, 0.8), (0.2, 0.7), (0.5, 0.5)))

    def torso(p):
        q = S.mirror(p)
        d = U(0.35, ell(q, (0, 0, 6.6), (1.75, 1.10, 1.45)), ell(q, (0, 0.05, 4.7), (0.95, 0.72, 1.4)), ell(q, (0, 0, 3.4), (1.15, 0.80, 0.75)), ell(q, (1.35, -0.1, 7.3), (0.85, 0.80, 0.70)))
        d = smin(d, cap(q, (0, 0.1, 7.4), (0, 0.65, 8.3), 0.72, 0.52), 0.2)
        for k in range(4):                                                                                       # ribs
            z = 6.5 - 0.48 * k
            d = smin(d, cap(q, (0.12, 1.02 - 0.10 * k, z + 0.10), (1.25 - 0.13 * k, 0.45, z - 0.12), 0.13, 0.08), 0.10)
        return d
    B = part("Body", torso, (-2.6, -1.6, 2.4), (2.6, 1.7, 9.1), hide, col, origin=(0, 0, 3.4), **kw)
    EY = A([0, 1.42, 9.42])

    def head(p):
        q = S.mirror(p)
        d = U(0.22, ell(q, (0, 0.75, 9.05), (0.98, 1.05, 0.95)), cap(q, (0, 1.1, 8.60), (0, 1.90, 8.42), 0.50, 0.34), ell(q, (0.62, 0.7, 8.7), (0.42, 0.62, 0.42)))
        d = smin(d, cap(q, (0.0, 1.62, 10.08), (0.80, 1.20, 9.92), 0.15, 0.20), 0.10)
        d = smin(d, smax(np.abs(np.linalg.norm(q - EY, axis=-1) - 0.62) - 0.09, np.maximum(1.30 - q[..., 1], q[..., 1] - 1.66), 0.05), 0.07)
        d = smax(d, np.minimum(8.30 + 0.05 * np.sin(q[..., 0] * 8) - q[..., 2], (q[..., 1] - 0.75) * 0.9), 0.05)
        return smax(d, -(np.linalg.norm(q - EY, axis=-1) - 0.55), 0.03)
    hk = dict(res=0.032, size=lambda v: 0.20 + 0.06 * S.noise3(v, 1.2, 5), depth=0.12, rough=0.03, plain=lambda v: 0.5 * ss(1.3, 1.8, v[:, 1]))
    H_ = part("Head", head, (-1.4, -0.5, 7.9), (1.4, 2.7, 10.3), hide, col, parent=B, origin=(0, 0.5, 8.4), seed=2, **hk)

    def jaw(p):
        q = S.mirror(p)
        d = U(0.14, cap(q, (0.62, 0.7, 8.18), (0.22, 1.88, 8.00), 0.24, 0.20), cap(q, (0, 0.9, 8.00), (0, 1.88, 7.93), 0.36, 0.24))
        return smax(d, q[..., 2] - 8.22, 0.05)
    J = part("Jaw", jaw, (-1.1, 0.2, 7.5), (1.1, 2.5, 8.7), hide, col, parent=H_, origin=(0, 0.75, 8.35), seed=3, **hk)
    for nm, z0, dr, par, o in (("TeethUp", 8.34, -1, H_, (0, 0.5, 8.4)), ("TeethLow", 8.18, 1, J, (0, 0.75, 8.35))):
        T = S.Tubes()
        for i in range(10):
            a = i / 9
            x, f = 0.10 + 0.55 * a ** 0.8, 2.10 - 1.20 * a ** 1.6
            ln = (0.44 if i in (2, 5) else 0.26)
            T.pair([(x, f, z0), (x, f + 0.02, z0 + dr * ln * 0.5), (x * 0.97, f - 0.04, z0 + dr * ln)], 0.075, "#a89c90", "#fff4e4", n=10, seg=8)
        T.build(nm, tooth, parent=par, origin=o)
    S.eyeball("EyeM", EY, 0.56, (0, 1.0, -0.08), slit("#ff3a28"), parent=H_)
    T = S.Tubes()                                                                                                 # antlers like dead trees
    for a, b_, c, r in (((0.55, 0.45, 9.75), (1.35, 0.25, 10.75), (1.75, 0.55, 12.35), 0.24), ((1.20, 0.30, 10.55), (2.10, 0.35, 10.95), (2.95, 0.75, 11.75), 0.16), ((1.62, 0.42, 11.4), (2.25, 0.35, 12.0), (2.55, 0.70, 12.9), 0.13), ((1.35, 0.28, 10.9), (0.95, 0.65, 11.6), (0.85, 0.95, 12.3), 0.12), ((2.3, 0.45, 11.1), (2.45, 0.8, 11.6), (2.35, 1.0, 12.2), 0.09)):
        T.pair([a, b_, c], r, "#241820", "#c08a78", n=40, seg=14)
    T.build("Antlers", horn, parent=H_, origin=(0, 0.5, 8.4))
    T = S.Tubes()
    for k in range(9):
        z = 8.3 - 0.62 * k
        s_ = 0.75 - 0.05 * k
        f = -0.55 - 0.55 * math.sin(k / 8 * PI)
        T.horn([(0, f + 0.2, z), (0, f - s_ * 0.6, z + s_ * 0.4), (0, f - s_ * 1.3, z + s_ * 0.9)], 0.16, "#1c1218", "#b07a70", n=18, seg=10, flat=0.6)
    T.build("Spines", horn, parent=B, origin=(0, 0, 3.4))
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])
        bd = lambda a, b: (tuple(np.minimum(A(a) * M, A(b) * M)), tuple(np.maximum(A(a) * M, A(b) * M)))
        arm = lambda p: U(0.16, ell(p * M, (1.85, 0, 7.25), (0.68, 0.66, 0.62)), cap(p * M, (1.95, 0, 7.1), (2.45, -0.15, 4.75), 0.46, 0.32))

        def fore(p):
            q = p * M
            d = U(0.14, cap(q, (2.45, -0.15, 4.75), (2.55, 0.35, 2.55), 0.36, 0.30), ell(q, (2.55, 0.45, 2.20), (0.42, 0.30, 0.46)))
            for i in range(4):
                d = smin(d, U(0.04, cap(q, (2.28 + 0.18 * i, 0.55, 1.95), (2.22 + 0.22 * i, 0.72, 1.35), 0.12, 0.10), cap(q, (2.22 + 0.22 * i, 0.72, 1.35), (2.24 + 0.21 * i, 0.70, 0.95), 0.10, 0.07)), 0.05)
            return d
        leg = lambda p: smax(U(0.16, cap(p * M, (0.70, 0, 3.3), (0.95, 0.25, 1.75), 0.60, 0.38), cap(p * M, (0.95, 0.25, 1.75), (0.95, -0.25, 0.35), 0.36, 0.27), ell(p * M, (0.98, 0.15, 0.20), (0.42, 0.75, 0.22))), -p[..., 2], 0.02)
        a = part("Arm" + nm, arm, *bd((1.0, -1.0, 4.2), (3.1, 1.0, 8.1)), hide, col, parent=B, origin=(1.75 * s, 0, 7.2), seed=4, **kw)
        fo = part("Fore" + nm, fore, *bd((1.7, -0.7, 0.6), (3.4, 1.2, 5.3)), hide, col, parent=a, origin=(2.45 * s, -0.15, 4.75), seed=5, **kw)
        T = S.Tubes()
        for i in range(4):
            x = (2.24 + 0.21 * i) * s
            T.horn([(x, 0.70, 1.02), (x, 0.80, 0.65), (x, 0.62, 0.25)], 0.085, "#1c1218", "#e0b8a8", n=16, seg=10)
        T.build("Claws" + nm, horn, parent=fo, origin=(2.45 * s, -0.15, 4.75))
        part("Leg" + nm, leg, *bd((0.0, -0.8, -0.05), (1.8, 1.2, 4.1)), hide, col, parent=B, origin=(0.75 * s, 0, 3.2), seed=6, **kw)
    save("titan")


# ---------------- BAT, number three. The sail wings are made on the page ----------------
def bat():
    hide, horn, tooth = mats()
    eye = slit("#ff5a30")
    dk, md, lt = "#1c1420", "#5a3c44", "#a8806c"

    def col(v, n):
        c = mix(flat(md, v), S.lin(dk), ss(0.2, -0.7, v[:, 1] + 0.3 * S.noise3(v, 1.6, 3)))
        c = mix(c, S.lin(lt), 0.75 * ss(0.35, 0.75, v[:, 1]) * ss(0.4, -0.3, v[:, 2] - 1.4))
        ins = ss(-0.5, -0.9, n[:, 2]) * ss(1.2, 1.4, v[:, 1])
        return mix(c, S.lin("#5a1020"), ins), none(v)

    def body(p):
        q = S.mirror(p)
        d = U(0.28, ell(q, (0, 0.1, 0.2), (0.95, 0.82, 1.15)), ell(q, (0, 0.2, 1.0), (1.05, 0.80, 0.72)), ell(q, (0, -0.15, -0.75), (0.62, 0.55, 0.62)))
        return smin(d, cap(q, (0.62, 0.05, 1.25), (1.05, -0.05, 1.25), 0.36, 0.28), 0.15)
    B = part("Body", body, (-1.5, -1.2, -1.6), (1.5, 1.3, 2.0), hide, col, res=0.030, fur=0.075, origin=(0, 0, 0))
    EY = A([0.42, 1.10, 2.35])

    def head(p):
        q = S.mirror(p)
        d = U(0.16, ell(q, (0, 0.50, 2.15), (0.85, 0.82, 0.72)), ell(q, (0, 1.20, 1.95), (0.44, 0.42, 0.34)), ell(q, (0.55, 0.65, 1.85), (0.36, 0.45, 0.32)))
        d = smin(d, U(0.04, ell(q, (0.12, 1.60, 2.12), (0.13, 0.10, 0.12)), cap(q, (0, 1.52, 2.18), (0, 1.38, 2.62), 0.10, 0.03)), 0.05)      # leaf nose
        d = smin(d, cap(q, (0.14, 1.22, 2.66), (0.72, 0.92, 2.74), 0.11, 0.13), 0.08)
        ear = smax(smin(ell(q, (0.98, 0.25, 2.98), (0.60, 0.20, 0.80)), cap(q, (1.15, 0.22, 3.2), (1.62, 0.05, 4.30), 0.36, 0.02), 0.22), -smin(ell(q, (1.0, 0.44, 2.98), (0.44, 0.18, 0.62)), cap(q, (1.15, 0.42, 3.2), (1.50, 0.24, 3.95), 0.22, 0.03), 0.15), 0.05)
        d = smin(d, ear, 0.08)
        d = smax(d, np.minimum(1.76 + 0.10 * q[..., 0] - q[..., 2], (q[..., 1] - 0.55) * 0.9), 0.05)
        return smax(d, -(np.linalg.norm(q - EY, axis=-1) - 0.20), 0.02)
    H_ = part("Head", head, (-1.9, -0.5, 1.4), (1.9, 1.9, 4.6), hide, col, res=0.026, fur=0.04, plain=lambda v: np.maximum(ss(1.0, 1.3, v[:, 1]), ss(2.8, 3.0, v[:, 2])), parent=B, origin=(0, 0.35, 1.6), seed=2)
    jaw = lambda p: smax(U(0.10, cap(S.mirror(p), (0.50, 0.55, 1.68), (0.16, 1.42, 1.62), 0.18, 0.15), cap(S.mirror(p), (0, 0.7, 1.58), (0, 1.42, 1.58), 0.26, 0.17)), p[..., 2] - 1.74, 0.04)
    J = part("Jaw", jaw, (-0.9, 0.2, 1.1), (0.9, 1.8, 2.0), hide, col, res=0.020, fur=0.02, parent=H_, origin=(0, 0.55, 1.70), seed=3)
    for nm, z0, dr, par, o in (("TeethUp", 1.84, -1, H_, (0, 0.35, 1.6)), ("TeethLow", 1.68, 1, J, (0, 0.55, 1.70))):
        T = S.Tubes()
        for i in range(6):
            x, f = 0.09 + 0.085 * i, 1.55 - 0.02 * i - 0.022 * i * i
            ln = 0.52 if i == 1 and dr < 0 else 0.20
            T.pair([(x, f, z0), (x, f + 0.02, z0 + dr * ln * 0.5), (x, f - 0.03, z0 + dr * ln)], 0.055, "#c0b4a4", "#fffaf0", n=12, seg=8)
        T.build(nm, tooth, parent=par, origin=o)
    for s in (1, -1):
        S.eyeball("Eye" + ("L" if s > 0 else "R"), EY * [s, 1, 1], 0.21, (0.35 * s, 1.0, 0.0), eye, parent=H_)
    for s, nm in ((1, "L"), (-1, "R")):                                                                              # legs with grabbing claws, hanging down
        M = A([s, 1, 1])

        def leg(p):
            q = p * M
            d = U(0.08, cap(q, (0.40, 0.0, -1.0), (0.62, 0.15, -1.75), 0.27, 0.17), cap(q, (0.62, 0.15, -1.75), (0.62, 0.05, -2.45), 0.16, 0.13))
            for f, x in ((0.55, -0.24), (0.62, 0.0), (0.55, 0.24), (-0.45, 0.0)):
                d = smin(d, cap(q, (0.62, 0.05, -2.45), (0.62 + x, 0.05 + f * 0.8, -2.72), 0.13, 0.09), 0.05)
            return d
        lo, hi = A([0.0, -0.8, -3.1]) * M, A([1.3, 1.1, -0.6]) * M
        g = part("Leg" + nm, leg, tuple(np.minimum(lo, hi)), tuple(np.maximum(lo, hi)), hide, col, res=0.026, fur=0.02, parent=B, origin=(0.42 * s, 0, -1.0))
        T = S.Tubes()
        for f, x in ((0.55, -0.24), (0.62, 0.0), (0.55, 0.24), (-0.45, 0.0)):
            q = A([(0.62 + x) * s, 0.05 + f * 0.8, -2.72])
            T.horn([q, q + [0, f * 0.35, -0.18], q + [0, f * 0.30, -0.55]], 0.085, "#18121a", "#d8c8b8", n=14, seg=9)
        T.build("Claws" + nm, horn, parent=g, origin=(0.42 * s, 0, -1.0))
    save("bat")


# ---------------- CRAB, number two: shell, eyes on stalks, claws and one leg that the page copies eight times ----------------
def crab():
    hide, horn, tooth = mats()
    dk, md, lt, sn = "#5a1a1c", "#c8482c", "#f09a5a", "#e8d0a8"

    def col(v, n):
        c = mix(flat(md, v), S.lin(dk), 0.8 * ss(0.0, 0.5, S.noise3(v, 0.9, 3)))
        c = mix(c, S.lin(lt), 0.6 * ss(0.5, 0.95, n[:, 2]) * ss(0.0, 0.4, S.noise3(v, 1.8, 7)))
        c = mix(c, S.lin(sn), 0.85 * ss(-0.1, -0.6, n[:, 2]))
        moss = ss(0.35, 0.6, S.noise3(v, 1.3, 14)) * ss(0.55, 0.85, n[:, 2])
        return mix(c, S.lin("#4c6a3a"), 0.85 * moss), none(v)

    def shell(p):
        q = S.mirror(p)
        d = U(0.30, ell(q, (0, 0, 2.6), (3.0, 2.2, 1.05)), ell(q, (0, 0.9, 2.45), (2.3, 1.5, 0.80)))
        d = smax(d, -(q[..., 2] - 1.72), 0.15)
        for k in range(7):                                                                                       # spikes round the rim
            a = -0.9 + k * 0.42
            c = A([2.85 * math.cos(a), 2.05 * math.sin(a) + 0.25, 2.45])
            d = smin(d, cap(q, c, c * [1.17, 1.17, 1.06], 0.24, 0.05), 0.12)
        d = d + 0.05 * np.exp(-((np.abs(q[..., 0]) - 1.2 - 0.25 * q[..., 1]) / 0.09) ** 2) * ss(2.8, 3.1, q[..., 2])
        d = smin(d, U(0.08, cap(q, (0.20, 2.25, 2.18), (0.62, 2.28, 1.95), 0.17, 0.12), cap(q, (0.16, 2.30, 1.95), (0.30, 2.36, 1.62), 0.12, 0.09)), 0.08)   # mouth parts
        return smin(d, cap(q, (0.62, 1.95, 2.75), (0.72, 2.25, 3.15), 0.24, 0.20), 0.10)
    B = part("Body", shell, (-3.9, -3.1, 1.3), (3.9, 3.2, 3.9), hide, col, res=0.055, size=0.34, depth=0.09, rough=0.03, origin=(0, 0, 2.4), plain=lambda v: ss(1.4, 1.8, v[:, 1]) * 0.7)
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])
        st = lambda p: U(0.05, cap(p * M, (0.72, 2.25, 3.10), (0.85, 2.45, 4.05), 0.17, 0.15), smax(ell(p * M, (0.86, 2.48, 4.35), (0.40, 0.40, 0.42)), -(np.linalg.norm(p * M - A([0.86, 2.62, 4.38]), axis=-1) - 0.33), 0.02))
        lo, hi = A([0.2, 1.8, 2.8]) * M, A([1.5, 3.1, 5.0]) * M
        e = part("Stalk" + nm, st, tuple(np.minimum(lo, hi)), tuple(np.maximum(lo, hi)), hide, col, res=0.026, size=0.14, depth=0.10, parent=B, origin=(0.72 * s, 2.2, 3.05))
        S.eyeball("Eye" + nm, (0.86 * s, 2.62, 4.38), 0.335, (0.15 * s, 1.0, -0.05), slit("#ffe040"), parent=e)

        def arm(p):
            q = p * M
            return U(0.14, cap(q, (2.35, 1.35, 2.30), (3.55, 2.35, 2.10), 0.42, 0.46), ell(q, (3.55, 2.35, 2.15), (0.60, 0.60, 0.58)))

        def claw(p):
            q = p * M
            d = U(0.14, ell(q, (3.40, 3.55, 2.35), (0.95, 1.20, 0.80)), cap(q, (3.75, 4.3, 2.35), (3.05, 5.85, 2.40), 0.46, 0.07))
            return smax(d, -ell(q, (2.95, 4.80, 2.35), (0.42, 0.95, 0.62)), 0.06)

        def pinch(p):
            q = p * M
            return U(0.08, cap(q, (2.75, 3.95, 2.38), (2.45, 4.75, 2.40), 0.38, 0.30), cap(q, (2.45, 4.75, 2.40), (2.85, 5.75, 2.42), 0.30, 0.06))
        bx = lambda lo, hi: (tuple(np.minimum(A(lo) * M, A(hi) * M)), tuple(np.maximum(A(lo) * M, A(hi) * M)))
        kw = dict(res=0.045, size=0.28, depth=0.10, rough=0.02)
        a = part("Arm" + nm, arm, *bx((1.6, 0.6, 1.3), (4.5, 3.3, 3.1)), hide, col, parent=B, origin=(2.35 * s, 1.35, 2.30), seed=4, **kw)
        c = part("Claw" + nm, claw, *bx((2.1, 2.0, 1.2), (4.8, 6.3, 3.5)), hide, col, parent=a, origin=(3.50 * s, 2.45, 2.15), seed=5, **kw)
        part("Pinch" + nm, pinch, *bx((1.8, 3.2, 1.6), (3.5, 6.1, 3.2)), hide, col, parent=c, origin=(2.80 * s, 3.90, 2.38), seed=6, **kw)
        T = S.Tubes()
        for k in range(5):
            T.horn([((3.15 - 0.05 * k) * s, 4.35 + 0.28 * k, 2.38), ((2.98 - 0.05 * k) * s, 4.37 + 0.28 * k, 2.38), ((2.85 - 0.04 * k) * s, 4.40 + 0.28 * k, 2.38)], 0.13, sn, "#fff8e8", n=10, seg=8)
        T.build("ClawTeeth" + nm, tooth, parent=c, origin=(3.50 * s, 2.45, 2.15))
    # one leg, along +x from its hip at the origin: LegA (hip to knee) > LegB (knee to the pointed foot)
    la = lambda p: U(0.12, cap(p, (0, 0, 0), (1.75, 0, 0.95), 0.36, 0.30), ell(p, (1.75, 0, 0.95), (0.38, 0.36, 0.38)))
    lb = lambda p: U(0.12, cap(p, (1.75, 0, 0.95), (2.75, 0, -0.65), 0.30, 0.24), cap(p, (2.75, 0, -0.65), (2.95, 0, -2.35), 0.23, 0.05))
    a = part("LegA", la, (-0.5, -0.6, -0.6), (2.4, 0.6, 1.6), hide, col, res=0.04, size=0.24, depth=0.10, rough=0.02, origin=(0, 0, 0))
    b_ = part("LegB", lb, (1.2, -0.6, -2.6), (3.4, 0.6, 1.6), hide, col, res=0.04, size=0.24, depth=0.10, rough=0.02, parent=a, origin=(1.75, 0, 0.95), seed=2)
    T = S.Tubes()
    for k in range(4):
        T.horn([(2.10 + 0.24 * k, 0, 0.75 - 0.42 * k), (2.42 + 0.24 * k, 0, 0.92 - 0.42 * k), (2.60 + 0.24 * k, 0, 1.12 - 0.42 * k)], 0.10, dk, sn, n=10, seg=8)
    T.build("LegSpikes", horn, parent=b_, origin=(1.75, 0, 0.95))
    save("crab")


# ---------------- MOTH, number one: snow-white fur, big dark kind eyes, feathered antennae. Wings on the page ----------------
def moth():
    hide, horn, tooth = mats()

    def col(v, n):
        c = mix(flat("#f4f2fa", v), S.lin("#a8b4dc"), 0.8 * ss(0.0, -0.8, n[:, 2]))
        f = v[:, 1]
        band = ss(0.25, 0.0, np.abs(((f + 0.2) * 1.25) % 1 - 0.5)) * ss(-0.7, -1.0, f)
        c = mix(c, S.lin("#7c8cc8"), 0.75 * band)
        return c, 0.0 * f

    def body(p):
        q = S.mirror(p)
        d = U(0.30, ell(q, (0, 0.2, 0), (0.98, 1.10, 0.92)), cap(q, (0, -0.6, -0.05), (0, -3.3, -0.35), 0.78, 0.26))
        return d + 0.035 * np.cos((q[..., 1] + 0.2) * 1.25 * 2 * PI) * ss(-0.7, -1.0, q[..., 1])
    B = part("Body", body, (-1.4, -4.0, -1.4), (1.4, 1.7, 1.4), hide, col, res=0.036, fur=0.085, origin=(0, 0, 0))
    head = lambda p: smin(ell(p, (0, 1.55, 0.15), (0.80, 0.68, 0.70)), ell(p, (0, 2.10, -0.02), (0.30, 0.22, 0.24)), 0.15)
    H_ = part("Head", head, (-1.1, 0.6, -0.8), (1.1, 2.5, 1.1), hide, col, res=0.026, fur=0.055, plain=lambda v: 0.6 * ss(1.9, 2.1, v[:, 1]), parent=B, origin=(0, 1.0, 0.05), seed=2)
    T = S.Tubes()                                                                                                 # fluffy collar
    rn = np.random.default_rng(3)
    for i in range(330):
        a, f = rn.uniform(0, 2 * PI), rn.uniform(0.35, 1.15)
        d = A([math.cos(a), 0, math.sin(a)])
        b_ = d * (0.86 - 0.22 * ss(0.7, 1.2, f)) + [0, f, 0]
        ln = rn.uniform(0.40, 0.70)
        T.horn([b_ * [0.92, 1, 0.92], b_ + d * ln * 0.45 + [0, 0.05, 0], b_ + d * ln * 0.75 + [0, -ln * 0.55, 0]], 0.10, "#d8dcf0", "#ffffff", n=9, seg=6, flat=0.6)
    T.build("Collar", hide, parent=B, origin=(0, 0, 0))
    for s in (1, -1):
        dome = lambda p, s=s: ell(p, (0.55 * s, 1.80, 0.28), (0.34, 0.36, 0.42))
        lo, hi = A([0.1 * s, 1.2, -0.3]), A([1.1 * s, 2.4, 0.9])
        part("Dome" + ("L" if s > 0 else "R"), dome, tuple(np.minimum(lo, hi)), tuple(np.maximum(lo, hi)), L.mat("tooth_eye", "#ffffff", 0.05), lambda v, n: (mix(flat("#0c1020", v), S.lin("#3458a8"), 0.7 * ss(0.3, -0.6, n[:, 2])), none(v)), res=0.022, parent=H_, origin=(0, 1.0, 0.05))
        T = S.Tubes()
        P = np.array([(0.22, 1.95, 0.72), (0.70, 2.25, 1.55), (1.45, 2.15, 2.15), (2.25, 1.70, 2.25)]) * [s, 1, 1]
        T.horn(P, 0.075, "#8c98c8", "#dfe6ff", n=40, seg=8, power=0.5)
        u = np.linspace(0.12, 0.98, 26)
        k = np.linspace(0, 1, 4)
        c = np.stack([np.interp(u, k, P[:, i]) for i in range(3)], -1)
        for i, p in enumerate(c):                                                                                 # comb of fine feathers
            ln = 0.62 * math.sin(PI * (0.12 + 0.82 * u[i])) + 0.08
            for q in (1, -1):
                e = A([0.35 * s * ln, -0.25 * ln, 0]) + A([0, 0.25, 1.0]) * q * ln
                T.horn([p, p + e * 0.6, p + e + A([0.12 * s, 0, 0])], 0.030, "#a8b4e0", "#ffffff", n=7, seg=5)
        T.build("Antenna" + ("L" if s > 0 else "R"), hide, parent=H_, origin=(0.22 * s, 1.95, 0.72))
    for s, nm in ((1, "L"), (-1, "R")):
        for j in range(3):
            T = S.Tubes()
            f = 0.75 - 0.55 * j
            a = A([0.55 * s, f, -0.55])
            T.horn([a, a + [0.75 * s, 0.25 - 0.2 * j, -0.25], a + [0.95 * s, 0.35 - 0.35 * j, -1.05], a + [1.15 * s, 0.55 - 0.5 * j, -1.45]], 0.15, "#c8d0ec", "#8c98c8", n=24, seg=10, power=0.5)
            T.build(f"Leg{nm}{j}", hide, parent=B, origin=tuple(a))
    save("moth")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["nib", "gulp", "titan", "bat", "crab", "moth"]:
        globals()[w]()
