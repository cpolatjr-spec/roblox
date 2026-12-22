"""Cast and creatures of "In This Town, Magic Costs You a YEAR".

Run: .venv/bin/python blender/build_year.py [names]
-> assets/year_<hero|finn|nana|sister|king|folka|folkb>.glb (rigged, hair included unless listed in BARE),
   assets/year_<mane|beard|shorthair|finnhair>.glb (hair pieces for the head bone, head centre at the origin; mane and beard are at full
   length, the page shortens them, see grow() in films/magic-year/engine.js), assets/year_staff.glb, assets/year_scythe.glb (grip at
   the origin, pointing up), assets/year_wolf.glb (WolfBody, WolfJaw, WolfLeg0-3, WolfTail with their pivots) and
   assets/year_serpent.glb (SerpentSkull + DragonJaw, for shared/beast.js).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
import build_beasts as BB  # noqa: E402
import clothes as C  # noqa: E402
import fantasy as F  # noqa: E402
import hair as H  # noqa: E402
import sculpt as S  # noqa: E402
from clothes import SIDES, X90, m, shade  # noqa: E402

PI = math.pi
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


# ---------- small decorations ----------
def hourglass(b, x, y, z, h, frame, sand, bone="Torso"):
    """A little hourglass lying on a surface that faces the viewer (-Y)."""
    for s in (1, -1):
        b.box((x, y, z + s * h * 0.5), (h * 0.72, 0.07, h * 0.10), frame, bone, bevel=0.015)
        b.cyl((x, y - 0.005, z + s * h * 0.24), h * 0.27 if s < 0 else 0.02, h * 0.44, sand, bone, radius2=0.02 if s < 0 else h * 0.27, seg=16)
        b.box((x + s * h * 0.33, y, z), (h * 0.06, 0.05, h), frame, bone, bevel=0.01)


def gear(b, c, r, th, mt, bone, teeth=12, rot=None, hub=None):
    """Clock gear with its axis along local z."""
    from mathutils import Euler, Vector
    q = Euler(rot or (0, 0, 0)).to_matrix()
    b.cyl(c, r, th, mt, bone, rot=rot, seg=36)
    for k in range(teeth):
        a = 2 * PI * k / teeth
        p = Vector(c) + q @ Vector((math.cos(a) * r, math.sin(a) * r, 0))
        e = (q @ Euler((0, 0, a)).to_matrix()).to_euler()
        b.box(tuple(p), (r * 0.34, r * 0.24, th), mt, bone, bevel=0.015, rot=tuple(e))
    if hub:
        b.cyl(c, r * 0.42, th * 1.5, hub, bone, rot=rot, seg=24)


def ribbon(b, c, mt, bone, s=1.0, tails=True):
    """Bow tied out of a ribbon, facing the viewer."""
    x, y, z = c
    for q in (1, -1):
        def loop(u, v, q=q):
            a = 2 * PI * u
            r = 0.5 - 0.5 * math.cos(a)
            return (x + q * s * (0.02 + 0.34 * r), y - s * (0.05 + 0.09 * math.sin(a)) + 0.04 * (v - 0.5), z + s * ((v - 0.5) * (0.10 + 0.22 * r) + 0.05 * r))
        F.sheet(b, loop, 26, 4, mt, bone, th=0.025)
        if tails:
            F.sheet(b, lambda u, v, q=q: (x + q * s * (0.05 + 0.20 * v + (u - 0.5) * 0.15), y - s * (0.05 + 0.03 * math.sin(v * 7)), z - s * (0.02 + 0.56 * v - 0.08 * abs(u - 0.5) * v)), 4, 12, mt, bone, th=0.025)
    b.box((x, y - 0.08 * s, z), (0.14 * s, 0.11 * s, 0.15 * s), mt, bone, bevel=0.04)


# ---------- outfits ----------
def hero(b, skin, rig=None):
    """Mage apprentice: teal travelling coat with gold hems, cream shirt, hourglass emblem, rune bracers, satchel and short cape."""
    teal, go, cream, dk = m("cloth", "#1f6f7a", 0.85), m("metal", "#e0aa3c", 0.32, 1.0), m("canvas", "#cbbf9f", 0.9), m("leather", "#4a2c1c", 0.55)
    rune, sand = m("glow", "#5fe0ff", 0.3, emit=1.2), m("glow", "#ffc648", 0.4, emit=1.0)
    C.trousers(b, "#2f2b44", "canvas", z0=0.8)
    C.boots(b, "#5a3520", trim="#c08a48", top=0.98)
    F.body(b, teal, cream)
    b.box((0, -0.53, 3.10), (0.62, 0.07, 1.74), cream, "Torso", bevel=0.02)
    for s, arm, leg in SIDES:
        b.box((0.36 * s, -0.55, 3.10), (0.09, 0.08, 1.80), go, "Torso", bevel=0.02)
        for k in range(4):
            b.cyl((0.52 * s, -0.545, 2.62 + 0.32 * k), 0.055, 0.05, go, "Torso", rot=X90, seg=16)
            b.box((0.44 * s, -0.56, 2.62 + 0.32 * k), (0.20, 0.03, 0.035), go, "Torso", bevel=0.008)
        b.box((1.5 * s, 0, 3.60), (1.08, 1.08, 0.84), teal, arm, bevel=0.10)
        b.box((1.5 * s, 0, 3.19), (1.12, 1.12, 0.09), go, arm, bevel=0.03)
        b.box((1.5 * s, -0.57, 2.63), (0.16, 0.04, 0.16), rune, arm, bevel=0.02, rot=(0, PI / 4, 0))
        for k in range(2):
            b.box((1.5 * s, -0.57, 2.48 + 0.30 * k), (0.30, 0.04, 0.04), rune, arm, bevel=0.01)
    F.bracers(b, dk, go)
    F.skirt(b, "#1f6f7a", 2.06, 0.92, x=0.565, y=0.575, flare=0.17, hem="#e0aa3c")
    F.belt(b, dk, go)
    hourglass(b, 0, -0.60, 3.30, 0.62, go, sand)
    F.cloak(b, "#7a2f3a", "#b0603c", top=0.92, bottom=1.35, z1=1.25, seed=4)
    F.mantle(b, "#7a2f3a", drop=0.34, hem="#e0aa3c")
    b.cyl((0, -0.79, 3.90), 0.15, 0.08, go, "Torso", rot=X90, seg=8)
    b.sphere((0, -0.85, 3.90), 0.075, rune, "Torso", scale=(1, 0.5, 1), seg=14)
    C.hands(b, skin)


def finn(b, skin, rig=None):
    """Fire kid: scorched orange jacket with flame-cut hem, burnt patches, striped scarf, one rolled trouser leg, soot everywhere."""
    org, red, yel, ch, dk = m("cloth", "#d8661c", 0.85), m("cloth", "#a82818", 0.85), m("cloth", "#e8b030", 0.85), m("cloth", "#2a201e", 0.95), m("leather", "#3c2418", 0.55)
    me = m("metal", "#b87a3a", 0.35, 1.0)
    C.trousers(b, "#4a3a34", "canvas", z0=0.7, patch="#c07a2c")
    C.boots(b, "#3a2620", trim="#a85a28", top=0.84)
    F.body(b, org, org)
    b.box((0, -0.53, 3.0), (0.09, 0.06, 1.9), dk, "Torso", bevel=0.02)
    for s, arm, leg in SIDES:
        for k in range(4):
            b.box((0.18 * s, -0.55, 2.42 + 0.36 * k), (0.26, 0.05, 0.10), dk, "Torso", bevel=0.02)
            b.cyl((0.30 * s, -0.575, 2.42 + 0.36 * k), 0.045, 0.05, me, "Torso", rot=X90, seg=12)
        for j, (mt, h0, off) in enumerate(((red, 0.62, 0.03), (yel, 0.36, 0.055))):       # flames climbing the sleeves and the hem
            for k in range(20):
                a = 2 * PI * k / 20
                q = (abs(math.cos(a)) ** 6 + abs(math.sin(a)) ** 6) ** (-1 / 6)
                hh = h0 * (0.65 + 0.35 * math.sin(k * 2.4 + j))
                b.cyl((1.5 * s + math.sin(a) * q * (0.50 + off * 0.5), -math.cos(a) * q * (0.50 + off * 0.5), 2.34 + hh / 2), 0.14, hh, mt, arm, radius2=0.005, seg=6)
                b.cyl((0.52 * s + math.sin(a) * q * (0.53 + off), -math.cos(a) * q * (0.53 + off), 1.52 + hh / 2), 0.15, hh, mt, leg, radius2=0.005, seg=6)
        b.box((1.5 * s, 0, 2.36), (1.07, 1.07, 0.14), dk, arm, bevel=0.04)
    F.skirt(b, "#d8661c", 2.06, 1.42, flare=0.10)
    rnd = np.random.default_rng(3)
    for _ in range(9):                                                               # burnt holes
        b.cyl((rnd.uniform(-0.8, 0.8), -0.525, rnd.uniform(2.3, 3.8)), rnd.uniform(0.06, 0.15), 0.03, ch, "Torso", rot=X90, seg=9)
    F.belt(b, dk, me)
    C.scarf(b, "#a82818", "#e8b030", tail=0.9)
    C.hands(b, skin)


def _dress(b, main, under, apron, trim, z=0.30, sleeve="#d8cdb4"):
    bl = m("canvas", sleeve, 0.9)
    F.body(b, m("cloth", main, 0.9), bl)
    F.skirt(b, under, 2.05, z - 0.06, flare=0.14)
    F.skirt(b, main, 2.10, z + 0.20, x=0.575, y=0.59, flare=0.20)
    for s, arm, _ in SIDES:
        for zz in (2.36, 3.0):
            b.box((1.5 * s, 0, zz), (1.09, 1.09, 0.10), m("cloth", trim, 0.9), arm, bevel=0.03)
    for k in range(5):                                                               # laced bodice
        for q in (1, -1):
            b.cyl((0, -0.565, 2.50 + k * 0.20), 0.02, 0.40, m("cloth", trim, 0.8), "Torso", rot=(0, PI / 2 + 0.42 * q, 0), seg=8)
    if apron:
        ap = m("canvas", apron, 0.9)
        F.sheet(b, lambda u, v: ((2 * u - 1) * (0.72 + 0.12 * v), -0.68 - 0.15 * v + 0.035 * math.sin(u * 17) * v, 2.28 - 1.52 * v), 30, 12, ap, "Torso", th=0.05)
        b.box((0, 0, 2.26), (2.12, 1.20, 0.17), ap, "Torso", bevel=0.05)
        for x in (-0.36, 0.36):
            b.box((x, -0.80, 1.62), (0.42, 0.05, 0.36), m("cloth", trim, 0.9), "Torso", bevel=0.03)


def nana(b, skin, rig=None):
    """Nana: plum dress, patched apron, knitted shawl with fringe, climbing boots, and the red ribbon from the drawing."""
    C.boots(b, "#4a2e22", trim="#8a5a38", top=0.8)
    _dress(b, "#5c3a5e", "#3c2a42", "#c4b998", "#8a6a90")
    kn, red = m("knit", "#7f8f78", 0.95), m("cloth", "#c8202c", 0.75)

    def shawl(u, v):
        a = 2 * PI * u
        q = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25
        k = min(1, v * 2.0)
        back = 0.5 - 0.5 * math.cos(a)
        return (math.sin(a) * q * 1.20 * (0.62 + 0.40 * k) * (1 + 0.03 * v * math.sin(a * 13)), -math.cos(a) * q * 0.76 * (0.70 + 0.32 * k), 4.16 - 0.08 * k - (0.66 + 0.50 * back) * max(0, v - 0.3) / 0.7)
    F.sheet(b, shawl, 64, 12, kn, "Torso", th=0.09)
    for k in range(64):                                                              # fringe
        p = shawl((k + 0.5) / 64, 1.0)
        b.cyl((p[0], p[1], p[2] - 0.13), 0.028, 0.30, kn, "Torso", radius2=0.012, seg=6)
    ribbon(b, (0, -0.84, 3.62), red, "Torso", 1.0)
    C.hands(b, skin)


def sister(b, skin, rig=None):
    """The big sister, young: the same dress cut in rose, the same red ribbon, no shawl."""
    C.boots(b, "#5a3524", trim="#b07a48", top=0.95)
    _dress(b, "#b8506a", "#d8a8a0", "#cfc4a6", "#7a2f4a", z=0.62)
    F.mantle(b, "#d8cdb4", x=1.08, drop=0.16, kind="canvas")
    ribbon(b, (0, -0.76, 3.80), m("cloth", "#c8202c", 0.75), "Torso", 1.0)
    C.hands(b, skin)


def king(b, skin, rig=None):
    """The Ageless King: ivory court coat, a clock face on the chest, gear shoulders, midnight cape and a ring of clock numerals behind
    his head. No crown on purpose: the only crown in the film is the hidden one."""
    iv, nv, go, dg = m("cloth", "#bfb596", 0.85), m("cloth", "#171c3c", 0.85), m("metal", "#d9a23a", 0.28, 1.0), m("metal", "#6a4a20", 0.4, 1.0)
    gl, ink = m("glow", "#ffc23c", 0.3, emit=1.4), m("plain", "#14121c", 0.5)
    C.boots(b, "#1a1a2c", trim="#c8963a", top=1.1)
    F.body(b, iv, nv)
    F.skirt(b, "#171c3c", 2.05, 0.60, flare=0.12)
    F.skirt(b, "#bfb596", 2.10, 0.86, x=0.575, y=0.59, flare=0.19, hem="#d9a23a")
    for s, arm, leg in SIDES:
        b.box((0.80 * s, -0.55, 3.05), (0.10, 0.08, 1.80), go, "Torso", bevel=0.02)
        for k in range(5):
            b.sphere((0.80 * s, -0.61, 2.34 + 0.36 * k), 0.07, go, "Torso", seg=12)
        gear(b, (1.62 * s, 0, 3.92), 0.74, 0.16, go, arm, teeth=14, rot=(0, 0.30 * s, 0.1))
        gear(b, (1.66 * s, 0, 4.08), 0.50, 0.14, dg, arm, teeth=10, rot=(0, 0.30 * s, 0.3), hub=go)
        b.sphere((1.70 * s, 0, 4.20), 0.15, gl, arm, seg=16)
    F.bracers(b, nv, go)
    b.cyl((0, -0.56, 3.22), 0.64, 0.10, go, "Torso", rot=X90, seg=48)                # the clock on his chest
    b.cyl((0, -0.60, 3.22), 0.55, 0.08, m("plain", "#d8ccaa", 0.5), "Torso", rot=X90, seg=48)
    for k in range(12):
        a = k * PI / 6
        b.box((math.sin(a) * 0.45, -0.65, 3.22 + math.cos(a) * 0.45), (0.05 if k % 3 else 0.08, 0.03, 0.12), ink, "Torso", bevel=0.005, rot=(0, a, 0))
    b.box((0.09, -0.67, 3.36), (0.06, 0.03, 0.34), ink, "Torso", bevel=0.01, rot=(0, 0.52, 0))
    b.box((0, -0.68, 3.42), (0.045, 0.03, 0.44), ink, "Torso", bevel=0.01)
    b.sphere((0, -0.68, 3.22), 0.06, go, "Torso", seg=12)
    F.belt(b, nv, go, pouches=False)
    F.cloak(b, "#171c3c", "#7a1f34", hem="#d9a23a", bottom=2.15, z1=0.08)

    def collar(u, v):
        a = 0.80 + (2 * PI - 1.6) * u
        r = 0.72 + 0.34 * v
        return (math.sin(a) * r * 1.12, -math.cos(a) * r * 0.88 + 0.04, 3.95 + (0.34 + 0.50 * (0.5 - 0.5 * math.cos(a))) * v)
    F.sheet(b, collar, 40, 6, nv, th=0.05)
    F.sheet(b, lambda u, v: collar(u, 0.92 + 0.08 * v), 40, 1, go, th=0.09)
    cy, cz, R = 0.98, 5.05, 1.52                                                       # numeral ring behind the head
    for rr, w in ((R, 0.045), (R - 0.34, 0.03)):
        F.sheet(b, lambda u, v, rr=rr, w=w: (math.sin(2 * PI * u) * (rr + w * math.cos(2 * PI * v)), cy + w * math.sin(2 * PI * v), cz + math.cos(2 * PI * u) * (rr + w * math.cos(2 * PI * v))), 72, 8, go, "Torso", th=0.004)
    for k in range(12):
        a = k * PI / 6
        d, t = np.array([math.sin(a), 0, math.cos(a)]), np.array([math.cos(a), 0, -math.sin(a)])
        n = 3 if k % 3 == 0 else 1 + k % 2
        for i in range(n):
            b.box(tuple(np.array([0, cy, cz]) + d * (R - 0.17) + t * (i - (n - 1) / 2) * 0.10), (0.055, 0.05, 0.24), gl, "Torso", bevel=0.01, rot=(0, a, 0))
        b.cyl(tuple(np.array([0, cy, cz]) + d * (R + 0.20)), 0.07, 0.30 if k % 3 == 0 else 0.16, go, "Torso", radius2=0.005, seg=8, rot=(0, a, 0))
    C.hands(b, skin)


def folka(b, skin, rig=None):
    C.trousers(b, "#4a4034", "canvas", z0=0.7)
    C.boots(b, "#4a2e1e", top=0.85)
    F.body(b, m("cloth", "#3f6a4a", 0.9), m("canvas", "#c8bc9c", 0.9))
    F.skirt(b, "#3f6a4a", 2.06, 1.35, flare=0.10)
    b.box((0, 0, 3.05), (2.08, 1.10, 1.5), m("leather", "#5a3a24", 0.6), "Torso", bevel=0.06)
    b.box((0, -0.565, 3.05), (0.42, 0.03, 1.4), m("cloth", "#3f6a4a", 0.9), "Torso", bevel=0.01)
    F.belt(b, m("leather", "#3a2416", 0.5), m("metal", "#b89a5a", 0.4, 1.0))
    F.mantle(b, "#3f6a4a", drop=0.30)
    C.hands(b, skin)


def folkb(b, skin, rig=None):
    C.boots(b, "#4a2e22", top=0.8)
    _dress(b, "#3a5a86", "#27395a", "#c8bc9c", "#c08a3c", z=0.44)
    F.mantle(b, "#c08a3c", x=1.10, drop=0.24)
    C.hands(b, skin)


# ---------- hair ----------
def beard(h, ln, w=1.0):
    """Long wavy beard with moustache and brows; ln = how far it hangs below the chin."""
    rnd = np.random.default_rng(2)
    for layer in range(2):
        for i in range(-8, 9):
            a = i * 0.115 * w
            p = np.array([math.sin(a) * 0.70, math.cos(a) * 0.70, -0.33 + 0.034 * abs(i)])
            end = -0.62 - ln * (1 - 0.055 * abs(i)) * rnd.uniform(0.84, 1.0) * (1 if layer else 0.86)
            t = np.linspace(0, 1, 16)
            z = p[2] + (end - p[2]) * t
            out = 0.16 * np.sin(np.clip(t * 5, 0, 1) * PI / 2) + 0.10 * layer
            x = p[0] * (1 - 0.35 * t) + 0.055 * np.sin(t * ln * 3.4 + i) * np.clip(t * 3, 0, 1)
            y = p[1] + out + 0.05 * np.sin(t * ln * 2.6 + i * 0.7)
            h.lock(np.stack([x, y, z], -1), 0.25, th=0.13, seg=10, n=22, root=0.7, full=0.35, grooves=2, centre=(0, 0, -1.5))
    for s in (1, -1):
        h.lock([[0.03 * s, 0.76, -0.25], [0.27 * s, 0.86, -0.25], [0.52 * s, 0.80, -0.42], [0.66 * s, 0.84, -0.86]], 0.17, seg=10, n=14, root=0.6, full=0.3, grooves=2)


def mane(h, ln=4.3):
    """Long swept anime hair that keeps growing: swept bangs, face strands and a floor-long fall down the back."""
    line = H.hairline(0.40, -0.05, -0.46)
    h.cap(line, off=0.06)
    for k in range(26):                                                              # crown, swept back
        az = -PI + 2 * PI * (k + 0.5) / 26
        if abs(az) < 0.75:
            continue
        h.over(az, 0.10, H.z_to_s(-0.45), 0.10, 0.10, lift=0.07, flick=0.03, w=0.36)
    rnd = np.random.default_rng(6)
    for lay, (n, off, cut) in enumerate(((13, 0.0, 1.0), (12, 0.16, 0.90), (9, 0.30, 0.74))):
        for i in range(n):
            u = (i / (n - 1) - 0.5) * 2
            az = PI + u * 1.55
            p0, p1 = H.scalp(az, 0.55, 0.12), H.scalp(az, H.z_to_s(-0.40), 0.14)
            L_ = ln * cut * rnd.uniform(0.86, 1.0)
            t = np.linspace(0, 1, 20)
            sway = 0.10 * np.sin(t * L_ * 1.5 + i * 1.3) * np.clip(t * 3, 0, 1)
            x = p1[0] + (u * 1.12 - p1[0]) * np.clip(t * 3.0, 0, 1) ** 0.8 * (1 - 0.18 * t) + sway
            y = p1[1] + (-(1.02 + off) - p1[1]) * np.clip(t * 3.4, 0, 1) ** 0.7 - 0.10 * t
            z = p1[2] - L_ * t
            P = np.concatenate([[p0], np.stack([x, y, z], -1)])
            go = lambda P=P: h.lock(P, 0.40, th=0.17, seg=12, n=30, root=0.7, full=0.25, grooves=3, centre=(0, 0.6, P[len(P) // 2][2]))
            h.streak(go) if (i + lay) % 5 == 2 else go()
    for s in (1, -1):                                                                # strands in front of the shoulders
        for j, (a, l_) in enumerate(((0.98, 0.62), (1.22, 0.72))):
            p = H.scalp(a * s, H.z_to_s(-0.10), 0.10)
            t = np.linspace(0, 1, 16)
            P = np.stack([p[0] + s * 0.10 * np.sin(t * 6 + j) + s * 0.05, p[1] + (0.76 + 0.05 * j - p[1]) * np.clip(t * 3, 0, 1), p[2] - ln * l_ * t], -1)
            h.lock(np.concatenate([[H.scalp(a * s, 0.35, 0.10)], P]), 0.30, th=0.15, seg=12, n=26, root=0.6, full=0.3, grooves=3, centre=(p[0] * 0.6, 0.1, -1))
    h.bangs(((0.05, -0.66, -0.04, 0.26), (0.0, -0.40, 0.16, 0.26), (-0.05, -0.14, 0.20, 0.22), (0.1, 0.22, 0.20, 0.26), (0.1, 0.52, 0.04, 0.26)), s0=0.20)


def hair_piece(name, fn, cls=None):
    L.reset()
    h = (cls or H.Hair)(5)
    fn(h)
    mt = L.mat("hair_main", "#ffffff", 0.42)
    v, f, c = h.mesh()
    S.add_mesh("Hair", v, f, mt, c)
    if h.alt:
        v, f, c = h.mesh(alt=True)
        S.add_mesh("Streak", v, f, L.mat("streak_main", "#ffffff", 0.42), c)
    print(name, len(f) * 2, "triangles")
    L.export_glb(os.path.join(OUT, f"year_{name}.glb"))


# ---------- weapons ----------
def staff(b):
    wd, dk, go, gl = m("wood", "#7a5230", 0.6), m("wood", "#4a2e1c", 0.7), m("metal", "#e0aa3c", 0.3, 1.0), m("glow", "#5fe0ff", 0.25, emit=1.6)
    for k in range(34):                                                              # slightly crooked, knotted stick
        z = -2.6 + k * 0.17
        x, y = 0.05 * math.sin(k * 0.55), 0.04 * math.cos(k * 0.8)
        b.cyl((x, y, z), 0.105 + 0.02 * math.sin(k * 1.9), 0.21, wd if k % 7 else dk, seg=12)
    for z in (-2.5, 0.75, 2.75):
        b.cyl((0.0, 0, z), 0.16, 0.13, go, seg=18)
    for q in range(3):                                                               # three roots that hold the crystal
        for i in range(24):
            u = i / 23
            a = q * 2 * PI / 3 + u * 1.7
            r = 0.10 + 0.40 * math.sin(PI * min(1, u * 0.96))
            b.sphere((math.cos(a) * r, math.sin(a) * r, 2.95 + 1.30 * u), 0.092 * (1.1 - 0.7 * u), wd if q else dk, seg=10)
    b.cyl((0, 0, 3.78), 0.25, 0.52, gl, radius2=0.01, seg=6, smooth=False)
    b.cyl((0, 0, 3.36), 0.01, 0.34, gl, radius2=0.25, seg=6, smooth=False)


def scythe(b):
    """A clock hand turned into a scythe: ebony pole, gold ring joint and a long curved black-gold hand as the blade."""
    eb, go, st, gl = m("plain", "#14121c", 0.35), m("metal", "#d9a23a", 0.28, 1.0), m("metal", "#b9bccb", 0.22, 1.0), m("glow", "#ffc23c", 0.3, emit=1.5)
    b.cyl((0, 0, 0.6), 0.10, 6.6, eb, seg=16)
    for z in (-2.6, -1.0, 0.9, 2.4, 3.5):
        b.cyl((0, 0, z), 0.15, 0.12, go, seg=18)
    b.cyl((0, 0, -2.95), 0.13, 0.5, go, radius2=0.01, seg=12, rot=(PI, 0, 0))
    gear(b, (0, 0, 3.95), 0.46, 0.16, go, None, teeth=12, rot=X90, hub=eb)
    b.sphere((0, -0.10, 3.95), 0.16, gl, seg=16)

    def blade(u, v):                                                                 # crescent that tapers to a point
        a = -0.10 + 1.75 * u
        r1, w = 3.1, 0.62 * math.sin(PI * min(1, (1 - u) * 0.90 + 0.10)) ** 0.7
        r = r1 - w * v
        return (-(math.sin(a) * r) - 0.25, 0.0, 3.95 + (math.cos(a) * r - r1) + 0.30)
    F.sheet(b, blade, 48, 4, st, None, th=0.09)
    F.sheet(b, lambda u, v: blade(u * 0.96, 0.82 + 0.20 * v), 48, 1, go, None, th=0.15)
    for k in range(3):                                                               # the open ring every old clock hand has
        a = 0.36 + 0.28 * k
        c = (-(math.sin(a) * 2.80) - 0.25, 0, 3.95 + math.cos(a) * 2.80 - 3.1 + 0.30)
        F.sheet(b, lambda u, v, c=c, k=k: (c[0] + math.sin(2 * PI * u) * (0.20 - 0.03 * k + 0.045 * math.cos(2 * PI * v)), 0.09 * math.sin(2 * PI * v), c[2] + math.cos(2 * PI * u) * (0.20 - 0.03 * k + 0.045 * math.cos(2 * PI * v))), 28, 8, go, None, th=0.004)


# ---------- shadow wolf ----------
WJ = (0, 2.42, 2.80)
LEGS = [((0.40, 0.95, 1.95), 1), ((-0.40, 0.95, 1.95), 1), ((0.38, -1.30, 1.95), 0), ((-0.38, -1.30, 1.95), 0)]


def wolf_body(p):
    q = S.mirror(p)
    d = S.ell(q, (0, 0.85, 2.08), (0.62, 0.98, 0.84))
    d = S.smin(d, S.cap(q, (0, 0.6, 2.12), (0, -1.2, 2.06), 0.54, 0.42), 0.25)
    d = S.smin(d, S.ell(q, (0.16, -1.32, 2.02), (0.40, 0.58, 0.58)), 0.2)
    d = S.smin(d, S.cap(q, (0, 1.25, 2.38), (0, 2.12, 2.98), 0.56, 0.40), 0.25)
    d = S.smin(d, S.ell(q, (0, 2.34, 3.10), (0.42, 0.50, 0.38)), 0.15)
    d = S.smin(d, S.cap(q, (0, 2.60, 3.04), (0, 3.42, 2.92), 0.25, 0.15), 0.12)
    d = S.smin(d, S.ell(q, (0, 3.50, 2.98), (0.12, 0.10, 0.09)), 0.04)
    d = S.smin(d, S.cap(q, (0.08, 2.86, 3.24), (0.36, 2.44, 3.40), 0.075, 0.085), 0.06)
    d = S.smax(d, -S.ell(q, (0.30, 2.74, 3.18), (0.15, 0.17, 0.085)), 0.04)
    d = S.smax(d, np.minimum(2.84 - q[..., 2], (q[..., 1] - 2.38) * 0.8), 0.04)
    return d


def wolf_jaw(p):
    q = S.mirror(p)
    d = S.cap(q, (0.20, 2.42, 2.72), (0.08, 3.26, 2.66), 0.11, 0.08)
    d = S.smin(d, S.cap(q, (0, 2.6, 2.64), (0, 3.28, 2.63), 0.15, 0.10), 0.08)
    return S.smax(d, q[..., 2] - 2.74, 0.03)


def leg(front):
    def f(p):
        if front:
            d = S.cap(p, (0.40, 0.95, 1.95), (0.44, 0.86, 1.05), 0.30, 0.17)
            d = S.smin(d, S.cap(p, (0.44, 0.86, 1.05), (0.44, 0.98, 0.22), 0.16, 0.11), 0.08)
            return S.smin(d, S.ell(p, (0.44, 1.12, 0.13), (0.18, 0.27, 0.13)), 0.06)
        d = S.cap(p, (0.38, -1.30, 1.95), (0.46, -0.96, 1.20), 0.42, 0.20)
        d = S.smin(d, S.cap(p, (0.46, -0.96, 1.20), (0.46, -1.60, 0.72), 0.18, 0.12), 0.08)
        d = S.smin(d, S.cap(p, (0.46, -1.60, 0.72), (0.46, -1.46, 0.18), 0.12, 0.10), 0.06)
        return S.smin(d, S.ell(p, (0.46, -1.32, 0.13), (0.17, 0.27, 0.13)), 0.06)
    return f


def fur_skin(name, field, lo, hi, mt, seed, res=0.032, **k):
    v, f = S.polygonise(field, lo, hi, res)
    n = S.field_normals(field, v)
    ao = S.cavity(field, v, n)
    st = v * [3.0, 0.8, 1.6]
    g = S.noise3(st, 5, seed) * 0.6 + S.noise3(st, 11, seed + 1) * 0.4                     # streaky fur
    v2 = v + n * (0.045 * g)[:, None]
    f = f if np.einsum("ij,ij->i", S.mesh_normals(v, f), n).mean() > 0 else f[:, ::-1]
    c = S.lin("#17131f") * (1 - S.ss(-0.2, 0.7, g)[:, None]) + S.lin("#4a3a68") * S.ss(-0.2, 0.7, g)[:, None]
    c = c * (ao * (0.7 + 0.3 * S.ss(0.5, 2.6, v[:, 2])))[:, None]
    return S.add_mesh(name, v2, f, mt, c, normals=S.mesh_normals(v2, f), **k)


def wolf():
    L.reset()
    fur, spike, glass, eye, nose = L.mat("beast_fur", "#ffffff", 0.8), L.mat("horn_fur", "#ffffff", 0.7), L.mat("glass_tooth", "#ffffff", 0.1), L.mat("glow_wolfeye", "#ff1a18", 0.3, emit=2), L.mat("horn_nose", "#ffffff", 0.3)
    body = fur_skin("WolfBody", wolf_body, (-1.0, -2.1, 1.2), (1.0, 3.8, 3.9), fur, 1)
    jw = fur_skin("WolfJaw", wolf_jaw, (-0.5, 2.2, 2.4), (0.5, 3.5, 2.9), fur, 2, res=0.026, parent=body, origin=WJ)
    for i, (o, fr) in enumerate(LEGS):
        g = leg(fr)
        s = 1 if o[0] > 0 else -1
        fur_skin(f"WolfLeg{i}", lambda p, g=g, s=s: g(p * np.array([s, 1, 1])), (-1.0, -2.2, -0.1), (1.0, 1.7, 2.6), fur, 3 + i, res=0.036, parent=body, origin=o)
    r = np.random.default_rng(7)
    T = S.Tubes()
    dk, tip = "#0c0a12", "#5a4488"
    for _ in range(330):                                                             # shaggy mane, back and belly
        f = r.uniform(-1.7, 2.35)
        a = r.uniform(-1.9, 1.9) if f > 0.4 else r.uniform(-0.9, 0.9)
        cz = 2.1 if f < 1.2 else 2.1 + (f - 1.2) * 0.80
        d = np.array([math.sin(a), 0, math.cos(a)])
        t = np.linspace(0, 1.4, 60)
        P = np.array([0, f, cz]) + d * t[:, None]
        k = np.argmax(wolf_body(P) > 0)
        p = P[k] - d * 0.08
        ln = r.uniform(0.28, 0.55) * (1.25 if f > 0.6 else 0.85)
        T.horn([p, p + d * ln * 0.45 + [0, -ln * 0.35, 0], p + d * ln * 0.62 + [0, -ln * 1.05, -0.05]], r.uniform(0.07, 0.12), dk, tip, n=9, seg=6)
    for s in (1, -1):                                                                # ears
        T.horn([(0.24 * s, 2.20, 3.36), (0.30 * s, 2.14, 3.62), (0.34 * s, 2.06, 3.96)], 0.17, dk, "#2c2140", n=14, seg=12, flat=0.5)
    T.build("WolfFur", spike, parent=body)
    Tl = S.Tubes()
    for _ in range(70):
        u = r.uniform(0, 1)
        c = np.array([0, -1.75 - 1.5 * u, 2.25 + 0.35 * math.sin(u * 2.6)])
        a = r.uniform(0, 2 * PI)
        d = np.array([math.sin(a), 0, math.cos(a)]) * (0.05 + 0.26 * math.sin(PI * min(1, u + 0.12)))
        Tl.horn([c, c + d + [0, -0.18, 0], c + d * 1.3 + [0, -0.60, 0]], 0.12, dk, tip, n=9, seg=6)
    Tl.build("WolfTail", spike, parent=body, origin=(0, -1.72, 2.25))
    for name, sgn, par, org in (("TeethUp", -1, body, (0, 0, 0)), ("TeethLow", 1, jw, WJ)):
        G = S.Tubes()
        for i, f in enumerate(np.linspace(2.62, 3.40, 9)):                               # broken glass: crooked four-sided shards
            x = 0.215 - 0.13 * (f - 2.62) / 0.78
            ln = (0.30 if i in (6, 7) else 0.17) * r.uniform(0.75, 1.3)
            z0 = 2.86 if sgn < 0 else 2.70
            for s in (1, -1):
                w = r.uniform(-0.05, 0.05)
                G.horn([(x * s, f, z0), (x * s + w, f + w, z0 + sgn * ln * 0.6), (x * s - w * 0.6, f + w * 1.5, z0 + sgn * ln)], 0.055, "#7fb4cc", "#e8faff", n=6, seg=4, power=0.8)
        G.build(name, glass, parent=par, origin=org)
    b = L.Builder()                                                                  # slanted almond eyes, wet nose
    for s in (1, -1):
        b.sphere((0.285 * s, -2.77, 3.20), 0.115, eye, scale=(0.55, 1.25, 0.62), rot=(0.42, 0, 0.38 * s), seg=18)
    b.sphere((0, -3.54, 3.02), 0.10, L.mat("plain_nose", "#08070a", 0.25), scale=(1.15, 0.8, 0.8), seg=14)
    ob = b.to_object("WolfEyes")
    ob.parent = body
    L.export_glb(os.path.join(OUT, "year_wolf.glb"))


# ---------- ice serpent ----------
def serpent():
    """Ice serpent head: broad and flat like a viper, a crown of icicles, hood fins, frost scales with cold light in the cracks."""
    L.reset()
    hide, horn, tooth, eye, flesh = L.mat("beast_hide", "#ffffff", 0.3), L.mat("horn_ice", "#ffffff", 0.12), L.mat("tooth", "#ffffff", 0.12), L.mat("eye_slit", "#ffffff", 0.05), L.mat("beast_flesh", "#ffffff", 0.25)
    E, ER = BB.EYE, BB.EYE_R

    def skull(p):
        q = S.mirror(p)
        s, f, z = q[..., 0], q[..., 1], q[..., 2]
        d = S.ell(q, (0, -0.10, 0.10), (0.78, 0.86, 0.46))
        d = S.smin(d, S.cap(q, (0.14, 0.5, 0.06), (0.10, 1.62, 0.02), 0.36, 0.24), 0.2)
        d = S.smin(d, S.ell(q, (0.52, -0.22, -0.02), (0.42, 0.56, 0.28)), 0.16)
        d = S.smin(d, S.cap(q, (0.0, 0.3, 0.50), (0.0, 1.70, 0.24), 0.10, 0.05), 0.10)
        d = S.smin(d, S.ell(q, (0.15, 1.72, 0.13), (0.13, 0.15, 0.10)), 0.07)
        d = S.smax(d, -S.ell(q, (0.20, 1.84, 0.14), (0.05, 0.09, 0.04)), 0.03)
        d = S.smax(d, -S.ell(q, (0.60, 0.56, 0.26), (0.17, 0.21, 0.15)), 0.06)
        d = S.smin(d, S.cap(q, (0.18, 1.02, 0.31), (0.50, 0.48, 0.50), 0.07, 0.13), 0.05)
        d = S.smin(d, S.cap(q, (0.50, 0.48, 0.50), (0.74, -0.10, 0.46), 0.13, 0.05), 0.06)
        d = S.smin(d, S.cap(q, (0.0, -0.25, 0.06), (0, -1.75, -0.45), 0.60, 0.72), 0.22)
        lip = -0.17 + 0.05 * S.ss(1.2, 1.8, f)
        d = S.smax(d, np.minimum(lip - z, (f - 0.02) * 0.8), 0.05)
        rr = np.linalg.norm(q - E, axis=-1)
        d = S.smin(d, rr - (ER + 0.035), 0.04)
        u, v = (f - E[1]) * 0.94 - (z - E[2]) * 0.34, (z - E[2]) * 0.94 + (f - E[1]) * 0.34
        al = np.hypot(u / 0.165, (v + 0.01) / np.where(v > -0.01, 0.075, 0.105))
        d = S.smax(d, np.minimum((1 - al) * 0.06, (s - E[0]) * 0.8), 0.014)
        return np.maximum(d, -(rr - ER - 0.003))

    mix = lambda a, b, k: a * (1 - k[:, None]) + b * k[:, None]
    deep, mid, pale, inner = S.lin("#0f3a6a"), S.lin("#3f8fc4"), S.lin("#cfeaf6"), S.lin("#274a86")

    def col(v, n):
        s, f, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        c = mix(np.tile(mid, (len(v), 1)), deep, S.ss(0.10, 0.45, z + 0.12 * S.noise3(v, 3, 4)))
        c = mix(c, pale, 0.8 * S.ss(0.0, -0.30, z) + 0.0)
        c = mix(c, pale, 0.65 * S.ss(0.25, 0.8, S.noise3(v, 5, 12)))
        lid = S.ss(0.06, 0.0, np.linalg.norm(np.c_[s, f, z] - E, axis=1) - ER - 0.012)
        c = mix(c, S.lin("#061426"), lid)
        ins = S.ss(-0.55, -0.85, n[:, 2]) * S.ss(0.0, 0.1, f)
        return mix(c, inner, ins), ins, (S.ss(0.4, -0.5, f) * 0.9 + 0.25) * (0.5 + 0.5 * S.noise3(v, 4, 8))

    def coljaw(v, n):
        c = mix(np.tile(mid, (len(v), 1)), pale, S.ss(-0.30, -0.50, v[:, 2]))
        ins = S.ss(0.35, 0.7, n[:, 2]) * S.ss(-0.1, 0.05, v[:, 1])
        return mix(c, inner, ins), ins, S.ss(0.9, 0.0, v[:, 1]) * 0.6
    size = lambda v: 0.07 + 0.10 * S.ss(0.9, -0.9, v[:, 1])
    head = BB.skin("DragonSkull", skull, (-1.15, -2.0, -1.35), (1.15, 2.05, 0.95), hide, size, col, res=0.0145)
    jw = BB.skin("DragonJaw", BB.jaw, (-0.8, -0.5, -0.95), (0.8, 1.85, 0.0), hide, lambda v: 0.07 + 0.05 * S.ss(1.2, 0.0, v[:, 1]), coljaw, res=0.0145, seed=2, parent=head, origin=BB.HINGE)
    T = S.Tubes()
    a_, b_ = "#2a78b4", "#f0fcff"
    r = np.random.default_rng(5)
    for i, t in enumerate(np.linspace(0, 1, 7)):                                     # crown of icicles sweeping back
        p = np.array([0.10 + 0.62 * t, -0.10 - 0.25 * t, 0.52 - 0.30 * t])
        ln = 1.25 - 0.55 * t
        T.pair([p, p + [0.10 + 0.25 * t, -ln * 0.5, ln * 0.45 * (1 - 0.4 * t)], p + [0.16 + 0.42 * t, -ln * 1.15, ln * 0.62 * (1 - 0.5 * t)]], 0.15 - 0.03 * t, a_, b_, n=16, seg=6, power=0.8)
    for t in np.linspace(0, 1, 6):                                                   # hood
        p = np.array([0.72, -0.15 - 0.9 * t, -0.02 - 0.18 * t])
        T.pair([p, p + [0.42, -0.25, 0.04], p + [0.80 - 0.2 * t, -0.62, 0.02]], 0.12, a_, b_, n=14, seg=6, flat=0.5)
    for f in np.linspace(1.3, -1.5, 12):
        fs = np.linspace(1.1, -1.2, 400)
        z = fs[np.argmax(skull(np.stack([np.zeros(400), np.full(400, f), fs], -1)) < 0)]
        h_ = 0.14 + 0.40 * S.ss(0.9, -0.6, f)
        T.horn([(0, f, z - 0.04), (0, f - h_ * 0.4, z + h_ * 0.8), (0, f - h_ * 1.3, z + h_ * 1.5)], 0.06 + h_ * 0.18, a_, b_, n=12, seg=5, flat=0.55, power=0.8)
    T.build("SerpentIce", horn, parent=head)
    J = S.Tubes()
    for t in np.linspace(0, 1, 6):                                                   # frozen beard
        p = np.array([0.45 * (1 - t) + 0.10, 0.1 + 1.35 * t, -0.42])
        ln = r.uniform(0.3, 0.55)
        J.pair([p, p + [0.02, -0.06, -ln * 0.5], p + [0.0, -0.14, -ln]], 0.06, a_, b_, n=10, seg=6)
    J.build("SerpentBeard", horn, parent=jw, origin=BB.HINGE)
    for name, sgn, par, org, z0 in (("TeethUp", -1, head, (0, 0, 0), -0.15), ("TeethLow", 1, jw, BB.HINGE, -0.27)):
        G = S.Tubes()
        for i, f in enumerate(np.linspace(0.30, 1.72, 12)):
            fang = i in ((9, 10) if sgn < 0 else (10,))
            x = 0.36 - 0.03 * f if f < 1.45 else 0.33 - 0.75 * (f - 1.45)
            ln = (0.62 if sgn < 0 else 0.40) if fang else r.uniform(0.13, 0.24)
            G.pair([(x, f, z0), (x + 0.01, f + 0.03, z0 + sgn * ln * 0.55), (x, f - 0.07, z0 + sgn * ln)], 0.03 + ln * 0.10, "#7fb8d8", "#ffffff", n=12, seg=8)
        G.build(name, tooth, parent=par, origin=org)
    for s in (1, -1):
        S.eyeball(f"SerpentEye{s}", E * [s, 1, 1], ER, (0.74 * s, 0.70, -0.10), eye, parent=head)
    L.export_glb(os.path.join(OUT, "year_serpent.glb"))


# outfit, hairstyle (None = hair pieces are added on the page), hair colour, streak colour, skin
CAST = dict(hero=(hero, None, None, None, "#efc49c"), finn=(finn, None, None, None, "#e4b088"), nana=(nana, "anime_buns", "#c9c4c0", "#a8a29e", "#e8bc98"),
            sister=(sister, "anime_hime", "#5a3018", "#8a4c24", "#efc49c"), king=(king, "anime_villain", "#d8cfae", "#f0c860", "#e2cdb8"),
            folka=(folka, "anime_storm", "#5a3a24", None, "#e2b48c"), folkb=(folkb, "anime_bob", "#6a3a22", None, "#eec4a0"))


def character(w):
    L.reset()
    rig = L.make_rig("YearRig")
    b = L.Builder(L.BONES)
    fn, st, col, streak, sk = CAST[w]
    skin = L.mat("skin", sk, 0.55)
    fn(b, skin, rig)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, L.mat("face", "#ffffff", 0.6))
    if st:
        H.add(rig, st, L.mat("hair_main", col, 0.42), tie=L.mat("cloth_hairtie", "#c8202c", 0.7), streak=L.mat("streak_main", streak, 0.42) if streak else None)
    C.finish(b, rig, "Outfit")
    L.export_glb(os.path.join(OUT, f"year_{w}.glb"))


def weapon(w, fn):
    L.reset()
    b = L.Builder()
    fn(b)
    b.to_object(w.capitalize())
    L.export_glb(os.path.join(OUT, f"year_{w}.glb"))


JOBS = {**{w: (lambda w=w: character(w)) for w in CAST},
        "mane": lambda: hair_piece("mane", mane, H.Anime), "beard": lambda: hair_piece("beard", lambda h: beard(h, 2.75)),
        "shorthair": lambda: hair_piece("shorthair", H.anime_hero, H.Anime), "finnhair": lambda: hair_piece("finnhair", H.anime_wolf, H.Anime),
        "staff": lambda: weapon("staff", staff), "scythe": lambda: weapon("scythe", scythe), "wolf": wolf, "serpent": serpent}

if __name__ == "__main__":
    for w in sys.argv[1:] or JOBS:
        JOBS[w]()
        print("year:", w, flush=True)
