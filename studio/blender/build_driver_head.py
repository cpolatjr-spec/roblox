"""The Driver's detailed head (evil creature, so it gets the sculpting kit): a gaunt stone-grey face whose skin has
cracked like old porcelain, with amber light in the cracks, slit golden eyes and a jaw full of crooked teeth.

Run: .venv/bin/python blender/build_driver_head.py  -> assets/driverhead.glb
Same size and place as the simple head (centre at z 4.62 of the character): objects DriverSkull and DragonJaw (that name
lets shared/beast.js find the hinge: rotation.x > 0 opens the mouth).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
EYE, EYE_R = np.array([0.265, 0.50, 0.085]), 0.135
HINGE = (0, -0.05, -0.18)


def rbox(q, h, r):
    d = np.abs(q) - (np.array(h) - r)
    return np.linalg.norm(np.maximum(d, 0), axis=-1) + np.minimum(d.max(-1), 0) - r


def lip(s):
    return -0.335 + 0.42 * s * s                                                     # the mouth line: a wide grin


def full(p):
    q = S.mirror(p)
    s, f, z = q[..., 0], q[..., 1], q[..., 2]
    w = 1 - 0.16 * S.ss(-0.05, -0.6, z)                                               # narrower towards the chin
    d = rbox(np.stack([s / w, f, z], -1), (0.655, 0.63, 0.62), 0.27) * 0.9
    d = S.smax(d, -S.ell(q, (0.62, 0.50, -0.20), (0.20, 0.26, 0.21)), 0.13)            # hollow cheeks
    d = S.smin(d, S.cap(q, (0.27, 0.60, -0.10), (0.60, 0.28, 0.02), 0.055, 0.075), 0.09)   # cheekbones
    d = S.smax(d, -S.ell(q, (0.27, 0.68, 0.08), (0.20, 0.17, 0.145)), 0.07)            # sunken sockets
    d = S.smin(d, S.cap(q, (0.07, 0.655, 0.175), (0.50, 0.55, 0.315), 0.07, 0.065), 0.05)  # angry brow
    d = S.smin(d, S.cap(q, (0.0, 0.60, 0.15), (0.0, 0.79, -0.13), 0.055, 0.085), 0.06)     # nose
    d = S.smin(d, S.ell(q, (0.085, 0.70, -0.14), (0.05, 0.075, 0.045)), 0.04)
    d = S.smin(d, S.ell(q, (0, 0.60, -0.56), (0.20, 0.13, 0.10)), 0.10)                    # chin
    d = S.smin(d, S.ell(q, (0.68, 0.0, 0.02), (0.075, 0.13, 0.17)), 0.04)                 # ears
    for k in range(3):                                                                  # smile folds, forehead lines
        d = d + 0.013 * np.exp(-((np.hypot(s - 0.10, (z + 0.16) * 0.9) - 0.36 - k * 0.055) / 0.011) ** 2) * S.ss(0.25, 0.45, f) * (z < 0.02) * (s > 0.2)
        d = d + 0.012 * np.exp(-((z - 0.36 - k * 0.06 - 0.03 * np.cos(s * 6)) / 0.012) ** 2) * S.ss(0.3, 0.5, f)
    rr = np.linalg.norm(q - EYE, axis=-1)
    d = S.smin(d, rr - (EYE_R + 0.03), 0.03)
    u, v = (s - EYE[0]) * 0.95 + (z - EYE[2]) * 0.3, (z - EYE[2]) * 0.95 - (s - EYE[0]) * 0.3
    al = np.hypot(u / 0.135, v / np.where(v > 0, 0.06, 0.075))
    d = S.smax(d, np.minimum((1 - al) * 0.05, (f - EYE[1]) * 0.8), 0.012)
    return np.maximum(d, -(rr - EYE_R - 0.003))


def mouth_cut(q, gap):
    s, f, z = q[..., 0], q[..., 1], q[..., 2]
    return np.maximum(np.maximum(np.abs(z - lip(s)) - gap, s - 0.43), 0.18 - f)


def skull(p):
    q = S.mirror(p)
    d = S.smax(full(p), -mouth_cut(q, 0.075), 0.02)
    f, z = q[..., 1], q[..., 2]
    return S.smax(d, np.where(f > 0.10, lip(q[..., 0]) - z, -0.62 - z), 0.015) if True else d


def jaw(p):
    q = S.mirror(p)
    d = S.smax(full(p), -mouth_cut(q, 0.075), 0.02)
    return S.smax(S.smax(d, q[..., 2] - lip(q[..., 0]), 0.015), 0.08 - q[..., 1], 0.02)


def skin(name, field, lo, hi, mt, seed, **k):
    v, f = S.polygonise(field, lo, hi, 0.0095)
    n = S.field_normals(field, v)
    ao = S.cavity(field, v, n)
    q = S.mirror(v)
    e, rn, _ = S.scales(v, np.full(len(v), 0.30), seed)                                 # big plates: cracked porcelain
    e = e + 0.05 * S.noise3(v, 16, 3)
    near = np.clip((np.linalg.norm(q - EYE, axis=1) - EYE_R - 0.03) / 0.05, 0, 1)
    ins = S.ss(0.05, 0.0, np.maximum(np.abs(v[:, 2] - lip(q[:, 0])) - 0.06, 0)) * S.ss(0.52, 0.48, v[:, 1]) * (q[:, 0] < 0.45) * (v[:, 1] > 0.15)
    on = S.ss(-0.15, 0.25, S.noise3(v, 1.6, 21)) * near * (1 - ins)                     # some areas are cracked, others whole
    crack = (1 - S.ss(0.02, 0.10, e)) * on
    v2 = v - n * (0.022 * crack)[:, None] + n * (0.004 * S.noise3(v, 26, 5) * (1 - ins))[:, None]
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    n2 = S.mesh_normals(v2, f)
    base, dark, pale, purple = S.lin("#8f97a0"), S.lin("#2c3038"), S.lin("#b8bec2"), S.lin("#4e4458")
    c = np.tile(base, (len(v), 1)) * (1 + 0.18 * (rn - 0.5) * on)[:, None]
    m = lambda c, b, t: c * (1 - t[:, None]) + b * t[:, None]
    c = m(c, pale, 0.5 * S.ss(0.1, 0.5, S.noise3(v, 3, 8)))
    c = m(c, purple, 0.85 * np.exp(-((np.linalg.norm(q - EYE, axis=1) - 0.15) / 0.055) ** 2))
    c = m(c, S.lin("#200a0c"), ins)
    c = m(c, dark, 0.75 * S.ss(0.0, 0.5, crack))
    c = c * (ao ** 1.15)[:, None] * (1 + 0.10 * S.noise3(v, 34, 9))[:, None]
    glow = S.ss(0.45, 1.0, crack)
    ob = S.add_mesh(name, v2, f, mt, np.c_[c, 1 - 0.95 * np.clip(glow, 0, 1)], normals=n2, **k)
    print(name, len(v), "vertices")
    return ob


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    L.reset()
    hide, tooth, eye = L.mat("beast_hide", "#ffffff", 0.5), L.mat("tooth", "#ffffff", 0.22), L.mat("eye_slit", "#ffb828", 0.05)
    head = skin("DriverSkull", skull, (-0.85, -0.72, -0.72), (0.85, 0.95, 0.70), hide, 1)
    jw = skin("DragonJaw", jaw, (-0.75, 0.0, -0.75), (0.75, 0.85, 0.02), hide, 2, parent=head, origin=HINGE)
    r = np.random.default_rng(4)
    for name, sgn, par, org in (("TeethUp", -1, head, (0, 0, 0)), ("TeethLow", 1, jw, HINGE)):
        T = S.Tubes()
        for i, s in enumerate(np.linspace(0.028, 0.40, 8)):                              # crooked pointed teeth along the grin
            fy = 0.555 - 0.30 * s * s
            z0 = lip(s) - sgn * 0.085
            ln = (0.105 if i % 3 else 0.14) * r.uniform(0.85, 1.12)
            T.pair([(s, fy, z0), (s + 0.004, fy + 0.012, z0 + sgn * ln * 0.55), (s + r.uniform(-0.012, 0.012), fy, z0 + sgn * ln)], 0.031, "#8a7444", "#e6dcc0", n=14, seg=9)
        T.build(name, tooth, parent=par, origin=org)
    for s in (1, -1):
        S.eyeball(f"Eye{s}", EYE * [s, 1, 1], EYE_R, (0.05 * s, 1.0, -0.02), eye, parent=head)
    L.export_glb(os.path.join(OUT, "driverhead.glb"))
    print("driverhead exported")
