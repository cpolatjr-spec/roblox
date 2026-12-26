"""The Bull and the goat of "In This Town, the Maze MOVES at Night".

The Bull: colossal, black, shaggy, cracks of ember in the hide, four glowing horseshoes, horns that burn. Separate parts, so films/maze/beasts.js
can pose him: BullBody > BullNeck > BullHead > BullJaw, and four legs with a knee (BullLegFL > BullShinFL). The goat: sideways eyes, a beard, a bell.
Sculpt space: x = left/right, y = forwards, z = up. Colour alpha = 1 - ember.

Run: .venv/bin/python blender/build_maze_beasts.py [bull|goat]  -> assets/mz_bull.glb, assets/mz_goat.glb
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
P = lambda *a: np.array(a, float)
tile = lambda c, v: np.tile(c, (len(v), 1))


def mix(a, b, k):
    k = np.clip(np.asarray(k, float), 0, 1)
    return a * (1 - k[:, None]) + b * k[:, None]


def fur(name, field, lo, hi, colour, res, parent=None, origin=(0, 0, 0), bump=0.02, freq=14, along=(1, 0.4, 0.4), tufts=0.0, ember=None, mat="beast_fur"):
    """Hair that runs along the body, thick locks where tufts(v) > 0, ember(v) = glowing cracks."""
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v)
    ao = S.cavity(field, v, n)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    st = S.noise3(v * np.array(along), freq, 3)
    tk = tufts(v) if callable(tufts) else np.full(len(v), float(tufts))
    lk = S.noise3(v * np.array([1.0, 1.0, 0.28]), 7.5, 8)
    lk = 1 - np.abs(lk) * 2.2                                                                  # ridges: separate locks
    h = bump * st + tk * np.clip(lk, -0.4, 1) * 0.10
    e = ember(v) if ember else np.zeros(len(v))
    v2 = v + n * (h - 0.030 * np.clip(e, 0, 1))[:, None]
    c = colour(v, n) * (ao * (1 + 0.25 * st + tk * 0.35 * np.clip(lk, -0.6, 1)))[:, None]
    c = np.c_[c, 1 - np.clip(e, 0, 1)]
    print(name, len(v))
    return S.add_mesh(name, v2, f, L.mat(mat, "#ffffff", 0.8), c, normals=S.mesh_normals(v2, f), parent=parent, origin=origin)


def cracks(v, freq, seed, w=0.035):
    a, b = S.noise3(v, freq, seed), S.noise3(v + 9.1, freq * 2.1, seed + 1)
    return S.ss(w, w * 0.25, np.abs(a + 0.22 * b))


def bull():
    L.reset()
    bk, br, hi, hf, sk = S.lin("#2a2430"), S.lin("#140f18"), S.lin("#584a5e"), S.lin("#3a3038"), S.lin("#4a3a44")

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, -0.30, 2.62), (0.98, 1.65, 0.92))                                     # barrel
        d = S.smin(d, S.ell(q, (0.36, 0.95, 2.95), (0.86, 0.92, 1.12)), 0.28)                  # shoulders
        d = S.smin(d, S.ell(q, (0, 0.72, 3.82), (0.60, 1.00, 0.72)), 0.34)                     # the hump
        d = S.smin(d, S.ell(q, (0.38, -1.52, 2.62), (0.66, 0.70, 0.86)), 0.24)                 # haunches
        d = S.smin(d, S.ell(q, (0.40, 1.52, 2.30), (0.46, 0.50, 0.66)), 0.20)                  # chest
        d = S.smin(d, S.cap(q, (0, -1.9, 3.34), (0, 0.2, 3.52), 0.13, 0.20), 0.22)             # spine
        for k in range(5):                                                                    # ribs
            y = -0.95 + 0.34 * k
            d = S.smin(d, S.cap(q, (0.62, y, 3.25), (0.96, y + 0.10, 2.55), 0.06, 0.07), 0.12)
        d = S.smin(d, S.cap(q, (0.66, 0.55, 3.55), (0.98, 1.25, 2.45), 0.16, 0.20), 0.16)      # shoulder blade muscle
        return S.smin(d, S.cap(q, (0, 1.7, 1.9), (0, 0.4, 1.75), 0.26, 0.18), 0.22)            # hanging mane

    def cb(v, n):
        c = mix(tile(bk, v), br, S.ss(-0.2, 0.5, S.noise3(v, 1.3, 4)))
        c = mix(c, hi, 0.55 * S.ss(0.3, 0.9, n[:, 2]) * S.ss(0.2, 0.7, S.noise3(v, 2.2, 6)))
        return c

    mane = lambda v: np.clip(S.ss(0.1, 0.9, v[:, 1]) * S.ss(1.4, 2.2, v[:, 2]) + 0.8 * S.ss(3.5, 4.0, v[:, 2]), 0, 1)
    eb = lambda v: cracks(v, 1.7, 31, 0.040) * S.ss(0.75, 0.15, mane(v)) * S.ss(-0.1, 0.35, S.noise3(v, 0.8, 5))
    bd = fur("BullBody", body, (-1.6, -2.6, 1.2), (1.6, 2.4, 4.9), cb, 0.034, bump=0.022, freq=13, tufts=mane, ember=eb)

    def neck(p):
        q = S.mirror(p)
        d = S.cap(q, (0, 1.25, 3.25), (0, 2.35, 3.18), 0.86, 0.60)
        d = S.smin(d, S.cap(q, (0, 1.4, 2.55), (0, 2.45, 2.62), 0.42, 0.30), 0.24)
        return S.smin(d, S.ell(q, (0, 1.85, 3.80), (0.44, 0.80, 0.36)), 0.25)
    nk = fur("BullNeck", neck, (-1.1, 0.3, 1.9), (1.1, 3.1, 4.4), cb, 0.032, parent=bd, origin=(0, 1.35, 3.15), tufts=1.0)
    HC = P(0, 2.55, 3.02)

    def head(p, jaw=False):
        q = S.mirror(p - HC)
        if jaw:
            d = S.cap(q, (0, 0.35, -0.42), (0, 1.22, -0.56), 0.24, 0.24)
            d = S.smin(d, S.ell(q, (0.12, 1.30, -0.54), (0.22, 0.18, 0.13)), 0.08)
            return S.smin(d, S.cap(q, (0, 0.95, -0.72), (0, 0.85, -1.02), 0.16, 0.03), 0.10)   # beard
        d = S.ell(q, (0, 0.10, 0.16), (0.60, 0.62, 0.60))
        d = S.smin(d, S.cap(q, (0, 0.35, 0.08), (0, 1.18, -0.24), 0.46, 0.35), 0.16)
        d = S.smin(d, S.ell(q, (0.16, 1.34, -0.24), (0.32, 0.25, 0.28)), 0.10)                 # muzzle
        d = S.smin(d, S.cap(q, (0.17, 0.80, 0.31), (0.58, 0.50, 0.47), 0.12, 0.15), 0.05)      # heavy brows
        d = S.smin(d, S.cap(q, (0.42, 0.55, -0.02), (0.30, 1.10, -0.14), 0.12, 0.07), 0.08)    # cheekbones
        for k in range(3):                                                                    # wrinkles on the nose
            d = S.smin(d, S.cap(q, (0, 0.98 - 0.13 * k, 0.17 + 0.075 * k), (0.24, 0.90 - 0.13 * k, 0.08 + 0.08 * k), 0.045, 0.02), 0.03)
        d = S.smax(d, -S.ell(q, (0.19, 1.56, -0.13), (0.085, 0.12, 0.095)), 0.04)              # nostrils
        d = S.smax(d, -(np.linalg.norm(q - P(0.43, 0.60, 0.23), axis=-1) - 0.158), 0.03)
        a = np.array([[0.93, 0, 0.36], [0, 1, 0], [-0.36, 0, 0.93]])
        ear = S.ell((q - P(0.90, -0.16, 0.18)) @ a, (0, 0, 0), (0.42, 0.11, 0.19))
        ear = S.smax(ear, -S.ell(q, (0.95, -0.02, 0.17), (0.28, 0.08, 0.10)), 0.03)
        d = S.smin(d, ear, 0.07)
        for k in range(9):                                                                    # shaggy forelock
            g = (k - 4) * 0.30
            d = S.smin(d, S.cap(p - HC, (math.sin(g) * 0.26, 0.0, 0.74), (math.sin(g) * 0.46, 0.62 - 0.10 * abs(g), 0.42 + 0.10 * math.cos(k * 2.3)), 0.13, 0.035), 0.05)
        return d

    def ch(v, n):
        q = v - HC
        c = mix(cb(v, n), sk, S.ss(1.10, 1.34, q[:, 1]) * 0.8)
        return mix(c, S.lin("#1a0c10"), S.ss(0.16, 0.08, np.hypot(np.hypot(np.abs(q[:, 0]) - 0.19, (q[:, 1] - 1.54) * 0.6), q[:, 2] + 0.13)))

    def eh(v):
        q = v - HC
        s = np.abs(q[:, 0])
        nose = 0.55 * S.ss(0.11, 0.04, np.hypot(np.hypot(s - 0.19, (q[:, 1] - 1.44) * 0.7), q[:, 2] + 0.13))
        return np.maximum(nose, cracks(v, 2.6, 41, 0.04) * S.ss(1.1, 0.8, q[:, 1]) * S.ss(0.25, 0.45, s) * S.ss(0.45, 0.2, q[:, 2]))
    hd = fur("BullHead", head, HC - P(1.5, 0.8, 0.85), HC + P(1.5, 1.8, 1.05), ch, 0.021, parent=nk, origin=(0, 2.35, 3.05), bump=0.012, freq=18, ember=eh, tufts=lambda v: S.ss(0.45, 0.75, v[:, 2] - HC[2]) * 0.6)
    jw = fur("BullJaw", lambda p: head(p, True), HC + P(-0.6, 0.0, -1.15), HC + P(0.6, 1.65, -0.1), ch, 0.021, parent=hd, origin=HC + P(0, 0.3, -0.30), bump=0.01, tufts=lambda v: S.ss(-0.65, -0.85, v[:, 2] - HC[2]))
    for s in (1, -1):
        S.eyeball(f"BullEye{'L' if s > 0 else 'R'}", HC + P(0.415 * s, 0.575, 0.225), 0.150, (0.55 * s, 0.85, 0.02), L.mat("eye_slit", "#ffffff", 0.05), parent=hd)
    T = S.Tubes()                                                                             # flat teeth
    for k in range(7):
        g = (k - 3) * 0.075
        T.horn([HC + P(g, 1.36 - abs(g) * 0.8, -0.50), HC + P(g, 1.38 - abs(g) * 0.8, -0.34)], 0.040, "#c8b890", "#e8dcc0", n=8, seg=8, power=0.25)
    T.build("BullTeeth", L.mat("tooth_bull", "#ffffff", 0.3), parent=jw)
    T = S.Tubes()
    T.pair([HC + P(0.42, -0.02, 0.56), HC + P(1.00, 0.00, 0.66), HC + P(1.62, 0.18, 0.82), HC + P(1.92, 0.52, 1.26), HC + P(1.86, 0.86, 1.86)], 0.27, "#241a1c", "#0c0608", rings=11, ring_h=0.16, seg=22, n=80)
    T.build("BullHorns", L.mat("horn_bull", "#ffffff", 0.4), parent=hd)
    R = S.Tubes()                                                                             # an iron ring in the nose
    g = np.linspace(-0.5, 2 * math.pi + 0.5, 40)
    R.horn(np.stack([np.sin(g) * 0.24, 1.62 + 0.03 * np.cos(g), -0.50 + np.cos(g) * 0.24], -1) + HC, 0.045, "#8a8088", "#8a8088", n=44, seg=10, power=0.0)
    R.build("BullRing", L.mat("metal_ring", "#8a8088", 0.35, 1.0), parent=hd)
    for nm, x, y in (("FL", 0.66, 1.18), ("FR", -0.66, 1.18), ("BL", 0.62, -1.55), ("BR", -0.62, -1.55)):
        back = y < 0
        ky, kz = (y + 0.16, 1.30) if back else (y + 0.02, 1.26)

        def upper(p, x=x, y=y, back=back, ky=ky, kz=kz):
            d = S.cap(p, (x, y, 2.35), (x, ky, kz), 0.52 if back else 0.46, 0.25)
            d = S.smin(d, S.ell(p, (x * 1.12, y - 0.10, 2.0), (0.34, 0.42, 0.50)), 0.14)
            return S.smin(d, S.ell(p, (x, ky + 0.04, kz), (0.27, 0.29, 0.26)), 0.08)

        def shin(p, x=x, y=y, ky=ky, kz=kz):
            d = S.cap(p, (x, ky, kz), (x, y - 0.02, 0.42), 0.235, 0.19)
            d = S.smin(d, S.ell(p, (x, y - 0.06, 0.46), (0.25, 0.27, 0.17)), 0.08)
            for g in np.linspace(0, 2 * math.pi, 9)[:-1]:                                     # feathers over the hoof
                d = S.smin(d, S.cap(p, (x + math.sin(g) * 0.20, y - 0.04 + math.cos(g) * 0.22, 0.50), (x + math.sin(g) * 0.36, y - 0.02 + math.cos(g) * 0.38, 0.22), 0.10, 0.03), 0.04)
            return d

        def hoof(p, x=x, y=y):
            h = S.cap(p, (x, y, 0.34), (x, y + 0.07, 0.10), 0.24, 0.35)
            h = S.smax(h, 0.03 - p[..., 2], 0.03)
            return S.smax(h, -S.cap(p, (x, y + 0.46, 0.0), (x, y + 0.30, 0.40), 0.030), 0.02)
        o = (x, y, 2.30)
        up = fur(f"BullLeg{nm}", upper, (x - 0.75, y - 0.75, 0.85), (x + 0.75, y + 0.75, 3.05), cb, 0.030, parent=bd, origin=o, tufts=0.35, ember=lambda v: cracks(v, 2.0, 51, 0.045) * S.ss(0.0, 0.3, S.noise3(v, 1.1, 7)))
        sh = fur(f"BullShin{nm}", shin, (x - 0.55, y - 0.6, 0.12), (x + 0.55, y + 0.7, 1.65), cb, 0.026, parent=up, origin=(x, ky, kz), tufts=lambda v: S.ss(0.65, 0.4, v[:, 2]))
        fur(f"BullHoof{nm}", hoof, (x - 0.45, y - 0.45, -0.02), (x + 0.45, y + 0.55, 0.65), lambda v, n: mix(tile(hf, v), br, S.ss(0.10, 0.45, v[:, 2])), 0.022, parent=sh, origin=(x, y, 0.40), bump=0.006, freq=20, along=(1, 1, 0.15))
        T = S.Tubes()                                                                         # the horseshoe: thick, red-hot, with seven nails
        g = np.linspace(-2.55, 2.55, 40)
        T.horn(np.stack([x + np.sin(g) * 0.335, y + 0.06 + np.cos(g) * 0.355, np.full(40, 0.035)], -1), 0.085, "#ffffff", "#ffffff", n=50, seg=12, power=0.0, flat=0.62)
        T.horn([(x, y + 0.40, 0.05), (x, y + 0.50, 0.22)], 0.10, "#ffffff", "#ffffff", n=10, seg=10, power=0.4)
        for k in range(7):
            a = -1.8 + 0.6 * k
            T.horn([(x + math.sin(a) * 0.30, y + 0.06 + math.cos(a) * 0.32, 0.16), (x + math.sin(a) * 0.40, y + 0.06 + math.cos(a) * 0.42, 0.15)], 0.030, "#ffffff", "#ffffff", n=6, seg=8, power=0.1)
        T.build(f"BullIron{nm}", L.mat("iron_shoe", "#ffffff", 0.4), parent=sh)

    def tail(p):
        d = S.cap(p, (0, -2.12, 3.15), (0, -2.52, 2.45), 0.12, 0.08)
        d = S.smin(d, S.cap(p, (0, -2.52, 2.45), (0, -2.58, 1.55), 0.08, 0.06), 0.05)
        return S.smin(d, S.ell(p, (0, -2.60, 1.20), (0.19, 0.19, 0.42)), 0.08)
    fur("BullTail", tail, (-0.5, -3.0, 0.6), (0.5, -1.8, 3.5), cb, 0.024, parent=bd, origin=(0, -2.12, 3.15), tufts=lambda v: S.ss(1.7, 1.4, v[:, 2]))
    L.export_glb(os.path.join(OUT, "mz_bull.glb"))


def goat():
    L.reset()
    wh, tn, gy, pk, hf = S.lin("#f4ecdc"), S.lin("#c88a4a"), S.lin("#8a7a6a"), S.lin("#e0988c"), S.lin("#3a2e28")

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, -0.10, 1.62), (0.52, 1.02, 0.56))
        d = S.smin(d, S.ell(q, (0.14, 0.66, 1.72), (0.36, 0.42, 0.50)), 0.16)
        d = S.smin(d, S.ell(q, (0.16, -0.78, 1.66), (0.38, 0.40, 0.46)), 0.16)
        d = S.smin(d, S.cap(q, (0, 0.80, 1.85), (0, 1.18, 2.52), 0.34, 0.23), 0.16)
        d = S.smin(d, S.cap(q, (0, -1.05, 1.92), (0, -1.36, 2.22), 0.13, 0.05), 0.08)          # tail up
        return S.smin(d, S.cap(q, (0, 0.55, 1.18), (0, -0.4, 1.12), 0.18, 0.12), 0.12)

    def cb(v, n):
        c = tile(wh, v)
        c = mix(c, tn, S.ss(0.12, 0.26, S.noise3(v, 1.1, 21) + 0.3 * S.noise3(v, 2.6, 22)))
        return mix(c, gy, 0.35 * S.ss(1.4, 1.1, v[:, 2]))
    shag = lambda v: 0.55 * S.ss(1.75, 1.2, v[:, 2]) + 0.25
    bd = fur("GoatBody", body, (-0.8, -1.6, 0.8), (0.8, 1.6, 2.95), cb, 0.022, bump=0.014, freq=18, tufts=shag)
    HC = P(0, 1.30, 2.72)

    def head(p, jaw=False):
        q = S.mirror(p - HC)
        if jaw:
            d = S.cap(q, (0, 0.10, -0.24), (0, 0.62, -0.32), 0.13, 0.12)
            return S.smin(d, S.cap(q, (0, 0.55, -0.40), (0, 0.44, -0.86), 0.11, 0.02), 0.06)   # the beard
        d = S.ell(q, (0, 0.02, 0.05), (0.30, 0.34, 0.31))
        d = S.smin(d, S.cap(q, (0, 0.15, 0.02), (0, 0.66, -0.16), 0.23, 0.165), 0.08)
        d = S.smin(d, S.ell(q, (0.07, 0.74, -0.15), (0.13, 0.12, 0.12)), 0.05)
        d = S.smax(d, -S.ell(q, (0.075, 0.85, -0.10), (0.030, 0.04, 0.045)), 0.015)
        d = S.smin(d, S.ell(q, (0.25, 0.20, 0.15), (0.12, 0.13, 0.12)), 0.04)
        d = S.smax(d, -(np.linalg.norm(q - P(0.285, 0.245, 0.15), axis=-1) - 0.115), 0.015)
        ear = S.ell((q - P(0.50, -0.06, 0.06)) @ np.array([[0.88, 0, -0.47], [0, 1, 0], [0.47, 0, 0.88]]), (0, 0, 0), (0.30, 0.06, 0.12))
        return S.smin(d, ear, 0.04)

    def ch(v, n):
        q = v - HC
        c = mix(tile(wh, v), tn, S.ss(0.10, 0.17, np.abs(q[:, 0]) + 0.10 * q[:, 1]) * (q[:, 1] < 0.62))
        return mix(c, pk, S.ss(0.72, 0.84, q[:, 1]))
    hd = fur("GoatHead", head, HC - P(0.9, 0.45, 0.6), HC + P(0.9, 1.0, 0.5), ch, 0.014, parent=bd, origin=(0, 1.16, 2.52), bump=0.006, freq=26)
    fur("GoatJaw", lambda p: head(p, True), HC + P(-0.3, -0.1, -1.0), HC + P(0.3, 0.85, -0.05), lambda v, n: tile(wh, v), 0.014, parent=hd, origin=HC + P(0, 0.12, -0.16), bump=0.006, tufts=lambda v: 0.5 * S.ss(-0.4, -0.55, v[:, 2] - HC[2]))
    for s in (1, -1):
        S.eyeball(f"GoatEye{'L' if s > 0 else 'R'}", HC + P(0.285 * s, 0.245, 0.15), 0.112, (0.62 * s, 0.76, 0.02), L.mat("eye_slit", "#ffffff", 0.05), parent=hd)
    T = S.Tubes()
    T.pair([HC + P(0.12, -0.02, 0.30), HC + P(0.17, -0.12, 0.62), HC + P(0.26, -0.40, 0.86), HC + P(0.38, -0.72, 0.84)], 0.085, "#8a7050", "#4a3a2c", rings=10, ring_h=0.22, n=50)
    T.build("GoatHorns", L.mat("horn_goat", "#ffffff", 0.4), parent=hd)
    B = S.Tubes()                                                                             # collar and bell
    g = np.linspace(0, 2 * math.pi, 40)
    B.horn(np.stack([np.sin(g) * 0.33, 0.98 + np.cos(g) * 0.30, 2.16 - np.cos(g) * 0.17], -1), 0.055, "#d0602a", "#d0602a", n=44, seg=10, power=0.0)
    B.build("GoatCollar", L.mat("beast_collar", "#ffffff", 0.6), parent=bd)
    B = S.Tubes()
    B.horn([(0, 1.35, 1.72), (0, 1.35, 1.96)], 0.15, "#ffffff", "#ffffff", n=16, seg=20, power=0.45)
    B.build("GoatBell", L.mat("metal_bell", "#e8b04a", 0.3, 1.0), parent=bd)
    for nm, x, y in (("FL", 0.27, 0.68), ("FR", -0.27, 0.68), ("BL", 0.28, -0.80), ("BR", -0.28, -0.80)):
        def leg(p, x=x, y=y):
            k = 0.02 if y > 0 else -0.10
            d = S.cap(p, (x, y, 1.45), (x, y + k, 0.80), 0.22, 0.115)
            d = S.smin(d, S.cap(p, (x, y + k, 0.80), (x, y, 0.20), 0.115, 0.085), 0.05)
            h = S.smax(S.cap(p, (x, y, 0.20), (x, y + 0.05, 0.06), 0.10, 0.135), 0.01 - p[..., 2], 0.02)
            h = S.smax(h, -S.cap(p, (x, y + 0.20, 0.0), (x, y + 0.12, 0.2), 0.016), 0.01)
            return S.smin(d, h, 0.02)
        fur(f"GoatLeg{nm}", leg, (x - 0.35, y - 0.45, -0.02), (x + 0.35, y + 0.4, 1.75), lambda v, n: mix(cb(v, n), hf, S.ss(0.22, 0.17, v[:, 2])), 0.017, parent=bd, origin=(x, y, 1.45), bump=0.008, freq=22, tufts=lambda v: 0.4 * S.ss(0.9, 1.2, v[:, 2]))
    L.export_glb(os.path.join(OUT, "mz_goat.glb"))


if __name__ == "__main__":
    for w in sys.argv[1:] or ("bull", "goat"):
        dict(bull=bull, goat=goat)[w]()
