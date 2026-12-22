"""Neon-battle characters: black plates with glowing edges, torn capes, lava skin, broken-plate armour, one giant wing.
Studied from a viral picture the user sent (2026-12-22); the building tricks are reused, the characters are our own designs.

The tricks (each one is a function here):
  framed()       every plate is dark and plain; a thin bright bar runs along its edges, so the outline draws the shape in the dark
  slats()        forearm made of overlapping boards that get smaller towards the hand, each with its own bright lower edge
  gem_block()    one oversized shoulder block, turned on its corner, with a pyramid face (asymmetry: the other arm gets slats)
  torn_cape()    cape in panels with a big zigzag hem; the hem and the seams are bright bands that follow the tear
  streamers()    split scarf tails that fly sideways and show the wind
  shatter()      armour as separate thick plates floating over a glowing core, so the light leaks out of the gaps
  horn()         horns, claws and wing bones: stepped dark segments and a glowing tip
  claw_arm()     one arm is a monster's: bigger, lava skin, four clawed fingers
  wing()         one giant wing: segmented arm, spike on the elbow, four fingers, scalloped lava membrane with a bright edge
Materials (dressed by shared/neon.js): toon_* flat two-tone, lava_* black with moving cracks, cape_* brushed cloth with wind,
  edge_* strong flat colour, glow_* really bright (horn tips, gems), capeglow_* edge that moves with the cape, aura_* energy around a blade.
Models: .venv/bin/python blender/neon.py -> assets/neon_hero.glb, neon_villain.glb, neon_wing.glb, neon_blade.glb
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402
import clothes as C  # noqa: E402
import hair as H  # noqa: E402
from clothes import SIDES, m  # noqa: E402
from samurai import tube  # noqa: E402

PI = math.pi
A = np.array


# ---------- building blocks ----------
def sheet(b, fn, nu, nv, mt, bone="Torso"):
    """Cloth without thickness (solidify explodes on the sharp teeth of a torn hem); the page draws both sides."""
    t = bmesh.new()
    g = [[t.verts.new(fn(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            t.faces.new((g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1]))
    b._merge(t, mt, bone, smooth=True)


def turn(p, rot):
    v = Vector(p)
    v.rotate(Euler(rot or (0, 0, 0)))
    return A(v)


def framed(b, c, size, mt, trim, bone, rot=None, faces=("-y",), w=0.055, out=0.018, bevel=0.03):
    """Plate with a bright bar along the edges of the given faces ('-y' is the front; 'all' = every edge)."""
    b.box(c, size, mt, bone, bevel=bevel, seg=1, rot=rot)
    h = A(size) / 2
    bars = set()
    for f in (("-x", "+x", "-y", "+y", "-z", "+z") if faces == "all" else faces):
        ax, sg = "xyz".index(f[1]), 1 if f[0] == "+" else -1
        o = [i for i in range(3) if i != ax]
        for i, j in (o, o[::-1]):
            for q in (1, -1):
                k = [0, 0, 0]
                k[ax], k[j] = sg, q
                bars.add((i, tuple(k)))
    for i, k in bars:
        p = A(k, float) * (h + out - w / 2)
        s = [w, w, w]
        s[i] = size[i] + 2 * out
        b.box(tuple(A(c) + turn(p, rot)), tuple(s), trim, bone, bevel=0.008, seg=1, rot=rot)


def pyramid(b, c, size, h, mt, bone, rot=None):
    """Low four-sided pyramid on the +x side of a plate."""
    t = bmesh.new()
    y, z = size[0] / 2, size[1] / 2
    v = [t.verts.new(p) for p in ((0, -y, -z), (0, y, -z), (0, y, z), (0, -y, z), (h, 0, 0))]
    for q in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)):
        t.faces.new([v[i] for i in q])
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    b._place(t, c, rot)
    b._merge(t, mt, bone, smooth=False)


def gem_block(b, s, mt, mt2, trim, bone, size=1.34, tilt=0.30):
    """Oversized shoulder block, tipped on its corner, pyramid faces to the outside, front and back."""
    c = A([1.72 * s, 0.0, 3.72])
    r = (0, tilt * s, 0)
    framed(b, tuple(c), (size * 0.98, size * 1.10, size), mt, trim, bone, rot=r, faces="all", w=0.085)
    for yaw, d, sz in ((0 if s > 0 else PI, size * 0.49, (size * 0.92, size * 0.80)), (PI / 2, size * 0.55, (size * 0.80, size * 0.80)), (-PI / 2, size * 0.55, (size * 0.80, size * 0.80))):
        e = Euler((0, 0, yaw)).to_matrix().to_4x4()
        q = (Euler(r).to_matrix().to_4x4() @ e).to_euler()
        pyramid(b, tuple(c + A(q.to_matrix() @ Vector((d, 0, 0)))), sz, 0.17, mt2, bone, rot=tuple(q))


def slats(b, s, mt, trim, bone, n=6, z0=2.42, z1=4.05, spikes=None):
    """Overlapping boards down the arm, big at the shoulder and small at the hand."""
    x = 1.5 * s
    for i in range(n):
        u = i / (n - 1)
        z, k = z1 - (z1 - z0) * u, 1.46 - 0.32 * u
        r = (0, -0.16 * s, 0)
        b.box((x + 0.06 * s * (1 - u), 0, z), (k, k, 0.36), mt, bone, bevel=0.03, seg=1, rot=r)
        d = turn((0, 0, -0.17), r)
        for ax in (0, 1):
            for q in (1, -1):
                p = turn((q * k / 2, 0, 0) if ax else (0, q * k / 2, 0), r)
                b.box(tuple(A([x + 0.06 * s * (1 - u), 0, z]) + d + p), (0.045, k + 0.05, 0.045) if ax else (k + 0.05, 0.045, 0.045), trim, bone, bevel=0.01, seg=1, rot=r)
    if spikes:
        for y, ln in ((-0.36, 0.45), (0.05, 0.75), (0.42, 0.5)):
            b.cyl((x + (0.72 + ln * 0.42) * s, y, z1 - 0.42 + ln * 0.19), 0.17, ln, mt, bone, radius2=0.004, seg=4, rot=(0, 1.15 * s, 0))
            b.cyl((x + 0.72 * s + 0.75 * ln * s, y, z1 - 0.42 + 0.34 * ln), 0.062, ln * 0.40, trim, bone, radius2=0.003, seg=4, rot=(0, 1.15 * s, 0))


def torn_cape(b, mt, trim, top=0.92, bottom=2.05, z0=4.02, z1=0.75, seed=4, panels=3, sway=0.55, band=0.13):
    """Cape in panels with a zigzag hem. trim = bright band along the hem, the side edges and the seams."""
    rnd = random.Random(seed)
    nu = 24 * panels
    knots = 5 * panels
    tooth = [(rnd.uniform(0.0, 0.25) if i % 2 else rnd.uniform(0.55, 1.0)) for i in range(knots + 1)]
    for i in range(0, knots + 1, 5):
        tooth[i] = -0.15                                                                                            # the seams end in the longest points

    def hem(u):
        k = u * knots
        i = min(knots - 1, int(k))
        return z1 + 0.62 * (tooth[i] + (tooth[i + 1] - tooth[i]) * (k - i))

    def at(u, v, off=0.0):
        a, e = u * 2 - 1, v ** 0.9
        w = top + (bottom - top) * e
        z = z0 - (z0 - hem(u)) * v
        d = (z0 - z) / (z0 - z1)
        y = 0.60 + 0.12 * min(1, v * 6) + 0.95 * d ** 1.5 + 0.10 * e * math.sin(a * 8 + 1) - 0.18 * abs(a) ** 3 * (1 - v)
        return (a * w + sway * d ** 1.7, y + off, z)
    sheet(b, lambda u, v: at(u, v), nu, 24, mt)
    for q in (0.022, -0.022):                                                                                       # both sides, so it reads from the front too
        ln = lambda u: (z0 - hem(u))  # noqa: E731
        sheet(b, lambda u, v: at(u, 1.004 - (band / ln(u)) * (1 - v), q), nu, 2, trim)
        for i in range(panels + 1):
            u0 = i / panels
            hw = 0.022 if 0 < i < panels else 0.026
            c = min(1 - hw, max(hw, u0))
            sheet(b, lambda u, v: at(c + (2 * u - 1) * hw * (1.25 - 0.45 * v), v, q), 2, 24, trim)


def streamers(b, mt, side=1, n=2, ln=3.4, seed=2):
    """Scarf: a ring round the neck and split tails flying sideways."""
    def ring(u, v):
        a = 2 * PI * u
        return (math.sin(a) * (0.80 + 0.10 * math.sin(v * PI)), -math.cos(a) * (0.66 + 0.10 * math.sin(v * PI)), 3.92 + 0.30 * v + 0.04 * math.sin(a * 3))
    sheet(b, ring, 40, 6, mt)
    for k in range(n):
        def tail(u, v, k=k):
            w = 0.20 * (1 - 0.35 * v)
            notch = 0.62 * abs(2 * u - 1) + 0.38                                                                    # swallow-tail end
            d = v * (0.80 + 0.20 * notch) if v > 0.75 else v
            x = side * (0.45 + ln * d * (1 - 0.14 * k))
            return (x, 0.74 + 0.30 * k + 0.34 * math.sin(d * 4.6 + k * 1.3) * d + 0.025 * math.sin(u * 9 + d * 3), 4.02 - 0.10 * k + (2 * u - 1) * w * (0.55 + 0.45 * min(1, d * 3)) + 0.26 * math.sin(d * 5.2 + k * 1.9) * d - 0.12 * k * d)
        sheet(b, tail, 14, 34, mt)


def horn(b, P, r, n, mt, tip, bone, seg=8, tip_part=0.22, step=0.22):
    """Stepped dark segments along the curve P and a glowing pointed end."""
    P = A(P, float)
    k = np.linspace(0, 1, len(P))

    def at(t):
        return np.stack([np.interp(t, k, P[:, i]) for i in range(3)], -1)
    e = np.linspace(0, 1 - tip_part, n + 1)
    for i in range(n):
        r0, r1 = r * (1 - 0.62 * e[i]), r * (1 - 0.62 * e[i + 1])
        tube(b, at(np.linspace(e[i], min(1, e[i + 1] + 0.015), 6)), lambda s, r0=r0, r1=r1: (r0 + (r1 - r0) * s) * (1 + step * s), mt, bone, seg=seg)
    r1 = r * (1 - 0.62 * (1 - tip_part))
    tube(b, at(np.linspace(1 - tip_part, 1, 8)), lambda s: max(0.004, r1 * 1.05 * (1 - s)), tip, bone, seg=seg)


def shatter(b, mt, bone, c, yaw, w, h, n, rnd, th=0.24, gap=0.06, bevel=0.045):
    """Broken armour: a w x h plate facing -Y (turned by yaw) cracked into n pieces with gaps, each piece a bit crooked."""
    best = None
    for _ in range(12):                                                                                             # the seeds that lie furthest apart give nicer pieces
        P = [A([rnd.uniform(-w / 2, w / 2), rnd.uniform(-h / 2, h / 2)]) for _ in range(n)]
        d = min([np.linalg.norm(p - q) for i, p in enumerate(P) for q in P[:i]] or [1])
        if best is None or d > best[0]:
            best = (d, P)
    P = best[1]

    def cut(poly, nrm, k):                                                                                          # keep the side where p . nrm <= k
        out = []
        for i, p in enumerate(poly):
            q = poly[(i + 1) % len(poly)]
            dp, dq = p @ nrm - k, q @ nrm - k
            if dp <= 0:
                out.append(p)
            if (dp < 0 < dq) or (dq < 0 < dp):
                out.append(p + (q - p) * dp / (dp - dq))
        return out
    for i, p in enumerate(P):
        def cell(inset, p=p, i=i):
            poly = [A(q, float) for q in ((-w / 2 + inset, -h / 2 + inset), (w / 2 - inset, -h / 2 + inset), (w / 2 - inset, h / 2 - inset), (-w / 2 + inset, h / 2 - inset))]
            for j, q in enumerate(P):
                if j != i and poly:
                    nrm = (q - p) / np.linalg.norm(q - p)
                    poly = cut(poly, nrm, (p + q) / 2 @ nrm - gap / 2 - inset)
            return poly
        lo = cell(0.0)
        if len(lo) < 3:
            continue
        mid = sum(lo) / len(lo)
        t = bmesh.new()
        o = rnd.uniform(-0.05, 0.06)
        k = 1 - 2 * bevel / max(0.2, min(np.ptp([q[0] for q in lo]), np.ptp([q[1] for q in lo])))
        R = [[t.verts.new((*(mid + (q - mid) * f)[:1], y, (mid + (q - mid) * f)[1])) for q in lo] for y, f in ((th / 2, 1), (-th / 2 + bevel, 1), (-th / 2, k))]
        for r0, r1 in zip(R, R[1:]):
            for q in range(len(lo)):
                t.faces.new((r0[q], r0[(q + 1) % len(lo)], r1[(q + 1) % len(lo)], r1[q]))
        t.faces.new(R[2])
        bmesh.ops.recalc_face_normals(t, faces=t.faces)
        if R[2][0].link_faces and t.faces[:][-1].normal.y > 0:
            bmesh.ops.reverse_faces(t, faces=t.faces)
        bmesh.ops.translate(t, vec=(-mid[0], 0, -mid[1]), verts=t.verts)
        bmesh.ops.rotate(t, verts=t.verts, cent=(0, 0, 0), matrix=Euler((rnd.uniform(-0.09, 0.09), 0, rnd.uniform(-0.09, 0.09))).to_matrix())
        bmesh.ops.translate(t, vec=(mid[0], -o, mid[1]), verts=t.verts)
        b._place(t, c, (0, 0, yaw))
        b._merge(t, mt, bone, smooth=False)


def claw_arm(b, s, lava, dark, tip, bone):
    x = 1.62 * s
    b.box((x, 0, 3.10), (1.26, 1.24, 1.75), lava, bone, bevel=0.16, seg=2)
    b.box((x, 0, 2.30), (1.46, 1.42, 0.62), lava, bone, bevel=0.18, seg=2)
    for k in range(3):                                                                                              # back blades
        b.cyl((x + 0.72 * s, 0.05, 3.75 - 0.5 * k), 0.24, 0.85 - 0.14 * k, dark, bone, radius2=0.01, seg=4, rot=(0, 1.05 * s, 0))
        b.cyl((x + (0.72 + 0.30) * s, 0.05, 3.75 - 0.5 * k + 0.18), 0.09, 0.42 - 0.07 * k, tip, bone, radius2=0.004, seg=4, rot=(0, 1.05 * s, 0))
    for i in range(4):
        y = -0.52 + 0.35 * i
        horn(b, [(x + 0.18 * s, y, 2.10), (x + 0.34 * s, y * 1.15, 1.72), (x + 0.26 * s, y * 1.25, 1.30), (x - 0.04 * s, y * 1.25, 0.98)], 0.185, 3, dark, tip, bone, tip_part=0.36)
    horn(b, [(x - 0.45 * s, -0.42, 2.20), (x - 0.72 * s, -0.62, 1.85), (x - 0.62 * s, -0.70, 1.42)], 0.18, 2, dark, tip, bone, tip_part=0.40)


def wing(b, lava, dark, tip, edge, s=1):
    """Pivot = the shoulder blade at (0, 0, 0). Lies in the x-z plane, spread to +x."""
    def Q(x, y, z):
        return A([x * s, y, z])
    E = Q(2.35, 0.25, 3.05)
    horn(b, [Q(0, 0, 0), Q(0.8, 0.18, 1.15), E], 0.30, 5, dark, dark, None, tip_part=0.02, step=0.30)
    tube(b, [Q(0.12, -0.24, -0.12), Q(0.95, -0.10, 1.0), E - Q(0.08, 0.16, 0.28)], 0.055, edge, None, seg=6)             # light under the arm bone
    b.sphere(tuple(E), 0.30, dark, None, seg=8, smooth=False)
    horn(b, [E + Q(0, 0, 0.1), E + Q(-0.02, 0, 0.7), E + Q(0.05, 0, 1.45)], 0.21, 1, dark, tip, None, tip_part=0.62)     # elbow spike
    F = [Q(2.9, 0.35, 1.75), Q(4.05, 0.45, -0.75), Q(2.75, 0.40, -3.25), Q(0.65, 0.25, -4.45), Q(-1.65, -0.05, -3.4)]       # finger ends, from the elbow

    def ray(i, t):                                                                                                  # fingers bow outwards
        d = F[i]
        n = A([-d[2], 0, d[0]]) / np.linalg.norm(d)
        return d * t + n * s * 0.34 * math.sin(PI * t) * (1 if i < 3 else 0.5)
    for i in range(4):
        horn(b, [E + ray(i, t) for t in np.linspace(0, 1.05, 14)], 0.13, 4, dark, tip, None, tip_part=0.14, step=0.18)
    for i in range(4):
        def web(u, v, i=i):
            p = ray(i, u) * (1 - v) + ray(i + 1, u) * v
            jag = 0.035 * math.sin(v * 40) * (u > 0.93)
            return tuple(E + p * (1 - 0.26 * math.sin(PI * v) * u ** 2 + jag) + A([0, 0.30 * math.sin(PI * v) * u, 0]))
        sheet(b, web, 26, 30, lava, None)
        tube(b, [web(1.0, v) for v in np.linspace(0.02, 0.98, 26)], 0.030, edge, None, seg=5)
        for v in (0.3, 0.62):                                                                                       # folds in the skin
            tube(b, [A(web(u, v)) - A([0, 0.02, 0]) for u in np.linspace(0.05, 0.96, 14)], lambda q: 0.028 * (1 - 0.7 * q), dark, None, seg=5)


def riftblade(b, steel, edge, grip, gold, aura, ln=3.7):
    """Hand at the origin, blade along +z. Broken-glass outline: straight cuts, no curves."""
    prof = [(0.0, 0.20), (0.05, 0.34), (0.10, 0.24), (0.30, 0.30), (0.34, 0.20), (0.62, 0.27), (0.66, 0.17), (0.86, 0.20), (1.0, 0.0)]
    t = bmesh.new()
    rows = []
    for u, w in prof:
        z = 0.55 + ln * u
        th = 0.075 * (1 - 0.6 * u)
        rows.append([t.verts.new(p) for p in ((w + 0.005, 0, z), (0, th, z), (-(w * 0.75 + 0.005), 0, z), (0, -th, z))])
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(4):
            t.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
    t.faces.new(rows[0][::-1])
    bmesh.ops.recalc_face_normals(t, faces=t.faces)
    b._merge(t, steel, None, smooth=False)
    for k in (1, -0.75):
        for (u0, w0), (u1, w1) in zip(prof, prof[1:]):
            tube(b, [(w0 * k, 0, 0.55 + ln * u0), (w1 * k, 0, 0.55 + ln * u1)], 0.024, edge, None, seg=5)
    b.cyl((0, 0, 0.0), 0.095, 0.95, grip, None, seg=8, smooth=False)
    b.box((0, 0, 0.52), (1.00, 0.20, 0.13), gold, None, bevel=0.03, seg=1)
    for s in (1, -1):
        b.cyl((0.55 * s, 0, 0.66), 0.10, 0.50, gold, None, radius2=0.005, seg=4, rot=(0, 0.75 * s, 0))
    b.cyl((0, 0, -0.55), 0.15, 0.22, gold, None, radius2=0.03, seg=4, rot=(PI, 0, 0))
    t = bmesh.new()                                                                                                  # energy shell (shader)
    n, seg = 40, 20
    g = [[t.verts.new(((0.30 * math.sin(PI * min(1, 0.12 + 0.95 * i / n)) ** 0.5 + 0.02) * math.cos(2 * PI * j / seg), (0.20 * math.sin(PI * min(1, 0.12 + 0.95 * i / n)) ** 0.5 + 0.02) * math.sin(2 * PI * j / seg), 0.45 + (ln + 0.55) * i / n)) for j in range(seg)] for i in range(n + 1)]
    for i in range(n):
        for j in range(seg):
            t.faces.new((g[i][j], g[i][(j + 1) % seg], g[i + 1][(j + 1) % seg], g[i + 1][j]))
    b._merge(t, aura, None, smooth=True)


# ---------- our characters ----------
def hero(b, skin, base="#15161f", plate="#4a4d60", trim="#ff8a08", cloth="#141627", scarf="#f08a10"):
    """Rift knight: black plates with gold light on the edges, gem-block shoulder left, slats right, torn cape, flying scarf."""
    bk, pl, tr = m("toon", base, 0.5), m("toon", plate, 0.42), m("edge", trim, 0.4)
    cp, ct, sc = m("cape", cloth, 0.9), m("capeglow", trim, 0.4), m("scarf", scarf, 0.7)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), bk, "Torso", bevel=0.06, seg=1)
    for s in (1, -1):                                                                                               # breastplate: two leaning halves and ribs
        framed(b, (0.49 * s, -0.55, 3.42), (0.88, 0.16, 0.86), pl, tr, "Torso", rot=(0.05, 0.12 * s, 0.10 * s), w=0.045)
        for k in range(3):
            framed(b, (0.44 * s, -0.53, 2.78 - 0.21 * k), (0.74 - 0.06 * k, 0.12, 0.17), pl, tr, "Torso", rot=(0, 0.28 * s, 0), w=0.028)
    b.cyl((0, -0.66, 3.32), 0.17, 0.10, m("glow", "#4a7cff", 0.3, emit=1.0), "Torso", seg=4, rot=(PI / 2, 0, 0), smooth=False)
    framed(b, (0, 0, 2.10), (2.14, 1.16, 0.26), bk, tr, "Torso", faces=("-y", "+y", "-x", "+x"), w=0.04)
    framed(b, (0, -0.64, 2.10), (0.50, 0.12, 0.40), pl, tr, "Torso", w=0.05)
    for s, arm, leg in SIDES:
        x = 0.5 * s
        b.box((1.5 * s, 0, 3.05), (0.98, 0.98, 1.9), bk, arm, bevel=0.05, seg=1)
        b.box((1.5 * s, 0, 2.10), (0.86, 0.86, 0.32), skin, arm, bevel=0.07, seg=1)
        b.box((x, 0, 1.0), (0.96, 0.96, 1.98), bk, leg, bevel=0.05, seg=1)
        framed(b, (x + 0.05 * s, 0.0, 1.62), (1.02, 1.12, 0.62), pl, tr, leg, rot=(0, -0.10 * s, 0), faces=("-y", "+y"), w=0.045)
        framed(b, (x, -0.10, 0.62), (1.05, 1.02, 0.92), pl, tr, leg, faces=("-y", "+y"), w=0.05)
        pyramid(b, (x, -0.55, 1.16), (0.52, 0.52), 0.26, pl, leg, rot=(PI / 4, 0, -PI / 2))
        framed(b, (x, -0.18, 0.13), (1.08, 1.34, 0.27), bk, tr, leg, faces=("-y",), w=0.04)
    gem_block(b, 1, bk, pl, tr, "LeftArm")
    framed(b, (1.5, 0, 2.62), (1.12, 1.12, 0.66), pl, tr, "LeftArm", faces=("-y", "+y", "+x"), w=0.05)
    slats(b, -1, bk, tr, "RightArm", spikes=True)
    torn_cape(b, cp, ct)
    streamers(b, sc, side=1)


def villain(b, skin, plate="#b4adb8", dark="#120c12", hot="#ff0a1c", gold="#e8a62c"):
    """Ash king: pale plates breaking open over a burning core, one lava claw arm, ram horns, a gold crown and floating shards."""
    pl, dk, lv = m("toon", plate, 0.5), m("toon", dark, 0.35), m("lava", "#0d080b", 0.6)
    core, tip, go = m("edge", "#ff1a06", 0.5), m("glow", hot, 0.4, emit=1.0), m("toonmetal", gold, 0.3)
    rnd = random.Random(3)
    b.box((0, 0, 3.0), (1.84, 0.84, 1.86), core, "Torso", bevel=0.05, seg=1)
    for yaw in (0, PI):                                                                                             # chest and belly, front and back
        q = -1 if yaw == 0 else 1
        shatter(b, pl, "Torso", (0, 0.50 * q, 3.62), yaw, 2.08, 0.82, 4, rnd, th=0.30)
        shatter(b, pl, "Torso", (0, 0.48 * q, 2.74), yaw, 1.96, 0.86, 6, rnd)
    for yaw in (PI / 2, -PI / 2):
        shatter(b, pl, "Torso", (0.95 if yaw > 0 else -0.95, 0, 3.15), yaw, 0.90, 1.70, 4, rnd, th=0.16)
    b.box((0, 0, 2.18), (2.10, 1.14, 0.28), dk, "Torso", bevel=0.03, seg=1)
    for k, (x, z, h) in enumerate(((0, 2.10, 0.52), (0.36, 2.16, 0.34), (-0.36, 2.16, 0.34))):
        pyramid(b, (x, -0.58, z), (0.34 if k == 0 else 0.24, h), 0.14, go, "Torso", rot=(0, 0, -PI / 2))
    # left arm: broken plates over the core
    x = 1.5
    b.box((x, 0, 3.1), (0.82, 0.82, 1.72), core, "LeftArm", bevel=0.04, seg=1)
    for yaw in (0, PI / 2, PI, -PI / 2):
        d = A([math.sin(yaw), -math.cos(yaw)])
        for z, h, k, n in ((3.68, 0.80, 0.62, 3), (2.74, 0.98, 0.53, 4)):
            shatter(b, pl, "LeftArm", (x + d[0] * (k - 0.06), d[1] * (k - 0.06), z), yaw, 2 * k, h, n, rnd, th=0.20)
    framed(b, (x + 0.12, 0, 4.12), (1.50, 1.40, 0.24), dk, go, "LeftArm", rot=(0, 0.20, 0), faces=("-y", "+y", "+x"), w=0.06)
    b.box((x, 0, 2.12), (0.92, 0.92, 0.34), pl, "LeftArm", bevel=0.07, seg=1)
    claw_arm(b, -1, lv, dk, tip, "RightArm")
    for s, _, leg in SIDES:                                                                                         # legs
        x = 0.5 * s
        lava = s < 0
        b.box((x, 0, 1.02), (0.94, 0.94, 1.94) if lava else (0.80, 0.80, 1.90), lv if lava else core, leg, bevel=0.05, seg=1)
        for yaw in (0, PI, PI / 2 * s):
            d = A([math.sin(yaw), -math.cos(yaw)])
            for z, h, n in ((1.62, 0.70, 2 if lava else 3),) if lava else ((1.62, 0.70, 3), (0.76, 0.96, 4)):
                shatter(b, pl, leg, (x + d[0] * 0.47, d[1] * 0.47, z), yaw, 0.98, h, n, rnd, th=0.20)
        if lava:
            b.box((x - 0.12, -0.50, 0.95), (0.42, 0.16, 0.34), pl, leg, bevel=0.045, seg=1, rot=(0, 0.35, 0))
        b.box((x, -0.12, 0.14), (1.06, 1.24, 0.28), dk, leg, bevel=0.05, seg=1)
        for k in range(3):
            b.cyl((x - 0.32 + 0.32 * k, -0.86, 0.13), 0.13, 0.36, tip if lava else dk, leg, radius2=0.004, seg=4, rot=(PI / 2, 0, 0))
    for i in range(11):                                                                                             # shards that broke off, hanging in the air
        a, z = rnd.uniform(-0.9, 0.9), rnd.uniform(0.3, 2.6)
        r = rnd.uniform(0.95, 1.55)
        b.cyl((-(0.55 + r * math.cos(a)), r * math.sin(a), z), rnd.uniform(0.08, 0.20), rnd.uniform(0.16, 0.42), (tip, pl, dk)[i % 3], "Root", radius2=0.01, seg=3, rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), 0), smooth=False)
    for s in (1, -1):                                                                                               # ram horns: out, back, down and forward again
        t = np.linspace(0, 1, 26)
        g = 0.15 + 4.5 * t
        rr = 0.62 * (1 - 0.32 * t)
        P = np.stack([s * (0.60 + 0.42 * np.sin(t * PI / 2) + 0.45 * t ** 2), 0.02 + np.sin(g) * rr, 4.66 + np.cos(g) * rr], -1)
        horn(b, P, 0.225, 9, dk, tip, "Head", tip_part=0.20, step=0.20)
    for i in range(9):                                                                                              # crown: broken, one side taller
        a = 2 * PI * i / 9
        h = 0.62 if i % 2 == 0 else 0.34
        c = (math.sin(a) * 0.62, -math.cos(a) * 0.62, 5.26 + h / 2)
        b.cyl(c, 0.17, h, go, "Head", radius2=0.006, seg=4, rot=(0.20 * math.cos(a), 0.20 * math.sin(a), 0), smooth=False)
    b.cyl((0, 0, 5.24), 0.685, 0.17, go, "Head", seg=18, smooth=False)
    b.cyl((0, 0, 5.24), 0.60, 0.20, dk, "Head", seg=18, smooth=False)
    pyramid(b, (0, -0.66, 5.30), (0.22, 0.32), 0.14, tip, "Head", rot=(0, 0, -PI / 2))


def anime_rift(h):
    """Thick heavy blades hanging down the back over the collar, each one a flat facet, wild ends at the sides, long bangs."""
    line = H.hairline(0.40, -0.10, -0.50)
    h.cap(line, off=0.05, shade=0.35)
    for ring, (cnt, low, w) in enumerate(((15, -1.45, 0.36), (12, -1.10, 0.44))):
        for i in range(cnt):
            az = 1.0 + (2 * PI - 2.0) * (i + 0.5 * ring) / (cnt - 0.5)
            az = az - 2 * PI if az > PI else az
            t = np.linspace(0, 1, 22)
            end = H.z_to_s(low + h.u(-0.28, 0.22))
            q = H.shoulders(H.scalp(az + 0.05 * np.sin(i * 2.1) * t, 0.12 + (end - 0.12) * t, 0.09 + 0.05 * ring + 0.16 * t ** 3), front=abs(az) < 1.6)
            go = lambda q=q: h.lock(q, w * h.u(0.85, 1.15), th=w * 0.55, seg=6, n=9, grooves=1, full=0.25, root=0.6)  # noqa: E731
            h.streak(go) if (i * 7 + ring * 3) % 5 == 0 else go()
    for s in (1, -1):
        for z, ln, up in ((0.30, 0.55, 0.45), (0.05, 0.62, 0.15), (-0.20, 0.55, -0.25)):
            h.spike(1.75 * s, H.z_to_s(z) - 0.25, H.rad(1.9 * s, up), ln, 0.30, bend=(0, -0.1, -0.35), seg=6, n=9)
    for az, up, ln in ((0.5, 1.5, 0.50), (-0.6, 1.6, 0.58), (2.4, 1.3, 0.55), (-2.3, 1.3, 0.60), (3.1, 1.2, 0.62)):
        h.spike(az, 0.20, H.rad(az, up, back=0.3), ln, 0.44, bend=(0, -0.2, -0.1), seg=6, n=9)
    h.bangs(((0.10, -0.42, 0.26, 0.30), (0.0, -0.80, -0.06, 0.28), (0.15, 0.03, 0.26, 0.28), (0.30, 0.40, 0.20, 0.30), (0.35, 0.74, 0.02, 0.28), (-0.5, -1.08, -0.42, 0.26), (0.4, 1.04, -0.36, 0.26)))


H.STYLES["anime_rift"] = anime_rift


def save(name):
    L.export_glb(os.path.join(os.path.dirname(__file__), "..", "assets", name + ".glb"))
    print("exported", name)


if __name__ == "__main__":
    for w in sys.argv[1:] or ("hero", "villain", "wing", "blade"):
        L.reset()
        if w in ("hero", "villain"):
            rig = L.make_rig("NeonRig")
            b = L.Builder(L.BONES)
            skin = L.mat("skin", "#e8b48c" if w == "hero" else "#b3a8b4", 0.55)
            (hero if w == "hero" else villain)(b, skin)
            b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
            if w == "hero":
                H.add(rig, "anime_rift", L.mat("hair_main", "#1a1b2c", 0.35), streak=L.mat("streak_main", "#7fb4ff", 0.35))
            C.finish(b, rig, "Neon")
        else:
            b = L.Builder()
            if w == "wing":
                wing(b, m("lava", "#1a0a10", 0.6), m("toon", "#120c12", 0.3), m("glow", "#ff0a1c", 0.4, emit=1.0), m("edge", "#ff1420", 0.4))
            else:
                riftblade(b, m("toon", "#22304a", 0.2), m("glow", "#5f8cff", 0.3, emit=1.0), m("toon", "#15161f", 0.5), m("toonmetal", "#e8a62c", 0.3), m("aura", "#2048ff", 0.5))
            b.to_object("Neon")
        save("neon_" + w)
