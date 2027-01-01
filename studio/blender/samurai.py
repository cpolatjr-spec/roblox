"""Samurai kit: six katanas (one per rarity tier) and samurai outfits for the blocky characters. Original designs.

    import samurai as Z;  Z.ronin(b, skin, rig);  b.head(...);  hair.add(...);  C.finish(b, rig, name)
    Z.KATANAS["legendary"](b)      # blade along +Z, origin in the middle of the grip, flat side to -Y, cutting edge to +X
Katanas: common, rare, epic, legendary, mythic, secret. Outfits: wanderer, tide, storm, ronin, shogun, hana.
Models: .venv/bin/python blender/samurai.py [names] -> assets/katana_<tier>.glb, saya_<tier>.glb, outfit_<name>.glb
Special material names for the page: galaxy_* (starry shader), rainbow_* (shifting colours).
The Shogun's helmet and iron mask are separate objects (Kabuto, Menpo), so the mask can fall off in the film.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
from clothes import SIDES, X90, Y90, m, shade  # noqa: E402

PI = math.pi
A = np.array


# ---------- building blocks ----------
def tube(b, P, r, mt, bone=None, seg=10, flat=1.0):
    """Round bar along the points P; r = radius or a function of 0..1. Ends are closed."""
    P = A(P, float)
    n = len(P)
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
    N = np.cross(T[0], [0.31, 0.92, 0.23])
    t = bmesh.new()
    rows = []
    for i in range(n):
        N = N - T[i] * (N @ T[i])
        N = N / np.linalg.norm(N)
        B = np.cross(T[i], N)
        k = r(i / (n - 1)) if callable(r) else r
        rows.append([t.verts.new(P[i] + (N * math.cos(a) + B * math.sin(a) * flat) * k) for a in np.linspace(0, 2 * PI, seg, endpoint=False)])
    for i in range(n - 1):
        for j in range(seg):
            t.faces.new((rows[i][j], rows[i][(j + 1) % seg], rows[i + 1][(j + 1) % seg], rows[i + 1][j]))
    t.faces.new(rows[0][::-1])
    t.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    b._merge(t, mt, bone, smooth=True)


def spiral(c, r, turns, a0=0.0, n=26, y=0.0, sgn=1):
    """Curl in the x-z plane, from the outside in."""
    t = np.linspace(0, 1, n)
    g = a0 + sgn * 2 * PI * turns * t
    k = r * (1 - 0.88 * t)
    return np.stack([c[0] + np.cos(g) * k, np.full(n, c[1] + y), c[2] + np.sin(g) * k], -1)


def blossom(b, p, r, mt, core, bone=None, y=-1, a0=0.0):
    """Cherry blossom: five notched petals lying flat against the cloth."""
    for k in range(5):
        a = a0 + 2 * PI * k / 5
        for q in (-0.20, 0.20):
            b.sphere((p[0] + math.sin(a + q) * r * 0.60, p[1], p[2] + math.cos(a + q) * r * 0.60), r * 0.46, mt, bone, scale=(0.62, 0.16, 1.0), rot=(0, a + q * 0.6, 0), seg=10)
    b.sphere((p[0], p[1] + 0.03 * y, p[2]), r * 0.22, core, bone, scale=(1, 0.5, 1), seg=8)


def waves(b, x0, x1, z0, z1, y, r, mt, bone):
    """Overlapping wave arches, the classic Japanese sea pattern."""
    row = 0
    z = z0
    while z < z1:
        x = x0 + (r if row % 2 else 0)
        while x <= x1 + 1e-6:
            for k in (1.0, 0.66, 0.33):
                tube(b, [(x + math.cos(a) * r * k * 0.94, y, z + math.sin(a) * r * k * 0.94) for a in np.linspace(0, PI, 11)], 0.013, mt, bone, seg=6)
            x += 2 * r
        z += r * 0.62
        row += 1


# ---------- katanas ----------
GRIP, LEN = 0.68, 4.3                                    # half the grip, length of the blade


def katana(b, steel, edge, wrap, under, fit, curve=0.50, w=0.36, th=0.075, wave=0.05, waves_n=9, blade_mt=None, edge_mt=None, spine=None, tassel=None, ridge=None):
    """The parts every katana shares: curved blade with ridge line and tempered edge, collar, wrapped grip, pommel."""
    bl = blade_mt or m("metal", steel, 0.22, 1.0)
    ed = edge_mt or m("metal", edge, 0.35, 1.0)
    fi, un = m("metal", fit, 0.32, 1.0), m("leather", under, 0.6)
    cord = m("cloth", wrap, 0.85)
    z0 = GRIP + 0.10

    def P(s, q, side, out=0.0):
        """s along the blade, q across it: 0 = cutting edge, 1 = back."""
        tip = max(0.0, (s - 0.90) / 0.10)
        ww = w * (1 - 0.16 * s)
        x = -curve * s * s + ww * (0.5 - (q + (1 - q) * tip ** 1.7))
        h = th * (q / 0.62 if q < 0.62 else 1 - 0.45 * (q - 0.62) / 0.38) * (1 - 0.25 * s) * (1 - tip ** 2)
        if spine and q > 0.62:
            x -= spine(s) * (q - 0.62) / 0.38
        return (x, side * (h + out), z0 + s * LEN)

    def grid(f, nu, nv, mt, smooth):
        t = bmesh.new()
        g = [[t.verts.new(f(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
        for j in range(nv):
            for i in range(nu):
                t.faces.new((g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1]))
        b._merge(t, mt, None, smooth)
    n = 110
    for side in (1, -1):
        fl = (lambda u: 1 - u) if side > 0 else (lambda u: u)
        grid(lambda u, v, side=side, fl=fl: P(v, 0.62 * fl(u), side), 4, n, bl, True)                                # bevel
        grid(lambda u, v, side=side, fl=fl: P(v, 0.62 + 0.38 * fl(u), side), 3, n, bl, True)                         # flat
        hm = lambda s: 0.27 + wave * math.sin(s * 2 * PI * waves_n) + wave * 0.5 * math.sin(s * 2 * PI * waves_n * 2.3 + 1)
        grid(lambda u, v, side=side, fl=fl: P(v, hm(v) * fl(u), side, 0.004), 3, n, ed, True)                         # tempered edge
        if ridge:
            tube(b, [P(s, 0.80, side, 0.0) for s in np.linspace(0.02, 0.80, 40)], 0.016, ridge, seg=6)
    grid(lambda u, v: P(v, 1.0, 1 - 2 * u), 1, n, bl, False)                                                         # back
    b.box((0, 0, z0 + 0.10), (w * 1.10, th * 2.9, 0.26), fi, bevel=0.03)                                              # collar
    # grip: ray skin, crossed cord with diamond gaps, ornaments, pommel
    b.cyl((0, 0, 0), 0.135, GRIP * 2, un, seg=24)
    for i in range(int(GRIP * 2 / 0.075)):
        for k in range(8):
            a = k * PI / 4 + (i % 2) * PI / 8
            b.sphere((math.cos(a) * 0.135, math.sin(a) * 0.135, -GRIP + 0.04 + i * 0.075), 0.018, un, seg=6)
    for s in (1, -1):
        for ph in (0, PI):
            t = np.linspace(0, 1, 150)
            g = s * 2 * PI * 3.5 * t + ph
            rr = 0.150 + 0.014 * np.sin(g * 2 + (0 if s > 0 else PI))
            tube(b, np.stack([np.cos(g) * rr, np.sin(g) * rr, -GRIP + 0.03 + (2 * GRIP - 0.06) * t], -1), 0.040, cord, seg=8, flat=0.55)
    for s in (1, -1):
        b.sphere((0, -0.165 * s, 0.10 * s), 0.055, fi, scale=(0.7, 0.5, 2.0), seg=12)
        b.cyl((0, 0, s * (GRIP - 0.03)), 0.175, 0.12, fi, seg=28)
    b.sphere((0, 0, -GRIP - 0.06), 0.175, fi, scale=(1, 1, 0.62), seg=24)
    if tassel:
        ta = m("cloth", tassel, 0.85)
        p = A([0.02, -0.02, -GRIP - 0.14])
        tube(b, [p, p + [0.10, 0, -0.16], p + [0.06, 0, -0.34], p + [0.09, 0, -0.46]], 0.022, ta, seg=8)
        b.sphere(tuple(p + [0.09, 0, -0.48]), 0.065, fi, seg=12)
        for k in range(16):
            a = k * 2.4
            q = 0.045 * math.sqrt(k / 16)
            tube(b, [p + [0.09 + math.cos(a) * q, math.sin(a) * q, -0.52], p + [0.10 + math.cos(a) * q * 2.2, math.sin(a) * q * 2.2, -0.98 - 0.05 * (k % 3)]], 0.014, ta, seg=5)
    return P, z0


def disc(b, r, mt, z, h=0.07, seg=48):
    b.cyl((0, 0, z), r, h, mt, seg=seg)


def common(b):
    """Plain grey steel, round iron guard."""
    ir = m("metal", "#55585e", 0.55, 1.0)
    P, z = katana(b, "#a9afb8", "#dfe4ea", "#5a3c26", "#cabd9c", "#55585e", wave=0.02, waves_n=7)
    disc(b, 0.40, ir, z - 0.06)
    b.cyl((0, 0, z - 0.06), 0.43, 0.045, m("metal", "#777b82", 0.5, 1.0), seg=48)
    for k in range(8):
        a = k * PI / 4
        b.sphere((math.cos(a) * 0.33, math.sin(a) * 0.33, z - 0.02), 0.03, m("metal", "#8c9098", 0.4, 1.0), seg=8)


def rare(b):
    """Blue: a sea blade, wave curls on the guard and along the back."""
    si, gl = m("metal", "#9fd0e8", 0.25, 1.0), m("glow", "#38b8ff", 0.3, emit=1.6)
    P, z = katana(b, "#3c7fc4", "#7fdcff", "#1c4f9c", "#e4eef4", "#9fd0e8", edge_mt=gl, wave=0.10, waves_n=6, tassel="#2f8fe0", ridge=si)
    disc(b, 0.30, si, z - 0.06, 0.09)
    for k in range(8):                                                                                              # wave curls around the guard, lying flat
        a = k * PI / 4
        S = spiral((0, 0, 0), 0.17, 1.35, a0=PI * 0.9, sgn=-1)
        R = A([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        q = (S[:, [0, 2]] + [0.36, 0.0]) @ R.T
        tube(b, np.stack([q[:, 0], q[:, 1], np.full(len(q), z - 0.06)], -1), lambda t: 0.045 * (1 - 0.5 * t), si, seg=8)
        b.sphere((math.cos(a + 0.35) * 0.56, math.sin(a + 0.35) * 0.56, z - 0.05), 0.030, gl, seg=8)
    for i in range(6):                                                                                              # breaking waves on the back of the blade
        s = 0.07 + 0.105 * i
        p = P(s, 1.0, 1)
        r = 0.20 - 0.021 * i
        base = A([[p[0] + 0.12, 0, p[2] - r * 2.6], [p[0] + 0.02, 0, p[2] - r * 1.7], [p[0] - r * 0.10, 0, p[2] - r * 0.7]])
        S = spiral((p[0] - r * 0.72, 0, p[2]), r * 0.66, 1.0, a0=-0.45, sgn=1)
        tube(b, np.r_[base, S], lambda t, r=r: r * 0.42 * (1 - 0.80 * t) + 0.008, si, seg=8)
        tube(b, np.r_[base, S] + [0, -r * 0.34, 0], lambda t, r=r: r * 0.09 * (1 - 0.6 * t) + 0.004, gl, seg=6)
        b.sphere((p[0] - r * 1.75, 0.03 * (-1) ** i, p[2] + r * 0.9), 0.028, gl, seg=8)
    b.sphere((0, 0, -GRIP - 0.16), 0.09, gl, seg=16)


def bolt(p0, p1, n, amp, rnd):
    p0, p1 = A(p0, float), A(p1, float)
    P = [p0]
    for i in range(1, n):
        P.append(p0 + (p1 - p0) * i / n + [rnd.uniform(-amp, amp), rnd.uniform(-amp, amp), rnd.uniform(-amp, amp) * 0.4])
    return P + [p1]


def epic(b):
    """Purple: a storm blade with a jagged back, a lightning bolt in the steel and sparks around it."""
    rnd = random.Random(5)
    dk, gl = m("metal", "#4a2a86", 0.3, 1.0), m("glow", "#b45cff", 0.3, emit=2.0)
    wh = m("glow", "#e6c8ff", 0.3, emit=2.2)
    cr = m("glow", "#8a3cf0", 0.2, emit=0.7)
    P, z = katana(b, "#7a4ac8", "#d9a8ff", "#2c1650", "#c9b2ec", "#4a2a86", edge_mt=gl, wave=0.07, waves_n=13, tassel="#9a4cf0",
                  spine=lambda s: 0.15 * (1 - (s * 6 % 1)) * (0.06 < s < 0.80))
    for side in (1, -1):                                                                                            # zigzag inlay
        Q = [P(0.05 + 0.80 * i / 16, 0.70 + 0.14 * (-1) ** i, side, 0.004) for i in range(17)]
        for i in range(16):
            tube(b, [Q[i], (A(Q[i]) + A(Q[i + 1])) / 2, Q[i + 1]], 0.020, wh, seg=6)
    for k in range(6):                                                                                              # jagged star guard
        a = k * PI / 3
        b.cyl((math.cos(a) * 0.38, math.sin(a) * 0.38, z - 0.06), 0.15, 0.50, dk, radius2=0.01, seg=4, rot=(0, PI / 2, a))
        b.cyl((math.cos(a + PI / 6) * 0.30, math.sin(a + PI / 6) * 0.30, z - 0.06), 0.08, 0.28, gl, radius2=0.01, seg=4, rot=(0, PI / 2, a + PI / 6))
    disc(b, 0.28, dk, z - 0.06, 0.14, 6)
    for x, h, t in ((0.19, 0.62, 0.42), (-0.21, 0.74, -0.42), (0.10, 0.40, 0.15), (-0.12, 0.44, -0.15)):               # crystals by the collar
        for y in (1, -1):
            b.cyl((x, 0.10 * y, z + h * 0.42), 0.075, h, cr, radius2=0.004, seg=6, rot=(-0.16 * y, t, 0))
    for k in range(5):                                                                                              # arcs jumping along the blade
        s = 0.12 + 0.16 * k
        c0, c1 = A(P(s, 0.0, 1)), A(P(s + 0.17, 1.0, 1))
        y = 0.20 * (-1) ** k
        mid = (c0 + c1) / 2 + [0.10 * (-1) ** k, -y * 1.2, 0]
        tube(b, bolt(c0, mid, 4, 0.05, rnd) + bolt(mid, c1, 4, 0.05, rnd)[1:], 0.013, wh, seg=5)


def legendary(b):
    """Gold: a golden dragon winds up the blade, flames burn on its back."""
    go, dg = m("metal", "#ffc244", 0.24, 1.0), m("metal", "#b8791c", 0.32, 1.0)
    fl, hot = m("glow", "#ff5a10", 0.4, emit=2.0), m("glow", "#ffb42a", 0.4, emit=2.0)
    cr = m("gloss", "#9c1414", 0.3)
    P, z = katana(b, "#e8a02c", "#ffd45a", "#8c1c1c", "#f2dca0", "#ffc244", edge_mt=hot, wave=0.08, waves_n=10, tassel="#d02a20")
    for ring, (n, r, ln, mt) in enumerate(((16, 0.30, 0.30, go), (16, 0.24, 0.20, dg))):                               # chrysanthemum guard
        for k in range(n):
            a = 2 * PI * (k + 0.5 * ring) / n
            b.sphere((math.cos(a) * r, math.sin(a) * r, z - 0.07 + 0.035 * ring), ln * 0.62, mt, scale=(1.0, 0.34, 0.22), rot=(0, 0, a), seg=12)
    disc(b, 0.17, go, z - 0.03, 0.10)
    for i in range(12):                                                                                             # flames on the back
        s = 0.40 + 0.043 * i
        p = A(P(s, 0.92, 1))
        h = 0.42 * (0.65 + 0.35 * math.sin(i * 2.1)) * (1.1 - 0.5 * s)
        t = np.linspace(0, 1, 12)
        Q = np.stack([p[0] - 0.34 * h * 1.6 * np.sin(t * 1.6), 0 * t, p[2] + h * (1.35 * t ** 1.4)], -1)
        tube(b, Q, lambda t, h=h: 0.17 * h * (1 - t) ** 0.8 * (0.6 + 0.8 * t) + 0.003, fl if i % 2 else hot, seg=8, flat=0.5)
    # the dragon: body winding around the blade, scales, back spikes, four-clawed feet, head
    n = 170
    t = np.linspace(0, 1, n)
    g = 2 * PI * 2.4 * t + PI * 0.65
    s = 0.02 + 0.50 * t
    cx = A([(A(P(k, 0.0, 1)) + A(P(k, 1.0, 1)))[0] / 2 for k in s])
    R = 0.31 - 0.03 * t
    D = np.stack([cx + np.cos(g) * R * 1.08, np.sin(g) * R * 0.78, z + 0.10 + s * LEN], -1)
    rad = lambda u: 0.026 + 0.098 * min(1, u * 2.6) ** 0.8
    tube(b, D, rad, cr, seg=14)
    T = np.gradient(D, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    for i in range(6, n - 3, 2):
        out = A([D[i][0] - cx[i], D[i][1] * 1.3, 0])
        out /= np.linalg.norm(out)
        up = np.cross(T[i], out)
        k = rad(i / n)
        if i % 6 == 0:                                                                                              # back spikes
            q = D[i] + out * k
            tube(b, [q, q + out * k * 0.8 - T[i] * k * 0.5, q + out * k * 1.5 - T[i] * k * 1.5], lambda u, k=k: k * 0.34 * (1 - u) + 0.002, fl, seg=6)
        for a in (-1.15, -0.55, 0.55, 1.15):                                                                          # scales
            dn = out * math.cos(a) + up * math.sin(a)
            b.sphere(tuple(D[i] + dn * k * 0.90), k * 0.40, cr if (i // 2) % 2 else go, scale=(1, 1, 1), seg=6)
    h0, f = D[-1], T[-1] * 0.45 + A([0.55, -0.75, 0.30])
    f = f / np.linalg.norm(f)
    side = np.cross(f, [0, 0, 1.0]); side /= np.linalg.norm(side)
    up = np.cross(side, f)
    hs = 1.75                                                                                                        # size of the head
    at = lambda x, y, zz: h0 + (side * x + f * y + up * zz) * hs
    tube(b, [at(0, -0.10, 0), at(0, 0.04, 0.05), at(0, 0.14, 0.06)], lambda u: hs * (0.095 + 0.035 * math.sin(u * PI)), cr, seg=14)
    tube(b, [at(0, 0.10, 0.075), at(0, 0.24, 0.065), at(0, 0.37, 0.055), at(0, 0.42, 0.05)], lambda u: hs * (0.105 - 0.045 * u), cr, seg=14, flat=0.72)      # snout
    tube(b, [at(0, 0.06, -0.02), at(0, 0.20, -0.075), at(0, 0.33, -0.115)], lambda u: hs * (0.072 - 0.034 * u), dg, seg=12, flat=0.6)                         # open jaw
    b.sphere(tuple(at(0, 0.22, -0.01)), hs * 0.055, fl, seg=12)                                                            # fire in the mouth
    for q in (1, -1):
        b.sphere(tuple(at(0.085 * q, 0.16, 0.125)), hs * 0.030, hot, seg=10)                                               # eyes
        tube(b, [at(0.05 * q, 0.24, 0.165), at(0.105 * q, 0.15, 0.175), at(0.13 * q, 0.04, 0.17)], hs * 0.020, dg, seg=8)     # brow
        b.sphere(tuple(at(0.04 * q, 0.40, 0.105)), hs * 0.026, dg, seg=8)                                                  # nostril
        tube(b, [at(0.06 * q, 0.04, 0.13), at(0.12 * q, -0.10, 0.24), at(0.13 * q, -0.26, 0.29), at(0.19 * q, -0.40, 0.40)], lambda u: hs * (0.032 * (1 - u) + 0.004), dg, seg=8)   # antlers
        tube(b, [at(0.125 * q, -0.16, 0.26), at(0.20 * q, -0.20, 0.36)], lambda u: hs * (0.018 * (1 - u) + 0.003), dg, seg=6)
        w = np.linspace(0, 1, 16)
        tube(b, [at(q * (0.06 + 0.26 * k), 0.38 + 0.10 * math.sin(k * 3) - 0.12 * k, 0.04 + 0.10 * math.sin(k * 6.5)) for k in w], lambda u: hs * (0.012 * (1 - 0.7 * u)), hot, seg=6)   # whiskers
        for y, zz in ((0.38, 0.0), (0.30, 0.005), (0.23, 0.01)):
            b.cyl(tuple(at(0.045 * q, y, zz)), 0.004, 0.06 * hs, m("plain", "#fff6dc", 0.4), radius2=0.013 * hs, seg=6)          # teeth
        for k in range(4):                                                                                          # mane
            tube(b, [at(0.07 * q, -0.02, 0.10 - 0.05 * k), at((0.17 + 0.02 * k) * q, -0.14, 0.13 - 0.07 * k), at((0.22 + 0.01 * k) * q, -0.30, 0.14 - 0.10 * k)], lambda u: hs * (0.032 * (1 - u) + 0.003), fl, seg=6)
    for u0, sg in ((0.42, 1), (0.74, -1)):                                                                            # claws gripping the blade
        i = int(u0 * n)
        for q in (-1, 0, 1):
            p = D[i] + [0, 0, 0.06 * q]
            tube(b, [p, p * [1, 1, 1] + A([cx[i] - p[0], -p[1] * 1.0, 0.0]) * 0.5 + [0, 0, 0.08 * q], [cx[i], np.sign(D[i][1]) * 0.09, p[2] + 0.10 * q]], lambda u: 0.030 * (1 - 0.75 * u), dg, seg=7)


def mythic(b):
    """Blood red: black steel full of glowing cracks, a demon face for a guard and a broken chain."""
    rnd = random.Random(11)
    bk, ir = m("metal", "#1c1a20", 0.34, 1.0), m("metal", "#5c5660", 0.35, 1.0)
    rd, ho = m("glow", "#ff1a24", 0.4, emit=2.2), m("plain", "#e8dcc4", 0.45)
    P, z = katana(b, "#2a2228", "#ff3a3a", "#141014", "#8c0f16", "#5c5660", edge_mt=rd, wave=0.09, waves_n=17, w=0.44, th=0.09,
                  blade_mt=bk, spine=lambda s: 0.17 * (s * 9 % 1) ** 1.5 * (0.05 < s < 0.83))
    for side in (1, -1):                                                                                            # cracks
        for i in range(9):
            s, q, hd = 0.05 + 0.095 * i, 0.32, 1
            Q = [P(s, q, side, 0.005)]
            for k in range(5):
                s += rnd.uniform(0.004, 0.022)
                q = min(0.98, q + rnd.uniform(0.06, 0.18))
                Q.append(P(s, q, side, 0.005))
            for k in range(len(Q) - 1):
                tube(b, [Q[k], Q[k + 1]], 0.017 - 0.002 * k, rd, seg=5)
    # demon face on both sides of the guard
    b.box((0, 0, z - 0.02), (0.80, 0.34, 0.34), bk, bevel=0.10, seg=4)
    for y in (1, -1):
        b.sphere((0, 0.14 * y, z + 0.02), 0.30, bk, scale=(1.15, 0.52, 0.85), seg=24)
        b.sphere((0, 0.30 * y, z - 0.03), 0.075, ir, scale=(1.0, 0.8, 0.8), seg=12)                                    # nose
        for q in (1, -1):
            b.sphere((0.15 * q, 0.275 * y, z + 0.075), 0.062, rd, scale=(1.25, 0.5, 0.6), rot=(0, 0.45 * q, 0), seg=12)  # eyes
            tube(b, [(0.04 * q, 0.30 * y, z + 0.07), (0.15 * q, 0.31 * y, z + 0.16), (0.30 * q, 0.24 * y, z + 0.20)], lambda u: 0.036 * (1 - 0.4 * u), ir, seg=8)
            tube(b, [(0.17 * q, 0.24 * y, z - 0.17), (0.19 * q, 0.31 * y, z - 0.09), (0.18 * q, 0.31 * y, z + 0.02)], lambda u: 0.036 * (1 - u) + 0.003, ho, seg=8)  # tusks
        for k in range(6):
            b.cyl((-0.125 + 0.05 * k, 0.275 * y, z - 0.135), 0.021, 0.07, ho, radius2=0.004, seg=6, rot=(PI, 0, 0))
        b.box((0, 0.26 * y, z - 0.17), (0.36, 0.06, 0.05), ir, bevel=0.02)
    for q in (1, -1):                                                                                               # big horns
        t = np.linspace(0, 1, 26)
        H_ = np.stack([q * (0.30 + 0.50 * np.sin(t * 1.9)), 0 * t, z + 0.06 + 0.95 * t ** 1.35], -1)
        tube(b, H_, lambda u: 0.095 * (1 - u) ** 0.8 + 0.004, bk, seg=12)
        for k in range(2, 13, 2):
            c = H_[k]
            b.cyl(tuple(c), 0.10 * (1 - k / 26), 0.028, ir, rot=(0, q * (0.9 - 0.05 * k), 0), seg=14)
        tube(b, H_[17:] + [0, 0, 0.0], lambda u: 0.036 * (1 - u) + 0.006, rd, seg=8)
        b.cyl((0.46 * q, 0, z - 0.08), 0.07, 0.30, ir, radius2=0.004, seg=8, rot=(0, q * 1.9, 0))
    for k in range(7):                                                                                              # chain
        a = k * 0.33
        c = A([0.06 + 0.10 * math.sin(a * 2), 0, -GRIP - 0.22 - 0.145 * k])
        L_ = [(math.cos(g) * 0.052, 0, math.sin(g) * 0.092) for g in np.linspace(0, 2 * PI * (0.82 if k == 6 else 1.0), 16)]
        tube(b, [c + ([p[0], 0, p[2]] if k % 2 else [0, p[0], p[2]]) for p in L_], 0.021, ir, seg=7)


def secret(b):
    """Secret: a whole galaxy inside the blade, planets circling the guard, pieces of the broken swords floating beside it."""
    ga, ra = L.mat("galaxy_blade", "#20104a", 0.2), L.mat("rainbow_edge", "#ffffff", 0.3)
    wh, go = m("metal", "#eef2ff", 0.18, 1.0), m("metal", "#ffd98a", 0.22, 1.0)
    st = m("glow", "#dff4ff", 0.3, emit=2.4)
    P, z = katana(b, "#20104a", "#ffffff", "#f4f2ff", "#3a2a7a", "#ffd98a", blade_mt=ga, edge_mt=ra, wave=0.06, waves_n=8, w=0.50, th=0.10, ridge=ra, curve=0.56)
    for k, (r, tx, ty, mt, rr) in enumerate(((0.62, 0.42, 0.20, go, 0.026), (0.48, -0.55, -0.35, wh, 0.022), (0.36, 0.25, 0.60, ra, 0.024))):    # rings
        g = np.linspace(0, 2 * PI, 72)
        Q = np.stack([np.cos(g) * r, np.sin(g) * r, np.zeros(72)], -1)
        cx, sx, cy, sy = math.cos(tx), math.sin(tx), math.cos(ty), math.sin(ty)
        M = A([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ A([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        Q = Q @ M.T + [0, 0, z]
        tube(b, Q, rr, mt, seg=8)
        for j, (a, pr, col) in enumerate((((10, 0.085, "#ff9a5a"), (47, 0.050, "#8ff0c8")), ((25, 0.070, "#ff6ab8"), (60, 0.045, "#ffe07a")), ((5, 0.050, "#6ab8ff"),))[k]):
            b.sphere(tuple(Q[a]), pr, m("glow", col, 0.4, emit=0.8), seg=16)
            if pr > 0.08:                                                                                           # the planet with a ring
                b.cyl(tuple(Q[a]), pr * 1.9, 0.008, go, seg=28, rot=(0.5, 0.3, 0))
    b.sphere((0, 0, z - 0.04), 0.20, ga, seg=24)
    for k in range(4):                                                                                              # star behind the collar
        a = k * PI / 2
        b.cyl((math.cos(a) * 0.26, 0, z - 0.02 + math.sin(a) * 0.26), 0.075, 0.42, st, radius2=0.003, seg=4, rot=(0, PI / 2 - a, 0))
    rnd = random.Random(3)
    for i in range(15):                                                                                             # floating splinters, big near the guard
        s = 0.10 + 0.055 * i
        p = A(P(s, 1.0 if i % 3 else 0.0, 1))
        d = -1 if i % 3 else 1
        k = 0.11 * (1.15 - 0.7 * s)
        c = p + [d * (0.13 + 0.10 * rnd.random()), rnd.uniform(-0.10, 0.10), 0]
        rt = (rnd.uniform(-0.3, 0.3), d * rnd.uniform(0.1, 0.6), 0)
        b.cyl(tuple(c), k * 0.52, k * 2.4, ga if i % 2 else ra, radius2=0.003, seg=4, rot=rt)
    for i in range(22):                                                                                             # tiny stars
        a, s = rnd.uniform(0, 2 * PI), rnd.uniform(0, 1.0)
        c = A(P(s, 0.5, 1)) * [1, 0, 1] + [math.cos(a) * rnd.uniform(0.35, 0.6), math.sin(a) * 0.35, 0]
        r = rnd.uniform(0.010, 0.026)
        for rt in ((0, 0, 0), (0, PI / 2, 0)):
            b.sphere(tuple(c), r, st, scale=(0.35, 0.35, 2.6), rot=rt, seg=6)
    g = np.linspace(-2.2, 2.2, 26)                                                                                    # crescent moon pommel
    tube(b, np.stack([np.sin(g) * 0.20, 0 * g, -GRIP - 0.33 - np.cos(g) * 0.20], -1), lambda u: 0.058 * math.sin(PI * u) + 0.004, go, seg=10)
    b.sphere((0, 0, -GRIP - 0.31), 0.062, st, seg=12)


KATANAS = dict(common=common, rare=rare, epic=epic, legendary=legendary, mythic=mythic, secret=secret)
# sheath: lacquer, fittings, cord, glow of the ornament
SAYA = dict(common=("#33271e", "#55585e", "#5a3c26", None), rare=("#123c7c", "#9fd0e8", "#2f8fe0", "#38b8ff"), epic=("#24104a", "#7a5ac0", "#9a4cf0", "#b45cff"),
            legendary=("#7a1216", "#ffc244", "#e8b040", "#ffb030"), mythic=("#121014", "#5c5660", "#8c0f16", "#ff1a24"), secret=("#141040", "#ffd98a", "#f4f2ff", "#bfe8ff"))


def saya(b, tier, at=lambda p: p, bone=None, ln=4.45, curve=0.50, k=1.0):
    """Lacquered sheath: mouth at the origin, running down -Z. at() places it (for wearing it on the belt)."""
    lac, fit, cord, gl = SAYA[tier]
    la, fi, co = m("gloss", lac, 0.16), m("metal", fit, 0.3, 1.0), m("cloth", cord, 0.85)
    C_ = lambda s: A([-curve * k * s * s, 0, -s * ln * k])
    line = lambda a, z, n=30: [at(C_(s)) for s in np.linspace(a, z, n)]
    r = 0.225 * k
    tube(b, line(0, 1), lambda u: r * (1 - 0.18 * u), la, bone, seg=18, flat=0.62)
    for a, z, e in ((0.0, 0.035, 1.18), (0.20, 0.225, 1.14), (0.93, 1.0, 1.10)):
        tube(b, line(a, z, 6), lambda u, a=a, e=e: r * (1 - 0.18 * a) * e, fi, bone, seg=18, flat=0.66)
    for i in range(7):                                                                                              # wrapped cord
        s = 0.085 + 0.013 * i
        c, d = C_(s), 0.0
        tube(b, [at(c + [math.cos(g) * r * 1.12, math.sin(g) * r * 0.76, 0.03 * math.sin(g)]) for g in np.linspace(0, 2 * PI, 22)], 0.030 * k, co, bone, seg=7)
    for q in (1, -1):
        tube(b, [at(C_(0.13) + A([0.05 * q, -r * 0.85, 0]) + A(p) * k) for p in ((0, 0, 0), (0.16 * q, -0.06, -0.20), (0.12 * q, -0.05, -0.62), (0.20 * q, -0.05, -0.95))], 0.032 * k, co, bone, seg=8)
        b.sphere(tuple(at(C_(0.13) + A([0.25 * q, -r * 0.85 - 0.05 * k, -0.98 * k]))), 0.065 * k, co, bone, seg=10)
    if gl:
        g_ = m("glow", gl, 0.3, emit=1.2)
        for s in (0.34, 0.46, 0.58, 0.70, 0.82):
            for y in (1, -1):
                c = C_(s) + A([0, y * r * 0.60, 0])
                b.sphere(tuple(at(c)), 0.045 * k, g_, bone, seg=10)
                tube(b, [at(c + A([math.cos(g) * 0.10 * k, 0, math.sin(g) * 0.10 * k])) for g in np.linspace(0, 2 * PI, 20)], 0.013 * k, fi, bone, seg=6)


# ---------- clothing blocks ----------
def kimono(b, main, collar, inner="#d8d2c2", sleeve=0.30, sleeve_z=2.62, trim=None, armoured=False):
    """Upper body: crossed collar and hanging square sleeves. armoured = the collar stops above the chest armour."""
    mt, co, wh = m("cloth", main, 0.85), m("cloth", collar, 0.8), m("cloth", inner, 0.85)
    b.box((0, 0, 3.0), (2.04, 1.06, 2.0), mt, "Torso", bevel=0.09, seg=4)
    b.box((0, -0.53, 3.72), (0.60, 0.05, 0.52), wh, "Torso", bevel=0.01)
    for s, y in ((-1, 0.0), (1, -0.035)):                                                                            # left side lies on top
        for w, x, mm, yy in ((0.20, 0.0, co, -0.575), (0.07, -0.135, wh, -0.565)):
            ln, up = (0.42, 0.62) if armoured else (1.62, 0.0)
            b.box(((0.18 - x * 0.8 + 0.42 * up) * s, yy + y, 3.34 + up), (w, 0.06, ln), mm, "Torso", bevel=0.02, rot=(0, 0.42 * s, 0))
    for i in range(15):                                                                                             # collar roll behind the neck
        a = PI + (i - 7) * 0.29
        b.sphere((math.sin(a) * 0.80, -math.cos(a) * 0.50, 4.01), 0.13, co, "Torso", scale=(1.1, 1.0, 0.9), seg=10)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.45), (1.05, 1.05, 1.12), mt, arm, bevel=0.12, seg=4)

        def fn(v0, v1, off, x=x, s=s):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = 2 * PI * u
                q = (abs(math.cos(a)) ** 7 + abs(math.sin(a)) ** 7) ** (-1 / 7)
                k = 0.53 + off + 0.13 * v
                back = max(0.0, -math.cos(a) * -1)
                return (x + math.sin(a) * q * k, -math.cos(a) * q * k * (1 + 0.10 * v * back), 3.15 - (3.15 - sleeve_z) * v - sleeve * v * back ** 2 - 0.02 * math.sin(a * 6) * v)
            return f
        F.sheet(b, fn(0, 1, 0), 48, 9, mt, arm, th=0.05)
        if trim:
            F.sheet(b, fn(0.84, 0.99, 0.012), 48, 2, m("cloth", trim, 0.8), arm, th=0.08)
        b.box((x, 0, 2.44), (0.86, 0.86, 0.42), wh, arm, bevel=0.06)


def hakama(b, main, z0=2.16, z1=0.34, flare=0.24, stripe=None, x=0.55, y=0.56):
    """Wide pleated samurai trousers with knife-sharp folds."""
    mt = m("cloth", main, 0.88)
    for s, _, leg in SIDES:
        def fn(v0, v1, off):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = 2 * PI * u
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                p = (u * 16) % 1
                k = 1 + flare * v + (0.035 + 0.075 * v) * (p if p < 0.82 else (1 - p) / 0.18 * 0.82)
                return (0.51 * s + math.sin(a) * q * (x + off) * k, -math.cos(a) * q * (y + off) * k, z0 + (z1 - z0) * v)
            return f
        F.sheet(b, fn(0, 1, 0), 128, 12, mt, leg, th=0.05)
        if stripe:
            F.sheet(b, fn(0.86, 0.93, 0.010), 128, 1, m("cloth", stripe, 0.8), leg, th=0.07)


def sandals(b, tabi="#ece6d8", strap="#a8231f", sole="#b48a4e", legs=None):
    so, st, ta = m("wood", sole, 0.8), m("cloth", strap, 0.8), m("cloth", tabi, 0.85)
    for s, _, leg in SIDES:
        x = 0.5 * s
        b.box((x, -0.10, 0.07), (0.98, 1.26, 0.14), so, leg, bevel=0.06)
        for k in range(8):
            b.box((x, -0.62 + k * 0.15, 0.07), (1.0, 0.05, 0.10), so, leg, bevel=0.02)
        b.box((x, 0.0, 0.42), (0.90, 0.96, 0.62), ta, leg, bevel=0.10, seg=4)
        for q, w, xx in ((1, 0.56, -0.17), (-1, 0.32, 0.29)):                                                          # split toe
            b.sphere((x + xx * s, -0.46, 0.27), 0.5 * w, ta, leg, scale=(1, 1.0, 0.75), seg=16)
        for q in (1, -1):
            tube(b, [(x + 0.12 * s, -0.66, 0.36), (x + 0.12 * s + 0.20 * q, -0.40, 0.52), (x + 0.44 * q, -0.05, 0.42), (x + 0.47 * q, 0.10, 0.16)], 0.045, st, leg, seg=8)
        if legs:
            b.box((x, 0, 1.25), (0.95, 0.97, 1.45), m("cloth", legs, 0.88), leg, bevel=0.06)


def laced(b, c, w, rows, mt, lace, trim, bone, yaw=0.0, tilt=0.0, h=0.17, d=0.07, grow=0.0, n=None, x_tilt=0.0):
    """Hanging armour panel: overlapping lacquered lames tied with rows of silk cord. c = top centre, yaw = facing (0 = front)."""
    n = n or max(4, round(w / 0.15))
    cy, sy = math.cos(yaw), math.sin(yaw)

    def put(u, o, z):                                                                                                # u sideways, o outwards, z down
        o = o + math.sin(tilt) * z
        return (c[0] + cy * u + sy * o, c[1] + sy * u - cy * o, c[2] - math.cos(tilt) * z)
    rot = (-tilt, 0, yaw)
    for r in range(rows):
        ww, z = w * (1 + grow * r), h * (r + 0.5)
        b.box(put(0, 0.018 * r, z), (ww, d, h * 1.22), mt, bone, bevel=0.025, rot=rot)
        b.box(put(0, 0.018 * r + d * 0.5, z + h * 0.52), (ww * 1.005, 0.03, 0.028), trim, bone, bevel=0.008, seg=1, rot=rot)
        for i in range(n):
            u = -ww / 2 + (i + 0.5) * ww / n
            b.box(put(u, 0.018 * r + d * 0.56, z - h * 0.10), (ww / n * 0.44, 0.035, h * 0.74), lace, bone, bevel=0.010, seg=1, rot=rot)
    z = h * rows + 0.02
    b.box(put(0, 0.018 * rows, z), (w * (1 + grow * rows), d * 1.25, 0.07), trim, bone, bevel=0.02, rot=rot)
    b.box(put(0, 0.01, 0), (w * 1.02, d * 1.5, 0.10), trim, bone, bevel=0.03, rot=rot)


def do(b, mt, lace, trim, z0=2.22, z1=3.72, rows=8):
    """Chest armour made of laced lames all around, with shoulder straps."""
    h = (z1 - 0.42 - z0) / rows
    b.box((0, 0, (z0 + z1) / 2), (2.08, 1.11, z1 - z0), mt, "Torso", bevel=0.10, seg=4)
    for yaw, w, dd in ((0, 2.02, 0.56), (PI, 2.02, 0.56), (PI / 2, 1.02, 1.045), (-PI / 2, 1.02, 1.045)):
        laced(b, (math.sin(yaw) * dd, -math.cos(yaw) * dd, z1 - 0.42), w, rows, mt, lace, trim, "Torso", yaw, h=h, d=0.05)
    b.box((0, -0.575, z1 - 0.20), (1.70, 0.10, 0.40), mt, "Torso", bevel=0.05)
    b.box((0, -0.60, z1 + 0.01), (1.74, 0.10, 0.07), trim, "Torso", bevel=0.025)
    for s in (1, -1):
        b.box((0.66 * s, 0, 3.98), (0.36, 1.12, 0.13), mt, "Torso", bevel=0.05)
        b.box((0.66 * s, -0.59, 3.82), (0.34, 0.10, 0.36), mt, "Torso", bevel=0.04)
        b.sphere((0.66 * s, -0.66, 3.74), 0.055, trim, "Torso", seg=12)


def sode(b, mt, lace, trim, rows=6, w=1.12, only=(1, -1), h=0.19, bow=None):
    """The big square shoulder shields."""
    for s, arm, _ in SIDES:
        if s not in only:
            continue
        b.box((1.5 * s, 0, 4.02), (1.12, 1.12, 0.12), mt, arm, bevel=0.05)
        b.box((1.5 * s + 0.50 * s, 0, 4.03), (0.14, 1.20, 0.18), trim, arm, bevel=0.05)
        laced(b, (2.10 * s, 0, 3.98), w, rows, mt, lace, trim, arm, PI / 2 * s, tilt=0.13, h=h, grow=0.012)
        for yaw in (0, PI):
            laced(b, (1.62 * s, -math.cos(yaw) * 0.58, 3.92), 0.88, rows - 2, mt, lace, trim, arm, yaw, tilt=0.06, h=h)
        if bow:
            bo = m("cloth", bow, 0.8)
            for q in (1, -1):
                b.sphere((1.5 * s + 0.16 * q, -0.66, 4.02), 0.14, bo, arm, scale=(1.3, 0.5, 0.8), rot=(0, 0.3 * q, 0), seg=12)
                tube(b, [(1.5 * s, -0.70, 4.0), (1.5 * s + 0.10 * q, -0.76, 3.7), (1.5 * s + 0.07 * q, -0.76, 3.35)], 0.035, bo, arm, seg=7)


def kusazuri(b, mt, lace, trim, rows=5, h=0.17):
    """Laced skirt panels over the thighs."""
    for s, _, leg in SIDES:
        for x in (0.27, 0.78):
            laced(b, (x * s, -0.60, 2.08), 0.47, rows, mt, lace, trim, leg, 0, tilt=0.20, h=h, grow=0.02)
        laced(b, (0.52 * s, 0.60, 2.08), 0.98, rows, mt, lace, trim, leg, PI, tilt=0.20, h=h, grow=0.02)
        laced(b, (1.06 * s, 0, 2.08), 0.98, rows, mt, lace, trim, leg, PI / 2 * s, tilt=0.24, h=h, grow=0.02)


def kote(b, mt, trim, z0=2.30, z1=2.98, gem=None):
    """Armoured sleeves: splints on mail, plus a hand plate."""
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, (z0 + z1) / 2), (1.05, 1.05, z1 - z0), m("cloth", "#26222a", 0.9), arm, bevel=0.07)
        for yaw, w in ((0, 1.0), (PI / 2, 1.0), (PI, 1.0), (-PI / 2, 1.0)):
            for k in range(5):
                u = -0.40 + 0.20 * k
                b.box((x + math.cos(yaw) * u + math.sin(yaw) * 0.545, math.sin(yaw) * u - math.cos(yaw) * 0.545, (z0 + z1) / 2), (0.14, 0.06, (z1 - z0) * 0.86), mt, arm, bevel=0.025, rot=(0, 0, yaw))
        for z in (z0, z1):
            b.box((x, 0, z), (1.13, 1.13, 0.08), trim, arm, bevel=0.03)
        b.box((x, -0.02, 2.19), (0.96, 0.96, 0.20), mt, arm, bevel=0.07)
        if gem:
            b.sphere((x, -0.62, (z0 + z1) / 2), 0.10, m("glow", gem, 0.3, emit=1.3), arm, scale=(1, 0.6, 1.3), seg=14)


def suneate(b, mt, trim):
    """Shin guards with a knee plate."""
    for s, _, leg in SIDES:
        x = 0.5 * s
        for k in range(5):
            b.box((x - 0.36 + 0.18 * k, -0.53, 0.86), (0.135, 0.10, 0.74), mt, leg, bevel=0.035)
        for z in (0.56, 1.02):
            b.box((x, 0, z), (1.03, 1.07, 0.08), trim, leg, bevel=0.03)
        b.sphere((x, -0.44, 1.30), 0.29, mt, leg, scale=(1.3, 0.7, 0.85), seg=20)
        b.sphere((x, -0.65, 1.30), 0.07, trim, leg, seg=12)


def obi(b, main, z=2.26, h=0.34, knot=None, cord=None):
    mt = m("cloth", main, 0.8)
    b.box((0, 0, z), (2.12, 1.15, h), mt, "Torso", bevel=0.05)
    for k in (-0.25, 0.10):
        b.box((0, 0, z + h * k), (2.15, 1.18, 0.05), m("cloth", shade(main, 0.75), 0.8), "Torso", bevel=0.02)
    if knot:
        kn = m("cloth", knot, 0.8)
        b.sphere((0.0, -0.66, z), 0.13, kn, "Torso", seg=14)
        for q in (1, -1):
            b.sphere((0.21 * q, -0.66, z + 0.04), 0.17, kn, "Torso", scale=(1.25, 0.5, 0.75), rot=(0, 0.35 * q, 0), seg=14)
            tube(b, [(0.04 * q, -0.68, z), (0.14 * q, -0.74, z - 0.28), (0.10 * q, -0.74, z - 0.62)], 0.06, kn, "Torso", seg=8, flat=0.5)


def worn(b, tier, x=1.10, rig=None):
    """Katana in its sheath through the belt on the character's left side, grip pointing forward and up.
    With a rig the grip and the sheath become their own objects (WornGrip, WornSaya), so a film can hide them."""
    if rig:
        g, y = L.Builder(L.BONES), L.Builder(L.BONES)
        _worn(y, g, tier, x)
        g.to_object("WornGrip", rig)
        y.to_object("WornSaya", rig)
    else:
        _worn(b, b, tier, x)


def _worn(sh, b, tier, x):
    k, a = 0.50, 1.02
    ca, sa = math.cos(a), math.sin(a)
    p0 = A([x, -0.62, 2.52])
    # local z (sheath runs down -z) turned so the sheath points back and down; the curve bends in the same plane
    at = lambda p: tuple(p0 + A([p[1], -p[2] * sa - p[0] * ca, p[2] * ca - p[0] * sa]))
    saya(sh, tier, at, "Torso", k=k)
    lac, fit, cord, gl = SAYA[tier]
    fi, co, un = m("metal", fit, 0.3, 1.0), m("cloth", cord, 0.85), m("leather", shade(lac, 1.6), 0.6)
    line = lambda a_, z_, n=8: [at(A([0, 0, v * k])) for v in np.linspace(a_, z_, n)]
    tube(b, line(0.0, 0.10), 0.42 * k, fi, "Torso", seg=26)
    tube(b, line(0.05, 1.45), 0.14 * k, un, "Torso", seg=14)
    for s in (1, -1):
        for ph in (0, PI):
            u = np.linspace(0, 1, 70)
            g = s * 2 * PI * 3 * u + ph
            tube(b, [at(A([math.cos(q) * 0.155 * k, math.sin(q) * 0.155 * k, (0.14 + 1.24 * v) * k])) for q, v in zip(g, u)], 0.042 * k, co, "Torso", seg=6)
    tube(b, line(1.38, 1.56), 0.19 * k, fi, "Torso", seg=16)


# ---------- outfits ----------
def wanderer(b, skin, rig=None, main="#6f6552", hat="#c9a45c"):
    """Common samurai: patched travel kimono, straw hat, straw cape and a plain sword."""
    kimono(b, main, "#4a4236", sleeve_z=2.70)
    sandals(b, tabi="#b9ae98", strap="#6a5438", legs="#4c4438")
    hakama(b, "#4a4c50", z1=0.95, flare=0.14)
    obi(b, "#5a3c26", knot="#5a3c26")
    st = m("cloth", "#e8dcb8", 0.8)
    for (x, z, w, h, col, bone) in ((-0.62, 2.78, 0.44, 0.40, "#8a5a3a", "Torso"), (0.60, 1.35, 0.42, 0.42, "#7a6f58", "LeftLeg")):        # patches
        y = -0.565 if bone == "Torso" else -0.70
        b.box((x, y, z), (w, 0.05, h), m("canvas", col, 0.9), bone, bevel=0.01, rot=(0, 0.08, 0))
        for q in (1, -1):
            C.stitches(b, (x - w / 2, y - 0.03, z + q * h * 0.42), (x + w / 2, y - 0.03, z + q * h * 0.42), st, bone, 6, 0.013)
            C.stitches(b, (x + q * w * 0.42, y - 0.03, z - h / 2), (x + q * w * 0.42, y - 0.03, z + h / 2), st, bone, 6, 0.013)
    rnd = random.Random(4)
    sc = [m("canvas", c, 0.95) for c in ("#b89a5a", "#a08246", "#cdb274")]
    for ring in range(3):                                                                                           # straw cape
        for i in range(46):
            a = PI + (i - 22.5) * 0.094
            q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
            r0, r1 = 0.62 + 0.13 * ring, 0.86 + 0.16 * ring
            j = rnd.uniform(-0.05, 0.05)
            z = 4.10 - 0.26 * ring
            tube(b, [(math.sin(a) * q * r0 * 1.12, -math.cos(a) * q * r0 * 0.75, z), (math.sin(a + j) * q * r1 * 1.12, -math.cos(a + j) * q * r1 * 0.78, z - 0.26),
                     (math.sin(a + j) * q * (r1 + 0.10) * 1.12, -math.cos(a + j) * q * (r1 + 0.12) * 0.8, z - 0.62 - rnd.uniform(0, 0.16))], lambda u: 0.036 * (1 - 0.6 * u), sc[(i + ring) % 3], "Torso", seg=5)
    hm = m("canvas", hat, 0.9)                                                                                      # straw hat, woven
    top, rim, zt, zr = 0.05, 1.55, 5.86, 5.05
    f = lambda u: (top + (rim - top) * u, zt - (zt - zr) * u ** 1.12)
    F.sheet(b, lambda u, v: (math.sin(2 * PI * u) * f(v)[0], -math.cos(2 * PI * u) * f(v)[0], f(v)[1]), 60, 10, hm, "Head", th=0.05)
    for k in range(13):
        r, z = f(0.06 + 0.94 * k / 12)
        tube(b, [(math.sin(a) * r, -math.cos(a) * r, z + 0.03) for a in np.linspace(0, 2 * PI, 60)], 0.026, sc[k % 3], "Head", seg=6)
    for k in range(36):
        a = k * PI / 18
        tube(b, [(math.sin(a) * f(u)[0], -math.cos(a) * f(u)[0], f(u)[1] + 0.03) for u in np.linspace(0.05, 1, 9)], 0.014, sc[(k + 1) % 3], "Head", seg=5)
    for s in (1, -1):
        tube(b, [(0.69 * s, -0.10, 5.25), (0.68 * s, -0.22, 4.6), (0.45 * s, -0.55, 4.02), (0, -0.70, 3.92)], 0.025, m("cloth", "#8c1c1c", 0.8), "Head", seg=6)
    worn(b, "common", rig=rig)
    C.hands(b, skin)


def tide(b, skin, rig=None):
    """Rare samurai: sea-blue laced armour with wave patterns and a wave crest."""
    mt, la, tr = m("gloss", "#17407e", 0.28), m("cloth", "#bfe4f4", 0.8), m("metal", "#b8d4e4", 0.3, 1.0)
    kimono(b, "#2a6aa8", "#c4d8e2", trim="#8fc4dc", armoured=True)
    sandals(b, strap="#2f8fe0")
    hakama(b, "#1b3a66", z1=0.42, stripe="#8fd0ee")
    do(b, mt, la, tr)
    sode(b, mt, la, tr, bow="#8fd0ee")
    kusazuri(b, mt, la, tr)
    kote(b, mt, tr, gem="#38b8ff")
    obi(b, "#e6f2f8", z=2.14, h=0.26, knot="#8fd0ee")
    b.cyl((0, -0.655, 3.05), 0.38, 0.07, mt, "Torso", rot=X90, seg=36)                                                # crest: a breaking wave
    tube(b, [(math.sin(a) * 0.38, -0.69, 3.05 + math.cos(a) * 0.38) for a in np.linspace(0, 2 * PI, 40)], 0.035, tr, "Torso", seg=8)
    for x, z, r in ((-0.10, 3.10, 0.20), (0.17, 2.97, 0.13)):
        tube(b, np.r_[[[x - r * 1.0, -0.71, z - r * 1.25], [x + r * 0.6, -0.71, z - r * 1.0]], spiral((x, -0.71, z), r, 1.2, a0=-0.7)], lambda u, r=r: r * 0.24 * (1 - 0.6 * u), la, "Torso", seg=8)
    for s, arm, leg in SIDES:
        waves(b, 0.5 * s - 0.36, 0.5 * s + 0.38, 0.62, 1.05, -0.735, 0.18, m("cloth", "#8fd0ee", 0.8), leg)
    worn(b, "rare", rig=rig)
    C.hands(b, skin)


def storm(b, skin, rig=None):
    """Epic samurai: purple thunder armour, bolts on the plates, drum ring of the storm god on the back."""
    mt, la, tr = m("gloss", "#2a1650", 0.28), m("cloth", "#a46cf0", 0.8), m("metal", "#d0b468", 0.3, 1.0)
    gl = m("glow", "#c07cff", 0.3, emit=1.8)
    kimono(b, "#4a2c80", "#cdbce4", trim="#a584d4", armoured=True)
    sandals(b, strap="#7a3cc8")
    hakama(b, "#251744", z1=0.42, stripe="#8a54d8")
    do(b, mt, la, tr)
    sode(b, mt, la, tr, bow="#c9a8f4")
    kusazuri(b, mt, la, tr)
    kote(b, mt, tr, gem="#c07cff")
    obi(b, "#c9a8f4", z=2.14, h=0.26, knot="#d0b468")
    B = [(0.12, 0.42), (-0.20, 0.0), (0.02, 0.02), (-0.12, -0.42), (0.22, 0.08), (0.0, 0.07)]                          # bolt crest
    for i in range(6):
        p, q = B[i], B[(i + 1) % 6]
        tube(b, [(p[0], -0.70, 3.05 + p[1]), (q[0], -0.70, 3.05 + q[1])], 0.032, tr, "Torso", seg=6)
    for p, q in (((0.08, 0.30), (-0.08, 0.05)), ((0.02, 0.05), (0.10, 0.05)), ((0.10, 0.02), (-0.06, -0.28))):
        tube(b, [(p[0], -0.69, 3.05 + p[1]), (q[0], -0.69, 3.05 + q[1])], 0.055, gl, "Torso", seg=6)
    R = 1.95                                                                                                        # drums
    ring = [(math.sin(a) * R, 0.86, 3.95 + math.cos(a) * R) for a in np.linspace(-1.95, 1.95, 60)]
    tube(b, ring, 0.055, tr, "Torso", seg=10)
    for i in range(7):
        a = -1.8 + 0.6 * i
        c = (math.sin(a) * R, 0.86, 3.95 + math.cos(a) * R)
        b.cyl(c, 0.33, 0.26, m("gloss", "#8c1c3c", 0.3), "Torso", rot=X90, seg=26)
        for y in (0.72, 1.0):
            b.cyl((c[0], y, c[2]), 0.355, 0.05, tr, "Torso", rot=X90, seg=26)
        b.cyl((c[0], 0.685, c[2]), 0.29, 0.03, m("leather", "#a8906c", 0.8), "Torso", rot=X90, seg=26)
        for k in range(3):                                                                                          # three swirling commas
            g = k * 2 * PI / 3
            tube(b, [(c[0] + math.cos(g + t * 1.7) * (0.06 + 0.14 * t), 0.665, c[2] + math.sin(g + t * 1.7) * (0.06 + 0.14 * t)) for t in np.linspace(0, 1, 9)], lambda u: 0.045 * (1 - u) + 0.006, gl, "Torso", seg=6)
    worn(b, "epic", rig=rig)
    C.hands(b, skin)


def ronin(b, skin, rig=None, main="#cfc8b8", navy="#1c2a4c", red="#b3221f", gold="#e8b040"):
    """The hero (Ren): white kimono with flames on the hem, navy hakama, one armoured shoulder, half a wooden charm and the Legendary sword."""
    mt, la, tr = m("gloss", "#7a1518", 0.28), m("cloth", gold, 0.8), m("metal", gold, 0.3, 1.0)
    kimono(b, main, navy, trim=navy)
    sandals(b, strap=red)
    hakama(b, navy, z1=0.36, flare=0.26)
    obi(b, red, h=0.40, knot=red)
    sode(b, mt, la, tr, only=(-1,), rows=6)
    b.box((0.0, -0.02, 3.18), (0.20, 1.20, 2.35), m("leather", "#5a2a1a", 0.5), "Torso", bevel=0.03, rot=(0, 0.86, 0))   # strap of the shoulder shield
    b.cyl((-0.30, -0.66, 3.44), 0.17, 0.06, tr, "Torso", rot=X90, seg=26)
    blossom(b, (-0.30, -0.70, 3.44), 0.12, m("gloss", "#7a1518", 0.28), tr, "Torso")
    kote(b, mt, tr, z0=2.34, z1=2.86)
    rnd = random.Random(7)
    for s, _, leg in SIDES:                                                                                         # golden flames along the hem
        for i in range(17):
            a = 2 * PI * i / 17
            q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
            h = 0.24 + 0.20 * rnd.random()
            k = 1.265
            P = [(0.51 * s + math.sin(a + 0.10 * math.sin(t * 5)) * q * (0.575 * k - 0.05 * t), -math.cos(a + 0.10 * math.sin(t * 5)) * q * (0.585 * k - 0.05 * t), 0.42 + h * t * 1.3) for t in np.linspace(0, 1, 9)]
            tube(b, P, lambda u: 0.085 * (1 - u) ** 0.7 + 0.004, m("cloth", "#e8902c" if i % 2 else gold, 0.7), leg, seg=6, flat=0.6)
    for i in range(24):                                                                                             # necklace with half a charm
        a = -1.0 + 2.0 * i / 23
        b.sphere((math.sin(a) * 0.52, -0.655, 3.96 - 0.62 * math.cos(a) * 0.9), 0.030, m("wood", "#4a2a18", 0.6), "Torso", seg=8)
    half_charm(b, (0.02, -0.72, 3.22), 1, "Torso")
    worn(b, "legendary", rig=rig)
    C.hands(b, skin)


def half_charm(b, p, side, bone, r=0.17):
    """One half of the brothers' wooden charm, broken along a zigzag; side 1 = Ren's half, -1 = the Shogun's."""
    wd, dk = m("wood", "#c08a4a", 0.6), m("plain", "#5a2a14", 0.7)
    t = bmesh.new()
    rim = [(side * math.sin(a) * r, math.cos(a) * r) for a in np.linspace(0, PI, 18)]
    crack = [(0.035 * (-1) ** k, -r + 2 * r * k / 6) for k in range(1, 6)]
    pts = rim + crack
    for y in (-0.035, 0.035):
        vs = [t.verts.new((x, y, z)) for x, z in pts]
        t.faces.new(vs)
    t.verts.ensure_lookup_table()
    n = len(pts)
    for i in range(n):
        t.faces.new((t.verts[i], t.verts[(i + 1) % n], t.verts[n + (i + 1) % n], t.verts[n + i]))
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    b._place(t, p, None)
    b._merge(t, wd, bone, smooth=False)
    tube(b, [(p[0] + side * math.sin(a) * r * 0.62, p[1] - 0.04, p[2] + math.cos(a) * r * 0.62) for a in np.linspace(0.35, PI - 0.35, 14)], 0.014, dk, bone, seg=6)
    b.sphere((p[0] + side * r * 0.30, p[1] - 0.04, p[2]), 0.03, dk, bone, seg=8)
    b.cyl((p[0] + side * 0.05, p[1], p[2] + r), 0.03, 0.08, m("cloth", "#a8231f", 0.8), bone, seg=10)


def shogun(b, skin, rig=None):
    """The villain: black iron armour laced in blood red, demon chest plate, clawed gloves, torn war cape. Helmet and mask are separate."""
    mt, la, tr = m("metal", "#26232b", 0.36, 1.0), m("cloth", "#a01420", 0.8), m("metal", "#a88444", 0.34, 1.0)
    ir, rd = m("metal", "#5c5660", 0.36, 1.0), m("glow", "#ff1a24", 0.4, emit=2.0)
    ho = m("plain", "#d8ccb4", 0.45)
    kimono(b, "#1a161c", "#6a0f16", inner="#2a2228", armoured=True)
    sandals(b, tabi="#1a161c", strap="#a01420", sole="#241c18")
    hakama(b, "#241318", z1=0.50, flare=0.16)
    do(b, mt, la, tr)
    sode(b, mt, la, tr, rows=7, w=1.26, h=0.20)
    kusazuri(b, mt, la, tr, rows=6)
    kote(b, mt, tr)
    suneate(b, mt, tr)
    # demon face on the chest
    b.sphere((0, -0.52, 3.12), 0.52, mt, "Torso", scale=(1.15, 0.42, 0.92), seg=30)
    b.sphere((0, -0.79, 3.06), 0.12, ir, "Torso", scale=(1.15, 0.7, 0.85), seg=14)
    for q in (1, -1):
        b.sphere((0.24 * q, -0.715, 3.24), 0.105, rd, "Torso", scale=(1.3, 0.45, 0.55), rot=(0, 0.42 * q, 0), seg=14)
        tube(b, [(0.06 * q, -0.79, 3.21), (0.22 * q, -0.79, 3.36), (0.48 * q, -0.66, 3.46)], lambda u: 0.060 * (1 - 0.5 * u), ir, "Torso", seg=8)
        tube(b, [(0.30 * q, -0.55, 3.42), (0.50 * q, -0.80, 3.62), (0.52 * q, -0.98, 3.92)], lambda u: 0.085 * (1 - u) + 0.005, ho, "Torso", seg=10)
        tube(b, [(0.27 * q, -0.70, 2.76), (0.31 * q, -0.82, 2.88), (0.28 * q, -0.83, 3.04)], lambda u: 0.055 * (1 - u) + 0.005, ho, "Torso", seg=8)
        tube(b, [(0.12 * q, -0.79, 2.98), (0.34 * q, -0.74, 2.96), (0.44 * q, -0.64, 3.08)], 0.026, ir, "Torso", seg=7)
    for k in range(8):
        b.cyl((-0.21 + 0.06 * k, -0.745, 2.84), 0.026, 0.10, ho, "Torso", radius2=0.004, seg=6, rot=(PI if k % 2 else 0, 0, 0))
    b.box((0, -0.735, 2.84), (0.50, 0.04, 0.12), m("plain", "#14080a", 0.8), "Torso", bevel=0.02)
    for s, arm, _ in SIDES:                                                                                         # claws and shoulder horns
        for k in range(4):
            b.cyl((1.5 * s - 0.33 + 0.22 * k, -0.46, 2.04), 0.075, 0.34, ir, arm, radius2=0.005, seg=8, rot=(PI + 0.5, 0, 0))
        for k in range(3):
            tube(b, [(1.72 * s, -0.36 + 0.36 * k, 4.02), (2.05 * s, -0.38 + 0.38 * k, 4.30), (2.14 * s, -0.40 + 0.40 * k, 4.72)], lambda u: 0.10 * (1 - u) + 0.005, ho, arm, seg=10)
    obi(b, "#6a0f16", z=2.14, h=0.24)
    rope = m("cloth", "#cbb48a", 0.85)
    tube(b, [(math.sin(a) * 1.10, -math.cos(a) * 0.63, 2.18 + 0.02 * math.sin(a * 24)) for a in np.linspace(0, 2 * PI, 80)], 0.055, rope, "Torso", seg=8)
    F.cloak(b, "#5a0c14", "#16080c", bottom=2.05, torn=1.3, z1=0.15, seed=5)
    tube(b, [(-0.62, -0.68, 2.16), (-0.62, -0.76, 1.95), (-0.62, -0.78, 1.82)], 0.022, m("cloth", "#a8231f", 0.8), "Torso", seg=6)
    half_charm(b, (-0.62, -0.80, 1.62), -1, "Torso")
    C.hands(b, m("leather", "#1a161c", 0.5))
    if rig:
        for fn, name in ((kabuto, "Kabuto"), (menpo, "Menpo")):
            o = L.Builder(L.BONES)
            fn(o)
            o.to_object(name, rig)


def kabuto(b, plate="#26232b", lace="#a01420", trim="#a88444", glow="#ff1a24"):
    """Horned samurai helmet with a ribbed bowl, flared neck guard and a crescent of blades."""
    mt, la, tr = m("metal", plate, 0.36, 1.0), m("cloth", lace, 0.8), m("metal", trim, 0.34, 1.0)
    gl = m("glow", glow, 0.4, emit=2.0)
    z0 = 5.10
    b.sphere((0, 0, z0), 0.80, mt, "Head", scale=(1.0, 1.06, 0.92), seg=48, cut_below=0.0)
    for k in range(24):                                                                                             # ribs with rivets
        a = 2 * PI * k / 24
        Q = [(math.sin(a) * 0.80 * math.cos(e), -math.cos(a) * 0.85 * math.cos(e), z0 + 0.74 * math.sin(e)) for e in np.linspace(0.02, 1.35, 12)]
        tube(b, Q, 0.022, tr if k % 6 == 0 else mt, "Head", seg=6)
        b.sphere(Q[2], 0.030, tr, "Head", seg=8)
    b.cyl((0, 0, z0 + 0.76), 0.16, 0.08, tr, "Head", seg=20)
    b.sphere((0, 0, z0 + 0.82), 0.09, gl, "Head", seg=14)
    tube(b, [(math.sin(a) * 0.82, -math.cos(a) * 0.87, z0) for a in np.linspace(0, 2 * PI, 60)], 0.055, tr, "Head", seg=8)
    F.sheet(b, lambda u, v: (math.sin((u - 0.5) * 2.3) * (0.80 + 0.36 * v), -math.cos((u - 0.5) * 2.3) * (0.86 + 0.36 * v), z0 - 0.01 - 0.10 * v), 30, 4, mt, "Head", th=0.05)     # visor
    tube(b, [(math.sin(a) * 1.16, -math.cos(a) * 1.22, z0 - 0.11) for a in np.linspace(-1.15, 1.15, 30)], 0.032, tr, "Head", seg=8)
    for r in range(5):                                                                                              # neck guard
        r0, z = 0.86 + 0.11 * r, z0 - 0.06 - 0.17 * r
        fn = lambda u, v, r0=r0, z=z: (math.sin(1.05 + u * (2 * PI - 2.10)) * (r0 + 0.12 * v), -math.cos(1.05 + u * (2 * PI - 2.10)) * (r0 + 0.10 * v), z - 0.20 * v)
        F.sheet(b, fn, 44, 2, mt, "Head", th=0.05)
        for i in range(34):
            p, q = A(fn((i + 0.5) / 34, 0.08)), A(fn((i + 0.5) / 34, 0.85))
            o = A([p[0], p[1], 0]) / math.hypot(p[0], p[1]) * 0.05
            tube(b, [p + o, q + o], 0.026, la, "Head", seg=5)
        tube(b, [fn(u, 1.0) for u in np.linspace(0, 1, 44)], 0.026, tr, "Head", seg=6)
    for s in (1, -1):
        t = np.linspace(0, 1, 30)                                                                                    # golden blades like a stag beetle, wide and flat
        Q = np.stack([s * (0.16 + 0.88 * np.sin(t * 1.75)), -0.98 - 0.10 * t, z0 + 0.22 + 1.55 * t ** 1.25], -1)
        tube(b, Q, lambda u: 0.13 * (1 - u) ** 0.65 + 0.006, tr, "Head", seg=10, flat=0.35)
        P = np.stack([s * (0.62 + 0.62 * np.sin(t * 1.5)), -0.15 + 0.25 * t, z0 + 0.36 + 0.85 * t ** 1.6], -1)           # demon horns
        tube(b, P, lambda u: 0.17 * (1 - u) ** 0.8 + 0.005, m("plain", "#d8ccb4", 0.45), "Head", seg=14)
        for k in (2, 5, 8):
            b.sphere(tuple(P[k]), 0.178 * (1 - k / 30) ** 0.8, tr, "Head", scale=(0.42, 1.03, 1.03), rot=(0, -0.45 * s, 0), seg=18)
    b.sphere((0, -0.95, z0 + 0.24), 0.17, tr, "Head", scale=(1, 0.5, 1), seg=20)
    b.sphere((0, -1.02, z0 + 0.24), 0.085, gl, "Head", seg=14)


def menpo(b, plate="#34303a", trim="#a88444"):
    """Iron half mask: snarling mouth with fangs, nose ridge, wrinkles and a bristling moustache; the eyes stay free."""
    mt, ir, tr = m("metal", plate, 0.36, 1.0), m("metal", "#6a6470", 0.34, 1.0), m("metal", trim, 0.34, 1.0)
    ho, dk = m("plain", "#e8dcc4", 0.45), m("plain", "#14080a", 0.8)
    cz = 4.51                                            # its top edge runs just under the eyes

    def fn(u, v):
        a = (u - 0.5) * 3.1
        jaw = 0.085 * math.exp(-(a / 0.55) ** 2) * math.sin(PI * min(1, v * 1.05))
        r = 0.695 + jaw
        up = 0.10 * math.exp(-(a / 0.09) ** 2) + 0.05 * (abs(a) / 1.55) ** 2
        return (math.sin(a) * r, -math.cos(a) * r, cz + 0.01 + up - (0.50 + up) * v)
    F.sheet(b, fn, 90, 14, mt, "Head", th=0.05)
    on = lambda x, z, o=0.0: (x, -math.sqrt(max(0.01, (0.735 + o + 0.06 * math.exp(-(x / 0.4) ** 2)) ** 2 - x * x)), cz + z)
    tube(b, [fn(u, 0.0) for u in np.linspace(0, 1, 50)], 0.032, tr, "Head", seg=8)
    tube(b, [fn(u, 1.0) for u in np.linspace(0, 1, 50)], 0.036, tr, "Head", seg=8)
    tube(b, [on(0, 0.10, 0.02), on(0, 0.0, 0.07), on(0, -0.09, 0.12)], lambda u: 0.045 + 0.035 * u, ir, "Head", seg=12)     # nose
    M = [on(math.sin(a) * 0.29, -0.31 + math.cos(a) * 0.105 + 0.05 * (math.sin(a)) ** 2, 0.02) for a in np.linspace(0, 2 * PI, 40)]
    b.sphere((0, -0.70, cz - 0.31), 0.27, dk, "Head", scale=(1.0, 0.42, 0.42), seg=20)
    tube(b, M, 0.034, ir, "Head", seg=8)
    for k in range(9):
        x = -0.20 + 0.05 * k
        for q in (1, -1):
            big = abs(k - 4) == 3
            p = on(x, -0.31 + q * (0.055 if not big else 0.045), 0.035)
            b.cyl(p, 0.028 if not big else 0.036, 0.09 if not big else 0.17, ho, "Head", radius2=0.005, seg=7, rot=(PI if q > 0 else 0, 0, 0))
    for s in (1, -1):
        for k in range(3):                                                                                          # wrinkles
            tube(b, [on(s * (0.13 + 0.07 * k), -0.05 + 0.01 * k, 0.03), on(s * (0.28 + 0.08 * k), -0.10 + 0.01 * k, 0.03), on(s * (0.38 + 0.07 * k), -0.24 - 0.02 * k, 0.01)], 0.024 - 0.003 * k, ir, "Head", seg=7)
        for k in range(8):                                                                                          # moustache bristles
            p = A(on(s * (0.05 + 0.03 * k), -0.16 - 0.004 * k, 0.04))
            tube(b, [p, p + [s * 0.12, -0.07, 0.02], p + [s * (0.25 + 0.03 * k), -0.05, -0.05 - 0.012 * k]], lambda u: 0.024 * (1 - u) + 0.003, m("plain", "#d8d4d0", 0.7), "Head", seg=5)
        tube(b, [on(s * 0.55, -0.35), (s * 0.60, -0.40, 4.02), (s * 0.30, -0.66, 3.86), (0, -0.72, 3.84)], 0.03, m("cloth", "#a01420", 0.8), "Head", seg=7)


def hana(b, skin, rig=None, main="#e86a8c", under="#7a2444", obi_c="#f0c04a"):
    """The little sister: cherry blossom kimono with long sleeves, wide golden obi with a big bow on the back."""
    kimono(b, main, "#f8e8ee", sleeve=0.55, sleeve_z=2.45, trim="#f8e8ee")
    sandals(b, strap="#c8283a", sole="#8a4a24")
    F.skirt(b, under, 2.05, 0.40, flare=0.10)
    F.skirt(b, main, 2.10, 0.58, x=0.575, y=0.585, flare=0.13)
    b.box((0, 0, 2.52), (2.13, 1.16, 0.72), m("cloth", obi_c, 0.75), "Torso", bevel=0.06)
    ob = m("cloth", shade(obi_c, 0.72), 0.8)
    for k in range(9):                                                                                              # woven zigzag on the obi
        x = -0.88 + 0.22 * k
        tube(b, [(x - 0.10, -0.595, 2.36), (x, -0.595, 2.50), (x + 0.10, -0.595, 2.36)], 0.018, ob, "Torso", seg=6)
        tube(b, [(x - 0.10, -0.595, 2.54), (x, -0.595, 2.68), (x + 0.10, -0.595, 2.54)], 0.018, ob, "Torso", seg=6)
    rc = m("cloth", "#c8283a", 0.8)
    tube(b, [(math.sin(a) * 1.10, -math.cos(a) * 0.62, 2.52) for a in np.linspace(0, 2 * PI, 60)], 0.045, rc, "Torso", seg=8)
    b.sphere((0, -0.66, 2.52), 0.11, m("metal", "#ffd98a", 0.3, 1.0), "Torso", scale=(1.2, 0.6, 1), seg=16)
    bw = m("cloth", obi_c, 0.75)
    for q in (1, -1):                                                                                               # bow on the back
        F.sheet(b, lambda u, v, q=q: (q * (0.08 + 1.02 * u), 0.72 + 0.26 * math.sin(PI * u) * math.sin(PI * v), 2.72 + (0.14 + 0.40 * u) * (2 * v - 1) + 0.16 * u), 14, 10, bw, "Torso", th=0.09)
        F.sheet(b, lambda u, v, q=q: (q * (0.10 + 0.20 * u + 0.16 * v), 0.74 + 0.05 * math.sin(v * 5), 2.60 - 1.05 * v), 6, 10, bw, "Torso", th=0.07)
    b.box((0, 0.80, 2.72), (0.34, 0.30, 0.40), rc, "Torso", bevel=0.08)
    pk = [m("cloth", c, 0.8) for c in ("#fff2f6", "#ffc4d6", "#fbe0a0")]
    co = m("metal", "#e8b040", 0.4, 1.0)
    rnd = random.Random(12)
    for s, arm, leg in SIDES:                                                                                       # blossoms, denser towards the hem
        for x, z, r, c in ((0.72, 3.62, 0.15, 0), (0.80, 3.12, 0.11, 1)):
            blossom(b, (x * s, -0.555, z), r, pk[c], co, "Torso", a0=rnd.random())
        for x, z, r, c in ((-0.22, 3.62, 0.16, 0), (0.20, 3.28, 0.12, 1), (-0.18, 2.90, 0.14, 2)):
            blossom(b, (1.5 * s + x, -0.60 if z < 3 else -0.545, z), r, pk[c], co, arm, a0=rnd.random())
        for x, z, r, c in ((0.22, 1.58, 0.11, 1), (-0.20, 1.30, 0.13, 0), (0.24, 1.02, 0.17, 0), (-0.14, 0.86, 0.14, 2), (0.10, 0.72, 0.10, 1)):
            blossom(b, (0.52 * s + x, -0.585 * (1 + 0.13 * (2.1 - z) / 1.52) - 0.055, z), r, pk[c], co, leg, a0=rnd.random())
        blossom(b, (0.60 * s, -0.42, 5.12), 0.20 if s > 0 else 0.001, pk[1], co, "Head")                              # flower in the hair
    for k in range(3):                                                                                              # hanging hair ornament
        tube(b, [(0.66 + 0.05 * k, -0.42, 5.05), (0.70 + 0.06 * k, -0.42, 4.72 - 0.06 * k)], 0.012, co, "Head", seg=5)
        blossom(b, (0.70 + 0.06 * k, -0.44, 4.68 - 0.06 * k), 0.065, pk[0], co, "Head")
    C.hands(b, skin)


OUTFITS = dict(wanderer=wanderer, tide=tide, storm=storm, ronin=ronin, shogun=shogun, hana=hana)
# outfit: hairstyle, hair colour, streak colour, skin
LOOKS = dict(wanderer=("anime_wolf", "#6a4a30", None, "#d8a880"), tide=("anime_samurai", "#1c3a68", "#8fd8f8", "#f0c8a0"), storm=("anime_villain", "#3a2060", None, "#e0b088"),
             ronin=("anime_samurai", "#1e1a26", "#d8362c", "#f0c8a0"), shogun=("anime_shadow", "#17141a", "#e8e4ea", "#cbb4a8"), hana=("anime_hanabun", "#2a1c26", "#ff9abc", "#f4d0b0"))


def main(names):
    out = os.path.join(os.path.dirname(__file__), "..", "assets")
    for w in names or [*KATANAS, *OUTFITS]:
        if w in KATANAS:
            for kind, fn in (("katana", KATANAS[w]), ("saya", lambda b, w=w: saya(b, w))):
                L.reset()
                b = L.Builder()
                fn(b)
                b.to_object(kind.title())
                L.export_glb(os.path.join(out, f"{kind}_{w}.glb"))
        else:
            L.reset()
            rig = L.make_rig("OutfitRig")
            b = L.Builder(L.BONES)
            st, col, col2, sk = LOOKS[w]
            skin = L.mat("skin", sk, 0.55)
            OUTFITS[w](b, skin, rig)
            b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
            H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c8283a", 0.7), streak=L.mat("streak_main", col2, 0.42) if col2 else None)
            C.finish(b, rig, "Outfit")
            L.export_glb(os.path.join(out, f"outfit_{w}.glb"))
        print("samurai:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
