"""The beasts of "I Summoned the DEMON KING": Grim, the wolf, the shark, the griffin, the phoenix, the stone giant and a gargoyle.

Run: .venv/bin/python blender/build_demon_beasts.py [grim wolf shark griffin phoenix giant gargoyle]  -> assets/<name>.glb
Every moving part is its own object with its pivot at the joint (Body > Head > Jaw, ArmL > ForeL, LegL, Tail1 > Tail2 ...), so
films/demon-king/beasts.js poses them by turning the objects. Wings and the eyes of Grim are made on the page (they bend and blink).
Sculpt space: x = side, f = forward, z = up; feet at z = 0. Colour alpha = ember (glowing cracks), see shared/beast.js.
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
PI = math.pi
A = np.array
ell, cap, smin, smax, ss = S.ell, S.cap, S.smin, S.smax, S.ss


def U(k, *ds):
    d = ds[0]
    for e in ds[1:]:
        d = smin(d, e, k)
    return d


def rbox(p, c, h, r, yaw=0.0, tilt=0.0):
    """Rounded box, turned a little (rocks)."""
    q = p - A(c, float)
    if yaw:
        x, f = q[..., 0], q[..., 1]
        q = np.stack([x * math.cos(yaw) + f * math.sin(yaw), -x * math.sin(yaw) + f * math.cos(yaw), q[..., 2]], -1)
    if tilt:
        x, z = q[..., 0], q[..., 2]
        q = np.stack([x * math.cos(tilt) + z * math.sin(tilt), q[..., 1], -x * math.sin(tilt) + z * math.cos(tilt)], -1)
    d = np.abs(q) - (A(h, float) - r)
    return np.linalg.norm(np.maximum(d, 0), axis=-1) + np.minimum(d.max(-1), 0) - r


def mix(a, b, k):
    return a * (1 - k[:, None]) + b * k[:, None]


def flat(col, v):
    return np.tile(S.lin(col), (len(v), 1))


def part(name, field, lo, hi, mt, colour, res=0.022, size=None, depth=0.14, fur=0.0, rough=0.0, seed=1, plain=None, ao=((0.03, 0.8), (0.08, 0.7), (0.2, 0.5), (0.4, 0.3)), **k):
    """field -> mesh. size = scale width (number or function of v) for scales or stone plates; fur = strength of combed fur;
    plain(v) = 0..1 where the skin stays smooth (belly, lips)."""
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v, res * 0.4)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    shade = S.cavity(field, v, n, ao)
    pl = plain(v) if plain else np.zeros(len(v))
    h, e = np.zeros(len(v)), np.ones(len(v))
    rn = np.full(len(v), 0.5)
    if size is not None:
        sz = size(v) if callable(size) else np.full(len(v), float(size))
        e, rn, ctr = S.scales(v, sz, seed)
        plate = ss(0.0, 0.30, e)
        h += sz * (depth * plate + 0.5 * depth * (rn - 0.5) * plate) * (1 - pl)
        shade = shade * ((0.30 + 0.70 * plate) * (1 - pl) + pl) * (1 + 0.40 * (rn - 0.5) * (1 - pl))
    if fur:
        g = S.noise3(v * A([1.0, 0.30, 0.55]), 13, seed) * 0.6 + S.noise3(v * A([1.0, 0.35, 0.6]), 27, seed + 1) * 0.4
        h += fur * g * (1 - pl)
        shade = shade * (1 + 0.55 * g * (1 - pl))
    if rough:
        h += rough * (S.noise3(v, 5, seed) * 0.6 + S.noise3(v, 14, seed + 1) * 0.3 + S.noise3(v, 34, seed + 2) * 0.15)
    v2 = v + n * h[:, None]
    c, ember = colour(v, n)
    c = np.clip(c * shade[:, None] * (1 + 0.10 * S.noise3(v, 21, 9))[:, None], 0, 1)
    glow = ember * (1 - ss(0.0, 0.24, e)) if size is not None else ember
    ob = S.add_mesh(name, v2, f, mt, np.c_[c, 1 - np.clip(glow, 0, 1)], normals=S.mesh_normals(v2, f), **k)
    print(f"  {name}: {len(v)} vertices", flush=True)
    return ob


def mats():
    L.reset()
    return (L.mat("beast_hide", "#ffffff", 0.5), L.mat("horn_dark", "#ffffff", 0.35), L.mat("tooth", "#ffffff", 0.22))


def save(name):
    L.export_glb(os.path.join(OUT, name + ".glb"))
    print("exported", name, flush=True)


def claws(T, pts, ln, r, base="#181018", tip="#b8a8c8", down=0.6):
    for p in pts:
        p = A(p, float)
        T.horn([p, p + [0, ln * 0.6, -ln * 0.15 * down], p + [0, ln, -ln * 0.6 * down]], r, base, tip, n=16, seg=10)


# ---------------- GRIM: a round little demon with a big head; the page makes the head smaller as he grows ----------------
def grim():
    hide, horn, tooth = mats()
    dk, sd, be, wm = "#24123c", "#43206e", "#9a7cc0", "#6a2f9c"

    def tone(v, belly=None, top=0.0):
        c = mix(flat(sd, v), S.lin(dk), ss(0.0, -0.45, v[:, 1] + 0.25 * S.noise3(v, 2.2, 4)))
        if belly is not None:
            c = mix(c, S.lin(be), belly)
        return c

    def body(p):
        q = S.mirror(p)
        d = U(0.22, ell(q, (0, 0.02, 1.15), (0.80, 0.70, 0.78)), ell(q, (0, 0.0, 1.75), (0.64, 0.52, 0.55)), ell(q, (0.42, 0.0, 1.95), (0.34, 0.32, 0.26)))
        d = smin(d, cap(q, (0, 0.05, 1.9), (0, 0.10, 2.35), 0.42, 0.40), 0.12)
        d = smin(d, ell(q, (0.42, 0.0, 0.80), (0.46, 0.46, 0.42)), 0.14)
        d = smin(d, cap(q, (0, -0.45, 0.85), (0, -0.95, 0.55), 0.36, 0.26), 0.20)
        z = q[..., 2]
        return d + 0.022 * np.cos(z * 24) * ss(0.35, 0.55, q[..., 1]) * ss(0.46, 0.30, q[..., 0])                  # belly folds

    def cbody(v, n):
        b = ss(0.30, 0.52, v[:, 1]) * ss(0.50, 0.36, np.abs(v[:, 0])) * ss(2.25, 2.0, v[:, 2])
        em = ss(0.0, -0.3, v[:, 1]) * ss(-0.1, 0.35, S.noise3(v, 1.6, 8)) * 0.9
        return tone(v, b), em
    bel = lambda v: ss(0.28, 0.45, v[:, 1]) * ss(0.54, 0.42, np.abs(v[:, 0]))
    B = part("Body", body, (-1.1, -1.35, 0.2), (1.1, 0.95, 2.85), hide, cbody, size=0.115, plain=bel, origin=(0, 0, 0.9))
    EY = A([0.43, 0.70, 3.02])

    def head(p):
        q = S.mirror(p)
        d = U(0.16, ell(q, (0, 0.12, 2.95), (0.98, 0.86, 0.80)), ell(q, (0.52, 0.28, 2.66), (0.44, 0.50, 0.38)), ell(q, (0, 0.86, 2.70), (0.40, 0.32, 0.25)))
        d = smin(d, cap(q, (0.14, 1.02, 3.24), (0.80, 0.62, 3.40), 0.10, 0.14), 0.10)                             # brow
        d = smin(d, ell(q, (0.13, 1.13, 2.80), (0.10, 0.10, 0.08)), 0.05)
        d = smax(d, -ell(q, (0.13, 1.23, 2.82), (0.040, 0.07, 0.035)), 0.02)                                       # nostril
        d = smin(d, cap(q, (0.86, 0.0, 2.98), (1.36, -0.28, 3.26), 0.22, 0.03), 0.08)                             # ear
        d = smax(d, -cap(q, (0.98, 0.14, 3.00), (1.26, -0.10, 3.18), 0.10, 0.02), 0.05)
        lip = 2.56 + 0.05 * np.cos(q[..., 0] * 7) * ss(0.7, 0.3, q[..., 0]) + 0.16 * ss(0.35, 0.75, q[..., 0])       # smiling mouth line
        d = smax(d, np.minimum(lip - q[..., 2], (q[..., 1] - 0.16) * 0.9), 0.05)
        rr = np.linalg.norm(q - EY, axis=-1)
        d = smin(d, rr - 0.37, 0.05)
        d = smax(d, -cap(q, EY + [0.06, 0.20, 0.02], EY + [0.30, 0.90, 0.02], 0.285, 0.50), 0.03)                    # the opening of the eye
        return smax(d, -(rr - 0.335), 0.02)

    def chead(v, n):
        q = S.mirror(v)
        c = tone(v)
        c = mix(c, S.lin(be), 0.85 * ss(0.62, 0.90, v[:, 1]) * ss(0.44, 0.28, q[:, 0]) * ss(2.98, 2.86, v[:, 2]))
        c = mix(c, S.lin(wm), 0.8 * np.exp(-((np.linalg.norm(q - EY, axis=1) - 0.40) / 0.09) ** 2))
        c = mix(c, S.lin("#c05aa8"), ss(0.12, 0.02, np.linalg.norm(q - A([1.12, 0.06, 3.10]), axis=1) - 0.06))
        ins = ss(-0.6, -0.9, n[:, 2]) * ss(0.2, 0.3, v[:, 1])
        c = mix(c, S.lin("#5a1240"), ins)
        return c, 0.8 * ss(0.1, -0.3, v[:, 1]) * ss(0.0, 0.4, S.noise3(v, 1.7, 5))
    pf = lambda v: np.maximum(ss(0.45, 0.75, v[:, 1]), ss(0.90, 1.0, np.abs(v[:, 0])))
    H = part("Head", head, (-1.55, -0.95, 2.0), (1.55, 1.40, 3.95), hide, chead, size=0.105, plain=pf, seed=2, parent=B, origin=(0, 0.05, 2.25))

    def jaw(p):
        q = S.mirror(p)
        d = U(0.10, ell(q, (0, 0.62, 2.46), (0.46, 0.46, 0.17)), cap(q, (0.56, 0.20, 2.50), (0.26, 0.78, 2.46), 0.13, 0.12))
        d = smax(d, -ell(q, (0, 0.62, 2.60), (0.36, 0.40, 0.14)), 0.04)
        return smax(d, q[..., 2] - 2.56 - 0.16 * ss(0.35, 0.75, q[..., 0]), 0.03)

    def cjaw(v, n):
        ins = ss(0.4, 0.75, n[:, 2]) * ss(0.40, 0.30, np.abs(v[:, 0]))
        return mix(mix(flat(sd, v), S.lin(be), 0.8 * ss(0.5, 0.8, v[:, 1])), S.lin("#6a1650"), ins), np.zeros(len(v))
    J = part("Jaw", jaw, (-0.85, 0.0, 2.15), (0.85, 1.25, 2.85), hide, cjaw, res=0.018, parent=H, origin=(0, 0.15, 2.52))
    T = S.Tubes()
    for x, ln in ((0.16, 0.13), (0.30, 0.24), (0.43, 0.12)):
        T.pair([(x, 1.02 - x * 0.75, 2.56), (x, 1.03 - x * 0.75, 2.56 - ln * 0.5), (x, 0.99 - x * 0.75, 2.56 - ln)], 0.050, "#b8b0a0", "#fff8ec", n=14, seg=10)
    T.build("TeethUp", tooth, parent=H, origin=(0, 0.05, 2.25))
    T = S.Tubes()
    for x, ln in ((0.10, 0.10), (0.23, 0.16)):
        T.pair([(x, 0.98 - x * 0.55, 2.46), (x, 1.0 - x * 0.55, 2.46 + ln * 0.5), (x, 0.97 - x * 0.55, 2.46 + ln)], 0.042, "#b8b0a0", "#fff8ec", n=14, seg=10)
    T.build("TeethLow", tooth, parent=J, origin=(0, 0.15, 2.52))
    # horns: right one whole, left one broken; HornNew is the lost piece (the blade of the king's sword)
    hp = A([(0.50, 0.05, 3.52), (0.86, -0.02, 3.98), (1.12, -0.10, 4.42), (1.02, -0.02, 4.92), (0.70, 0.14, 5.26)])
    hc, ht, o = "#17101e", "#d8c8f0", (0, 0.05, 2.25)
    T = S.Tubes(); T.horn(hp * [-1, 1, 1], 0.27, hc, ht, rings=13, ring_h=0.24, n=130, seg=26, power=0.75); T.build("HornR", horn, parent=H, origin=o)
    T = S.Tubes(); T.horn(hp, 0.27, hc, ht, rings=13, ring_h=0.24, n=130, seg=26, power=0.75); T.build("HornNew", horn, parent=H, origin=tuple(hp[0]))

    def stump(p):                                                                                                 # broken off: jagged, with a glowing crack
        d = cap(p, hp[0], hp[1] + [0.05, 0, 0.06], 0.275, 0.235)
        cut = (p[..., 2] - 3.86) + (p[..., 0] - 0.76) * 0.5 + 0.10 * np.sin(p[..., 0] * 22 + 1) + 0.09 * np.sin(p[..., 1] * 19)
        return smax(d + 0.022 * np.sin((p[..., 2] + p[..., 0]) * 24), cut, 0.015)

    def cst(v, n):
        t = ss(0.35, 0.75, n[:, 2]) * ss(3.72, 3.80, v[:, 2])
        return mix(flat("#201628", v), S.lin("#8a6ab0"), t), t * 0.55 * ss(0.0, 0.4, S.noise3(v, 9, 2))
    part("HornStump", stump, (0.1, -0.45, 3.2), (1.3, 0.5, 4.3), hide, cst, res=0.014, parent=H, origin=o)
    T = S.Tubes()                                                                                                 # spikes down the back
    for f, z, s in ((-0.45, 3.62, 0.30), (-0.72, 3.22, 0.30), (-0.62, 2.72, 0.20)):
        T.horn([(0, f + 0.08, z - 0.06), (0, f - s * 0.45, z + s * 0.7), (0, f - s * 1.2, z + s * 1.0)], s * 0.36, hc, "#a070d8", n=20, seg=12, flat=0.5)
    T.build("HeadSpikes", horn, parent=H, origin=o)
    T = S.Tubes()
    for f, z, s in ((-0.40, 2.15, 0.26), (-0.55, 1.75, 0.34), (-0.70, 1.32, 0.34), (-0.86, 0.94, 0.28)):
        T.horn([(0, f + 0.10, z - 0.05), (0, f - s * 0.6, z + s * 0.5), (0, f - s * 1.4, z + s * 0.75)], s * 0.36, hc, "#a070d8", n=20, seg=12, flat=0.5)
    T.build("BackSpikes", horn, parent=B, origin=(0, 0, 0.9))
    # limbs
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])

        def arm(p):
            q = p * M
            return U(0.10, cap(q, (0.62, 0.02, 1.96), (1.02, 0.04, 1.50), 0.26, 0.22), ell(q, (0.66, 0.0, 1.98), (0.32, 0.32, 0.30)))

        def fore(p):
            q = p * M
            d = U(0.09, cap(q, (1.02, 0.04, 1.50), (1.10, 0.36, 1.12), 0.225, 0.25), ell(q, (1.10, 0.46, 1.04), (0.29, 0.27, 0.22)))
            for i in range(3):
                d = smin(d, cap(q, (0.95 + 0.15 * i, 0.58, 1.02), (0.93 + 0.17 * i, 0.76, 0.93), 0.095, 0.08), 0.04)
            return smin(d, cap(q, (0.86, 0.44, 1.02), (0.78, 0.60, 0.98), 0.09, 0.075), 0.05)

        def leg(p):
            q = p * M
            d = U(0.12, ell(q, (0.45, 0.02, 0.72), (0.42, 0.44, 0.46)), cap(q, (0.48, 0.0, 0.6), (0.50, 0.06, 0.24), 0.32, 0.27), ell(q, (0.50, 0.24, 0.16), (0.32, 0.44, 0.17)))
            for i in range(3):
                d = smin(d, ell(q, (0.29 + 0.21 * i, 0.60, 0.13), (0.12, 0.17, 0.12)), 0.04)
            return smax(d, -q[..., 2], 0.03)
        cl = lambda v, n: (tone(v), 0.7 * ss(0.1, 0.5, S.noise3(v, 2.4, 3)) * ss(0.2, -0.2, v[:, 1]))
        a = part("Arm" + nm, arm, (min(0.2 * s, 1.4 * s), -0.45, 1.1), (max(0.2 * s, 1.4 * s), 0.55, 2.5), hide, cl, size=0.10, parent=B, origin=(0.62 * s, 0.02, 1.96))
        fo = part("Fore" + nm, fore, (min(0.5 * s, 1.6 * s), -0.35, 0.65), (max(0.5 * s, 1.6 * s), 1.0, 1.9), hide, cl, size=0.09, plain=lambda v: ss(0.40, 0.55, v[:, 1]), parent=a, origin=(1.02 * s, 0.04, 1.50))
        T = S.Tubes(); claws(T, [((0.93 + 0.17 * i) * s, 0.80, 0.92) for i in range(3)] + [(0.77 * s, 0.63, 0.97)], 0.24, 0.07); T.build("Claws" + nm, horn, parent=fo, origin=(1.02 * s, 0.04, 1.50))
        g = part("Leg" + nm, leg, (min(-0.05 * s, 1.0 * s), -0.6, -0.05), (max(-0.05 * s, 1.0 * s), 0.95, 1.3), hide, cl, size=0.11, plain=lambda v: ss(0.22, 0.1, v[:, 2]), parent=B, origin=(0.42 * s, 0, 0.75))
        T = S.Tubes(); claws(T, [((0.29 + 0.21 * i) * s, 0.72, 0.13) for i in range(3)], 0.20, 0.07, down=0.2); T.build("Toes" + nm, horn, parent=g, origin=(0.42 * s, 0, 0.75))
    par, prev = B, A([0, -0.85, 0.62])
    for i, (nx, r0, r1) in enumerate((((0, -1.40, 0.38), 0.28, 0.20), ((0, -1.95, 0.42), 0.20, 0.13), ((0, -2.40, 0.72), 0.13, 0.06))):
        a, b_ = prev, A(nx, float)
        fl = (lambda a, b_, r0, r1: lambda p: cap(p, a, b_, r0, r1))(a, b_, r0, r1)
        if i == 2:
            fl = lambda p: smin(cap(p, (0, -1.95, 0.42), (0, -2.40, 0.72), 0.13, 0.06), np.maximum(np.abs(p[..., 0]) * 0.75 + np.abs(p[..., 2] - 0.90 - 0.0) * 0.55 + np.abs(p[..., 1] + 2.52) * 0.35 - 0.20, np.abs((p[..., 1] + 2.52) * 0.8 + (p[..., 2] - 0.90) * 0.6) - 0.06), 0.05)   # spade tip
        lo, hi = np.minimum(a, b_) - 0.5, np.maximum(a, b_) + 0.5
        par = part(f"Tail{i + 1}", fl, tuple(lo - [0.1, 0.1, 0]), tuple(hi + [0.1, 0, 0.2]), hide, lambda v, n: (tone(v), 0.6 * ss(0.0, 0.5, S.noise3(v, 3, 3))), size=0.09, res=0.02, parent=par, origin=tuple(a))
        prev = b_
    save("grim")


# ---------------- quadrupeds ----------------
def quad(name, C_, body, head, jaw, legf, legb, tail, piv, col, eyes, extra, fur=0.030, size=None, res=0.03, eyecol="#ffc828"):
    hide, horn, tooth = mats()
    eye = L.mat("eye_slit", eyecol, 0.05)
    B = part("Body", body[0], body[1], body[2], hide, col, res=res, fur=fur, size=size, origin=piv["body"])
    H = part("Head", head[0], head[1], head[2], hide, col, res=res * 0.72, fur=fur * 0.6, size=None if size is None else size * 0.7, plain=head[3], parent=B, origin=piv["head"], seed=2)
    J = part("Jaw", jaw[0], jaw[1], jaw[2], hide, col, res=res * 0.6, fur=fur * 0.3, parent=H, origin=piv["jaw"], seed=3)
    for nm, fld, pv, x0 in (("LegFL", legf, "legf", 1), ("LegFR", legf, "legf", -1), ("LegBL", legb, "legb", 1), ("LegBR", legb, "legb", -1)):
        M = A([x0, 1, 1])
        lo, hi = A(fld[1]) * M, A(fld[2]) * M
        part(nm, (lambda M, g: lambda p: g(p * M))(M, fld[0]), tuple(np.minimum(lo, hi)), tuple(np.maximum(lo, hi)), hide, col, res=res, fur=fur, parent=B, origin=tuple(A(piv[pv]) * M), seed=4)
    part("Tail1", tail[0], tail[1], tail[2], hide, col, res=res, fur=fur * 1.6, parent=B, origin=piv["tail"], seed=5)
    for s in (1, -1):
        S.eyeball("Eye" + ("L" if s > 0 else "R"), A(eyes[0]) * [s, 1, 1], eyes[1], A(eyes[2]) * [s, 1, 1], eye, parent=H)
    extra(B, H, J, hide, horn, tooth)
    save(name)


def wolf():
    g1, g2, g3 = "#2e333c", "#6c7480", "#b4bac4"

    def col(v, n):
        z, f = v[:, 2], v[:, 1]
        c = mix(flat(g2, v), S.lin(g1), ss(2.5, 3.2, z + 0.35 * S.noise3(v, 2, 3)))
        c = mix(c, S.lin(g3), ss(1.9, 1.5, z) * ss(-0.1, -0.5, n[:, 2]))
        c = mix(c, S.lin(g3), 0.7 * ss(2.7, 3.2, f) * ss(3.65, 3.3, z))
        c = mix(c, S.lin("#14161a"), ss(3.62, 3.72, f) * ss(3.35, 3.5, z))
        return c, np.zeros(len(v))

    def body(p):
        q = S.mirror(p)
        return U(0.30, ell(q, (0, 0.75, 2.25), (0.72, 0.95, 0.86)), ell(q, (0, -0.75, 2.20), (0.56, 1.0, 0.62)), ell(q, (0.34, 0.95, 2.5), (0.36, 0.5, 0.55)), ell(q, (0.30, -1.35, 2.15), (0.36, 0.52, 0.55)), cap(q, (0, 1.05, 2.6), (0, 1.75, 3.25), 0.66, 0.52))
    EY = A([0.30, 2.62, 3.66])

    def head(p):
        q = S.mirror(p)
        d = U(0.14, ell(q, (0, 2.10, 3.50), (0.58, 0.62, 0.52)), cap(q, (0, 2.5, 3.40), (0, 3.42, 3.26), 0.34, 0.22), ell(q, (0.36, 2.15, 3.28), (0.32, 0.45, 0.32)))
        d = smin(d, cap(q, (0.16, 2.90, 3.72), (0.44, 2.45, 3.92), 0.07, 0.11), 0.07)
        d = smin(d, ell(q, (0, 3.60, 3.42), (0.15, 0.13, 0.12)), 0.04)
        d = smin(d, smax(cap(q, (0.38, 1.95, 3.85), (0.52, 1.82, 4.62), 0.25, 0.04), -cap(q, (0.40, 2.12, 3.95), (0.52, 1.95, 4.45), 0.14, 0.03), 0.04), 0.08)
        d = smax(d, np.minimum(3.20 + 0.03 * np.sin(q[..., 1] * 9) - q[..., 2], (q[..., 1] - 2.35) * 0.9), 0.04)
        rr = np.linalg.norm(q - EY, axis=-1)
        return smax(d, -np.maximum(rr - 0.135, -(q[..., 1] - 2.55)), 0.015)

    def jaw(p):
        q = S.mirror(p)
        d = U(0.10, cap(q, (0.28, 2.2, 3.12), (0.10, 3.35, 3.04), 0.14, 0.12), cap(q, (0, 2.5, 3.0), (0, 3.36, 3.02), 0.20, 0.13))
        return smax(d, q[..., 2] - 3.14, 0.04)

    def lf(q):
        d = U(0.12, cap(q, (0.46, 0.95, 2.3), (0.50, 0.85, 1.25), 0.34, 0.20), cap(q, (0.50, 0.85, 1.25), (0.50, 0.98, 0.25), 0.19, 0.16), ell(q, (0.50, 1.15, 0.16), (0.24, 0.34, 0.17)))
        return smax(d, -q[..., 2], 0.02)

    def lb(q):
        d = U(0.12, ell(q, (0.40, -1.30, 1.95), (0.34, 0.52, 0.62)), cap(q, (0.44, -1.15, 1.5), (0.47, -1.75, 0.95), 0.26, 0.15), cap(q, (0.47, -1.75, 0.95), (0.47, -1.45, 0.22), 0.14, 0.14), ell(q, (0.47, -1.28, 0.16), (0.22, 0.34, 0.16)))
        return smax(d, -q[..., 2], 0.02)
    tl = lambda p: U(0.2, cap(p, (0, -1.6, 2.4), (0, -2.4, 2.35), 0.20, 0.32), cap(p, (0, -2.4, 2.35), (0, -3.1, 2.75), 0.32, 0.05))

    def extra(B, H, J, hide, horn, tooth):
        iron = L.mat("metal_iron", "#c4ccd8", 0.25, 1.0)
        for nm, z0, dr, par, pv in (("IronUp", 3.20, -1, H, (0, 1.75, 3.25)), ("IronLow", 3.10, 1, J, (0, 2.2, 3.12))):
            T = S.Tubes()
            for i, f in enumerate(np.linspace(2.62, 3.50, 8)):
                x = 0.30 - 0.15 * ss(2.6, 3.5, f) if f < 3.4 else 0.10
                ln = 0.34 if i == 6 else 0.17 + 0.05 * (i % 2)
                T.pair([(x, f, z0), (x + 0.01, f + 0.02, z0 + dr * ln * 0.5), (x, f - 0.02, z0 + dr * ln)], 0.062, "#ffffff", "#ffffff", n=12, seg=8)
            T.build(nm, iron, parent=par, origin=pv)
        T = S.Tubes()                                                                                           # shaggy mane
        rn = np.random.default_rng(4)
        for i in range(210):
            a, t = rn.uniform(-2.4, 2.4), rn.uniform(0, 1)
            c = A([0, 0.75, 2.45]) * (1 - t) + A([0, 1.65, 3.15]) * t
            r = 0.80 * (1 - t) + 0.52 * t
            d = A([math.sin(a), -0.35 * math.cos(a), math.cos(a) * 0.9])
            b = c + d * r * A([0.82, 0.8, 0.85])
            ln = rn.uniform(0.35, 0.6)
            T.horn([b - d * 0.12, b + d * ln * 0.3 + [0, -ln * 0.5, -0.02], b + d * ln * 0.35 + [0, -ln * 1.1, -0.12]], 0.10, "#23262c", "#8a919c", n=9, seg=6, flat=0.6)
        T.build("Mane", hide, parent=B, origin=(0, 0, 2.2))
        T = S.Tubes()
        for x, f in ((0.5, 1.40), (0.47, -1.02)):
            for i in range(3):
                T.pair([(x + 0.13 * (i - 1), f, 0.14), (x + 0.13 * (i - 1), f + 0.13, 0.12), (x + 0.13 * (i - 1), f + 0.22, 0.03)], 0.045, "#15161a", "#5a606a", n=8, seg=7)
        # claws stay on the body bone line: they are tiny and hidden by the paws while walking
    quad("wolf", None, (body, (-1.1, -2.1, 1.2), (1.1, 2.4, 3.9)), (head, (-0.95, 1.3, 2.8), (0.95, 3.85, 4.8), None), (jaw, (-0.5, 1.9, 2.7), (0.5, 3.6, 3.35)),
         (lf, (0.0, 0.4, -0.05), (0.95, 1.65, 2.8)), (lb, (0.0, -2.05, -0.05), (0.95, -0.65, 2.7)), (tl, (-0.5, -3.3, 1.8), (0.5, -1.3, 3.0)),
         dict(body=(0, 0, 2.2), head=(0, 1.75, 3.25), jaw=(0, 2.2, 3.12), legf=(0.46, 0.95, 2.3), legb=(0.42, -1.3, 2.1), tail=(0, -1.6, 2.4)), col, (tuple(EY), 0.14, (0.55, 0.8, 0.0)), extra, fur=0.05, eyecol="#ffe070")


def griffin():
    p1, p2, p3 = "#3a1a6a", "#7a3cc8", "#c8a0f0"

    def col(v, n):
        z, f = v[:, 2], v[:, 1]
        c = mix(flat(p2, v), S.lin(p1), ss(0.2, -0.8, f + 0.4 * S.noise3(v, 1.6, 3)))
        c = mix(c, S.lin(p3), 0.8 * ss(0.4, 0.9, f) * ss(-0.1, 0.7, n[:, 1]) * ss(4.4, 3.4, z))
        c = mix(c, S.lin("#e8b838"), ss(2.42, 2.52, f) * ss(3.6, 3.7, z))                                          # beak
        c = mix(c, S.lin("#d89a28"), ss(1.05, 0.9, z) * ss(0.2, 0.5, f))                                             # talons
        return c, np.zeros(len(v))

    def body(p):
        q = S.mirror(p)
        return U(0.3, ell(q, (0, 0.65, 2.35), (0.82, 0.95, 0.95)), ell(q, (0, -0.85, 2.15), (0.62, 1.1, 0.70)), ell(q, (0.32, -1.45, 2.1), (0.40, 0.58, 0.62)), cap(q, (0, 0.95, 2.8), (0, 1.55, 3.75), 0.72, 0.52))
    EY = A([0.36, 2.10, 4.32])

    def head(p):
        q = S.mirror(p)
        d = U(0.12, ell(q, (0, 1.75, 4.22), (0.60, 0.70, 0.55)), cap(q, (0.12, 2.15, 4.56), (0.48, 1.85, 4.66), 0.10, 0.12))
        b = U(0.05, cap(q, (0, 2.25, 4.18), (0, 2.85, 4.06), 0.30, 0.17), cap(q, (0, 2.85, 4.06), (0, 3.06, 3.70), 0.17, 0.035))
        d = smin(d, b, 0.06)
        d = smin(d, cap(q, (0.34, 1.45, 4.60), (0.62, 1.10, 5.20), 0.17, 0.03), 0.06)
        d = smax(d, np.minimum(3.98 - q[..., 2], (q[..., 1] - 2.05) * 0.9) - 9 * (q[..., 1] > 2.92), 0.03)
        rr = np.linalg.norm(q - EY, axis=-1)
        return smax(d, -np.maximum(rr - 0.15, -(q[..., 1] - 2.0)), 0.015)

    def jaw(p):
        q = S.mirror(p)
        return smax(U(0.06, cap(q, (0.18, 1.95, 3.90), (0, 2.72, 3.86), 0.16, 0.09), cap(q, (0, 2.0, 3.84), (0, 2.7, 3.86), 0.2, 0.09)), q[..., 2] - 3.93, 0.03)

    def lf(q):
        d = U(0.10, cap(q, (0.50, 0.75, 2.2), (0.54, 0.65, 1.1), 0.36, 0.17), cap(q, (0.54, 0.65, 1.1), (0.54, 0.82, 0.22), 0.13, 0.12))
        for i in range(3):
            d = smin(d, U(0.03, cap(q, (0.54, 0.85, 0.20), (0.54 + 0.20 * (i - 1), 1.18, 0.16), 0.10, 0.085), cap(q, (0.54 + 0.20 * (i - 1), 1.18, 0.16), (0.54 + 0.24 * (i - 1), 1.42, 0.02), 0.08, 0.02)), 0.04)
        return smax(d, -q[..., 2], 0.01)

    def lb(q):
        d = U(0.12, ell(q, (0.44, -1.40, 1.9), (0.40, 0.60, 0.68)), cap(q, (0.48, -1.25, 1.45), (0.50, -1.90, 0.95), 0.29, 0.17), cap(q, (0.50, -1.90, 0.95), (0.50, -1.60, 0.22), 0.16, 0.16), ell(q, (0.50, -1.40, 0.17), (0.26, 0.40, 0.17)))
        return smax(d, -q[..., 2], 0.02)
    tl = lambda p: U(0.12, cap(p, (0, -1.8, 2.3), (0, -2.7, 1.9), 0.13, 0.10), cap(p, (0, -2.7, 1.9), (0, -3.4, 2.3), 0.10, 0.08), ell(p, (0, -3.62, 2.48), (0.22, 0.42, 0.26)))

    def extra(B, H, J, hide, horn, tooth):
        rn = np.random.default_rng(6)
        T = S.Tubes()                                                                                           # neck and chest feathers
        for i in range(300):
            a, t = rn.uniform(-PI, PI), (i % 60) / 60
            c = A([0, 0.75, 2.25]) * (1 - t) + A([0, 1.62, 3.95]) * t
            r = 0.92 * (1 - t) + 0.50 * t
            ax = A([0, 0.46, 0.89])
            u = A([0, 0.89, -0.46])
            d = A([1.0, 0, 0]) * math.sin(a) + u * math.cos(a)
            b = c + d * r * 0.92
            ln = 0.62 - 0.22 * t
            k = 0.5 + 0.5 * math.cos(a)
            T.horn([b, b - ax * ln * 0.5 + d * 0.14, b - ax * ln + d * 0.05], 0.15, ("#3c1a72", "#5a28a0", "#6a34b0")[i % 3], ("#8a50dc", "#d8b8ff")[int(k > 0.7)], n=10, seg=8, flat=0.35, power=0.5)
        T.build("NeckFeathers", hide, parent=B, origin=(0, 0, 2.2))
        T = S.Tubes()
        for i in range(16):                                                                                      # crest
            a = (i / 15 - 0.5) * 2.2
            b = A([0.30 * math.sin(a), 1.30, 4.62 + 0.10 * math.cos(a)])
            T.horn([b, b + [0.15 * math.sin(a), -0.35, 0.28], b + [0.35 * math.sin(a), -0.85, 0.30 + 0.12 * math.cos(3 * a)]], 0.11, "#5a28a0", "#f0d060", n=12, seg=8, flat=0.35, power=0.5)
        T.build("Crest", hide, parent=H, origin=(0, 1.45, 3.75))
    quad("griffin", None, (body, (-1.1, -2.3, 1.2), (1.1, 2.4, 4.4)), (head, (-0.95, 0.9, 3.5), (0.95, 3.2, 5.4), lambda v: ss(2.3, 2.45, v[:, 1])), (jaw, (-0.45, 1.7, 3.55), (0.45, 2.95, 4.05)),
         (lf, (0.0, 0.2, -0.05), (1.05, 1.55, 2.8)), (lb, (0.0, -2.2, -0.05), (1.0, -0.65, 2.7)), (tl, (-0.4, -4.2, 1.6), (0.4, -1.5, 2.9)),
         dict(body=(0, 0, 2.2), head=(0, 1.45, 3.75), jaw=(0, 1.95, 3.92), legf=(0.50, 0.75, 2.2), legb=(0.46, -1.4, 2.1), tail=(0, -1.8, 2.3)), col, (tuple(EY), 0.155, (0.62, 0.75, 0.0)), extra, fur=0.03, eyecol="#ffe060")


# ---------------- the flying shark ----------------
def shark():
    hide, horn, tooth = mats()
    eye = L.mat("eye_slit", "#60f0ff", 0.05)
    EY = A([0.60, 2.05, 0.30])

    def col(v, n):
        z = v[:, 2]
        c = mix(flat("#2468c0", v), S.lin("#0c2c6a"), ss(0.3, 0.9, z + 0.3 * S.noise3(v, 1.5, 2)))
        c = mix(c, S.lin("#c0dcec"), ss(-0.12, -0.32, z + 0.08 * S.noise3(v, 3, 2) - 0.03 * v[:, 1]))
        st = ss(0.45, 0.62, S.noise3(v * A([1, 2.2, 0.8]), 2.0, 11)) * ss(0.0, 0.3, z)
        c = mix(c, S.lin("#48c8f0"), 0.7 * st)
        c = mix(c, S.lin("#5a1626"), ss(-0.6, -0.9, n[:, 2]) * ss(1.3, 1.5, v[:, 1]) * ss(-0.35, -0.2, z))
        g = (np.abs(((v[:, 1] - 0.55) * 5.2) % 1 - 0.5) < 0.13) * (v[:, 1] > 0.55) * (v[:, 1] < 1.5) * (np.abs(z + 0.05) < 0.36)
        return c * (1 - 0.7 * g)[:, None], 0.35 * st

    def fin(q, a, b, c, th):                                                                                    # triangle fin with thickness
        a, b, c = A(a, float), A(b, float), A(c, float)
        n = np.cross(b - a, c - a); n /= np.linalg.norm(n)
        d = np.abs((q - a) @ n) - th
        for p0, p1 in ((a, b), (b, c), (c, a)):
            m = np.cross(p1 - p0, n); m /= np.linalg.norm(m)
            d = smax(d, (q - p0) @ m, 0.03)
        return d

    def body(p):
        q = S.mirror(p)
        d = U(0.35, ell(q, (0, 0.9, 0), (0.82, 1.9, 0.80)), cap(q, (0, 0, 0), (0, -2.6, 0.12), 0.68, 0.17), ell(q, (0, 2.3, 0.06), (0.62, 0.95, 0.42)))
        d = smin(d, fin(q, (0, 0.9, 0.6), (0, -0.55, 0.6), (0, -0.75, 1.75), 0.05), 0.08)
        d = smin(d, fin(q, (0.55, 1.1, -0.2), (0.55, 0.0, -0.2), (2.0, -0.55, -0.65), 0.05), 0.08)
        d = smin(d, fin(q, (0, -2.3, 0.1), (0, -2.75, 0.05), (0, -3.55, 1.45), 0.05), 0.06)
        d = smin(d, fin(q, (0, -2.3, 0.12), (0, -2.75, 0.15), (0, -3.10, -0.90), 0.05), 0.06)
        d = smin(d, fin(q, (0.3, -1.1, -0.2), (0.25, -1.6, -0.15), (0.85, -1.9, -0.45), 0.04), 0.05)
        d = smax(d, np.minimum(-0.20 + 0.10 * ss(1.4, 2.6, q[..., 1]) - q[..., 2], (q[..., 1] - 1.35) * 0.9), 0.05)
        rr = np.linalg.norm(q - EY, axis=-1)
        return smax(d, -(rr - 0.15), 0.015)

    def jaw(p):
        q = S.mirror(p)
        d = U(0.12, cap(q, (0.52, 1.35, -0.30), (0.20, 2.55, -0.30), 0.17, 0.14), cap(q, (0, 1.4, -0.42), (0, 2.5, -0.34), 0.30, 0.16))
        return smax(smax(d, -ell(q, (0, 1.95, -0.16), (0.36, 0.6, 0.14)), 0.04), q[..., 2] + 0.20, 0.04)
    B = part("Body", body, (-2.2, -3.8, -1.2), (2.2, 3.4, 2.0), hide, col, res=0.034, rough=0.010)
    J = part("Jaw", jaw, (-0.8, 1.0, -0.85), (0.8, 2.9, -0.05), hide, col, res=0.022, parent=B, origin=(0, 1.30, -0.22))
    for nm, z0, dr, par, o in (("TeethUp", -0.14, -1, B, (0, 0, 0)), ("TeethLow", -0.24, 1, J, (0, 1.30, -0.22))):
        T = S.Tubes()
        for r in range(2):
            for i in range(12):
                a = i / 11
                f = 1.62 + (1.18 if dr < 0 else 0.98) * math.sin(a * PI / 2) - 0.12 * r
                x = 0.52 * math.cos(a * PI / 2) + 0.02 - 0.05 * r
                ln = 0.24 - 0.05 * r + 0.04 * (i % 2)
                T.pair([(x, f, z0), (x, f, z0 + dr * ln * 0.5), (x, f - 0.03, z0 + dr * ln)], 0.065, "#c8d0d8", "#ffffff", n=10, seg=7, flat=0.45, power=0.8)
        T.build(nm, tooth, parent=par, origin=o)
    for s in (1, -1):
        S.eyeball("Eye" + ("L" if s > 0 else "R"), EY * [s, 1, 1], 0.15, (0.85 * s, 0.5, 0.05), eye, parent=B)
    save("shark")


# ---------------- the phoenix (feathers of wings and tail are made on the page) ----------------
def phoenix():
    hide, horn, tooth = mats()
    eye = L.mat("eye_slit", "#ffffff", 0.05)

    def col(v, n):
        z, f = v[:, 2], v[:, 1]
        c = mix(flat("#f09418", v), S.lin("#ffd048"), ss(-0.1, 0.7, n[:, 1]))
        c = mix(c, S.lin("#d8480c"), ss(0.0, -0.9, f + 0.3 * S.noise3(v, 2, 3)))
        c = mix(c, S.lin("#5a2408"), ss(1.72, 1.80, f) * ss(1.6, 1.7, z))
        return c, 0.45 * ss(0.1, 0.6, S.noise3(v, 2.2, 7))
    body = lambda p: U(0.2, ell(S.mirror(p), (0, 0.1, 0), (0.55, 0.95, 0.58)), cap(p, (0, 0.6, 0.2), (0, 1.15, 1.35), 0.42, 0.22), cap(p, (0, -0.4, 0), (0, -1.35, -0.10), 0.42, 0.12))

    def head(p):
        q = S.mirror(p)
        d = U(0.06, ell(q, (0, 1.32, 1.66), (0.32, 0.38, 0.30)), cap(q, (0, 1.60, 1.66), (0, 2.02, 1.60), 0.14, 0.07), cap(q, (0, 2.02, 1.60), (0, 2.14, 1.42), 0.07, 0.015))
        return smax(d, -(np.linalg.norm(q - A([0.24, 1.50, 1.74]), axis=-1) - 0.075), 0.01)
    B = part("Body", body, (-0.8, -1.7, -0.8), (0.8, 1.6, 1.8), hide, col, size=0.15, depth=0.22)
    H = part("Head", head, (-0.5, 0.8, 1.2), (0.5, 2.3, 2.1), hide, col, res=0.014, size=0.07, plain=lambda v: ss(1.6, 1.68, v[:, 1]), parent=B, origin=(0, 1.1, 1.4))
    T = S.Tubes()
    for i in range(7):
        a = (i / 6 - 0.5) * 1.3
        b = A([0.16 * math.sin(a), 1.12, 1.90])
        T.horn([b, b + [0.25 * math.sin(a), -0.22, 0.45], b + [0.55 * math.sin(a), -0.70, 0.75 - 0.2 * abs(a)]], 0.075, "#e85a10", "#ffe890", n=16, seg=8, flat=0.4, power=0.5)
    T.build("Crest", hide, parent=H, origin=(0, 1.1, 1.4))
    for s in (1, -1):
        S.eyeball("Eye" + ("L" if s > 0 else "R"), (0.245 * s, 1.50, 1.74), 0.075, (0.9 * s, 0.4, 0.05), eye, parent=H)
    save("phoenix")


# ---------------- the stone giant: a detailed face, plates of rock, gold light in the cracks ----------------
def giant():
    hide, horn, tooth = mats()
    eye = L.mat("eye_slit", "#ffc030", 0.05)

    def col(v, n):
        c = mix(flat("#6a6670", v), S.lin("#45424e"), ss(-0.2, 0.5, S.noise3(v, 0.9, 3)))
        c = mix(c, S.lin("#8c8680"), 0.6 * ss(0.3, 0.9, n[:, 2]))
        c = mix(c, S.lin("#4c6a34"), 0.9 * ss(0.55, 0.85, n[:, 2] + 0.35 * S.noise3(v, 2.2, 6)))                      # moss on top
        em = ss(0.05, 0.45, S.noise3(v, 0.8, 12))
        return c, em
    kw = dict(res=0.045, size=lambda v: 0.55 + 0.2 * S.noise3(v, 0.7, 5), depth=0.17, rough=0.05, ao=((0.08, 0.8), (0.2, 0.7), (0.5, 0.5)))

    def torso(p):
        q = S.mirror(p)
        d = U(0.18, rbox(q, (0.62, 0, 5.6), (1.05, 0.95, 1.05), 0.35, 0.10, 0.12), rbox(q, (0.0, 0.05, 4.0), (1.15, 0.80, 0.75), 0.30), rbox(q, (0, 0, 3.0), (1.25, 0.85, 0.50), 0.25))
        d = smin(d, rbox(q, (0.55, 0.62, 5.75), (0.70, 0.45, 0.62), 0.22, 0.12, 0.08), 0.12)
        d = smin(d, rbox(q, (1.25, -0.1, 6.45), (0.80, 0.75, 0.45), 0.25, 0.0, 0.35), 0.15)
        return smin(d, cap(q, (0.4, -0.7, 6.2), (0.3, -0.9, 4.2), 0.55, 0.45), 0.25)
    B = part("Body", torso, (-2.5, -1.8, 2.2), (2.5, 1.6, 7.3), hide, col, origin=(0, 0, 3.0), **kw)
    EY = A([0.36, 1.26, 7.72])

    def head(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = U(0.14, rbox(q, (0, 0.45, 7.75), (0.82, 0.80, 0.88), 0.34), rbox(q, (0.56, 0.62, 7.35), (0.34, 0.55, 0.42), 0.16))
        d = smin(d, rbox(q, (0.42, 1.22, 8.05), (0.46, 0.26, 0.17), 0.10, 0.18, 0.20), 0.05)                          # heavy brow
        d = smin(d, U(0.06, cap(q, (0, 1.30, 8.0), (0, 1.62, 7.48), 0.13, 0.20), ell(q, (0.17, 1.46, 7.44), (0.13, 0.15, 0.11))), 0.06)   # nose
        d = smin(d, rbox(q, (0.56, 1.02, 7.48), (0.24, 0.28, 0.16), 0.10, 0.25, -0.25), 0.07)                         # cheekbone
        d = smin(d, rbox(q, (0, 1.25, 7.16), (0.42, 0.20, 0.10), 0.07), 0.05)                                          # upper lip
        d = smin(d, rbox(q, (0.92, 0.35, 7.70), (0.14, 0.26, 0.34), 0.09, 0.2, -0.1), 0.05)                            # ear
        d = smax(d, -ell(q, (0.38, 1.38, 7.72), (0.26, 0.24, 0.13)), 0.05)                                            # eye socket
        d = smax(d, np.minimum(7.08 - z, (f - 0.35) * 0.9), 0.05)
        for k in range(3):                                                                                       # wrinkles on the forehead
            d = d + 0.03 * np.exp(-((z - 8.24 - 0.12 * k - 0.03 * np.sin(s * 9)) / 0.025) ** 2) * ss(0.7, 0.9, f)
        rr = np.linalg.norm(q - EY, axis=-1)
        return smin(d, rr - 0.17, 0.03) if False else smax(d, -(rr - 0.155), 0.01)

    def jaw(p):
        q = S.mirror(p)
        d = U(0.10, rbox(q, (0, 0.98, 6.80), (0.52, 0.42, 0.24), 0.14), rbox(q, (0.55, 0.55, 6.92), (0.22, 0.50, 0.26), 0.12), rbox(q, (0, 1.36, 6.66), (0.26, 0.18, 0.20), 0.10))
        for x in (0.0, 0.2, 0.4):                                                                                # stone beard
            d = smin(d, cap(q, (x, 1.22 - x * 0.4, 6.62), (x * 1.1, 1.30 - x * 0.4, 6.05 + x * 0.6), 0.15, 0.05), 0.06)
        return smax(d, -ell(q, (0, 0.95, 7.05), (0.36, 0.36, 0.12)), 0.04)
    hk = dict(res=0.024, size=lambda v: 0.30 + 0.1 * S.noise3(v, 1.2, 5), depth=0.10, rough=0.03, plain=lambda v: 0.65 * ss(0.9, 1.15, v[:, 1]))
    H = part("Head", head, (-1.25, -0.6, 6.7), (1.25, 2.0, 8.9), hide, col, parent=B, origin=(0, 0.1, 6.9), seed=2, **hk)
    J = part("Jaw", jaw, (-1.0, -0.1, 5.8), (1.0, 1.75, 7.3), hide, col, parent=H, origin=(0, 0.4, 7.02), seed=3, **hk)
    T = S.Tubes()
    for x in (0.10, 0.28, 0.44):
        T.pair([(x, 1.22 - x * 0.4, 7.10), (x, 1.24 - x * 0.4, 7.00), (x, 1.22 - x * 0.4, 6.92)], 0.085, "#a8a498", "#d8d4c8", n=8, seg=5, power=0.35)
    T.build("TeethUp", tooth, parent=H, origin=(0, 0.1, 6.9))
    for s in (1, -1):
        S.eyeball("Eye" + ("L" if s > 0 else "R"), EY * [s, 1, 1], 0.16, (0.12 * s, 1.0, -0.12), eye, parent=H)
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])
        arm = lambda p: U(0.12, rbox(p * M, (2.25, 0, 6.0), (0.66, 0.70, 0.75), 0.25, 0.1, -0.2), rbox(p * M, (2.45, 0, 4.85), (0.48, 0.50, 0.65), 0.2, 0.2, 0.0))
        fore = lambda p: U(0.12, rbox(p * M, (2.55, 0.1, 3.6), (0.66, 0.68, 0.85), 0.24, -0.15, 0.05), rbox(p * M, (2.55, 0.25, 2.45), (0.62, 0.62, 0.40), 0.2), *[rbox(p * M, (2.18 + 0.27 * i, 0.55, 1.95), (0.15, 0.22, 0.42), 0.09) for i in range(4)], rbox(p * M, (1.90, 0.45, 2.35), (0.16, 0.24, 0.36), 0.09, 0, -0.3))
        leg = lambda p: U(0.12, rbox(p * M, (0.78, 0, 2.35), (0.62, 0.68, 0.70), 0.24), rbox(p * M, (0.85, 0, 1.15), (0.70, 0.74, 0.75), 0.24, 0.12), rbox(p * M, (0.88, 0.30, 0.28), (0.74, 1.02, 0.30), 0.18))
        bd = lambda a, b: (tuple(np.minimum(A(a) * M, A(b) * M)), tuple(np.maximum(A(a) * M, A(b) * M)))
        a = part("Arm" + nm, arm, *bd((1.3, -1.0, 4.0), (3.2, 1.0, 7.1)), hide, col, parent=B, origin=(2.1 * s, 0, 6.2), seed=4, **kw)
        part("Fore" + nm, fore, *bd((1.5, -0.9, 1.3), (3.4, 1.2, 4.7)), hide, col, parent=a, origin=(2.5 * s, 0, 4.4), seed=5, **kw)
        part("Leg" + nm, leg, *bd((0.0, -1.1, -0.1), (1.8, 1.5, 3.2)), hide, col, parent=B, origin=(0.78 * s, 0, 2.9), seed=6, **kw)
    save("giant")


# ---------------- the little gargoyle on the arena wall (it holds the hidden crown in its lap) ----------------
def gargoyle():
    hide, horn, tooth = mats()

    def f_(p):
        q = S.mirror(p)
        d = U(0.10, ell(q, (0, 0, 0.62), (0.40, 0.36, 0.55)), ell(q, (0, 0.12, 1.42), (0.34, 0.33, 0.30)), cap(q, (0.30, 0.0, 0.25), (0.42, 0.62, 0.42), 0.20, 0.16), cap(q, (0.42, 0.62, 0.42), (0.40, 0.66, 0.08), 0.15, 0.13))
        d = smin(d, ell(q, (0.40, 0.80, 0.08), (0.15, 0.22, 0.09)), 0.05)
        d = smin(d, U(0.05, cap(q, (0.36, 0.02, 0.98), (0.58, 0.20, 0.66), 0.12, 0.10), cap(q, (0.58, 0.20, 0.66), (0.44, 0.62, 0.58), 0.10, 0.10)), 0.05)
        d = smin(d, smax(cap(q, (0.26, 0.05, 1.55), (0.66, -0.12, 1.95), 0.15, 0.02), -cap(q, (0.36, 0.14, 1.62), (0.6, -0.02, 1.86), 0.07, 0.01), 0.03), 0.04)
        d = smin(d, cap(q, (0.10, 0.42, 1.55), (0.27, 0.34, 1.62), 0.05, 0.06), 0.04)
        d = smin(d, ell(q, (0, 0.44, 1.34), (0.15, 0.13, 0.11)), 0.05)
        d = smax(d, -ell(q, (0.14, 0.44, 1.47), (0.07, 0.10, 0.05)), 0.02)
        d = smax(d, -ell(q, (0, 0.58, 1.27), (0.16, 0.10, 0.025)), 0.015)
        w = np.maximum(ell(q, (0.55, -0.30, 1.05), (0.42, 0.10, 0.85)), -(np.linalg.norm(q[..., ::2] - A([0.95, 0.35]), axis=-1) - 0.42))
        d = smin(d, w, 0.05)
        return smin(d, rbox(p, (0, 0.18, -0.12), (0.72, 0.85, 0.16), 0.05), 0.03)
    part("Gargoyle", f_, (-1.15, -0.85, -0.35), (1.15, 1.2, 2.15), hide, lambda v, n: (mix(flat("#7a7680", v), S.lin("#5a6a48"), 0.6 * ss(0.5, 0.9, n[:, 2] + 0.4 * S.noise3(v, 4, 2))), np.zeros(len(v))), res=0.018, rough=0.018)
    save("gargoyle")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["grim", "wolf", "shark", "griffin", "phoenix", "giant", "gargoyle"]:
        globals()[w]()
