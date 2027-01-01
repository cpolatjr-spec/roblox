"""New clothes for the people of "Every Kid Gets a DEMON" (the user liked everything but the first outfits).
Set A = dark ritual fantasy (cloaks, plates, runes that glow in the colour of each demon). Set B = streetwear in the same colours.

Run: .venv/bin/python blender/build_blood_outfits.py [theoA theoB ...]  -> assets/kq_<name><set>.glb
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
import build_arena_cast as AR  # noqa: E402
import build_blood_cast as BC  # noqa: E402
from clothes import SIDES, m, shade  # noqa: E402

PI = math.pi
OUT = BC.OUT
met = lambda c, r=0.32: m("metal", c, r, 1.0)
glow = lambda c: m("glow", c, 0.4, emit=1.0)
X90 = (PI / 2, 0, 0)


def line(b, pts, r, mt, bone="Torso", seg=6, flat=1.0):
    Z.tube(b, pts, r, mt, bone, seg=seg, flat=flat)


def ring(b, c, r, w, mt, bone="Torso", n=36):
    t = np.linspace(0, 2 * PI, n)
    line(b, np.stack([c[0] + np.cos(t) * r, np.full(n, c[1]), c[2] + np.sin(t) * r], -1), w, mt, bone)


def edge(b, x, z0, z1, mt, bone, w=1.06, r=0.022, y=None):
    """a glowing seam down the outside of an arm or leg"""
    line(b, [(x, y if y is not None else -w / 2 - 0.02, z) for z in np.linspace(z0, z1, 6)], r, mt, bone)


def gauntlet(b, s, arm, mt, trim, gl=None, big=1.0, z0=1.92, z1=2.98):
    """plates over forearm and fist"""
    x = 1.5 * s
    for k in range(4):
        z = z0 + (z1 - z0) * (k + 0.5) / 4
        w = (1.06 + 0.07 * (3 - k) * 0.6 + 0.04 * (k == 3)) * big
        b.box((x, 0, z), (w, w, (z1 - z0) / 4 + 0.05), mt, arm, bevel=0.07, rot=(0.03 * (-1) ** k, 0, 0))
        b.box((x, 0, z + (z1 - z0) / 8), (w + 0.05, w + 0.05, 0.045), trim, arm, bevel=0.015)
    for k in range(4):                                                                    # knuckles
        b.sphere((x + (k - 1.5) * 0.24 * big, -0.56 * big, z0 + 0.10), 0.13 * big, trim, arm, scale=(0.9, 0.6, 0.9), seg=12)
    if gl:
        edge(b, x, z0 + 0.24, z1 - 0.04, gl, arm, w=1.20 * big)


def spaulder(b, s, arm, mt, trim, layers=3, r=0.70, spikes=None):
    """a shoulder of sharp plates on one side"""
    x = 1.5 * s
    for k in range(layers):
        z, rr = 3.72 + 0.16 * k, r * (1.08 - 0.10 * k)
        b.sphere((x + 0.06 * s, 0, z), rr, mt, arm, scale=(1.02, 1.02, 0.62), seg=10, cut_below=0.0, rot=(0, 0.20 * s, 0.3), smooth=False)
        t = np.linspace(0, 2 * PI, 11)
        line(b, [(x + 0.06 * s + math.cos(a + 0.3) * rr * 1.03, math.sin(a + 0.3) * rr * 1.03, z - math.cos(a + 0.3) * rr * 0.20 * s) for a in t], 0.030, trim, arm)
    if spikes:
        for q, ln in ((-0.34, 0.5), (0.0, 0.8), (0.34, 0.5)):
            b.cyl((x + 0.42 * s, q, 4.22), 0.12, ln, spikes, arm, radius2=0.005, seg=7, rot=(-q, 0.7 * s, 0), smooth=False)


def plates(b, mt, trim, z0=2.45, z1=3.85, w=1.72):
    """a breastplate made of two halves and a belly of bands"""
    for s in (1, -1):
        b.box((0.43 * s, -0.56, (z1 + 3.05) / 2), (w / 2, 0.20, z1 - 3.05), mt, "Torso", bevel=0.09, rot=(0.0, 0.06 * s, -0.10 * s))
        line(b, [(0.06 * s, -0.69, z1 - 0.06), (w / 2 * s, -0.62, z1 - 0.10), ((w / 2 + 0.02) * s, -0.62, 3.12), (0.10 * s, -0.69, 3.02)], 0.028, trim)
    for k in range(3):
        b.box((0, -0.55, 2.92 - 0.20 * k), (w * (0.84 - 0.05 * k), 0.17, 0.19), mt, "Torso", bevel=0.05)
        b.box((0, -0.64, 2.83 - 0.20 * k), (w * (0.84 - 0.05 * k), 0.03, 0.028), trim, "Torso", bevel=0.005)
    b.box((0, 0.56, 3.1), (1.7, 0.14, 1.6), mt, "Torso", bevel=0.08)


def greaves(b, mt, trim, boot="#16141a"):
    C.boots(b, boot, top=1.0)
    for s, _, leg in SIDES:
        b.box((0.5 * s, -0.50, 0.92), (0.70, 0.16, 0.90), mt, leg, bevel=0.07)
        b.sphere((0.5 * s, -0.53, 1.44), 0.28, mt, leg, scale=(1.05, 0.55, 1.0), seg=8, smooth=False)
        ring(b, (0.5 * s, -0.56, 1.44), 0.27, 0.025, trim, leg, 20)
        b.box((0.5 * s, -0.60, 0.92), (0.06, 0.05, 0.80), trim, leg, bevel=0.01)


def sash(b, col, hem, x=0.0, w=0.62, z1=0.75, mark=None):
    """a long strip of cloth hanging from the belt, in front and behind"""
    for y in (-1, 1):
        F.sheet(b, lambda u, v, y=y: ((u - 0.5) * w * (1 + 0.25 * v) + x, y * (0.66 + 0.10 * v + 0.03 * math.sin(u * 9 + v * 4)), 2.14 + (z1 - 2.14 - 0.16 * (1 - abs(2 * u - 1))) * v), 14, 14, m("cloth", col, 0.9), "Torso", th=0.05)
        F.sheet(b, lambda u, v, y=y: ((u - 0.5) * w * 1.25 + x, y * 0.775, z1 + 0.12 + 0.05 * v - 0.16 * (1 - abs(2 * u - 1))), 14, 1, m("cloth", hem, 0.8), "Torso", th=0.05)
    if mark:
        ring(b, (x, -0.77, 1.42), 0.15, 0.022, mark)
        line(b, [(x, -0.78, 1.64), (x, -0.78, 1.20)], 0.022, mark)


def scarfflow(b, col, c2=None, ln=2.6, side=1):
    """a big scarf with one end that flies behind"""
    mt = m("cloth", col, 0.85)
    t = np.linspace(0, 2 * PI, 50)
    for k in range(3):
        line(b, np.stack([np.sin(t) * (0.86 - 0.06 * k), -np.cos(t) * (0.68 - 0.05 * k) + 0.03, 3.98 + 0.17 * k + 0.05 * np.sin(t * 2 + k * 1.7)], -1), 0.155, mt, seg=10, flat=0.9)
    for q in range(2):
        def f(u, v, q=q):
            return (side * (0.45 + 0.25 * q + v * (0.55 + 0.4 * q) + (u - 0.5) * (0.42 + 0.2 * v)), 0.62 + v * 0.75 * (1 + 0.3 * q) + 0.10 * math.sin(v * 7 + q * 2 + u), 4.02 - ln * v * (0.80 + 0.12 * q) + 0.10 * math.sin(v * 8 + q))
        F.sheet(b, f, 8, 30, mt, th=0.05)
        if c2:
            F.sheet(b, lambda u, v, f=f: f(u, 0.90 + 0.07 * v), 8, 2, m("cloth", c2, 0.8), th=0.08)


def turtleneck(b, col):
    mt = m("knit", col, 0.95)
    for k in range(3):
        t = np.linspace(0, 2 * PI, 44)
        line(b, np.stack([np.sin(t) * 0.66, -np.cos(t) * 0.60, np.full(44, 4.02 + 0.10 * k)], -1), 0.085, mt, seg=8)


def arms(b, col, kind="cloth", z0=2.25):
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, (z0 + 4.0) / 2), (1.03, 1.04, 4.0 - z0), m(kind, col, 0.9), arm, bevel=0.12, seg=4)
        C.folds(b, m(kind, col, 0.9), arm, 1.5 * s, (2.96, 3.10), 0.9, y=-0.51)


# ================= SET A: dark ritual fantasy =================
def theoA(b, skin, rig):
    """Torn black travelling cloak with a golden lining, dark ochre gambeson, a lantern, pale runes."""
    gl, go, le = glow("#cfe0ff"), met("#c8923c"), "#4a2c1c"
    b.box((0, 0, 3.0), (2.04, 1.08, 2.0), m("canvas", "#b87a18", 0.9), "Torso", bevel=0.11, seg=4)
    for k in range(5):
        for s in (1, -1):
            line(b, [(0.10 * s, -0.56, 2.52 + 0.28 * k), (0.92 * s, -0.55, 2.66 + 0.28 * k)], 0.022, m("cloth", "#6a4410", 0.9))
    arms(b, "#26222a")
    AR.strap(b, (-0.95, 2.50), (0.78, 4.00), le, w=0.20)
    AR.strap(b, (0.95, 2.50), (-0.78, 4.00), le, w=0.20, buckle=False)
    b.cyl((0, -0.72, 3.26), 0.27, 0.09, go, rot=X90, seg=8, bone="Torso", smooth=False)
    ring(b, (0, -0.78, 3.26), 0.17, 0.024, gl); line(b, [(0, -0.79, 3.50), (0, -0.79, 3.02)], 0.024, gl)
    F.belt(b, m("leather", le, 0.6), go)
    F.skirt(b, "#b87a18", 2.16, 1.26, x=0.56, y=0.60, flare=0.24, hem="#c8923c")
    C.trousers(b, "#26222a", "canvas"); greaves(b, m("leather", "#3a2418", 0.5), go, "#2a1a14")
    F.bracers(b, m("leather", le, 0.5), go, z0=2.28, z1=2.96)
    F.cloak(b, "#1c1a22", lining="#a87014", hem=None, top=1.12, bottom=1.85, z1=0.45, torn=0.7)
    F.mantle(b, "#1c1a22", drop=0.52, x=1.22, y=0.78)
    C.hood(b, m("cloth", "#1c1a22", 0.9), m("canvas", "#a87014", 0.9))
    b.sphere((0.42, -0.74, 3.92), 0.11, go, "Torso", seg=10)
    lx = 1.00                                                                                # the lantern on his belt
    b.cyl((lx, -0.52, 1.66), 0.17, 0.34, glow("#ffb648"), "Torso", seg=10)
    for z in (1.46, 1.86):
        b.cyl((lx, -0.52, z), 0.22, 0.07, go, "Torso", seg=10)
    for a in range(5):
        b.cyl((lx + math.cos(a * 1.257) * 0.19, -0.52 + math.sin(a * 1.257) * 0.19, 1.66), 0.018, 0.40, go, "Torso", seg=6)
    C.hands(b, skin)


def ollieA(b, skin, rig):
    """A keeper of the fire: heavy quilted coat, fur on the shoulders, bronze plates, ember runes."""
    gl, br = glow("#ff7a1c"), met("#a8642c")
    b.box((0, 0, 3.0), (2.12, 1.18, 2.0), m("canvas", "#3a2420", 0.9), "Torso", bevel=0.14, seg=4)
    arms(b, "#5a2c1c", "canvas")
    plates(b, met("#5c3a28", 0.45), br)
    ring(b, (0, -0.73, 3.45), 0.20, 0.032, gl); [line(b, [(math.cos(a) * 0.20, -0.73, 3.45 + math.sin(a) * 0.20), (math.cos(a) * 0.34, -0.72, 3.45 + math.sin(a) * 0.34)], 0.026, gl) for a in np.arange(8) * PI / 4]
    F.belt(b, m("leather", "#2e1c14", 0.6), br, h=0.34)
    BC.longcoat(b, "#5a2c1c", "#2a1614", z1=0.72, flare=0.36, hem="#a8642c", op=0.22)
    C.trousers(b, "#241c1c", "canvas"); C.boots(b, "#2a1a14", trim="#a8642c", top=1.0)
    for s, arm, _ in SIDES:
        gauntlet(b, s, arm, m("leather", "#3a2218", 0.5), br, gl, 1.0, z0=2.20)
        edge(b, 0.5 * s + 0.55 * s, 0.9, 2.0, gl, "LeftLeg" if s > 0 else "RightLeg", y=-0.90) if False else None
    th = np.linspace(0, 2 * PI, 90, endpoint=False)
    P = [(math.sin(a) * 1.16, -math.cos(a) * 0.74 + 0.04, 3.98 - 0.10 * abs(math.sin(a))) for a in th]
    b.fur = [("Torso", C.fur([(x, -y, z) for x, y, z in P], [(x, -y, 0.5) for x, y, z in P], 0.44), "#7a5a40")]
    C.hands(b, skin)


def runnerA(b, skin, rig):
    """Light silver scale, bare shoulders wrapped in bandage, split skirt, a long pale scarf that is always moving, cyan runes."""
    gl, si, dk = glow("#7ae8ff"), met("#b4bcc8"), "#23262e"
    b.box((0, 0, 3.0), (1.98, 1.02, 2.0), m("cloth", dk, 0.9), "Torso", bevel=0.10, seg=4)
    F.scales(b, [si, met("#8a94a4"), met("#d0d8e0")], "Torso", 0, 0.98, 0.53, 2.50, 3.72, step=0.26)
    for s, arm, leg in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.0), (0.94, 0.94, 1.9), skin, arm, bevel=0.1)
        for k in range(5):
            b.box((x, 0, 3.30 + 0.14 * k), (1.02, 1.03, 0.12), m("canvas", ("#c8ccd2", "#9aa0aa")[k % 2], 0.95), arm, bevel=0.04, rot=(0.08 * (-1) ** k, 0.06, 0))
        gauntlet(b, s, arm, met("#5a6474"), si, gl, 0.96, z0=2.18, z1=2.96)
        F.scales(b, [si, met("#8a94a4")], leg, 0.5 * s, 0.53, 0.56, 1.66, 2.10, step=0.26)
    spaulder(b, -1, "RightArm", met("#6a7486"), si, 2, 0.66)
    F.belt(b, m("leather", "#15171c", 0.5), si, pouches=False)
    sash(b, "#c8d4dc", "#4ab8d8", w=0.66, z1=0.80, mark=gl)
    C.trousers(b, dk, "cloth"); greaves(b, met("#6a7486"), si, "#1a1c22")
    for s, _, leg in SIDES:                                                                   # wings of steel on the ankles
        for k in range(3):
            line(b, [(0.5 * s + 0.50 * s, 0.10, 0.62 + 0.14 * k), (0.5 * s + 0.66 * s, 0.50 + 0.1 * k, 0.84 + 0.2 * k), (0.5 * s + 0.62 * s, 0.80 + 0.14 * k, 1.12 + 0.24 * k)], lambda u: 0.085 * (1 - 0.9 * u), si, leg, flat=0.35)
    scarfflow(b, "#d8e0e6", "#4ab8d8", ln=2.9, side=1)
    C.hands(b, skin)


def fistA(b, skin, rig):
    """A young smith of storms: open vest, bare arms, one shoulder of black iron, gauntlets as big as his head with lightning in the seams."""
    gl, ir, tr = glow("#4ad8ff"), met("#3a4250", 0.45), met("#8a94a8")
    b.box((0, 0, 3.0), (1.96, 1.0, 2.0), skin, "Torso", bevel=0.10, seg=4)
    vt = m("leather", "#2a2230", 0.55)
    for s in (1, -1):
        b.box((0.70 * s, 0, 3.0), (0.70, 1.14, 2.02), vt, "Torso", bevel=0.09, seg=4)
        line(b, [(0.35 * s, -0.59, 2.1), (0.35 * s, -0.59, 3.9)], 0.030, tr)
    b.box((0, 0.5, 3.0), (1.9, 0.16, 2.0), vt, "Torso", bevel=0.05)
    for k in range(4):                                                                        # bandage round the belly
        b.box((0, 0, 2.38 + 0.13 * k), (2.00, 1.05, 0.12), m("canvas", ("#b8b0a0", "#98907e")[k % 2], 0.95), "Torso", bevel=0.03, rot=(0.03 * (-1) ** k, 0.02 * (-1) ** k, 0))
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.05), (0.97, 0.97, 1.9), skin, arm, bevel=0.1)
        gauntlet(b, s, arm, ir, tr, gl, 1.28, z0=1.80, z1=2.92)
        for q in (-0.42, 0.0, 0.42):
            edge(b, x + q, 2.0, 2.8, gl, arm, w=1.48, r=0.026)
        b.box((x, 0, 3.50), (1.01, 1.01, 0.13), m("leather", "#2a2230", 0.5), arm, bevel=0.03)
    spaulder(b, 1, "LeftArm", ir, tr, 3, 0.74, spikes=tr)
    AR.strap(b, (-0.85, 2.60), (0.80, 4.00), "#1c161e", w=0.22)
    F.belt(b, m("leather", "#1c161e", 0.5), tr, h=0.34)
    F.skirt(b, "#22304a", 2.14, 0.96, x=0.56, y=0.60, flare=0.34, hem="#8a94a8")
    C.trousers(b, "#1e1c26", "canvas"); greaves(b, ir, tr)
    scarfflow(b, "#2a4a7a", None, ln=2.0, side=-1)


def danteA(b, skin, rig):
    """The chosen one: a long black coat with blood-red lining, feathers of black steel on the shoulders, high collar, silver, burning seams."""
    gl, si, bk, re = glow("#ff2a1c"), met("#c0c4d0"), "#141118", "#8a1018"
    mt = m("cloth", bk, 0.85)
    b.box((0, 0, 3.0), (2.06, 1.14, 2.0), mt, "Torso", bevel=0.10, seg=4)
    plates(b, met("#2a2630", 0.4), met("#8a1a20"))
    for k in range(3):
        line(b, [(-0.15 + 0.15 * k, -0.74, 3.72), (-0.02 + 0.04 * k, -0.76, 3.40), (-0.15 + 0.15 * k, -0.74, 3.10)], 0.022, gl)
    for s in (1, -1):                                                                           # collar, like two blades
        F.sheet(b, lambda u, v, s=s: (s * (0.50 + 0.26 * v + 0.06 * u), -0.46 + 1.0 * u, 3.98 + (0.34 + 0.52 * u) * v), 10, 6, mt, th=0.06)
        F.sheet(b, lambda u, v, s=s: (s * (0.45 + 0.26 * v + 0.06 * u), -0.46 + 1.0 * u, 3.98 + (0.34 + 0.52 * u) * v), 10, 6, m("cloth", re, 0.8), th=0.03)
    F.sheet(b, lambda u, v: ((u - 0.5) * (1.10 + 0.5 * v), 0.54 + 0.10 * v, 3.98 + 0.86 * v), 10, 6, mt, th=0.07)
    arms(b, bk)
    for s, arm, _ in SIDES:
        gauntlet(b, s, arm, met("#26222c", 0.4), si, gl, 0.98, z0=2.02)
        r = np.random.default_rng(3)
        for j in range(4):                                                                       # rows of blades
            for k in range(7):
                a = (k - 3) * 0.36
                p = (1.5 * s + s * (0.28 + 0.08 * j), math.sin(a) * 0.62, 4.06 - 0.16 * j)
                ln = 0.66 + 0.16 * r.random() - 0.04 * j
                d = (s * (0.85 - 0.05 * j), math.sin(a) * 0.55, 0.16 - 0.34 * j)
                line(b, [p, tuple(p[i] + d[i] * ln * 0.55 for i in range(3)), tuple(p[i] + d[i] * ln + (0, 0, -0.10)[i] for i in range(3))], lambda u: 0.13 * (1 - 0.92 * u ** 1.6), met(("#1c1820", "#2c2632", "#5a1218")[(j + k) % 3], 0.35), arm, seg=6, flat=0.35)
    F.belt(b, m("leather", "#0e0c10", 0.4), si, pouches=False)
    line(b, [(-0.7, -0.62, 2.14), (-0.45, -0.72, 1.86), (0.0, -0.74, 1.80), (0.42, -0.70, 1.92), (0.62, -0.62, 2.14)], 0.040, si)
    BC.longcoat(b, bk, re, z1=0.28, flare=0.66, torn=0.10, op=0.24)
    C.trousers(b, "#1c181e", "cloth"); greaves(b, met("#26222c", 0.4), si)
    C.hands(b, m("leather", "#17141a", 0.5))


def mayorA(b, skin, rig):
    """Keeper of time: a midnight robe with golden gears, heavy shoulder plates, a tall collar, keys, no hat but the same wide-open eyes."""
    gl, go, dk = glow("#ffc040"), met("#d09a3c"), "#1c2030"
    b.box((0, 0, 3.0), (2.10, 1.16, 2.0), m("cloth", dk, 0.85), "Torso", bevel=0.12, seg=4)
    b.box((0, -0.60, 3.0), (0.74, 0.08, 1.96), m("cloth", "#3a2a5a", 0.8), "Torso", bevel=0.03)
    for s in (1, -1):
        b.box((0.40 * s, -0.63, 3.0), (0.07, 0.06, 1.96), go, "Torso", bevel=0.015)
    for (x, z, r, n) in ((0, 3.30, 0.33, 14), (0.30, 2.78, 0.19, 10), (-0.26, 2.72, 0.14, 8)):                     # gears
        b.cyl((x, -0.68, z), r * 0.84, 0.07, go, "Torso", rot=X90, seg=30); b.cyl((x, -0.73, z), r * 0.52, 0.05, m("gloss", "#14121c", 0.3), "Torso", rot=X90, seg=24)
        for k in range(n):
            a = 2 * PI * k / n
            b.box((x + math.cos(a) * r * 0.92, -0.68, z + math.sin(a) * r * 0.92), (r * 0.24, 0.07, r * 0.24), go, "Torso", bevel=0.008, rot=(0, -a, 0), seg=1)
    line(b, [(0, -0.77, 3.30), (0, -0.77, 3.45)], 0.022, gl); line(b, [(0, -0.77, 3.30), (0.10, -0.77, 3.24)], 0.022, gl)
    arms(b, dk)
    F.pauldron(b, met("#2c3044", 0.4), go, layers=3, r=0.76)
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 2.42), (1.30, 1.31, 0.52), m("cloth", "#3a2a5a", 0.8), arm, bevel=0.08)
        b.box((1.5 * s, 0, 2.20), (1.36, 1.37, 0.09), go, arm, bevel=0.03)
        for k in range(3):
            edge(b, 1.5 * s + (k - 1) * 0.30, 2.30, 2.62, gl, arm, w=1.32, r=0.02)
        F.sheet(b, lambda u, v, s=s: (s * (0.52 + 0.20 * v), -0.34 + 0.9 * u, 4.0 + (0.30 + 0.44 * u) * v), 10, 5, m("cloth", dk, 0.85), th=0.07)
    F.sheet(b, lambda u, v: ((u - 0.5) * (1.1 + 0.4 * v), 0.56 + 0.06 * v, 4.0 + 0.74 * v), 10, 5, m("cloth", dk, 0.85), th=0.07)
    F.belt(b, m("leather", "#14121a", 0.5), go, h=0.30, pouches=False)
    for k in range(4):                                                                             # keys
        x = -0.90 + 0.14 * k
        ring(b, (x, -0.70, 1.94), 0.07, 0.018, go, n=14); line(b, [(x, -0.70, 1.87), (x + 0.02, -0.72, 1.50 - 0.05 * (k % 2))], 0.022, go); b.box((x + 0.06, -0.72, 1.54), (0.10, 0.03, 0.05), go, "Torso", bevel=0.005, seg=1)
    F.skirt(b, dk, 2.16, 0.30, x=0.57, y=0.62, flare=0.44, hem="#d09a3c")
    sash(b, "#3a2a5a", "#d09a3c", w=0.72, z1=0.55, mark=gl)
    C.boots(b, "#14121a", top=0.8)
    F.cloak(b, "#14161f", lining="#3a2a5a", top=1.15, bottom=1.8, z1=0.25)
    C.hands(b, skin)


# ================= SET B: streetwear =================
def panel(b, cols, kind="canvas", gl=None, zip_=True, collar=True, w=2.16, d=1.16):
    """a roomy jacket in two colours"""
    c1, c2 = cols
    b.box((0, 0, 3.02), (w, d, 1.86), m(kind, c1, 0.7), "Torso", bevel=0.14, seg=4)
    b.box((0, 0, 3.58), (w + 0.03, d + 0.03, 0.78), m(kind, c2, 0.7), "Torso", bevel=0.13, seg=4)
    C.ribs(b, m("knit", shade(c1, 0.6), 0.95), "Torso", 0, 2.14, w - 0.06, d - 0.04, 0.22, 24)
    if zip_:
        b.box((0, -d / 2 - 0.02, 3.05), (0.12, 0.05, 1.80), m("plain", "#101014", 0.8), "Torso", bevel=0.01)
        C.zipper(b, 2.2, 3.88, -d / 2 - 0.05, met("#c0c4cc"), gl or met("#c0c4cc"))
    for s, arm, _ in SIDES:
        b.box((1.5 * s, 0, 3.10), (1.16, 1.16, 1.76), m(kind, c1, 0.7), arm, bevel=0.17, seg=4)
        b.box((1.5 * s, 0, 3.68), (1.185, 1.185, 0.62), m(kind, c2, 0.7), arm, bevel=0.15, seg=4)
        C.folds(b, m(kind, c1, 0.7), arm, 1.5 * s, (2.62, 2.80, 2.98), 1.0, y=-0.57)
        C.ribs(b, m("knit", shade(c1, 0.6), 0.95), arm, 1.5 * s, 2.28, 0.98, 0.98, 0.20, 12)
        b.box((0.62 * s, -d / 2 - 0.02, 2.55), (0.46, 0.06, 0.07), m("plain", "#101014", 0.8), "Torso", bevel=0.01, rot=(0, 0.5 * s, 0))
    if collar:
        C.hood(b, m(kind, c1, 0.7), m("knit", shade(c1, 0.55), 0.95))


def cargos(b, col, gl=None, straps=True):
    C.trousers(b, col, "canvas", cargo=True, z0=0.62)
    for s, _, leg in SIDES:
        b.box((0.5 * s, 0, 0.64), (1.04, 1.05, 0.16), m("knit", shade(col, 0.7), 0.95), leg, bevel=0.05)
        if straps:
            b.box((0.5 * s, 0, 1.58), (1.04, 1.05, 0.09), m("leather", "#101014", 0.5), leg, bevel=0.02)
            b.box((0.5 * s + 0.1 * s, -0.55, 1.58), (0.16, 0.05, 0.15), met("#a0a4ac"), leg, bevel=0.02)
            line(b, [(0.9 * s, -0.56, 1.54), (0.92 * s, -0.62, 1.2), (0.80 * s, -0.56, 0.9)], 0.030, m("cloth", "#101014", 0.8), leg, flat=0.4)
        if gl:
            edge(b, 0.5 * s + 0.44 * s, 0.75, 1.95, gl, leg, w=1.02, r=0.016)


def hitops(b, main, sole="#d8d8d4", gl=None):
    C.sneakers(b, main, sole)
    for s, _, leg in SIDES:
        b.box((0.5 * s, 0.10, 0.60), (0.88, 0.86, 0.34), m("leather", main, 0.5), leg, bevel=0.09)
        b.box((0.5 * s, -0.30, 0.62), (0.70, 0.12, 0.10), m("leather", shade(main, 0.5), 0.5), leg, bevel=0.03)
        if gl:
            for q in (1, -1):
                line(b, [(0.5 * s + 0.53 * q, -0.60, 0.09), (0.5 * s + 0.53 * q, 0.50, 0.09)], 0.028, gl, leg)


def chain(b, pts, mt, bone="Torso", r=0.055):
    P = np.array(pts, float)
    k = np.linspace(0, 1, len(P))
    for i, t in enumerate(np.linspace(0, 1, 22)):
        p = [np.interp(t, k, P[:, j]) for j in range(3)]
        b.sphere(tuple(p), r, mt, bone, scale=(1.25, 0.6, 0.7) if i % 2 else (0.7, 0.9, 1.0), seg=8)


def theoB(b, skin, rig):
    """Oversized black and yellow hooded jacket, cargo trousers with straps, white high-tops."""
    gl = glow("#cfe0ff")
    panel(b, ("#1a1a20", "#e0a418"), gl=gl)
    ring(b, (0.56, -0.64, 3.34), 0.16, 0.022, gl); line(b, [(0.56, -0.64, 3.56), (0.56, -0.64, 3.10)], 0.022, gl)
    for s, arm, _ in SIDES:
        b.box((1.5 * s + 0.59 * s, 0, 3.0), (0.03, 0.30, 1.1), m("cloth", "#e0a418", 0.8), arm, bevel=0.01)
    b.box((0, 0.60, 3.06), (1.0, 0.04, 0.10), m("cloth", "#e0a418", 0.8), "Torso", bevel=0.01)
    AR.strap(b, (-0.98, 2.60), (0.80, 4.04), "#2c2c34", w=0.16, y=-0.66)
    b.box((-0.70, -0.76, 2.80), (0.62, 0.24, 0.44), m("canvas", "#2c2c34", 0.8), "Torso", bevel=0.07, rot=(0, -0.68, 0))
    cargos(b, "#2a2a30"); hitops(b, "#e8e4d8", "#e0a418"); C.hands(b, skin)


def ollieB(b, skin, rig):
    """A huge orange puffer jacket, a grey hoodie under it, big headphones round his neck."""
    gl, o1, o2 = glow("#ff7a1c"), m("vinyl", "#d8581a", 0.35), m("vinyl", "#a83e10", 0.35)
    for k in range(5):
        b.box((0, 0, 2.28 + 0.36 * k), (2.26, 1.30, 0.40), (o1, o2)[k == 0], "Torso", bevel=0.17, seg=5)
        for s, arm, _ in SIDES:
            b.box((1.5 * s, 0, 2.40 + 0.35 * k), (1.24, 1.24, 0.39), o1, arm, bevel=0.17, seg=5)
    b.box((0, -0.66, 3.0), (0.16, 0.05, 1.76), m("plain", "#101014", 0.8), "Torso", bevel=0.01); C.zipper(b, 2.2, 3.84, -0.69, met("#c0c4cc"), gl)
    C.hood(b, m("knit", "#4a4a50", 0.95), m("knit", "#33333a", 0.95))
    t = np.linspace(-0.3, PI + 0.3, 30)
    line(b, [(math.cos(a) * 0.92, 0.10 + 0.5 * math.sin(a), 4.16) for a in t], 0.07, m("plain", "#1a1a1e", 0.5))
    for s in (1, -1):
        b.cyl((0.72 * s, -0.50, 4.08), 0.27, 0.20, m("plain", "#1a1a1e", 0.4), "Torso", rot=(PI / 2, 0, -0.5 * s), seg=24)
        ring(b, (0.75 * s, -0.63, 4.08), 0.15, 0.026, gl)
    cargos(b, "#3a3a34", straps=False); hitops(b, "#3a2a24", "#d8581a")
    b.box((0.56, -0.70, 3.36), (0.36, 0.03, 0.20), m("cloth", "#1a1a1e", 0.8), "Torso", bevel=0.01); C.hands(b, skin)


def runnerB(b, skin, rig):
    """White and grey wind jacket, black leggings with light stripes, running shoes that glow, a long scarf."""
    gl = glow("#7ae8ff")
    panel(b, ("#d4d8dc", "#4a4e58"), gl=gl, collar=False, w=2.04, d=1.08)
    turtleneck(b, "#1c1e24")
    for s, arm, leg in SIDES:
        for q in (-0.10, 0.10):
            line(b, [(1.5 * s + q, -0.60, 3.34), (1.5 * s + q, -0.61, 2.48)], 0.024, gl, arm)
        b.box((0.5 * s, 0, 1.25), (0.95, 0.96, 1.5), m("cloth", "#1c1e24", 0.7), leg, bevel=0.10, seg=4)
        b.box((0.5 * s, 0, 1.86), (1.05, 1.08, 0.52), m("canvas", "#4a4e58", 0.8), leg, bevel=0.08)
        edge(b, 0.5 * s + 0.36 * s, 0.7, 1.62, gl, leg, w=0.97, r=0.020)
        b.box((0.5 * s, 0, 1.16), (1.0, 1.01, 0.26), m("canvas", "#d4d8dc", 0.9), leg, bevel=0.05)
    hitops(b, "#e4e8ec", "#4ab8d8", gl=gl); scarfflow(b, "#3a3e48", "#7ad8ee", ln=2.9); C.hands(b, skin)


def fistB(b, skin, rig):
    """Sleeveless black hoodie, bare arms, boxing wraps and heavy gloves with lightning in them."""
    gl, dk = glow("#4ad8ff"), m("knit", "#1e2230", 0.95)
    b.box((0, 0, 3.05), (2.06, 1.10, 1.9), dk, "Torso", bevel=0.12, seg=4)
    C.ribs(b, m("knit", "#12141c", 0.95), "Torso", 0, 2.14, 2.02, 1.06, 0.24, 24); C.hood(b, dk, m("knit", "#2c5a8a", 0.95))
    b.box((0, -0.58, 2.62), (1.2, 0.1, 0.62), dk, "Torso", bevel=0.05)
    for q, w in ((0.34, 0.034), (0.15, 0.028)):                                                # a cut diamond
        line(b, [(0, -0.60, 3.38 + q * 1.25), (q, -0.60, 3.38), (0, -0.60, 3.38 - q * 1.25), (-q, -0.60, 3.38), (0, -0.60, 3.38 + q * 1.25)], w, gl)
    for s, arm, _ in SIDES:
        x = 1.5 * s
        b.box((x, 0, 3.05), (0.97, 0.97, 1.9), skin, arm, bevel=0.1)
        b.box((x, 0, 3.90), (1.10, 1.10, 0.26), dk, arm, bevel=0.08)
        for k in range(5):
            b.box((x, 0, 2.66 + 0.13 * k), (1.03, 1.04, 0.12), m("canvas", ("#d0ccc0", "#b0aa9c")[k % 2], 0.95), arm, bevel=0.04, rot=(0.08 * (-1) ** k, 0.05, 0))
        b.box((x, -0.03, 2.18), (1.20, 1.22, 0.72), m("leather", "#1a1c26", 0.4), arm, bevel=0.20, seg=5)
        b.box((x, 0, 2.54), (1.10, 1.11, 0.14), m("leather", "#2c5a8a", 0.5), arm, bevel=0.04)
        for k in range(4):
            b.box((x + (k - 1.5) * 0.25, -0.64, 2.16), (0.19, 0.08, 0.34), met("#8a94a8"), arm, bevel=0.03)
            line(b, [(x + (k - 1.5) * 0.25, -0.69, 2.06), (x + (k - 1.5) * 0.25, -0.69, 2.26)], 0.022, gl, arm)
    cargos(b, "#2c3a54", gl=gl); hitops(b, "#1a1c26", "#d8d8d4", gl=gl)


def danteB(b, skin, rig):
    """Long black leather coat with a red lining, black turtleneck, silver chains, heavy boots."""
    gl, si, le = glow("#ff2a1c"), met("#c8ccd8"), m("vinyl", "#17151a", 0.38)
    b.box((0, 0, 3.0), (1.98, 1.02, 2.0), m("knit", "#0f0e12", 0.95), "Torso", bevel=0.10, seg=4); turtleneck(b, "#0f0e12")
    for s, arm, _ in SIDES:
        b.box((0.72 * s, 0, 3.0), (0.74, 1.22, 2.04), le, "Torso", bevel=0.10, seg=4)
        F.sheet(b, lambda u, v, s=s: (s * (0.34 + 0.06 * v + 0.40 * u * (1 - 0.75 * abs(v - 0.3))), -0.66 - 0.04 * u, 2.50 + 1.52 * v), 5, 14, m("cloth", "#8a1018", 0.75), th=0.05)     # lapels
        b.box((0.66 * s, -0.10, 4.12), (0.15, 0.98, 0.36), le, "Torso", bevel=0.05, rot=(0.12, 0.3 * s, 0.15 * s))
        b.box((1.5 * s, 0, 3.10), (1.12, 1.12, 1.84), le, arm, bevel=0.14, seg=4); C.folds(b, le, arm, 1.5 * s, (2.66, 2.84, 3.02), 0.96, y=-0.55)
        b.box((1.5 * s, 0, 2.46), (1.18, 1.19, 0.11), m("leather", "#2a262c", 0.4), arm, bevel=0.03); b.box((1.5 * s, -0.60, 2.46), (0.20, 0.05, 0.18), si, arm, bevel=0.03)
        b.box((1.5 * s, 0, 3.98), (0.62, 1.16, 0.08), m("leather", "#2a262c", 0.4), arm, bevel=0.03)
    b.box((0, 0.56, 3.0), (1.9, 0.14, 2.0), le, "Torso", bevel=0.05); b.box((0, 0.52, 4.14), (1.3, 0.15, 0.38), le, "Torso", bevel=0.05)
    chain(b, [(-0.34, -0.56, 3.96), (-0.22, -0.60, 3.50), (0, -0.62, 3.28), (0.22, -0.60, 3.50), (0.34, -0.56, 3.96)], si)
    b.box((0, -0.64, 3.16), (0.17, 0.05, 0.24), gl, "Torso", bevel=0.05)
    F.belt(b, m("leather", "#0e0c10", 0.4), si, pouches=False); chain(b, [(0.25, -0.62, 2.10), (0.50, -0.74, 1.80), (0.90, -0.62, 1.84), (1.04, -0.30, 2.10)], si, r=0.05)
    BC.longcoat(b, "#17151a", "#8a1018", z1=0.42, flare=0.46, op=0.30)
    C.trousers(b, "#121116", "denim"); C.boots(b, "#0e0d11", trim="#2a262c", top=1.05)
    for s, _, leg in SIDES:
        for z in (0.56, 0.82):
            b.box((0.5 * s, 0, z), (1.06, 1.08, 0.09), m("leather", "#2a262c", 0.4), leg, bevel=0.02); b.box((0.5 * s + 0.4 * s, -0.54, z), (0.16, 0.05, 0.15), si, leg, bevel=0.02)
    C.hands(b, skin)


def mayorB(b, skin, rig):
    """A sharp dark suit, gold tie, a long camel-black coat over the shoulders, a big golden watch."""
    gl, go, nv = glow("#ffc040"), met("#d8a040"), "#191c28"
    st = m("cloth", nv, 0.8)
    b.box((0, 0, 3.0), (2.02, 1.08, 2.0), m("cloth", "#dcd8ce", 0.9), "Torso", bevel=0.10, seg=4)
    for s, arm, _ in SIDES:
        b.box((0.66 * s, 0, 3.0), (0.80, 1.16, 2.02), st, "Torso", bevel=0.10, seg=4)
        F.sheet(b, lambda u, v, s=s: (s * (0.07 + 0.22 * v + 0.34 * u * (1 - 0.7 * abs(v - 0.55))), -0.63 - 0.03 * u, 2.42 + 1.52 * v), 5, 14, m("cloth", "#2c3044", 0.6), th=0.05)
        b.box((1.5 * s, 0, 3.12), (1.06, 1.07, 1.84), st, arm, bevel=0.12, seg=4); C.folds(b, st, arm, 1.5 * s, (2.84, 3.0), 0.9, y=-0.53)
        b.box((1.5 * s, 0, 2.18), (0.98, 0.99, 0.12), m("cloth", "#dcd8ce", 0.9), arm, bevel=0.03)
        F.sheet(b, lambda u, v, s=s: (s * (0.95 + 1.18 * math.sin(PI * 0.5 * min(1, v * 2.2)) + 0.05 * v), -0.62 + 1.34 * u + (0.12 * v if u > 0.5 else -0.05 * v), 4.10 - 0.10 * v - 2.5 * max(0, v - 0.24)), 20, 22, m("canvas", "#3a2e26", 0.9), "Torso", th=0.07)     # coat hangs over the shoulders
        b.box((0.24 * s, -0.60, 3.93), (0.34, 0.10, 0.15), m("cloth", "#dcd8ce", 0.9), "Torso", bevel=0.03, rot=(0, -0.45 * s, 0))
    b.box((0, 0, 2.35), (1.5, 1.10, 0.9), st, "Torso", bevel=0.05)
    F.sheet(b, lambda u, v: ((u - 0.5) * (1.7 + 0.5 * v), 0.66 + 0.16 * v + 0.05 * v * math.sin(u * 20), 4.08 - 3.3 * v), 30, 20, m("canvas", "#3a2e26", 0.9), th=0.07)
    b.box((0, -0.60, 3.86), (0.20, 0.10, 0.18), m("cloth", "#c8922c", 0.6), "Torso", bevel=0.04)
    F.sheet(b, lambda u, v: ((u - 0.5) * (0.16 + 0.16 * v), -0.655, 3.80 - 1.05 * v), 4, 10, m("cloth", "#c8922c", 0.6), th=0.04)
    for z in (2.62, 2.34):
        b.sphere((0.06, -0.62, z), 0.06, go, "Torso", scale=(1, 0.5, 1), seg=12)
    b.box((1.5, 0, 2.34), (1.10, 1.11, 0.16), go, "LeftArm", bevel=0.03); b.cyl((1.5, -0.60, 2.36), 0.24, 0.10, go, "LeftArm", rot=X90, seg=28); b.cyl((1.5, -0.66, 2.36), 0.18, 0.03, gl, "LeftArm", rot=X90, seg=28)
    C.trousers(b, nv, "cloth", z0=0.36)
    for s, _, leg in SIDES:
        b.box((0.5 * s, -0.10, 0.20), (0.90, 1.24, 0.34), m("gloss", "#141014", 0.2), leg, bevel=0.14, seg=5)
    C.hands(b, skin)


HAIR = {k: v[1:] for k, v in BC.CAST.items()}
CAST = {f"{n}{s}": (globals()[f"{n}{s}"], *HAIR[n]) for s in "AB" for n in HAIR}


def main(names):
    BC.CAST.clear(); BC.CAST.update(CAST)
    for w in names or CAST:
        L.reset()
        rig = L.make_rig("CastRig")
        b = L.Builder(L.BONES)
        fn, st, col, streak, sk = CAST[w]
        skin = L.mat("skin", sk, 0.55)
        fn(b, skin, rig)
        b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
        H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#8a2420", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
        C.finish(b, rig, "Outfit")
        L.export_glb(os.path.join(OUT, f"kq_{w}.glb"))
        print("outfit:", w, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
