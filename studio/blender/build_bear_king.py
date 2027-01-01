"""Cast of the snow warrior film: the warrior, his sword, the wolf, the raven and the black ice bear king.

Run: .venv/bin/python blender/build_snow_cast.py [warrior blade wolf raven bear]  -> assets/bk_<name>.glb
Beasts are sculpted (sculpt.py) and covered in tufts of fur or feathers (coat). Parts turn around their own pivot:
wolf  WBody > WHead > DragonJaw, WLegFL/FR/BL/BR, WTail      raven  RBody > RHead, RWingL/R, RTail
bear  KBody > KHead > DragonJaw, KArmL/R, KLegL/R            (sculpt space: x = side, f = forward, z = up)
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import samurai as Z  # noqa: E402
import sculpt as S  # noqa: E402
from clothes import SIDES, X90, m, shade  # noqa: E402

PI = math.pi
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
P = lambda *a: np.array(a, float)
lin = S.lin


def mix(a, b, k):
    k = np.asarray(k)[..., None]
    return a * (1 - k) + b * k


def flat(h, v):
    return np.tile(lin(h), (len(v), 1))


# ---------- skin + fur ----------
def tufts(v, n, c, count, ln, w, flow, lift=0.35, droop=0.0, seed=1, wide=1.0):
    """Thousands of pointed tufts lying along `flow` on the surface (v, n) with the colours c. ln and w: arrays per vertex or numbers."""
    r = np.random.default_rng(seed)
    ln, w = np.broadcast_to(ln, len(v)), np.broadcast_to(w, len(v))
    ok = np.flatnonzero(ln > 0.01)
    i = r.choice(ok, min(count, len(ok)), replace=False)
    p, nn, cc = v[i], n[i], c[i]
    d = flow(p) + r.normal(0, 0.22, p.shape)
    d = d - nn * np.sum(d * nn, 1, keepdims=True)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    s = np.cross(d, nn)
    le, wi = (ln[i] * r.uniform(0.65, 1.3, len(i)))[:, None], (w[i] * r.uniform(0.75, 1.25, len(i)))[:, None]
    T = np.array([0, 0.3, 0.65, 1.0])
    prof = [0.75, 1.0, 0.7, 0.04]
    V, N, K = [], [], []
    tone = r.uniform(0.75, 1.2, (len(i), 1))
    for t, q in zip(T, prof):
        mid = p - nn * 0.25 * wi + d * le * t + nn * le * lift * math.sin(t * PI * 0.62) - P(0, 0, 1) * droop * le * t * t
        for a, h in ((1, 0), (0, 0.55), (-1, 0)):
            V.append(mid + s * a * wi * q * 0.5 * wide + nn * h * wi * q)
            u = nn + s * a * 0.55
            N.append(u / np.linalg.norm(u, axis=1, keepdims=True))
            K.append(np.clip(cc * tone * (0.50 + 0.75 * t), 0, 1))
    V, N, K = (np.stack(x, 1).reshape(-1, 3) for x in (V, N, K))
    b = np.arange(len(i))[:, None] * 12
    f = np.concatenate([b + np.array([[j * 3 + a, j * 3 + (a + 1) % 3, j * 3 + 3 + (a + 1) % 3, j * 3 + 3 + a]]) for j in range(3) for a in range(3)])
    q = f[:len(i)]
    fn = np.cross(V[q[:, 1]] - V[q[:, 0]], V[q[:, 3]] - V[q[:, 0]])
    if np.mean(np.sum(fn * N[q[:, 1]], 1)) < 0:
        f = f[:, ::-1]
    return V, f, K, N


def coat(name, v, n, c, count, ln, w, flow, mt, parent, origin, *a, **k):
    V, f, K, N = tufts(v, n, c, count, ln, w, flow, *a, **k)
    return S.add_mesh(name, V, f, mt, K, parent=parent, origin=origin, normals=N)


def part(name, field, lo, hi, res, mt, colour, parent=None, origin=(0, 0, 0)):
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v, res * 0.6)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    ao = S.cavity(field, v, n, ((0.05, 0.6), (0.15, 0.6), (0.4, 0.5)))
    c = colour(v, n)
    ob = S.add_mesh(name, v, f, mt, np.c_[c[:, :3] * (0.3 + 0.7 * ao)[:, None], np.ones(len(v))], parent=parent, origin=origin, normals=n)
    return ob, v, n, c * (0.45 + 0.55 * ao)[:, None]


def chain(q, pts, rs, k=0.12):
    d = None
    for a, b, r0, r1 in zip(pts[:-1], pts[1:], rs[:-1], rs[1:]):
        e = S.cap(q, a, b, r0, r1)
        d = e if d is None else S.smin(d, e, k)
    return d


def lids(d, q, E, r, tilt=0.35, op=0.55):
    """Eyelids around an eyeball at E: an almond opening, tilted down to the nose (tilt > 0 looks angry)."""
    rr = np.linalg.norm(q - E, axis=-1)
    d = S.smin(d, rr - r * 1.16, r * 0.3)
    s, z = q[..., 0] - E[0], q[..., 2] - E[2]
    u, v = s * math.cos(tilt) + z * math.sin(tilt), z * math.cos(tilt) - s * math.sin(tilt)
    al = np.hypot(u / (r * 1.0), v / (r * op))
    d = S.smax(d, np.minimum((1 - al) * r * 0.4, (q[..., 1] - E[1]) * 0.8), r * 0.08)
    return np.maximum(d, -(rr - r * 1.02))


def teeth(name, mt, parent, origin, rows):
    T = S.Tubes()
    for p, ln, r in rows:
        p = P(*p)
        T.pair([p, p + P(0.02, 0.03, ln * 0.55), p + P(0, -0.02, ln)], r, "#8a7a58", "#f0e8d4", n=14, seg=10)
    T.build(name, mt, parent=parent, origin=origin)


# ---------- wolf ----------
def wolf():
    L.reset()
    fu, sk, no, to, ey = L.mat("fur_wolf", "#ffffff", 0.85), L.mat("beast_wolf", "#ffffff", 0.8), L.mat("beast_nose", "#ffffff", 0.3), L.mat("tooth", "#ffffff", 0.22), L.mat("eye_wolf", "#ffb020", 0.05)
    HD = P(0, 2.62, 4.12)
    W, G, D, K = "#343a44", "#1d2128", "#0e1014", "#060608"

    def col(v, n):
        top = S.ss(2.9, 3.5, v[:, 2] + 0.35 * S.noise3(v, 1.6, 3)) * S.ss(2.5, 1.6, v[:, 1])
        c = mix(flat(W, v), lin(G), S.ss(2.3, 3.0, v[:, 2] + 0.3 * S.noise3(v, 1.3, 5)) * 0.9)
        c = mix(c, lin(D), top * 0.95)
        return mix(c, lin(D), 0.5 * S.ss(0.55, 0.9, S.noise3(v, 3.5, 8)))

    def col_h(v, n):
        q = S.mirror(v) - HD
        c = mix(flat(W, v), lin(G), S.ss(0.02, 0.28, q[:, 2]))
        c = mix(c, lin(D), S.ss(0.20, 0.05, q[:, 0] - 0.10 * q[:, 1]) * S.ss(0.0, 0.18, q[:, 2]) * 0.9)
        c = mix(c, lin(D), S.ss(0.42, 0.65, q[:, 2]) * 0.8)                          # ears
        c = mix(c, lin(K), S.ss(0.075, 0.0, np.linalg.norm(q - E, axis=1) - 0.10) * 0.95)
        c = mix(c, lin("#4c5562"), S.ss(0.10, 0.02, np.linalg.norm((q - P(0.24, 0.36, 0.30)) / P(1, 1, 0.7), axis=1) - 0.02) * 0.9)     # light brow spots
        return mix(c, lin(K), S.ss(0.05, 0.0, np.linalg.norm(q - P(0, 1.21, -0.06), axis=1) - 0.12))
    E = P(0.235, 0.42, 0.10)

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 1.05, 2.72), (0.74, 0.98, 0.98))
        d = S.smin(d, S.ell(q, (0, -0.25, 2.96), (0.45, 1.35, 0.50)), 0.3)
        d = S.smin(d, S.ell(q, (0.18, -1.45, 2.78), (0.52, 0.78, 0.76)), 0.25)
        d = S.smin(d, S.ell(q, (0.40, 1.15, 2.75), (0.40, 0.62, 0.85)), 0.2)
        return S.smin(d, S.cap(q, (0, 1.5, 3.1), (0, 2.35, 3.95), 0.64, 0.46), 0.3)

    def head(p):
        q = S.mirror(p) - HD
        d = S.ell(q, (0, 0, 0), (0.50, 0.54, 0.45))
        d = S.smin(d, S.cap(q, (0, 0.40, -0.02), (0, 1.08, -0.12), 0.25, 0.165), 0.14)
        d = S.smin(d, S.cap(q, (0.10, 0.55, -0.12), (0.075, 1.05, -0.17), 0.15, 0.11), 0.06)
        d = S.smin(d, S.ell(q, (0.32, 0.06, -0.14), (0.25, 0.40, 0.30)), 0.12)
        d = S.smin(d, S.cap(q, (0.13, 0.52, 0.20), (0.36, 0.30, 0.31), 0.075, 0.09), 0.06)
        d = lids(d, q, E, 0.10, 0.46, 0.50)
        d = S.smin(d, S.ell(q, (0, 1.20, -0.055), (0.105, 0.09, 0.08)), 0.03)
        d = S.smax(d, -S.ell(q, (0.05, 1.28, -0.07), (0.025, 0.04, 0.02)), 0.01)
        d = S.smax(d, np.minimum(-0.20 - q[..., 2], (q[..., 1] - 0.28)), 0.03)
        e = S.smax(S.cap((q - P(0.30, -0.12, 0.30)) * P(1, 1.7, 1), (0, 0, 0), (0.15, -0.12, 0.62), 0.22, 0.025), -S.cap((q - P(0.31, 0.03, 0.34)) * P(1, 1.7, 1), (0, 0.06, 0), (0.13, -0.04, 0.46), 0.14, 0.02), 0.03)
        return S.smin(d, e, 0.06)
    JO = HD + P(0, 0.22, -0.20)

    def jaw(p):
        q = S.mirror(p) - HD
        d = S.cap(q, (0.24, 0.25, -0.25), (0.07, 1.02, -0.27), 0.11, 0.08)
        d = S.smin(d, S.cap(q, (0, 0.35, -0.32), (0, 1.02, -0.30), 0.15, 0.09), 0.08)
        return S.smax(d, q[..., 2] + 0.215, 0.02)
    lo, hi = P(-1.4, -2.7, 1.4), P(1.4, 3.2, 5.2)
    bo, v, n, c = part("WBody", body, lo, hi, 0.05, sk, col)
    back = lambda q: np.tile(P(0, -1, -0.35), (len(q), 1)) + np.c_[np.sign(q[:, 0]) * 0.1, 0 * q[:, 0], -0.5 * S.ss(3.1, 2.4, q[:, 2])]
    ruff = S.ss(0.7, 1.6, v[:, 1])
    coat("WFur", v, n, c, 10500, 0.28 + 0.14 * ruff, 0.07 + 0.02 * ruff, back, fu, bo, (0, 0, 0), 0.38, 0.12, 2)
    mane = S.ss(3.0, 3.5, v[:, 2]) * S.ss(-1.1, 0.2, v[:, 1]) * S.ss(1.75, 1.25, v[:, 1]) * S.ss(0.75, 0.35, np.abs(v[:, 0]))          # jagged hackles over neck and shoulders
    coat("WMane", v, n, c * 0.8, 420, np.where(mane > 0.3, 0.80 * mane, 0), 0.17, lambda q: np.tile(P(0, -1, 0.15), (len(q), 1)), fu, bo, (0, 0, 0), 0.42, 0, 9)
    coat("WChest", v, n, c, 420, np.where((v[:, 1] > 1.0) & (v[:, 2] < 2.9), 0.50, 0), 0.14, lambda q: np.tile(P(0, -0.35, -1), (len(q), 1)), fu, bo, (0, 0, 0), 0.4, 0, 10)
    he, v, n, c = part("WHead", head, HD + P(-0.8, -0.75, -0.6), HD + P(0.8, 1.4, 1.2), 0.018, sk, col_h, bo, HD + P(0, -0.35, -0.2))
    q = S.mirror(v) - HD
    away = lambda x: np.c_[(x[:, 0]) * 1.1, np.full(len(x), -1.0), (x[:, 2] - HD[2]) * 0.9 - 0.12]
    nose = S.ss(1.12, 1.02, q[:, 1])
    eye = S.ss(0.02, 0.09, np.linalg.norm(q - E, axis=1) - 0.10)
    ln = (0.05 + 0.24 * S.ss(0.35, -0.3, q[:, 1]) * S.ss(0.62, 0.35, q[:, 2]) + 0.05 * S.ss(0.8, 0.3, q[:, 1])) * nose * eye * (1 - 0.9 * S.ss(-0.17, -0.20, q[:, 2]) * (q[:, 1] > 0.3))
    coat("WHeadFur", v, n, c, 9000, ln, 0.026 + 0.05 * S.ss(0.3, -0.3, q[:, 1]), away, fu, he, HD + P(0, -0.35, -0.2), 0.25, 0.05, 3)
    jw, v, n, c = part("DragonJaw", jaw, HD + P(-0.5, 0.0, -0.6), HD + P(0.5, 1.25, -0.1), 0.018, sk, lambda v, n: mix(flat(W, v), lin("#6a2028"), S.ss(0.5, 0.8, n[:, 2])), he, JO)
    coat("WJawFur", v, n, c, 2200, np.where(n[:, 2] > 0.3, 0, 0.09), 0.035, away, fu, jw, JO, 0.2, 0.1, 4)
    teeth("WTeethU", to, he, HD + P(0, -0.35, -0.2), [((0.10, 0.96, -4e-1 + 0.22) + HD * 1, -0.17, 0.034)] + [((0.10 + 0.02 * k, 0.84 - 0.11 * k, -0.18) + HD, -0.08, 0.026) for k in range(5)] + [((0.035, 1.08, -0.19) + HD, -0.06, 0.018)])
    teeth("WTeethL", to, jw, JO, [((0.085, 1.0, -0.24) + HD, 0.14, 0.028)] + [((0.10 + 0.02 * k, 0.80 - 0.11 * k, -0.24) + HD, 0.065, 0.022) for k in range(4)])
    for s in (1, -1):
        S.eyeball(f"Eye{s}", (E + HD * P(1, 1, 1)) * P(s, 1, 1), 0.10, (0.34 * s, 1.0, 0.0), ey, parent=he)
    for s, sn in ((1, "L"), (-1, "R")):
        for nm, pts, rs, paw in (("F", [(0.42, 1.25, 2.55), (0.46, 1.18, 1.45), (0.46, 1.25, 0.42)], [0.35, 0.19, 0.14], 1.42), ("B", [(0.42, -1.45, 2.65), (0.50, -1.05, 1.70), (0.50, -1.78, 0.98), (0.50, -1.62, 0.32)], [0.46, 0.27, 0.14, 0.14], -1.42)):
            def leg(p):
                x = p * P(s, 1, 1)
                d = S.smin(chain(x, pts, rs), S.ell(x, (pts[-1][0], paw, 0.17), (0.25, 0.36, 0.18)), 0.12)
                for t in (-0.15, -0.05, 0.05, 0.15):
                    d = S.smin(d, S.ell(x, (pts[-1][0] + t, paw + 0.27 - abs(t) * 0.5, 0.12), (0.075, 0.16, 0.11)), 0.025)
                return S.smax(d, -p[..., 2], 0.01)
            o = P(pts[0][0] * s, *pts[0][1:])
            cl = lambda v, n: mix(col(v, n), lin(W), S.ss(2.2, 1.4, v[:, 2]))
            le, v, n, c = part(f"WLeg{nm}{sn}", leg, (min(-0.1 * s, 1.1 * s), pts[0][1] - 1.1, -0.03), (max(-0.1 * s, 1.1 * s), pts[0][1] + 1.0, 3.3), 0.032, sk, cl, bo, o)
            coat(f"WLegFur{nm}{sn}", v, n, c, 3300, 0.06 + 0.20 * S.ss(0.7, 2.2, v[:, 2]), 0.045 + 0.03 * S.ss(0.8, 2.2, v[:, 2]), lambda x: np.tile(P(0, -0.35, -1), (len(x), 1)), fu, le, o, 0.25, 0, 5)
            T = S.Tubes()
            for t in (-0.15, -0.05, 0.05, 0.15):
                y = paw + 0.40 - abs(t) * 0.5
                T.horn([((pts[-1][0] + t) * s, y, 0.13), ((pts[-1][0] + t) * s, y + 0.09, 0.10), ((pts[-1][0] + t) * s, y + 0.13, 0.02)], 0.03, "#15151a", "#5a5a60", n=10, seg=8)
            T.build(f"WClaw{nm}{sn}", to, parent=le, origin=o)
    tp = [(0, -2.0, 3.05), (0, -2.75, 2.75), (0, -3.25, 2.05), (0, -3.5, 1.45)]
    ta, v, n, c = part("WTail", lambda p: chain(p, tp, [0.17, 0.22, 0.20, 0.06]), (-0.6, -4.0, 1.1), (0.6, -1.6, 3.5), 0.035, sk, lambda v, n: mix(mix(flat(G, v), lin(D), S.ss(0, 0.5, n[:, 2])), lin(K), S.ss(1.75, 1.45, v[:, 2])), bo, tp[0])
    coat("WTailFur", v, n, c, 2600, 0.66, 0.13, lambda x: np.tile(P(0, -0.65, -0.75), (len(x), 1)), fu, ta, tp[0], 0.45, 0, 6)
    b = L.Builder()                                                                    # collar: red cloth like the warrior's scarf, with a rune plate
    rd, br, gl = m("cloth", "#a81f24", 0.9), m("metal", "#b08040", 0.35, 1.0), m("glow", "#ff7a28", 0.4, emit=2)
    ax = np.array([0, 0.70, 0.71])
    u, w_ = P(1, 0, 0), np.cross(ax, P(1, 0, 0))
    for k in range(3):
        c0 = P(0, 1.80, 3.36) + ax * (k - 1) * 0.13
        Z.tube(b, [(lambda x: (x[0], -x[1], x[2]))(c0 + (u * math.cos(a) * 0.86 + w_ * math.sin(a) * 0.86) * (1.02 + 0.04 * math.sin(a * 5 + k))) for a in np.linspace(0, 2 * PI, 60)], 0.17, rd, seg=8)
    for sd, ln_, z_ in ((1, 2.0, 0.0), (1, 1.5, -0.22)):                                                # two torn ends of the scarf blowing back along his side
        F.sheet(b, lambda u, v: (sd * (0.80 + 0.16 * math.sin(v * 5 + z_ * 9) * v), -(1.75 - ln_ * v) - 0.03 * math.sin(u * 14), 3.30 + z_ - 0.42 * v + 0.10 * math.sin(v * 7) + (u - 0.5) * (0.46 - 0.12 * v) * (1 - 0.45 * max(0, (v - 0.8) / 0.2))), 12, 20, rd, None, th=0.05)
    ob = b.to_object("WCollar"); ob.parent = bo
    L.export_glb(os.path.join(OUT, "bk_wolf0.glb"))


def wolf_a():
    L.reset()
    fu, sk, no, to, ey = L.mat("fur_wolf", "#ffffff", 0.85), L.mat("beast_wolf", "#ffffff", 0.8), L.mat("beast_nose", "#ffffff", 0.3), L.mat("tooth", "#ffffff", 0.22), L.mat("eye_wolf", "#ffb020", 0.05)
    HD = P(0, 2.62, 4.12)
    W, G, D, K = "#2a3340", "#171d26", "#0a0c11", "#040406"

    def col(v, n):
        top = S.ss(2.9, 3.5, v[:, 2] + 0.35 * S.noise3(v, 1.6, 3)) * S.ss(2.5, 1.6, v[:, 1])
        c = mix(flat(W, v), lin(G), S.ss(2.3, 3.0, v[:, 2] + 0.3 * S.noise3(v, 1.3, 5)) * 0.9)
        c = mix(c, lin(D), top * 0.95)
        return mix(c, lin(D), 0.5 * S.ss(0.55, 0.9, S.noise3(v, 3.5, 8)))

    def col_h(v, n):
        q = S.mirror(v) - HD
        c = mix(flat(W, v), lin(G), S.ss(0.02, 0.28, q[:, 2]))
        c = mix(c, lin(D), S.ss(0.20, 0.05, q[:, 0] - 0.10 * q[:, 1]) * S.ss(0.0, 0.18, q[:, 2]) * 0.9)
        c = mix(c, lin(D), S.ss(0.42, 0.65, q[:, 2]) * 0.8)                          # ears
        c = mix(c, lin(K), S.ss(0.075, 0.0, np.linalg.norm(q - E, axis=1) - 0.10) * 0.95)
        c = mix(c, lin("#4c5562"), S.ss(0.10, 0.02, np.linalg.norm((q - P(0.24, 0.36, 0.30)) / P(1, 1, 0.7), axis=1) - 0.02) * 0.9)     # light brow spots
        return mix(c, lin(K), S.ss(0.05, 0.0, np.linalg.norm(q - P(0, 1.21, -0.06), axis=1) - 0.12))
    E = P(0.215, 0.46, 0.12)

    def body(p):                                                                    # deep chest, high shoulders, tucked waist
        q = S.mirror(p)
        d = S.ell(q, (0, 1.05, 2.78), (0.62, 0.95, 1.02))
        d = S.smin(d, S.ell(q, (0.22, 0.85, 3.45), (0.34, 0.75, 0.48)), 0.22)
        d = S.smin(d, S.cap(q, (0, 0.4, 3.2), (0, -1.3, 3.05), 0.50, 0.38), 0.3)
        d = S.smin(d, S.ell(q, (0.16, -1.5, 2.92), (0.42, 0.70, 0.62)), 0.25)
        return S.smin(d, S.cap(q, (0, 1.45, 3.15), (0, 2.45, 3.95), 0.56, 0.36), 0.28)

    def head(p):                                                                    # long narrow wedge with flat planes
        q = S.mirror(p) - HD
        d = S.ell(q, (0, 0, 0.02), (0.44, 0.56, 0.38))
        d = S.smin(d, S.cap(q, (0, 0.40, 0.0), (0, 1.22, -0.14), 0.26, 0.145), 0.12)
        d = S.smin(d, S.cap(q, (0.09, 0.60, -0.10), (0.06, 1.18, -0.18), 0.14, 0.10), 0.05)
        d = S.smin(d, S.cap(q, (0.30, 0.15, -0.10), (0.48, -0.35, -0.22), 0.20, 0.10), 0.10)
        d = S.smin(d, S.cap(q, (0.10, 0.66, 0.20), (0.40, 0.28, 0.38), 0.085, 0.085), 0.04)
        d = lids(d, q, E, 0.095, 0.62, 0.34)
        d = S.smin(d, S.ell(q, (0, 1.33, -0.08), (0.10, 0.08, 0.075)), 0.02)
        d = S.smax(d, np.minimum(-0.20 - q[..., 2], (q[..., 1] - 0.28)), 0.03)
        e = S.smax(S.cap((q - P(0.27, -0.16, 0.26)) * P(1, 1.8, 1), (0, 0, 0), (0.22, -0.62, 0.86), 0.20, 0.012), -S.cap((q - P(0.28, -0.02, 0.30)) * P(1, 1.8, 1), (0, 0.05, 0), (0.18, -0.45, 0.66), 0.12, 0.01), 0.02)
        return S.smin(d, e, 0.05)
    JO = HD + P(0, 0.22, -0.20)

    def jaw(p):
        q = S.mirror(p) - HD
        d = S.cap(q, (0.24, 0.25, -0.25), (0.055, 1.12, -0.29), 0.10, 0.07)
        d = S.smin(d, S.cap(q, (0, 0.35, -0.32), (0, 1.12, -0.31), 0.13, 0.075), 0.08)
        return S.smax(d, q[..., 2] + 0.215, 0.02)
    lo, hi = P(-1.4, -2.7, 1.4), P(1.4, 3.2, 5.2)
    bo, v, n, c = part("WBody", body, lo, hi, 0.05, sk, col)
    back = lambda q: np.tile(P(0, -1, -0.35), (len(q), 1)) + np.c_[np.sign(q[:, 0]) * 0.1, 0 * q[:, 0], -0.5 * S.ss(3.1, 2.4, q[:, 2])]
    ruff = S.ss(0.7, 1.6, v[:, 1])
    coat("WFur", v, n, c, 2600, 0.36 + 0.12 * ruff, 0.19, back, fu, bo, (0, 0, 0), 0.10, 0.05, 2, wide=1.5)
    mane = S.ss(3.0, 3.5, v[:, 2]) * S.ss(-1.1, 0.2, v[:, 1]) * S.ss(1.75, 1.25, v[:, 1]) * S.ss(0.75, 0.35, np.abs(v[:, 0]))          # jagged hackles over neck and shoulders
    coat("WMane", v, n, c * 0.8, 150, np.where(mane > 0.3, 1.25 * mane, 0), 0.34, lambda q: np.tile(P(0, -1, 0.42), (len(q), 1)), fu, bo, (0, 0, 0), 0.42, 0, 9, wide=1.2)
    coat("WChest", v, n, c, 110, np.where((v[:, 1] > 0.9) & (v[:, 2] < 2.9), 0.75, 0), 0.26, lambda q: np.tile(P(0, -0.35, -1), (len(q), 1)), fu, bo, (0, 0, 0), 0.4, 0, 10)
    he, v, n, c = part("WHead", head, HD + P(-0.8, -0.75, -0.6), HD + P(0.9, 1.7, 1.35), 0.018, sk, col_h, bo, HD + P(0, -0.35, -0.2))
    q = S.mirror(v) - HD
    away = lambda x: np.c_[(x[:, 0]) * 1.1, np.full(len(x), -1.0), (x[:, 2] - HD[2]) * 0.9 - 0.12]
    nose = S.ss(1.12, 1.02, q[:, 1])
    eye = S.ss(0.02, 0.09, np.linalg.norm(q - E, axis=1) - 0.10)
    ln = (0.05 + 0.24 * S.ss(0.35, -0.3, q[:, 1]) * S.ss(0.62, 0.35, q[:, 2]) + 0.05 * S.ss(0.8, 0.3, q[:, 1])) * nose * eye * (1 - 0.9 * S.ss(-0.17, -0.20, q[:, 2]) * (q[:, 1] > 0.3))
    coat("WHeadFur", v, n, c, 900, np.where((q[:, 1] < 0.12) & (q[:, 2] < 0.34), ln * 1.9, 0), 0.10 + 0.10 * S.ss(0.3, -0.3, q[:, 1]), away, fu, he, HD + P(0, -0.35, -0.2), 0.25, 0.05, 3)
    jw, v, n, c = part("DragonJaw", jaw, HD + P(-0.5, 0.0, -0.6), HD + P(0.5, 1.5, -0.1), 0.018, sk, lambda v, n: mix(flat(W, v), lin("#6a2028"), S.ss(0.5, 0.8, n[:, 2])), he, JO)
    coat("WJawFur", v, n, c, 160, np.where((n[:, 2] > 0.3) | (v[:, 1] > HD[1] + 0.55), 0, 0.22), 0.09, away, fu, jw, JO, 0.2, 0.1, 4)
    teeth("WTeethU", to, he, HD + P(0, -0.35, -0.2), [((0.10, 0.96, -4e-1 + 0.22) + HD * 1, -0.17, 0.034)] + [((0.10 + 0.02 * k, 0.84 - 0.11 * k, -0.18) + HD, -0.08, 0.026) for k in range(5)] + [((0.035, 1.08, -0.19) + HD, -0.06, 0.018)])
    teeth("WTeethL", to, jw, JO, [((0.085, 1.0, -0.24) + HD, 0.14, 0.028)] + [((0.10 + 0.02 * k, 0.80 - 0.11 * k, -0.24) + HD, 0.065, 0.022) for k in range(4)])
    for s in (1, -1):
        S.eyeball(f"Eye{s}", (E + HD * P(1, 1, 1)) * P(s, 1, 1), 0.095, (0.34 * s, 1.0, 0.0), ey, parent=he)
    for s, sn in ((1, "L"), (-1, "R")):
        for nm, pts, rs, paw in (("F", [(0.38, 1.20, 2.65), (0.42, 0.98, 1.55), (0.42, 1.28, 0.42)], [0.34, 0.18, 0.125], 1.42), ("B", [(0.42, -1.45, 2.65), (0.50, -1.05, 1.70), (0.50, -1.78, 0.98), (0.50, -1.62, 0.32)], [0.44, 0.24, 0.12, 0.125], -1.42)):
            def leg(p):
                x = p * P(s, 1, 1)
                d = S.smin(chain(x, pts, rs), S.ell(x, (pts[-1][0], paw, 0.17), (0.25, 0.36, 0.18)), 0.12)
                for t in (-0.15, -0.05, 0.05, 0.15):
                    d = S.smin(d, S.ell(x, (pts[-1][0] + t, paw + 0.27 - abs(t) * 0.5, 0.12), (0.075, 0.16, 0.11)), 0.025)
                return S.smax(d, -p[..., 2], 0.01)
            o = P(pts[0][0] * s, *pts[0][1:])
            cl = lambda v, n: mix(col(v, n), lin(W), S.ss(2.2, 1.4, v[:, 2]))
            le, v, n, c = part(f"WLeg{nm}{sn}", leg, (min(-0.1 * s, 1.1 * s), pts[0][1] - 1.1, -0.03), (max(-0.1 * s, 1.1 * s), pts[0][1] + 1.0, 3.3), 0.032, sk, cl, bo, o)
            coat(f"WLegFur{nm}{sn}", v, n, c, 420, 0.50 * S.ss(1.5, 2.3, v[:, 2]), 0.09 + 0.10 * S.ss(0.8, 2.2, v[:, 2]), lambda x: np.tile(P(0, -0.35, -1), (len(x), 1)), fu, le, o, 0.25, 0, 5)
            T = S.Tubes()
            for t in (-0.15, -0.05, 0.05, 0.15):
                y = paw + 0.40 - abs(t) * 0.5
                T.horn([((pts[-1][0] + t) * s, y, 0.13), ((pts[-1][0] + t) * s, y + 0.09, 0.10), ((pts[-1][0] + t) * s, y + 0.13, 0.02)], 0.03, "#15151a", "#5a5a60", n=10, seg=8)
            T.build(f"WClaw{nm}{sn}", to, parent=le, origin=o)
    tp = [(0, -2.0, 3.05), (0, -2.75, 2.75), (0, -3.25, 2.05), (0, -3.5, 1.45)]
    ta, v, n, c = part("WTail", lambda p: chain(p, tp, [0.17, 0.22, 0.20, 0.06]), (-0.6, -4.0, 1.1), (0.6, -1.6, 3.5), 0.035, sk, lambda v, n: mix(mix(flat(G, v), lin(D), S.ss(0, 0.5, n[:, 2])), lin(K), S.ss(1.75, 1.45, v[:, 2])), bo, tp[0])
    coat("WTailFur", v, n, c, 420, 1.15, 0.30, lambda x: np.tile(P(0, -0.65, -0.75), (len(x), 1)), fu, ta, tp[0], 0.45, 0, 6)
    b = L.Builder()                                                                    # collar: red cloth like the warrior's scarf, with a rune plate
    rd, br, gl = m("cloth", "#a81f24", 0.9), m("metal", "#b08040", 0.35, 1.0), m("glow", "#ff7a28", 0.4, emit=2)
    ax = np.array([0, 0.70, 0.71])
    u, w_ = P(1, 0, 0), np.cross(ax, P(1, 0, 0))
    for k in range(3):
        c0 = P(0, 1.80, 3.36) + ax * (k - 1) * 0.13
        Z.tube(b, [(lambda x: (x[0], -x[1], x[2]))(c0 + (u * math.cos(a) * 0.86 + w_ * math.sin(a) * 0.86) * (1.02 + 0.04 * math.sin(a * 5 + k))) for a in np.linspace(0, 2 * PI, 60)], 0.115, rd, seg=8)
    for sd, ln_, z_ in ((1, 2.0, 0.0), (1, 1.5, -0.22)):                                                # two torn ends of the scarf blowing back along his side
        F.sheet(b, lambda u, v: (sd * (0.80 + 0.16 * math.sin(v * 5 + z_ * 9) * v), -(1.75 - ln_ * v) - 0.03 * math.sin(u * 14), 3.30 + z_ - 0.42 * v + 0.10 * math.sin(v * 7) + (u - 0.5) * (0.46 - 0.12 * v) * (1 - 0.45 * max(0, (v - 0.8) / 0.2))), 12, 20, rd, None, th=0.05)
    ob = b.to_object("WCollar"); ob.parent = bo
    L.export_glb(os.path.join(OUT, "bk_wolfA.glb"))


def wolf_b():
    L.reset()
    fu, sk, no, to, ey = L.mat("fur_wolf", "#ffffff", 0.85), L.mat("beast_wolf", "#ffffff", 0.8), L.mat("beast_nose", "#ffffff", 0.3), L.mat("tooth", "#ffffff", 0.22), L.mat("eye_wolf", "#ffb020", 0.05)
    HD = P(0, 2.62, 4.12)
    W, G, D, K = "#343a44", "#1d2128", "#0e1014", "#060608"

    def col(v, n):
        top = S.ss(2.9, 3.5, v[:, 2] + 0.35 * S.noise3(v, 1.6, 3)) * S.ss(2.5, 1.6, v[:, 1])
        c = mix(flat(W, v), lin(G), S.ss(2.3, 3.0, v[:, 2] + 0.3 * S.noise3(v, 1.3, 5)) * 0.9)
        c = mix(c, lin(D), top * 0.95)
        return mix(c, lin(D), 0.5 * S.ss(0.55, 0.9, S.noise3(v, 3.5, 8)))

    def col_h(v, n):
        q = S.mirror(v) - HD
        c = mix(flat(W, v), lin(G), S.ss(0.02, 0.28, q[:, 2]))
        c = mix(c, lin(D), S.ss(0.20, 0.05, q[:, 0] - 0.10 * q[:, 1]) * S.ss(0.0, 0.18, q[:, 2]) * 0.9)
        c = mix(c, lin(D), S.ss(0.42, 0.65, q[:, 2]) * 0.8)                          # ears
        c = mix(c, lin(K), S.ss(0.075, 0.0, np.linalg.norm(q - E, axis=1) - 0.10) * 0.95)
        c = mix(c, lin("#4c5562"), S.ss(0.10, 0.02, np.linalg.norm((q - P(0.24, 0.36, 0.30)) / P(1, 1, 0.7), axis=1) - 0.02) * 0.9)     # light brow spots
        return mix(c, lin(K), S.ss(0.05, 0.0, np.linalg.norm(q - P(0, 1.21, -0.06), axis=1) - 0.12))
    E = P(0.235, 0.42, 0.10)

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 1.05, 2.72), (0.74, 0.98, 0.98))
        d = S.smin(d, S.ell(q, (0, -0.25, 2.96), (0.45, 1.35, 0.50)), 0.3)
        d = S.smin(d, S.ell(q, (0.18, -1.45, 2.78), (0.52, 0.78, 0.76)), 0.25)
        d = S.smin(d, S.ell(q, (0.40, 1.15, 2.75), (0.40, 0.62, 0.85)), 0.2)
        return S.smin(d, S.cap(q, (0, 1.5, 3.1), (0, 2.35, 3.95), 0.64, 0.46), 0.3)

    def head(p):
        q = S.mirror(p) - HD
        d = S.ell(q, (0, -0.02, 0), (0.45, 0.56, 0.41))
        d = S.smin(d, S.cap(q, (0, 0.40, -0.02), (0, 1.26, -0.13), 0.225, 0.135), 0.13)
        d = S.smin(d, S.cap(q, (0.10, 0.55, -0.12), (0.06, 1.22, -0.18), 0.14, 0.095), 0.06)
        d = S.smin(d, S.ell(q, (0.32, 0.06, -0.14), (0.25, 0.40, 0.30)), 0.12)
        d = S.smin(d, S.cap(q, (0.13, 0.52, 0.20), (0.38, 0.26, 0.33), 0.085, 0.10), 0.05)
        d = lids(d, q, E, 0.088, 0.55, 0.40)
        d = S.smin(d, S.ell(q, (0, 1.37, -0.075), (0.095, 0.085, 0.07)), 0.03)
        d = S.smax(d, -S.ell(q, (0.045, 1.44, -0.09), (0.025, 0.04, 0.02)), 0.01)
        d = S.smax(d, np.minimum(-0.20 - q[..., 2], (q[..., 1] - 0.28)), 0.03)
        e = S.smax(S.cap((q - P(0.30, -0.12, 0.30)) * P(1, 1.7, 1), (0, 0, 0), (0.15, -0.12, 0.62), 0.22, 0.025), -S.cap((q - P(0.31, 0.03, 0.34)) * P(1, 1.7, 1), (0, 0.06, 0), (0.13, -0.04, 0.46), 0.14, 0.02), 0.03)
        return S.smin(d, e, 0.06)
    JO = HD + P(0, 0.22, -0.20)

    def jaw(p):
        q = S.mirror(p) - HD
        d = S.cap(q, (0.24, 0.25, -0.25), (0.055, 1.2, -0.28), 0.11, 0.08)
        d = S.smin(d, S.cap(q, (0, 0.35, -0.32), (0, 1.2, -0.30), 0.15, 0.09), 0.08)
        return S.smax(d, q[..., 2] + 0.215, 0.02)
    lo, hi = P(-1.4, -2.7, 1.4), P(1.4, 3.2, 5.2)
    bo, v, n, c = part("WBody", body, lo, hi, 0.05, sk, col)
    back = lambda q: np.tile(P(0, -1, -0.35), (len(q), 1)) + np.c_[np.sign(q[:, 0]) * 0.1, 0 * q[:, 0], -0.5 * S.ss(3.1, 2.4, q[:, 2])]
    ruff = S.ss(0.7, 1.6, v[:, 1])
    coat("WFur", v, n, c, 10500, 0.28 + 0.14 * ruff, 0.07 + 0.02 * ruff, back, fu, bo, (0, 0, 0), 0.38, 0.12, 2)
    mane = S.ss(3.0, 3.5, v[:, 2]) * S.ss(-1.1, 0.2, v[:, 1]) * S.ss(1.75, 1.25, v[:, 1]) * S.ss(0.75, 0.35, np.abs(v[:, 0]))          # jagged hackles over neck and shoulders
    coat("WMane", v, n, c * 0.8, 420, np.where(mane > 0.3, 0.80 * mane, 0), 0.17, lambda q: np.tile(P(0, -1, 0.15), (len(q), 1)), fu, bo, (0, 0, 0), 0.42, 0, 9)
    coat("WChest", v, n, c, 420, np.where((v[:, 1] > 1.0) & (v[:, 2] < 2.9), 0.50, 0), 0.14, lambda q: np.tile(P(0, -0.35, -1), (len(q), 1)), fu, bo, (0, 0, 0), 0.4, 0, 10)
    he, v, n, c = part("WHead", head, HD + P(-0.8, -0.75, -0.6), HD + P(0.8, 1.6, 1.2), 0.018, sk, col_h, bo, HD + P(0, -0.35, -0.2))
    q = S.mirror(v) - HD
    away = lambda x: np.c_[(x[:, 0]) * 1.1, np.full(len(x), -1.0), (x[:, 2] - HD[2]) * 0.9 - 0.12]
    nose = S.ss(1.12, 1.02, q[:, 1])
    eye = S.ss(0.02, 0.09, np.linalg.norm(q - E, axis=1) - 0.10)
    ln = (0.05 + 0.24 * S.ss(0.35, -0.3, q[:, 1]) * S.ss(0.62, 0.35, q[:, 2]) + 0.05 * S.ss(0.8, 0.3, q[:, 1])) * nose * eye * (1 - 0.9 * S.ss(-0.17, -0.20, q[:, 2]) * (q[:, 1] > 0.3))
    coat("WHeadFur", v, n, c, 9000, ln, 0.026 + 0.05 * S.ss(0.3, -0.3, q[:, 1]), away, fu, he, HD + P(0, -0.35, -0.2), 0.25, 0.05, 3)
    jw, v, n, c = part("DragonJaw", jaw, HD + P(-0.5, 0.0, -0.6), HD + P(0.5, 1.45, -0.1), 0.018, sk, lambda v, n: mix(flat(W, v), lin("#6a2028"), S.ss(0.5, 0.8, n[:, 2])), he, JO)
    coat("WJawFur", v, n, c, 2200, np.where(n[:, 2] > 0.3, 0, 0.09), 0.035, away, fu, jw, JO, 0.2, 0.1, 4)
    teeth("WTeethU", to, he, HD + P(0, -0.35, -0.2), [((0.10, 0.96, -4e-1 + 0.22) + HD * 1, -0.17, 0.034)] + [((0.10 + 0.02 * k, 0.84 - 0.11 * k, -0.18) + HD, -0.08, 0.026) for k in range(5)] + [((0.035, 1.08, -0.19) + HD, -0.06, 0.018)])
    teeth("WTeethL", to, jw, JO, [((0.085, 1.0, -0.24) + HD, 0.14, 0.028)] + [((0.10 + 0.02 * k, 0.80 - 0.11 * k, -0.24) + HD, 0.065, 0.022) for k in range(4)])
    for s in (1, -1):
        S.eyeball(f"Eye{s}", (E + HD * P(1, 1, 1)) * P(s, 1, 1), 0.088, (0.34 * s, 1.0, 0.0), ey, parent=he)
    for s, sn in ((1, "L"), (-1, "R")):
        for nm, pts, rs, paw in (("F", [(0.42, 1.25, 2.55), (0.46, 1.18, 1.45), (0.46, 1.25, 0.42)], [0.35, 0.19, 0.14], 1.42), ("B", [(0.42, -1.45, 2.65), (0.50, -1.05, 1.70), (0.50, -1.78, 0.98), (0.50, -1.62, 0.32)], [0.46, 0.27, 0.14, 0.14], -1.42)):
            def leg(p):
                x = p * P(s, 1, 1)
                d = S.smin(chain(x, pts, rs), S.ell(x, (pts[-1][0], paw, 0.17), (0.25, 0.36, 0.18)), 0.12)
                for t in (-0.15, -0.05, 0.05, 0.15):
                    d = S.smin(d, S.ell(x, (pts[-1][0] + t, paw + 0.27 - abs(t) * 0.5, 0.12), (0.075, 0.16, 0.11)), 0.025)
                return S.smax(d, -p[..., 2], 0.01)
            o = P(pts[0][0] * s, *pts[0][1:])
            cl = lambda v, n: mix(col(v, n), lin(W), S.ss(2.2, 1.4, v[:, 2]))
            le, v, n, c = part(f"WLeg{nm}{sn}", leg, (min(-0.1 * s, 1.1 * s), pts[0][1] - 1.1, -0.03), (max(-0.1 * s, 1.1 * s), pts[0][1] + 1.0, 3.3), 0.032, sk, cl, bo, o)
            coat(f"WLegFur{nm}{sn}", v, n, c, 3300, 0.06 + 0.20 * S.ss(0.7, 2.2, v[:, 2]), 0.045 + 0.03 * S.ss(0.8, 2.2, v[:, 2]), lambda x: np.tile(P(0, -0.35, -1), (len(x), 1)), fu, le, o, 0.25, 0, 5)
            T = S.Tubes()
            for t in (-0.15, -0.05, 0.05, 0.15):
                y = paw + 0.40 - abs(t) * 0.5
                T.horn([((pts[-1][0] + t) * s, y, 0.13), ((pts[-1][0] + t) * s, y + 0.09, 0.10), ((pts[-1][0] + t) * s, y + 0.13, 0.02)], 0.03, "#15151a", "#5a5a60", n=10, seg=8)
            T.build(f"WClaw{nm}{sn}", to, parent=le, origin=o)
    tp = [(0, -2.0, 3.05), (0, -2.75, 2.75), (0, -3.25, 2.05), (0, -3.5, 1.45)]
    ta, v, n, c = part("WTail", lambda p: chain(p, tp, [0.17, 0.22, 0.20, 0.06]), (-0.6, -4.0, 1.1), (0.6, -1.6, 3.5), 0.035, sk, lambda v, n: mix(mix(flat(G, v), lin(D), S.ss(0, 0.5, n[:, 2])), lin(K), S.ss(1.75, 1.45, v[:, 2])), bo, tp[0])
    coat("WTailFur", v, n, c, 2600, 0.66, 0.13, lambda x: np.tile(P(0, -0.65, -0.75), (len(x), 1)), fu, ta, tp[0], 0.45, 0, 6)
    b = L.Builder()                                                                    # collar: red cloth like the warrior's scarf, with a rune plate
    rd, br, gl = m("cloth", "#a81f24", 0.9), m("metal", "#b08040", 0.35, 1.0), m("glow", "#ff7a28", 0.4, emit=2)
    ax = np.array([0, 0.70, 0.71])
    u, w_ = P(1, 0, 0), np.cross(ax, P(1, 0, 0))
    for k in range(3):
        c0 = P(0, 1.80, 3.36) + ax * (k - 1) * 0.13
        Z.tube(b, [(lambda x: (x[0], -x[1], x[2]))(c0 + (u * math.cos(a) * 0.88 + w_ * math.sin(a) * 0.86) * (1.02 + 0.04 * math.sin(a * 5 + k))) for a in np.linspace(0, 2 * PI, 60)], 0.10, rd, seg=8)
    for sd, ln_, z_ in ((1, 2.0, 0.0), (1, 1.5, -0.22)):                                                # two torn ends of the scarf blowing back along his side
        F.sheet(b, lambda u, v: (sd * (0.80 + 0.16 * math.sin(v * 5 + z_ * 9) * v), -(1.75 - ln_ * v) - 0.03 * math.sin(u * 14), 3.30 + z_ - 0.42 * v + 0.10 * math.sin(v * 7) + (u - 0.5) * (0.46 - 0.12 * v) * (1 - 0.45 * max(0, (v - 0.8) / 0.2))), 12, 20, rd, None, th=0.05)
    ob = b.to_object("WCollar"); ob.parent = bo
    L.export_glb(os.path.join(OUT, "bk_wolf.glb"))


# ---------- raven ----------
def feather(b, p, d, up, ln, w, mt, bend=0.10):
    """One long feather: a curved blade with a raised shaft."""
    import bmesh
    p, d, up = P(*p), P(*d), P(*up)
    d /= np.linalg.norm(d)
    s = np.cross(d, up); s /= np.linalg.norm(s)
    up = np.cross(s, d)
    t = bmesh.new()
    g = []
    for i in range(13):
        u = i / 12
        k = w * 0.5 * min(1, 0.35 + u * 3) * (1 - max(0, (u - 0.72) / 0.28) ** 2.2) + 0.004
        c = p + d * ln * u - up * bend * ln * u * u
        g.append([t.verts.new(tuple((c + s * k * a + up * h * w)[[0, 1, 2]] * P(1, -1, 1))) for a, h in ((-1, -0.05), (-0.5, 0.05), (0, 0.13), (0.5, 0.05), (1, -0.05))])
    for i in range(12):
        for j in range(4):
            t.faces.new((g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j]))
    bmesh.ops.solidify(t, geom=list(t.faces), thickness=0.008)
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    b._merge(t, mt, None, smooth=True)


def raven():
    L.reset()
    sk, fu, ey, bk = L.mat("beast_raven", "#ffffff", 0.5), L.mat("fur_raven", "#ffffff", 0.35), L.mat("eye_raven", "#ffb020", 0.05), L.mat("beast_beak", "#ffffff", 0.3)
    fe = [m("feather", c, 0.32) for c in ("#16131d", "#201a28", "#2c2432")]
    wh = m("feather", "#3b303e", 0.4)
    HD = P(0, 0.62, 1.42)
    E = P(0.135, 0.10, 0.05)
    col = lambda v, n: mix(flat("#15121c", v), lin("#40344e"), 0.55 * S.ss(0.0, 0.9, n[:, 2]) * (0.6 + 0.4 * S.noise3(v, 4, 2)))

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 0, 0.85), (0.36, 0.62, 0.38))
        d = S.smin(d, S.ell(q, (0, 0.28, 0.92), (0.33, 0.36, 0.38)), 0.12)
        d = S.smin(d, S.cap(q, (0, 0.38, 1.05), (0, 0.58, 1.38), 0.27, 0.20), 0.12)
        return S.smin(d, S.cap(q, (0, -0.5, 0.80), (0, -0.85, 0.72), 0.20, 0.08), 0.15)

    def head(p):
        q = S.mirror(p) - HD
        d = S.ell(q, (0, 0, 0), (0.205, 0.25, 0.205))
        d = S.smin(d, S.cap(q, (0.05, 0.16, 0.13), (0.16, 0.06, 0.13), 0.035, 0.03), 0.03)
        return lids(d, q, E, 0.048, 0.35, 0.72)

    def beak(up):
        def f(p):
            q = S.mirror(p) - HD
            if up:
                d = chain(q, [(0, 0.16, 0.0), (0, 0.38, -0.01), (0, 0.51, -0.06), (0, 0.55, -0.11)], [0.092, 0.060, 0.026, 0.007], 0.03)
                return S.smax(d, -0.045 - 0.08 * S.ss(0.38, 0.52, q[..., 1]) - q[..., 2], 0.01)
            d = S.cap(q, (0, 0.14, -0.045), (0, 0.45, -0.075), 0.068, 0.018)
            return S.smax(d, q[..., 2] + 0.05 + 0.05 * q[..., 1], 0.01)
        return f
    bo, v, n, c = part("RBody", body, (-0.6, -1.1, 0.3), (0.6, 1.0, 1.8), 0.02, sk, col)
    coat("RCoat", v, n, c, 5200, 0.17, 0.085, lambda x: np.tile(P(0, -1, -0.45), (len(x), 1)), fu, bo, (0, 0, 0), 0.16, 0, 2, wide=1.2)
    ho = HD + P(0, -0.12, -0.1)
    coat("RHackles", v, n, c * 1.25, 520, np.where((v[:, 1] > 0.12) & (v[:, 2] > 0.85) & (v[:, 2] < 1.36), 0.34, 0), 0.115, lambda x: np.tile(P(0, 0.25, -1), (len(x), 1)), fu, bo, (0, 0, 0), 0.5, 0, 7, wide=1.1)   # ragged throat feathers
    he, v, n, c = part("RHead", head, HD - 0.4, HD + 0.4, 0.010, sk, col, bo, ho)
    q = S.mirror(v) - HD
    ln = 0.085 * S.ss(0.0, 0.03, np.linalg.norm(q - E, axis=1) - 0.06) * S.ss(0.2, 0.12, q[:, 1]) + 0.05 * S.ss(-0.05, -0.15, q[:, 2])
    coat("RHeadCoat", v, n, c, 3600, ln, 0.036, lambda x: np.tile(P(0, -1, -0.35), (len(x), 1)), fu, he, ho, 0.18, 0, 3, wide=1.2)
    bc = lambda v, n: flat("#3a3034", v)
    part("RBeakU", beak(True), HD + P(-0.2, 0, -0.25), HD + P(0.2, 0.75, 0.2), 0.008, bk, bc, he, ho)
    part("DragonJaw", beak(False), HD + P(-0.2, 0, -0.25), HD + P(0.2, 0.75, 0.2), 0.008, bk, bc, he, HD + P(0, 0.12, -0.05))
    for s in (1, -1):
        S.eyeball(f"Eye{s}", (E + HD) * P(s, 1, 1), 0.048, (0.9 * s, 0.75, 0.05), ey, parent=he)
        b = L.Builder()                                                                # spread wing: long finger feathers, then two rows of covers
        sh, wr = P(0.26, 0.22, 1.05), P(1.05, 0.42, 1.42)
        for i in range(10):                                                            # primaries
            a = 0.10 + 1.25 * (i / 9) ** 0.9
            d = (math.cos(a), -math.sin(a) * 0.95 + 0.18, 0.22 * math.cos(a))
            o = wr + (P(1.35, 0.42, 1.52) - wr) * (1 - i / 9) * 0.8
            feather(b, o * P(s, 1, 1) + P(0, 0, 0.004 * i), P(*d) * P(s, 1, 1), (0, 0.1, 1), 1.55 - 0.055 * i, 0.20, wh if (i == 3 and s > 0) else fe[i % 3], bend=-0.10)
        for i in range(9):                                                             # secondaries
            o = wr + (sh - wr) * (i + 0.3) / 9
            feather(b, o * P(s, 1, 1) + P(0, 0, 0.03 + 0.004 * i), P(0.16 - 0.03 * i, -1, -0.10) * P(s, 1, 1), (0, 0, 1), 1.05 - 0.03 * i, 0.21, fe[(i + 1) % 3])
        for row, (n_, le_, dz) in enumerate(((15, 0.52, 0.05), (17, 0.32, 0.075), (18, 0.20, 0.10))):
            for i in range(n_):
                u = i / (n_ - 1)
                o = sh + (wr - sh) * min(1, u * 1.45) + (P(1.42, 0.40, 1.55) - wr) * max(0, u * 1.45 - 1) / 0.45
                feather(b, (o + P(0, 0.02 * row, 0)) * P(s, 1, 1) + P(0, 0, dz), P(0.1 + 1.1 * u * u, -1, 0.1 * u) * P(s, 1, 1), (0, 0, 1), le_, 0.17 - 0.02 * row, fe[(i * 2 + row) % 3])
        Z.tube(b, [(x[0] * s, -x[1], x[2] + 0.05) for x in (sh, (sh + wr) / 2 + P(0, 0.05, 0.05), wr, P(1.42, 0.42, 1.55))], lambda u: 0.055 * (1 - 0.6 * u), fe[1], seg=10)
        ob = b.to_object("RWing" + ("L" if s > 0 else "R"))
        for vv in ob.data.vertices:
            vv.co.x -= sh[0] * s; vv.co.y += sh[1]; vv.co.z -= sh[2]
        ob.location = (sh[0] * s, -sh[1], sh[2]); ob.parent = bo; ob["origin"] = [sh[0] * s, sh[1], sh[2]]
        k = np.linspace(0, 1, 400)                                                     # small feathers all around the arm of the wing
        ln_ = np.stack([np.interp(k, (0, 0.38, 0.75, 1), [x[j] for x in (sh, (sh + wr) / 2 + P(0, 0.05, 0.05), wr, P(1.42, 0.42, 1.55))]) for j in range(3)], -1)
        g = np.random.default_rng(8).uniform(0, 2 * PI, 400)
        nn = np.c_[0.15 * np.cos(g), np.cos(g), np.sin(g)]
        pp = (ln_ + nn * (0.05 * (1 - 0.6 * k))[:, None]) * P(s, 1, 1)
        coat("RArm" + ("L" if s > 0 else "R"), pp, nn, col(pp, nn), 400, 0.19, 0.085, lambda x: np.tile(P(0.25 * s, -1, 0), (len(x), 1)), fu, ob, sh * P(s, 1, 1), 0.12, 0, 3, wide=1.2)
        T = S.Tubes()                                                                  # feet
        k, a = P(0.14 * s, 0.02, 0.52), P(0.15 * s, 0.06, 0.16)
        T.horn([P(0.14 * s, 0.0, 0.70), k, a, a + P(0, 0, -0.02)], 0.05, "#1a1a20", "#30303a", rings=9, n=26, seg=10, power=0.15)
        for t in (-0.6, 0, 0.6, PI):
            dd = P(math.sin(t), math.cos(t), 0)
            T.horn([a, a + dd * 0.12 + P(0, 0, -0.02), a + dd * 0.24 + P(0, 0, -0.07), a + dd * 0.30 + P(0, 0, -0.16)], 0.032, "#1a1a20", "#50505a", rings=6, n=26, seg=8, power=0.7)
        T.build(f"RFoot{s}", L.mat("horn_foot", "#ffffff", 0.45), parent=bo)
    b = L.Builder()
    for i in range(9):
        a = (i - 4) * 0.13
        feather(b, (0.03 * (i - 4), -0.72, 0.78 + 0.012 * (4 - abs(i - 4))), (math.sin(a), -math.cos(a), -0.12), (0, 0, 1), 0.98 - 0.045 * abs(i - 4), 0.20, fe[i % 3])
    b.cyl((0.148, -0.045, 0.30), 0.062, 0.07, m("metal", "#c08a44", 0.35, 1.0), seg=16)               # bronze ring on one leg
    b.to_object("RTail").parent = bo
    L.export_glb(os.path.join(OUT, "bk_raven.glb"))


# ---------- the black ice bear king ----------
def shard(Vs, Fs, Cs, p, d, ln, r, rnd, glow=0.0, sides=6):
    """One ice crystal: a six-sided spike with a slanted point. Separate points per face, so every facet is flat."""
    p, d = P(*p), P(*d); d /= np.linalg.norm(d)
    a = np.cross(d, [0.3, 0.8, 0.2]); a /= np.linalg.norm(a)
    b = np.cross(d, a)
    ang = np.sort(rnd.uniform(-0.25, 0.25, sides) + np.arange(sides) * 2 * PI / sides)
    rr = r * rnd.uniform(0.75, 1.2, sides)
    ring = lambda t, k: p + d * ln * t + (a * np.cos(ang)[:, None] + b * np.sin(ang)[:, None]) * (rr * k)[:, None]
    R0, R1, tip = ring(-0.12, 0.8), ring(0.62, 0.72) + d * ln * 0.10 * rnd.uniform(-1, 1, (sides, 1)), p + d * ln + a * r * 0.2
    lo, hi, tp = lin("#040509"), lin("#0a1120"), lin("#5a9fd8")
    for i in range(sides):
        j = (i + 1) % sides
        k = rnd.uniform(0.6, 1.5)
        for q, cs in (((R0[i], R0[j], R1[j], R1[i]), ((lo, 1 - glow), (lo, 1 - glow), (hi * k, 1), (hi * k, 1))), ((R1[i], R1[j], tip, tip + d * 1e-4), ((hi * k, 1), (hi * k, 1), (tp * 0.55, 1), (tp * 0.55, 1)))):
            n0 = len(Vs)
            q = [np.asarray(x) for x in q]
            if np.cross(q[1] - q[0], q[2] - q[0]) @ (sum(q) / 4 - (p + d * ln * 0.4)) < 0:
                q, cs = q[::-1], cs[::-1]
            Vs.extend(q); Cs.extend([(*c, al) for c, al in cs]); Fs.append((n0, n0 + 1, n0 + 2, n0 + 3))


def ice(name, mt, parent, origin, items, seed=1):
    r = np.random.default_rng(seed)
    V, Fc, Co = [], [], []
    for it in items:
        shard(V, Fc, Co, *it[:4], r, *(it[4:]))
    return S.add_mesh(name, np.array(V), np.array(Fc), mt, np.array(Co), parent=parent, origin=origin)


def bear():
    L.reset()
    fu, sk, no, to, ey, ic = L.mat("fur_bear", "#ffffff", 0.6), L.mat("beast_bear", "#ffffff", 0.7), L.mat("beast_nose", "#ffffff", 0.25), L.mat("tooth", "#ffffff", 0.22), L.mat("eye_king", "#7fdcff", 0.05), L.mat("beast_ice", "#ffffff", 0.08)
    HD = P(0, 1.55, 9.75)
    E = P(0.40, 0.80, 0.20)
    K, B, T_ = "#050608", "#0c1018", "#26303f"
    rn = np.random.default_rng(5)

    def col(v, n):
        c = mix(flat(K, v), lin(B), 0.8 * S.ss(-0.2, 0.7, S.noise3(v, 0.9, 3) + 0.4 * n[:, 2]))
        return mix(c, lin(T_), 0.55 * S.ss(0.35, 0.9, n[:, 2] + 0.35 * S.noise3(v, 2.2, 6)))                    # frost lying on top of the fur

    def col_h(v, n):
        q = S.mirror(v) - HD
        c = col(v, n)
        c = mix(c, lin("#2a3242"), S.ss(0.7, 1.5, q[:, 1]) * 0.7)
        return mix(c, lin("#050609"), S.ss(0.08, 0.0, np.linalg.norm((q - P(0, 1.98, -0.14)) / P(1.3, 1, 1), axis=1) - 0.22))

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 0.20, 4.3), (1.95, 1.62, 2.0))
        d = S.smin(d, S.ell(q, (0, 0.05, 6.6), (2.05, 1.50, 1.75)), 0.6)
        d = S.smin(d, S.ell(q, (1.45, 0.0, 7.35), (0.95, 0.95, 0.90)), 0.4)
        d = S.smin(d, S.ell(q, (0.8, 0.95, 6.9), (0.95, 0.62, 0.85)), 0.3)                                    # chest
        return S.smin(d, S.cap(q, (0, 0.15, 8.0), (0, 1.15, 9.45), 1.20, 0.86), 0.5)

    def head(p):
        q = S.mirror(p) - HD
        d = S.ell(q, (0, -0.05, 0.02), (0.84, 0.98, 0.76))
        d = S.smin(d, S.cap(q, (0, 0.65, -0.02), (0, 1.72, -0.20), 0.44, 0.30), 0.22)                          # long polar bear muzzle
        d = S.smin(d, S.cap(q, (0.20, 0.85, -0.18), (0.16, 1.72, -0.28), 0.25, 0.20), 0.09)
        d = S.smin(d, S.ell(q, (0.52, 0.10, -0.22), (0.42, 0.62, 0.48)), 0.2)
        d = S.smin(d, S.cap(q, (0.16, 1.02, 0.31), (0.66, 0.62, 0.52), 0.115, 0.16), 0.08)                      # heavy brow
        d = lids(d, q, E, 0.195, 0.42, 0.62)
        for k in range(4):                                                                                    # snarl folds on the nose
            d = d + 0.028 * np.exp(-((q[..., 1] - 1.05 - 0.13 * k + 0.5 * (q[..., 0] - 0.1)) / 0.035) ** 2) * S.ss(-0.1, 0.05, q[..., 2]) * (q[..., 1] > 0.85)
        d = S.smin(d, S.ell(q, (0, 1.98, -0.11), (0.22, 0.15, 0.15)), 0.05)
        d = S.smax(d, -S.ell(q, (0.10, 2.12, -0.13), (0.05, 0.08, 0.04)), 0.02)
        d = S.smax(d, np.minimum(-0.33 + 0.07 * S.ss(1.2, 1.7, q[..., 1]) - q[..., 2], (q[..., 1] - 0.42)), 0.05)
        e = S.smax(S.ell(q, (0.70, -0.30, 0.66), (0.27, 0.15, 0.30)), -S.ell(q, (0.71, -0.16, 0.67), (0.17, 0.10, 0.19)), 0.04)
        return S.smin(d, e, 0.10)
    JO = HD + P(0, 0.30, -0.35)

    def jaw(p):
        q = S.mirror(p) - HD
        d = S.cap(q, (0.46, 0.30, -0.44), (0.15, 1.62, -0.46), 0.22, 0.16)
        d = S.smin(d, S.cap(q, (0, 0.55, -0.60), (0, 1.62, -0.52), 0.28, 0.18), 0.14)
        d = S.smax(d, -S.ell(q, (0, 1.0, -0.33), (0.22, 0.70, 0.13)), 0.04)
        return S.smax(d, q[..., 2] + 0.355, 0.04)
    down = lambda x: np.c_[x[:, 0] * 0.12, np.full(len(x), -0.12), np.full(len(x), -1.0)]
    bo, v, n, c = part("KBody", body, (-3.0, -2.2, 1.8), (3.0, 3.0, 10.6), 0.085, sk, col)
    mane = S.ss(5.8, 7.6, v[:, 2])
    coat("KFur", v, n, c, 17000, 0.62 + 0.42 * mane, 0.155 + 0.05 * mane, down, fu, bo, (0, 0, 0), 0.34, 0, 2)
    ho = HD + P(0, -0.6, -0.4)
    he, v, n, c = part("KHead", head, HD + P(-1.3, -1.3, -1.0), HD + P(1.3, 2.4, 1.3), 0.032, sk, col_h, bo, ho)
    q = S.mirror(v) - HD
    away = lambda x: np.c_[x[:, 0] * 0.9, np.full(len(x), -1.0), (x[:, 2] - HD[2]) * 0.6 - 0.25]
    ln = (0.07 + 0.42 * S.ss(0.55, -0.4, q[:, 1]) + 0.10 * S.ss(1.2, 0.5, q[:, 1])) * S.ss(1.86, 1.6, q[:, 1]) * S.ss(0.02, 0.13, np.linalg.norm(q - E, axis=1) - 0.195)
    ln = np.where((n[:, 2] < -0.5) & (q[:, 1] > 0.4) & (q[:, 2] < -0.2), 0, ln)
    coat("KHeadFur", v, n, c, 11000, ln, 0.045 + 0.09 * S.ss(0.6, -0.3, q[:, 1]), away, fu, he, ho, 0.25, 0.05, 3)
    jw, v, n, c = part("DragonJaw", jaw, HD + P(-0.9, -0.1, -1.0), HD + P(0.9, 2.0, -0.2), 0.03, sk, lambda v, n: mix(flat("#151a24", v), lin("#3a1420"), S.ss(0.4, 0.8, n[:, 2])), he, JO)
    coat("KJawFur", v, n, c, 3200, np.where(n[:, 2] > 0.2, 0, 0.20), 0.07, away, fu, jw, JO, 0.2, 0.3, 4)
    b = L.Builder()
    b.sphere((0, -(HD[1] + 1.0), HD[2] - 0.50), 0.26, m("beast", "#7a2436", 0.3), scale=(0.75, 2.4, 0.35), seg=20)
    o = b.to_object("KTongue"); o.parent = jw; o.location = (0, JO[1], -JO[2])
    teeth("KTeethU", to, he, ho, [((0.21, 1.66, -0.28) + HD, -0.46, 0.085)] + [((0.27 + 0.035 * k, 1.42 - 0.17 * k, -0.30) + HD, -0.18, 0.06) for k in range(5)] + [((0.06, 1.83, -0.28) + HD, -0.13, 0.04), ((0.14, 1.80, -0.28) + HD, -0.14, 0.04)])
    teeth("KTeethL", to, jw, JO, [((0.17, 1.62, -0.42) + HD, 0.38, 0.075)] + [((0.24 + 0.04 * k, 1.34 - 0.17 * k, -0.40) + HD, 0.15, 0.05) for k in range(4)] + [((0.06, 1.70, -0.42) + HD, 0.11, 0.035)])
    for s in (1, -1):
        S.eyeball(f"Eye{s}", (E + HD) * P(s, 1, 1), 0.195, (0.22 * s, 1.0, -0.03), ey, parent=he)
    cr = []                                                                                                   # crown: one ring of tall black ice spikes
    for i in range(15):
        a = 2 * PI * i / 15
        big = i % 3 == 0
        d = P(math.sin(a) * 0.32, math.cos(a) * 0.32 - 0.10, 1)
        cr.append((HD + P(math.sin(a) * 0.70, math.cos(a) * 0.70 - 0.22, 0.74), d, (1.45 if i == 0 else 1.15) if big else 0.62, 0.17 if big else 0.13, 0.9))
    for i in range(30):
        a = 2 * PI * i / 30
        cr.append((HD + P(math.sin(a) * 0.76, math.cos(a) * 0.76 - 0.22, 0.70), (math.cos(a), -math.sin(a), 0.25 * (-1) ** i), 0.26, 0.10, 0.5))
    ice("KCrown", ic, he, ho, cr, 3)
    sp = []                                                                                                   # ice breaking out of shoulders and back
    for s in (1, -1):
        for i in range(17):
            a, u = rn.uniform(-1.2, 1.2), rn.uniform(0, 1)
            p = P(s * (1.45 + 0.75 * u), 0.75 * math.sin(a), 7.75 + 0.35 * (1 - u) - 0.1 * abs(a))
            sp.append((p, (s * (0.35 + 0.8 * u), 0.55 * math.sin(a) - 0.15, 1.0), rn.uniform(0.7, 1.35) if i % 4 else rn.uniform(1.8, 2.5), rn.uniform(0.17, 0.30) + (0.12 if i % 4 == 0 else 0), 0.9))
    for i in range(16):
        z = 3.6 + 0.33 * i
        for x in (-0.35, 0.35):
            sp.append((P(x + rn.uniform(-0.2, 0.2), -1.30 - 0.15 * math.sin(i * 0.5), z), (x * 0.6, -1, 0.75), rn.uniform(0.6, 1.6), rn.uniform(0.15, 0.27), 0.8))
    for i in range(13):                                                                                       # broken breastplate
        a = (i - 6) * 0.20
        sp.append((P(math.sin(a) * 1.75, 0.95 + 1.05 * math.cos(a), 7.85 - 0.25 * math.cos(a * 2)), (math.sin(a) * 0.5, 0.75, -1), 1.0 + 0.45 * math.cos(a) + rn.uniform(-.35, .35), 0.25, 0.32))
    ice("KIce", ic, bo, (0, 0, 0), sp, 4)
    for s, sn in ((1, "L"), (-1, "R")):
        pts = [(1.95, 0.05, 7.35), (2.85, 0.25, 5.55), (2.75, 1.15, 3.95)]
        o = P(1.95 * s, 0.05, 7.35)

        def arm(p):
            x = p * P(s, 1, 1)
            d = S.smin(chain(x, pts, [0.92, 0.74, 0.60], 0.3), S.ell(x, (2.72, 1.40, 3.45), (0.68, 0.62, 0.62)), 0.2)
            for t in (-0.42, -0.14, 0.14, 0.42):
                d = S.smin(d, S.ell(x, (2.72 + t, 1.72 - abs(t) * 0.35, 3.00), (0.19, 0.25, 0.32)), 0.07)
            return d
        ar, v, n, c = part("KArm" + sn, arm, (min(0.9 * s, 3.9 * s), -1.2, 2.4), (max(0.9 * s, 3.9 * s), 2.6, 8.6), 0.062, sk, col, bo, o)
        coat("KArmFur" + sn, v, n, c, 7500, 0.20 + 0.42 * S.ss(3.3, 5.0, v[:, 2]), 0.10 + 0.05 * S.ss(3.3, 5.0, v[:, 2]), lambda x: np.tile(P(0, 0.15, -1), (len(x), 1)), fu, ar, o, 0.3, 0, 5)
        cl = [(P((2.72 + t) * s, 1.86 - abs(t) * 0.35, 2.84), (t * 0.25 * s, 0.45, -1), 0.95, 0.125, 0.0, 5) for t in (-0.42, -0.14, 0.14, 0.42)]
        for i in range(13):                                                                                   # ice gauntlet on the forearm
            a = 2 * PI * i / 13
            c0 = P(2.80, 0.72, 4.75)
            cl.append((c0 * P(s, 1, 1) + P(math.sin(a) * 0.62, math.cos(a) * 0.62, rn.uniform(-0.3, 0.1)), (math.sin(a) * 0.55, math.cos(a) * 0.55 - 0.3, 1), rn.uniform(0.7, 1.25), 0.23, 0.85))
        ice("KArmIce" + sn, ic, ar, o, cl, 6 + s)
        lp = [(0.95, 0.05, 3.4), (1.20, 0.45, 1.75), (1.20, 0.15, 0.65)]

        def leg(p):
            x = p * P(s, 1, 1)
            d = S.smin(chain(x, lp, [1.05, 0.80, 0.62], 0.3), S.ell(x, (1.22, 0.65, 0.36), (0.68, 0.98, 0.40)), 0.25)
            for t in (-0.42, -0.14, 0.14, 0.42):
                d = S.smin(d, S.ell(x, (1.22 + t, 1.50 - abs(t) * 0.5, 0.27), (0.19, 0.32, 0.25)), 0.07)
            return S.smax(d, -p[..., 2], 0.02)
        o = P(0.95 * s, 0.05, 3.4)
        le, v, n, c = part("KLeg" + sn, leg, (min(-0.2 * s, 2.4 * s), -1.3, -0.05), (max(-0.2 * s, 2.4 * s), 2.2, 4.6), 0.062, sk, col, bo, o)
        coat("KLegFur" + sn, v, n, c, 5500, 0.16 + 0.42 * S.ss(0.6, 2.2, v[:, 2]), 0.10 + 0.05 * S.ss(0.6, 2.2, v[:, 2]), lambda x: np.tile(P(0, -0.1, -1), (len(x), 1)), fu, le, o, 0.3, 0, 7)
        ice("KFootIce" + sn, ic, le, o, [(P((1.22 + t) * s, 1.72 - abs(t) * 0.5, 0.30), (t * 0.2 * s, 1, -0.32), 0.62, 0.115, 0.0, 5) for t in (-0.42, -0.14, 0.14, 0.42)], 9 + s)
    b = L.Builder()                                                                                           # the stolen bell of the warrior's village, on an iron chain
    ir, br, dk = m("metal", "#4a4e58", 0.45, 1.0), m("metal", "#b8803c", 0.34, 1.0), m("metal", "#5a3a1c", 0.5, 1.0)
    N = 40
    for i in range(N + 1):
        a = -2.25 + 4.5 * i / N
        p = (math.sin(a) * 1.42, -(0.55 + 1.62 * math.cos(a * 0.62) + 0.35 * math.cos(a)), 8.35 - 2.05 * math.cos(a * 0.66) ** 2)
        g = np.linspace(0, 2 * PI, 13)
        tx = P(math.cos(a), 0.3 * math.sin(a), 0.55 * math.sin(a)); tx /= np.linalg.norm(tx)
        sd = P(0, 0, 1) if i % 2 else P(0, 1, 0)
        sd = sd - tx * (sd @ tx); sd /= np.linalg.norm(sd)
        Z.tube(b, [tuple(P(*p) + tx * math.cos(q) * 0.17 + sd * math.sin(q) * 0.10) for q in g], 0.040, ir, seg=6)
    pr = [(0.0, 0.05), (0.16, 0.07), (0.27, 0.16), (0.33, 0.34), (0.38, 0.60), (0.50, 0.80), (0.56, 0.86), (0.50, 0.88), (0.40, 0.72)]
    F.sheet(b, lambda u, w: (lambda k: (math.cos(2 * PI * u) * np.interp(k, range(9), [x[0] for x in pr]), -2.72 + math.sin(2 * PI * u) * np.interp(k, range(9), [x[0] for x in pr]), 6.22 - np.interp(k, range(9), [x[1] for x in pr])))(w * 8), 40, 32, br, None, th=0.02)
    for z, r in ((5.92, 0.35), (5.52, 0.43)):
        Z.tube(b, [(math.cos(a) * r, -2.72 + math.sin(a) * r, z) for a in np.linspace(0, 2 * PI, 40)], 0.028, dk, seg=6)
    b.sphere((0, -2.72, 5.36), 0.12, dk, seg=14)
    Z.tube(b, [(math.cos(a) * 0.11, -2.72, 6.26 + math.sin(a) * 0.11) for a in np.linspace(0, 2 * PI, 20)], 0.035, br, seg=8)
    b.to_object("KBell").parent = bo
    L.export_glb(os.path.join(OUT, "bk_bear0.glb"))


def bear_a():
    L.reset()
    fu, sk, no, to, ey, ic = L.mat("fur_bear", "#ffffff", 0.6), L.mat("beast_bear", "#ffffff", 0.7), L.mat("beast_nose", "#ffffff", 0.25), L.mat("tooth", "#ffffff", 0.22), L.mat("eye_king", "#7fdcff", 0.05), L.mat("beast_ice", "#ffffff", 0.08)
    HD = P(0, 2.35, 8.75)
    E = P(0.43, 0.88, 0.19)
    K, B, T_ = "#050608", "#0c1018", "#26303f"
    rn = np.random.default_rng(5)

    def col(v, n):
        c = mix(flat(K, v), lin(B), 0.8 * S.ss(-0.2, 0.7, S.noise3(v, 0.9, 3) + 0.4 * n[:, 2]))
        return mix(c, lin(T_), 0.55 * S.ss(0.35, 0.9, n[:, 2] + 0.35 * S.noise3(v, 2.2, 6)))                    # frost lying on top of the fur

    def col_h(v, n):
        q = S.mirror(v) - HD
        c = col(v, n)
        c = mix(c, lin("#2a3242"), S.ss(0.7, 1.5, q[:, 1]) * 0.7)
        return mix(c, lin("#050609"), S.ss(0.08, 0.0, np.linalg.norm((q - P(0, 1.98, -0.14)) / P(1.3, 1, 1), axis=1) - 0.22))

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 0.15, 4.2), (1.45, 1.25, 1.9))
        d = S.smin(d, S.ell(q, (0, 0.05, 6.8), (2.25, 1.55, 1.75)), 0.6)
        d = S.smin(d, S.ell(q, (1.75, -0.1, 7.75), (1.15, 1.10, 1.05)), 0.4)
        d = S.smin(d, S.ell(q, (0.8, 0.95, 6.9), (0.95, 0.62, 0.85)), 0.3)                                    # chest
        d = S.smin(d, S.ell(q, (0, -0.55, 8.35), (1.25, 1.0, 0.95)), 0.5)                                       # hump behind the head
        return S.smin(d, S.cap(q, (0, 0.5, 7.9), (0, 1.9, 8.55), 1.15, 0.80), 0.4)

    def head(p):
        q = S.mirror(p) - HD
        d = S.ell(q, (0, -0.05, 0.0), (0.74, 1.05, 0.62))
        d = S.smin(d, S.cap(q, (0, 0.65, -0.02), (0, 1.95, -0.22), 0.40, 0.24), 0.18)                          # long polar bear muzzle
        d = S.smin(d, S.cap(q, (0.20, 0.85, -0.18), (0.12, 1.92, -0.30), 0.22, 0.16), 0.09)
        d = S.smin(d, S.ell(q, (0.52, 0.10, -0.22), (0.42, 0.62, 0.48)), 0.2)
        d = S.smin(d, S.cap(q, (0.14, 1.10, 0.36), (0.78, 0.50, 0.60), 0.13, 0.15), 0.05)                      # heavy brow
        d = lids(d, q, E, 0.185, 0.50, 0.44)
        for k in range(4):                                                                                    # snarl folds on the nose
            d = d + 0.028 * np.exp(-((q[..., 1] - 1.05 - 0.13 * k + 0.5 * (q[..., 0] - 0.1)) / 0.035) ** 2) * S.ss(-0.1, 0.05, q[..., 2]) * (q[..., 1] > 0.85)
        d = S.smin(d, S.ell(q, (0, 2.15, -0.15), (0.19, 0.13, 0.13)), 0.05)
        d = S.smax(d, -S.ell(q, (0.09, 2.27, -0.17), (0.05, 0.08, 0.04)), 0.02)
        d = S.smax(d, np.minimum(-0.33 + 0.07 * S.ss(1.2, 1.7, q[..., 1]) - q[..., 2], (q[..., 1] - 0.42)), 0.05)
        e = S.smax(S.ell(q, (0.70, -0.30, 0.66), (0.27, 0.15, 0.30)), -S.ell(q, (0.71, -0.16, 0.67), (0.17, 0.10, 0.19)), 0.04)
        return S.smin(d, e, 0.10)
    JO = HD + P(0, 0.30, -0.35)

    def jaw(p):
        q = S.mirror(p) - HD
        d = S.cap(q, (0.46, 0.30, -0.44), (0.12, 1.82, -0.48), 0.20, 0.13)
        d = S.smin(d, S.cap(q, (0, 0.55, -0.60), (0, 1.82, -0.54), 0.25, 0.15), 0.14)
        d = S.smax(d, -S.ell(q, (0, 1.0, -0.33), (0.22, 0.70, 0.13)), 0.04)
        return S.smax(d, q[..., 2] + 0.355, 0.04)
    down = lambda x: np.c_[x[:, 0] * 0.12, np.full(len(x), -0.12), np.full(len(x), -1.0)]
    bo, v, n, c = part("KBody", body, (-3.4, -2.4, 1.8), (3.4, 3.6, 10.6), 0.085, sk, col)
    mane = S.ss(5.8, 7.6, v[:, 2])
    coat("KFur", v, n, c, 4200, 0.95 + 0.75 * mane, 0.34 + 0.12 * mane, down, fu, bo, (0, 0, 0), 0.22, 0, 2, wide=1.3)
    ho = HD + P(0, -0.6, -0.4)
    he, v, n, c = part("KHead", head, HD + P(-1.3, -1.3, -1.0), HD + P(1.3, 2.6, 1.3), 0.032, sk, col_h, bo, ho)
    q = S.mirror(v) - HD
    away = lambda x: np.c_[x[:, 0] * 0.9, np.full(len(x), -1.0), (x[:, 2] - HD[2]) * 0.6 - 0.25]
    ln = (0.07 + 0.42 * S.ss(0.55, -0.4, q[:, 1]) + 0.10 * S.ss(1.2, 0.5, q[:, 1])) * S.ss(1.86, 1.6, q[:, 1]) * S.ss(0.02, 0.13, np.linalg.norm(q - E, axis=1) - 0.195)
    ln = np.where((n[:, 2] < -0.5) & (q[:, 1] > 0.4) & (q[:, 2] < -0.2), 0, ln)
    coat("KHeadFur", v, n, c, 4200, ln * 1.3, 0.08 + 0.16 * S.ss(0.6, -0.3, q[:, 1]), away, fu, he, ho, 0.25, 0.05, 3)
    jw, v, n, c = part("DragonJaw", jaw, HD + P(-0.9, -0.1, -1.0), HD + P(0.9, 2.2, -0.2), 0.03, sk, lambda v, n: mix(flat("#151a24", v), lin("#3a1420"), S.ss(0.4, 0.8, n[:, 2])), he, JO)
    coat("KJawFur", v, n, c, 3200, np.where(n[:, 2] > 0.2, 0, 0.20), 0.07, away, fu, jw, JO, 0.2, 0.3, 4)
    b = L.Builder()
    b.sphere((0, -(HD[1] + 1.0), HD[2] - 0.50), 0.26, m("beast", "#7a2436", 0.3), scale=(0.75, 2.4, 0.35), seg=20)
    o = b.to_object("KTongue"); o.parent = jw; o.location = (0, JO[1], -JO[2])
    teeth("KTeethU", to, he, ho, [((0.21, 1.66, -0.28) + HD, -0.46, 0.085)] + [((0.27 + 0.035 * k, 1.42 - 0.17 * k, -0.30) + HD, -0.18, 0.06) for k in range(5)] + [((0.06, 1.83, -0.28) + HD, -0.13, 0.04), ((0.14, 1.80, -0.28) + HD, -0.14, 0.04)])
    teeth("KTeethL", to, jw, JO, [((0.17, 1.62, -0.42) + HD, 0.38, 0.075)] + [((0.24 + 0.04 * k, 1.34 - 0.17 * k, -0.40) + HD, 0.15, 0.05) for k in range(4)] + [((0.06, 1.70, -0.42) + HD, 0.11, 0.035)])
    for s in (1, -1):
        S.eyeball(f"Eye{s}", (E + HD) * P(s, 1, 1), 0.185, (0.22 * s, 1.0, -0.03), ey, parent=he)
    cr = []                                                                                                   # crown of ice horns sweeping back like antlers
    for s in (1, -1):
        p, d = HD + P(0.42 * s, -0.15, 0.50), P(0.55 * s, -0.35, 1.0)
        for k in range(3):
            l_ = 1.15 - 0.10 * k
            cr.append((p, d, l_ * 1.9, 0.27 - 0.06 * k, 0.15))
            cr.append((p + d * l_ * 0.45, d + P(1.0 * s * (-1) ** k, 0.5, 0.35), 1.15 - 0.15 * k, 0.14, 0.3))
            p = p + d / np.linalg.norm(d) * l_; d = d + P(0.10 * s, -0.16 + 0.10 * k, 0.15)
    for i in range(7):
        a = (i - 3) * 0.42
        cr.append((HD + P(math.sin(a) * 0.62, 0.30 - 0.3 * abs(a), 0.56), (math.sin(a) * 0.5, -0.35, 1), 0.62 - 0.06 * abs(i - 3), 0.13, 0.9))
    ice("KCrown", ic, he, ho, cr, 3)
    sp = []                                                                                                   # ice breaking out of shoulders and back
    for s in (1, -1):
        for i in range(17):
            a, u = rn.uniform(-1.2, 1.2), rn.uniform(0, 1)
            p = P(s * (1.45 + 0.75 * u), 0.75 * math.sin(a), 7.75 + 0.35 * (1 - u) - 0.1 * abs(a))
            sp.append((p, (s * (0.35 + 0.8 * u), 0.55 * math.sin(a) - 0.15, 1.0), rn.uniform(0.7, 1.35) if i % 4 else rn.uniform(1.8, 2.5), rn.uniform(0.17, 0.30) + (0.12 if i % 4 == 0 else 0), 0.9))
    for i in range(16):
        z = 3.6 + 0.33 * i
        for x in (-0.35, 0.35):
            sp.append((P(x + rn.uniform(-0.2, 0.2), -1.30 - 0.15 * math.sin(i * 0.5), z), (x * 0.6, -1, 0.75), rn.uniform(0.6, 1.6), rn.uniform(0.15, 0.27), 0.8))
    for i in range(13):                                                                                       # broken breastplate
        a = (i - 6) * 0.20
        sp.append((P(math.sin(a) * 1.75, 0.95 + 1.05 * math.cos(a), 7.85 - 0.25 * math.cos(a * 2)), (math.sin(a) * 0.5, 0.75, -1), 1.0 + 0.45 * math.cos(a) + rn.uniform(-.35, .35), 0.25, 0.32))
    ice("KIce", ic, bo, (0, 0, 0), sp, 4)
    for s, sn in ((1, "L"), (-1, "R")):
        pts = [(2.25, 0.05, 7.5), (3.15, 0.15, 5.4), (2.95, 1.15, 3.55)]
        o = P(2.25 * s, 0.05, 7.5)

        def arm(p):
            x = p * P(s, 1, 1)
            d = S.smin(chain(x, pts, [1.05, 0.80, 0.68], 0.3), S.ell(x, (2.86, 1.40, 3.05), (0.78, 0.70, 0.66)), 0.2)
            for t in (-0.42, -0.14, 0.14, 0.42):
                d = S.smin(d, S.ell(x, (2.86 + t * 1.1, 1.78 - abs(t) * 0.35, 2.60), (0.19, 0.25, 0.32)), 0.07)
            return d
        ar, v, n, c = part("KArm" + sn, arm, (min(0.9 * s, 4.4 * s), -1.3, 1.9), (max(0.9 * s, 4.4 * s), 2.8, 8.9), 0.062, sk, col, bo, o)
        coat("KArmFur" + sn, v, n, c, 2200, 0.35 + 0.75 * S.ss(3.3, 5.0, v[:, 2]), 0.24 + 0.12 * S.ss(3.3, 5.0, v[:, 2]), lambda x: np.tile(P(0, 0.15, -1), (len(x), 1)), fu, ar, o, 0.3, 0, 5)
        cl = [(P((2.86 + t * 1.1) * s, 1.95 - abs(t) * 0.35, 2.45), (t * 0.30 * s, 0.55, -1), 1.75, 0.16, 0.6, 5) for t in (-0.42, -0.14, 0.14, 0.42)]
        for i in range(13):                                                                                   # ice gauntlet on the forearm
            a = 2 * PI * i / 13
            c0 = P(2.80, 0.72, 4.75)
            cl.append((c0 * P(s, 1, 1) + P(math.sin(a) * 0.62, math.cos(a) * 0.62, rn.uniform(-0.3, 0.1)), (math.sin(a) * 0.55, math.cos(a) * 0.55 - 0.3, 1), rn.uniform(0.7, 1.25), 0.23, 0.85))
        ice("KArmIce" + sn, ic, ar, o, cl, 6 + s)
        lp = [(0.95, 0.05, 3.4), (1.20, 0.45, 1.75), (1.20, 0.15, 0.65)]

        def leg(p):
            x = p * P(s, 1, 1)
            d = S.smin(chain(x, lp, [1.05, 0.80, 0.62], 0.3), S.ell(x, (1.22, 0.65, 0.36), (0.68, 0.98, 0.40)), 0.25)
            for t in (-0.42, -0.14, 0.14, 0.42):
                d = S.smin(d, S.ell(x, (1.22 + t, 1.50 - abs(t) * 0.5, 0.27), (0.19, 0.32, 0.25)), 0.07)
            return S.smax(d, -p[..., 2], 0.02)
        o = P(0.95 * s, 0.05, 3.4)
        le, v, n, c = part("KLeg" + sn, leg, (min(-0.2 * s, 2.4 * s), -1.3, -0.05), (max(-0.2 * s, 2.4 * s), 2.2, 4.6), 0.062, sk, col, bo, o)
        coat("KLegFur" + sn, v, n, c, 1700, 0.25 + 0.65 * S.ss(0.6, 2.2, v[:, 2]), 0.22 + 0.10 * S.ss(0.6, 2.2, v[:, 2]), lambda x: np.tile(P(0, -0.1, -1), (len(x), 1)), fu, le, o, 0.3, 0, 7)
        ice("KFootIce" + sn, ic, le, o, [(P((1.22 + t) * s, 1.72 - abs(t) * 0.5, 0.30), (t * 0.2 * s, 1, -0.32), 0.62, 0.115, 0.0, 5) for t in (-0.42, -0.14, 0.14, 0.42)], 9 + s)
    b = L.Builder()                                                                                           # the stolen bell of the warrior's village, on an iron chain
    ir, br, dk = m("metal", "#4a4e58", 0.45, 1.0), m("metal", "#b8803c", 0.34, 1.0), m("metal", "#5a3a1c", 0.5, 1.0)
    N = 40
    for i in range(N + 1):
        a = -2.25 + 4.5 * i / N
        p = (math.sin(a) * 1.42, -(0.55 + 1.62 * math.cos(a * 0.62) + 0.35 * math.cos(a)), 8.35 - 2.05 * math.cos(a * 0.66) ** 2)
        g = np.linspace(0, 2 * PI, 13)
        tx = P(math.cos(a), 0.3 * math.sin(a), 0.55 * math.sin(a)); tx /= np.linalg.norm(tx)
        sd = P(0, 0, 1) if i % 2 else P(0, 1, 0)
        sd = sd - tx * (sd @ tx); sd /= np.linalg.norm(sd)
        Z.tube(b, [tuple(P(*p) + tx * math.cos(q) * 0.17 + sd * math.sin(q) * 0.10) for q in g], 0.040, ir, seg=6)
    pr = [(0.0, 0.05), (0.16, 0.07), (0.27, 0.16), (0.33, 0.34), (0.38, 0.60), (0.50, 0.80), (0.56, 0.86), (0.50, 0.88), (0.40, 0.72)]
    F.sheet(b, lambda u, w: (lambda k: (math.cos(2 * PI * u) * np.interp(k, range(9), [x[0] for x in pr]), -2.72 + math.sin(2 * PI * u) * np.interp(k, range(9), [x[0] for x in pr]), 6.22 - np.interp(k, range(9), [x[1] for x in pr])))(w * 8), 40, 32, br, None, th=0.02)
    for z, r in ((5.92, 0.35), (5.52, 0.43)):
        Z.tube(b, [(math.cos(a) * r, -2.72 + math.sin(a) * r, z) for a in np.linspace(0, 2 * PI, 40)], 0.028, dk, seg=6)
    b.sphere((0, -2.72, 5.36), 0.12, dk, seg=14)
    Z.tube(b, [(math.cos(a) * 0.11, -2.72, 6.26 + math.sin(a) * 0.11) for a in np.linspace(0, 2 * PI, 20)], 0.035, br, seg=8)
    b.to_object("KBell").parent = bo
    L.export_glb(os.path.join(OUT, "bk_bear.glb"))


def bear_b():
    L.reset()
    fu, sk, no, to, ey, ic = L.mat("fur_bear", "#ffffff", 0.6), L.mat("beast_bear", "#ffffff", 0.7), L.mat("beast_nose", "#ffffff", 0.25), L.mat("tooth", "#ffffff", 0.22), L.mat("eye_king", "#7fdcff", 0.05), L.mat("beast_ice", "#ffffff", 0.08)
    HD = P(0, 2.35, 8.75)
    E = P(0.37, 0.86, 0.17)
    K, B, T_ = "#050608", "#0c1018", "#26303f"
    rn = np.random.default_rng(5)

    def col(v, n):
        c = mix(flat(K, v), lin(B), 0.8 * S.ss(-0.2, 0.7, S.noise3(v, 0.9, 3) + 0.4 * n[:, 2]))
        return mix(c, lin(T_), 0.55 * S.ss(0.35, 0.9, n[:, 2] + 0.35 * S.noise3(v, 2.2, 6)))                    # frost lying on top of the fur

    def col_h(v, n):                                                                # a bear skull of old ice: pale bone in front, fur behind
        q = S.mirror(v) - HD
        bone = mix(flat("#8fa6bd", v), lin("#31465e"), 0.75 * S.ss(0.45, 0.8, S.noise3(v, 3.2, 4)))
        bone = mix(bone, lin("#04060a"), S.ss(0.20, 0.05, np.linalg.norm((q - E) * P(1, 0.7, 1), axis=1) - 0.17))
        c = mix(col(v, n), bone, S.ss(-0.10, 0.25, q[:, 1]))
        return c
        c = mix(c, lin("#2a3242"), S.ss(0.7, 1.5, q[:, 1]) * 0.7)
        return mix(c, lin("#050609"), S.ss(0.08, 0.0, np.linalg.norm((q - P(0, 1.98, -0.14)) / P(1.3, 1, 1), axis=1) - 0.22))

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 0.15, 4.2), (1.45, 1.25, 1.9))
        d = S.smin(d, S.ell(q, (0, 0.05, 6.8), (2.25, 1.55, 1.75)), 0.6)
        d = S.smin(d, S.ell(q, (1.75, -0.1, 7.75), (1.15, 1.10, 1.05)), 0.4)
        d = S.smin(d, S.ell(q, (0.8, 0.95, 6.9), (0.95, 0.62, 0.85)), 0.3)                                    # chest
        d = S.smin(d, S.ell(q, (0, -0.55, 8.35), (1.25, 1.0, 0.95)), 0.5)                                       # hump behind the head
        return S.smin(d, S.cap(q, (0, 0.5, 7.9), (0, 1.9, 8.55), 1.15, 0.80), 0.4)

    def head(p):
        q = S.mirror(p) - HD
        d = S.ell(q, (0, -0.05, 0.0), (0.74, 1.05, 0.62))
        d = S.smin(d, S.cap(q, (0, 0.65, -0.02), (0, 1.95, -0.22), 0.40, 0.24), 0.18)                          # long polar bear muzzle
        d = S.smin(d, S.cap(q, (0.20, 0.85, -0.18), (0.12, 1.92, -0.30), 0.22, 0.16), 0.09)
        d = S.smin(d, S.ell(q, (0.52, 0.10, -0.22), (0.42, 0.62, 0.48)), 0.2)
        d = S.smin(d, S.cap(q, (0.12, 1.16, 0.25), (0.74, 0.52, 0.52), 0.15, 0.17), 0.05)                      # heavy brow
        d = S.smax(d, -S.ell(q, (0.38, 0.95, 0.15), (0.24, 0.42, 0.17)), 0.06)
        d = S.smax(d, -S.ell(q, (0.09, 2.02, 0.03), (0.07, 0.24, 0.11)), 0.04)
        d = S.smax(d, -S.ell(q, (0.52, 0.55, -0.32), (0.2, 0.5, 0.12)), 0.06)
        for k in range(4):                                                                                    # snarl folds on the nose
            d = d + 0.028 * np.exp(-((q[..., 1] - 1.05 - 0.13 * k + 0.5 * (q[..., 0] - 0.1)) / 0.035) ** 2) * S.ss(-0.1, 0.05, q[..., 2]) * (q[..., 1] > 0.85)
        d = S.smin(d, S.ell(q, (0, 2.15, -0.15), (0.19, 0.13, 0.13)), 0.05)
        d = S.smax(d, -S.ell(q, (0.09, 2.27, -0.17), (0.05, 0.08, 0.04)), 0.02)
        d = S.smax(d, np.minimum(-0.33 + 0.07 * S.ss(1.2, 1.7, q[..., 1]) - q[..., 2], (q[..., 1] - 0.42)), 0.05)
        e = S.smax(S.ell(q, (0.70, -0.30, 0.66), (0.27, 0.15, 0.30)), -S.ell(q, (0.71, -0.16, 0.67), (0.17, 0.10, 0.19)), 0.04)
        return S.smin(d, e, 0.10)
    JO = HD + P(0, 0.30, -0.35)

    def jaw(p):
        q = S.mirror(p) - HD
        d = S.cap(q, (0.46, 0.30, -0.44), (0.12, 1.82, -0.48), 0.20, 0.13)
        d = S.smin(d, S.cap(q, (0, 0.55, -0.60), (0, 1.82, -0.54), 0.25, 0.15), 0.14)
        d = S.smax(d, -S.ell(q, (0, 1.0, -0.33), (0.22, 0.70, 0.13)), 0.04)
        return S.smax(d, q[..., 2] + 0.355, 0.04)
    down = lambda x: np.c_[x[:, 0] * 0.12, np.full(len(x), -0.12), np.full(len(x), -1.0)]
    bo, v, n, c = part("KBody", body, (-3.4, -2.4, 1.8), (3.4, 3.6, 10.6), 0.085, sk, col)
    mane = S.ss(5.8, 7.6, v[:, 2])
    coat("KFur", v, n, c, 4200, 0.95 + 0.75 * mane, 0.34 + 0.12 * mane, down, fu, bo, (0, 0, 0), 0.22, 0, 2, wide=1.3)
    ho = HD + P(0, -0.6, -0.4)
    he, v, n, c = part("KHead", head, HD + P(-1.3, -1.3, -1.0), HD + P(1.3, 2.6, 1.3), 0.032, sk, col_h, bo, ho)
    q = S.mirror(v) - HD
    away = lambda x: np.c_[x[:, 0] * 0.9, np.full(len(x), -1.0), (x[:, 2] - HD[2]) * 0.6 - 0.25]
    ln = (0.07 + 0.42 * S.ss(0.55, -0.4, q[:, 1]) + 0.10 * S.ss(1.2, 0.5, q[:, 1])) * S.ss(1.86, 1.6, q[:, 1]) * S.ss(0.02, 0.13, np.linalg.norm(q - E, axis=1) - 0.195)
    ln = ln * S.ss(0.15, -0.15, q[:, 1]) * 1.5
    ln = np.where((n[:, 2] < -0.5) & (q[:, 1] > 0.4) & (q[:, 2] < -0.2), 0, ln)
    coat("KHeadFur", v, n, c, 4200, ln * 1.3, 0.08 + 0.16 * S.ss(0.6, -0.3, q[:, 1]), away, fu, he, ho, 0.25, 0.05, 3)
    jw, v, n, c = part("DragonJaw", jaw, HD + P(-0.9, -0.1, -1.0), HD + P(0.9, 2.2, -0.2), 0.03, sk, lambda v, n: mix(flat("#6f879f", v), lin("#3a1420"), S.ss(0.4, 0.8, n[:, 2])), he, JO)
    coat("KJawFur", v, n, c, 3200, np.where((n[:, 2] > 0.2) | (v[:, 1] > HD[1] + 0.5), 0, 0.30), 0.07, away, fu, jw, JO, 0.2, 0.3, 4)
    b = L.Builder()
    b.sphere((0, -(HD[1] + 1.0), HD[2] - 0.50), 0.26, m("beast", "#7a2436", 0.3), scale=(0.75, 2.4, 0.35), seg=20)
    o = b.to_object("KTongue"); o.parent = jw; o.location = (0, JO[1], -JO[2])
    teeth("KTeethU", to, he, ho, [((0.21, 1.66, -0.28) + HD, -0.46, 0.085)] + [((0.27 + 0.035 * k, 1.42 - 0.17 * k, -0.30) + HD, -0.18, 0.06) for k in range(5)] + [((0.06, 1.83, -0.28) + HD, -0.13, 0.04), ((0.14, 1.80, -0.28) + HD, -0.14, 0.04)])
    teeth("KTeethL", to, jw, JO, [((0.17, 1.62, -0.42) + HD, 0.38, 0.075)] + [((0.24 + 0.04 * k, 1.34 - 0.17 * k, -0.40) + HD, 0.15, 0.05) for k in range(4)] + [((0.06, 1.70, -0.42) + HD, 0.11, 0.035)])
    for s in (1, -1):
        S.eyeball(f"Eye{s}", (E + HD) * P(s, 1, 1), 0.165, (0.22 * s, 1.0, -0.03), ey, parent=he)
    cr = []                                                                                                   # crown of ice horns sweeping back like antlers
    for s in (1, -1):
        p, d = HD + P(0.42 * s, -0.15, 0.50), P(0.55 * s, -0.35, 1.0)
        for k in range(3):
            l_ = 1.15 - 0.10 * k
            cr.append((p, d, l_ * 1.9, 0.27 - 0.06 * k, 0.15))
            cr.append((p + d * l_ * 0.45, d + P(1.0 * s * (-1) ** k, 0.5, 0.35), 1.15 - 0.15 * k, 0.14, 0.3))
            p = p + d / np.linalg.norm(d) * l_; d = d + P(0.10 * s, -0.16 + 0.10 * k, 0.15)
    for i in range(7):
        a = (i - 3) * 0.42
        cr.append((HD + P(math.sin(a) * 0.62, 0.30 - 0.3 * abs(a), 0.56), (math.sin(a) * 0.5, -0.35, 1), 0.62 - 0.06 * abs(i - 3), 0.13, 0.9))
    ice("KCrown", ic, he, ho, cr, 3)
    sp = []                                                                                                   # ice breaking out of shoulders and back
    for s in (1, -1):
        for i in range(17):
            a, u = rn.uniform(-1.2, 1.2), rn.uniform(0, 1)
            p = P(s * (1.45 + 0.75 * u), 0.75 * math.sin(a), 7.75 + 0.35 * (1 - u) - 0.1 * abs(a))
            sp.append((p, (s * (0.35 + 0.8 * u), 0.55 * math.sin(a) - 0.15, 1.0), rn.uniform(0.7, 1.35) if i % 4 else rn.uniform(1.8, 2.5), rn.uniform(0.17, 0.30) + (0.12 if i % 4 == 0 else 0), 0.9))
    for i in range(16):
        z = 3.6 + 0.33 * i
        for x in (-0.35, 0.35):
            sp.append((P(x + rn.uniform(-0.2, 0.2), -1.30 - 0.15 * math.sin(i * 0.5), z), (x * 0.6, -1, 0.75), rn.uniform(0.6, 1.6), rn.uniform(0.15, 0.27), 0.8))
    for i in range(13):                                                                                       # broken breastplate
        a = (i - 6) * 0.20
        sp.append((P(math.sin(a) * 1.75, 0.95 + 1.05 * math.cos(a), 7.85 - 0.25 * math.cos(a * 2)), (math.sin(a) * 0.5, 0.75, -1), 1.0 + 0.45 * math.cos(a) + rn.uniform(-.35, .35), 0.25, 0.32))
    ice("KIce", ic, bo, (0, 0, 0), sp, 4)
    for s, sn in ((1, "L"), (-1, "R")):
        pts = [(2.25, 0.05, 7.5), (3.15, 0.15, 5.4), (2.95, 1.15, 3.55)]
        o = P(2.25 * s, 0.05, 7.5)

        def arm(p):
            x = p * P(s, 1, 1)
            d = S.smin(chain(x, pts, [1.05, 0.80, 0.68], 0.3), S.ell(x, (2.86, 1.40, 3.05), (0.78, 0.70, 0.66)), 0.2)
            for t in (-0.42, -0.14, 0.14, 0.42):
                d = S.smin(d, S.ell(x, (2.86 + t * 1.1, 1.78 - abs(t) * 0.35, 2.60), (0.19, 0.25, 0.32)), 0.07)
            return d
        ar, v, n, c = part("KArm" + sn, arm, (min(0.9 * s, 4.4 * s), -1.3, 1.9), (max(0.9 * s, 4.4 * s), 2.8, 8.9), 0.062, sk, col, bo, o)
        coat("KArmFur" + sn, v, n, c, 2200, 0.35 + 0.75 * S.ss(3.3, 5.0, v[:, 2]), 0.24 + 0.12 * S.ss(3.3, 5.0, v[:, 2]), lambda x: np.tile(P(0, 0.15, -1), (len(x), 1)), fu, ar, o, 0.3, 0, 5)
        cl = [(P((2.86 + t * 1.1) * s, 1.95 - abs(t) * 0.35, 2.45), (t * 0.30 * s, 0.55, -1), 1.75, 0.16, 0.6, 5) for t in (-0.42, -0.14, 0.14, 0.42)]
        for i in range(13):                                                                                   # ice gauntlet on the forearm
            a = 2 * PI * i / 13
            c0 = P(2.80, 0.72, 4.75)
            cl.append((c0 * P(s, 1, 1) + P(math.sin(a) * 0.62, math.cos(a) * 0.62, rn.uniform(-0.3, 0.1)), (math.sin(a) * 0.55, math.cos(a) * 0.55 - 0.3, 1), rn.uniform(0.7, 1.25), 0.23, 0.85))
        ice("KArmIce" + sn, ic, ar, o, cl, 6 + s)
        lp = [(0.95, 0.05, 3.4), (1.20, 0.45, 1.75), (1.20, 0.15, 0.65)]

        def leg(p):
            x = p * P(s, 1, 1)
            d = S.smin(chain(x, lp, [1.05, 0.80, 0.62], 0.3), S.ell(x, (1.22, 0.65, 0.36), (0.68, 0.98, 0.40)), 0.25)
            for t in (-0.42, -0.14, 0.14, 0.42):
                d = S.smin(d, S.ell(x, (1.22 + t, 1.50 - abs(t) * 0.5, 0.27), (0.19, 0.32, 0.25)), 0.07)
            return S.smax(d, -p[..., 2], 0.02)
        o = P(0.95 * s, 0.05, 3.4)
        le, v, n, c = part("KLeg" + sn, leg, (min(-0.2 * s, 2.4 * s), -1.3, -0.05), (max(-0.2 * s, 2.4 * s), 2.2, 4.6), 0.062, sk, col, bo, o)
        coat("KLegFur" + sn, v, n, c, 1700, 0.25 + 0.65 * S.ss(0.6, 2.2, v[:, 2]), 0.22 + 0.10 * S.ss(0.6, 2.2, v[:, 2]), lambda x: np.tile(P(0, -0.1, -1), (len(x), 1)), fu, le, o, 0.3, 0, 7)
        ice("KFootIce" + sn, ic, le, o, [(P((1.22 + t) * s, 1.72 - abs(t) * 0.5, 0.30), (t * 0.2 * s, 1, -0.32), 0.62, 0.115, 0.0, 5) for t in (-0.42, -0.14, 0.14, 0.42)], 9 + s)
    b = L.Builder()                                                                                           # the stolen bell of the warrior's village, on an iron chain
    ir, br, dk = m("metal", "#4a4e58", 0.45, 1.0), m("metal", "#b8803c", 0.34, 1.0), m("metal", "#5a3a1c", 0.5, 1.0)
    N = 40
    for i in range(N + 1):
        a = -2.25 + 4.5 * i / N
        p = (math.sin(a) * 1.42, -(0.55 + 1.62 * math.cos(a * 0.62) + 0.35 * math.cos(a)), 8.35 - 2.05 * math.cos(a * 0.66) ** 2)
        g = np.linspace(0, 2 * PI, 13)
        tx = P(math.cos(a), 0.3 * math.sin(a), 0.55 * math.sin(a)); tx /= np.linalg.norm(tx)
        sd = P(0, 0, 1) if i % 2 else P(0, 1, 0)
        sd = sd - tx * (sd @ tx); sd /= np.linalg.norm(sd)
        Z.tube(b, [tuple(P(*p) + tx * math.cos(q) * 0.17 + sd * math.sin(q) * 0.10) for q in g], 0.040, ir, seg=6)
    pr = [(0.0, 0.05), (0.16, 0.07), (0.27, 0.16), (0.33, 0.34), (0.38, 0.60), (0.50, 0.80), (0.56, 0.86), (0.50, 0.88), (0.40, 0.72)]
    F.sheet(b, lambda u, w: (lambda k: (math.cos(2 * PI * u) * np.interp(k, range(9), [x[0] for x in pr]), -2.72 + math.sin(2 * PI * u) * np.interp(k, range(9), [x[0] for x in pr]), 6.22 - np.interp(k, range(9), [x[1] for x in pr])))(w * 8), 40, 32, br, None, th=0.02)
    for z, r in ((5.92, 0.35), (5.52, 0.43)):
        Z.tube(b, [(math.cos(a) * r, -2.72 + math.sin(a) * r, z) for a in np.linspace(0, 2 * PI, 40)], 0.028, dk, seg=6)
    b.sphere((0, -2.72, 5.36), 0.12, dk, seg=14)
    Z.tube(b, [(math.cos(a) * 0.11, -2.72, 6.26 + math.sin(a) * 0.11) for a in np.linspace(0, 2 * PI, 20)], 0.035, br, seg=8)
    b.to_object("KBell").parent = bo
    L.export_glb(os.path.join(OUT, "bk_bearB.glb"))


# ---------- the warrior ----------
def warrior():
    L.reset()
    rig = L.make_rig("SnowRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e2b690", 0.55)
    red, le, dk, br = m("cloth", "#b57a1a", 0.9), m("leather", "#5a3a26", 0.6), m("leather", "#33231b", 0.6), m("metal", "#b08040", 0.35, 1.0)
    st = [m("metal", c, 0.36, 1.0) for c in ("#5c6672", "#6e7986", "#4a535f")]
    gl = m("glow", "#ff7a28", 0.4, emit=2.0)
    C.trousers(b, "#3a3f4a", "canvas", z0=0.95)
    C.boots(b, "#4a3224", trim="#33231b", top=1.02)
    F.body(b, m("canvas", "#39445a", 0.9))
    F.scales(b, st, "Torso", 0, 1.06, 0.56, 2.45, 3.72, step=0.24)
    F.skirt(b, "#2c3648", 2.08, 1.10, x=0.56, y=0.57, flare=0.14)
    for s, arm, leg in SIDES:
        for k in range(3):                                                                                  # leather strips with studs over the tunic
            for q in (-0.30, 0.0, 0.30):
                b.box((0.53 * s + q, -0.66 - 0.02 * k, 1.92 - 0.24 * k), (0.27, 0.07, 0.27), le if (k + int(q * 10)) % 2 else dk, leg, bevel=0.03)
                b.sphere((0.53 * s + q, -0.71 - 0.02 * k, 1.90 - 0.24 * k), 0.035, br, leg, seg=10)
        x = 0.5 * s
        for k in range(4):                                                                                  # crossed boot wraps
            z = 0.36 + 0.15 * k
            for q in (1, -1):
                b.box((x, -0.545, z), (1.04, 0.05, 0.055), dk, leg, bevel=0.015, rot=(0, 0.26 * q, 0))
        b.box((x, -0.50, 1.22), (0.74, 0.16, 0.46), st[0], leg, bevel=0.07)                                 # knee plate
        b.box((x, -0.59, 1.22), (0.10, 0.08, 0.50), br, leg, bevel=0.03)
        for k in range(5):                                                                                  # sleeve bands
            b.box((1.5 * s, 0, 3.10 + 0.08 * k), (1.05 - 0.01 * k, 1.05 - 0.01 * k, 0.045), dk if k % 2 else m("cloth", "#51607c", 0.9), arm, bevel=0.015)
    F.bracers(b, le, br, z0=2.32, z1=2.98)
    for s, arm, _ in SIDES:                                                                                 # steel plates on the forearm
        for k in range(3):
            b.box((1.5 * s, -0.56, 2.46 + 0.19 * k), (0.70 - 0.08 * k, 0.10, 0.17), st[k], arm, bevel=0.03, rot=(0.12, 0, 0))
        b.box((1.5 * s, -0.64, 2.64), (0.055, 0.04, 0.32), gl if s < 0 else br, arm, bevel=0.012)
    F.pauldron(b, st[2], br, layers=3, r=0.67)
    for q in (1, -1):                                                                                       # crossed harness with a wolf-tooth disc
        b.box((0, -0.70, 3.08), (0.20, 0.07, 1.95), dk, "Torso", bevel=0.02, rot=(0, 0.72 * q, 0))
        for k in range(7):
            u = (k - 3) * 0.25
            b.sphere((math.sin(0.72 * q) * u, -0.745, 3.08 + math.cos(0.72) * u), 0.032, br, "Torso", seg=10)
    b.cyl((0, -0.75, 3.08), 0.27, 0.10, br, "Torso", rot=X90, seg=8, smooth=False)
    b.cyl((0, -0.80, 3.08), 0.20, 0.06, st[2], "Torso", rot=X90, seg=24)
    for p0, p1 in (((0, 2.95), (0, 3.21)), ((0, 3.21), (0.10, 3.12)), ((0, 3.11), (0.10, 3.02)), ((0, 3.11), (-0.10, 3.02))):
        Z.tube(b, [(p0[0], -0.84, p0[1]), (p1[0], -0.84, p1[1])], 0.018, gl, "Torso", seg=6)
    F.belt(b, dk, br, z=2.20, h=0.28)
    Z.tube(b, [(0.36, -0.66, 2.10), (0.37, -0.72, 1.94), (0.36, -0.74, 1.86)], 0.02, red, "Torso", seg=6)     # small twin of the stolen bell on his belt
    b.cyl((0.36, -0.75, 1.72), 0.15, 0.25, br, "Torso", radius2=0.07, seg=20)
    b.cyl((0.36, -0.75, 1.59), 0.175, 0.05, br, "Torso", seg=20)
    b.sphere((0.36, -0.75, 1.55), 0.05, dk, "Torso", seg=10)
    for ring, (r, z, k) in enumerate(((0.80, 4.00, 1.0), (0.86, 4.13, 0.9))):                                 # torn red scarf
        Z.tube(b, [(math.sin(a) * r, -math.cos(a) * r * 0.80, z + 0.05 * math.sin(a * 2 + ring * 2) + 0.015 * math.sin(a * 17)) for a in np.linspace(0, 2 * PI, 70)], 0.155, red, "Torso", seg=12)
    rnd = np.random.default_rng(2)
    jag = rnd.uniform(0, 1, 30)
    F.sheet(b, lambda u, v: (-0.50 - 0.05 * math.sin(v * 5) + (u - 0.5) * (0.46 - 0.10 * v), -1.00 - 0.05 * math.sin(v * 7 + u * 2) + 0.03 * math.sin(u * 14), 3.96 - (1.35 + 0.28 * jag[int(u * 14)]) * v), 14, 16, red, "Torso", th=0.05)
    bp = [(0.5 * s + math.sin(a) * 0.52, math.cos(a) * 0.54, 1.03) for s in (1, -1) for a in np.linspace(0, 2 * PI, 18, endpoint=False)]
    bn = [(math.sin(a), math.cos(a), -0.4) for _ in (1, -1) for a in np.linspace(0, 2 * PI, 18, endpoint=False)]
    b.fur = [("LeftLeg", C.fur(bp[:18], bn[:18], size=0.24, seed=7), "#a09a92"), ("RightLeg", C.fur(bp[18:], bn[18:], size=0.24, seed=8), "#a09a92")]
    C.hands(b, m("leather", "#33231b", 0.6))
    b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
    H.add(rig, "anime_wolf", L.mat("hair_main", "#aebaca", 0.42), streak=None)
    C.finish(b, rig, "Outfit")
    r = np.random.default_rng(3)                                                                            # thick wolf-grey fur over the shoulders
    a, u = r.uniform(0, 2 * PI, 9000), r.uniform(0, 1, 9000) ** 0.8
    q = (np.abs(np.sin(a)) ** 3 + np.abs(np.cos(a)) ** 3) ** (-1 / 3)
    keep = ~((np.cos(a) > 0) & (np.abs(np.sin(a) * q) < 0.42) & (u > 0.55))
    a, u, q = a[keep], u[keep], q[keep]
    p = np.stack([np.sin(a) * q * (0.78 + 1.05 * u), np.cos(a) * q * (0.62 + 0.24 * u) + 0.02, 4.10 - 0.10 * u - 0.42 * u ** 3], -1)
    nn = np.stack([np.sin(a) * (0.25 + 0.6 * u), np.cos(a) * (0.35 + 0.6 * u), 0.9 - 0.5 * u], -1)
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    c = mix(mix(flat("#5a616c", p), lin("#a9b2bd"), S.ss(0.35, 0.9, u)), lin("#2c313a"), 0.6 * S.ss(0.2, 0.7, S.noise3(p, 2.4, 5)))
    V, f, K, N = tufts(p, nn, c, 5200, 0.40, 0.085, lambda x: np.c_[x[:, 0] * 0.8, x[:, 1] * 1.4, np.full(len(x), -0.55)], 0.45, 0.35, 4)
    o = S.add_mesh("Mantle", V, f, L.mat("hair_mantle", "#ffffff", 0.8), K, normals=N)
    for g in L.BONES:
        vg = o.vertex_groups.new(name=g)
        if g == "Torso":
            vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    o.parent = rig
    o.modifiers.new("Armature", "ARMATURE").object = rig
    L.export_glb(os.path.join(OUT, "bk_warrior.glb"))


def blade():
    """Greatsword, grip at the origin, pointing up: dark steel with ember runes and a wolf-head guard."""
    L.reset()
    b = L.Builder()
    sd, se, br, le, gl = m("metal", "#39414c", 0.34, 1.0), m("metal", "#aab4c0", 0.22, 1.0), m("metal", "#b08040", 0.35, 1.0), m("leather", "#33231b", 0.6), m("glow", "#ff7a28", 0.4, emit=2.4)
    ln, z0 = 4.5, 0.85

    def bl(k, y0, z1=0.0):
        def f(u, v):
            a = 2 * PI * u
            w = (0.36 - 0.06 * v + 0.03 * math.sin(v * 9)) * (1 if v < 0.86 else max(0.02, (1 - v) / 0.14)) * k
            x = math.cos(a)
            return (math.copysign(abs(x) ** 1.0, x) * w, math.sin(a) * y0 * (1 - abs(x) ** 1.2) + 0.0, z0 + ln * v)
        return f
    F.sheet(b, bl(1.0, 0.055), 32, 60, se, None, th=0.004)
    F.sheet(b, lambda u, v: bl(0.62, 0.105)(u, v * 0.93), 32, 60, sd, None, th=0.004)
    R = [[((0, 0), (0, 1)), ((0, 1), (.6, .7)), ((0, .6), (.6, .3))], [((-.4, 0), (-.4, 1)), ((.4, 0), (.4, 1)), ((-.4, 1), (.4, .5))], [((0, 0), (0, 1)), ((0, 1), (.5, .6)), ((0, 1), (-.5, .6))], [((-.4, 0), (.4, 1)), ((.4, 0), (-.4, 1))], [((0, 0), (0, 1)), ((-.5, .3), (.5, .7))]]
    for i in range(7):
        for (x0, y0), (x1, y1) in R[i % 5]:
            for y in (-0.105, 0.105):
                Z.tube(b, [(x0 * 0.17, y, 1.25 + 0.48 * i + y0 * 0.32), (x1 * 0.17, y, 1.25 + 0.48 * i + y1 * 0.32)], 0.018, gl, seg=6)
    b.cyl((0, 0, 0), 0.115, 1.35, le, seg=16)
    for k in range(9):
        b.cyl((0, 0, -0.60 + 0.15 * k), 0.135, 0.05, m("cloth", "#a81f24", 0.8), seg=16)
    b.sphere((0, 0, -0.80), 0.20, br, seg=8, smooth=False)
    b.box((0, 0, 0.78), (0.52, 0.30, 0.24), br, bevel=0.06)
    for s in (1, -1):
        Z.tube(b, [(0.2 * s, 0, 0.76), (0.55 * s, 0, 0.74), (0.86 * s, 0, 0.92), (0.98 * s, 0, 1.14)], lambda u: 0.13 * (1 - 0.8 * u), br, seg=10)
        b.cyl((0.13 * s, -0.10, 0.98), 0.075, 0.26, br, radius2=0.005, seg=6, rot=(0, 0.2 * s, 0))              # wolf ears
        b.sphere((0.085 * s, -0.17, 0.80), 0.028, gl, seg=8)
    b.box((0, -0.22, 0.70), (0.15, 0.20, 0.13), br, bevel=0.04)
    b.to_object("Blade")
    L.export_glb(os.path.join(OUT, "bk_blade.glb"))



# ---------- ice wolves and the gate giant: made of crystals only ----------
def eye(name, p, r, par, d=(0.3, 1.0, 0.0)):
    for s in (1, -1):
        S.eyeball(f"{name}{s}", P(*p) * P(s, 1, 1), r, (d[0] * s, d[1], d[2]), L.mat("eye_king", "#7fdcff", 0.05), parent=par)


def icewolf():
    L.reset()
    ic = L.mat("beast_ice", "#ffffff", 0.08)
    r = np.random.default_rng(3)
    it = []
    for i in range(46):                                                                                     # body: overlapping plates pointing back
        u = i / 45
        y, a = 1.6 - 3.1 * u, r.uniform(0, 2 * PI)
        R = 0.50 + 0.20 * math.sin(u * PI) + 0.15 * (1 - u)
        it.append((P(math.sin(a) * R * 0.55, y, 2.8 + math.cos(a) * R * 0.7), (math.sin(a) * 0.35, -1, math.cos(a) * 0.45 + 0.1), r.uniform(0.7, 1.15), r.uniform(0.24, 0.38), 0.5))
    for i in range(14):                                                                                     # ridge of spikes
        it.append((P(r.uniform(-.2, .2), 1.7 - 0.22 * i, 3.3 + 0.1 * math.sin(i)), (r.uniform(-.3, .3), -0.75, 1), r.uniform(0.6, 1.3), 0.15, 0.9))
    for i in range(10):
        a = r.uniform(-1, 1)
        it.append((P(a * 0.35, 1.5 + 0.06 * i, 3.1 + 0.07 * i), (a * 0.6, 0.55, 0.6 - 0.12 * i), 0.7, 0.28, 0.5))
    bo = ice("WBody", ic, None, (0, 0, 0), it, 1)
    HD = P(0, 2.5, 3.85)
    h = [(HD + P(x, -0.45, z), (x * -0.5, 1, -0.10), 1.35, 0.27, 0.5) for x, z in ((0.16, 0.10), (-0.16, 0.10), (0.0, 0.22), (0.2, -0.05), (-0.2, -0.05))]
    h += [(HD + P(0.27 * s, -0.25, 0.25), (0.25 * s, -0.25, 1), 0.72, 0.15, 0.9) for s in (1, -1)]
    h += [(HD + P(r.uniform(-.35, .35), -0.3, r.uniform(-.2, .3)), (r.uniform(-.6, .6), -1, 0.3), 0.7, 0.17, 0.8) for _ in range(9)]
    h += [(HD + P(x * 0.16, 0.75 - 0.12 * k, -0.06), (0, 0.1, -1), 0.22, 0.045, 1.0) for x in (1, -1) for k in range(3)]
    ho = HD + P(0, -0.35, -0.2)
    he = ice("WHead", ic, bo, ho, h, 2)
    eye("Eye", HD + P(0.27, 0.30, 0.17), 0.10, he)
    ice("DragonJaw", ic, he, HD + P(0, -0.05, -0.18), [(HD + P(x, -0.15, -0.24), (-x, 1, -0.05), 0.95, 0.13, 0.4) for x in (0.13, -0.13)] + [(HD + P(x * 0.13, 0.62 - 0.12 * k, -0.22), (0, 0.1, 1), 0.18, 0.04, 1.0) for x in (1, -1) for k in range(2)], 3)
    for s, sn in ((1, "L"), (-1, "R")):
        for nm, pts in (("F", [(0.42, 1.25, 2.7), (0.48, 1.1, 1.5), (0.48, 1.25, 0.25), (0.48, 1.65, 0.05)]), ("B", [(0.42, -1.3, 2.8), (0.52, -0.95, 1.65), (0.52, -1.7, 0.95), (0.52, -1.45, 0.05)])):
            q = [P(*p) * P(s, 1, 1) for p in pts]
            li = []
            for a, b_ in zip(q[:-1], q[1:]):
                d = b_ - a; l_ = np.linalg.norm(d)
                li += [(a + r.normal(0, 0.05, 3), d, l_ * 1.18, 0.20, 0.4), (b_ - d * 0.05, -d + P(0, -0.3, 0), l_ * 0.8, 0.15, 0.7)]
            ice(f"WLeg{nm}{sn}", ic, bo, q[0], li, 5)
    ice("WTail", ic, bo, (0, -1.6, 3.0), [(P(r.uniform(-.1, .1), -1.5 - 0.3 * k, 3.0 - 0.15 * k), (r.uniform(-.3, .3), -1, -0.3), 1.0, 0.16, 0.8) for k in range(6)], 6)
    L.export_glb(os.path.join(OUT, "bk_icewolf.glb"))


def giant():
    """Gate giant, 15 studs: blocky boulders of black ice. GBody > GHead, GArmL/R, GLegL/R."""
    L.reset()
    ic = L.mat("beast_ice", "#ffffff", 0.08)
    r = np.random.default_rng(8)

    def rock(c, sz, n, up=0.25, k=0.45):
        out = []
        for _ in range(n):
            a = r.normal(0, 1, 3); a /= np.linalg.norm(a)
            d = a + P(0, 0, up)
            out.append((P(*c) + a * P(*sz) * 0.35, d, float(np.mean(sz)) * r.uniform(0.75, 1.25), float(np.mean(sz)) * r.uniform(0.35, 0.55), k))
        return out
    bo = ice("GBody", ic, None, (0, 0, 0), rock((0, 0, 9.0), (3.4, 2.0, 2.6), 34) + rock((0, 0, 6.3), (2.4, 1.6, 1.8), 22) + [(P(s * (1.8 + 0.5 * i), -0.4, 10.6), (s * 0.5, -0.2, 1), 2.0 + 0.7 * (i % 2), 0.42, 0.9) for s in (1, -1) for i in range(4)], 1)
    he = ice("GHead", ic, bo, (0, 0.3, 11.4), rock((0, 0.5, 12.4), (1.3, 1.2, 1.3), 20, 0.5) + [(P(s * (0.4 + 0.35 * i), 0.1, 13.2), (s * 0.45, -0.2, 1), 1.7 - 0.3 * i, 0.24, 1.0) for s in (1, -1) for i in range(3)], 2)
    eye("Eye", (0.55, 1.62, 12.55), 0.27, he)
    for s, sn in ((1, "L"), (-1, "R")):
        ice("GArm" + sn, ic, bo, (3.2 * s, 0, 10.2), rock((3.5 * s, 0, 9.2), (1.3, 1.3, 1.6), 14) + rock((3.9 * s, 0.5, 7.0), (1.2, 1.2, 1.7), 14, 0) + rock((4.0 * s, 1.0, 4.8), (1.6, 1.6, 1.5), 18, -0.3), 3)
        ice("GLeg" + sn, ic, bo, (1.5 * s, 0, 5.4), rock((1.6 * s, 0, 4.2), (1.3, 1.3, 1.5), 14, 0) + rock((1.7 * s, 0, 2.2), (1.2, 1.2, 1.4), 14, 0) + rock((1.7 * s, 0.4, 0.8), (1.6, 1.9, 0.9), 14, 0), 4)
    L.export_glb(os.path.join(OUT, "bk_giant.glb"))


# ---------- the people ----------
def person(name, dress, hair, hcol, skin, streak=None, age=1.0):
    L.reset()
    rig = L.make_rig("PRig")
    b = L.Builder(L.BONES)
    sk = L.mat("skin", skin, 0.55)
    dress(b, sk, rig)
    b.head((0, 0, 4.62), 0.66, 1.24, sk, L.mat("face", "#ffffff", 0.6))
    if hair:
        H.add(rig, hair, L.mat("hair_main", hcol, 0.42), streak=L.mat("streak", streak, 0.42) if streak else None)
    C.finish(b, rig, "Outfit")
    L.export_glb(os.path.join(OUT, name + ".glb"))


def red_scarf(b):
    red = m("cloth", "#a81f24", 0.9)
    for ring, (r, z) in enumerate(((0.80, 4.00), (0.86, 4.13))):
        Z.tube(b, [(math.sin(a) * r, -math.cos(a) * r * 0.80, z + 0.05 * math.sin(a * 2 + ring * 2)) for a in np.linspace(0, 2 * PI, 70)], 0.165, red, "Torso", seg=12)
    for x, ln in ((0.52, 1.5), (0.30, 1.15)):
        F.sheet(b, lambda u, v: (x + 0.04 * math.sin(v * 5) + (u - 0.5) * 0.40, -0.98 - 0.04 * math.sin(v * 7), 3.96 - ln * v), 12, 14, red, "Torso", th=0.05)


def brother():
    def d(b, sk, rig):
        C.trousers(b, "#23262e", "canvas", z0=0.95); C.boots(b, "#2c211b", trim="#15171c", top=1.05)
        F.body(b, m("canvas", "#2b303b", 0.9)); F.skirt(b, "#1c2029", 2.05, 1.2, flare=0.1)
        F.scales(b, [m("metal", c, 0.4, 1.0) for c in ("#2f3540", "#3a414e", "#272c35")], "Torso", 0, 1.06, 0.56, 2.45, 3.6, step=0.26)
        F.bracers(b, m("leather", "#33231b", 0.6), m("metal", "#8a6a40", 0.4, 1.0)); F.belt(b, m("leather", "#33231b", 0.6), m("metal", "#8a6a40", 0.4, 1.0))
        F.cloak(b, "#14161c", "#0b0c10", torn=0.5, seed=7); red_scarf(b); C.hands(b, sk)
    person("bk_brother", d, "anime_wolf", "#1b1d24", "#e2b690")


def mother():
    def d(b, sk, rig):
        C.boots(b, "#1f1a28", trim="#3b2f4c", top=0.7); F.body(b, m("canvas", "#3a2f50", 0.9))
        F.skirt(b, "#2a2238", 2.10, 0.45, x=0.57, y=0.58, flare=0.20); F.skirt(b, "#433560", 2.12, 0.95, x=0.59, y=0.61, flare=0.20)
        F.belt(b, m("leather", "#241c30", 0.6), m("metal", "#a89ac0", 0.35, 1.0), pouches=False)
        F.cloak(b, "#1b1624", "#33284a", torn=0.25, seed=9); F.mantle(b, "#1b1624", drop=0.4); C.hands(b, sk)
        fe = [m("feather", c, 0.35) for c in ("#16131d", "#241d30", "#322742")]
        for row in range(3):                                                                                # raven feathers around the shoulders
            for i in range(26):
                a = 2 * PI * (i + row * 0.5) / 26
                if abs(a - PI) < 0 or (math.cos(a) > 0.86 and row == 0):
                    continue
                q = (abs(math.sin(a)) ** 3 + abs(math.cos(a)) ** 3) ** (-1 / 3)
                k = 0.78 + 0.28 * row
                feather(b, (math.sin(a) * q * k * 1.1, math.cos(a) * q * (0.55 + 0.10 * row), 4.10 - 0.14 * row), (math.sin(a) * 0.55, math.cos(a) * 0.55, -0.9), (math.sin(a), math.cos(a), 0.6), 0.62, 0.20, fe[(i + row) % 3])
    person("bk_mother", d, "anime_hime", "#1a1622", "#ecc4a2", streak="#8a50d0")


def oldking():
    def d(b, sk, rig):
        F.dwarf(b, sk, metal="#6a7078", bronze="#6e5638", cloth="#3c4454", beard="#cfd4dc", rig=rig)
    person("bk_old", d, "anime_ghost", "#d4d9e0", "#d8b096")


def folk():
    for k, (c, p, h, hc, s) in enumerate((("#7a3c2c", "#33302e", "anime_hero", "#6a3c20", "#e8bc98"), ("#3c5a7c", "#2c2a30", "anime_buns", "#b88a3c", "#f0c8a0"), ("#4c6244", "#3a3026", "anime_bob", "#2c1e18", "#c08c64"))):
        person(f"bk_folk{k + 1}", lambda b, sk, rig: C.toggle_coat(b, sk, main=c, pants=p), h, hc, s)


ALL = {"warrior": warrior, "blade": blade, "wolf": wolf_b, "raven": raven, "bear": bear_a, "wolf_old": wolf, "wolf_a": wolf_a, "bear_old": bear, "bear_b": bear_b, "icewolf": icewolf, "giant": giant, "brother": brother, "mother": mother, "old": oldking, "folk": folk}
if __name__ == "__main__":
    for w in sys.argv[1:] or [k for k in ALL if "_" not in k]:
        ALL[w]()
        print("bear king cast:", w)
