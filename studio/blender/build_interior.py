"""Detailed interior kit: a carved front door and a furnished hallway, made of reusable pieces.

Run: .venv/bin/python blender/build_interior.py  -> assets/interior.glb
Copy the pieces you need into a film's set: door(), casing(), wall_panels(), floorboards(), bookshelf(), side_table(),
sconce(), picture(), coat_rack(), rug(), beams(). Every piece takes a Builder and a position.
The door leaf is its own object ("DoorLeaf") with its origin on the hinge, so rotation around the up axis opens it.
Blender coords: x = right, y = away from the camera (back wall at y = 5), z = up. The camera looks along +y.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
W, WALL, H = 6.0, 5.0, 10.0                     # half width, back wall, height
DW, DH = 3.7, 7.5                               # door opening
rnd = random.Random(8)
X90 = (math.pi / 2, 0, 0)


def shade(h, k):
    return "#" + "".join(f"{max(0, min(255, round(int(h[i:i + 2], 16) * k))):02x}" for i in (1, 3, 5))


class Kit(L.Builder):
    """Builder whose wood grain runs along the longest side of a tall piece (posts, planks, panels)."""

    def _merge(self, tmp, m, bone, smooth, decal_uv=None):
        n0 = len(self.bm.faces)
        zs, xs = [v.co.z for v in tmp.verts], [v.co.x for v in tmp.verts]
        ys = [v.co.y for v in tmp.verts]
        tall = m.name.startswith("wood") and max(zs) - min(zs) > max(max(xs) - min(xs), max(ys) - min(ys))
        deep = m.name.startswith("wood_floor")
        super()._merge(tmp, m, bone, smooth, decal_uv)
        if tall or deep:
            off = rnd.uniform(0, 4)
            self.bm.faces.ensure_lookup_table()
            for f in self.bm.faces[n0:]:
                for lo in f.loops:
                    u, v = lo[self.uv].uv
                    lo[self.uv].uv = (v + off, u + off)


class M:
    pass


def mats():
    m = M()
    m.floor = [L.mat(f"wood_floor{i}", shade("#8a5a34", k), 0.6) for i, k in enumerate((0.8, 0.95, 1.1, 0.7))]
    m.dark, m.mid, m.lite = L.mat("wood_dark", "#4a2c1a", 0.6), L.mat("wood_mid", "#6e4426", 0.6), L.mat("wood_lite", "#946034", 0.6)
    m.door = [L.mat(f"wood_door{i}", shade("#7a2c20", k), 0.6) for i, k in enumerate((1.0, 0.86, 1.14))]
    m.deep = L.mat("wood_doordeep", "#451610", 0.7)
    m.paper, m.stripe = L.mat("plaster_paper", "#38584e", 0.9), L.mat("cloth_stripe", "#2c4840", 0.9)
    m.motif = L.mat("cloth_motif", "#7c8a58", 0.8)
    m.iron, m.brass = L.mat("metal_iron", "#3a3838", 0.45, 1.0), L.mat("metal_brass", "#c8953c", 0.28, 1.0)
    m.black, m.glow = L.mat("plain_black", "#0a0808", 0.9), L.mat("glow_bulb", "#ffd08a", 0.3, 0, 2)
    m.under = L.mat("glow_under", "#8dff9a", 0.3, 0, 2)
    m.wax, m.white = L.mat("plain_wax", "#efe2c4", 0.5), L.mat("plaster_white", "#e8dfcc", 0.9)
    m.red, m.gold, m.cream = L.mat("knit_red", "#8a2028", 0.9), L.mat("knit_gold", "#c08a34", 0.9), L.mat("knit_cream", "#d8c8a4", 0.9)
    m.navy = L.mat("knit_navy", "#24304e", 0.9)
    m.books = [L.mat(f"leather_book{i}", c, 0.6) for i, c in enumerate(("#7a2424", "#24506a", "#3a5a2c", "#8a6428", "#4a2c5a", "#23262e", "#9a4a24"))]
    m.page, m.green, m.pot = L.mat("plain_page", "#e2d6b8", 0.9), L.mat("cloth_leaf", "#3f7a3a", 0.7), L.mat("plaster_pot", "#a4553a", 0.8)
    m.glass = L.mat("plain_bottle", "#3c7c74", 0.08)
    return m


def moulding(b, x0, x1, z0, z1, y, m, w=0.12, d=0.10):
    """A rectangle of raised trim (two stepped profiles), used on panels and frames."""
    for k, (ww, dd) in enumerate(((w, d * 0.6), (w * 0.5, d))):
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        b.box((cx, y - dd / 2, z1), (x1 - x0 + ww, dd, ww), m, bevel=0.02)
        b.box((cx, y - dd / 2, z0), (x1 - x0 + ww, dd, ww), m, bevel=0.02)
        b.box((x0, y - dd / 2, cz), (ww, dd, z1 - z0), m, bevel=0.02)
        b.box((x1, y - dd / 2, cz), (ww, dd, z1 - z0), m, bevel=0.02)


def door(m):
    """The leaf, hinge at x = 0, opening to +x. Planked core, stiles and rails, carved panels, iron straps, lock."""
    b = Kit()
    w, h, y = DW - 0.12, DH - 0.12, 0.0
    b.box((w / 2, 0.08, h / 2 + 0.06), (w, 0.18, h), m.deep, bevel=0.02)
    for i in range(6):                                                                     # planks seen inside the panels
        b.box((w * (i + 0.5) / 6, y - 0.03, h / 2 + 0.06), (w / 6 - 0.035, 0.12, h - 0.1), m.door[i % 3], bevel=0.03)
    for x in (0.24, w - 0.24, w / 2):
        b.box((x, y - 0.14, h / 2 + 0.06), (0.44 if x != w / 2 else 0.3, 0.16, h), m.door[0], bevel=0.035)
    rails = (0.36, 2.75, 3.55, h - 0.16)
    for z, t in zip(rails, (0.6, 0.36, 0.36, 0.5)):
        b.box((w / 2, y - 0.145, z), (w, 0.16, t), m.door[2], bevel=0.035)
    for s in (0, 1):
        x0, x1 = (0.46, w / 2 - 0.15) if s == 0 else (w / 2 + 0.15, w - 0.46)
        cx = (x0 + x1) / 2
        for z0, z1 in ((0.66, 2.57), (3.73, h - 0.41)):
            moulding(b, x0 + 0.04, x1 - 0.04, z0 + 0.04, z1 - 0.04, y - 0.13, m.door[1], w=0.11, d=0.12)
            b.box((cx, y - 0.10, (z0 + z1) / 2), (x1 - x0 - 0.36, 0.13, z1 - z0 - 0.36), m.door[2], bevel=0.065, seg=2)   # raised field
            zc = (z0 + z1) / 2                                                              # carved rosette
            for k in range(8):
                a = k * math.pi / 4
                b.sphere((cx + math.cos(a) * 0.17, y - 0.17, zc + math.sin(a) * 0.17), 0.12, m.door[1], scale=(1.0, 0.4, 0.5), rot=(0, -a, 0), seg=12)
            b.sphere((cx, y - 0.19, zc), 0.085, m.brass, scale=(1, 0.6, 1), seg=14)
            if z1 - z0 > 2.2:
                for s2 in (1, -1):                                                           # leaves above and below
                    for k in (-1, 0, 1):
                        b.sphere((cx + k * 0.12, y - 0.165, zc + s2 * (0.62 - abs(k) * 0.12)), 0.2, m.door[1], scale=(0.35, 0.3, 1.0), rot=(0, k * 0.6 * s2, 0), seg=12)
    for z in (0.95, 6.35):                                                                  # iron strap hinges
        b.box((1.05, y - 0.245, z), (2.1, 0.05, 0.24), m.iron, bevel=0.02)
        b.cyl((2.2, y - 0.245, z), 0.24, 0.05, m.iron, rot=X90, seg=4)
        for s in (1, -1):
            b.sphere((1.75, y - 0.245, z + s * 0.2), 0.17, m.iron, scale=(1.3, 0.16, 0.6), rot=(0, -0.7 * s, 0), seg=12)
        for x in (0.25, 0.7, 1.15, 1.6, 2.2):
            b.sphere((x, y - 0.28, z), 0.065, m.iron, scale=(1, 0.7, 1), seg=10)
        b.cyl((-0.03, y - 0.24, z), 0.1, 0.5, m.iron, seg=14)
    for x in (0.12, w - 0.12):                                                               # studs
        for k in range(15):
            b.sphere((x, y - 0.23, 0.35 + k * (h - 0.6) / 14), 0.04, m.brass, seg=8)
    px = w - 0.3                                                                             # lock plate, ring handle, keyhole
    b.box((px, y - 0.24, 3.15), (0.36, 0.05, 1.15), m.brass, bevel=0.02)
    moulding(b, px - 0.15, px + 0.15, 2.62, 3.68, y - 0.255, m.brass, w=0.04, d=0.03)
    b.cyl((px, y - 0.36, 3.4), 0.055, 0.25, m.brass, rot=X90, seg=14)
    b.sphere((px, y - 0.52, 3.4), 0.155, m.brass, scale=(1, 0.8, 1), seg=20)
    b.cyl((px, y - 0.275, 2.95), 0.055, 0.03, m.black, rot=X90, seg=14)
    b.box((px, y - 0.275, 2.85), (0.05, 0.03, 0.2), m.black, bevel=0)
    for z in (4.55, 4.95):                                                                   # two bolts and a chain: someone is scared
        b.box((w - 0.36, y - 0.25, z), (0.62, 0.07, 0.17), m.iron, bevel=0.02)
        b.cyl((w - 0.22, y - 0.31, z), 0.045, 0.62, m.iron, rot=(0, math.pi / 2, 0), seg=12)
        b.sphere((w - 0.4, y - 0.38, z), 0.06, m.iron, seg=10)
    for k in range(9):
        t = k / 8
        b.cyl((w - 0.62 + t * 0.62, y - 0.31, 5.62 - 0.32 * math.sin(t * math.pi)), 0.07, 0.025, m.brass, rot=(math.pi / 2 if k % 2 else 0.3, 0.5, 0), seg=12)
    b.sphere((w / 2, y - 0.25, 5.15), 0.09, m.brass, seg=14)                                 # peephole
    b.sphere((w / 2, y - 0.31, 5.15), 0.05, m.black, seg=10)
    for z in (0.1,):
        b.box((w / 2, y - 0.235, 0.34), (w - 0.3, 0.03, 0.42), m.brass, bevel=0.01)           # kick plate
    ob = b.to_object("DoorLeaf")
    ob.location = (-DW / 2 + 0.06, WALL - 0.05, 0)


def casing(b, m):
    """Architrave: fluted posts on blocks, a carved lintel with a cornice and a keystone, threshold."""
    y = WALL
    for s in (1, -1):
        x = s * (DW / 2 + 0.3)
        b.box((x, y - 0.13, DH / 2), (0.62, 0.3, DH), m.mid, bevel=0.03)
        for k in range(4):
            b.cyl((x - 0.195 + k * 0.13, y - 0.28, DH / 2 + 0.2), 0.05, DH - 1.6, m.lite, seg=12)     # flutes
        b.box((x, y - 0.2, 0.42), (0.74, 0.42, 0.84), m.mid, bevel=0.04)
        b.box((x, y - 0.22, 0.88), (0.8, 0.46, 0.1), m.lite, bevel=0.03)
        b.box((x, y - 0.2, DH + 0.02), (0.76, 0.42, 0.6), m.mid, bevel=0.04)
        for r, d in ((0.2, 0.05), (0.13, 0.1), (0.06, 0.15)):
            b.cyl((x, y - 0.41 - d / 2, DH + 0.02), r, d, m.lite, rot=X90, seg=24)                     # bullseye
        b.box((s * (DW / 2 - 0.02), y + 0.1, DH / 2), (0.1, 0.4, DH), m.dark, bevel=0.02)
    b.box((0, y - 0.14, DH + 0.1), (DW, 0.3, 0.5), m.mid, bevel=0.03)
    n = 13
    for k in range(n):                                                                             # dentils
        b.box((-DW / 2 + (k + 0.5) * DW / n, y - 0.33, DH + 0.25), (0.15, 0.12, 0.16), m.lite, bevel=0.02)
    for k, (z, d) in enumerate(((0.42, 0.5), (0.54, 0.62), (0.66, 0.72))):
        b.box((0, y - d / 2 + 0.05, DH + z), (DW + 1.5 + k * 0.12, d, 0.12), m.lite if k % 2 else m.mid, bevel=0.035)
    b.box((0, y - 0.36, DH + 0.05), (0.42, 0.22, 0.62), m.lite, bevel=0.05, rot=(0.12, 0, 0))
    b.box((0, y - 0.15, 0.05), (DW + 0.1, 0.7, 0.1), m.dark, bevel=0.03)
    b.box((0, y + 0.25, 0.10), (DW, 0.04, 0.05), m.under, bevel=0)                                  # eerie light under the door


def wall_panels(b, m, x0, x1, top=3.3, y=WALL):
    """Wainscot with raised fields, chair rail, skirting; striped wallpaper with small motifs above; cornice."""
    w = x1 - x0
    cx = (x0 + x1) / 2
    b.box((cx, y - 0.04, top / 2), (w, 0.1, top), m.dark, bevel=0)
    n = max(1, round(w / 1.25))
    for k in range(n):
        a, c = x0 + k * w / n + 0.17, x0 + (k + 1) * w / n - 0.17
        moulding(b, a, c, 0.85, top - 0.35, y - 0.09, m.mid, w=0.1, d=0.1)
        b.box(((a + c) / 2, y - 0.1, (0.5 + top) / 2), (c - a - 0.24, 0.1, top - 1.45), m.mid, bevel=0.045, seg=2)
    for z, d, t, mt in ((0.24, 0.24, 0.48, m.mid), (0.52, 0.18, 0.1, m.lite), (top, 0.26, 0.16, m.lite), (top - 0.12, 0.18, 0.12, m.mid)):
        b.box((cx, y - d / 2, z), (w, d, t), mt, bevel=0.03)
    k = x0 + 0.25
    while k < x1 - 0.1:                                                                            # stripes + motifs
        b.box((k, y - 0.005, (top + H) / 2), (0.26, 0.03, H - top), m.stripe, bevel=0)
        z = top + 0.55 + (0.45 if int(k * 2) % 2 else 0)
        while z < H - 0.6 and k + 0.3 < x1 - 0.1:
            for a in (0, 1, 2, 3):
                an = a * math.pi / 2
                b.sphere((k + 0.3 + math.cos(an) * 0.055, y - 0.02, z + math.sin(an) * 0.075), 0.055, m.motif, scale=(1 if a % 2 == 0 else 0.55, 0.15, 1 if a % 2 else 0.55), seg=8)
            z += 0.9
        k += 0.6
    for z, d in ((H - 0.12, 0.5), (H - 0.32, 0.32), (H - 0.47, 0.18)):
        b.box((cx, y - d / 2, z), (w, d, 0.18), m.mid if d > 0.4 else m.lite, bevel=0.05)


def floorboards(b, m):
    x = -W
    while x < W:
        w = rnd.choice((0.55, 0.62, 0.7))
        y = -9.0 - rnd.uniform(0, 2)
        while y < WALL:
            ln = rnd.uniform(2.6, 4.6)
            b.box((x + w / 2, y + ln / 2, -0.06 + rnd.uniform(-0.012, 0.012)), (w - 0.025, ln - 0.025, 0.12), rnd.choice(m.floor), bevel=0.014, seg=1)
            for s in (0.12, ln - 0.12):
                for q in (0.14, w - 0.14):
                    b.cyl((x + q, y + s, 0.004), 0.022, 0.012, m.iron, seg=6)
            y += ln
        x += w
    b.box((0, -2, -0.16), (2 * W, 16, 0.08), m.black, bevel=0)


def rug(b, m, y0=-1.2, y1=3.7, w=3.9):
    cy, ln = (y0 + y1) / 2, y1 - y0
    for k, (mt, s) in enumerate(((m.red, 0), (m.gold, 0.2), (m.navy, 0.3), (m.cream, 0.62), (m.red, 0.7))):
        b.box((0, cy, 0.035 + k * 0.006), (w - 2 * s, ln - 2 * s, 0.05), mt, bevel=0.015)
    for k in range(5):                                                                             # diamonds
        y = y0 + 0.95 + k * (ln - 1.9) / 4
        for r, mt, h in ((0.36, m.gold, 0), (0.26, m.navy, 0.007), (0.13, m.cream, 0.014)):
            b.cyl((0, y, 0.068 + h), r * 1.3, 0.05, mt, seg=4)
    for k in range(44):
        for y, s in ((y0, -1), (y1, 1)):
            b.box((-w / 2 + (k + 0.5) * w / 44, y + s * 0.1, 0.03), (0.035, 0.24, 0.03), m.cream, bevel=0.008, seg=1, rot=(0, 0, rnd.uniform(-0.25, 0.25)))


def sconce(b, m, x, z, y=WALL):
    b.sphere((x, y - 0.06, z), 0.26, m.brass, scale=(0.8, 0.3, 1.25), seg=20)
    pts = [(0, 0.1, -0.05), (0, 0.3, -0.22), (0, 0.5, -0.18), (0, 0.58, 0.0)]
    for p, q in zip(pts, pts[1:]):
        d = [q[i] - p[i] for i in range(3)]
        ln = math.hypot(d[1], d[2])
        b.cyl((x, y - (p[1] + q[1]) / 2, z + (p[2] + q[2]) / 2), 0.035, ln + 0.05, m.brass, rot=(math.atan2(d[1], d[2]), 0, 0), seg=10)
    b.cyl((x, y - 0.58, z + 0.05), 0.09, 0.08, m.brass, radius2=0.2, seg=20)
    b.cyl((x, y - 0.58, z + 0.25), 0.085, 0.36, m.wax, seg=16)
    for a in (0.3, 2.2, 4.1):
        b.sphere((x + math.cos(a) * 0.08, y - 0.58 + math.sin(a) * 0.08, z + 0.27 + 0.05 * math.sin(a * 3)), 0.03, m.wax, scale=(1, 1, 3), seg=8)
    b.sphere((x, y - 0.58, z + 0.56), 0.055, m.glow, scale=(1, 1, 2.1), seg=12)


def picture(b, m, x, z, w, h, art, y=WALL, tilt=0.0):
    b.box((x, y - 0.05, z), (w, 0.05, h), m.black, bevel=0, rot=(0, tilt, 0))
    b.box((x, y - 0.08, z), (w - 0.12, 0.03, h - 0.12), m.cream, bevel=0, rot=(0, tilt, 0))
    moulding(b, x - w / 2, x + w / 2, z - h / 2, z + h / 2, y - 0.05, m.brass if art % 2 else m.lite, w=0.15, d=0.16)
    f = y - 0.105
    if art == 0:                                                                                    # a blocky portrait
        b.box((x, f, z - h * 0.22), (w * 0.52, 0.03, h * 0.3), m.navy, bevel=0.01)
        b.box((x, f - 0.01, z + h * 0.08), (w * 0.3, 0.03, h * 0.3), m.wax, bevel=0.05)
        b.box((x, f - 0.02, z + h * 0.24), (w * 0.36, 0.03, h * 0.1), m.dark, bevel=0.02)
        for s in (1, -1):
            b.box((x + s * w * 0.07, f - 0.03, z + h * 0.1), (0.05, 0.02, 0.09), m.black, bevel=0.01)
    else:                                                                                            # hills under a moon
        b.box((x, f + 0.005, z), (w - 0.2, 0.02, h - 0.2), m.navy, bevel=0)
        b.cyl((x + w * 0.2, f - 0.01, z + h * 0.2), 0.12, 0.02, m.wax, rot=X90, seg=20)
        b.sphere((x - w * 0.16, f, z - h * 0.3), w * 0.26, m.green, scale=(1, 0.08, 0.7), seg=20, cut_below=0)
        b.sphere((x + w * 0.2, f - 0.01, z - h * 0.3), w * 0.22, m.motif, scale=(1, 0.08, 0.5), seg=20, cut_below=0)


def book_row(b, m, x0, x1, y, z, hmax, vertical=True):
    x = x0
    while x < x1 - 0.1:
        t, h = rnd.uniform(0.09, 0.2), hmax * rnd.uniform(0.68, 0.95)
        lean = rnd.uniform(0.1, 0.2) if rnd.random() < 0.12 else 0
        mt = rnd.choice(m.books)
        cx = x + t / 2 + lean * h / 2
        b.box((cx, y, z + h / 2), (t, 0.52, h), mt, bevel=0.02, seg=2, rot=(0, lean, 0))
        if not lean:
            b.box((cx, y + 0.02, z + h / 2), (t - 0.04, 0.5, h + 0.012), m.page, bevel=0)
            for zz in (0.2, 0.8):
                b.box((cx, y - 0.262, z + h * zz), (t * 0.96, 0.012, 0.03), m.brass, bevel=0)
        x += t + 0.012 + lean * h


def bookshelf(b, m, x0, x1, h=6.6, y=WALL):
    d, cx, w = 0.95, (x0 + x1) / 2, x1 - x0
    b.box((cx, y - 0.05, h / 2), (w, 0.08, h), m.dark, bevel=0)
    for x in (x0, x1):
        b.box((x, y - d / 2, h / 2), (0.16, d, h), m.mid, bevel=0.03)
        b.box((x, y - d - 0.02, h / 2), (0.24, 0.08, h - 0.8), m.lite, bevel=0.03)
    for z, dd in ((h, 1.15), (h + 0.14, 1.28)):
        b.box((cx, y - dd / 2, z), (w + 0.42, dd, 0.15), m.lite if dd > 1.2 else m.mid, bevel=0.05)
    b.box((cx, y - d / 2, 0.22), (w + 0.2, d + 0.12, 0.44), m.mid, bevel=0.05)
    zs = [0.46, 1.66, 2.86, 4.06, 5.26]
    for i, z in enumerate(zs):
        b.box((cx, y - d / 2, z), (w - 0.1, d - 0.06, 0.1), m.lite, bevel=0.025)
        a, c = x0 + 0.14, x1 - 0.14
        if i == 2:                                                                                  # a shelf with odd things
            for k in range(3):
                b.box((a + 0.36, y - 0.5, z + 0.12 + k * 0.13), (0.6 - k * 0.05, 0.45, 0.11), m.books[k + 1], bevel=0.02, rot=(0, 0, 0.15 * k))
            b.sphere((a + 0.36, y - 0.5, z + 0.62), 0.17, m.wax, scale=(1, 1.1, 0.95), seg=18)        # skull
            for s in (1, -1):
                b.sphere((a + 0.36 + s * 0.07, y - 0.66, z + 0.63), 0.045, m.black, seg=10)
            b.sphere((c - 0.3, y - 0.5, z + 0.26), 0.2, m.glass, scale=(1, 1, 0.9), seg=18)            # bottle
            b.cyl((c - 0.3, y - 0.5, z + 0.52), 0.06, 0.26, m.glass, seg=14)
            b.cyl((c - 0.3, y - 0.5, z + 0.67), 0.055, 0.1, m.lite, seg=12)
        elif i == 4:
            book_row(b, m, a, c - 0.7, y - 0.45, z + 0.05, 1.05)
            b.cyl((c - 0.32, y - 0.5, z + 0.2), 0.15, 0.32, m.pot, radius2=0.22, seg=18)               # trailing plant
            for k in range(26):
                an, r = rnd.uniform(0, 6.3), rnd.uniform(0.05, 0.36)
                b.sphere((c - 0.32 + math.cos(an) * r, y - 0.55 - abs(math.sin(an)) * r * 0.9, z + 0.5 - r * rnd.uniform(-0.4, 1.6)), 0.09, m.green, scale=(1, 0.35, 0.7),
                         rot=(rnd.uniform(-1, 1), rnd.uniform(-1, 1), an), seg=8)
        else:
            book_row(b, m, a, c, y - 0.45, z + 0.05, 1.02)


def side_table(b, m, x, y):
    for sx in (1, -1):
        for sy in (1, -1):
            px, py = x + sx * 0.62, y + sy * 0.34
            for z, r in ((0.12, 0.08), (0.4, 0.055), (0.75, 0.085), (1.2, 0.06), (1.7, 0.09)):         # turned legs
                b.sphere((px, py, z), r, m.mid, scale=(1, 1, 1.9), seg=14)
            b.cyl((px, py, 1.05), 0.045, 2.0, m.mid, seg=12)
    b.box((x, y, 2.05), (1.5, 0.95, 0.42), m.mid, bevel=0.03)
    moulding(b, x - 0.55, x + 0.55, 1.93, 2.17, y - 0.475, m.lite, w=0.05, d=0.05)
    b.sphere((x, y - 0.55, 2.05), 0.06, m.brass, seg=12)
    b.box((x, y, 2.31), (1.78, 1.2, 0.11), m.lite, bevel=0.04)
    b.cyl((x, y, 2.372), 0.5, 0.012, m.cream, seg=32)                                                # doily
    for k in range(20):
        a = k * math.pi / 10
        b.cyl((x + math.cos(a) * 0.5, y + math.sin(a) * 0.5, 2.372), 0.07, 0.012, m.cream, seg=10)
    b.cyl((x, y, 2.42), 0.22, 0.09, m.brass, seg=24)                                                 # oil lamp
    b.sphere((x, y, 2.63), 0.2, m.glass, scale=(1, 1, 0.8), seg=20)
    b.cyl((x, y, 2.82), 0.1, 0.09, m.brass, seg=18)
    b.sphere((x, y, 3.0), 0.09, m.glow, scale=(1, 1, 1.9), seg=14)
    for k in range(8):                                                                                # lamp shade ribs
        a = k * math.pi / 4
        b.cyl((x + math.cos(a) * 0.17, y + math.sin(a) * 0.17, 3.05), 0.014, 0.45, m.brass, seg=6)
    b.cyl((x, y, 3.3), 0.21, 0.08, m.brass, radius2=0.05, seg=20)
    b.box((x - 0.55, y - 0.25, 2.4), (0.4, 0.28, 0.07), m.books[0], bevel=0.02, rot=(0, 0, 0.4))
    b.cyl((x + 0.55, y - 0.2, 2.48), 0.1, 0.22, m.white, seg=18)


def coat_rack(b, m, x, z, y=WALL):
    b.box((x, y - 0.12, z), (1.7, 0.1, 0.32), m.lite, bevel=0.04)
    for k, dx in enumerate((-0.6, 0, 0.6)):
        b.cyl((x + dx, y - 0.28, z), 0.035, 0.26, m.brass, rot=X90, seg=10)
        b.sphere((x + dx, y - 0.42, z + 0.03), 0.065, m.brass, seg=12)
    b.sphere((x - 0.6, y - 0.32, z - 1.0), 0.5, m.navy, scale=(0.75, 0.42, 2.0), seg=22)               # coat
    b.box((x - 0.6, y - 0.54, z - 1.05), (0.05, 0.05, 1.6), m.gold, bevel=0.01)
    for k in range(4):
        b.sphere((x - 0.52, y - 0.55, z - 0.55 - k * 0.36), 0.04, m.brass, seg=8)
    for k in range(14):                                                                               # scarf
        b.box((x + 0.0 + 0.03 * math.sin(k), y - 0.42, z - 0.12 - k * 0.13), (0.24, 0.09, 0.14), m.red if k % 4 < 2 else m.cream, bevel=0.03, seg=2)
    b.cyl((x + 0.6, y - 0.44, z - 0.1), 0.36, 0.05, m.dark, rot=(1.25, 0, 0), seg=26)                  # hat
    b.cyl((x + 0.6, y - 0.36, z - 0.02), 0.22, 0.3, m.dark, rot=(1.25, 0, 0), radius2=0.19, seg=24)
    # umbrella stand
    b.cyl((x + 0.55, y - 0.45, 0.5), 0.26, 1.0, m.brass, radius2=0.3, seg=26)
    for zz in (0.08, 0.92):
        b.cyl((x + 0.55, y - 0.45, zz), 0.32, 0.07, m.brass, seg=26)
    for dx, mt, r in ((-0.08, m.red, 0.12), (0.1, m.navy, -0.1)):
        b.cyl((x + 0.55 + dx, y - 0.45, 1.45), 0.1, 1.3, mt, radius2=0.03, rot=(0.08, r, 0), seg=12)
        b.cyl((x + 0.55 + dx + r * 0.9, y - 0.5, 2.2), 0.03, 0.35, m.lite, rot=(0.08, r, 0), seg=8)


def beams(b, m):
    b.box((0, -2, H + 0.1), (2 * W, 16, 0.2), m.dark, bevel=0)
    for y in (3.6, 0.4, -2.8):
        b.box((0, y, H - 0.28), (2 * W, 0.6, 0.56), m.mid, bevel=0.06)
        for s in (1, -1):
            b.box((s * (W - 0.7), y, H - 1.05), (0.34, 0.36, 1.7), m.mid, bevel=0.05, rot=(0, s * 0.8, 0))


def build():
    L.reset()
    m = mats()
    b = Kit(grime=True)
    b.box((-(W + DW / 2) / 2, WALL + 0.2, H / 2), (W - DW / 2, 0.4, H), m.paper, bevel=0)              # back wall around the door
    b.box(((W + DW / 2) / 2, WALL + 0.2, H / 2), (W - DW / 2, 0.4, H), m.paper, bevel=0)
    b.box((0, WALL + 0.2, (H + DH) / 2), (DW, 0.4, H - DH), m.paper, bevel=0)
    b.box((0, WALL + 0.5, H / 2), (DW + 1, 0.1, H), m.black, bevel=0)
    wall_panels(b, m, -W, -DW / 2 - 0.6)
    wall_panels(b, m, DW / 2 + 0.6, W)
    for s in (1, -1):
        b.box((s * (W + 0.2), -2, H / 2), (0.4, 16, H), m.paper, bevel=0)
        b.box((s * (W - 0.05), -2, 1.6), (0.12, 16, 3.2), m.dark, bevel=0)
        for z, d, t in ((0.24, 0.24, 0.48), (3.3, 0.26, 0.16), (H - 0.15, 0.5, 0.25)):
            b.box((s * (W - d / 2), -2, z), (d, 16, t), m.lite if z > 3 else m.mid, bevel=0.03)
        for k in range(9):
            b.box((s * (W - 0.12), 4.1 - k * 1.45, 1.85), (0.1, 1.05, 2.0), m.mid, bevel=0.045, seg=2)
    casing(b, m)
    floorboards(b, m)
    rug(b, m)
    sconce(b, m, -3.3, 6.3)
    sconce(b, m, 3.3, 6.3)
    bookshelf(b, m, -5.75, -3.95, h=6.5)
    coat_rack(b, m, 3.55, 5.1)
    side_table(b, m, 5.0, 3.6)
    picture(b, m, 5.0, 6.4, 1.15, 1.5, 0, tilt=0.0)
    picture(b, m, 4.7, 8.2, 1.4, 0.95, 1)
    picture(b, m, -4.7, 8.2, 1.5, 1.0, 3)
    beams(b, m)
    b.to_object("Room")
    door(m)
    L.export_glb(os.path.join(OUT, "interior.glb"))
    print("interior exported")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build()
