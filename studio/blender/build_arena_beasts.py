"""Beasts of "My Village Is a Battle ARENA": the lion that a street of sand turns into, and the duck.

Run: .venv/bin/python blender/build_arena_beasts.py   -> assets/ar_lion.glb, assets/ar_duck.glb, assets/ar_ducklite.glb
Lion: LBody > LHead > LJaw, LLegFL/FR/BL/BR (pivot at the shoulder or hip), LTail. Its mane, eyes and teeth (roof tiles, doors, lit windows) are added by films/arena/beasts.js.
Duck: DBody > DHead, DWingL/R, DFootL/R. ducklite = the whole duck as one small mesh for the ten thousand.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
P = lambda *a: np.array(a, float)


def part(name, field, lo, hi, res, mt, colour, parent=None, origin=(0, 0, 0)):
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v, res * 0.6)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    ao = S.cavity(field, v, n, ((0.06, 0.8), (0.18, 0.7), (0.45, 0.5)))
    return S.add_mesh(name, v, f, mt, colour(v, n) * (0.35 + 0.65 * ao)[:, None], parent=parent, origin=origin, normals=n)


def lion():
    L.reset()
    mt = L.mat("sand_lion", "#ffffff", 0.95)
    A, B, C, D = [S.lin(c) for c in ("#d8ad6c", "#b07f47", "#f0d29a", "#86592f")]

    def sand(v, n):
        w = v[:, 2] * 5.5 + S.noise3(v, 0.9, 2) * 2.2                                      # layers, as in a dune
        q = A + (C - A) * (0.5 + 0.5 * np.sin(w))[:, None] * 0.5
        q = q + (B - q) * S.ss(0.1, 0.8, S.noise3(v, 1.6, 7))[:, None] * 0.55
        q = q + (D - q) * S.ss(0.55, 0.9, S.noise3(v, 5.0, 4))[:, None] * 0.35
        return q
    rip = lambda p, k=1.0: 0.035 * k * np.sin(p[..., 2] * 8 + 2.0 * S.noise3(p, 0.8, 3) + p[..., 1] * 1.5) + 0.05 * k * S.noise3(p, 2.6, 5) + 0.02 * k * S.noise3(p, 7.0, 6)

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 1.05, 3.45), (1.25, 1.55, 1.40))
        d = S.smin(d, S.ell(q, (0, -1.0, 3.25), (1.05, 1.8, 1.10)), 0.5)
        d = S.smin(d, S.ell(q, (0.45, -2.55, 3.10), (0.85, 1.05, 1.15)), 0.4)
        d = S.smin(d, S.ell(q, (0.85, 1.35, 3.15), (0.62, 0.95, 1.25)), 0.3)               # shoulders
        d = S.smin(d, S.cap(q, (0, 1.8, 3.9), (0, 2.75, 4.75), 1.05, 0.95), 0.45)
        d = d + 0.05 * np.exp(-((q[..., 0] / 0.12) ** 2)) * (q[..., 2] < 3)                  # chest line
        ribs = 0.05 * np.sin(q[..., 1] * 7) * S.ss(0.6, 1.1, q[..., 0]) * np.exp(-(((q[..., 1] + 0.7) / 0.9) ** 2))
        return d + ribs + rip(p)
    bo = part("LBody", body, (-2.1, -4.0, 1.4), (2.1, 4.0, 6.0), 0.055, mt, sand)
    H = P(0, 3.3, 5.15)

    def head(p):
        q = S.mirror(p) - H
        x, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, 0, 0.12), (0.98, 1.0, 0.95))
        d = S.smin(d, S.ell(q, (0, 0.95, -0.12), (0.52, 0.80, 0.42)), 0.25)                 # muzzle
        d = S.smin(d, S.ell(q, (0.27, 1.45, -0.22), (0.33, 0.36, 0.28)), 0.12)
        d = S.smin(d, S.cap(q, (0, 0.55, 0.58), (0, 1.5, 0.20), 0.26, 0.24), 0.16)           # bridge of the nose
        d = S.smin(d, S.cap(q, (0.24, 0.92, 0.60), (0.80, 0.62, 0.80), 0.17, 0.16), 0.12)       # brow, angry
        d = S.smin(d, S.ell(q, (0.70, 0.62, -0.05), (0.34, 0.42, 0.30)), 0.2)
        d = S.smax(d, -S.ell(q, (0.45, 0.98, 0.33), (0.25, 0.26, 0.17)), 0.08)                 # sockets
        no = S.ell(q, (0, 1.72, 0.14), (0.27, 0.20, 0.17))
        d = S.smin(d, no, 0.05)
        d = S.smax(d, -S.ell(q, (0.13, 1.90, 0.10), (0.065, 0.09, 0.05)), 0.03)
        ear = S.smax(S.ell(q, (0.82, -0.05, 0.92), (0.33, 0.20, 0.40)), -S.ell(q, (0.84, 0.17, 0.93), (0.21, 0.14, 0.27)), 0.05)
        d = S.smin(d, ear, 0.12)
        d = S.smax(d, -S.ell(q, (0, 1.05, -0.62), (0.52, 0.85, 0.28)), 0.08)                   # palate
        for k in range(4):
            d = d + 0.03 * np.exp(-(((z - 0.10 - 0.10 * k + 0.2 * x) / 0.025) ** 2)) * (f > 0.9) * (x > 0.18) * (z < 0.55)
        return d + rip(p, 0.6)
    he = part("LHead", head, H + P(-1.4, -1.3, -1.2), H + P(1.4, 2.2, 1.6), 0.038, mt, sand, parent=bo, origin=H + P(0, -0.7, -0.2))

    def jaw(p):
        q = S.mirror(p) - H
        d = S.ell(q, (0, 1.0, -0.70), (0.47, 0.76, 0.24))
        d = S.smin(d, S.cap(q, (0.62, 0.0, -0.35), (0.30, 1.2, -0.72), 0.22, 0.18), 0.12)
        d = S.smin(d, S.ell(q, (0, 1.45, -0.86), (0.24, 0.26, 0.26)), 0.12)
        return S.smax(d, -S.ell(q, (0, 0.95, -0.46), (0.36, 0.70, 0.18)), 0.06) + rip(p, 0.5)
    part("LJaw", jaw, H + P(-1.2, -0.6, -1.4), H + P(1.2, 2.1, 0.1), 0.038, mt, sand, parent=he, origin=H + P(0, -0.05, -0.35))
    for s, sn in ((1, "L"), (-1, "R")):
        for (f0, nm, zt) in ((1.55, "F", 3.1), (-2.6, "B", 3.0)):
            def leg(p, f0=f0, nm=nm, zt=zt, s=s):
                q = p * P(s, 1, 1)
                kn = (0.92, f0 + (0.12 if nm == "F" else 0.35), 1.55)
                an = (0.95, f0 + (0.0 if nm == "F" else -0.35), 0.55)
                d = S.cap(q, (0.80, f0, zt), kn, 0.62, 0.42)
                d = S.smin(d, S.cap(q, kn, an, 0.42, 0.32), 0.16)
                d = S.smin(d, S.ell(q, (0.95, f0 + 0.35, 0.28), (0.50, 0.68, 0.32)), 0.18)
                for t in (-0.33, -0.11, 0.11, 0.33):
                    d = S.smin(d, S.ell(q, (0.95 + t, f0 + 0.86 - abs(t) * 0.4, 0.22), (0.135, 0.24, 0.20)), 0.05)
                return S.smax(d, -(q[..., 2] - 0.0), 0.02) + rip(p, 0.7)
            part(f"LLeg{nm}{sn}", leg, (min(s * 0.05, s * 1.8), f0 - 1.2, -0.05), (max(s * 0.05, s * 1.8), f0 + 1.5, 4.0), 0.045, mt, sand, parent=bo, origin=(0.80 * s, f0, zt))

    def tail(p):
        d = S.cap(p, (0, -3.3, 3.7), (0, -4.5, 4.1), 0.26, 0.20)
        d = S.smin(d, S.cap(p, (0, -4.5, 4.1), (0, -5.2, 5.2), 0.20, 0.17), 0.1)
        return S.smin(d, S.ell(p, (0, -5.3, 5.9), (0.42, 0.42, 0.75)), 0.15) + rip(p, 0.8)
    part("LTail", tail, (-0.8, -6.0, 3.2), (0.8, -2.9, 6.9), 0.05, mt, sand, parent=bo, origin=(0, -3.3, 3.7))
    L.export_glb(os.path.join(OUT, "ar_lion.glb"))


def duck():
    """1 unit = the height of the duck; it stands on z = 0 and looks along +f."""
    HD = P(0, 0.17, 0.78)

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, -0.02, 0.36), (0.25, 0.36, 0.235))
        d = S.smin(d, S.ell(q, (0, 0.15, 0.42), (0.20, 0.20, 0.23)), 0.10)
        d = S.smin(d, S.cap(q, (0, 0.13, 0.50), (0, 0.17, 0.72), 0.13, 0.115), 0.08)
        d = S.smin(d, S.cap(q, (0, -0.30, 0.42), (0, -0.44, 0.58), 0.11, 0.035), 0.08)
        return S.smin(d, S.cap(q, (0.05, -0.38, 0.50), (0.09, -0.50, 0.55), 0.04, 0.015), 0.05)

    def head(p):
        q = S.mirror(p) - HD
        d = S.ell(q, (0, 0, 0.02), (0.185, 0.19, 0.18))
        d = S.smin(d, S.ell(q, (0.09, 0.07, -0.03), (0.09, 0.10, 0.08)), 0.05)
        return S.smin(d, S.cap(q, (0, -0.03, 0.18), (0, -0.09, 0.25), 0.035, 0.012), 0.04)

    def beak(p):
        q = S.mirror(p) - HD
        d = S.ell(q, (0, 0.25, -0.035), (0.098, 0.145, 0.026))
        d = S.smin(d, S.ell(q, (0, 0.18, -0.01), (0.075, 0.08, 0.045)), 0.03)
        d = np.minimum(d, S.ell(q, (0, 0.22, -0.075), (0.075, 0.115, 0.018)))
        return d

    def wing(p, s):
        q = p * P(s, 1, 1)
        d = S.ell(q, (0.235, -0.06, 0.38), (0.055, 0.25, 0.145))
        for k in range(3):
            d = S.smin(d, S.cap(q, (0.245, -0.16, 0.44 - 0.065 * k), (0.245, -0.36 + 0.035 * k, 0.47 - 0.075 * k), 0.042, 0.018), 0.02)
        return d

    def foot(p, s):
        q = p * P(s, 1, 1)
        d = S.cap(q, (0.11, 0, 0.20), (0.11, 0.02, 0.03), 0.026)
        for t in (-0.07, 0, 0.07):
            d = S.smin(d, S.cap(q, (0.11, 0.01, 0.018), (0.11 + t, 0.17, 0.014), 0.020, 0.022), 0.02)
        return S.smin(d, S.ell(q, (0.11, 0.10, 0.010), (0.075, 0.075, 0.013)), 0.02)
    YE, YD, OR = S.lin("#ffcf3a"), S.lin("#f0a020"), S.lin("#ff8a20")
    fe = lambda v, n: YE + (YD - YE) * S.ss(-0.2, 0.9, S.noise3(v * [1, 0.4, 1], 14, 3) - n[:, 2] * 0.5)[:, None]
    be = lambda v, n: np.tile(OR, (len(v), 1))
    lo, hi = (-0.4, -0.6, -0.02), (0.4, 0.5, 1.15)
    for lite in (False, True):
        L.reset()
        r = 0.011 if not lite else 0.052
        fm, bm = L.mat("duck_feather", "#ffffff", 0.75), L.mat("duck_beak", "#ffffff", 0.45)
        bd = part("DBody", body, lo, hi, r, fm, fe)
        hd = part("DHead", head, lo, hi, r, fm, fe, parent=bd, origin=HD + P(0, -0.02, -0.12))
        part("DBeak", beak, lo, hi, r if not lite else 0.03, bm, be, parent=hd, origin=HD)
        for s, n in ((1, "L"), (-1, "R")):
            part("DWing" + n, lambda p, s=s: wing(p, s), lo, hi, r if not lite else 0.045, fm, fe, parent=bd, origin=(0.21 * s, 0.10, 0.42))
            if not lite:
                part("DFoot" + n, lambda p, s=s: foot(p, s), lo, hi, r * 0.8, bm, be, parent=bd, origin=(0.11 * s, 0, 0.20))
        L.export_glb(os.path.join(OUT, "ar_ducklite.glb" if lite else "ar_duck.glb"))


def dragon():
    """The head for the dragon of fire: the one of build_beasts.py with a third of the points (it is made of flames, the small scales never show)."""
    import bpy
    import build_beasts
    build_beasts.dragon()
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        md = ob.modifiers.new("Lite", "DECIMATE")
        md.ratio = 0.3
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier="Lite")
    L.export_glb(os.path.join(OUT, "ar_dragonhead.glb"))


if __name__ == "__main__":
    for w in sys.argv[1:] or ["lion", "duck", "dragon"]:
        {"lion": lion, "duck": duck, "dragon": dragon}[w]()
        print("beast:", w)
