"""The creatures of "In This Town, You Can Fish for ANYTHING". Sculpt space: s = x, f = forward, z = up; page: forward = -z.

Run: .venv/bin/python blender/build_fish_beasts.py [monster bigfish]
fr_monster.glb  FishBody (head, trunk, tail; the page bends it) > DragonJaw (hinge HJ), FinL / FinR (pivot at the shoulder), LureStalk, EyeL / EyeR, teeth, growth
fr_bigfish.glb  FishBody > DragonJaw, FinL / FinR, EyeL / EyeR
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
PI = math.pi
WHITE = lambda n, r=0.4: L.mat(n, "#ffffff", r)


def fin(name, root, dirs, lens, mt, cols, parent=None, origin=(0, 0, 0), sag=0.0, nv=9, wav=0.05, ribs=None, ribc=("#d8a050", "#fff0c0"), ragged=0.12, seed=1):
    """A membrane between rays: root[i] = where ray i starts, dirs[i] its direction, lens[i] its length. cols = (root colour, edge colour)."""
    root, dirs, lens = np.asarray(root, float), np.asarray(dirs, float), np.asarray(lens, float)
    n = len(root)
    m = (n - 1) * 4 + 1
    u = np.linspace(0, n - 1, m)
    I = lambda a: np.stack([np.interp(u, np.arange(n), a[:, i]) for i in range(3)], -1)
    R, D = I(root), I(dirs)
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    fr = np.abs(u - np.round(u)) * 2
    rg = np.random.default_rng(seed)
    Ln = np.interp(u, np.arange(n), lens) * (1 - ragged * np.sin(PI * fr / 1) ** 1 * (0.7 + 0.6 * rg.random(m)))
    v = np.linspace(0, 1, nv)
    nr = np.cross(np.gradient(R, axis=0) + 1e-6, D)
    nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-6)
    P = R[:, None] + D[:, None] * (Ln[:, None] * v[None])[..., None] + np.array([0, 0, -sag]) * (Ln[:, None] * v[None] ** 2)[..., None] + nr[:, None] * (wav * np.sin(u * 2.4)[:, None] * v[None] * Ln[:, None])[..., None]
    c0, c1 = S.lin(cols[0]), S.lin(cols[1])
    C = c0 + (c1 - c0) * (v[None, :, None] ** 0.8)
    C = np.repeat(C, m, 0) * (0.72 + 0.28 * fr[:, None, None])
    i, j = np.meshgrid(np.arange(m - 1), np.arange(nv - 1), indexing="ij")
    q = np.stack([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1], -1).reshape(-1, 4)
    ob = S.add_mesh(name, P.reshape(-1, 3), q, mt, C.reshape(-1, 3), parent=parent, origin=origin)
    T = S.Tubes()
    for k in range(0, m, 4):
        T.horn(P[k], (ribs or 0.05), ribc[0], ribc[1], seg=8, n=16, power=0.6)
    T.build(name + "Rays", WHITE("horn_ray"), parent=ob, origin=origin)
    return ob


def scatter(v, n, mask, count, seed, dist):
    """Pick points on the skin, not too close together."""
    r = np.random.default_rng(seed)
    idx = r.permutation(np.where(mask)[0])
    out = []
    for i in idx:
        if all(np.linalg.norm(v[i] - v[j]) > dist for j in out):
            out.append(i)
            if len(out) >= count:
                break
    return out


EM, RM, HJ = np.array([1.16, 1.02, 0.98]), 0.44, (0, 0.10, -0.42)


def monster():
    """A deep sea fish as big as the town: all head and mouth, an underbite like a drawer, big lamps for eyes, a tail that hangs behind like a curtain."""
    L.reset()

    def lip(s, f):                                                                       # the line of the closed mouth: a broad, sulky arch
        return -0.18 - 0.42 * S.ss(0.25, 1.9, s) + 0.10 * S.ss(1.0, 2.2, f)

    def body(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, -0.30, 0.10), (1.95, 2.25, 1.62))
        d = S.smin(d, S.ell(q, (0, 0.95, 0.40), (1.75, 1.35, 0.98)), 0.4)
        d = S.smin(d, S.ell(q, (0, -2.5, 0.10), (1.25, 1.9, 1.15)), 0.6)
        d = S.smin(d, S.cap(q, (0, -3.2, 0.12), (0, -6.2, 0.30), 0.80, 0.24), 0.5)
        d = S.smin(d, S.cap(q, (0.55, 1.55, 1.22), (1.55, 0.90, 1.52), 0.17, 0.24), 0.22)       # brow
        d = S.smin(d, S.cap(q, (0.28, 2.05, 0.75), (0.45, 1.3, 1.15), 0.10, 0.16), 0.2)         # ridges of the snout
        d = S.smin(d, S.cap(q, (1.80, 0.2, -0.05), (1.45, -1.0, 0.1), 0.30, 0.34), 0.3)         # cheeks
        d = S.smin(d, S.cap(q, (0, 1.5, 1.20), (0, -2.8, 1.45), 0.16, 0.14), 0.25)              # keel
        for k in range(3):                                                                      # gills
            d = S.smax(d, -(S.cap(q, (1.92 - 0.10 * k, -0.95 - 0.33 * k, 0.75), (1.75 - 0.10 * k, -0.85 - 0.33 * k, -0.95), 0.075, 0.075)), 0.08)
        d = S.smax(d, -S.ell(q, (0.24, 2.16, 0.62), (0.10, 0.16, 0.08)), 0.05)
        rr = np.linalg.norm(q - EM, axis=-1)
        d = S.smin(d, rr - (RM + 0.10), 0.12)
        al = np.hypot((np.linalg.norm(q - EM, axis=-1) * 0 + (z - EM[2]) / 0.40), (f - EM[1] - 0.25 + (s - EM[0]) * -0.2) / 0.62)
        d = S.smax(d, np.minimum((1 - al) * 0.12, (s - EM[0]) * 0.7 + (f - EM[1]) * 0.7 + 0.02), 0.03)
        d = np.maximum(d, -(rr - RM - 0.006))
        # the mouth: under the lip everything in front is open, and a big hollow goes back into the throat
        d = S.smax(d, np.minimum(lip(s, f) - z, (f + 0.25) * 0.8), 0.08)
        return S.smax(d, -S.ell(q, (0, 0.55, -0.30), (1.40, 1.62, 0.78)), 0.10)

    def jaw(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0.72, -0.92), (1.86, 1.92, 0.88))
        d = S.smin(d, S.ell(q, (0, 2.12, -0.72), (0.95, 0.52, 0.42)), 0.35)                      # the chin sticks out
        d = S.smin(d, S.cap(q, (1.70, 0.0, -0.45), (1.50, 1.4, -0.52), 0.24, 0.22), 0.2)
        d = S.smax(d, -S.ell(q, (0, 0.72, -0.40), (1.46, 1.66, 0.72)), 0.08)
        return S.smax(d, z - lip(s, f) + 0.05 - 0.14 * S.ss(1.5, 2.3, f), 0.06)

    te, dk, be, mo, gu, th = [S.lin(c) for c in ("#2f7f8c", "#123448", "#b8d8b4", "#5f8f3a", "#c84a68", "#4a1230")]

    def cb(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        c = mix(np.tile(te, (len(v), 1)), dk, S.ss(0.0, 1.3, z + 0.35 * S.noise3(v, 1.4, 3)) * 0.85)
        c = mix(c, be, S.ss(0.05, -0.9, z + 0.2 * S.noise3(v, 1.8, 9)) * 0.75)
        c = mix(c, S.lin("#3ab8b0"), 0.55 * S.ss(0.50, 0.62, S.noise3(v, 1.9, 21) + 0.35))                  # spots
        c = mix(c, mo, 0.85 * S.ss(0.10, 0.30, S.noise3(v, 1.5, 14)) * S.ss(0.15, 0.7, n[:, 2]) * S.ss(1.9, 1.2, f))   # moss
        c = mix(c, S.lin("#081018"), S.ss(0.07, 0.0, np.linalg.norm(np.c_[s, f, z] - EM, axis=1) - RM - 0.012))
        ins = np.clip(S.ss(0.10, -0.02, S.ell(np.c_[s, f, z], (0, 0.55, -0.30), (1.40, 1.62, 0.78)) - 0.02), 0, 1) * S.ss(-1.4, -1.0, f) * (z < 0.62)
        c2 = mix(np.tile(gu, (len(v), 1)), th, S.ss(0.9, -0.5, f))
        return mix(c, c2, ins), ins

    def cj(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        c = mix(np.tile(be, (len(v), 1)), te, S.ss(-1.3, -0.6, z + 0.25 * S.noise3(v, 1.6, 5)))
        c = mix(c, dk, 0.5 * S.ss(0.42, 0.6, S.noise3(v, 2.1, 7) + 0.3))
        ins = S.ss(0.08, -0.02, S.ell(np.c_[s, f, z], (0, 0.72, -0.40), (1.46, 1.66, 0.72)))
        return mix(c, mix(np.tile(gu, (len(v), 1)), th, S.ss(1.0, -0.4, f)), ins), ins

    ke = lambda v: np.clip((np.linalg.norm(S.mirror(v) - EM, axis=1) - RM) / 0.16, 0.05, 1)
    bo = hide("FishBody", body, (-2.4, -6.7, -1.9), (2.4, 2.6, 2.1), cb, 0.034, lambda v: 0.145 + 0.07 * S.ss(0.8, -2.0, v[:, 1]), bump=0.15, keep=ke, grain=14)
    jw = hide("DragonJaw", jaw, (-2.2, -1.4, -1.95), (2.2, 2.8, 0.1), cj, 0.034, lambda v: 0.145 + 0 * v[:, 0], bump=0.10, seed=2, parent=bo, origin=HJ, grain=14)
    v, f = S.polygonise(lambda p: S.smin(S.ell(p, (0, 0.7, -0.98), (0.80, 1.30, 0.22)), S.ell(p, (0, 1.4, -0.92), (0.55, 0.62, 0.20)), 0.2) + 0.03 * np.sin(p[..., 1] * 9), (-1.2, -0.9, -1.5), (1.2, 2.3, -0.5), 0.05)
    S.add_mesh("Tongue", v, f[:, ::-1], WHITE("beast_flesh", 0.3), np.tile(S.lin("#c02838"), (len(v), 1)), parent=jw, origin=HJ)
    for s in (1, -1):
        S.eyeball(f"Eye{'L' if s > 0 else 'R'}", EM * [s, 1, 1], RM, (0.55 * s, 0.85, -0.05), WHITE("eye_slit", 0.05), parent=bo)
    # teeth like church windows: tall panes of coloured glass (the page draws the lead lines)
    pal = ["#ff5a4a", "#ffc23a", "#3ad0a0", "#3a9aff", "#b86aff", "#ff7ac0"]
    U, D = S.Tubes(), S.Tubes()
    k = 0
    for a in np.linspace(-1.95, 1.95, 13):
        x, y = 1.62 * math.sin(a), 0.42 + 1.62 * math.cos(a) * (1 if abs(a) < 1.6 else 0.8)
        z = float(lip(np.array(abs(x)), np.array(y))) + 0.12
        ln = (0.92 if k % 2 else 0.60) * (0.80 + 0.20 * math.cos(a))
        o = np.array([math.sin(a), math.cos(a), 0])
        U.horn([(x, y, z), np.array([x, y, z - ln * 0.55]) + o * 0.10, np.array([x, y, z - ln]) - o * 0.05], 0.185, pal[k % 6], pal[(k + 2) % 6], seg=16, n=26, flat=0.62, power=0.62, seed=k)
        k += 1
    for a in np.linspace(-1.75, 1.75, 11):
        x, y = 1.60 * math.sin(a), 0.62 + 1.70 * math.cos(a) * (1 if abs(a) < 1.6 else 0.8)
        z = float(lip(np.array(abs(x)), np.array(y))) - 0.20
        ln = (1.15 if k % 2 else 0.72) * (0.78 + 0.22 * math.cos(a))
        o = np.array([math.sin(a), math.cos(a), 0])
        D.horn([(x, y, z), np.array([x, y, z + ln * 0.55]) + o * 0.16, np.array([x, y, z + ln]) + o * 0.04], 0.20, pal[k % 6], pal[(k + 3) % 6], seg=16, n=26, flat=0.62, power=0.62, seed=k)
        k += 1
    U.build("TeethUp", WHITE("glass_tooth", 0.05), parent=bo)
    D.build("TeethDown", WHITE("glass_tooth", 0.05), parent=jw, origin=HJ)
    # the stalk of the lure on the forehead
    T = S.Tubes()
    T.horn([(0, 1.05, 1.35), (0, 0.95, 1.95), (0, 1.25, 2.55), (0, 1.85, 2.85), (0, 2.35, 2.80)], 0.15, "#2a5a68", "#7ae8ff", rings=16, seg=14, n=60, power=0.45)
    T.build("LureStalk", WHITE("horn_dark"), parent=bo)
    # fins: a torn curtain along the back, a wide tail, two paddles
    fm = WHITE("fin_monster", 0.5)
    ff = np.linspace(0.3, -5.2, 15)
    top = [1.55 - 0.02 * (y + 1) ** 2 * (y < -1) - 0.15 * max(0, -2 - y) for y in ff]
    fin("FinTop", [(0, y, z - 0.10) for y, z in zip(ff, top)], [(0, -0.55, 1)] * 15, 0.75 + 0.75 * np.sin(np.linspace(0.25, 2.7, 15)), fm, ("#174a5a", "#48d8c8"), parent=bo, ribs=0.05, ribc=("#1c4a58", "#a8ffe8"), ragged=0.30)
    a = np.linspace(-1.05, 1.05, 11)
    fin("FinTail", [(0, -6.0 - 0.15 * math.cos(q), 0.30 + 0.22 * math.sin(q)) for q in a], [(0, -math.cos(q), math.sin(q)) for q in a], 2.3 + 0.7 * np.abs(np.sin(a * 1.4)), fm, ("#174a5a", "#48d8c8"), parent=bo, ribs=0.07, ribc=("#1c4a58", "#a8ffe8"), ragged=0.30, seed=4)
    for s, nm in ((1, "FinL"), (-1, "FinR")):
        o = (1.75 * s, -1.75, -0.45)
        a = np.linspace(0.35, 2.15, 9)
        fin(nm, [(1.70 * s, -1.45 - 0.10 * i, -0.30 - 0.05 * i) for i in range(9)], [(math.sin(q) * s, -math.cos(q) * -0.2 - 0.55, -0.30 - 0.35 * (q - 1)) for q in a], 1.9 + 0.55 * np.sin(np.linspace(0.3, 2.9, 9)), fm, ("#174a5a", "#48d8c8"), parent=bo, origin=o, sag=0.12, ribs=0.065, ribc=("#1c4a58", "#a8ffe8"), ragged=0.25, seed=6)
    # what grows on a fish after a thousand years: barnacles, shells, moss, coral
    import bpy
    me = bo.data
    n_ = len(me.vertices)
    V = np.empty(n_ * 3)
    me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3) * [1, -1, 1]
    N = S.field_normals(body, V, 0.02)
    ok = (V[:, 1] < 1.5) & (np.abs(V[:, 0]) > 0.15) & ((V[:, 2] > 0.65) | (V[:, 1] < -0.6)) & (np.linalg.norm(S.mirror(V) - EM, axis=1) > 0.75) & (V[:, 1] > -5.6)
    G, M = S.Tubes(), S.Tubes()
    rg = np.random.default_rng(3)
    for i in scatter(V, N, ok, 150, 5, 0.17):                                                      # barnacles: ringed cones with a dark mouth
        p, q = V[i], N[i]
        s = rg.uniform(0.05, 0.13)
        G.horn([p - q * 0.03, p + q * s * 1.1], s, "#e8dcc4", "#b89c88", rings=3, seg=9, n=9, power=0.35, seed=i)
        G.horn([p + q * s * 0.9, p + q * s * 1.18], s * 0.55, "#3a2430", "#1c1018", seg=8, n=4, power=0.3)
    cc = [("#ff7a5a", "#ffd0a0"), ("#ff5a9a", "#ffc0dc"), ("#e8b040", "#fff0b0")]
    for j, i in enumerate(scatter(V, N, ok & (V[:, 2] > 0.7), 26, 8, 0.55)):                       # corals
        p, q = V[i], N[i]
        for _ in range(6):
            d = q + rg.normal(0, 0.45, 3)
            d /= np.linalg.norm(d)
            h = rg.uniform(0.20, 0.42)
            G.horn([p, p + (q + d) * h * 0.35, p + d * h], 0.045, *cc[j % 3], seg=7, n=9, power=0.35)
    for i in scatter(V, N, ok & (N[:, 2] > 0.35), 900, 11, 0.07):                                   # moss: soft tufts
        p, q = V[i], N[i]
        if S.noise3(V[i][None], 1.5, 14)[0] < 0.06:
            continue
        for _ in range(3):
            d = q * 0.6 + rg.normal(0, 0.4, 3) + [0, -0.25, 0.1]
            h = rg.uniform(0.09, 0.20)
            M.horn([p, p + d * h * 0.6, p + d * h + [0, -0.03, -0.03]], 0.026, "#3f6a24", "#a8d050", seg=5, n=6, power=0.5)
    G.build("Growth", WHITE("horn_growth", 0.6), parent=bo)
    M.build("Moss", WHITE("horn_moss", 0.9), parent=bo)
    # old anchors with a bit of chain, caught in the skin
    A = S.Tubes()
    for (x, y, z, r, t) in ((1.62, -1.9, 0.75, 0.62, 0.5), (-1.45, -2.9, 0.70, 0.50, -0.7), (0.75, -0.8, 1.62, 0.42, 0.2)):
        o = np.array([x, y, z])
        c, s_ = math.cos(t), math.sin(t)
        X, Zz = np.array([0.25 * np.sign(x), c * 0.9, s_]), np.array([0.35 * np.sign(x), -s_, c * 0.9])
        at = lambda a_, b_: o + X * a_ * r + Zz * b_ * r
        A.horn([at(0, 1), at(0, 0), at(0, -1)], 0.085 * r / 0.5, "#8a5a3c", "#5a4a44", seg=9, n=14, power=0.02)
        A.horn([at(-0.55, 0.68), at(0.55, 0.68)], 0.065 * r / 0.5, "#8a5a3c", "#5a4a44", seg=9, n=8, power=0.02)
        for q in (1, -1):
            A.horn([at(0, -0.98), at(0.42 * q, -0.86), at(0.78 * q, -0.42)], 0.09 * r / 0.5, "#8a5a3c", "#5a4a44", seg=9, n=14, power=0.25)
            A.horn([at(0.62 * q, -0.30), at(0.80 * q, -0.40), at(0.84 * q, -0.08)], 0.10 * r / 0.5, "#8a5a3c", "#5a4a44", seg=6, n=8, power=0.5)
        for j in range(7):
            q = np.linspace(0, 2 * PI, 12)
            e = o + Zz * (1.1 + 0.20 * j) * r + np.array([0, -0.08 * j, -0.05 * j * j * r])
            W = X if j % 2 else np.array([1.0, 0, 0])
            A.horn([e + W * math.cos(w) * 0.08 * r + Zz * math.sin(w) * 0.14 * r for w in q], 0.032 * r / 0.5, "#7a5a48", "#6a5048", seg=6, n=22, power=0.02)
    A.build("Anchors", WHITE("horn_rust", 0.6), parent=bo)
    L.export_glb(os.path.join(OUT, "fr_monster.glb"))


EB, RB = np.array([0.52, 1.42, 0.30]), 0.24


def bigfish():
    """The catch of the year: as long as a street, orange, gold and turquoise, long silk fins. Silly, a little cross, and enormous."""
    L.reset()
    HB = (0, 1.05, -0.12)

    def lip(f):
        return -0.06 - 0.16 * S.ss(2.3, 1.1, f)

    def body(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0.1, 0.05), (0.72, 2.35, 1.08))
        d = S.smin(d, S.ell(q, (0, 1.55, 0.02), (0.60, 0.92, 0.70)), 0.3)
        d = S.smin(d, S.cap(q, (0, -1.6, 0.05), (0, -3.0, 0.10), 0.42, 0.26), 0.4)
        d = S.smin(d, S.cap(q, (0.10, 2.30, 0.10), (0.42, 1.55, 0.02), 0.13, 0.12), 0.12)
        d = S.smax(d, -(S.cap(q, (0.80, 0.72, 0.62), (0.70, 0.62, -0.62), 0.07, 0.07)), 0.09)
        rr = np.linalg.norm(q - EB, axis=-1)
        d = S.smin(d, rr - (RB + 0.05), 0.07)
        al = np.hypot((f - EB[1]) / 0.21, (z - EB[2]) / 0.21)
        d = S.smax(d, np.minimum((1 - al) * 0.10, (s - EB[0]) + 0.02), 0.02)
        d = np.maximum(d, -(rr - RB - 0.005))
        d = S.smax(d, np.minimum(lip(f) - z, (f - 1.0) * 0.8), 0.05)
        return S.smax(d, -S.ell(q, (0, 1.70, -0.10), (0.40, 0.78, 0.36)), 0.05)

    def jaw(p):
        q = S.mirror(p)
        f, z = q[..., 1], q[..., 2]
        d = S.ell(q, (0, 1.62, -0.30), (0.56, 0.86, 0.36))
        d = S.smin(d, S.cap(q, (0.12, 2.34, -0.20), (0.42, 1.6, -0.22), 0.13, 0.12), 0.12)
        d = S.smax(d, -S.ell(q, (0, 1.68, -0.08), (0.41, 0.74, 0.34)), 0.05)
        return S.smax(d, z - lip(f) + 0.02, 0.04)

    org, red, gol, tur, bel, gu = [S.lin(c) for c in ("#ff7a2a", "#e03a2a", "#ffc83a", "#1fb0b8", "#fff0c8", "#d85a78")]

    def cb(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        c = mix(np.tile(org, (len(v), 1)), red, S.ss(0.25, 0.95, z + 0.15 * S.noise3(v, 1.6, 3)))
        c = mix(c, gol, S.ss(0.0, -0.45, z + 0.1 * S.noise3(v, 1.8, 5)))
        c = mix(c, bel, S.ss(-0.45, -0.9, z))
        for a in (0.45, -0.55, -1.55, -2.45):                                                            # turquoise bands
            c = mix(c, tur, 0.95 * np.exp(-((f - a - 0.18 * np.sin(z * 2.6)) / 0.17) ** 2))
            c = mix(c, bel, 0.9 * np.exp(-((np.abs(f - a - 0.18 * np.sin(z * 2.6)) - 0.24) / 0.045) ** 2))
        c = mix(c, S.lin("#180c10"), S.ss(0.05, 0.0, np.linalg.norm(np.c_[s, f, z] - EB, axis=1) - RB - 0.01))
        ins = S.ss(0.05, -0.02, S.ell(np.c_[s, f, z], (0, 1.70, -0.10), (0.40, 0.78, 0.36)))
        return mix(c, gu, ins), ins

    def cj(v, n):
        c = mix(np.tile(bel, (len(v), 1)), gol, S.ss(-0.45, -0.2, v[:, 2]))
        ins = S.ss(0.05, -0.02, S.ell(np.c_[np.abs(v[:, 0]), v[:, 1], v[:, 2]], (0, 1.68, -0.08), (0.41, 0.74, 0.34)))
        return mix(c, gu, ins), ins

    ke = lambda v: np.clip((np.linalg.norm(S.mirror(v) - EB, axis=1) - RB) / 0.10, 0.05, 1)
    bo = hide("FishBody", body, (-1.1, -3.6, -1.3), (1.1, 2.7, 1.4), cb, 0.028, lambda v: 0.13 + 0.09 * S.ss(1.6, 0.4, v[:, 1]), bump=0.20, keep=ke, groove=0.45)
    jw = hide("DragonJaw", jaw, (-0.8, 0.6, -0.9), (0.8, 2.7, 0.1), cj, 0.028, lambda v: 0.13 + 0 * v[:, 0], bump=0.10, seed=2, parent=bo, origin=HB)
    for s in (1, -1):
        S.eyeball(f"Eye{'L' if s > 0 else 'R'}", EB * [s, 1, 1], RB, (0.95 * s, 0.42, 0.05), WHITE("eye_slit", 0.05), parent=bo)
    U, D = S.Tubes(), S.Tubes()
    for a in np.linspace(-1.4, 1.4, 11):
        x, y = 0.40 * math.sin(a), 1.72 + 0.62 * math.cos(a)
        U.horn([(x, y, float(lip(np.array(y))) + 0.05), (x, y, float(lip(np.array(y))) - 0.13)], 0.045, "#fff8e4", "#ffffff", seg=9, n=9, power=0.6)
        D.horn([(x, y, float(lip(np.array(y))) - 0.10), (x, y, float(lip(np.array(y))) + 0.09)], 0.045, "#fff8e4", "#ffffff", seg=9, n=9, power=0.6)
    U.build("TeethUp", WHITE("tooth", 0.2), parent=bo)
    D.build("TeethDown", WHITE("tooth", 0.2), parent=jw, origin=HB)
    fm, co, rc = WHITE("fin_big", 0.4), ("#ff5a2a", "#ffe08a"), ("#e03a2a", "#fff0b0")
    ff = np.linspace(0.75, -2.5, 13)
    fin("FinTop", [(0, y, 0.98 * math.sqrt(max(0.05, 1 - ((y - 0.1) / 2.7) ** 2))) for y in ff], [(0, -0.75, 1)] * 13, 0.75 + 0.95 * np.sin(np.linspace(0.3, 2.5, 13)), fm, co, parent=bo, ribs=0.035, ribc=rc, ragged=0.10)
    ff = np.linspace(-0.4, -2.6, 9)
    fin("FinLow", [(0, y, -0.90 * math.sqrt(max(0.05, 1 - ((y - 0.1) / 2.8) ** 2))) for y in ff], [(0, -0.9, -1)] * 9, 0.7 + 0.8 * np.sin(np.linspace(0.4, 2.7, 9)), fm, co, parent=bo, ribs=0.035, ribc=rc, ragged=0.10, seed=3)
    a = np.linspace(-1.0, 1.0, 15)
    fin("FinTail", [(0, -2.95 - 0.12 * math.cos(q), 0.10 + 0.24 * math.sin(q)) for q in a], [(0, -math.cos(q), math.sin(q)) for q in a], 1.7 + 1.1 * np.abs(np.sin(a * 1.5)), fm, co, parent=bo, ribs=0.045, ribc=rc, ragged=0.10, seed=4, wav=0.08)
    for s, nm in ((1, "FinL"), (-1, "FinR")):
        q = np.linspace(0.0, 1.6, 8)
        fin(nm, [(0.70 * s, 0.35 - 0.04 * i, -0.25 - 0.05 * i) for i in range(8)], [(0.75 * s, -0.55 - 0.3 * math.cos(x), 0.35 - 0.8 * x) for x in q], 1.0 + 0.4 * np.sin(np.linspace(0.3, 2.8, 8)), fm, co, parent=bo, origin=(0.70 * s, 0.35, -0.30), ribs=0.03, ribc=rc, ragged=0.10, seed=6)
    L.export_glb(os.path.join(OUT, "fr_bigfish.glb"))


if __name__ == "__main__":
    for w in sys.argv[1:] or ("monster", "bigfish"):
        dict(monster=monster, bigfish=bigfish)[w]()
