"""The king's smoke wolf (I'm the Only HUMAN at Vampire School): a sculpted head with jaw, and one paw. The body is smoke (films/vampire-school/wolf.js).

Run: .venv/bin/python blender/build_vampire_wolf.py  -> assets/vs_wolf.glb   objects: Head, Jaw (hinge), Paw. Looks along f (= +z in Three.js).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402
from build_demon_beasts import U, flat, mats, mix, part, save  # noqa: E402
from sculpt import cap, ell, smax, smin, ss  # noqa: E402

A = np.array
EY, EY2 = A([0.47, 0.98, 0.52]), A([0.60, 0.62, 0.74])


def col(v, n):
    c = mix(flat("#17131c", v), S.lin("#3c3444"), 0.55 * ss(-0.2, 0.9, n[:, 2]) * (0.6 + 0.4 * S.noise3(v, 5, 2)))
    c = mix(c, S.lin("#5a0c18"), ss(0.30, 0.02, np.abs(v[:, 2] + 0.05)) * ss(0.9, 1.5, v[:, 1]) * 0.8)
    return c, np.clip(S.noise3(v * A([1, 0.4, 1]), 6, 7) - 0.30, 0, 1) * 1.6


def head(p):
    q = S.mirror(p)
    d = U(0.16, ell(q, (0, 0.35, 0.35), (0.80, 0.85, 0.66)), cap(q, (0, 0.9, 0.30), (0, 2.45, 0.10), 0.46, 0.27), ell(q, (0.50, 0.40, 0.05), (0.42, 0.62, 0.42)))
    d = smin(d, cap(q, (0.20, 1.45, 0.62), (0.66, 0.72, 0.92), 0.08, 0.15), 0.08)                 # heavy brow
    d = smin(d, cap(q, (0.10, 1.2, 0.60), (0.10, 2.35, 0.36), 0.10, 0.08), 0.10)                    # two ridges on the nose
    d = smin(d, ell(q, (0, 2.68, 0.26), (0.21, 0.17, 0.15)), 0.05)
    d = smin(d, cap(q, (0.30, 1.6, 0.22), (0.62, 0.95, 0.12), 0.10, 0.16), 0.08)                    # cheek bone
    for (x, y, z, x1, y1, z1, r) in ((0.62, 0.10, 0.80, 0.98, -0.75, 1.95, 0.30), (0.80, -0.05, 0.45, 1.50, -1.0, 1.05, 0.22)):   # two pairs of ragged ears
        e = smax(cap(q, (x, y, z), (x1, y1, z1), r, 0.03), -cap(q, (x + 0.02, y + 0.22, z + 0.12), (x1, y1 + 0.18, z1 - 0.2), r * 0.6, 0.03), 0.04)
        d = smin(d, e, 0.09)
    for i in range(5):                                                                              # wrinkles above the lip
        d = smax(d, -cap(q, (0.12, 1.55 + 0.17 * i, 0.48 - 0.05 * i), (0.42, 1.42 + 0.17 * i, 0.16), 0.022, 0.03), 0.03)
    d = smax(d, np.minimum(-0.04 + 0.05 * np.sin(q[..., 1] * 6) - q[..., 2], (q[..., 1] - 0.75) * 0.9), 0.05)
    for e, r in ((EY, 0.17), (EY2, 0.11)):
        d = smax(d, -(np.linalg.norm(q - e, axis=-1) - r), 0.02)
    return d


def jaw(p):
    q = S.mirror(p)
    d = U(0.12, cap(q, (0.46, 0.45, -0.14), (0.16, 2.30, -0.24), 0.20, 0.14), cap(q, (0, 0.9, -0.34), (0, 2.34, -0.28), 0.28, 0.17), ell(q, (0, 2.36, -0.30), (0.20, 0.18, 0.15)))
    for i in range(3):
        d = smin(d, cap(q, (0.02 + 0.10 * i, 1.9 - 0.45 * i, -0.45), (0.05 + 0.12 * i, 1.75 - 0.55 * i, -0.85), 0.09, 0.01), 0.05)      # ragged beard
    return smax(d, q[..., 2] + 0.11 + 0.03 * np.sin(q[..., 1] * 7), 0.04)


def paw(p):
    q = S.mirror(p)
    d = U(0.14, cap(q, (0, -0.7, 1.3), (0, -0.05, 0.42), 0.34, 0.30), ell(q, (0, 0.18, 0.28), (0.52, 0.55, 0.30)))
    for x in (0.16, 0.44):
        d = smin(d, cap(q, (x, 0.35, 0.28), (x * 1.18, 0.86, 0.17), 0.17, 0.14), 0.05)
    return smax(d, -q[..., 2], 0.03)


hide, horn, tooth = mats()
eye = L.mat("eye_slit", "#ff2818", 0.05)
H = part("Head", head, (-1.75, -1.2, -0.7), (1.75, 3.0, 2.15), hide, col, res=0.030, fur=0.075, origin=(0, 0, 0), seed=2)
J = part("Jaw", jaw, (-0.85, 0.1, -1.05), (0.85, 2.7, 0.1), hide, col, res=0.026, fur=0.04, parent=H, origin=(0, 0.45, -0.10), seed=3)
for s in (1, -1):
    for i, (e, r) in enumerate(((EY, 0.175), (EY2, 0.115))):
        S.eyeball(f"Eye{i}{'L' if s > 0 else 'R'}", e * [s, 1, 1], r, A([0.60, 0.85, 0.12]) * [s, 1, 1], eye, parent=H)
for nm, z0, dr, par, pv in (("ToothUp", -0.02, -1, H, (0, 0, 0)), ("ToothLow", -0.12, 1, J, (0, 0.45, -0.10))):
    T = S.Tubes()
    for i, f in enumerate(np.linspace(1.0, 2.55, 11)):
        x = 0.44 - 0.27 * ss(0.95, 2.55, f)
        ln = 0.62 if i == 9 else 0.24 + 0.12 * (i % 2)
        T.pair([(x, f, z0 - 0.05 * dr), (x + 0.03, f + 0.04, z0 + dr * ln * 0.5), (x - 0.02, f - 0.02, z0 + dr * ln)], 0.085, "#c8b8a8", "#ffffff", n=14, seg=9)
    T.build(nm, tooth, parent=par, origin=pv)
T, rn = S.Tubes(), np.random.default_rng(4)                                                         # a mane of black flames
for i in range(260):
    a, t = rn.uniform(-2.7, 2.7), rn.uniform(0, 1)
    d = A([math.sin(a), -0.30, math.cos(a)])
    b = A([0, 0.45 - 1.1 * t, 0.30]) + d * A([0.72, 0.4, 0.62]) * (1 + 0.15 * t)
    ln = rn.uniform(0.6, 1.25)
    T.horn([b - d * 0.15, b + d * ln * 0.45 + [0, -ln * 0.5, 0.05], b + d * ln * 0.55 + [0, -ln * 1.2, 0.28]], 0.17, "#0e0b12", "#6a1420" if i % 4 == 0 else "#3a3442", n=10, seg=7, flat=0.5)
T.build("Mane", horn, parent=H, origin=(0, 0, 0))
P = part("Paw", paw, (-0.95, -1.15, -0.05), (0.95, 1.2, 1.75), hide, col, res=0.030, fur=0.06, origin=(0, 0, 0), seed=4)
T = S.Tubes()
for x in (0.19, 0.52):
    T.pair([(x, 0.92, 0.18), (x * 1.05, 1.25, 0.22), (x * 1.08, 1.55, 0.0)], 0.11, "#201820", "#e8dcd0", n=16, seg=10)
T.build("Claws", horn, parent=P, origin=(0, 0, 0))
save("vs_wolf")
