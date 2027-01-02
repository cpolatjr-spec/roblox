"""The rest of "Every Kid Gets a DEMON": the whale, the townspeople (streetwear), the priest, Theo without his jacket, his jacket on the small demon, the town's church.
Run: .venv/bin/python blender/build_blood_extras.py [whale theoC crowdM crowdF crowdK priest jacket]"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import sculpt as S  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import build_blood_cast as BC  # noqa: E402
import build_blood_outfits as O  # noqa: E402
import build_blood_demons as D  # noqa: E402
from build_demon_beasts import A, U, cap, ell, flat, mix, part, smax, smin, ss  # noqa: E402
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
OUT = BC.OUT
lin = S.lin


def whale():
    """12 long (nose at +f 5.4, tail at -f 6.6), dark, old, scarred; blue light in the grooves. Alpha = light."""
    hide, horn, tooth = D.mats()

    def body(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        u = np.clip((f + 6.0) / 11.4, 0, 1)
        r = 0.16 + 1.30 * np.sin(PI * np.clip(u, 0, 1) ** 0.72 * 0.93) ** 0.9 * ss(0.0, 0.5, u) ** 0.5
        zc = 0.25 * ss(0.5, 0.0, u) + 0.05
        d = np.sqrt((s / 0.98) ** 2 + ((z - zc) / 0.92) ** 2) - r
        d = smax(d, f - 5.15, 0.9) * 0.8
        d = smin(d, ell(q, (0, 4.1, -0.25), (0.98, 1.25, 0.78)), 0.35)                                            # heavy jaw
        gr = np.abs(np.sin(s * 11.0)) ** 0.6
        d = d + 0.055 * (1 - gr) * ss(-0.15, -0.55, z) * ss(-1.6, 0.4, f)                                          # throat grooves
        ml = -0.10 + 0.20 * ss(5.2, 2.6, f) - 0.25 * ss(3.1, 2.4, f)
        d = smax(d, -np.maximum(np.abs(z - ml) - 0.030, 2.35 - f), 0.05)                                           # mouth line
        d = smin(d, smax(np.hypot((f + 3.1) * 0.9, (z - 0.95)) - 0.55, np.abs(s) - 0.07, 0.05), 0.15)                # back fin
        d = smin(d, cap(q, (0.66, 2.3, 0.33), (0.86, 2.15, 0.33), 0.20, 0.10), 0.12)                                 # brow
        return d

    def cb(v, n):
        q = S.mirror(v)
        c = mix(flat("#1e2c3a", v), lin("#0c141e"), ss(-0.2, 0.6, S.noise3(v, 1.1, 3)))
        c = mix(c, lin("#5a7080"), ss(-0.1, -0.7, v[:, 2]) * 0.55)
        g = (1 - np.abs(np.sin(q[:, 0] * 11.0)) ** 0.6) * ss(-0.2, -0.55, v[:, 2]) * ss(-1.6, 0.4, v[:, 1])
        sc = np.zeros(len(v))
        r = np.random.default_rng(5)
        for _ in range(26):                                                                                        # old scars
            a = A([r.choice([-1, 1]) * r.uniform(0.5, 1.3), r.uniform(-3, 4.4), r.uniform(-0.3, 1.1)])
            d_ = r.normal(0, 1, 3); d_ /= np.linalg.norm(d_); ln = r.uniform(0.3, 1.0)
            t = np.clip((v - a) @ d_, -ln, ln)
            sc = np.maximum(sc, ss(0.055, 0.015, np.linalg.norm(v - a - t[:, None] * d_, axis=1)))
        c = mix(c, lin("#9ab0bc"), sc * 0.7)
        bn = ss(0.42, 0.62, S.noise3(v, 4.5, 11)) * ss(0.2, 0.7, v[:, 2])
        c = mix(c, lin("#8a8a78"), bn * 0.6)                                                                         # barnacles
        st = ss(0.66, 0.78, S.noise3(v, 6.0, 9)) * ss(0.2, -0.1, np.abs(v[:, 2] - 0.15) - 0.35)
        return c, np.clip(g * 0.9 + st * 1.0, 0, 1)
    B = part("Body", body, (-1.9, -6.5, -1.9), (1.9, 5.9, 2.0), hide, cb, res=0.045, rough=0.012, origin=(0, 0, 0))
    D.lights("Eye", [(0.98 * s, 2.55, 0.12) for s in (1, -1)], 0.085, "#9fe8ff", B, (0, 0, 0))
    for s, nm in ((1, "L"), (-1, "R")):
        M = A([s, 1, 1])

        def fin(p):
            q = p * M
            u = np.clip((q[..., 0] - 0.8) / 2.7, 0, 1)
            c = 1.5 - 1.5 * u ** 1.3
            w = 0.52 * (1 - 0.72 * u) + 0.03 * np.sin(u * 30)
            return np.maximum(np.sqrt(np.maximum(0, np.abs(q[..., 1] - c) - w * 0.6) ** 2 + ((q[..., 2] + 0.45 + 0.35 * u) * 1.6) ** 2) - 0.13 * (1.3 - u), np.maximum(0.7 - q[..., 0], q[..., 0] - 3.5)) * 0.7
        x0, x1 = D.sgn(s, 0.6, 3.7)
        part("Fin" + nm, fin, (x0, -0.9, -1.2), (x1, 2.4, 0.1), hide, lambda v, n: (mix(flat("#1e2c3a", v), lin("#6a8090"), ss(0.3, -0.6, n[:, 2]) * 0.6), 0.9 * ss(0.5, 0.7, S.noise3(v, 5.0, 4))), res=0.032, rough=0.008, parent=B, origin=(0.95 * s, 1.5, -0.45))

    def tail(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        u = np.clip(s / 2.3, 0, 1)
        c = -6.3 - 0.55 * u ** 1.6 + 0.10 * np.exp(-(s / 0.15) ** 2) * 3
        w = 0.58 * (1 - u) ** 0.6 + 0.04
        d = np.sqrt(np.maximum(0, np.abs(f - c) - w * 0.7) ** 2 + ((z - 0.27) * 1.8) ** 2) - 0.10 * (1.35 - u)
        return smin(np.maximum(d, s - 2.35) * 0.7, cap(q, (0, -5.3, 0.27), (0, -6.2, 0.27), 0.24, 0.14), 0.15)
    part("Tail", tail, (-2.6, -7.5, -0.2), (2.6, -5.2, 0.75), hide, lambda v, n: (mix(flat("#1e2c3a", v), lin("#0c141e"), ss(-0.2, 0.6, S.noise3(v, 2, 3))), 0.8 * ss(0.55, 0.7, S.noise3(v, 5.0, 4))), res=0.032, rough=0.008, parent=B, origin=(0, -5.6, 0.27))
    D.save("whale")


def jacket():
    """Theo's jacket hanging round the small demon: in the demon's own space (shoulders at z 2.7), much too big for him."""
    L.reset()
    b = L.Builder([])
    bk, ye, zi = m("canvas", "#1a1a20", 0.7), m("canvas", "#e0a418", 0.7), m("metal", "#c0c4cc", 0.3, 1.0)

    def sh(v0, v1, off=0.0):
        def f(u, v):
            v = v0 + (v1 - v0) * v
            a = -PI + 0.22 + (2 * PI - 0.44) * u + PI
            a = 0.16 + (2 * PI - 0.32) * u
            r = (0.30 + 0.34 * min(1, v * 3.2) + 0.10 * v + off) * (1 + 0.05 * v * math.sin(a * 8))
            return (math.sin(a) * r * 1.10, -math.cos(a) * r * 0.86 + 0.0, 2.92 - 0.10 * min(1, v * 3.2) - 1.62 * max(0, v - 0.06))
        return f
    F.sheet(b, sh(0, 1), 60, 20, bk, None, th=0.05)
    F.sheet(b, sh(0.10, 0.44, 0.025), 60, 8, ye, None, th=0.04)
    F.sheet(b, sh(0.93, 1.0, 0.03), 60, 2, m("knit", "#101014", 0.95), None, th=0.07)
    for s in (1, -1):
        O.line(b, [(s * 0.62, 0.02, 2.66), (s * 0.84, 0.0, 2.2), (s * 0.82, -0.12, 1.72), (s * 0.78, -0.16, 1.40)], lambda u: 0.20 - 0.03 * u, bk, None, seg=12)
        O.line(b, [(s * 0.63, 0.02, 2.64), (s * 0.79, 0.0, 2.34)], 0.212, ye, None, seg=12)
        O.line(b, [(s * 0.11, -0.58, 2.62), (s * 0.12, -0.72, 2.0), (s * 0.13, -0.74, 1.36)], 0.025, zi, None)
    t = np.linspace(0, 2 * PI, 40)
    O.line(b, np.stack([np.sin(t) * 0.38, -np.cos(t) * 0.33 + 0.05, 2.90 + 0.06 * -np.cos(t)], -1), 0.11, bk, None, seg=10)
    b.sphere((0, 0.42, 2.72), 0.34, bk, None, scale=(1.2, 0.6, 0.8), seg=20)
    b.to_object("Jacket")
    L.export_glb(os.path.join(OUT, "kd_jacket.glb"))
    print("exported jacket")


def theoC(b, skin, rig):
    """Theo after he gave his jacket away: a grey T-shirt, the same trousers and shoes."""
    g = m("cloth", "#9a9ca4", 0.9)
    b.box((0, 0, 3.02), (2.02, 1.04, 1.96), g, "Torso", bevel=0.10, seg=4); C.folds(b, g, "Torso", 0, (2.3, 2.46), 1.5, y=-0.51)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 3.0), (0.96, 0.96, 1.9), skin, arm, bevel=0.1); b.box((1.5 * s, 0, 3.60), (1.08, 1.09, 0.82), g, arm, bevel=0.10)
    O.cargos(b, "#2a2a30"); O.hitops(b, "#e8e4d8", "#e0a418")


def crowdM(b, skin, rig):
    O.panel(b, ("#3a4658", "#7a3a34")); O.cargos(b, "#3a342c", straps=False); O.hitops(b, "#4a3a30"); C.hands(b, skin)


def crowdF(b, skin, rig):
    c = m("canvas", "#6a5a7a", 0.9)
    b.box((0, 0, 3.0), (1.98, 1.02, 2.0), c, "Torso", bevel=0.12, seg=4); O.arms(b, "#6a5a7a", "canvas"); O.scarfflow(b, "#b8a080", ln=1.2)
    BC.longcoat(b, "#6a5a7a", "#3a3040", z1=0.95, flare=0.2, op=0.05); C.trousers(b, "#2a2a34", "denim"); C.boots(b, "#3a2a24", top=0.9); C.hands(b, skin)


def crowdK(b, skin, rig):
    C.hoodie(b, skin, main="#8a3a3a", pants="#33363e", shoe="#d8d0c0", accent="#d8c8a0")


def priest(b, skin, rig):
    """The priest of the old church: a long black hooded robe, a dark red stole, an iron chain with a key."""
    bk = m("cloth", "#17151a", 0.9)
    b.box((0, 0, 3.0), (2.06, 1.14, 2.0), bk, "Torso", bevel=0.12, seg=4); O.arms(b, "#17151a")
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.42), (1.26, 1.28, 0.56), bk, arm, bevel=0.08)
        F.sheet(b, lambda u, v, s=s: (s * (0.30 + 0.16 * (1 - v)) + (u - 0.5) * 0.30, -0.64 - 0.05 * v, 3.95 - 2.5 * v), 4, 14, m("cloth", "#6a1018", 0.8), th=0.05)
    F.skirt(b, "#17151a", 2.16, 0.16, x=0.56, y=0.60, flare=0.34); C.hood(b, bk, m("canvas", "#2a1014", 0.9)); O.chain(b, [(-0.4, -0.62, 3.95), (0, -0.72, 3.1), (0.4, -0.62, 3.95)], m("metal", "#6a6a72", 0.4, 1.0)); C.boots(b, "#0e0c10"); C.hands(b, skin)


PEOPLE = {"theoC": (theoC, *O.HAIR["theo"]), "crowdM": (crowdM, "anime_crop", "#3a2a22", None, "#dcae88"), "crowdF": (crowdF, "anime_hime", "#4a3024", None, "#eabc98"), "crowdK": (crowdK, "anime_bob", "#2a2024", None, "#d8a47c"),
          "priest": (priest, "anime_crop", "#c8c8cc", None, "#e0b898")}


def main(names):
    for w in names or [*PEOPLE, "jacket", "whale"]:
        if w in PEOPLE:
            BC.CAST.clear(); O.CAST.clear(); O.CAST[w] = PEOPLE[w]
            L.reset(); rig = L.make_rig("CastRig"); b = L.Builder(L.BONES); fn, st, col, streak, sk = PEOPLE[w]; skin = L.mat("skin", sk, 0.55); fn(b, skin, rig)
            b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6)); H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#8a2420", 0.7)); C.finish(b, rig, "Outfit")
            L.export_glb(os.path.join(OUT, f"kq_{w}.glb")); print("extra:", w)
        else:
            globals()[w]()


if __name__ == "__main__":
    main(sys.argv[1:])
