"""Beasts made with the sculpting kit (sculpt.py).

Run: .venv/bin/python blender/build_beasts.py [dragon]  -> assets/dragonhead.glb
Objects: DragonSkull (with horns, eyes and upper teeth as children) and DragonJaw (origin on the hinge, so rotating it
around x opens the mouth). About 3.6 units long; scale it up in Three.js.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
EYE = np.array([0.43, 0.50, 0.27])
EYE_R = 0.175
HINGE = (0, -0.12, -0.16)


def skull(p):
    q = S.mirror(p)
    s, f, z = q[..., 0], q[..., 1], q[..., 2]
    d = S.ell(q, (0, -0.05, 0.12), (0.62, 0.80, 0.50))
    d = S.smin(d, S.cap(q, (0.0, 0.5, 0.10), (0, 1.50, 0.0), 0.40, 0.30), 0.18)                   # snout
    d = S.smin(d, S.cap(q, (0.20, 0.5, 0.0), (0.17, 1.62, -0.04), 0.24, 0.19), 0.10)              # muzzle sides
    d = S.smin(d, S.cap(q, (0.02, 0.45, 0.50), (0.0, 1.55, 0.27), 0.10, 0.07), 0.12)              # nose ridge
    d = S.smin(d, S.ell(q, (0.17, 1.70, 0.17), (0.14, 0.17, 0.12)), 0.07)                         # nostril bump
    d = S.smax(d, -S.ell(q, (0.225, 1.80, 0.18), (0.055, 0.10, 0.045)), 0.03)
    d = S.smax(d, -S.ell(q, (0.60, 0.95, 0.12), (0.20, 0.42, 0.13)), 0.12)                        # hollow before the eye
    d = S.smin(d, S.cap(q, (0.40, 0.72, 0.02), (0.66, -0.20, -0.06), 0.12, 0.17), 0.09)           # cheekbone
    d = S.smax(d, -S.ell(q, (0.60, 0.56, 0.26), (0.17, 0.21, 0.15)), 0.06)                        # eye socket
    d = S.smin(d, S.cap(q, (0.20, 0.96, 0.33), (0.47, 0.52, 0.485), 0.075, 0.115), 0.05)          # heavy angry brow
    d = S.smin(d, S.cap(q, (0.47, 0.52, 0.485), (0.60, 0.10, 0.44), 0.115, 0.09), 0.06)
    d = S.smin(d, S.cap(q, (0.0, -0.25, 0.10), (0, -1.75, -0.75), 0.60, 0.74), 0.22)              # neck
    lip = -0.17 - 0.05 * np.sin(np.clip(f, 0, 2) * 4.2) + 0.06 * S.ss(1.3, 1.8, f)
    d = S.smax(d, -np.maximum(z - lip, -(f - 0.05)) * -1, 0.05) if False else S.smax(d, np.minimum(lip - z, (f - 0.02) * 0.8), 0.05)   # cut the mouth
    d = S.smin(d, S.cap(q, (0.30, 0.30, -0.14), (0.28, 1.45, -0.12), 0.05, 0.05) + 0.0, 0.05)     # upper lip roll
    rr = np.linalg.norm(q - EYE, axis=-1)                                                         # lids
    d = S.smin(d, rr - (EYE_R + 0.035), 0.04)
    u = (f - EYE[1]) * 0.94 + (z - EYE[2]) * -0.34
    v = (z - EYE[2]) * 0.94 + (f - EYE[1]) * 0.34
    al = np.hypot(u / 0.165, (v + 0.01) / np.where(v > -0.01, 0.092, 0.105))
    d = S.smax(d, np.minimum((1 - al) * 0.06, (s - EYE[0]) * 0.8), 0.014)
    return np.maximum(d, -(rr - EYE_R - 0.003))


def jaw(p):
    q = S.mirror(p)
    s, f, z = q[..., 0], q[..., 1], q[..., 2]
    d = S.cap(q, (0.44, -0.10, -0.24), (0.17, 1.42, -0.36), 0.15, 0.13)
    d = S.smin(d, S.cap(q, (0, 0.35, -0.46), (0, 1.45, -0.42), 0.26, 0.15), 0.16)
    d = S.smin(d, S.ell(q, (0, 1.50, -0.42), (0.20, 0.17, 0.13)), 0.08)                           # chin
    d = S.smin(d, S.ell(q, (0.48, -0.02, -0.26), (0.17, 0.30, 0.20)), 0.08)                       # jaw muscle
    d = S.smax(d, -S.ell(q, (0, 0.72, -0.16), (0.235, 0.86, 0.20)), 0.05)                         # mouth floor
    return S.smax(d, z + 0.215 + 0.03 * np.sin(np.clip(f, 0, 2) * 4.2) - 0.05 * S.ss(0.2, -0.1, f), 0.04)


def skin(name, field, lo, hi, mt, size_f, colour, res=0.0125, seed=1, **k):
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v)
    ao = S.cavity(field, v, n)
    size = size_f(v)
    e, rn, ctr = S.scales(v, size, seed)
    smooth = np.clip(((np.linalg.norm(S.mirror(v) - EYE, axis=1) - EYE_R) / 0.07), 0.12, 1)       # lids stay smooth
    plate = S.ss(0.0, 0.30, e)                                                                    # flat top, sharp groove
    dome = np.clip((v - ctr) @ np.array([0, 0.9, 0.35]) / size, -1, 1)                            # each scale tips up at its front edge
    h = size * smooth * (0.17 * plate + 0.10 * plate * dome + 0.08 * (rn - 0.5) * plate)
    inside = colour(v, n)[1]
    v2 = v + n * (h * (1 - inside))[:, None]
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    n2 = S.mesh_normals(v2, f)
    c, ins, ember = colour(v, n)
    groove = (0.28 + 0.72 * plate) * (1 - ins) + ins
    rim = 1 + 0.45 * np.exp(-((e - 0.30) / 0.10) ** 2) * (1 - ins)                                # worn, lighter edges
    c = c * (ao * groove * rim * (1 + 0.45 * (rn - 0.5) * (1 - ins)))[:, None]
    c = c * (1 + 0.12 * S.noise3(v, 30, 9))[:, None]
    glow = ember * (1 - S.ss(0.0, 0.20, e)) * (1 - ins)
    ob = S.add_mesh(name, v2, f, mt, np.c_[c, 1 - np.clip(glow, 0, 1)], normals=n2, **k)
    print(name, len(v), "vertices", len(np.unique(rn)), "scales")
    return ob


def dragon():
    L.reset()
    hide = L.mat("beast_hide", "#ffffff", 0.5)
    horn = L.mat("horn_dark", "#ffffff", 0.35)
    tooth = L.mat("tooth", "#ffffff", 0.22)
    eye = L.mat("eye_slit", "#ffa818", 0.05)
    flesh = L.mat("beast_flesh", "#ffffff", 0.28)
    top, side, belly, warm = S.lin("#3a1216"), S.lin("#7a1f1c"), S.lin("#c08a50"), S.lin("#b8401c")
    inner = S.lin("#6a1418")

    def mix(a, b, k):
        return a * (1 - k[:, None]) + b * k[:, None]

    def col_skull(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        c = mix(np.tile(side, (len(v), 1)), top, S.ss(0.15, 0.42, z + 0.10 * S.noise3(v, 3, 4)))
        c = mix(c, warm, 0.75 * np.exp(-((np.linalg.norm(np.c_[s, f, z] - EYE, axis=1) - 0.22) / 0.10) ** 2))
        c = mix(c, warm, 0.6 * S.ss(1.45, 1.8, f))
        c = mix(c, belly, S.ss(-0.1, -0.6, n[:, 2]) * S.ss(-0.2, -0.6, f))
        lid = S.ss(0.06, 0.0, np.linalg.norm(np.c_[s, f, z] - EYE, axis=1) - EYE_R - 0.012)
        c = mix(c, S.lin("#1a0808"), lid)
        ins = S.ss(-0.55, -0.85, n[:, 2]) * S.ss(0.0, 0.1, f)
        c = mix(c, inner, ins)
        em = S.ss(-0.15, -0.55, f) * S.ss(0.35, -0.2, z) + 0.6 * S.ss(0.05, -0.15, z) * S.ss(0.5, -0.1, f)
        return c, ins, em * (0.55 + 0.45 * S.noise3(v, 4, 8))

    def col_jaw(v, n):
        f, z = v[:, 1], v[:, 2]
        c = mix(np.tile(side, (len(v), 1)), belly, S.ss(-0.36, -0.52, z))
        ins = S.ss(0.35, 0.7, n[:, 2]) * S.ss(-0.1, 0.05, f)
        c = mix(c, inner, ins)
        return c, ins, S.ss(0.9, 0.0, f) * (0.6 + 0.4 * S.noise3(v, 4, 8))

    size_skull = lambda v: 0.062 + 0.085 * S.ss(0.9, -0.7, v[:, 1]) + 0.05 * S.ss(-0.7, -1.4, v[:, 1])
    size_jaw = lambda v: 0.062 + 0.07 * S.ss(1.2, 0.0, v[:, 1])
    head = skin("DragonSkull", skull, (-1.0, -2.0, -1.45), (1.0, 2.05, 0.95), hide, size_skull, col_skull)
    jw = skin("DragonJaw", jaw, (-0.8, -0.5, -0.95), (0.8, 1.85, 0.0), hide, size_jaw, col_jaw, seed=2, parent=head, origin=HINGE)

    rn = np.random.default_rng(3)
    H = S.Tubes()
    dk, tip = "#120b0a", "#8a6a48"
    H.pair([(0.34, -0.25, 0.45), (0.50, -0.75, 0.86), (0.78, -1.35, 1.02), (0.92, -1.95, 0.86), (0.84, -2.35, 1.12)], 0.20, dk, tip, rings=17, n=110, seg=22)
    H.pair([(0.55, -0.35, 0.22), (0.86, -0.75, 0.36), (1.10, -1.22, 0.30), (1.20, -1.50, 0.46)], 0.125, dk, tip, rings=11, n=70, seg=18)
    H.pair([(0.62, -0.30, -0.10), (0.92, -0.62, -0.10), (1.10, -0.98, -0.02)], 0.095, dk, tip, rings=7, n=46)
    for t in np.linspace(0, 1, 5):                                                                # brow spikes
        a = np.array([0.24, 0.90, 0.38]) * (1 - t) + np.array([0.60, 0.12, 0.50]) * t
        H.pair([a, a + [0.05, -0.05, 0.09 + 0.07 * t], a + [0.09, -0.16 - 0.10 * t, 0.15 + 0.14 * t]], 0.045 + 0.02 * t, dk, tip, n=16, seg=10)
    H.horn([(0, 1.28, 0.30), (0, 1.36, 0.52), (0, 1.26, 0.76)], 0.10, dk, tip, rings=6, n=40, seg=18)   # nose horn
    for i, f in enumerate(np.linspace(1.02, -1.55, 13)):                                          # crest along the spine
        fs = np.linspace(1.1, -1.2, 400)
        z = fs[np.argmax(skull(np.stack([np.zeros(400), np.full(400, f), fs], -1)) < 0)]
        b = 0.07 + 0.22 * S.ss(0.9, -0.6, f)
        H.horn([(0, f, z - 0.04), (0, f - b * 0.5, z + b * 0.75), (0, f - b * 1.7, z + b * 1.35)], 0.05 + b * 0.22, dk, tip, n=18, seg=10, flat=0.55)
    H.build("DragonHorns", horn, parent=head)
    J = S.Tubes()
    for t in np.linspace(0, 1, 5):                                                                # jaw spikes
        a = np.array([0.58, -0.02, -0.34]) * (1 - t) + np.array([0.24, 1.25, -0.47]) * t
        ln = 0.34 - 0.18 * t
        J.pair([a, a + [ln * 0.5, -ln * 0.5, -ln * 0.35], a + [ln * 0.75, -ln * 1.3, -ln * 0.4]], 0.06 - 0.022 * t, dk, tip, n=18, seg=10)
    J.horn([(0, 1.52, -0.50), (0, 1.55, -0.68), (0, 1.46, -0.84)], 0.06, dk, tip, n=18, seg=10)
    J.build("DragonJawSpikes", horn, parent=jw, origin=HINGE)

    def teeth(fs, side_f, z0, dr, big):
        T = S.Tubes()
        for i, f in enumerate(fs):
            ln = big(i, f) * rn.uniform(0.9, 1.1)
            x = side_f(f)
            T.pair([(x, f, z0(f) - dr * 0.05), (x + 0.02, f + 0.015, z0(f) + dr * ln * 0.55), (x - 0.01, f - 0.05, z0(f) + dr * ln)], 0.026 + ln * 0.11, "#7a6238", "#d8cba8", n=14, seg=9)
        return T
    up = np.r_[np.linspace(0.28, 1.50, 12), 1.64, 1.74]
    teeth(up, lambda f: 0.345 - 0.02 * f if f < 1.55 else 0.345 - 1.05 * (f - 1.50), lambda f: -0.165 - 0.04 * np.sin(f * 4.2) + 0.05 * S.ss(1.3, 1.8, f), -1,
          lambda i, f: 0.36 if i in (9, 10) else 0.25 if i == 12 else 0.13 + 0.05 * (i % 3)).build("DragonTeethUp", tooth, parent=head)
    lo = np.r_[np.linspace(0.30, 1.38, 11), 1.50, 1.58]
    teeth(lo, lambda f: 0.385 - 0.115 * f if f < 1.45 else 0.21 - 1.1 * (f - 1.45), lambda f: -0.25 - 0.03 * np.sin(f * 4.2), 1,
          lambda i, f: 0.33 if i == 10 else 0.12 + 0.05 * (i % 3)).build("DragonTeethLow", tooth, parent=jw, origin=HINGE)

    # tongue with a groove and a forked tip
    def tongue(p):
        q = S.mirror(p)
        d = S.smin(S.cap(q, (0, 0.0, -0.34), (0, 0.75, -0.27), 0.12, 0.10), S.cap(q, (0, 0.75, -0.27), (0, 1.12, -0.19), 0.10, 0.07), 0.05)
        d = S.smin(d, S.cap(q, (0.02, 1.12, -0.19), (0.09, 1.38, -0.22), 0.055, 0.012), 0.03)
        return d + 0.035 * np.exp(-(q[..., 0] / 0.03) ** 2) * (q[..., 2] > -0.27)
    v, f = S.polygonise(tongue, (-0.3, -0.2, -0.55), (0.3, 1.5, 0.05), 0.012)
    n = S.field_normals(tongue, v)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    S.add_mesh("DragonTongue", v, f, flesh, S.lin("#c23a40") * (1 + 0.2 * S.noise3(v, 40, 2))[:, None], parent=jw, origin=HINGE, normals=n)
    for s in (1, -1):
        S.eyeball(f"DragonEye{'L' if s > 0 else 'R'}", EYE * [s, 1, 1], EYE_R, (0.74 * s, 0.70, -0.10), eye, parent=head)
    L.export_glb(os.path.join(OUT, "dragonhead.glb"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["dragon"]:
        globals()[w]()
