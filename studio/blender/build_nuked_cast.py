"""The cast of "We Got NUKED... Now We Have Powers": a town that lived in a bunker for a year and sewed its clothes from curtains, carpets, road signs
and lab suits. Every power shows in the outfit AND in the hair.

Run: .venv/bin/python blender/build_nuked_cast.py [names]  -> assets/nk_<benny|jax|ruby|pim|plumber|prof>.glb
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
from clothes import SIDES, m  # noqa: E402

PI = math.pi
X90 = (PI / 2, 0, 0)
Y90 = (0, PI / 2, 0)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
BRASS, STEEL = "#d8a23c", "#9aa2aa"


# ---------- hair: every style is made for one power ----------
def anime_gust(h):
    """Benny: as if somebody just opened a door on a storm. Everything blows to one side in long blades, and one thick curl turns into a question mark."""
    line = H.hairline(0.40, 0.02, -0.42)
    h.cap(line, off=0.07)
    H.sides(h, 0.14, line, w=0.36, sw=0.35)
    for az, s0, up, ln, w in ((-1.9, 0.48, 0.35, 0.80, 0.54), (-1.3, 0.40, 0.75, 0.92, 0.56), (-0.7, 0.30, 1.05, 1.02, 0.56), (-0.1, 0.24, 1.15, 1.10, 0.56), (0.5, 0.30, 0.95, 1.16, 0.58), (1.1, 0.40, 0.62, 1.18, 0.58), (1.6, 0.50, 0.28, 1.08, 0.56),
                              (2.2, 0.50, 0.15, 0.98, 0.56), (2.8, 0.46, 0.25, 0.92, 0.56), (-2.6, 0.46, 0.25, 0.80, 0.54), (2.4, 0.22, 0.85, 1.12, 0.58), (-2.4, 0.20, 0.95, 0.96, 0.56)):
        h.spike(az, s0, H.rad(az, up) + [1.15, -0.25, 0], ln, w, bend=(0.55, -0.10, 0.20), th=w * 0.50)
    h.streak(lambda: [h.spike(0.2, 0.18, [0.95, 0.35, 0.75], 1.20, 0.34, bend=(0.55, 0, 0.15), th=0.22), h.spike(1.3, 0.46, [1.2, 0.2, 0.25], 1.10, 0.28, bend=(0.4, 0, 0.35), th=0.2)])
    t = np.linspace(0, 1, 40)                                                       # the curl
    a = 0.4 + t * 5.2
    r = 0.40 * (1 - 0.62 * t)
    h.lock(np.stack([-0.18 - 0.05 + r * np.cos(a) * -1, np.full(40, 0.14), H.HH + 0.55 + r * np.sin(a) * 1.0 - 0.34 * (1 - t) ** 5], -1), 0.24, th=0.20, full=0.15, root=0.9, tip=0.25, n=44, centre=(-0.2, -2.0, 1.1), shade=0.9)
    h.bangs(((-0.9, -0.60, 0.08, 0.34), (-0.6, -0.18, 0.18, 0.36), (-0.25, 0.26, 0.12, 0.36), (0.1, 0.68, 0.19, 0.36), (0.4, 1.06, 0.02, 0.36), (0.7, 1.42, -0.22, 0.34)), off=0.13)


def anime_firework(h):
    """Jax: a firework that just went off. Long thin needles in every direction with gold ones between them, shaved short at the sides."""
    line = H.hairline(0.44, 0.06, -0.30)
    h.cap(line, off=0.05)
    H.sides(h, 0.18, line, w=0.30, sw=0.05)
    n = 0
    for up, cnt, s0, ln in ((0.10, 9, 0.52, 0.80), (0.60, 9, 0.42, 1.05), (1.35, 7, 0.26, 1.22), (3.2, 4, 0.10, 1.30)):
        for i in range(cnt):
            az = (0.55 + (2 * PI - 1.1) * i / (cnt - 1)) if up < 1 else 2 * PI * (i + 0.5) / cnt
            az = az - 2 * PI if az > PI else az
            n += 1
            l_ = ln * (1.12 if n % 2 else 0.84)
            f = lambda az=az, s0=s0, up=up, l_=l_, g=n % 3 == 0: h.spike(az, s0, H.rad(az, up), l_, 0.25 if g else 0.40, bend=(0, 0, 0.10), th=0.18 if g else 0.30)
            h.streak(f) if n % 3 == 0 else f()
    h.bangs(((-0.3, -0.80, 0.20, 0.28), (-0.1, -0.34, 0.27, 0.28), (0.25, 0.42, 0.26, 0.28), (0.4, 0.86, 0.16, 0.28)))
    h.streak(lambda: h.bangs(((0.0, 0.04, 0.10, 0.24),), off=0.13))


def anime_umbrella(h):
    """Ruby: a dome like an open umbrella: ribs from the crown to a wide rim that ends in points, and two long curled locks like umbrella handles."""
    line = H.hairline(0.38, -0.15, -0.45)
    h.cap(line, off=0.08)
    t = np.linspace(0, 1, 22)
    for i in range(18):
        az = -PI + 2 * PI * (i + 0.5) / 18
        k = 0.55 if abs(az) < 0.75 else 1.0
        zt = (0.14 if abs(az) < 0.75 else -0.20)
        p0 = np.array([0, 0, H.HH + 0.30])
        rr = 0.10 + (1.16 * k + 0.24) * np.sin(t * PI / 2) ** 0.9
        z = (H.HH + 0.30) - (H.HH + 0.30 - zt) * (t ** 2.1)
        q = np.stack([np.sin(az) * rr, np.cos(az) * rr * 0.94, z], -1)
        f = lambda q=q: h.lock(q, 0.50, th=0.13, root=0.25, full=0.72, tip=0.0, grooves=2, centre=(0, 0, -0.3))
        h.streak(f) if i % 3 == 0 else f()
    h.spike(0, 0.0, [0, 0, 1], 0.62, 0.17, th=0.17)
    for s in (1, -1):                                                                # handles: down to the chest, then a hook outwards
        u = np.linspace(0, 1, 40)
        a = np.clip((u - 0.62) / 0.38, 0, 1) * PI * 1.15
        x = s * (0.70 + 0.04 * np.sin(u * 6) + 0.22 * (1 - np.cos(a)))
        zz = np.where(u < 0.62, 0.05 - 1.35 * u / 0.62, -1.30 - 0.22 * np.sin(a))
        h.lock(np.stack([x, 0.52 + 0.30 * np.clip(u * 2, 0, 1), zz], -1), 0.28, th=0.20, full=0.15, root=0.8, tip=0.45, n=44, centre=(0, 0, -0.6))
    H.anime_bangs(h)


def anime_popup(h):
    """Mr. Pim: two thick slices of hair that pop up out of the middle parting like toast, and curls of steam over the ears."""
    line = H.hairline(0.46, -0.05, -0.42)
    h.cap(line, off=0.05)
    H.sides(h, 0.10, line, w=0.36, sw=0.10)
    for y, tall, tilt in ((0.24, 1.02, 0.10), (-0.22, 1.20, -0.16)):
        for i in range(7):                                                           # one slice = a row of square-tipped locks
            x = (i - 3) * 0.165
            top = tall - 0.16 * (abs(i - 3) == 3) + 0.07 * (abs(i - 3) == 2)
            h.lock([[x * 0.86, y, 0.48], [x, y + tilt * 0.3, 0.48 + top * 0.5], [x * 1.16, y + tilt, 0.48 + top]], 0.25, th=0.25, root=0.92, full=0.3, tip=0.86, grooves=2, centre=(0, y - 3, 0.6))
    t = np.linspace(0, 1, 40)
    for s in (1, -1):
        for k, (r0, zc) in enumerate(((0.30, 0.12), (0.22, -0.24))):
            a = -0.5 + t * 6.4
            r = r0 * (1 - 0.66 * t)
            h.lock(np.stack([s * (0.82 + r * np.sin(a) * 0.9 + 0.04), 0.02 - 0.05 * k + r * 0.5 * np.cos(a), zc + r * np.cos(a)], -1), 0.20, th=0.18, full=0.2, root=0.8, tip=0.3, n=44, centre=(0, 0, 0))


def anime_bigwave(h):
    """The plumber: one huge wave that rises at the back, rolls over his head and breaks at the front in points of foam."""
    line = H.hairline(0.42, 0.0, -0.40)
    h.cap(line, off=0.06)
    H.sides(h, 0.14, line, w=0.36, sw=0.20)
    t = np.linspace(0, 1, 40)
    for row, (dx, k) in enumerate(((-0.52, 0.80), (-0.35, 0.92), (-0.17, 1.02), (0.0, 1.08), (0.17, 1.02), (0.35, 0.92), (0.52, 0.80))):
        a = -2.2 + t * 4.9                                                           # a roll: back, up, over, down, in
        r = (0.80 - 0.50 * np.clip((t - 0.55) / 0.45, 0, 1)) * k
        cy, cz = 0.05, 0.72
        q = np.stack([np.full(40, dx) * (1 + 0.12 * np.sin(t * 3)), cy + r * np.sin(a) * 1.0, cz + r * np.cos(a) * 0.95], -1)
        h.lock(q, 0.29, th=0.24, full=0.12, root=0.85, tip=0.30, n=46, centre=(dx, cy, cz))
        if row % 2 == 0:
            h.streak(lambda dx=dx, k=k: [h.lock([[dx + 0.05 * j, 0.70 * k + 0.05, 1.02 * k + 0.05], [dx + 0.10 * j, 0.98 * k, 1.02], [dx + 0.16 * j, 1.16 * k, 0.86 + 0.06 * j]], 0.17, th=0.13, root=0.6, full=0.3, centre=(dx, 0, 0.5)) for j in (-1, 1)])
    for az in (2.3, 2.75, 3.14, -2.75, -2.3):
        h.spike(az, 0.52, H.rad(az, 0.10), 0.62, 0.48, bend=(0, -0.1, -0.35), th=0.26)
    for s in (1, -1):
        h.over(1.1 * s, 0.25, H.z_to_s(-0.42), 0.10, 0.05, sw=0.05 * s, lift=0.05, flick=0.12, w=0.26)


def anime_dino(h):
    """The professor: wild white lab hair that stands up in a row of big dinosaur plates, and side tufts like an owl."""
    line = H.hairline(0.48, -0.05, -0.50)
    h.cap(line, off=0.05)
    for s in (1, -1):
        for i in range(8):
            az = s * (1.15 + 1.75 * i / 7)
            h.spike(az, 0.60, H.rad(az, 0.28 - 0.35 * (i % 2)), 0.78 - 0.18 * (i % 2), 0.44, bend=(0.12 * s, 0, 0.38), th=0.28)
    for k, (f, hgt, w) in enumerate(((0.42, 0.62, 0.50), (0.18, 0.90, 0.62), (-0.10, 1.12, 0.70), (-0.38, 1.00, 0.66), (-0.62, 0.74, 0.56))):
        z = H.HH + 0.02 - (0.18 if f < -0.5 or f > 0.35 else 0)
        for x, lean in ((0.13, 0.20), (-0.13, -0.20)):
            fn = lambda x=x, lean=lean, f=f, hgt=hgt, w=w, z=z: h.lock([[x, f, z], [x + lean * 0.5, f - 0.05, z + hgt * 0.5], [x + lean, f - 0.16, z + hgt]], w, th=0.20, root=0.55, full=0.42, grooves=3, centre=(x - 3, f, z))
            h.streak(fn) if k % 2 else fn()


H.STYLES.update(anime_gust=anime_gust, anime_firework=anime_firework, anime_umbrella=anime_umbrella, anime_popup=anime_popup, anime_bigwave=anime_bigwave, anime_dino=anime_dino)


# ---------- gear ----------
def metal(c, r=0.35):
    return m("metal", c, r, 1.0)


def patch(b, p, s, col, bone="Torso", rot=0.0, y=-1, kind="cloth", thread="#f0e2c4"):
    b.box(p, (s[0], 0.05, s[1]), m(kind, col, 0.9), bone, bevel=0.02, rot=(0, rot, 0))
    th = m("cloth", thread, 0.8)
    c, q = math.cos(rot), math.sin(rot)
    for i in range(5):
        u = (i / 4 - 0.5) * 0.86
        for (x, z), r in (((u * s[0], s[1] * 0.46), 0), ((u * s[0], -s[1] * 0.46), 0), ((s[0] * 0.46, u * s[1]), PI / 2), ((-s[0] * 0.46, u * s[1]), PI / 2)):
            b.box((p[0] + x * c + z * q, p[1] + y * 0.03, p[2] - x * q + z * c), (0.075, 0.025, 0.022), th, bone, bevel=0.005, rot=(0, rot + r + 0.25, 0))


def bolts(b, pts, r=0.045, bone="Torso", y=-1, col=BRASS):
    for p in pts:
        b.sphere(p, r, metal(col), bone, scale=(1, 0.6, 1), seg=10)


def strap(b, pts, w, mt, bone="Torso"):
    Z.tube(b, pts, w, mt, bone, seg=8, flat=0.35)


def knob(b, p, r, bone="Torso", y=-1):
    """a round brass doorknob with its plate"""
    b.cyl((p[0], p[1], p[2]), r * 1.25, 0.05, metal("#a87a28"), bone, rot=X90, seg=26)
    b.cyl((p[0], p[1] + y * 0.07, p[2]), r * 0.42, 0.12, metal(BRASS), bone, rot=X90, seg=16)
    b.sphere((p[0], p[1] + y * 0.17, p[2]), r, metal(BRASS, 0.22), bone, scale=(1, 0.72, 1), seg=22)


def key(b, p, ln, bone="Torso", col=BRASS, tilt=0.0):
    t = np.linspace(0, 2 * PI, 20)
    mt = metal(col)
    Z.tube(b, np.stack([p[0] + np.cos(t) * 0.085, np.full(20, p[1]), p[2] + np.sin(t) * 0.085], -1), 0.024, mt, bone, seg=6)
    e = (p[0] + math.sin(tilt) * ln, p[1] - 0.01, p[2] - 0.085 - math.cos(tilt) * ln)
    Z.tube(b, [(p[0], p[1], p[2] - 0.085), e], 0.024, mt, bone, seg=6)
    for k in (0.0, 0.10):
        b.box((e[0] + 0.05, e[1], e[2] + k), (0.10, 0.03, 0.045), mt, bone, bevel=0.008)


def sleeves(b, mt, skin, z0=2.5, cuff=None, w=1.07, cz=None):
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, (4.0 + z0) / 2), (w, w, 4.0 - z0), mt, arm, bevel=0.14, seg=4)
        if z0 > 2.35:
            b.box((x, 0, (z0 + 2.25) / 2), (0.93, 0.93, z0 - 2.1), skin, arm, bevel=0.06)
        if cuff:
            b.box((x, 0, z0 + 0.06), (w + 0.08, w + 0.08, 0.20), cuff, arm, bevel=0.06)


def flowers(b, pts, r, cols, bone, y=-1):
    for i, p in enumerate(pts):
        Z.blossom(b, p, r, m("cloth", cols[i % len(cols)], 0.9), m("cloth", "#ffd24a", 0.9), bone, y=y, a0=i * 1.3)


# ---------- the cast ----------
def benny(b, skin, rig=None):
    """Benny, the doorman: an old hotel doorman's coat, much too big, red with brass; one half is mended with a flowery curtain. A door chain over the chest, a ring of keys,
    a real doorknob as a belt buckle, a welcome mat on his back, rolled trousers, odd boots."""
    red, dk, gold = m("canvas", "#b8342c", 0.95), m("canvas", "#7a1e1c", 0.95), metal(BRASS)
    cur, cream = m("canvas", "#2f7a70", 0.95), m("canvas", "#d0c09a", 0.95)
    b.box((0, 0, 3.0), (2.10, 1.14, 2.02), red, "Torso", bevel=0.10, seg=4)
    b.box((0.0, -0.585, 3.0), (0.62, 0.05, 1.96), cream, "Torso", bevel=0.02)
    for s in (1, -1):
        b.box((0.37 * s, -0.60, 3.0), (0.13, 0.07, 1.98), dk, "Torso", bevel=0.03)
        for k in range(4):
            b.cyl((0.56 * s, -0.60, 2.42 + 0.42 * k), 0.085, 0.07, gold, "Torso", rot=X90, seg=18)
            Z.tube(b, [(0.56 * s, -0.625, 2.42 + 0.42 * k), (0.28 * s, -0.645, 2.38 + 0.42 * k), (0, -0.650, 2.36 + 0.42 * k)], 0.030, gold, "Torso", seg=6)
    for y in (-1, 1):                                                                # the curtain half
        b.box((-0.80, 0.545 * y, 2.62), (0.52, 0.10, 1.22), cur, "Torso", bevel=0.03)
    b.box((-1.03, 0, 2.62), (0.09, 1.16, 1.22), cur, "Torso", bevel=0.03)
    flowers(b, [(-0.90, -0.61, 2.96), (-0.70, -0.61, 2.62), (-0.93, -0.61, 2.30)], 0.13, ("#ff9ab0", "#ffe2a0", "#ffb0c8"), "Torso")
    F.skirt(b, "#b8342c", 2.10, 0.95, x=0.57, y=0.59, flare=0.20, kind="canvas", gap=True)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.12, 1.12, 1.80), red if s > 0 else cur, arm, bevel=0.15, seg=4)
        b.box((x, 0, 2.38), (1.24, 1.24, 0.46), cream if s > 0 else m("canvas", "#ffd9a8", 0.95), arm, bevel=0.12, seg=4)
        for k in range(2):
            b.box((x, 0, 2.27 + 0.20 * k), (1.265, 1.265, 0.045), gold, arm, bevel=0.01)
        b.box((x, 0, 4.02), (1.04, 1.02, 0.12), gold, arm, bevel=0.05)               # epaulettes with a fringe
        for i in range(14):
            a = i / 13 * PI
            Z.tube(b, [(x + 0.54 * s * math.sin(a), -0.52 * math.cos(a), 4.00), (x + 0.60 * s * math.sin(a), -0.57 * math.cos(a), 3.80)], 0.036, gold, arm, seg=6)
        if s < 0:
            flowers(b, [(x - 0.22, -0.58, 3.55), (x + 0.22, -0.58, 3.20), (x - 0.18, -0.58, 2.86)], 0.15, ("#ffe2a0", "#ff9ab0", "#ffb0c8"), arm)
    t = np.linspace(0, 1, 17)                                                        # a door chain across the chest
    for i, u in enumerate(t):
        p = np.array([0.92 - 1.80 * u, -0.70, 3.66 - 0.55 * u - 0.28 * math.sin(PI * u)])
        a = np.linspace(0, 2 * PI, 12)
        Z.tube(b, np.stack([p[0] + np.cos(a) * 0.078, p[1] + (np.sin(a) * 0.05 if i % 2 else 0 * a), p[2] + np.sin(a) * (0.02 if i % 2 else 0.05)], -1), 0.021, metal("#c8ccd0"), "Torso", seg=6)
    b.box((0, 0, 2.16), (2.16, 1.20, 0.24), m("leather", "#3a2418", 0.5), "Torso", bevel=0.05)
    knob(b, (0, -0.64, 2.16), 0.17)
    a = np.linspace(0, 2 * PI, 24)
    Z.tube(b, np.stack([0.74 + np.cos(a) * 0.15, np.full(24, -0.68), 2.02 + np.sin(a) * 0.15], -1), 0.026, metal("#c8ccd0"), "Torso", seg=6)
    for i, (dx, ln, c) in enumerate(((-0.12, 0.30, BRASS), (-0.02, 0.42, "#c8ccd0"), (0.08, 0.34, "#c8743c"), (0.16, 0.26, BRASS))):
        key(b, (0.74 + dx, -0.72 - 0.015 * i, 1.84), ln, "Torso", c, 0.10 * (i - 1.5))
    b.box((0, 0.62, 3.05), (1.60, 0.10, 1.05), m("knit", "#9a6a34", 0.98), "Torso", bevel=0.03)   # the door mat he carries
    for i in range(18):
        for q in (1, -1):
            b.box((-0.76 + 0.09 * i, 0.64, 3.05 + 0.58 * q), (0.04, 0.05, 0.13), m("knit", "#6a4420", 0.98), "Torso", bevel=0.01)
    b.box((0, 0.685, 3.05), (1.20, 0.02, 0.10), m("knit", "#3a2414", 0.98), "Torso", bevel=0.01)
    b.sphere((0, 0.68, 3.05), 0.26, m("knit", "#3a2414", 0.98), "Torso", scale=(1, 0.12, 1), seg=18)
    C.scarf(b, "#f0b42c", "#2f5a8a", tail=1.0)
    C.trousers(b, "#3a4058", kind="canvas", z0=0.72, cuff="#5a6488", patch="#e08a3a")
    for s, _, leg in SIDES:
        c = "#e8b02c" if s > 0 else "#4a8a5a"
        b.box((0.5 * s, 0, 0.66), (0.86, 0.88, 0.5), m("knit", ("#f4ead0", "#d8584a")[s > 0], 0.95), leg, bevel=0.10)
        b.box((0.5 * s, -0.02, 0.36), (0.98, 1.06, 0.44), m("vinyl", c, 0.3), leg, bevel=0.15, seg=4)
        b.sphere((0.5 * s, -0.42, 0.26), 0.47, m("vinyl", c, 0.3), leg, scale=(1.02, 0.68, 0.62), seg=20)
        b.box((0.5 * s, -0.08, 0.06), (1.06, 1.30, 0.13), m("plain", "#c8bca0", 0.7), leg, bevel=0.04)
    C.hands(b, skin)


def jax(b, skin, rig=None):
    """Jax: a cropped fire-blanket jacket in silver with burnt edges, a harness full of rockets, fuses as laces, star-burst knees, one bare arm with a launcher made of a drain pipe."""
    sil, blk, hot, gold = m("vinyl", "#9aa0ac", 0.42), m("leather", "#1c1a22", 0.5), m("cloth", "#ff5a2a", 0.85), metal(BRASS)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), m("canvas", "#26222e", 0.95), "Torso", bevel=0.08)
    b.box((0, 0, 3.42), (2.16, 1.16, 1.18), sil, "Torso", bevel=0.12, seg=4)
    b.box((0, -0.585, 3.42), (0.46, 0.06, 1.14), hot, "Torso", bevel=0.02)
    for i in range(7):                                                               # quilted silver, burnt hem
        b.box((0, 0, 2.96 + 0.17 * i), (2.18, 1.18, 0.018), m("vinyl", "#8a8e98", 0.4), "Torso", bevel=0.004)
    for i in range(22):
        a = i / 22 * 2 * PI
        q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
        b.sphere((math.sin(a) * q * 1.07, -math.cos(a) * q * 0.57, 2.84 + 0.05 * (i % 3)), 0.10, m("plain", "#2a1a14", 0.95), "Torso", scale=(1.3, 0.5, 0.9), seg=8)
    for s in (1, -1):
        b.box((0.36 * s, -0.56, 4.02), (0.42, 0.42, 0.34), hot, "Torso", bevel=0.10, rot=(0.2, 0, -0.35 * s))  # popped collar
    b.box((0, 0.50, 4.06), (1.30, 0.20, 0.44), hot, "Torso", bevel=0.10)
    for k in range(5):                                                               # rockets on the chest strap
        u = k / 4
        x, z = -0.78 + 1.50 * u, 3.00 + 0.72 * u
        c = ("#ff3a3a", "#ffc02a", "#3aa0ff", "#5ad05a", "#ff6ad0")[k]
        b.cyl((x, -0.74, z), 0.105, 0.44, m("gloss", c, 0.35), "Torso", seg=18)
        b.cyl((x, -0.74, z + 0.30), 0.13, 0.18, m("gloss", "#f4f0e4", 0.35), "Torso", radius2=0.0, seg=18)
        for q in (-0.08, 0.08):
            b.cyl((x, -0.74, z + q), 0.11, 0.045, m("gloss", "#f4f0e4", 0.4), "Torso", seg=18)
        Z.tube(b, [(x, -0.74, z - 0.22), (x + 0.05, -0.78, z - 0.34), (x - 0.02, -0.76, z - 0.44)], 0.018, m("cloth", "#c8a870", 0.9), "Torso", seg=6)
        b.sphere((x - 0.02, -0.76, z - 0.46), 0.035, m("glow", "#ffb030", 0.3), "Torso", seg=8)
    strap(b, [(-1.0, -0.64, 2.90), (0.0, -0.665, 3.38), (1.0, -0.62, 3.88)], 0.13, blk)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        if s > 0:
            b.box((x, 0, 3.30), (1.08, 1.08, 1.44), sil, arm, bevel=0.15, seg=4)
            for i in range(7):
                b.box((x, 0, 2.72 + 0.18 * i), (1.10, 1.10, 0.018), m("vinyl", "#8a8e98", 0.4), arm, bevel=0.004)
            b.box((x, 0, 2.56), (1.15, 1.15, 0.24), hot, arm, bevel=0.07)
            b.box((x, 0, 2.30), (0.94, 0.94, 0.5), blk, arm, bevel=0.08)
        else:
            b.box((x, 0, 3.0), (0.94, 0.94, 1.9), skin, arm, bevel=0.08)
            b.box((x, 0, 3.76), (1.10, 1.10, 0.52), sil, arm, bevel=0.14, seg=4)
            b.box((x, 0, 3.48), (1.13, 1.13, 0.10), m("plain", "#2a1a14", 0.95), arm, bevel=0.03)
            b.box((x, 0, 2.55), (1.02, 1.02, 0.66), blk, arm, bevel=0.06)
            for k in range(3):                                                       # the launcher: three drain pipes
                b.cyl((x - 0.28 + 0.28 * k, -0.60, 2.62), 0.14, 0.82, metal("#b87a3c", 0.4), arm, seg=18)
                b.cyl((x - 0.28 + 0.28 * k, -0.60, 2.20), 0.165, 0.10, metal(BRASS), arm, seg=18)
                b.cyl((x - 0.28 + 0.28 * k, -0.60, 2.145), 0.10, 0.02, m("glow", "#ff7a2a", 0.4), arm, seg=16)
        b.box((0.5 * s, 0, 1.32), (1.02, 1.03, 1.36), m("canvas", "#26222e", 0.95), leg, bevel=0.08)
        C.star(b, (0.5 * s, -0.56, 1.28), 0.30, m("cloth", "#ffc02a", 0.85), leg)
        b.box((0.5 * s, 0, 1.0), (1.05, 1.06, 0.05), hot, leg, bevel=0.01)
    F.belt(b, blk, gold, z=2.16, h=0.22)
    C.boots(b, "#8a1c1c", trim="#ffc02a", top=0.92)
    C.hands(b, skin)


def ruby(b, skin, rig=None):
    """Ruby: a raincoat cape made of eight umbrella panels, see-through pink hem, tights with drops, book bag, big boots."""
    F.belt(b, m("leather", "#5a2440", 0.5), metal(BRASS), z=2.14, h=0.20, pouches=False)
    b.box((0, 0, 3.0), (2.0, 1.02, 2.0), m("knit", "#d4c2b4", 0.95), "Torso", bevel=0.10)
    C.ribs(b, m("knit", "#d4c2b4", 0.95), "Torso", 0, 2.14, 2.02, 1.04, 0.2, 24)
    sh = [m("vinyl", c, 0.25) for c in ("#ff5a92", "#e8a8bc")]
    nk = 8
    for i in range(nk):                                                              # the panels: each one sags between its two ribs
        a0, a1 = 2 * PI * i / nk, 2 * PI * (i + 1) / nk

        def panel(u, v, a0=a0, a1=a1):
            a = a0 + (a1 - a0) * u
            q = (abs(math.cos(a)) ** 3.2 + abs(math.sin(a)) ** 3.2) ** (-1 / 3.2)
            r = 0.55 + 0.62 * v ** 0.75
            sag = 0.16 * math.sin(PI * u) * v
            return (math.sin(a) * q * r * 1.72 * (0.62 + 0.38 * v), -math.cos(a) * q * (r * 0.92) * 0.98, 4.10 - 1.20 * v ** 1.5 + sag)
        F.sheet(b, panel, 12, 12, sh[i % 2], "Torso", th=0.035)
        P = [panel(0, v) for v in np.linspace(0, 1, 14)]
        Z.tube(b, [(x, y, z + 0.03) for x, y, z in P], 0.028, metal("#c8ccd0"), "Torso", seg=6)
        b.sphere(P[-1], 0.075, metal(BRASS), "Torso", seg=12)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 2.95), (0.98, 0.98, 1.9), m("knit", "#d4c2b4", 0.95), arm, bevel=0.12)
        for k in range(5):
            b.box((x, 0, 2.36 + 0.26 * k), (1.0, 1.0, 0.11), m("knit", "#ff5a92", 0.95), arm, bevel=0.03)
        b.box((0.5 * s, 0, 1.25), (0.96, 0.97, 1.5), m("knit", "#4a3a6a", 0.95), leg, bevel=0.08)
        for k in range(5):                                                           # drops
            px, pz = 0.5 * s + (-0.28 + 0.28 * (k % 3)), 1.78 - 0.20 * k
            b.sphere((px, -0.49, pz), 0.065, m("gloss", "#9ad8ff", 0.2), leg, scale=(1, 0.35, 1.3), seg=10)
        b.box((0.5 * s, 0, 0.62), (1.06, 1.08, 0.92), m("vinyl", "#ff5a92", 0.22), leg, bevel=0.14, seg=4)
        b.sphere((0.5 * s, -0.42, 0.27), 0.50, m("vinyl", "#ff5a92", 0.22), leg, scale=(1.04, 0.70, 0.62), seg=20)
        b.box((0.5 * s, 0, 1.06), (1.13, 1.15, 0.16), m("vinyl", "#e8a8bc", 0.25), leg, bevel=0.05)
        b.box((0.5 * s, -0.08, 0.06), (1.10, 1.34, 0.13), m("plain", "#c8bca0", 0.7), leg, bevel=0.04)
    F.skirt(b, "#4a3a6a", 2.12, 1.42, x=0.56, y=0.56, flare=0.22, kind="cloth", hem="#ff5a92")
    C.hands(b, skin)


def pim(b, skin, rig=None):
    """Mr. Pim: striped pyjamas, a dressing gown made of a checked kitchen cloth, two toast slots in his chest pocket, a napkin, egg slippers, a belt of butter knives."""
    pj, st = m("canvas", "#a8c8e0", 0.95), m("canvas", "#ccccc0", 0.95)
    gown, dk, cr = m("canvas", "#e8c23a", 0.95), m("canvas", "#c8742c", 0.95), m("canvas", "#d6c8a4", 0.95)
    b.box((0, 0, 3.0), (1.98, 1.0, 2.0), pj, "Torso", bevel=0.08)
    b.sphere((0, -0.34, 2.72), 0.78, pj, "Torso", scale=(1.02, 0.58, 0.95), seg=24)
    for k in range(5):
        b.box((-0.40 + 0.20 * k, -0.50, 3.45), (0.07, 0.03, 1.0), st, "Torso", bevel=0.01)
    for s, arm, leg in SIDES:
        b.box((0.80 * s, 0, 3.0), (0.56, 1.18, 2.06), gown, "Torso", bevel=0.10, seg=4)
        b.box((0.52 * s, -0.60, 3.42), (0.20, 0.10, 1.10), cr, "Torso", bevel=0.05, rot=(0, 0.20 * s, 0))
        x = 1.5 * s
        b.box((x, 0, 3.16), (1.12, 1.12, 1.68), gown, arm, bevel=0.15, seg=4)
        b.box((x, 0, 2.38), (1.20, 1.20, 0.26), cr, arm, bevel=0.07)
        b.box((x, 0, 2.18), (0.92, 0.92, 0.3), pj, arm, bevel=0.06)
        for y in (-1, 1):                                                            # checks
            for i in range(3):
                b.box((x - 0.34 + 0.34 * i, y * 0.565, 3.18), (0.09, 0.02, 1.50), dk, arm, bevel=0.005)
            for i in range(4):
                b.box((x, y * 0.568, 2.66 + 0.36 * i), (1.0, 0.02, 0.09), dk, arm, bevel=0.005)
        for i in range(5):
            b.box((0.80 * s, -0.60, 2.16 + 0.42 * i), (0.52, 0.02, 0.08), dk, "Torso", bevel=0.005)
            b.box((0.80 * s, 0.60, 2.16 + 0.42 * i), (0.52, 0.02, 0.08), dk, "Torso", bevel=0.005)
        b.box((0.5 * s, 0, 1.20), (0.98, 1.0, 1.6), pj, leg, bevel=0.07)
        for i in range(4):
            b.box((0.5 * s - 0.33 + 0.22 * i, -0.505, 1.20), (0.07, 0.03, 1.5), st, leg, bevel=0.01)
        b.box((0.5 * s, -0.10, 0.20), (1.06, 1.30, 0.34), m("plain", "#d0c8b8", 0.9), leg, bevel=0.15, seg=4)   # egg slippers
        b.sphere((0.5 * s, -0.36, 0.38), 0.27, m("gloss", "#ffb82a", 0.25), leg, scale=(1, 1, 0.55), seg=20)
    b.box((0, 0.56, 3.0), (1.3, 0.12, 2.04), gown, "Torso", bevel=0.05)
    F.skirt(b, "#e8c23a", 2.10, 0.92, x=0.56, y=0.58, flare=0.14, hem="#d6c8a4", kind="canvas", gap=True)
    b.box((0.66, -0.66, 3.12), (0.66, 0.16, 0.44), metal("#c8ccd0", 0.25), "Torso", bevel=0.06)                  # a toaster as a breast pocket
    for k in range(2):
        b.box((0.66, -0.63 - 0.075 * k, 3.42), (0.46, 0.055, 0.36), m("bread", "#c88a3c", 0.9), "Torso", bevel=0.025)
        b.box((0.66, -0.63 - 0.075 * k, 3.42), (0.36, 0.062, 0.26), m("bread", "#f0d090", 0.9), "Torso", bevel=0.02)
    b.box((0.36, -0.76, 3.10), (0.05, 0.06, 0.14), m("plain", "#1c1a1a", 0.4), "Torso", bevel=0.01)
    b.box((0, 0, 2.16), (2.06, 1.24, 0.20), cr, "Torso", bevel=0.05)
    for i in range(4):
        b.box((-0.90 + 0.17 * i, -0.70, 2.02), (0.06, 0.03, 0.52), metal("#dfe3e8", 0.2), "Torso", bevel=0.01)
        b.box((-0.90 + 0.17 * i, -0.70, 2.34), (0.08, 0.06, 0.24), m("wood", "#6a3a20", 0.6), "Torso", bevel=0.02)
    b.box((0, -0.62, 3.80), (0.62, 0.05, 0.46), m("cloth", "#e84a3a", 0.9), "Torso", bevel=0.02, rot=(0.12, PI / 4, 0))
    C.hands(b, skin)


def plumber(b, skin, rig=None):
    """The plumber: a diving suit glued together from shower curtain and copper: pipes run over his shoulders into his gloves, gauges, rubber rings, a shower head on the shoulder, flippers."""
    teal, dk, cop, rb = m("vinyl", "#1e8a9a", 0.35), m("vinyl", "#0e4a5c", 0.4), metal("#c8743c", 0.32), m("vinyl", "#cfc298", 0.45)
    b.box((0, 0, 3.0), (2.08, 1.12, 2.02), teal, "Torso", bevel=0.12, seg=4)
    b.box((0, -0.575, 2.72), (1.24, 0.06, 1.30), dk, "Torso", bevel=0.05)
    for i in range(3):                                                               # waves printed on the curtain
        t = np.linspace(-0.96, 0.96, 50)
        for y in (-1, 1):
            Z.tube(b, np.stack([t, np.full(50, 0.57 * y if y > 0 else -0.60), 2.30 + 0.24 * i + 0.055 * np.sin(t * 11 + i)], -1), 0.032, rb, "Torso", seg=6)
    b.cyl((0, 0, 4.02), 0.86, 0.22, cop, "Torso", seg=40)                            # the helmet ring, no helmet
    bolts(b, [(math.sin(a) * 0.87, -math.cos(a) * 0.87, 4.03) for a in np.linspace(0, 2 * PI, 11)[:-1]], 0.06)
    for p, r, a in (((-0.50, -0.64, 3.36), 0.24, 0.8), ((0.16, -0.64, 3.42), 0.17, -0.6)):                      # gauges
        b.cyl(p, r, 0.13, cop, "Torso", rot=X90, seg=28)
        b.cyl((p[0], p[1] - 0.055, p[2]), r * 0.80, 0.04, m("gloss", "#fbf6e6", 0.2), "Torso", rot=X90, seg=26)
        b.box((p[0] + math.sin(a) * r * 0.3, p[1] - 0.085, p[2] + math.cos(a) * r * 0.3), (0.028, 0.02, r * 0.75), m("plain", "#d8302a", 0.5), "Torso", bevel=0.005, rot=(0, a, 0))
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.12), (1.06, 1.06, 1.76), teal, arm, bevel=0.15, seg=4)
        for z in (2.60, 2.84, 3.52, 3.74):
            b.box((x, 0, z), (1.12, 1.12, 0.11), rb, arm, bevel=0.04)
        b.box((x, 0, 2.34), (1.16, 1.16, 0.24), cop, arm, bevel=0.06)
        b.box((x, 0, 2.10), (1.02, 1.02, 0.36), m("vinyl", "#f0a82c", 0.3), arm, bevel=0.14, seg=4)
        Z.tube(b, [(x + 0.10 * s, 0.50, 2.40), (x + 0.16 * s, 0.68, 2.9), (x + 0.10 * s, 0.70, 3.6), (x - 0.06 * s, 0.56, 4.10), (x - 0.10 * s, 0.10, 4.22)], 0.115, cop, arm, seg=12)   # pipes
        for p in ((x + 0.15 * s, 0.67, 2.86), (x + 0.10 * s, 0.70, 3.56)):
            b.cyl(p, 0.16, 0.12, metal(BRASS), arm, seg=18)
        b.box((0.5 * s, 0, 1.22), (1.02, 1.04, 1.56), teal, leg, bevel=0.10, seg=4)
        b.sphere((0.5 * s, -0.47, 1.22), 0.30, cop, leg, scale=(1, 0.5, 1), seg=18)
        b.box((0.5 * s, 0, 0.78), (1.09, 1.11, 0.13), rb, leg, bevel=0.04)
        b.box((0.5 * s, -0.02, 0.38), (1.02, 1.08, 0.60), m("vinyl", "#f0a82c", 0.3), leg, bevel=0.13, seg=4)

        def fin(u, v, s=s):
            return (0.5 * s + (u - 0.5) * (0.90 + 0.55 * v), -0.40 - 1.05 * v, 0.14 + 0.05 * abs(math.sin(u * PI * 3)) * v)
        F.sheet(b, fin, 18, 8, m("vinyl", "#f0a82c", 0.3), leg, th=0.09)
    hx, hz = 1.52, 4.20                                                              # shower head on the left shoulder
    Z.tube(b, [(hx - 0.1, 0.1, 4.15), (hx, 0.05, 4.62), (hx + 0.05, -0.22, 4.86), (hx + 0.05, -0.48, 4.80)], 0.075, cop, "LeftArm", seg=10)
    b.cyl((hx + 0.05, -0.60, 4.70), 0.30, 0.16, cop, "LeftArm", radius2=0.12, seg=26, rot=(0.9, 0, 0))
    b.box((0, 0, 2.16), (2.16, 1.20, 0.24), m("leather", "#3a2a1c", 0.5), "Torso", bevel=0.05)
    b.box((0.62, -0.70, 2.02), (0.11, 0.08, 0.62), metal("#d8302a", 0.5), "Torso", bevel=0.03, rot=(0, 0.1, 0))    # pipe wrench
    b.box((0.58, -0.70, 2.40), (0.34, 0.09, 0.18), metal(STEEL), "Torso", bevel=0.03)
    a = np.linspace(0, 2 * PI * 2.6, 70)                                              # a coil of hose at the hip
    Z.tube(b, np.stack([-0.72 + np.cos(a) * 0.27, -0.66 - 0.045 * a / (2 * PI), 1.98 + np.sin(a) * 0.27], -1), 0.055, m("vinyl", "#4ab04a", 0.35), "Torso", seg=8)


def prof(b, skin, rig=None):
    """The professor: a lab coat with burn holes and every colour of chemical on it, a knitted dinosaur jumper, test tubes in a bandolier, rubber gloves, a fossil on a cord, odd socks in sandals."""
    wh, sh = m("canvas", "#c4c0b2", 0.95), m("canvas", "#98948a", 0.95)
    jm, jl = m("knit", "#3a8a5a", 0.95), m("knit", "#f0d868", 0.95)
    b.box((0, 0, 3.0), (1.98, 1.0, 2.0), jm, "Torso", bevel=0.08)
    for k in range(5):                                                               # zigzag like a row of plates
        t = np.linspace(-0.45, 0.45, 9)
        Z.tube(b, np.stack([t, np.full(9, -0.515), 2.35 + 0.34 * k + 0.07 * (np.arange(9) % 2)], -1), 0.040, jl, "Torso", seg=6)
    for s, arm, leg in SIDES:
        b.box((0.80 * s, 0, 3.0), (0.60, 1.16, 2.06), wh, "Torso", bevel=0.08, seg=4)
        b.box((0.55 * s, -0.59, 3.50), (0.24, 0.08, 0.96), sh, "Torso", bevel=0.03, rot=(0, 0.24 * s, 0))
        x = 1.5 * s
        b.box((x, 0, 3.16), (1.10, 1.10, 1.72), wh, arm, bevel=0.13, seg=4)
        b.box((x, 0, 2.46), (1.16, 1.16, 0.26), sh, arm, bevel=0.07)
        b.box((x, 0, 2.16), (0.98, 0.98, 0.46), m("vinyl", "#ff8a2a", 0.3), arm, bevel=0.12, seg=4)
        b.box((x, 0, 2.36), (1.04, 1.04, 0.10), m("vinyl", "#ffb060", 0.3), arm, bevel=0.03)
        for i, (dx, dz, r, c) in enumerate(((-0.25, 3.50, 0.16, "#6adf3a"), (0.20, 3.10, 0.20, "#c05ae0"), (-0.10, 2.78, 0.12, "#3ab0f0"))):
            b.sphere((x + dx * s, -0.545, dz), r, m("gloss", c, 0.3), arm, scale=(1, 0.14, 1.2), seg=14)
            Z.tube(b, [(x + dx * s, -0.56, dz), (x + dx * s + 0.02, -0.565, dz - r * 2.0)], 0.035, m("gloss", c, 0.3), arm, seg=6)
        b.box((0.5 * s, 0, 1.20), (0.98, 1.0, 1.6), m("canvas", "#5a4a3a", 0.95), leg, bevel=0.07)
        b.box((0.5 * s, 0, 0.50), (0.88, 0.90, 0.5), m("knit", ("#e84a5a", "#4a8ae8")[s > 0], 0.95), leg, bevel=0.10)
        b.sphere((0.5 * s, -0.36, 0.26), 0.44, m("knit", ("#e84a5a", "#4a8ae8")[s > 0], 0.95), leg, scale=(0.95, 0.72, 0.5), seg=16)
        b.box((0.5 * s, -0.08, 0.07), (1.04, 1.30, 0.14), m("leather", "#6a4424", 0.6), leg, bevel=0.04)
        for q in (-0.48, -0.16):
            b.box((0.5 * s, q, 0.42), (1.0, 0.16, 0.10), m("leather", "#6a4424", 0.6), leg, bevel=0.03)
    F.skirt(b, "#c4c0b2", 2.10, 0.66, x=0.57, y=0.59, flare=0.16, hem="#98948a", kind="canvas", gap=True)
    b.box((0, 0.55, 3.0), (1.3, 0.10, 2.0), wh, "Torso", bevel=0.05)
    for x, z, r in ((0.84, 2.52, 0.12), (-0.90, 2.90, 0.09), (-0.74, 2.40, 0.14)):   # burn holes
        b.sphere((x, -0.585, z), r * 1.3, m("plain", "#5a3a20", 0.95), "Torso", scale=(1, 0.10, 1), seg=14)
        b.sphere((x, -0.592, z), r, m("plain", "#16110e", 0.95), "Torso", scale=(1, 0.12, 1), seg=14)
    strap(b, [(-0.98, -0.64, 3.86), (0.0, -0.67, 3.20), (0.98, -0.63, 2.52)], 0.15, m("leather", "#6a3a20", 0.5))
    for k in range(6):
        u = (k + 0.5) / 6
        x, z = -0.90 + 1.80 * u, 3.80 - 1.24 * u
        c = ("#6adf3a", "#ff5ab0", "#3ab0f0", "#ffc02a", "#c05ae0", "#ff6a2a")[k]
        b.cyl((x, -0.78, z), 0.082, 0.42, m("gloss", c, 0.12), "Torso", seg=16)
        b.sphere((x, -0.78, z - 0.21), 0.082, m("gloss", c, 0.12), "Torso", seg=14)
        b.cyl((x, -0.78, z + 0.25), 0.085, 0.10, m("canvas", "#c89a64", 0.9), "Torso", seg=14)
    t = np.linspace(-1.6, 1.6, 24)                                                   # the fossil
    Z.tube(b, np.stack([np.sin(t) * 0.42, -0.66 - 0.05 * np.cos(t), 3.52 + 0.48 * (1 - np.cos(t))], -1), 0.022, m("leather", "#3a2418", 0.6), "Torso", seg=6)
    a = np.linspace(0, 11, 60)
    Z.tube(b, np.stack([np.cos(a) * 0.016 * a, np.full(60, -0.74), 3.44 + np.sin(a) * 0.016 * a], -1), lambda u: 0.02 + 0.045 * u, m("plain", "#c8b088", 0.8), "Torso", seg=8)
    gr = metal(BRASS)                                                                # goggles pushed up on the forehead
    for s in (1, -1):
        b.cyl((0.25 * s, -0.70, 5.06), 0.20, 0.16, gr, "Head", rot=X90, seg=26)
        b.cyl((0.25 * s, -0.775, 5.06), 0.155, 0.03, m("gloss", "#5ae08a", 0.05), "Head", rot=X90, seg=24)
    t = np.linspace(0.55, 2 * PI - 0.55, 40)
    Z.tube(b, np.stack([np.sin(t) * 0.70, -np.cos(t) * 0.70, np.full(40, 5.04)], -1), 0.06, m("leather", "#3a2418", 0.6), "Head", seg=6)


CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "benny": (benny, "anime_gust", "#c89a4a", "#4ae0a0", "#f2c29a"), "jax": (jax, "anime_firework", "#d8261c", "#ffc832", "#c88a5c"), "ruby": (ruby, "anime_umbrella", "#ff6aa0", "#ffc4d8", "#f6d0b4"),
    "pim": (pim, "anime_popup", "#8a5426", None, "#e8b088"), "plumber": (plumber, "anime_bigwave", "#1a7ac8", "#e0f6ff", "#8a5a3c"), "prof": (prof, "anime_dino", "#ece8f0", "#8ae06a", "#eebc98"),
}


def main(names):
    for w in names or CAST:
        L.reset()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        H.add(rig, st, L.mat("hair_main", col, 0.42), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"nk_{w}.glb"))
        print("cast:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
