"""The cast and the weapons of "In This Town, 100 Ninjas Climb ONE Tower". Original designs.

Run: .venv/bin/python blender/build_ninja_cast.py [names]
  people  -> assets/nj_<hero|shad|dad|dad0|rain|lady|mom|baby|nina|ninb|towna|townb>.glb
  things  -> assets/nj_props.glb : one object per thing (Broom, Umbrella, UmbrellaShut, Lantern, Sword, Stick, StickHalf, StickTip, Lunch, Hat, Sandals)
Held things: the grip is at the origin and the thing points along +Z.
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import samurai as Z  # noqa: E402
import build_mask_cast as K  # noqa: E402
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
A = np.array
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
GOLD = "#d8a440"


# ---------- hair for this film ----------
def anime_pup(h):
    """The hero: thick tufts pushed up by the headband, a cowlick, fringe hanging over the band."""
    line = H.hairline(0.40, 0.02, -0.40)
    h.cap(line, off=0.06)
    H.sides(h, 0.14, line, w=0.36, sw=0.18)
    for az, s0, up, ln, w in ((-2.9, .50, .1, .60, .50), (2.7, .50, .15, .56, .50), (-2.2, .52, .3, .52, .48), (2.0, .52, .35, .55, .50), (-1.5, .50, .6, .46, .46), (1.4, .50, .7, .50, .46),
                              (3.1, .28, .9, .60, .52), (-2.2, .28, 1.2, .56, .50), (2.1, .28, 1.2, .62, .52), (-1.0, .28, 1.7, .52, .46), (.9, .26, 1.6, .56, .48), (0, .08, 3.0, .60, .46)):
        h.spike(az, s0, H.rad(az, up, back=.15), ln, w, bend=(0.10 * math.sin(az * 3), -0.22, 0.02), th=w * 0.6)
    h.bangs(((-0.5, -0.92, 0.12, 0.28), (-0.3, -0.50, 0.24, 0.30), (0.0, -0.10, 0.16, 0.30), (0.1, 0.34, 0.26, 0.30), (0.4, 0.80, 0.14, 0.30)), off=0.16)


def anime_glam(h):
    """The shadow: absurdly good hair. A huge glossy wave swept to one side, flowing down past the shoulders."""
    line = H.hairline(0.44, 0.0, -0.45)
    h.cap(line, off=0.07)
    for ring in range(3):
        for i in range(15):
            az = 0.75 + (2 * PI - 1.5) * (i + 0.5 * (ring % 2)) / 14.5
            az = az - 2 * PI if az > PI else az
            t = np.linspace(0, 1, 26)
            end = H.z_to_s(-1.25 + 0.30 * ring + h.u(-0.1, 0.15))
            s = 0.06 + (end - 0.06) * t
            off = 0.09 + 0.07 * ring + 0.30 * np.sin(t * PI) ** 2 * (0.5 + 0.5 * ring) * 0.5 + 0.12 * np.sin(t * 9 + i * 0.3) * t + 0.34 * t ** 3
            go = lambda s=s, off=off, az=az, t=t: h.lock(H.scalp(az + 0.35 * t ** 2 + 0.05 * np.sin(t * 7), s, off), h.u(0.34, 0.44), full=0.35, root=0.5, grooves=3)
            h.streak(go) if i % 4 == 1 else go()
    for k in range(6):                                                                  # the quiff
        t = np.linspace(0, 1, 18)
        a = 0.9 - 0.34 * k
        P = np.stack([-0.35 + 0.16 * k + 0.62 * np.sin(t * 2.4) + 0.10 * k * t, 0.45 + 0.42 * np.sin(t * 2.2) - 0.30 * t, 0.46 + (0.70 - 0.05 * k) * np.sin(t * 2.6) - 0.42 * t ** 2.2], -1)
        go = lambda P=P: h.lock(P, 0.38, th=0.24, root=0.7, full=0.4)
        h.streak(go) if k == 2 else go()
    for s in (1, -1):
        h.over(0.92 * s, 0.24, H.z_to_s(-0.85), 0.14, 0.14, sw=0.10 * s, lift=0.10, flick=0.22, w=0.30)


def anime_granny(h):
    """The old lady: everything combed up into one big round bun with a second small one on top, two thin curls at the ears."""
    line = H.hairline(0.40, 0.02, -0.32)
    h.cap(line, off=0.05)
    H.pulled(h, PI, 0.16, 30, line)
    for c, r, w in ((A([0, -0.10, 0.92]), 0.40, 0.26), (A([0, -0.10, 1.36]), 0.21, 0.16)):
        for k in range(9):
            t = np.linspace(0, 1, 40)
            g = PI * t * 1.25 + k * 2 * PI / 9
            e = -PI / 2 + PI * t
            h.lock(np.stack([c[0] + np.cos(g) * np.cos(e) * r, c[1] + np.sin(g) * np.cos(e) * r, c[2] + np.sin(e) * r * 0.86], -1), w, th=w * 0.8, n=40, root=0.7, full=0.3, tip=0.5, centre=c)
    for s in (1, -1):
        h.curl(H.scalp(1.25 * s, H.z_to_s(0.16), 0.08), (0.10 * s, 0.10, -1), 0.07, 0.66, 3, w=0.08)
    h.bangs(((0.3, -0.55, 0.32, 0.22), (0.3, -0.15, 0.36, 0.22), (-0.3, 0.55, 0.32, 0.22)), off=0.07)


def anime_wet(h):
    """The umbrella man: long flat hair parted in the middle, one lock over an eye, tips curling like water."""
    line = H.hairline(0.46, -0.1, -0.5)
    h.cap(line, off=0.05)
    for ring in range(2):
        for i in range(17):
            az = 0.70 + (2 * PI - 1.4) * (i + 0.5 * ring) / 16.5
            az = az - 2 * PI if az > PI else az
            t = np.linspace(0, 1, 24)
            end = H.z_to_s(-1.15 + 0.35 * ring + h.u(-0.10, 0.12))
            go = lambda az=az, t=t, end=end: h.lock(H.scalp(az + 0.06 * np.sin(t * 5 + i), 0.08 + (end - 0.08) * t, 0.08 + 0.05 * ring + 0.16 * t ** 2 + 0.30 * np.clip((t - 0.8) / 0.2, 0, 1) ** 2), 0.33, full=0.3, root=0.5, grooves=3)
            h.streak(go) if (i + ring) % 5 == 2 else go()
    h.bangs(((0.10, 0.34, -0.16, 0.36), (0.12, 0.74, 0.02, 0.34), (-0.12, -0.62, 0.14, 0.34), (-0.14, -0.95, -0.05, 0.30)), off=0.11)


def anime_dad(h):
    """Dad: rough hair tied up in a short brush, with loose bits at the temples."""
    line = H.hairline(0.38, 0.04, -0.34)
    h.cap(line, off=0.06)
    H.pulled(h, PI, 0.24, 26, line, off=0.08)
    p = H.scalp(PI, 0.24, 0.14)
    for i in range(13):
        a = 2 * PI * i / 13
        d = A([math.cos(a) * 0.65, -0.55 + 0.25 * math.sin(a), 0.95 + 0.35 * math.sin(a)])
        t = np.linspace(0, 1, 12)[:, None]
        h.lock(p + d * t * 0.62 + A([0, -0.25, -0.10]) * t ** 2, 0.26, th=0.16, root=0.45, full=0.3)
    for s in (1, -1):
        h.over(0.85 * s, 0.30, H.z_to_s(-0.05), 0.10, 0.08, sw=0.12 * s, lift=0.06, flick=0.10, w=0.24)
        h.over(1.15 * s, 0.36, H.z_to_s(-0.22), 0.09, 0.07, sw=0.05 * s, lift=0.05, flick=0.08, w=0.24)
    h.bangs(((0.2, -0.46, 0.20, 0.26), (0.0, 0.12, 0.26, 0.24), (-0.2, 0.52, 0.18, 0.26)), off=0.11)


H.STYLES.update(anime_pup=anime_pup, anime_glam=anime_glam, anime_granny=anime_granny, anime_wet=anime_wet, anime_dad=anime_dad)


# ---------- pieces ----------
def headband(b, col, plate="#c8ccd6", z=5.03, tails=1.0, side=1):
    """A wide cloth band with stitched edges, a small engraved plate and two long tails tied at the back."""
    mt, dk, pl = m("cloth", col, 0.8), m("cloth", shade(col, 0.62), 0.8), m("metal", plate, 0.35, 1.0)
    t = np.linspace(0, 2 * PI, 56)
    F.sheet(b, lambda u, v: (math.sin(2 * PI * u) * (0.755 + 0.012 * math.sin(v * PI)), -math.cos(2 * PI * u) * (0.755 + 0.012 * math.sin(v * PI)), z - 0.13 + 0.26 * v + 0.012 * math.sin(u * 40)), 60, 4, mt, "Head", th=0.05)
    for q in (-0.12, 0.12):
        Z.tube(b, np.stack([np.sin(t) * 0.785, -np.cos(t) * 0.785, z + q + 0 * t], -1), 0.022, dk, "Head", seg=6)
    F.sheet(b, lambda u, v: (math.sin(-0.36 + 0.72 * u) * 0.81, -math.cos(-0.36 + 0.72 * u) * 0.81, z - 0.095 + 0.19 * v), 10, 3, pl, "Head", th=0.05)
    for s in (1, -1):
        b.sphere((math.sin(0.29 * s) * 0.84, -math.cos(0.29 * s) * 0.84, z), 0.03, dk, "Head", seg=8)
    Z.tube(b, [(-0.12, -0.855, z - 0.03), (0, -0.87, z + 0.055), (0.12, -0.855, z - 0.03)], 0.018, dk, "Head", seg=6)                  # a small roof: the sign of the tower
    Z.tube(b, [(-0.08, -0.86, z - 0.055), (0.08, -0.86, z - 0.055)], 0.014, dk, "Head", seg=6)
    b.sphere((0, 0.80, z), 0.13, mt, "Head", scale=(1.1, 0.8, 1.0), seg=14)
    for k in (0, 1):
        def fn(u, v, k=k):
            w = 0.11 + 0.05 * v
            return ((0.10 + 0.34 * k) * (1 if k else -1) * v + (u * 2 - 1) * w * 0.9, 0.84 + 0.62 * v * tails + 0.10 * math.sin(v * 5 + k * 2), z - 0.02 - (0.95 - 0.15 * k) * tails * v ** 1.2 + 0.05 * math.sin(v * 7 + k) + (u - 0.5) * 0.10)
        F.sheet(b, fn, 5, 18, mt, "Head", th=0.035)


def patch(b, p, col, bone, w=0.40, h=0.38, y=None):
    x, y0, z = p
    b.box(p, (w, 0.05, h), m("canvas", col, 0.9), bone, bevel=0.01, rot=(0, 0.09, 0))
    st = m("cloth", "#efe2c0", 0.8)
    for q in (1, -1):
        C.stitches(b, (x - w / 2, y0 - 0.03, z + q * h * 0.42), (x + w / 2, y0 - 0.03, z + q * h * 0.42), st, bone, 6, 0.013)
        C.stitches(b, (x + q * w * 0.42, y0 - 0.03, z - h / 2), (x + q * w * 0.42, y0 - 0.03, z + h / 2), st, bone, 6, 0.013)


def chest(b, plate, lace, trim, z1=3.50, rows=4, w=1.50, kind="gloss"):
    """Small laced lames over the wrap, front and back."""
    mt, la, tr = m(kind, plate, 0.32, 0.1), m("cloth", lace, 0.8), m("metal", trim, 0.35, 1.0)
    for y, yaw in ((-0.60, 0), (0.60, PI)):
        Z.laced(b, (0, y, z1), w, rows, mt, la, tr, "Torso", yaw=yaw, h=0.22, d=0.06)
    for s in (1, -1):
        Z.tube(b, [(0.52 * s, -0.62, z1), (0.60 * s, -0.40, 4.02), (0.60 * s, 0.40, 4.02), (0.52 * s, 0.62, z1)], 0.075, la, "Torso", seg=8, flat=0.5)
        b.sphere((0.52 * s, -0.68, z1 + 0.02), 0.07, tr, "Torso", scale=(1, 0.6, 1), seg=12)


def shoulder(b, plate, lace, trim, rows=3, only=(1, -1), w=1.02):
    mt, la, tr = m("gloss", plate, 0.32, 0.1), m("cloth", lace, 0.8), m("metal", trim, 0.35, 1.0)
    for s in only:
        arm = "LeftArm" if s > 0 else "RightArm"
        Z.laced(b, (1.52 * s + 0.50 * s, 0, 4.06), w, rows, mt, la, tr, arm, yaw=PI / 2 * s, tilt=0.18, h=0.20, d=0.06)
        for y, yaw in ((-0.52, 0), (0.52, PI)):
            Z.laced(b, (1.52 * s, y, 4.06), w * 0.92, rows, mt, la, tr, arm, yaw=yaw, tilt=0.10, h=0.20, d=0.06)
        b.box((1.52 * s, 0, 4.07), (1.12, 1.12, 0.10), mt, arm, bevel=0.045)
        Z.tube(b, [(1.52 * s + math.sin(a) * 0.30, -math.cos(a) * 0.30, 4.14) for a in np.linspace(0, 2 * PI, 22)], 0.035, la, arm, seg=6)
        b.sphere((1.52 * s, 0, 4.13), 0.11, tr, arm, scale=(1, 1, 0.6), seg=16)


def shin(b, plate, lace, trim):
    mt, la, tr = m("gloss", plate, 0.32, 0.1), m("cloth", lace, 0.8), m("metal", trim, 0.35, 1.0)
    for s, _, leg in SIDES:
        x = 0.51 * s
        for k in range(5):
            b.box((x - 0.36 + 0.18 * k, -0.565 + 0.025 * abs(k - 2), 0.80), (0.155, 0.07, 0.74), mt, leg, bevel=0.03)
        for z in (0.55, 1.02):
            b.box((x, 0, z), (1.10, 1.14, 0.085), la, leg, bevel=0.03)
        b.sphere((x, -0.56, 1.28), 0.27, mt, leg, scale=(1.15, 0.45, 0.85), seg=20)
        b.sphere((x, -0.68, 1.28), 0.07, tr, leg, seg=10)


def beard(b, col, ln=0.34, w=0.24, seed=4, full=9, chin=-0.40):
    h = H.Hair(seed)
    for s in (1, -1):
        for i in range(full):
            a = s * (0.04 + 0.13 * i)
            p = A([math.sin(a) * 0.70, math.cos(a) * 0.70, chin + 0.045 * i])
            e = A([math.sin(a) * 0.62, math.cos(a) * 0.80, chin - ln + 0.07 * i])
            h.lock([p, (p + e) / 2 + [math.sin(a) * 0.05, 0.09, 0], e], w, seg=8, n=10, root=0.8, full=0.4, grooves=2)
    v, f, c = h.mesh()
    b.fur = getattr(b, "fur", []) + [("Head", (v + A([0, 0, 4.62]), f, c), col)]


# ---------- the cast ----------
HERO = dict(main="#1f5a5e", quilt="#e8d6ac", under="#3a2a26", pants="#27424a", wrap="#e2d3ae", shoe="#2a2422", tie="#c8321f", plate="#7a2018", lace="#f0c65a", trim=GOLD, sash="#c8321f")


def hero(b, skin, rig=None, c=None, band=True):
    """The boy: a hand-me-down teal jacket quilted in cream, one laced lacquer shoulder, a few chest plates, patched knee, Dad's red headband."""
    c = c or HERO
    K.wrapped(b, c["main"], c["quilt"], inner=c["under"], sleeve=1.05)
    K.trousers(b, c["pants"], c["wrap"], shoe=c["shoe"], tie=c["tie"], puff=0.17)
    F.skirt(b, c["main"], 2.12, 1.50, x=0.575, y=0.575, flare=0.16)
    F.skirt(b, c["quilt"], 1.58, 1.46, x=0.665, y=0.665, flare=0.02)
    K.sash(b, c["sash"], tails=0.35, side=-1)
    chest(b, c["plate"], c["lace"], c["trim"], z1=3.10, rows=3, w=1.30)
    shoulder(b, c["plate"], c["lace"], c["trim"], only=(1,))
    for s, arm, _ in SIDES:
        K.bandages(b, c["wrap"], arm, 1.5 * s, 2.32, 2.98)
        b.box((1.5 * s, 0, 2.62), (1.10, 1.10, 0.09), m("cloth", c["tie"], 0.8), arm, bevel=0.03)
    patch(b, (0.55, -0.735, 1.52), "#b8803a" if band else c["quilt"], "LeftLeg")
    patch(b, (-1.5, -0.555, 3.40), "#c86a3a" if band else c["quilt"], "RightArm", 0.44, 0.34)
    Z.tube(b, [(-0.95, -0.60, 4.00), (-0.20, -0.72, 3.20), (0.60, -0.70, 2.52), (0.98, -0.40, 2.40)], 0.06, m("leather", "#5a3a22", 0.6), "Torso", seg=8, flat=0.6)
    if band:
        headband(b, "#d0261c")
    C.hands(b, skin)


def shad(b, skin, rig=None):
    k = dict(main="#2a1648", quilt="#5a34a0", under="#140a26", pants="#1e1036", wrap="#46288a", shoe="#0e081c", tie="#8a4af0", plate="#160a2c", lace="#a86aff", trim="#7a4ad0", sash="#6a34d0")
    hero(b, skin, rig, k, band=False)
    headband(b, "#7a3af0", plate="#c8a8ff")


def dad(b, skin, rig=None):
    """The man with the broom: a worn slate work coat with a white collar, straw cape, a leather apron with pockets, old laced plates under it, a ring of keys."""
    K.wrapped(b, "#4a5562", "#e6ddc8", inner="#8a7a62", sleeve=1.35)
    K.trousers(b, "#38404a", "#b8a47c", shoe="#3a3028", tie="#7a5a34", puff=0.22)
    chest(b, "#3a3436", "#8a7a5a", "#8a8478", z1=3.44, rows=3, w=1.42)
    F.skirt(b, "#4a5562", 2.10, 1.24, x=0.60, y=0.58, flare=0.16)
    ap, st = m("leather", "#7a5636", 0.7), m("cloth", "#e8d8b0", 0.8)
    for s, _, leg in SIDES:
        b.box((0.42 * s, -0.725, 1.50), (0.80, 0.05, 1.10), ap, leg, bevel=0.02, rot=(-0.05, 0, 0))
        b.box((0.44 * s, -0.775, 1.46), (0.52, 0.06, 0.42), ap, leg, bevel=0.03, rot=(-0.05, 0, 0))
        C.stitches(b, (0.20 * s, -0.82, 1.62), (0.68 * s, -0.82, 1.62), st, leg, 7, 0.013)
        C.stitches(b, (0.80 * s, -0.77, 1.02), (0.80 * s, -0.75, 1.98), st, leg, 12, 0.013)
    Z.obi(b, "#8a3a24", h=0.32, knot="#8a3a24")
    rnd = random.Random(4)
    sc = [m("canvas", c, 0.95) for c in ("#b89a5a", "#9a7c42", "#cdb274")]
    for ring in range(4):
        for i in range(52):
            a = PI + (i - 25.5) * 0.086
            q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
            r0, r1 = 0.62 + 0.11 * ring, 0.86 + 0.14 * ring
            j = rnd.uniform(-0.05, 0.05)
            z = 4.12 - 0.22 * ring
            Z.tube(b, [(math.sin(a) * q * r0 * 1.12, -math.cos(a) * q * r0 * 0.75, z), (math.sin(a + j) * q * r1 * 1.12, -math.cos(a + j) * q * r1 * 0.78, z - 0.24),
                       (math.sin(a + j) * q * (r1 + 0.10) * 1.12, -math.cos(a + j) * q * (r1 + 0.12) * 0.8, z - 0.58 - rnd.uniform(0, 0.2))], lambda u: 0.036 * (1 - 0.6 * u), sc[(i + ring) % 3], "Torso", seg=5)
    ir = m("metal", "#8a8278", 0.4, 1.0)
    Z.tube(b, [(0.84 + math.cos(a) * 0.17, -0.70, 2.02 + math.sin(a) * 0.17) for a in np.linspace(0, 2 * PI, 22)], 0.022, ir, "Torso", seg=6)
    for k in range(4):
        x = 0.74 + 0.07 * k
        b.cyl((x, -0.72 - 0.02 * k, 1.68 - 0.03 * (k % 2)), 0.022, 0.34, ir, "Torso", seg=8, rot=(0, (k - 1.5) * 0.16, 0))
        b.box((x + 0.04, -0.72 - 0.02 * k, 1.55), (0.09, 0.03, 0.09), ir, "Torso", bevel=0.005)
    for s, arm, _ in SIDES:
        K.bandages(b, "#b8a47c", arm, 1.5 * s, 2.32, 2.70)
    beard(b, "#4a3a30", ln=0.24, w=0.22, full=8)
    C.hands(b, skin)


def dad0(b, skin, rig=None):
    """Dad ten years ago: a real climber. Deep red lacquer plates, black wrap, coiled rope, climbing claws, the red headband."""
    K.wrapped(b, "#23242e", "#c8bfae", inner="#5a2420", sleeve=1.0)
    K.trousers(b, "#23242e", "#8a8078", shoe="#1c1a20", tie="#c8321f", puff=0.18)
    chest(b, "#8a2018", "#e8c05a", GOLD, z1=3.56, rows=5, w=1.56)
    shoulder(b, "#8a2018", "#e8c05a", GOLD, rows=4)
    shin(b, "#8a2018", "#e8c05a", GOLD)
    F.skirt(b, "#23242e", 2.12, 1.36, x=0.58, y=0.58, flare=0.18)
    K.sash(b, "#c8321f", tails=0.4)
    ro = m("canvas", "#c8a468", 0.95)
    t = np.linspace(0, 2 * PI * 4, 170)
    Z.tube(b, np.stack([-0.90 + 0.33 * np.sin(t), -0.72 - 0.02 * t / 6, 2.05 + 0.33 * np.cos(t)], -1), 0.045, ro, "Torso", seg=7)
    st = m("metal", "#aab2c0", 0.3, 1.0)
    for s, arm, _ in SIDES:
        K.bandages(b, "#8a8078", arm, 1.5 * s, 2.40, 3.0)
        b.box((1.5 * s, 0, 2.32), (1.08, 1.08, 0.20), m("leather", "#3a2a20", 0.6), arm, bevel=0.05)
        for k in range(3):
            Z.tube(b, [(1.5 * s - 0.28 + 0.28 * k, -0.52, 2.26), (1.5 * s - 0.28 + 0.28 * k, -0.62, 2.02), (1.5 * s - 0.28 + 0.28 * k, -0.50, 1.80)], lambda u: 0.05 * (1 - u) + 0.006, st, arm, seg=7)
    headband(b, "#d0261c", tails=1.15)
    C.hands(b, skin)


def rain(b, skin, rig=None):
    """The umbrella boss: layered river-blue robes with wave arches, white under-robe, small silver plates like fish scales, long tasselled cords, a tea cup on his belt."""
    Z.kimono(b, "#245a9a", "#e6eef4", inner="#9ec4dc", sleeve=0.80, sleeve_z=2.44, trim="#bfe0f0")
    Z.hakama(b, "#16305a", stripe="#7ab8dc")
    Z.sandals(b, tabi="#e6eef4", strap="#245a9a", sole="#5a3a2a")
    si, sd = m("metal", "#b8d4e4", 0.3, 1.0), m("metal", "#5a88b0", 0.35, 1.0)
    F.scales(b, [si, sd, si], "Torso", 0, 1.03, 0.56, 2.44, 3.06, step=0.23)
    wv = m("cloth", "#bfe0f0", 0.8)
    for s, arm, leg in SIDES:
        Z.waves(b, 1.5 * s - 0.36, 1.5 * s + 0.36, 2.56, 2.98, -0.70, 0.18, wv, arm)
        Z.waves(b, 0.55 * s - 0.44, 0.55 * s + 0.44, 0.50, 0.98, -0.80, 0.18, wv, leg)
        Z.laced(b, (1.52 * s + 0.50 * s, 0, 4.06), 1.02, 4, m("gloss", "#1a3a6a", 0.3, 0.1), m("cloth", "#bfe0f0", 0.8), si, arm, yaw=PI / 2 * s, tilt=0.22, h=0.18, d=0.06)
        b.box((1.52 * s, 0, 4.07), (1.12, 1.10, 0.10), m("gloss", "#1a3a6a", 0.3, 0.1), arm, bevel=0.045)
        Z.tube(b, [(0.44 * s, -0.66, 3.52), (0.40 * s, -0.78, 3.20), (0.44 * s, -0.76, 2.86)], 0.035, wv, "Torso", seg=6)          # tassels
        b.sphere((0.44 * s, -0.76, 2.82), 0.08, si, "Torso", seg=12)
        for k in range(8):
            a = k * PI / 4
            Z.tube(b, [(0.44 * s + math.cos(a) * 0.04, -0.76 + math.sin(a) * 0.04, 2.76), (0.44 * s + math.cos(a) * 0.075, -0.77 + math.sin(a) * 0.075, 2.44)], 0.018, wv, "Torso", seg=5)
    Z.obi(b, "#0f2242", h=0.42, knot="#bfe0f0")
    F.mantle(b, "#16305a", x=1.12, y=0.70, drop=0.42, hem="#b8d4e4")
    F.cloak(b, "#1c4478", "#0f2242", hem="#b8d4e4", bottom=1.7, z1=0.5)
    h = H.Hair(4)                                                                                                    # a thin, polite moustache
    for s in (1, -1):
        h.lock([A([0.03 * s, 0.70, -0.215]), A([0.20 * s, 0.72, -0.25]), A([0.36 * s, 0.66, -0.36]), A([0.42 * s, 0.66, -0.55])], 0.075, seg=8, n=12, root=0.8, full=0.3, grooves=1)
    v, f, c = h.mesh()
    b.fur = [("Head", (v + A([0, 0, 4.62]), f, c), "#3a5a8a")]
    C.hands(b, skin)


def lady(b, skin, rig=None):
    """The very old lady: plum robes with small gold fans, a thick knitted shawl, a wide lilac obi, round glasses, hairpins with little bells."""
    Z.kimono(b, "#5a2a6a", "#d8b8e8", inner="#f0e4f4", sleeve=0.55, sleeve_z=2.46, trim="#d8b8e8")
    Z.sandals(b, tabi="#f0e4f4", strap="#7a3a8a", sole="#6a4a30")
    F.skirt(b, "#d8b8e8", 2.06, 0.26, x=0.56, y=0.57, flare=0.14)
    F.skirt(b, "#5a2a6a", 2.12, 0.42, x=0.58, y=0.59, flare=0.17, hem="#d8a440")
    Z.obi(b, "#a87ac8", h=0.62)
    go, dk = m("metal", GOLD, 0.3, 1.0), m("metal", "#3a2a1c", 0.4, 1.0)
    for (x, z, bone) in ((0.62, 1.55, "LeftLeg"), (-0.42, 1.15, "RightLeg"), (0.50, 0.80, "LeftLeg"), (-0.66, 1.72, "RightLeg"), (1.66, 3.40, "LeftArm"), (-1.36, 3.20, "RightArm")):    # fans
        y = -0.70 - (0.05 if z < 1.2 else 0) if "Leg" in bone else -0.56
        for k in range(7):
            a = (k - 3) * 0.27
            b.cyl((x + math.sin(a) * 0.10, y, z + math.cos(a) * 0.10), 0.032, 0.20, go if k % 2 else m("cloth", "#e8a0c0", 0.8), bone, radius2=0.008, seg=4, rot=(PI, a, 0))
    F.mantle(b, "#8a5aa8", x=1.20, y=0.78, drop=0.86, kind="knit")
    fr = m("knit", "#d8b8e8", 0.95)
    for i in range(44):                                                                                              # fringe
        a = 2 * PI * i / 44
        q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
        Z.tube(b, [(math.sin(a) * q * 1.20, -math.cos(a) * q * 0.78, 3.22), (math.sin(a) * q * 1.24, -math.cos(a) * q * 0.82, 2.92)], 0.028, fr, "Torso", seg=5)
    b.sphere((0, -0.86, 3.62), 0.13, go, "Torso", scale=(1, 0.5, 1), seg=16)
    for s in (1, -1):                                                                                                # glasses
        Z.tube(b, [(0.235 * s + math.cos(a) * 0.20, -0.70 + 0.10 * abs(math.cos(a) * 0.5 + 0.5 * s) ** 2 * 0.6, 4.69 + math.sin(a) * 0.20) for a in np.linspace(0, 2 * PI, 26)], 0.022, go, "Head", seg=6)
        Z.tube(b, [(0.44 * s, -0.64, 4.72), (0.66 * s, -0.30, 4.74), (0.68 * s, 0.05, 4.70)], 0.018, go, "Head", seg=6)
        Z.tube(b, [(0.10 * s, 0.10, 5.52), (0.66 * s, 0.02, 5.72)], 0.028, dk, "Head", seg=6)                                   # hairpins
        b.sphere((0.70 * s, 0.02, 5.73), 0.075, go, "Head", seg=12)
        Z.tube(b, [(0.70 * s, 0.02, 5.68), (0.72 * s, 0.0, 5.40)], 0.012, go, "Head", seg=5)
        b.sphere((0.72 * s, 0.0, 5.38), 0.055, go, "Head", seg=10)
    Z.tube(b, [(-0.05, -0.72, 4.72), (0, -0.735, 4.74), (0.05, -0.72, 4.72)], 0.018, go, "Head", seg=6)
    C.hands(b, skin)


def mom(b, skin, rig=None):
    """Mom: a padded winter coat in burnt orange with a white fur collar, apron with pine trees, green shawl pin."""
    Z.kimono(b, "#b8562a", "#f0e2c4", sleeve=0.36, sleeve_z=2.52, trim="#f0e2c4")
    Z.sandals(b, tabi="#f0e2c4", strap="#7a3a24", sole="#6a4a30")
    F.skirt(b, "#6a3422", 2.05, 0.36, flare=0.12)
    F.skirt(b, "#b8562a", 2.12, 0.60, x=0.585, y=0.595, flare=0.15)
    Z.obi(b, "#3a6a4a", h=0.48, knot="#e8c05a")
    ap, gr = m("cloth", "#eadfca", 0.9), m("cloth", "#3a6a4a", 0.85)
    for s, _, leg in SIDES:
        b.box((0.42 * s, -0.735, 1.40), (0.80, 0.05, 1.10), ap, leg, bevel=0.02, rot=(-0.05, 0, 0))
        for x in (0.22, 0.60):
            for k in range(3):
                b.cyl((x * s, -0.80, 1.12 + 0.12 * k), 0.15 - 0.035 * k, 0.16, gr, leg, radius2=0.004, seg=3)
    b.fur = []
    K.fur_ruff(b, "#f4ece0", None, r=0.86, ln=0.46)
    for s, arm, _ in SIDES:                                                                                          # quilting on the sleeves
        for k in range(4):
            b.box((1.5 * s, 0, 3.84 - 0.24 * k), (1.10, 1.10, 0.05), m("cloth", "#9a4420", 0.9), arm, bevel=0.02)
    Z.blossom(b, (0.46, -0.60, 5.02), 0.17, m("cloth", "#f0b8a0", 0.7), m("metal", GOLD, 0.3, 1.0), "Head")
    C.hands(b, skin)


def baby(b, skin, rig=None):
    """The baby: a quilted snow suit with a round hood edge and a little sun on the belly."""
    ye, wh, st = m("cloth", "#e8a24a", 0.95), m("knit", "#fff2dc", 0.95), m("cloth", "#c8402a", 0.8)
    b.box((0, 0, 2.95), (1.96, 1.18, 2.1), ye, "Torso", bevel=0.36, seg=5)
    b.sphere((0, -0.20, 2.60), 0.92, ye, "Torso", scale=(1.02, 0.66, 0.9), seg=24)
    b.sphere((0, -0.78, 2.72), 0.24, st, "Torso", scale=(1, 0.3, 1), seg=20)
    for k in range(10):
        a = k * PI / 5
        b.cyl((math.sin(a) * 0.36, -0.78, 2.72 + math.cos(a) * 0.36), 0.05, 0.14, st, "Torso", radius2=0.004, seg=4, rot=(0, a, 0))
    for s, arm, leg in SIDES:
        b.box((1.42 * s, 0, 3.20), (0.92, 0.94, 1.5), ye, arm, bevel=0.34, seg=5)
        b.box((1.42 * s, 0, 2.48), (0.90, 0.92, 0.18), wh, arm, bevel=0.07)
        b.box((1.42 * s, 0, 2.18), (0.78, 0.80, 0.54), skin, arm, bevel=0.24, seg=4)
        b.box((0.5 * s, 0, 1.10), (0.98, 1.04, 1.84), ye, leg, bevel=0.32, seg=5)
        b.sphere((0.5 * s, -0.12, 0.30), 0.52, wh, leg, scale=(1, 1.2, 0.7), seg=18)
    for i in range(18):
        a = 2 * PI * i / 18
        b.sphere((math.sin(a) * 0.66, -math.cos(a) * 0.56, 4.03), 0.14, wh, "Torso", scale=(1, 1, 0.7), seg=8)


def nina(b, skin, rig=None):
    """Climber A: hooded ninja, the mouth covered, laced plates, two swords on the back."""
    K.wrapped(b, "#3a3f5a", "#9aa4c0", inner="#1c1e2a", sleeve=1.0)
    K.trousers(b, "#2c3048", "#9aa4c0", shoe="#1c1e2a", tie="#c8a050")
    chest(b, "#262a3a", "#c8a050", "#9aa2b4", z1=3.54, rows=5, w=1.52)
    shoulder(b, "#262a3a", "#c8a050", "#9aa2b4", rows=3)
    K.sash(b, "#8a2a2a", tails=0.2)
    hd, tr = m("cloth", "#3a3f5a", 0.9), m("cloth", "#9aa4c0", 0.85)
    F.sheet(b, lambda u, v: ((0.70 + 0.05 * math.sin(v * PI)) * math.sin(-1.75 + 3.5 * u), -(0.70 + 0.05 * math.sin(v * PI)) * math.cos(-1.75 + 3.5 * u) - 0.02, 3.96 + 0.53 * v + 0.02 * math.sin(u * 30) * (1 - v)), 40, 6, hd, "Head", th=0.05)       # face cloth
    b.sphere((0, 0.03, 4.62), 0.80, hd, "Head", scale=(1, 1, 0.98), seg=30, cut_below=0.30)
    for i in range(4):
        a = PI * 0.62 + i * 0.25 * PI
    F.sheet(b, lambda u, v: (math.sin(0.95 + (2 * PI - 1.9) * u) * (0.76 + 0.05 * v), -math.cos(0.95 + (2 * PI - 1.9) * u) * (0.76 + 0.05 * v), 4.98 - 1.05 * v), 44, 6, hd, "Head", th=0.05)
    Z.tube(b, [(math.sin(a) * 0.785, -math.cos(a) * 0.785, 4.93) for a in np.linspace(0, 2 * PI, 50)], 0.055, tr, "Head", seg=8)
    b.box((0, -0.80, 4.95), (0.42, 0.07, 0.20), m("metal", "#9aa2b4", 0.3, 1.0), "Head", bevel=0.03)
    for q in (1, -1):
        r = (0, 0.55 * q, 0)
        b.box((0.02 * q, 0.70 + 0.05 * q, 3.45), (0.15, 0.10, 3.0), m("gloss", "#1c1e2a", 0.3), "Torso", bevel=0.04, rot=r)
        b.cyl((0.78 * q, 0.70 + 0.05 * q, 4.74), 0.20, 0.06, m("metal", GOLD, 0.35, 1.0), "Torso", rot=r, seg=20)
        b.cyl((0.96 * q, 0.70 + 0.05 * q, 5.04), 0.075, 0.62, m("cloth", "#8a2a2a", 0.85), "Torso", rot=r, seg=12)
    K.star4(b, (-0.55, -0.74, 3.56), 0.18, m("metal", "#aab2c4", 0.3, 1.0))
    C.hands(b, skin)


def ninb(b, skin, rig=None):
    """Climber B: a long scarf, one big plate shoulder, knives on the chest strap, headband."""
    K.wrapped(b, "#7a3a2a", "#e0c89a", inner="#2a1c1a", sleeve=1.05)
    K.trousers(b, "#4a2a24", "#e0c89a", shoe="#241a18", tie="#3a7a7a")
    shoulder(b, "#3a2a24", "#e0a040", GOLD, rows=4, only=(-1,))
    shin(b, "#3a2a24", "#e0a040", GOLD)
    K.sash(b, "#3a7a7a", tails=0.3)
    F.skirt(b, "#7a3a2a", 2.12, 1.48, x=0.575, y=0.575, flare=0.18, hem=GOLD)
    le = m("leather", "#4a2c1a", 0.6)
    b.box((0, -0.02, 3.2), (0.24, 1.17, 2.45), le, "Torso", bevel=0.03, rot=(0, 0.72, 0))
    for k in range(4):
        K.kunai(b, (-0.62 + 0.40 * k, -0.68, 2.66 + 0.45 * k), m("metal", "#aab2c4", 0.3, 1.0), m("cloth", "#e0c89a", 0.8), "Torso", 0.36, rot=(PI, 0.72, 0))
    sc = m("knit", "#3a7a7a", 0.95)
    for ring in range(2):
        for i in range(26):
            a = 2 * PI * i / 26
            b.sphere((math.sin(a) * (0.80 + 0.05 * ring), -math.cos(a) * (0.60 + 0.04 * ring), 4.00 + 0.15 * ring + 0.03 * math.sin(a * 3)), 0.16, sc, "Torso", scale=(1, 1, 0.8), seg=9)
    for k in (0, 1):
        F.sheet(b, lambda u, v, k=k: (0.30 - 0.5 * k + (u * 2 - 1) * (0.17 + 0.05 * v) + 0.30 * v * (1 if k else -1) * 0.4, 0.66 + 0.85 * v + 0.12 * math.sin(v * 6 + k), 4.02 - 1.55 * v ** 1.2 + 0.05 * math.sin(v * 9)), 6, 18, sc, "Torso", th=0.05)
    headband(b, "#3a7a7a", tails=0.8)
    C.hands(b, skin)


def towna(b, skin, rig=None):
    """Townsman in winter: straw snow cape over a padded coat, wound leggings, mittens, a thick scarf."""
    K.wrapped(b, "#5a6a4a", "#e0d4b8", inner="#6a5a4a", sleeve=1.4)
    F.skirt(b, "#5a6a4a", 2.14, 1.20, x=0.60, y=0.60, flare=0.14)
    F.skirt(b, "#e0d4b8", 1.34, 1.22, x=0.70, y=0.70, flare=0.02)
    K.trousers(b, "#4a4038", "#c8b48a", shoe="#5a4630", tie="#8a6a40")
    C.scarf(b, "#b8482a", "#e8d8b0", tail=0.9)
    Z.obi(b, "#8a6a3a", h=0.26)
    for s, arm, _ in SIDES:
        for z in (3.6, 3.3, 3.0, 2.7):
            b.box((1.5 * s, 0, z), (1.10, 1.10, 0.045), m("cloth", "#46543a", 0.9), arm, bevel=0.02)
        b.box((1.5 * s, 0, 2.20), (0.98, 0.98, 0.44), m("knit", "#b8482a", 0.9), arm, bevel=0.16)


def townb(b, skin, rig=None):
    """Townswoman in winter: long quilted coat with a fur hem, a shawl over the shoulders, apron strings, mittens."""
    Z.kimono(b, "#7a4a7a", "#f0e2c8", sleeve=0.20, sleeve_z=2.60, trim="#f4ece0")
    Z.sandals(b, tabi="#e8dcc4", strap="#5a3a5a", sole="#6a4a30")
    F.skirt(b, "#4a2c4a", 2.05, 0.38, flare=0.12)
    F.skirt(b, "#7a4a7a", 2.10, 0.70, x=0.585, y=0.595, flare=0.15)
    F.skirt(b, "#f4ece0", 0.82, 0.62, x=0.68, y=0.69, flare=0.02, kind="knit")
    Z.obi(b, "#d8b04a", h=0.46, knot="#c85a3a")
    F.mantle(b, "#c85a3a", x=1.14, y=0.72, drop=0.62, kind="knit")
    for k in range(3):
        C.star(b, (0.36 * (k - 1), -0.80, 3.55), 0.10, m("cloth", "#f0e2c8", 0.85))
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.18), (0.96, 0.96, 0.44), m("knit", "#c85a3a", 0.9), arm, bevel=0.16)


# ---------- the things ----------
def broom(b):
    """Dad's broom: a long bamboo stick polished by ten years of hands, thick twig head, red cord bindings. Origin = upper hand."""
    ba, bd = m("plain", "#c8a25a", 0.45), m("plain", "#8a6a34", 0.55)
    Z.tube(b, [(0, 0, -2.6), (0, 0, 3.9)], 0.115, ba, seg=16)
    for z in (-2.5, -1.35, -0.2, 0.95, 2.1, 3.1):
        Z.tube(b, [(math.cos(a) * 0.118, math.sin(a) * 0.118, z) for a in np.linspace(0, 2 * PI, 20)], 0.026, bd, seg=6)
        b.sphere((0.12, 0, z + 0.05), 0.045, bd, seg=8)
    cl = m("cloth", "#b8281c", 0.8)
    for i in range(12):
        b.cyl((0, 0, -0.62 + 0.105 * i), 0.142, 0.085, cl if i % 2 else m("cloth", "#8a1c14", 0.8), seg=18)
    rnd = random.Random(7)
    tw = [m("canvas", c, 0.95) for c in ("#8a6030", "#a87a3e", "#6a4622", "#c0924e", "#b8864a")]
    for i in range(330):
        a, r = i * 2.39996, math.sqrt((i + 0.5) / 330)
        z0 = 3.05 + 0.25 * (1 - r)
        ln = rnd.uniform(1.75, 2.35)
        w = r * 0.70
        d = A([math.cos(a), math.sin(a) * 0.78])
        P = [(*(d * r * 0.17), z0), (*(d * (0.12 + w * 0.55)), z0 + ln * 0.42), (*(d * (0.05 + w * 1.08) + [rnd.uniform(-.05, .05), rnd.uniform(-.05, .05)]), z0 + ln)]
        Z.tube(b, P, lambda u: 0.034 * (1 - 0.55 * u), tw[i % 5], seg=5)
    for z, r in ((3.10, 0.24), (3.20, 0.255), (3.30, 0.275), (3.72, 0.40), (3.81, 0.43)):
        Z.tube(b, [(math.cos(a) * r, math.sin(a) * r * 0.86, z) for a in np.linspace(0, 2 * PI, 30)], 0.052, cl, seg=8)
    Z.tube(b, [(0.12, -0.02, -2.52), (0.20, 0, -2.75), (0.10, 0, -2.98), (-0.02, 0, -2.75), (0.10, 0, -2.55)], 0.03, cl, seg=6)


def umbrella(b, opened=True):
    """Oil-paper umbrella, river blue: ribs, a wave band, silver tip, a long tassel. Grip at the origin."""
    wd, si = m("gloss", "#3a2018", 0.3), m("metal", "#d0e4f0", 0.25, 1.0)
    Z.tube(b, [(0, 0, -0.9), (0, 0, 4.3)], 0.075, wd, seg=14)
    for i in range(9):
        b.cyl((0, 0, -0.50 + 0.11 * i), 0.10, 0.08, m("cloth", "#bfe0f0" if i % 2 else "#245a9a", 0.8), seg=16)
    b.sphere((0, 0, -0.95), 0.13, si, seg=16)
    b.cyl((0, 0, 4.42), 0.10, 0.5, si, radius2=0.004, seg=12)
    n = 24
    R, zt, zr = (2.55, 4.15, 3.05) if opened else (0.34, 4.12, 1.10)
    prof = lambda v: (0.10 + (R - 0.10) * v ** (1.0 if opened else 0.45), zt - (zt - zr) * (v ** 1.5 if opened else v))
    pa = [m("plain", c, 0.5) for c in ("#2a68b4", "#1c4c8c")]
    wh, dk = m("plain", "#dcecf6", 0.5), m("plain", "#0f2a52", 0.5)
    for k in range(n):
        a0, a1 = 2 * PI * k / n, 2 * PI * (k + 1) / n

        def fn(v0, v1, off, a0=a0, a1=a1):
            def f(u, v):
                v = v0 + (v1 - v0) * v
                a = a0 + (a1 - a0) * u
                r, z = prof(v)
                sag = 1 - (0.045 if opened else 0.35) * v * math.sin(PI * u)
                return (math.cos(a) * r * sag, math.sin(a) * r * sag, z + off)
            return f
        F.sheet(b, fn(0, 0.70, 0), 5, 8, pa[k % 2], th=0.03)
        F.sheet(b, fn(0.70, 0.86, 0), 5, 3, wh, th=0.03)
        F.sheet(b, fn(0.86, 1.0, 0), 5, 3, dk, th=0.03)
        Z.tube(b, [(math.cos(a0) * prof(v)[0], math.sin(a0) * prof(v)[0], prof(v)[1] - 0.05) for v in np.linspace(0, 1.0, 9)], 0.030, wd, seg=6)
        b.sphere((math.cos(a0) * prof(1)[0], math.sin(a0) * prof(1)[0], prof(1)[1]), 0.05, si, seg=8)
        if opened:
            v = 0.52
            Z.tube(b, [(math.cos(a0) * 0.10, math.sin(a0) * 0.10, 2.75), (math.cos(a0) * prof(v)[0], math.sin(a0) * prof(v)[0], prof(v)[1] - 0.06)], 0.020, wd, seg=5)
            am = (a0 + a1) / 2                                                                                         # wave arches on the pale band
            for q in (1.0, 0.6):
                r, z = prof(0.79)
                Z.tube(b, [(math.cos(am + math.cos(g) * 0.11 * q) * (r - math.sin(g) * 0.30 * q + 0.12), math.sin(am + math.cos(g) * 0.11 * q) * (r - math.sin(g) * 0.30 * q + 0.12), z + 0.05 + math.sin(g) * 0.14 * q) for g in np.linspace(0, PI, 9)], 0.018, m("plain", "#245a9a", 0.5), seg=5)
    if opened:
        b.cyl((0, 0, 2.75), 0.13, 0.16, si, seg=18)
    else:
        Z.tube(b, [(math.cos(a) * 0.35, math.sin(a) * 0.35, 1.9) for a in np.linspace(0, 2 * PI, 26)], 0.05, m("cloth", "#c8321f", 0.8), seg=8)
    rd = m("cloth", "#bfe0f0", 0.8)
    Z.tube(b, [(0, 0, -1.02), (0.10, 0, -1.30), (0.04, 0, -1.55)], 0.022, rd, seg=6)
    b.sphere((0.04, 0, -1.58), 0.07, si, seg=12)
    for k in range(10):
        a = k * PI / 5
        Z.tube(b, [(0.04 + math.cos(a) * 0.03, math.sin(a) * 0.03, -1.62), (0.04 + math.cos(a) * 0.07, math.sin(a) * 0.07, -2.05)], 0.014, rd, seg=5)


def lantern(b):
    """The shadow lantern: a six-sided plum lacquer frame with a curved roof, cut paper with bats and moons, hanging from a hooked stick."""
    fr, go = m("gloss", "#2a1238", 0.3), m("metal", GOLD, 0.3, 1.0)
    gl = m("glow", "#b45cff", 0.4, emit=1.6)
    Z.tube(b, [(0, 0, -0.6), (0, 0, 1.5), (0, -0.10, 1.95), (0, -0.55, 2.15), (0, -0.95, 1.95)], 0.07, fr, seg=10)
    for i in range(8):
        b.cyl((0, 0, -0.45 + 0.12 * i), 0.095, 0.09, m("cloth", "#8a5aa8" if i % 2 else "#d8b8e8", 0.8), seg=14)
    c = A([0, -0.95, 0.55])
    Z.tube(b, [c + [0, 0, 1.40], c + [0, 0, 1.05]], 0.02, go, seg=6)
    R = 0.62
    P = [(math.cos(k * PI / 3) * R, math.sin(k * PI / 3) * R) for k in range(6)]
    for k in range(6):
        x, y = P[k]
        x2, y2 = P[(k + 1) % 6]
        Z.tube(b, [c + [x, y, -0.62], c + [x, y, 0.62]], 0.045, fr, seg=8)
        for z in (-0.62, 0.0, 0.62):
            Z.tube(b, [c + [x, y, z], c + [x2, y2, z]], 0.040 if z else 0.022, fr, seg=6)
        F.sheet(b, lambda u, v, x=x, y=y, x2=x2, y2=y2: tuple(c + [(x + (x2 - x) * u) * 0.96, (y + (y2 - y) * u) * 0.96, -0.60 + 1.20 * v]), 2, 2, gl, th=0.01)
        mx, my = (x + x2) / 2 * 1.02, (y + y2) / 2 * 1.02
        ya = math.atan2(my, mx) + PI / 2
        b.sphere(tuple(c + [mx, my, 0.30]), 0.13, fr, scale=(1, 0.12, 1), rot=(0, 0, ya), seg=16)                                 # moon
        for q in (1, -1):                                                                                            # bat
            b.cyl(tuple(c + [mx + math.cos(ya) * 0.11 * q, my + math.sin(ya) * 0.11 * q, -0.30]), 0.12, 0.22, fr, radius2=0.004, seg=4, rot=(0, PI / 2 * q, ya))
        ex = 1.55
        F.sheet(b, lambda u, v, x=x, y=y, x2=x2, y2=y2: tuple(c + [(x + (x2 - x) * u) * (0.12 + ex * v), (y + (y2 - y) * u) * (0.12 + ex * v), 1.05 - 0.42 * v ** 0.6 + 0.10 * v ** 6 * (2 * abs(u - 0.5)) ** 2]), 6, 8, fr, th=0.04)
        Z.tube(b, [c + [x * (0.12 + ex * v), y * (0.12 + ex * v), 1.09 - 0.42 * v ** 0.6 + 0.12 * v ** 6] for v in np.linspace(0, 1, 9)], 0.035, go, seg=6)
        b.sphere(tuple(c + [x * 1.68, y * 1.68, 0.66]), 0.05, go, seg=8)
        Z.tube(b, [c + [x * 1.68, y * 1.68, 0.62], c + [x * 1.68, y * 1.68, 0.36]], 0.010, go, seg=5)
        b.cyl(tuple(c + [x * 1.68, y * 1.68, 0.30]), 0.05, 0.10, go, radius2=0.03, seg=10)
    b.sphere(tuple(c + [0, 0, 1.08]), 0.10, go, seg=12)
    b.cyl(tuple(c + [0, 0, -0.68]), 0.58, 0.10, fr, seg=6)
    for k in range(9):
        a = k * PI / 4.5
        Z.tube(b, [c + [math.cos(a) * 0.04, math.sin(a) * 0.04, -0.72], c + [math.cos(a) * 0.09, math.sin(a) * 0.09, -1.30]], 0.018, m("cloth", "#d8b8e8", 0.8), seg=5)


def sword(b):
    """The jade sword the happy winner grabs: a wide leaf blade with a glowing green heart, bamboo joints on the grip."""
    gl, st = m("glow", "#38f0a0", 0.3, emit=1.7), m("metal", "#cfeee0", 0.2, 1.0)
    go, jd = m("metal", GOLD, 0.3, 1.0), m("gloss", "#1a7a5a", 0.2)

    def blade(u, v):
        w = 0.36 * (0.75 + 0.55 * math.sin(v * PI * 0.9)) * (1 - max(0, (v - 0.72) / 0.28) ** 1.6)
        return ((u * 2 - 1) * w, 0, 0.95 + 4.0 * v)
    for y in (1, -1):
        F.sheet(b, lambda u, v, y=y: (blade(u, v)[0], y * 0.10 * (1 - abs(u * 2 - 1)) + 0.004 * y, blade(u, v)[2]), 8, 40, st, th=0.012)
        F.sheet(b, lambda u, v, y=y: (blade(u, v)[0] * 0.36, y * (0.115 - 0.03 * abs(u * 2 - 1)), 1.15 + 3.2 * v), 4, 30, gl, th=0.012)
        for k in range(5):
            Z.tube(b, [(0.05, y * 0.13, 1.4 + 0.55 * k), (0.20, y * 0.10, 1.62 + 0.55 * k), (0.24, y * 0.08, 1.85 + 0.55 * k)], lambda u: 0.022 * (1 - u) + 0.003, gl, seg=6)
    for s in (1, -1):
        Z.tube(b, [(0, 0, 0.86), (0.36 * s, 0, 0.80), (0.62 * s, 0, 1.02), (0.58 * s, 0, 1.22)], lambda u: 0.10 * (1 - 0.7 * u), go, seg=10)
    b.sphere((0, 0, 0.86), 0.20, jd, seg=20)
    for k in range(5):
        b.cyl((0, 0, -0.52 + 0.27 * k), 0.115, 0.24, jd, seg=16)
        b.cyl((0, 0, -0.39 + 0.27 * k), 0.135, 0.04, go, seg=16)
    b.sphere((0, 0, -0.74), 0.16, go, seg=16)


def stick(b, part="all"):
    """The boy's stick: a crooked branch with bark, two buds and a strip of red cloth. part = all | half (the grip) | tip."""
    bk, wd, cl = m("wood", "#6a4a2e", 0.85), m("plain", "#d8b078", 0.7), m("cloth", "#c8321f", 0.8)
    P = lambda t: A([0.10 * math.sin(t * 5.2) * t, 0.05 * math.sin(t * 9), -0.75 + 4.5 * t])
    r = lambda t: 0.125 * (1 - 0.45 * t) + 0.012 * math.sin(t * 40)
    a, e = {"all": (0, 1), "half": (0, 0.50), "tip": (0.50, 1)}[part]
    T = np.linspace(a, e, 40)
    Z.tube(b, [P(t) for t in T], lambda u: r(a + (e - a) * u), bk, seg=12)
    if part != "tip":
        for i in range(8):
            q = P(0.09 + 0.022 * i)
            b.cyl(tuple(q), 0.145, 0.09, cl if i % 2 else m("cloth", "#8a2014", 0.8), seg=14)
        F.sheet(b, lambda u, v: (0.12 + 0.55 * v, 0.05 + 0.10 * math.sin(v * 6), -0.28 - 0.35 * v + (u - 0.5) * 0.16), 3, 12, cl, th=0.03)
    for t, d in ((0.40, 1), (0.66, -1), (0.84, 1)):
        if a <= t <= e:
            q = P(t)
            Z.tube(b, [q, q + [0.20 * d, 0, 0.20], q + [0.24 * d, 0.03, 0.42]], lambda u: 0.05 * (1 - u) + 0.008, bk, seg=7)
            b.sphere(tuple(q + [0.24 * d, 0.03, 0.44]), 0.05, m("plain", "#7aa84a", 0.6), scale=(1, 1, 1.6), seg=8)
    if part != "all":
        t0, up = (0.50, 1) if part == "half" else (0.50, -1)
        rnd = random.Random(3)
        for k in range(14):
            g = k * 2.4
            q = P(t0) + [math.cos(g) * 0.055, math.sin(g) * 0.055, 0]
            Z.tube(b, [q, q + [rnd.uniform(-.02, .02), rnd.uniform(-.02, .02), up * rnd.uniform(0.08, 0.34)]], lambda u: 0.028 * (1 - u) + 0.003, wd, seg=5)


def lunch(b):
    """The lunch box: two lacquer boxes wrapped in a checked cloth with a big rabbit-ear knot; a chopstick case on top. Origin = the knot."""
    wd = m("gloss", "#8a2418", 0.3)
    c1, c2 = m("cloth", "#3a7ab0", 0.85), m("cloth", "#eee4cc", 0.85)
    for z in (-0.86, -0.46):
        b.box((0, 0, z), (1.30, 1.00, 0.36), wd, bevel=0.07)
        b.box((0, 0, z + 0.18), (1.34, 1.04, 0.05), m("metal", GOLD, 0.35, 1.0), bevel=0.02)
    n = 9
    for i in range(n):                                                                                                # the cloth, in checks
        for s in (1, -1):
            u0, u1 = i / n, (i + 1) / n
            for j in range(5):
                v0, v1 = j / 5, (j + 1) / 5
                mt = c1 if (i + j) % 2 else c2
                F.sheet(b, lambda u, v, u0=u0, u1=u1, v0=v0, v1=v1, s=s: (-0.69 + 1.38 * (u0 + (u1 - u0) * u), s * 0.535 + s * 0.02 * math.sin((v0 + (v1 - v0) * v) * 6), -1.06 + 0.44 * (v0 + (v1 - v0) * v) + 0.40 * (1 - abs(2 * (u0 + (u1 - u0) * u) - 1)) * (v0 + (v1 - v0) * v)), 3, 3, mt, th=0.02)
                F.sheet(b, lambda u, v, u0=u0, u1=u1, v0=v0, v1=v1, s=s: (s * 0.685, -0.53 + 1.06 * (u0 + (u1 - u0) * u), -1.06 + 0.44 * (v0 + (v1 - v0) * v) + 0.40 * (1 - abs(2 * (u0 + (u1 - u0) * u) - 1)) * (v0 + (v1 - v0) * v)), 3, 3, mt, th=0.02)
    for s in (1, -1):
        for q in (1, -1):
            F.sheet(b, lambda u, v, s=s, q=q: (s * (0.66 - 0.60 * v) + (u - 0.5) * 0.30 * (1 - v), q * (0.50 - 0.46 * v) + (u - 0.5) * 0.30 * (1 - v) * -q * s, -0.62 + 0.54 * v + 0.10 * math.sin(v * PI)), 4, 10, c1, th=0.03)
        F.sheet(b, lambda u, v, s=s: (s * (0.05 + 0.44 * v), 0.03 * math.sin(v * 5), 0.03 + 0.34 * math.sin(v * 2.2) + (u - 0.5) * 0.26 * math.sin(PI * min(1, v * 0.95 + 0.05)) ** 0.8), 5, 14, c2 if s > 0 else c1, th=0.03)
    b.sphere((0, 0, 0), 0.13, c1, seg=14)
    b.box((0, -0.36, -0.20), (0.95, 0.14, 0.10), m("wood", "#b88a50", 0.6), bevel=0.03)


def hat(b):
    """The straw hat: wide, low, woven in rings with a dark band, a mended tear and a cord. Origin = centre of the head."""
    hm, bd = m("canvas", "#d0a95c", 0.9), m("cloth", "#5a2a1e", 0.8)
    sc = [m("canvas", c, 0.95) for c in ("#b88f48", "#a07a3a", "#e0c07a")]
    top, rim, zt, zr = 0.05, 1.72, 1.28, 0.34
    f = lambda u: (top + (rim - top) * u, zt - (zt - zr) * u ** 1.05)
    F.sheet(b, lambda u, v: (math.sin(2 * PI * u) * f(v)[0], -math.cos(2 * PI * u) * f(v)[0], f(v)[1] + 0.02 * math.sin(u * 2 * PI * 3) * v), 72, 12, hm, th=0.05)
    for k in range(18):
        r, z = f(0.05 + 0.95 * k / 17)
        Z.tube(b, [(math.sin(a) * r, -math.cos(a) * r, z + 0.03 + 0.02 * math.sin(a * 3) * r / 1.7) for a in np.linspace(0, 2 * PI, 72)], 0.026, sc[k % 3], seg=6)
    for k in range(48):
        a = k * PI / 24
        Z.tube(b, [(math.sin(a) * f(u)[0], -math.cos(a) * f(u)[0], f(u)[1] + 0.035) for u in np.linspace(0.05, 1, 9)], 0.014, sc[(k + 1) % 3], seg=5)
    r, z = f(0.42)
    F.sheet(b, lambda u, v: (math.sin(2 * PI * u) * (f(0.36 + 0.10 * v)[0]), -math.cos(2 * PI * u) * (f(0.36 + 0.10 * v)[0]), f(0.36 + 0.10 * v)[1] + 0.06), 60, 3, bd, th=0.04)
    rnd = random.Random(2)
    for i in range(60):                                                                                               # loose straws on the rim
        a = rnd.uniform(0, 2 * PI)
        Z.tube(b, [(math.sin(a) * 1.68, -math.cos(a) * 1.68, zr + 0.02), (math.sin(a) * 1.86, -math.cos(a) * 1.86, zr - rnd.uniform(0.02, 0.12))], 0.013, sc[i % 3], seg=4)
    for k in range(5):                                                                                                # the mended tear
        a = 0.62 + 0.012 * k
        p0, p1 = f(0.55 + 0.07 * k), f(0.58 + 0.07 * k)
        Z.tube(b, [(math.sin(a - 0.09) * p0[0], -math.cos(a - 0.09) * p0[0], p0[1] + 0.07), (math.sin(a + 0.09) * p1[0], -math.cos(a + 0.09) * p1[0], p1[1] + 0.07)], 0.018, m("cloth", "#c8321f", 0.8), seg=5)
    for s in (1, -1):
        Z.tube(b, [(0.69 * s, -0.10, 0.66), (0.70 * s, -0.22, 0.0), (0.48 * s, -0.56, -0.56), (0, -0.72, -0.68)], 0.025, bd, seg=6)


def sandals_(b):
    """An empty pair of straw sandals."""
    so, st = m("canvas", "#c8a468", 0.9), m("cloth", "#a8321f", 0.8)
    for s in (1, -1):
        x = 0.56 * s
        b.box((x, 0, 0.08), (0.80, 1.50, 0.15), so, bevel=0.07)
        for k in range(11):
            b.box((x, -0.66 + k * 0.132, 0.10), (0.82, 0.07, 0.13), m("canvas", "#a8844a", 0.9), bevel=0.02)
        for q in (1, -1):
            Z.tube(b, [(x, -0.46, 0.16), (x + 0.20 * q, -0.20, 0.42), (x + 0.36 * q, 0.22, 0.30), (x + 0.37 * q, 0.40, 0.14)], 0.055, st, seg=8)


THINGS = {"Broom": broom, "Umbrella": umbrella, "UmbrellaShut": lambda b: umbrella(b, False), "Lantern": lantern, "Sword": sword, "Stick": stick, "StickHalf": lambda b: stick(b, "half"), "StickTip": lambda b: stick(b, "tip"), "Lunch": lunch, "Hat": hat, "Sandals": sandals_}

CAST = {  # name: (outfit, hair, hair colour, streak, skin)
    "hero": (hero, "anime_pup", "#3a241c", None, "#f0c09a"), "shad": (shad, "anime_glam", "#4a22a8", "#b48aff", "#2c1a4e"),
    "dad": (dad, "anime_dad", "#4a3024", None, "#dba27a"), "dad0": (dad0, "anime_dad", "#38221a", None, "#e4ae86"),
    "rain": (rain, "anime_wet", "#2a5a9a", "#9ad0f0", "#dcc8bc"), "lady": (lady, "anime_granny", "#e4dcea", None, "#e0b498"),
    "mom": (mom, "anime_bangbob", "#5a2e1c", None, "#f0c4a0"), "baby": (baby, "anime_tuft", "#3a241c", None, "#f4c8a4"),
    "nina": (nina, None, "#241c20", None, "#dca880"), "ninb": (ninb, "anime_storm", "#e0a040", None, "#c88c64"),
    "towna": (towna, "anime_topknot", "#3a2820", None, "#dca880"), "townb": (townb, "anime_buns", "#4a2c1c", None, "#e8bc96"),
}


def anime_bangbob(h):
    """Mom: a soft bob to the jaw, tucked in at the tips, a side-swept fringe."""
    line = H.hairline(0.42, -0.1, -0.45)
    h.cap(line, off=0.06)
    for ring in range(2):
        for i in range(16):
            az = 0.78 + (2 * PI - 1.56) * (i + 0.5 * ring) / 15.5
            az = az - 2 * PI if az > PI else az
            t = np.linspace(0, 1, 20)
            end = H.z_to_s(-0.56 + 0.20 * ring + h.u(-0.05, 0.05))
            h.lock(H.scalp(az, 0.08 + (end - 0.08) * t, 0.09 + 0.06 * ring + 0.20 * np.sin(t * PI * 0.85) ** 2 - 0.10 * np.clip((t - 0.8) / 0.2, 0, 1)), 0.36, full=0.45, root=0.5, grooves=3)
    h.bangs(((0.35, -0.90, 0.02, 0.30), (0.35, -0.52, 0.14, 0.32), (0.35, -0.12, 0.22, 0.32), (0.40, 0.30, 0.22, 0.30), (0.45, 0.78, 0.04, 0.30)), off=0.11)


def anime_tuft(h):
    """The baby: a few soft locks."""
    h.cap(H.hairline(0.48, 0.30, 0.0), off=0.02, shade=0.7)
    for az, up, ln in ((0, 2.4, 0.42), (2.2, 1.6, 0.34), (-2.0, 1.8, 0.36), (0.9, 1.6, 0.30)):
        h.spike(az, 0.06, H.rad(az, up), ln, 0.24, bend=(0.2, 0.25, -0.3))
    h.bangs(((0.0, -0.2, 0.36, 0.22), (0.1, 0.25, 0.38, 0.20)), off=0.05)


H.STYLES.update(anime_bangbob=anime_bangbob, anime_tuft=anime_tuft)


def main(names):
    for w in names or [*CAST, "props"]:
        L.reset()
        if w == "props":
            for n, fn in THINGS.items():
                b = L.Builder()
                fn(b)
                b.to_object(n)
        else:
            rig = L.make_rig("CastRig")
            b = L.Builder(L.BONES)
            fn, st, col, streak, sk = CAST[w]
            skin = L.mat("skin", sk, 0.55)
            fn(b, skin, rig)
            b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
            if st:
                H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c8321f", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
            C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"nj_{w}.glb"))
        print("built:", w)


if __name__ == "__main__":
    main(sys.argv[1:])
