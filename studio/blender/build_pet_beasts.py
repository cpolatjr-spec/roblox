"""The pets of "In This Town, You Pick a Pet That Will EAT You".

Run: .venv/bin/python blender/build_pet_beasts.py [duck bunny kitten hamster fish snail]  -> assets/pt_<name>.glb
Every pet stands about 2.5 high, feet at z = 0, and looks forward. Vertex colour alpha = length of the fur (0 = bare skin, beak, paws):
the page grows the fur itself in shells (films/pet-eats/pets.js), and adds eyes, teeth, mouths, fins and collars.
Parts: Body > Head > Jaw (duck), WingL, LegL, ArmL, EarL (the page mirrors the left ones), pivots at the joints.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def mix(a, b, k):
    k = np.clip(np.asarray(k, float), 0, 1)
    return a * (1 - k[:, None]) + b * k[:, None]


def flat(c, v):
    return np.tile(S.lin(c), (len(v), 1))


def part(name, field, lo, hi, colour, res=0.036, mat="fur", bump=0.02, size=None, **k):
    """colour(v, n) -> rgb, fur length 0..1. size = scale width for a scaly skin."""
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v)
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    c, fur = colour(v, n)
    fur = np.clip(np.asarray(fur, float) * np.ones(len(v)), 0, 1)
    ao = 0.35 + 0.65 * S.cavity(field, v, n)
    if size is not None:
        e, rn, _ = S.scales(v, size(v), 3)
        pl = S.ss(0.0, 0.3, e)
        v2 = v + n * (0.30 * size(v) * pl)[:, None]
        c = c * (0.55 + 0.45 * pl + 0.25 * (rn - 0.5))[:, None]
    else:
        w = S.noise3(v, 5, 5) * 0.6 + S.noise3(v, 13, 6) * 0.4
        v2 = v + n * (bump * w)[:, None]
        c = c * (1 + 0.10 * w)[:, None]
    c = c * ao[:, None]
    print(name, len(v))
    return S.add_mesh(name, v2, f, L.mat(mat, "#ffffff", 0.7), np.c_[np.clip(c, 0, 1), fur], normals=S.mesh_normals(v2, f), **k)


def save(n):
    L.export_glb(os.path.join(OUT, f"pt_{n}.glb"))


def duck():
    """Nugget: more fluff than duck. A round head as wide as his body, a broad beak with a hopeful smile."""
    L.reset()

    def body(p):
        q = S.mirror(p)
        d = S.smin(S.ell(q, (0, -0.05, 0.98), (0.72, 0.86, 0.68)), S.ell(q, (0, 0.36, 1.02), (0.56, 0.50, 0.56)), 0.2)
        d = S.smin(d, S.cap(q, (0, -0.70, 1.15), (0, -1.12, 1.50), 0.26, 0.07), 0.16)
        d = S.smin(d, S.ell(q, (0.32, 0.02, 0.52), (0.26, 0.30, 0.24)), 0.12)
        return S.smin(d, S.ell(q, (0, 0.34, 1.50), (0.40, 0.38, 0.36)), 0.14)

    def bc(v, n):
        c = mix(flat("#ffc928", v), S.lin("#fff0a0"), 0.75 * S.ss(0.1, 0.8, v[:, 1]) * S.ss(1.5, 0.7, v[:, 2]))
        return mix(c, S.lin("#f0a018"), 0.5 * S.ss(0.2, -0.9, v[:, 1])), 0.8 + 0.35 * S.ss(0.0, -0.8, v[:, 1])
    root = part("Body", body, (-1, -1.4, 0.1), (1, 1.1, 2.0), bc)
    M = (0, 0.92, 1.76)

    def head(p):
        q = S.mirror(p)
        d = S.smin(S.ell(q, (0, 0.40, 2.04), (0.61, 0.57, 0.55)), S.ell(q, (0.32, 0.60, 1.88), (0.28, 0.27, 0.26)), 0.14)
        for a, b in (((0, 0.34, 2.52), (0.0, 0.16, 2.90)), ((0.07, 0.36, 2.52), (0.18, 0.30, 2.80))):
            d = S.smin(d, S.cap(q, a, b, 0.085, 0.03), 0.07)
        return S.smax(d, -S.ell(q, M, (0.30, 0.36, 0.17)), 0.05)

    def hc(v, n):
        c = mix(flat("#ffd030", v), S.lin("#fff2ac"), 0.7 * S.ss(0.62, 0.95, v[:, 1]) + 0.3 * S.ss(2.0, 1.7, v[:, 2]))
        ins = S.ss(1.12, 1.03, np.linalg.norm((v - M) / [0.30, 0.36, 0.17], axis=1))
        c = mix(c, mix(flat("#c83848", v), S.lin("#30060c"), S.ss(0.85, 0.62, v[:, 1])), ins)
        near = S.ss(0.10, 0.20, np.maximum(np.abs(v[:, 0]) - 0.30, np.abs(v[:, 2] - 1.86) - 0.12) + 0.10 + 0.6 * S.ss(0.9, 0.7, v[:, 1]))
        return c, (1 - ins) * np.clip(near, 0.15, 1) * (0.85 + 0.5 * S.ss(2.45, 2.7, v[:, 2]))
    hd = part("Head", head, (-1, -0.3, 1.3), (1, 1.2, 3.05), hc, parent=root, origin=(0, 0.25, 1.55))
    ob = S.lin("#ff8a1c")

    def beak(p):                                                                    # broad spoon, rim curls up at the corners
        q = S.mirror(p).copy()
        q[..., 2] = q[..., 2] - 0.20 * q[..., 0] ** 1.5 - 0.10 * S.ss(1.0, 1.5, q[..., 1])
        d = S.smin(S.ell(q, (0, 1.06, 1.88), (0.40, 0.44, 0.12)), S.ell(q, (0, 0.86, 1.98), (0.24, 0.30, 0.17)), 0.12)
        d = S.smax(d, 1.815 - q[..., 2], 0.03)
        d = S.smax(d, -S.ell(q, (0, 1.02, 1.79), (0.31, 0.36, 0.09)), 0.02)
        return S.smax(d, -S.ell(q, (0.10, 1.12, 2.06), (0.035, 0.065, 0.05)), 0.02)

    def beakc(v, n):
        c = mix(np.tile(ob, (len(v), 1)), S.lin("#ffb63c"), S.ss(0.9, 1.45, v[:, 1]))
        return mix(c, S.lin("#d84848"), S.ss(-0.2, -0.6, n[:, 2]) * S.ss(0.38, 0.30, np.abs(v[:, 0]))), 0
    part("Beak", beak, (-0.6, 0.4, 1.6), (0.6, 1.7, 2.35), beakc, 0.022, "gloss", 0.004, parent=hd, origin=(0, 0.72, 1.86))

    def jaw(p):
        q = S.mirror(p).copy()
        q[..., 2] = q[..., 2] - 0.20 * q[..., 0] ** 1.5 - 0.08 * S.ss(1.0, 1.5, q[..., 1])
        d = S.smax(S.ell(q, (0, 1.00, 1.78), (0.355, 0.42, 0.12)), q[..., 2] - 1.80, 0.03)
        d = S.smax(d, -S.ell(q, (0, 0.98, 1.82), (0.28, 0.36, 0.09)), 0.02)
        return S.smin(d, S.ell(q, (0, 0.98, 1.755), (0.17, 0.30, 0.045)), 0.02)

    def jc(v, n):
        c = np.tile(S.lin("#f07a14"), (len(v), 1))
        ins = S.ss(0.29, 0.25, np.hypot(v[:, 0], (v[:, 1] - 0.98) * 0.78)) * S.ss(0.0, 0.4, n[:, 2])
        return mix(c, S.lin("#e85868"), ins), 0
    part("Jaw", jaw, (-0.55, 0.4, 1.5), (0.55, 1.6, 2.0), jc, 0.022, "gloss", 0.004, parent=hd, origin=(0, 0.66, 1.80))

    def wing(p):
        d = S.ell(p, (0.74, -0.02, 1.08), (0.13, 0.44, 0.30))
        for k in range(3):
            d = S.smin(d, S.cap(p, (0.76, -0.25, 1.14 - 0.12 * k), (0.84, -0.74 + 0.08 * k, 1.12 - 0.15 * k), 0.10, 0.045), 0.07)
        return d
    part("WingL", wing, (0.4, -1.0, 0.6), (1.1, 0.6, 1.6), lambda v, n: (mix(flat("#ffc21e", v), S.lin("#f09a14"), S.ss(-0.1, -0.7, v[:, 1])), 0.55), parent=root, origin=(0.64, 0.24, 1.22))

    def leg(p):
        d = S.cap(p, (0.32, 0.0, 0.50), (0.32, 0.0, 0.10), 0.10, 0.075)
        for a in (-0.55, 0, 0.55):
            d = S.smin(d, S.cap(p, (0.32, -0.02, 0.06), (0.32 + 0.44 * np.sin(a), 0.46 * np.cos(a), 0.045), 0.065, 0.055), 0.03)
        web = S.smax(np.hypot(p[..., 0] - 0.32, p[..., 1] + 0.02) - 0.40, np.abs(p[..., 2] - 0.04) - 0.02, 0.02)
        return S.smin(d, S.smax(web, np.abs(p[..., 0] - 0.32) - 0.55 * p[..., 1] - 0.03, 0.03), 0.03)
    part("LegL", leg, (-0.1, -0.3, -0.05), (0.8, 0.7, 0.7), lambda v, n: (np.tile(ob, (len(v), 1)), 0), 0.026, "gloss", 0.006, parent=root, origin=(0.32, 0.0, 0.50))
    save("duck")


def mammal(kind):
    L.reset()
    A, B, C_, IN = {"bunny": ("#f6ece4", "#ffffff", "#e8c8bc", "#f4a0a8"), "kitten": ("#f0943c", "#fff2dc", "#b8541c", "#f0a090"), "hamster": ("#d89858", "#fff4e4", "#a8683a", "#f0a8a0")}[kind]
    a, b, c3, pink = S.lin(A), S.lin(B), S.lin(C_), S.lin(IN)
    wide = {"bunny": 1.0, "kitten": 0.88, "hamster": 1.22}[kind]
    hz = {"bunny": 1.66, "kitten": 1.62, "hamster": 1.40}[kind]
    hr = {"bunny": (0.54, 0.52, 0.49), "kitten": (0.64, 0.55, 0.53), "hamster": (0.62, 0.56, 0.52)}[kind]

    def body(p):
        q = S.mirror(p)
        d = S.smin(S.ell(q, (0, -0.10, 0.76), (0.55 * wide, 0.58 * wide, 0.68)), S.ell(q, (0.38 * wide, -0.12, 0.40), (0.31, 0.46, 0.37)), 0.12)
        d = S.smin(d, S.ell(q, (0, 0.12, hz - 0.45), (0.40, 0.38, 0.34)), 0.15)
        if kind == "kitten":
            t = [(0, -0.6, 0.3), (0.35, -1.05, 0.35), (0.75, -1.15, 0.75), (0.80, -1.05, 1.25), (0.60, -0.95, 1.55)]
            for u, w in zip(t, t[1:]):
                d = S.smin(d, S.cap(p, u, w, 0.135), 0.05)
        else:
            d = S.smin(d, S.ell(q, (0, -0.72, 0.45), (0.22, 0.20, 0.21) if kind == "bunny" else (0.09, 0.12, 0.09)), 0.05)
        return S.smin(d, S.ell(q, (0.33 * wide, 0.42, 0.13), (0.18, 0.40 if kind == "bunny" else 0.26, 0.14)), 0.05)

    def pattern(v, belly):
        c = np.tile(a, (len(v), 1))
        if kind == "kitten":
            st = np.sin(v[:, 2] * 15 + 1.6 * np.abs(v[:, 0]) * 4 + 1.5 * v[:, 1] + 0.8 * S.noise3(v, 3, 2))
            c = mix(c, c3, 0.8 * S.ss(0.25, 0.65, st) * S.ss(0.10, 0.28, np.abs(v[:, 0]) + 0.5 * S.ss(0.2, -0.1, v[:, 1])))
        if kind == "hamster":
            c = mix(c, c3, 0.8 * S.ss(0.25, 0.05, np.abs(v[:, 0])) * S.ss(0.1, -0.2, v[:, 1]))
        if kind == "bunny":
            c = mix(c, c3, 0.45 * S.ss(-0.1, 0.6, S.noise3(v, 1.6, 4)))
        return mix(c, b, belly)
    root = part("Body", body, (-1.2, -1.45, -0.05), (1.2, 1.0, 1.9), lambda v, n: (pattern(v, S.ss(0.36, 0.2, np.hypot(v[:, 0], 0.55 * (v[:, 2] - 0.75))) * S.ss(0.05, 0.3, v[:, 1])), 0.45 + 0.55 * S.ss(0.08, 0.35, v[:, 2])))

    def head(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 0.20, hz), hr)
        ck = {"bunny": (0.30, 0.44, 0.25), "kitten": (0.36, 0.42, 0.24), "hamster": (0.42, 0.36, 0.34)}[kind]
        d = S.smin(d, S.ell(q, (ck[0], ck[1], hz - 0.20), (ck[2],) * 3), 0.12)
        d = S.smin(d, S.ell(q, (0.09, 0.66, hz - 0.14), (0.14, 0.13, 0.115)), 0.06)
        if kind == "kitten":
            u = q - [0.38, 0.14, hz + 0.40]
            ear = np.maximum(np.abs(u[..., 1]) - 0.10 + 0.10 * u[..., 2], np.maximum(np.abs(u[..., 0] - 0.25 * u[..., 2]) * 0.9 + 0.5 * u[..., 2] - 0.24, -u[..., 2] - 0.25))
            d = S.smin(d, S.smax(ear, -S.ell(q, (0.44, 0.28, hz + 0.48), (0.13, 0.10, 0.18)), 0.03), 0.07)
        if kind == "hamster":
            d = S.smin(d, S.smax(S.ell(q, (0.42, 0.08, hz + 0.46), (0.19, 0.08, 0.19)), -S.ell(q, (0.43, 0.17, hz + 0.47), (0.12, 0.06, 0.12)), 0.03), 0.05)
        return S.smin(d, S.ell(q, (0, 0.775, hz - 0.055), (0.065, 0.04, 0.045)), 0.01)

    def hc(v, n):
        s = np.abs(v[:, 0])
        muzzle = S.ss(0.34, 0.20, np.hypot(s, 1.1 * (v[:, 2] - hz + 0.20))) * S.ss(0.3, 0.5, v[:, 1])
        c = pattern(v, muzzle)
        if kind == "hamster":
            c = mix(c, b, S.ss(0.2, 0.32, s) * S.ss(0.0, -0.2, v[:, 2] - hz))
        nose = S.ss(0.075, 0.055, np.hypot(s, 1.3 * (v[:, 2] - hz + 0.055))) * S.ss(0.74, 0.78, v[:, 1])
        ein = S.ss(0.0, 0.03, v[:, 2] - hz - 0.38) * S.ss(0.10, 0.2, v[:, 1]) * S.ss(0.17, 0.11, np.abs(s - 0.44)) * (kind != "bunny")
        return mix(mix(c, S.lin("#e05868"), nose), pink, ein), (1 - nose) * (1 - 0.8 * ein) * (0.45 + 0.4 * S.ss(0.6, 0.2, v[:, 1]))
    hd = part("Head", head, (-1.1, -0.6, hz - 0.7), (1.1, 1.0, hz + 1.1), hc, 0.032, parent=root, origin=(0, 0.10, hz - 0.35))
    if kind == "bunny":
        part("EarL", lambda p: S.smax(S.smin(S.ell(p, (0.27, 0.08, 2.62), (0.17, 0.085, 0.62)), S.cap(p, (0.20, 0.10, 2.02), (0.24, 0.09, 2.3), 0.11, 0.12), 0.08), -S.ell(p, (0.28, 0.18, 2.66), (0.095, 0.07, 0.46)), 0.03),
             (0, -0.3, 1.8), (0.6, 0.4, 3.4), lambda v, n: (mix(np.tile(b, (len(v), 1)), pink, S.ss(0.10, 0.13, v[:, 1]) * S.ss(0.10, 0.06, np.abs(v[:, 0] - 0.28)) * S.ss(0.52, 0.42, np.abs(v[:, 2] - 2.66))), 0.4), 0.03, parent=hd, origin=(0.20, 0.09, 2.04))
    sh, el, pw = (0.36 * wide, 0.16, hz - 0.62), (0.47 * wide, 0.40, 0.72), (0.38 * wide, 0.72, 0.62)
    part("ArmL", lambda p: S.smin(S.smin(S.cap(p, sh, el, 0.16, 0.13), S.cap(p, el, pw, 0.13, 0.12), 0.06), S.ell(p, (pw[0], pw[1] + 0.05, pw[2]), (0.145, 0.16, 0.125)), 0.05), (-0.1, -0.2, 0.3), (1.0, 1.1, 1.5),
         lambda v, n: (pattern(v, S.ss(0.62, 0.70, v[:, 1])), 0.5), parent=root, origin=sh)
    save(kind)


def bunny(): mammal("bunny")
def kitten(): mammal("kitten")
def hamster(): mammal("hamster")


def fish():
    """The neighbour's goldfish: a bus with lips."""
    L.reset()

    def body(p):
        q = S.mirror(p)
        d = S.ell(q, (0, 0.0, 1.0), (0.62, 1.12, 0.82))
        d = S.smin(d, S.cap(q, (0, -0.7, 1.05), (0, -1.55, 1.15), 0.42, 0.16), 0.25)
        d = S.smin(d, S.ell(q, (0.42, 0.62, 1.22), (0.22, 0.26, 0.26)), 0.10)                 # eye sockets
        x, y, z = q[..., 0], q[..., 1] - 1.12, q[..., 2] - 0.90
        d = S.smin(d, np.hypot(np.hypot(x / 1.05, z) - 0.34, y) - 0.115, 0.08)                 # lips
        return S.smax(d, -S.cap(q, (0, 1.4, 0.90), (0, 0.35, 0.95), 0.27, 0.34), 0.05)

    def bc(v, n):
        c = mix(flat("#ff7a14", v), S.lin("#ffd890"), S.ss(0.75, 0.30, v[:, 2]))
        c = mix(c, S.lin("#e8480c"), S.ss(1.35, 1.75, v[:, 2]))
        r = np.hypot(v[:, 0], v[:, 2] - 0.90)
        c = mix(c, S.lin("#ff9c6c"), S.ss(1.02, 1.10, v[:, 1]) * S.ss(0.5, 0.44, r))
        ins = S.ss(0.34, 0.29, r) * S.ss(0.3, 0.4, v[:, 1])
        return mix(c, mix(flat("#a02030", v), S.lin("#20040a"), S.ss(1.0, 0.6, v[:, 1])), ins), 0

    part("Body", body, (-1, -1.9, 0), (1, 1.5, 2.1), bc, 0.030, "scale", size=lambda v: 0.02 + 0.15 * S.ss(0.75, 0.35, v[:, 1]) * S.ss(-1.6, -1.0, v[:, 1]))
    save("fish")


def snail():
    """Grandpa's snail. It has time."""
    L.reset()

    def body(p):
        q = S.mirror(p)
        d = S.smin(S.cap(q, (0, -1.5, 0.10), (0, 1.0, 0.22), 0.10, 0.30), S.cap(q, (0, 0.8, 0.30), (0, 1.40, 0.98), 0.32, 0.30), 0.22)
        d = S.smin(d, S.ell(q, (0, 1.52, 1.12), (0.40, 0.38, 0.36)), 0.14)
        d = S.smin(d, S.smax(np.hypot(q[..., 0] / 0.52, (q[..., 1] + 0.1) / 1.6) * 0.5 - 0.5, np.abs(q[..., 2] - 0.07) - 0.06, 0.05), 0.12)
        d = S.smin(d, S.cap(q, (0.24, 1.75, 0.98), (0.34, 2.0, 0.90), 0.075, 0.055), 0.05)
        return S.smax(d, -q[..., 2], 0.04)

    def bc(v, n):
        c = mix(flat("#c8d070", v), S.lin("#8a9a4a"), S.ss(0.3, 0.1, v[:, 2]) + 0.4 * S.ss(0.0, 0.5, S.noise3(v, 3, 8)))
        return mix(c, S.lin("#f0e8b0"), S.ss(1.55, 1.85, v[:, 1])), 0
    part("Body", body, (-1, -2.0, -0.05), (1, 2.3, 1.7), bc, 0.032, "slime", size=lambda v: 0.05 + 0.03 * S.ss(1.2, 0.2, v[:, 1]))
    save("snail")


if __name__ == "__main__":
    for w in sys.argv[1:] or ["duck", "bunny", "kitten", "hamster", "fish", "snail"]:
        globals()[w]()
