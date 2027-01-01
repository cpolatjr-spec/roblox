"""The sculpted creatures of "In This Town, One of Us Is an ALIEN": the very quiet cow, and the Collector (four arms, dark armour, a loupe).

Run: .venv/bin/python blender/build_alien_beasts.py [cow|collector]  -> assets/al_cow.glb, assets/al_collector.glb
Sculpt space: (side, forward, up). The Collector's arm is sculpted once, hanging straight down; the film clones it four times and aims it (films/secret-alien/beasts.js).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402
from build_snakes import furry  # noqa: E402
from build_turtle_beasts import hide, mix  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
P = lambda *a: np.array(a, float)
tile = lambda c, v: np.tile(c, (len(v), 1))


# ---------- the cow ----------
def cow():
    L.reset()
    wh, dk, pk, hf, hn = S.lin("#f0e8dc"), S.lin("#3a2c4a"), S.lin("#e89a94"), S.lin("#4a3a38"), S.lin("#d8c8a0")

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, -0.1, 2.35), (0.95, 1.75, 0.86))
        d = S.smin(d, S.ell(q, (0.30, -1.35, 2.55), (0.60, 0.62, 0.70)), 0.25)
        d = S.smin(d, S.ell(q, (0.28, 1.15, 2.45), (0.58, 0.66, 0.80)), 0.25)
        d = S.smin(d, S.cap(q, (0, 1.3, 2.65), (0, 2.15, 3.15), 0.62, 0.44), 0.25)
        d = S.smin(d, S.cap(q, (0, 1.55, 2.0), (0, 1.95, 2.5), 0.20, 0.14), 0.25)                 # dewlap
        d = S.smin(d, S.ell(q, (0, -0.75, 1.42), (0.42, 0.42, 0.32)), 0.12)                       # udder
        for t in (-0.92, -0.58):
            d = S.smin(d, S.cap(q, (0.17, t, 1.2), (0.18, t, 1.02), 0.065, 0.05), 0.04)
        return S.smin(d, S.cap(q, (0, -1.5, 3.12), (0, 0.9, 3.16), 0.10, 0.10), 0.22)             # spine

    def spots(v):
        c = tile(wh, v)
        n = S.noise3(v, 0.95, 21) + 0.35 * S.noise3(v, 2.4, 22)
        c = mix(c, dk, S.ss(0.20, 0.27, n) * (np.hypot(v[:, 1] - 0.05, v[:, 2] - 2.45) > 0.78))
        a = np.arctan2(v[:, 1] - 0.05, v[:, 2] - 2.45)                                             # a patch in the shape of a star on both flanks
        r = np.hypot(v[:, 1] - 0.05, v[:, 2] - 2.45)
        k = np.abs(((a / (2 * math.pi) * 5) % 1) - 0.5) * 2
        return mix(c, dk, S.ss(0.03, -0.03, r - (0.26 + 0.34 * k ** 1.3)) * (np.abs(v[:, 0]) > 0.4))

    def cb(v, n):
        c = spots(v)
        return mix(c, pk, S.ss(1.62, 1.45, v[:, 2]) * (np.abs(v[:, 1] + 0.75) < 0.6) * (np.abs(v[:, 0]) < 0.55))
    bd = furry("CowBody", body, (-1.3, -2.2, 0.8), (1.3, 2.9, 3.9), cb, res=0.034, bump=0.012, freq=16)
    HC = P(0, 2.35, 3.35)

    def head(p, jaw=False):
        q = S.mirror(p - HC)
        if jaw:
            d = S.cap(q, (0, 0.25, -0.40), (0, 0.98, -0.46), 0.20, 0.23)
            return S.smin(d, S.ell(q, (0.10, 1.05, -0.44), (0.20, 0.17, 0.12)), 0.08)
        d = S.ell(q, (0, 0.05, 0.10), (0.46, 0.50, 0.50))
        d = S.smin(d, S.cap(q, (0, 0.25, 0.05), (0, 0.95, -0.18), 0.38, 0.30), 0.14)
        d = S.smin(d, S.ell(q, (0.13, 1.10, -0.18), (0.26, 0.21, 0.23)), 0.08)                    # muzzle
        d = S.smax(d, -S.ell(q, (0.16, 1.30, -0.10), (0.055, 0.07, 0.075)), 0.03)                 # nostrils
        d = S.smin(d, S.ell(q, (0.31, 0.34, 0.27), (0.17, 0.19, 0.17)), 0.06)                     # eye sockets
        d = S.smax(d, -(np.linalg.norm(q - P(0.37, 0.43, 0.27), axis=-1) - 0.165), 0.02)
        ear = S.ell((q - P(0.66, -0.12, 0.30)) @ np.array([[0.93, 0, 0.36], [0, 1, 0], [-0.36, 0, 0.93]]), (0, 0, 0), (0.36, 0.10, 0.17))
        ear = S.smax(ear, -S.ell(q, (0.70, 0.0, 0.29), (0.24, 0.075, 0.09)), 0.03)
        d = S.smin(d, ear, 0.06)
        for k in range(7):                                                                         # a tuft of hair on the forehead
            a = (k - 3) * 0.30
            d = S.smin(d, S.cap(p - HC, (math.sin(a) * 0.14, 0.05, 0.58), (math.sin(a) * 0.32, 0.46, 0.44 + 0.10 * math.cos(a * 3)), 0.09, 0.03), 0.04)
        return d

    def ch(v, n):
        q = v - HC
        s = np.abs(q[:, 0])
        c = mix(tile(dk, v), wh, S.ss(0.20, 0.13, s - 0.10 * q[:, 1]) * (q[:, 1] > 0.1))           # dark head, white blaze
        c = mix(c, pk, S.ss(0.80, 0.98, q[:, 1]))
        c = mix(c, S.lin("#7a3a44"), S.ss(0.09, 0.05, np.hypot(np.hypot(s - 0.16, (q[:, 1] - 1.28) * 0.6), q[:, 2] + 0.10)))
        return mix(c, pk, S.ss(0.10, 0.05, np.abs(q[:, 2] - 0.29)) * (s > 0.52) * (q[:, 1] > -0.10))
    hd = furry("CowHead", head, HC - P(1.15, 0.7, 0.75), HC + P(1.15, 1.5, 0.95), ch, res=0.020, bump=0.008, freq=22, parent=bd, origin=(0, 1.95, 3.05))
    furry("CowJaw", lambda p: head(p, True), HC + P(-0.5, -0.05, -0.8), HC + P(0.5, 1.35, -0.1), lambda v, n: mix(tile(wh, v), pk, S.ss(0.65, 0.85, v[:, 1] - HC[1])), res=0.020, bump=0.006, parent=hd, origin=HC + P(0, 0.2, -0.3))
    for s in (1, -1):
        S.eyeball(f"CowEye{'L' if s > 0 else 'R'}", HC + P(0.37 * s, 0.43, 0.27), 0.158, (0.62 * s, 0.75, 0.02), L.mat("eye_slit", "#ffffff", 0.05), parent=hd)
    T = S.Tubes()
    T.pair([HC + P(0.26, -0.05, 0.50), HC + P(0.50, -0.05, 0.62), HC + P(0.58, 0.02, 0.88)], 0.085, "#d8c8a0", "#5a4a44", n=24)
    T.build("CowHorns", L.mat("horn_cow", "#ffffff", 0.4), parent=hd)
    for nm, x, y in (("FL", 0.52, 1.10), ("FR", -0.52, 1.10), ("BL", 0.54, -1.35), ("BR", -0.54, -1.35)):
        back = y < 0

        def leg(p, x=x, y=y, back=back):
            k = -0.16 if back else 0.03
            d = S.cap(p, (x, y, 1.95), (x, y + k, 1.05), 0.40, 0.24)
            d = S.smin(d, S.ell(p, (x, y + k, 1.02), (0.24, 0.25, 0.22)), 0.08)
            d = S.smin(d, S.cap(p, (x, y + k, 1.0), (x, y + 0.02, 0.34), 0.20, 0.17), 0.06)
            h = S.smax(S.cap(p, (x, y + 0.02, 0.34), (x, y + 0.08, 0.08), 0.20, 0.27), 0.01 - p[..., 2], 0.03)
            h = S.smax(h, -S.cap(p, (x, y + 0.36, 0.0), (x, y + 0.24, 0.32), 0.022), 0.02)
            return S.smin(d, h, 0.03)
        furry(f"CowLeg{nm}", leg, (x - 0.55, y - 0.7, -0.03), (x + 0.55, y + 0.6, 2.45), lambda v, n: mix(spots(v), hf, S.ss(0.36, 0.30, v[:, 2])), res=0.026, parent=bd, origin=(x, y, 1.95))

    def tail(p):
        d = S.cap(p, (0, -1.92, 3.0), (0, -2.22, 2.4), 0.10, 0.07)
        d = S.smin(d, S.cap(p, (0, -2.22, 2.4), (0, -2.24, 1.6), 0.07, 0.055), 0.05)
        return S.smin(d, S.ell(p, (0, -2.24, 1.32), (0.15, 0.15, 0.32)), 0.06)
    furry("CowTail", tail, (-0.4, -2.6, 0.8), (0.4, -1.6, 3.3), lambda v, n: mix(tile(wh, v), dk, S.ss(1.65, 1.5, v[:, 2])), res=0.022, bump=0.02, parent=bd, origin=(0, -1.92, 3.0))
    L.export_glb(os.path.join(OUT, "al_cow.glb"))


# ---------- the Collector ----------
ARM, ARM_D, BRASS, SEAM = "#2a2540", "#13111f", "#c8923a", "#a04aff"


def plate(v, edge, wear=5.0):
    """dark enamel, scratched, with brass where edge = 1; column 4 = 1 - glow"""
    c = mix(tile(S.lin(ARM), v), S.lin(ARM_D), S.ss(-0.3, 0.6, S.noise3(v, 1.6, 4)) * 0.8)
    c = mix(c, S.lin("#6a5a94"), S.ss(0.62, 0.8, S.noise3(v, wear, 9)) * 0.4)
    return mix(c, S.lin(BRASS) * (0.85 + 0.25 * S.noise3(v, 9, 3))[:, None], edge)


def armour(name, field, lo, hi, edge, seam=None, res=0.03, **k):
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v)
    ao = S.cavity(field, v, n)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    c = plate(v, edge(v)) * (0.25 + 0.75 * ao)[:, None]
    a = 1 - (seam(v) if seam else 0 * v[:, 0])
    c = mix(c, S.lin(SEAM), (1 - a) * 0.6)
    print(name, len(v))
    return S.add_mesh(name, v, f, L.mat("beast_plate", "#ffffff", 0.4), np.c_[c, a], normals=S.mesh_normals(v, f), **k)


def collector():
    L.reset()
    # ---------- body: a cuirass of narrow bands under one big breast plate, a round window in the chest ----------
    saw = lambda z, n: (z * n) % 1

    def torso(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0, 5.75), (1.75, 1.02, 1.20))
        d = S.smin(d, S.ell(q, (0, 0.05, 4.15), (1.02, 0.78, 1.25)), 0.45)
        d = S.smin(d, S.ell(q, (0, 0, 3.0), (1.20, 0.95, 0.70)), 0.30)
        lame = S.smax(d - 0.075 * (1 - saw(z, 2.6)), z - 4.95 + 0.25 * s, 0.03)                       # the bands of the belly
        br = S.smax(d - 0.13, 4.85 - 0.28 * s - z, 0.04)                                          # breast plate, cut to a point below
        br = S.smax(br, z - 6.75, 0.05)
        d = np.minimum(np.minimum(d, lame), br)
        d = S.smin(d, S.cap(q, (0, 0.98, 6.55), (0, 1.12, 4.95), 0.05, 0.09), 0.10)                   # keel
        for k in range(3):                                                                        # raised ribs on both sides of the breast plate
            d = S.smin(d, S.cap(q, (0.62 + 0.05 * k, 1.02 - 0.05 * k, 5.95 - 0.30 * k), (1.45 - 0.13 * k, 0.62 - 0.05 * k, 6.20 - 0.34 * k), 0.055, 0.03), 0.06)
        w = np.hypot(np.hypot(s, z - 5.72) - 0.44, f - 1.12) - 0.10
        d = S.smin(d, w, 0.03)
        d = S.smax(d, -S.smax(np.hypot(s, z - 5.72) - 0.36, 0.95 - f, 0.02), 0.02)
        nk = S.cap(q, (0, 0.0, 6.6), (0, 0.14, 7.5), 0.40, 0.33) - 0.05 * (1 - saw(z, 5.5))
        d = S.smin(d, nk, 0.04)
        for k in range(3):                                                                        # shoulder plates: three layers with a turned-up rim
            c = P(1.80 + 0.13 * k, 0, 6.42 - 0.26 * k)
            pl = np.abs(S.ell(q, c, (0.98 - 0.02 * k, 0.98 - 0.02 * k, 0.72))) - 0.05
            pl = S.smax(pl, c[2] - 0.03 - z + 0.20 * (s - c[0]), 0.03)
            rim = S.smax(np.abs(S.ell(q, c, (1.02, 1.02, 0.75))) - 0.075, np.abs(z - c[2] + 0.02 - 0.20 * (s - c[0])) - 0.06, 0.03)
            d = np.minimum(d, np.minimum(pl, rim))
        return d

    def tedge(v):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        e = S.ss(0.10, 0.03, saw(z, 2.6)) * (z < 4.85 - 0.2 * s) * (s < 1.5)
        e = np.maximum(e, S.ss(0.09, 0.05, np.abs(z - 4.88 + 0.28 * s)) * (s < 1.6))
        e = np.maximum(e, S.ss(0.05, 0.02, np.abs(np.hypot(s, z - 5.72) - 0.44) - 0.08) * (f > 0.9))
        for k in range(3):
            c = (1.80 + 0.13 * k, 0, 6.42 - 0.26 * k)
            e = np.maximum(e, S.ss(0.085, 0.055, np.abs(z - c[2] + 0.02 - 0.20 * (s - c[0]))) * (s > 1.0) * (np.hypot(s - c[0], f) > 0.93))
        return np.maximum(e, S.ss(0.12, 0.05, saw(z, 5.5)) * (z > 6.85) * (s < 0.6))

    def tseam(v):
        s, z = np.abs(v[:, 0]), v[:, 2]
        k = S.ss(0.94, 1.0, saw(z, 2.6)) * (z < 4.7 - 0.2 * s) * (s < 1.3) * 0.8
        return np.maximum(k, S.ss(0.40, 0.34, np.hypot(s, z - 5.72)) * (v[:, 1] > 0.6))
    tor = armour("CTorso", torso, (-3.2, -1.4, 2.2), (3.2, 1.6, 7.7), tedge, tseam, res=0.036)

    # ---------- head: a tall pale skull, a slit of a mouth from ear to ear, a brass loupe ----------
    HC, K = P(0, 0.22, 8.25), 1.12
    PALE, DEEP, LIL = S.lin("#d8ccd8"), S.lin("#6a5680"), S.lin("#a890b8")
    EY = P(0.235, 0.455, 0.07)

    def hq(p):
        return S.mirror((p - HC) / K)

    def full(q):
        d = S.ell(q, (0, -0.10, 0.42), (0.56, 0.66, 0.78))
        d = S.smin(d, S.ell(q, (0, 0.10, -0.14), (0.45, 0.48, 0.46)), 0.16)
        d = S.smin(d, S.ell(q, (0.37, 0.30, -0.10), (0.15, 0.16, 0.085)), 0.07)                   # cheekbones
        d = S.smin(d, S.cap(q, (0.05, 0.56, 0.20), (0.47, 0.34, 0.33), 0.060, 0.045), 0.05)        # angry brows
        d = S.smin(d, S.cap(q, (0, 0.55, 0.18), (0, 0.60, -0.10), 0.05, 0.055), 0.06)
        for k in range(4):                                                                        # folds over the skull
            a = 0.10 + 0.13 * k
            d = S.smax(d, -S.cap(q, (a, 0.47 - 0.10 * k, 0.55), (a * 1.25, -0.25, 1.05 - 0.05 * k), 0.016), 0.05)
        return d
    mz = lambda q: -0.33 + 0.26 * q[..., 0] ** 1.4                                               # the line of the mouth curls up

    def head(p):
        q = hq(p)
        d = full(q)
        d = S.smax(d, -S.ell(q, EY + P(0, 0.05, -0.01), (0.150, 0.16, 0.105)), 0.035)
        d = S.smax(d, -S.cap(q, (0.030, 0.66, -0.12), (0.055, 0.60, -0.20), 0.018), 0.012)
        d = S.smax(d, -S.smax(q[..., 2] - mz(q), -0.05 - q[..., 1], 0.03), 0.015)                # below the mouth is jaw
        return S.smax(d, -S.ell(q, (0, 0.12, -0.34), (0.37, 0.38, 0.14)), 0.02) * K * 0.9

    def skin(v, n):
        q = hq(v)
        c = mix(tile(PALE, v), LIL, S.ss(-0.2, 0.6, S.noise3(v, 2.2, 5)) * 0.6)
        c = mix(c, DEEP, S.ss(0.24, 0.10, np.linalg.norm((q - EY) * [1, 0.7, 1.2], axis=1)) * 0.95)
        c = mix(c, DEEP, S.ss(0.10, 0.01, np.abs(q[:, 2] - mz(q))) * (q[:, 1] > 0) * 0.8)
        c = mix(c, DEEP, S.ss(0.45, 1.2, q[:, 2]) * 0.55)
        ins = (S.ell(q, (0, 0.12, -0.34), (0.37, 0.38, 0.14)) < 0.012) * 1.0
        return mix(c, S.lin("#1a0820"), ins), ins
    hd = hide("CHead", head, HC + P(-0.85, -1.0, -0.75), HC + P(0.85, 1.0, 1.5), skin, 0.021, bump=0.010, parent=tor, origin=(0, 0.10, 7.45))

    def jaw(p):
        q = hq(p)
        d = S.ell(q, (0, 0.10, -0.30), (0.44, 0.47, 0.34))
        d = S.smin(d, S.ell(q, (0, 0.44, -0.58), (0.16, 0.14, 0.13)), 0.10)                       # long chin
        d = S.smax(d, q[..., 2] - mz(q) + 0.018, 0.015)
        return S.smax(d, -S.ell(q, (0, 0.12, -0.32), (0.37, 0.38, 0.13)), 0.02) * K * 0.9
    piv = HC + P(0, -0.10, -0.20) * K
    jw = hide("CJaw", jaw, HC + P(-0.65, -0.6, -0.95), HC + P(0.65, 0.85, 0.0), skin, 0.021, bump=0.008, parent=hd, origin=piv)
    for nm, sg, par, org in (("CTeethU", -1, hd, P(0, 0.10, 7.45)), ("CTeethL", 1, jw, piv)):         # very many, very neat teeth
        T = S.Tubes()
        for i in range(25):
            a = (i - 12) * 0.105
            x, y = math.sin(a) * 0.395, 0.10 + math.cos(a) * 0.405
            z = -0.33 + 0.26 * abs(x) ** 1.4 + (0.015 if sg < 0 else -0.03)
            T.horn([HC + P(x, y, z) * K, HC + P(x, y, z + sg * 0.05) * K, HC + P(x * 0.99, y, z + sg * 0.085) * K], 0.025, "#fff4d8", "#e8d8a8", n=8, seg=10, power=0.35)
        T.build(nm, L.mat("tooth", "#ffffff", 0.3), parent=par)
    for s in (1, -1):
        S.eyeball(f"CEye{'L' if s > 0 else 'R'}", HC + EY * [s, 1, 1] * K, 0.115 * K, (0.10 * s, 1, -0.06), L.mat("eye_c", "#ffffff", 0.05), parent=hd)

    # the loupe over his right eye, on a strap, with a second lens folded up
    LP = HC + (EY * [-1, 1, 1] + P(-0.01, 0.12, -0.005)) * K
    ax = P(-0.10, 1, -0.06) / np.linalg.norm(P(-0.10, 1, -0.06))

    def loupe(p):
        q = p - LP
        h = q @ ax
        r = np.linalg.norm(q - h[..., None] * ax, axis=-1)
        d = 9.0
        for h0, h1, r0 in ((-0.05, 0.12, 0.195), (0.10, 0.26, 0.225), (0.24, 0.31, 0.25)):
            d = np.minimum(d, S.smax(np.abs(r - r0 + 0.03) - 0.032, np.maximum(h0 - h, h - h1), 0.015))
        qq = (p - HC) / K
        band = S.smax(np.abs(S.ell(S.mirror(qq), (0, -0.10, 0.42), (0.575, 0.675, 0.795))) - 0.022, np.abs(qq[..., 2] - 0.10 - 0.10 * qq[..., 0]) - 0.045, 0.01) * K
        band = S.smax(band, -(np.linalg.norm(p - (LP + ax * 0.1), axis=-1) - 0.23), 0.01)
        band = S.smax(band, -S.smax(0.2 - qq[..., 1], -0.02 - qq[..., 0], 0.02), 0.02)
        k = LP + P(-0.20, 0.10, 0.27)
        ring = np.hypot(np.hypot(p[..., 0] - k[0], p[..., 2] - k[2]) - 0.15, p[..., 1] - k[1]) - 0.028
        return np.minimum(np.minimum(d, band), np.minimum(ring, S.cap(p, LP + P(-0.17, 0.10, 0.10), k + P(0.03, 0, -0.14), 0.03)))
    armour("CLoupe", loupe, HC + P(-0.95, -1.0, -0.4), HC + P(0.95, 1.1, 0.8), lambda v: 0.92 + 0 * v[:, 0], res=0.016, parent=hd)

    # ---------- one arm, hanging down from the origin: shoulder 0, elbow -2.1, wrist -4.1 ----------
    E0, W0 = P(0, 0, -2.1), P(0, 0, -4.1)

    def up(p):
        z = p[..., 2]
        d = S.cap(p, (0, 0, -0.1), E0, 0.52, 0.36)
        for k in range(5):
            z0 = -0.35 - 0.33 * k
            d = np.minimum(d, S.smax(S.cap(p, (0, 0, -0.1), E0, 0.56, 0.40) + 0.10 * (z0 - z), np.maximum(z - z0, z0 - 0.30 - z), 0.02))
        return d
    ua = armour("CArm", up, (-0.75, -0.75, -2.65), (0.75, 0.75, 0.6), lambda v: S.ss(0.07, 0.04, np.abs(((-0.35 - v[:, 2]) / 0.33 + 0.12) % 1 - 0.06) * 0.33) * (v[:, 2] > -1.95) * (v[:, 2] < -0.3), lambda v: S.ss(0.80, 0.98, ((-0.35 - v[:, 2]) / 0.33) % 1) * (v[:, 2] > -1.95) * (v[:, 2] < -0.35) * 0.5, res=0.032, origin=(0, 0, 0))

    def fore(p):
        z = p[..., 2]
        d = S.cap(p, E0, W0, 0.38, 0.27)
        t = np.clip((-2.35 - z) / 1.65, 0, 1)
        v_ = S.smax(np.hypot(p[..., 0], p[..., 1]) - (0.50 - 0.16 * t + 0.10 * S.ss(0.85, 1, t)), np.maximum(z + 2.35, -4.02 - z), 0.04)       # vambrace with a flared cuff
        d = np.minimum(d, v_)
        cop = S.smin(S.ell(p, E0 + P(0, -0.06, 0), (0.50, 0.50, 0.44)), S.cap(p, E0 + P(0, -0.35, 0), E0 + P(0, -0.98, 0.16), 0.20, 0.02), 0.14)          # elbow with a spike
        d = S.smin(d, cop, 0.03)
        for a in (0.0, 2.1, 4.2):
            d = S.smin(d, S.cap(p, (math.sin(a) * 0.48, math.cos(a) * 0.48, -2.5), (math.sin(a) * 0.38, math.cos(a) * 0.38, -3.85), 0.05, 0.03), 0.05)
        return d
    fa = armour("CFore", fore, (-0.75, -1.2, -4.5), (0.75, 0.75, -1.5), lambda v: np.maximum(S.ss(0.06, 0.03, np.abs(v[:, 2] + 2.40)), np.maximum(S.ss(0.09, 0.05, np.abs(v[:, 2] + 3.97)), S.ss(-0.65, -0.80, v[:, 1]))), lambda v: S.ss(0.03, 0.01, np.abs(v[:, 2] + 3.1)) * 0.8, res=0.032, parent=ua, origin=E0)
    PC = W0 + P(0, 0.02, -0.50)

    def palm(p):
        d = S.cap(p, W0 + P(0, 0, 0.2), W0 + P(0, 0, -0.15), 0.27, 0.28)
        d = S.smin(d, S.ell(p, PC, (0.47, 0.22, 0.44)), 0.12)
        d = np.minimum(d, S.smax(S.ell(p, PC + P(0, -0.06, 0.02), (0.50, 0.25, 0.46)), p[..., 1] + 0.02, 0.03))       # plate on the back of the hand
        for k in range(4):
            d = S.smin(d, S.ell(p, PC + P((k - 1.5) * 0.235, -0.05, -0.33 - 0.03 * (1.5 - abs(k - 1.5))), (0.14, 0.18, 0.15)), 0.04)
        return S.smin(d, S.ell(p, PC + P(-0.33, 0.10, 0.06), (0.20, 0.18, 0.27)), 0.08)
    kn = lambda v: S.ss(0.06, 0.03, np.abs(v[:, 1] + 0.0)) * (np.abs(v[:, 0]) > 0.30) * 0.9
    ha = armour("CHand", palm, PC - P(0.75, 0.5, 0.7), PC + P(0.75, 0.55, 0.95), kn, res=0.024, parent=fa, origin=W0)
    for k in range(5):
        if k < 4:
            a = PC + P((k - 1.5) * 0.245, 0.0, -0.42 - 0.03 * (1.5 - abs(k - 1.5)))
            ln = (0.40, 0.55, 0.58, 0.50)[k]
            b = a + P((k - 1.5) * 0.03, 0.02, -ln)
            e = b + P((k - 1.5) * 0.01, 0.05, -ln * 1.10)
        else:
            a, b = PC + P(-0.45, 0.12, 0.02), PC + P(-0.74, 0.22, -0.28)
            e = b + P(-0.10, 0.06, -0.42)

        def seg(p, a, b, ra, rb, tip):
            u = b - a
            t = ((p - a) @ u) / (u @ u)
            d = S.cap(p, a, b, ra, rb)
            return d if tip else S.smin(np.minimum(d, S.smax(d - 0.03, np.abs(t - 0.45) - 0.32, 0.02)), S.ell(p, b, (rb * 1.2,) * 3), 0.03)
        lo = lambda a, b: (np.minimum(a, b) - 0.26, np.maximum(a, b) + 0.26)
        A = armour(f"CF{k}A", lambda p, a=a, b=b: seg(p, a, b, 0.135, 0.12, False), *lo(a, b), lambda v, b=b: S.ss(0.17, 0.13, np.linalg.norm(v - b, axis=1)), res=0.022, parent=ha, origin=a)
        armour(f"CF{k}B", lambda p, b=b, e=e: seg(p, b, e, 0.125, 0.02, True), *lo(b, e), lambda v, b=b, e=e: S.ss(0.45, 0.75, ((v - b) @ (e - b)) / ((e - b) @ (e - b))), res=0.022, parent=A, origin=b)
    L.export_glb(os.path.join(OUT, "al_collector.glb"))


if __name__ == "__main__":
    for w in sys.argv[1:] or ["cow", "collector"]:
        globals()[w]()
