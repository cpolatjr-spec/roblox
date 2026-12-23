"""The creatures of "In This Town, We Can Never STOP": the giant turtles, the monster and the monkey.

Run: .venv/bin/python blender/build_turtle_beasts.py [turtle turtlelo monster tooth monkey]
tw_turtle.glb   TurtleSkull (neck runs back to f = -4) > DragonJaw; TurtleLeg (pivot at the shoulder, foot at z = -3); TurtleTail
tw_turtlelo.glb the same in a lighter mesh, for the eleven other turtles
tw_monster.glb  MTorso > MHead > DragonJaw, MArmL/R > MForeL/R, MThighL/R > MShinL/R. Stands about 8 high: a starved, bald thing; the
                shells it wears are added in the page (films/walking-town/beasts.js)
tw_tooth.glb    one tooth of the monster, 3 long, root up
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def mix(a, b, k):
    k = np.clip(np.asarray(k, float), 0, 1)
    return a * (1 - k[:, None]) + b * k[:, None]


def hide(name, field, lo, hi, colour, res, size=None, bump=0.15, seed=1, mat="beast_hide", groove=0.35, grain=30, keep=None, **k):
    """Sculpted skin. size(v) = scale width (None = smooth skin with fine wrinkles). colour(v, n) -> rgb, inside 0..1 (mouth: no scales)."""
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v)
    ao = S.cavity(field, v, n)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    c, ins = colour(v, n)
    if size is not None:
        sz = size(v)
        e, rn, ctr = S.scales(v, sz, seed)
        plate = S.ss(0.0, 0.24, e)
        sm = keep(v) if keep else 1.0
        h = sz * sm * (bump * plate + 0.04 * (rn - 0.5) * plate)
        v2 = v + n * (h * (1 - ins))[:, None]
        c = c * ((groove + (1 - groove) * plate) * (1 - ins) + ins)[:, None] * (1 + 0.35 * (rn - 0.5) * (1 - ins))[:, None]
    else:
        w = S.noise3(v * [1, 1, 2.6], 9, 5) * 0.6 + S.noise3(v, 26, 6) * 0.4
        v2 = v + n * (bump * w * (1 - ins))[:, None]
        c = c * (1 + 0.20 * w * (1 - ins))[:, None]
    c = c * ao[:, None] * (1 + 0.10 * S.noise3(v, grain, 9))[:, None]
    print(name, len(v))
    return S.add_mesh(name, v2, f, L.mat(mat, "#ffffff", 0.5), c, normals=S.mesh_normals(v2, f), **k)


# ---------- turtle ----------
TEYE, TR = np.array([0.63, 0.60, 0.30]), 0.36


def turtle(lo=False):
    """Pebble: a gentle old giant. Broad head, beak with a hint of a smile, big round eyes under heavy brows."""
    L.reset()
    q_ = 2.1 if lo else 1.0

    def lipz(f):
        return -0.26 + 0.10 * S.ss(0.9, -0.1, f) + 0.05 * S.ss(1.2, 1.7, f)

    def skull(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0.02, 0.16), (0.98, 1.06, 0.78))
        d = S.smin(d, S.ell(q, (0, 0.80, -0.02), (0.62, 0.66, 0.50)), 0.28)
        d = S.smin(d, S.ell(q, (0, 1.28, -0.06), (0.30, 0.26, 0.40)), 0.16)
        d = S.smin(d, S.ell(q, (0.62, -0.10, -0.06), (0.42, 0.62, 0.42)), 0.2)                     # cheeks
        d = S.smin(d, S.cap(q, (0, -0.5, 0.0), (0, -4.2, -0.35), 0.66, 0.92), 0.35)                # neck
        d = S.smin(d, S.cap(q, (0.36, 0.92, 0.64), (0.92, 0.40, 0.66), 0.09, 0.12), 0.12)          # brow
        d = S.smax(d, -S.ell(q, (0.12, 1.48, 0.16), (0.05, 0.10, 0.045)), 0.03)
        rr = np.linalg.norm(q - TEYE, axis=-1)
        d = S.smin(d, rr - (TR + 0.055), 0.07)
        al = np.hypot((f - TEYE[1] - 0.05) / 0.345, (z - TEYE[2]) / 0.31)
        d = S.smax(d, np.minimum((1 - al) * 0.10, (s - TEYE[0]) * 0.8 + 0.05), 0.02)
        d = np.maximum(d, -(rr - TR - 0.004))
        return S.smax(d, np.minimum(lipz(f) - z, (f + 0.12) * 0.8), 0.05)

    def jaw(p):
        q = S.mirror(p)
        f, z = q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0.52, -0.38), (0.68, 0.94, 0.28))
        d = S.smin(d, S.ell(q, (0.50, 0.02, -0.34), (0.30, 0.44, 0.24)), 0.12)
        d = S.smax(d, -S.ell(q, (0, 0.52, -0.17), (0.52, 0.80, 0.22)), 0.05)
        return S.smax(d, z - lipz(f) + 0.02, 0.04)

    gr, dk, yl, cr, inn = [S.lin(c) for c in ("#5f9a72", "#2c5a50", "#e0b850", "#cfd9a0", "#c8606a")]

    def cs(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        c = mix(np.tile(gr, (len(v), 1)), dk, S.ss(0.25, 0.75, z + 0.2 * S.noise3(v, 1.6, 3)) * 0.75)
        c = mix(c, cr, S.ss(0.05, -0.35, z + 0.10 * f * (f < 0)) * 0.9)
        for a in (0.0, 0.26, 0.52):                                                              # yellow stripes along the neck, from behind the eye
            zz = 0.46 - a - 0.05 * (f + 0.2) * (f < 0)
            c = mix(c, yl, 0.85 * np.exp(-((z - zz - 0.05 * np.sin(f * 2 + a * 9)) / 0.055) ** 2) * S.ss(0.30, 0.05, f) * (s > 0.35))
        c = mix(c, S.lin("#c9b478"), S.ss(1.0, 1.25, f) * 0.85)                                 # horn of the beak
        c = mix(c, S.lin("#0c1412"), S.ss(0.05, 0.0, np.linalg.norm(np.c_[s, f, z] - TEYE, axis=1) - TR - 0.012))
        ins = S.ss(-0.5, -0.85, n[:, 2]) * S.ss(-0.1, 0.05, f) * (z < 0)
        return mix(c, inn, ins), ins

    def cj(v, n):
        f, z = v[:, 1], v[:, 2]
        c = mix(np.tile(cr, (len(v), 1)), S.lin("#c9b478"), S.ss(0.95, 1.2, f) * 0.8)
        ins = S.ss(0.3, 0.65, n[:, 2])
        return mix(c, inn, ins), ins

    ke = lambda v: np.clip((np.linalg.norm(S.mirror(v) - TEYE, axis=1) - TR) / 0.12, 0.05, 1)
    head = hide("TurtleSkull", skull, (-1.4, -4.6, -1.4), (1.4, 1.95, 1.05), cs, 0.026 * q_, lambda v: 0.14 + 0.10 * S.ss(0.6, -1.6, v[:, 1]), keep=ke)
    jw = hide("DragonJaw", jaw, (-1.0, -0.6, -0.8), (1.0, 1.8, 0.1), cj, 0.024 * q_, lambda v: 0.16 + 0 * v[:, 0], bump=0.08, seed=2, parent=head, origin=(0, -0.1, -0.24))
    v, f = S.polygonise(lambda p: S.ell(p, (0, 0.50, -0.30), (0.36, 0.62, 0.10)), (-0.5, -0.2, -0.5), (0.5, 1.35, -0.1), 0.04)
    S.add_mesh("TurtleTongue", v, f[:, ::-1], L.mat("beast_flesh", "#ffffff", 0.3), np.tile(S.lin("#e08088"), (len(v), 1)), parent=jw, origin=(0, -0.1, -0.24))
    for s in (1, -1):
        S.eyeball(f"TurtleEye{'L' if s > 0 else 'R'}", TEYE * [s, 1, 1], TR, (0.72 * s, 0.70, 0.0), L.mat("eye_slit", "#ffffff", 0.05), parent=head)

    def leg(p):
        d = S.cap(p, (0, 0, 0.0), (0, 0.06, -2.4), 0.74, 0.60)
        d = S.smin(d, S.ell(p, (0, 0, -0.1), (0.86, 0.90, 0.80)), 0.3)
        d = S.smin(d, S.ell(p, (0, 0.10, -2.62), (0.76, 0.84, 0.46)), 0.2)
        for i in range(5):                                                                        # toes
            a = (i - 2) * 0.44
            d = S.smin(d, S.ell(p, (np.sin(a) * 0.72, 0.14 + np.cos(a) * 0.72, -2.78), (0.20, 0.22, 0.24)), 0.08)
        for z in (-0.95, -1.35, -1.75):                                                           # folds of old skin
            d = S.smax(d, -(np.hypot(np.linalg.norm(p[..., :2] - [0, 0.04], axis=-1) - 0.80, p[..., 2] - z) - 0.06), 0.08)
        return S.smax(d, -3.0 - p[..., 2], 0.05)
    leg_o = hide("TurtleLeg", leg, (-1.1, -1.1, -3.1), (1.1, 1.3, 1.0),
                 lambda v, n: (mix(mix(np.tile(gr, (len(v), 1)), dk, S.ss(-0.2, 0.8, S.noise3(v, 1.7, 8)) * 0.6), yl, 0.5 * S.ss(0.45, 0.7, S.noise3(v, 1.3, 12))), 0 * v[:, 0]),
                 0.030 * q_, lambda v: 0.17 + 0.12 * S.ss(-0.4, -2.0, v[:, 2]) * S.ss(-2.6, -2.2, v[:, 2]), bump=0.17, seed=4)
    T = S.Tubes()
    for i in range(5):
        a = (i - 2) * 0.44
        d = np.array([np.sin(a), np.cos(a), 0])
        b0 = np.array([0, 0.14, -2.80]) + d * 0.84
        T.horn([b0, b0 + d * 0.14 + [0, 0, -0.02], b0 + d * 0.24 + [0, 0, -0.17]], 0.15, "#8a7448", "#e8dcae", n=14, seg=12, power=0.6)
    T.build("TurtleNails", L.mat("horn_dark", "#ffffff", 0.4), parent=leg_o)
    hide("TurtleTail", lambda p: S.smin(S.cap(p, (0, 0, 0), (0, -1.0, -0.25), 0.42, 0.24), S.cap(p, (0, -1.0, -0.25), (0, -1.9, -0.15), 0.24, 0.05), 0.1), (-0.6, -2.2, -0.7), (0.6, 0.6, 0.6),
         lambda v, n: (mix(np.tile(gr, (len(v), 1)), dk, S.ss(-0.1, 0.3, v[:, 2])), 0 * v[:, 0]), 0.04 * q_, lambda v: 0.15 + 0 * v[:, 0])
    L.export_glb(os.path.join(OUT, "tw_turtlelo.glb" if lo else "tw_turtle.glb"))


# ---------- the monster ----------
MEYE, MR = np.array([0.50, 0.80, 0.18]), 0.31


def monster():
    """What is under the shells: starved and bald, all ribs and elbows, a much too wide mouth, eyes that have not slept for a hundred years."""
    L.reset()
    pale, dark, pink, blue = [S.lin(c) for c in ("#b8adc0", "#57486c", "#c07a8e", "#6f7fb0")]

    def skin(v, n, k=0.0):
        c = mix(np.tile(pale, (len(v), 1)), dark, S.ss(-0.1, 0.75, S.noise3(v, 1.3, 3)) * 0.55 + k)
        c = mix(c, blue, 0.5 * S.ss(0.55, 0.80, 1 - np.abs(S.noise3(v, 2.4, 14)) * 4))                # veins
        return c

    def lipz(f, s):
        return -0.40 + 0.16 * S.ss(0.1, 0.8, s) - 0.05 * f

    def skull(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, -0.02, 0.42), (0.98, 1.02, 0.86))                                       # big bald dome
        d = S.smin(d, S.ell(q, (0, 0.62, -0.10), (0.66, 0.52, 0.52)), 0.22)
        d = S.smin(d, S.cap(q, (0.62, 0.55, -0.12), (0.88, -0.05, -0.02), 0.13, 0.14), 0.10)       # cheekbone
        d = S.smin(d, S.cap(q, (0.10, 1.00, 0.42), (0.78, 0.70, 0.62), 0.10, 0.13), 0.09)          # brow
        d = S.smin(d, S.ell(q, (0, 1.10, 0.02), (0.14, 0.16, 0.13)), 0.06)                        # flat nose
        d = S.smax(d, -S.ell(q, (0.07, 1.24, -0.01), (0.035, 0.06, 0.05)), 0.02)
        d = S.smax(d, -S.ell(q, (0.66, 0.52, -0.42), (0.20, 0.40, 0.15)), 0.14)                   # hollow cheeks
        ear = S.ell(q, (1.02, -0.12, 0.26), (0.10, 0.20, 0.26))
        d = S.smin(d, S.smax(ear, -S.ell(q, (1.11, -0.04, 0.27), (0.08, 0.12, 0.17)), 0.02), 0.05)
        d = S.smin(d, S.cap(q, (0, -0.35, -0.1), (0, -0.75, -1.05), 0.40, 0.36), 0.2)             # thin neck
        rr = np.linalg.norm(q - MEYE, axis=-1)
        d = S.smax(d, -S.ell(q, (0.52, 0.98, 0.17), (0.36, 0.30, 0.31)), 0.08)
        d = S.smin(d, rr - (MR + 0.03), 0.04)
        d = S.smax(d, np.minimum((1 - np.hypot((s - MEYE[0]) / 0.27, (z - MEYE[2]) / 0.24)) * 0.1, (f - MEYE[1]) * 0.8), 0.015)
        d = np.maximum(d, -(rr - MR - 0.004))
        return S.smax(d, np.minimum(lipz(f, s) - z, (f + 0.10) * 0.8), 0.04)

    def jaw(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.cap(q, (0.74, 0.05, -0.42), (0.30, 0.92, -0.62), 0.17, 0.15)
        d = S.smin(d, S.cap(q, (0.30, 0.92, -0.62), (0, 1.00, -0.62), 0.15, 0.17), 0.08)
        d = S.smin(d, S.ell(q, (0, 0.45, -0.76), (0.52, 0.56, 0.12)), 0.1)
        return S.smax(d, z - lipz(f, s) + 0.03, 0.03)

    def ch(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        c = skin(v, n)
        r = np.linalg.norm(np.c_[s, f, z] - MEYE, axis=1) - MR
        c = mix(c, S.lin("#5a2848"), S.ss(0.26, 0.03, r) * 0.85)                                  # dark rings under the eyes
        c = mix(c, S.lin("#08060c"), S.ss(0.05, 0.0, r - 0.01))
        ins = S.ss(-0.4, -0.8, n[:, 2]) * S.ss(-0.1, 0.05, f) * S.ss(-0.1, -0.3, z)
        return mix(c, S.lin("#4a1020"), ins), ins

    def cj(v, n):
        ins = S.ss(0.35, 0.7, n[:, 2])
        return mix(skin(v, n), S.lin("#6a1a2c"), ins), ins

    def torso(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0.02, 2.00), (0.98, 0.66, 1.05))                                         # rib cage
        d = S.smin(d, S.cap(q, (0, -0.05, 1.1), (0, -0.05, 0.1), 0.44, 0.50), 0.25)               # hollow waist
        d = S.smin(d, S.ell(q, (0, 0.14, 0.52), (0.46, 0.44, 0.42)), 0.12)                        # little belly
        d = S.smin(d, S.ell(q, (0.42, -0.05, 0.0), (0.36, 0.40, 0.36)), 0.12)
        d = S.smin(d, S.cap(q, (0.12, 0.42, 2.86), (1.16, 0.02, 2.92), 0.10, 0.13), 0.08)          # collar bones
        d = S.smin(d, S.ell(q, (1.14, -0.02, 2.78), (0.32, 0.32, 0.32)), 0.12)
        d = S.smin(d, S.cap(q, (0, -0.30, 2.85), (0, -0.12, 3.3), 0.34, 0.34), 0.15)
        for i in range(6):
            zz = 1.28 + 0.24 * i
            band = np.abs(z - zz - 0.20 * f + 0.10 * s) - 0.055
            d = S.smin(d, S.smax(S.ell(q, (0, 0.02, 2.00), (1.03, 0.71, 1.10)), band, 0.05), 0.05)
        for i in range(10):                                                                        # spine
            d = S.smin(d, S.ell(q, (0, -0.62 + 0.20 * (abs(i - 6) / 6) ** 2, 0.2 + 0.29 * i), (0.10, 0.13, 0.10)), 0.05)
        return d
    tor = hide("MTorso", torso, (-1.7, -1.1, -0.6), (1.7, 1.0, 3.7), lambda v, n: (skin(v, n), 0 * v[:, 0]), 0.028, bump=0.018, mat="beast_skin")
    head = hide("MHead", lambda p: skull(p - np.array([0, 0.35, 4.15])), (-1.4, -1.0, 2.8), (1.4, 1.9, 5.6), lambda v, n: ch(v - [0, 0.35, 4.15], n), 0.024, bump=0.012, mat="beast_skin", parent=tor, origin=(0, -0.10, 3.25))
    J0 = np.array([0, 0.35, 4.15])
    jw = hide("DragonJaw", lambda p: jaw(p - J0), (-1.2, -0.3, 3.0), (1.2, 1.7, 4.2), lambda v, n: cj(v - J0, n), 0.024, bump=0.012, mat="beast_skin", parent=head, origin=J0 + [0, 0.05, -0.34])
    for s in (1, -1):
        S.eyeball(f"MEye{'L' if s > 0 else 'R'}", J0 + MEYE * [s, 1, 1], MR, (0.16 * s, 1.0, 0.0), L.mat("eye_slit", "#ffffff", 0.05), parent=head)
    r = np.random.default_rng(4)
    up, lw = S.Tubes(), S.Tubes()
    for i in range(12):                                                                            # long, uneven, grey teeth; the third one on the left is missing
        a = (i - 5.5) / 5.5
        x, f = 0.78 * a, 1.08 - 0.62 * abs(a) ** 2.4
        ln = 0.26 + 0.12 * r.random()
        if i != 8:
            up.horn([J0 + [x, f, lipz(f, abs(x)) + 0.06], J0 + [x, f + 0.03, lipz(f, abs(x)) - ln * 0.55], J0 + [x * 0.97, f - 0.02, lipz(f, abs(x)) - ln]], 0.075, "#9a8a60", "#efe6c8", n=14, seg=9, power=0.55)
        if i % 2 == 0 or i in (3, 9):
            lw.horn([J0 + [x * 0.93, f - 0.05, lipz(f, abs(x)) - 0.16], J0 + [x * 0.93, f - 0.03, lipz(f, abs(x)) + 0.02], J0 + [x * 0.92, f - 0.08, lipz(f, abs(x)) + 0.14]], 0.07, "#9a8a60", "#efe6c8", n=12, seg=9, power=0.6)
    tooth = L.mat("tooth", "#ffffff", 0.25)
    up.build("MTeethUp", tooth, parent=head, origin=(0, -0.10, 3.25))
    lw.build("MTeethLow", tooth, parent=jw, origin=J0 + [0, 0.05, -0.34])

    def limb(a, b, ra, rb, joint):
        return lambda p: S.smin(S.smin(S.cap(p, a, b, ra, rb), S.ell(p, a, (joint,) * 3), 0.10), S.ell(p, b, (joint * 0.95,) * 3), 0.10)
    for s, n_ in ((1, "L"), (-1, "R")):
        sh, el, wr = np.array([1.22 * s, 0, 2.80]), np.array([1.42 * s, -0.05, 0.75]), np.array([1.50 * s, 0.10, -1.35])
        arm = hide("MArm" + n_, limb(sh, el, 0.20, 0.17, 0.27), np.minimum(sh, el) - 0.5, np.maximum(sh, el) + 0.5, lambda v, n: (skin(v, n), 0 * v[:, 0]), 0.03, bump=0.015, mat="beast_skin", parent=tor, origin=sh)

        def fore(p, el=el, wr=wr, s=s):
            d = S.smin(S.cap(p, el, wr, 0.17, 0.12), S.ell(p, el, (0.25,) * 3), 0.1)
            d = S.smin(d, S.ell(p, wr + [0, 0.02, -0.24], (0.24, 0.15, 0.30)), 0.09)
            for k in range(4):                                                                    # long fingers, slightly curled
                x = (k - 1.5) * 0.135
                a, b_, c = wr + [x, 0.05, -0.42], wr + [x * 1.35, 0.16, -0.80], wr + [x * 1.45, 0.34, -1.12]
                d = S.smin(d, S.smin(S.cap(p, a, b_, 0.065, 0.055), S.cap(p, b_, c, 0.065, 0.035), 0.03), 0.04)
            a, b_ = wr + [-0.22 * s, 0.08, -0.16], wr + [-0.34 * s, 0.34, -0.48]
            return S.smin(d, S.cap(p, a, b_, 0.075, 0.04), 0.05)
        lo_, hi_ = np.minimum(el, wr) - [0.6, 0.5, 1.3], np.maximum(el, wr) + [0.6, 0.7, 0.4]
        hide("MFore" + n_, fore, lo_, hi_, lambda v, n: (skin(v, n, 0.12 * S.ss(-1.4, -2.2, v[:, 2])), 0 * v[:, 0]), 0.026, bump=0.012, mat="beast_skin", parent=arm, origin=el)
        hp, kn, an = np.array([0.46 * s, 0, 0.0]), np.array([0.56 * s, 0.10, -1.75]), np.array([0.54 * s, -0.10, -3.35])
        th = hide("MThigh" + n_, limb(hp, kn, 0.26, 0.19, 0.29), np.minimum(hp, kn) - 0.5, np.maximum(hp, kn) + 0.5, lambda v, n: (skin(v, n), 0 * v[:, 0]), 0.03, bump=0.015, mat="beast_skin", parent=tor, origin=hp)

        def shin(p, kn=kn, an=an, s=s):
            d = S.smin(S.cap(p, kn, an, 0.17, 0.12), S.ell(p, kn, (0.26,) * 3), 0.1)
            d = S.smin(d, S.cap(p, an + [0, 0, -0.10], an + [0.04 * s, 0.62, -0.24], 0.17, 0.13), 0.1)
            for k in range(4):
                x = (k - 1.5) * 0.13
                d = S.smin(d, S.cap(p, an + [x, 0.60, -0.26], an + [x * 1.5, 0.95 - 0.05 * abs(k - 1), -0.30], 0.085, 0.055), 0.04)
            return S.smax(d, an[2] - 0.38 - p[..., 2], 0.03)
        hide("MShin" + n_, shin, np.minimum(kn, an) - [0.5, 0.5, 0.5], np.maximum(kn, an) + [0.5, 1.3, 0.4], lambda v, n: (skin(v, n, 0.10 * S.ss(-3.2, -3.7, v[:, 2])), 0 * v[:, 0]), 0.03, bump=0.015, mat="beast_skin", parent=th, origin=kn)
    # a rag around the hips
    nu, nv = 96, 14
    u, w = np.meshgrid(np.linspace(0, 2 * np.pi, nu, endpoint=False), np.linspace(0, 1, nv))
    rag = 0.75 + 0.25 * np.sin(u * 5) * np.sin(u * 13 + 1) - 0.12 * (np.sin(u * 29) > 0.3)
    R = 1 + 0.18 * w + 0.05 * np.sin(u * 11) * w
    V = np.stack([np.sin(u) * 0.86 * R, np.cos(u) * 0.55 * R - 0.02, 0.22 - 1.15 * w * rag], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nv - 1), np.arange(nu), indexing="ij")
    j2 = (j + 1) % nu
    Q = np.stack([i * nu + j, i * nu + j2, (i + 1) * nu + j2, (i + 1) * nu + j], -1).reshape(-1, 4)
    col = np.tile(S.lin("#6a5038"), (len(V), 1)) * (0.7 + 0.5 * np.sin(V[:, :1] * 21) ** 2 + 0.2 * S.noise3(V, 6, 2)[:, None])
    S.add_mesh("MRag", V, Q, L.mat("ragcloth", "#ffffff", 0.95), col, parent=tor)
    L.export_glb(os.path.join(OUT, "tw_monster.glb"))


def tooth():
    L.reset()
    T = S.Tubes()
    T.horn([(0, 0, 1.5), (0, 0.10, 0.4), (0, 0.06, -0.6), (0, -0.30, -1.5)], 0.52, "#a8946a", "#fff6dc", n=60, seg=40, power=0.62, rings=0, flat=0.82)
    o = T.build("Tooth", L.mat("tooth", "#ffffff", 0.25))
    me = o.data
    c = np.zeros(len(me.vertices) * 4, np.float32)
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.color_attributes["Col"].data.foreach_get("color", c)
    me.vertices.foreach_get("co", co)
    c, co = c.reshape(-1, 4), co.reshape(-1, 3)
    crack = 1 - 0.45 * S.ss(0.90, 0.99, 1 - np.abs(S.noise3(co * [1, 1, 0.4], 3.2, 3)))
    c[:, :3] = np.clip(c[:, :3], 0.18, 0.9) * (crack * (1 + 0.12 * S.noise3(co * [1, 1, 0.2], 9, 4)))[:, None]
    c[:, :3] = np.clip(c[:, :3], 0.05, 1)
    me.color_attributes["Col"].data.foreach_set("color", c.ravel())

    def gum(p):                                                                                    # torn root
        d = S.ell(p, (0, 0, 1.55), (0.56, 0.48, 0.30))
        for k in range(7):
            a = k * 0.9
            d = S.smin(d, S.cap(p, (np.sin(a) * 0.36, np.cos(a) * 0.30, 1.5), (np.sin(a) * 0.52, np.cos(a) * 0.44, 1.02 - 0.16 * (k % 3)), 0.13, 0.05), 0.08)
        return d
    hide("ToothRoot", gum, (-0.9, -0.9, 0.5), (0.9, 0.9, 2.1), lambda v, n: (np.tile(S.lin("#7a4048"), (len(v), 1)), 0 * v[:, 0]), 0.03, bump=0.02, mat="beast_flesh")
    L.export_glb(os.path.join(OUT, "tw_tooth.glb"))


def monkey():
    """An offended little monkey, 2 high, sitting; the right arm (MkArm) holds out its hand."""
    L.reset()
    br, tan = S.lin("#7a4a2c"), S.lin("#e8b890")

    def furry(name, field, lo, hi, col, **k):
        return hide(name, field, lo, hi, col, 0.022, bump=0.022, mat="beast_fur", **k)

    def body(p):
        q = S.mirror(p)
        d = S.smin(S.ell(q, (0, -0.1, 0.55), (0.42, 0.40, 0.55)), S.ell(q, (0, -0.02, 0.95), (0.33, 0.30, 0.34)), 0.12)
        d = S.smin(d, S.cap(q, (0.30, 0.0, 0.25), (0.48, 0.48, 0.42), 0.17, 0.13), 0.08)
        d = S.smin(d, S.cap(q, (0.48, 0.48, 0.42), (0.42, 0.60, 0.08), 0.12, 0.09), 0.05)
        d = S.smin(d, S.ell(q, (0.42, 0.72, 0.06), (0.10, 0.20, 0.07)), 0.05)
        t = [(0, -0.4, 0.2), (0.1, -0.9, 0.25), (0.3, -1.1, 0.8), (0.1, -1.0, 1.3), (-0.15, -0.9, 1.1)]
        for a, b in zip(t, t[1:]):
            d = S.smin(d, S.cap(p, a, b, 0.075), 0.04)
        return S.smin(d, S.cap(p, (0.32, 0.02, 1.05), (0.52, 0.34, 0.62), 0.12, 0.09), 0.06)

    def head(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 0.05, 1.55), (0.44, 0.40, 0.40))
        d = S.smin(d, S.ell(q, (0, 0.36, 1.40), (0.24, 0.17, 0.17)), 0.07)
        d = S.smin(d, S.ell(q, (0.50, 0.0, 1.58), (0.17, 0.07, 0.18)), 0.04)
        d = S.smin(d, S.cap(q, (0.04, 0.42, 1.68), (0.26, 0.36, 1.77), 0.06, 0.06), 0.04)
        d = S.smax(d, -S.cap(q, (0, 0.545, 1.35), (0.13, 0.49, 1.30), 0.018), 0.015)               # a very bad mood
        return S.smax(d, -S.ell(q, (0.155, 0.43, 1.60), (0.10, 0.08, 0.10)), 0.02)

    def ch(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        face = S.ss(0.05, -0.02, np.minimum(np.hypot((s - 0.13) / 1.0, (z - 1.60) / 1.0) - 0.15, np.hypot(s / 1.2, z - 1.40) - 0.17)) * S.ss(0.15, 0.25, f)
        c = mix(np.tile(br, (len(v), 1)), tan, np.maximum(face, S.ss(0.42, 0.50, s) * S.ss(0.0, 0.04, f)))
        return mix(c, S.lin("#2a1008"), S.ss(0.03, 0.01, np.hypot(np.maximum(0, s - 0.13), z - 1.33 - 0.0 * s)) * S.ss(0.44, 0.5, f)), 0 * f
    root = furry("MkBody", body, (-0.8, -1.4, -0.05), (0.8, 1.1, 1.6), lambda v, n: (mix(np.tile(br, (len(v), 1)), tan, S.ss(0.24, 0.12, np.hypot(v[:, 0], (v[:, 2] - 0.6) * 0.6)) * S.ss(0.1, 0.25, v[:, 1])), 0 * v[:, 0]))
    hd = furry("MkHead", head, (-0.8, -0.5, 1.0), (0.8, 0.7, 2.1), ch, parent=root, origin=(0, 0, 1.2))
    furry("MkArm", lambda p: S.smin(S.smin(S.cap(p, (-0.32, 0.02, 1.05), (-0.42, 0.55, 0.95), 0.12, 0.09), S.cap(p, (-0.42, 0.55, 0.95), (-0.34, 1.02, 1.08), 0.09, 0.075), 0.05), S.ell(p, (-0.34, 1.16, 1.08), (0.11, 0.15, 0.05)), 0.05),
          (-0.7, -0.2, 0.7), (-0.1, 1.45, 1.3), lambda v, n: (mix(np.tile(br, (len(v), 1)), tan, S.ss(1.0, 1.08, v[:, 1])), 0 * v[:, 0]), parent=root, origin=(-0.32, 0.02, 1.05))
    for s in (1, -1):
        S.eyeball(f"MkEye{'L' if s > 0 else 'R'}", (0.155 * s, 0.375, 1.60), 0.095, (0.05 * s, 1, 0), L.mat("eye_slit", "#ffffff", 0.05), parent=hd)
    L.export_glb(os.path.join(OUT, "tw_monkey.glb"))


if __name__ == "__main__":
    for w in sys.argv[1:] or ["turtle", "turtlelo", "monster", "tooth", "monkey"]:
        turtle(True) if w == "turtlelo" else globals()[w]()
