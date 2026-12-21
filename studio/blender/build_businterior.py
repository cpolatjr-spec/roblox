"""The Last Bus: detailed interior trim and one carved folding-door panel, made with the interior kit (build_interior.py).

Run: .venv/bin/python blender/build_businterior.py  -> assets/businterior.glb
Objects: "BusTrim" (static, bus coordinates: floor y 0, front +z, door on the -x side) and "DoorPanel" (origin on its
hinge, reaching along +z; the film places it four times).
Coordinates below are the film's (x, y up, z to the front); bb/ss/cc convert them to Blender (x, -z, y).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
from build_interior import Kit, shade  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
rnd = random.Random(12)
Z0, Z1 = -12.5, 17.0
POSTS = [Z0 + 0.3, -7.75, -4.25, -0.75, 2.75, 6.25, 10.9, 15.7]
ROWS = [-9.5, -6, -2.5, 1, 4.5, 8]


class Bus(Kit):
    def bb(self, x, y, z, w, h, d, m, bevel=0.02, seg=1, rot=None):
        self.box((x, -z, y), (w, d, h), m, bevel=bevel, seg=seg, rot=rot)

    def ss(self, x, y, z, r, m, scale=(1, 1, 1), seg=10, rot=None):
        self.sphere((x, -z, y), r, m, scale=(scale[0], scale[2], scale[1]), seg=seg, rot=rot)

    def cc(self, x, y, z, r, h, m, ax="y", seg=12, r2=None):
        rot = {"y": None, "x": (0, math.pi / 2, 0), "z": (math.pi / 2, 0, 0)}[ax]
        self.cyl((x, -z, y), r, h, m, seg=seg, rot=rot, **({"radius2": r2} if r2 else {}))

    def frame(self, x, y0, y1, z0, z1, m, s, w=0.1, d=0.1):
        """a rectangle of stepped moulding on a wall at x, standing out along s (+-1)"""
        for ww, dd in ((w, d * 0.6), (w * 0.5, d)):
            for y in (y0, y1):
                self.bb(x + s * dd / 2, y, (z0 + z1) / 2, dd, ww, z1 - z0 + ww, m)
            for z in (z0, z1):
                self.bb(x + s * dd / 2, (y0 + y1) / 2, z, dd, y1 - y0, ww, m)

    def rosette(self, x, y, z, m, brass, s, r=1.0):
        for k in range(8):
            a = k * math.pi / 4
            self.ss(x + s * 0.03, y + math.sin(a) * 0.17 * r, z + math.cos(a) * 0.17 * r, 0.12 * r, m, scale=(0.4, 0.5, 1.0), rot=(a, 0, 0), seg=8)
        self.ss(x + s * 0.06, y, z, 0.085 * r, brass, scale=(0.6, 1, 1), seg=10)


def mats():
    class M:
        pass
    m = M()
    m.floor = [L.mat(f"wood_floor{i}", shade("#8a5a34", k), 0.6) for i, k in enumerate((0.8, 0.95, 1.1, 0.7))]
    m.dark, m.mid, m.lite = L.mat("wood_dark", "#4a2414", 0.6), L.mat("wood_mid", "#7a3c22", 0.6), L.mat("wood_lite", "#a8623a", 0.6)
    m.ceil = [L.mat(f"wood_ceil{i}", shade("#a87c50", k), 0.6) for i, k in enumerate((0.9, 1.0, 1.08))]
    m.brass, m.iron = L.mat("metal_brass", "#c8953c", 0.28, 1.0), L.mat("metal_iron", "#3a3838", 0.45, 1.0)
    m.paint = [L.mat(f"wood_paint{i}", shade("#1a6a66", k), 0.5) for i, k in enumerate((1.0, 0.82, 1.2))]
    m.rubber = L.mat("plain_rubber", "#121216", 0.8)
    m.red, m.gold = L.mat("knit_red", "#8a2028", 0.9), L.mat("knit_gold", "#c08a34", 0.9)
    return m


def trim(m):
    b = Bus()
    # worn floorboards with nails, a long runner with gold edges down the aisle
    x = -4.85
    while x < 4.8:
        w = min(rnd.choice((0.55, 0.62, 0.7)), 4.86 - x)
        z = Z0 + 0.1 - rnd.uniform(0, 2)
        while z < Z1 - 0.2:
            ln = rnd.uniform(2.8, 4.8)
            a, c = max(z, Z0 + 0.1), min(z + ln, Z1 - 0.2)
            stairs = x < -2.95 and c > 11.15 and a < 15.45
            for p, q in (((a, 11.15), (15.45, c)) if stairs else ((a, c),)):
                if q - p < 0.3:
                    continue
                b.bb(x + w / 2, 0.012 + rnd.uniform(-0.008, 0.008), (p + q) / 2, w - 0.025, 0.08, q - p - 0.025, rnd.choice(m.floor), bevel=0.014)
                for zz in (p + 0.14, q - 0.14):
                    for xx in (0.14, w - 0.14):
                        b.cc(x + xx, 0.058, zz, 0.024, 0.012, m.iron, seg=6)
            z += ln
        x += w
    for s in (-1, 1):
        # wainscot: skirting, chair rail, framed panels with raised fields
        for z0, z1 in ([(Z0 + 0.1, 11.1), (15.5, Z1 - 0.8)] if s < 0 else [(Z0 + 0.1, 10.8), (11.1, Z1 - 0.8)]):
            zc, ln, X = (z0 + z1) / 2, z1 - z0, s * 4.8
            for y, d, t, mt in ((0.24, 0.22, 0.4, m.mid), (0.48, 0.16, 0.09, m.lite), (2.96, 0.5, 0.12, m.lite), (2.84, 0.34, 0.12, m.mid), (2.72, 0.2, 0.1, m.lite)):
                b.bb(X - s * d / 2, y, zc, d, t, ln, mt, bevel=0.03)
            n = max(1, round(ln / 1.45))
            for k in range(n):
                a, c = z0 + k * ln / n + 0.14, z0 + (k + 1) * ln / n - 0.14
                b.frame(X, 0.72, 2.5, a, c, m.mid, -s, w=0.12, d=0.11)
                b.bb(X - s * 0.04, 1.61, (a + c) / 2, 0.12, 1.42, c - a - 0.3, m.lite if k % 2 else m.mid, bevel=0.05, seg=2)
            # cornice and dentils above the windows
            for y, d, t, mt in ((6.92, 0.3, 0.14, m.lite), (6.80, 0.2, 0.12, m.mid), (7.78, 0.34, 0.16, m.mid), (7.92, 0.5, 0.14, m.lite)):
                b.bb(X - s * d / 2, y, zc, d, t, ln, mt, bevel=0.03)
            for k in range(int(ln / 0.42)):
                b.bb(X - s * 0.25, 6.66, z0 + 0.21 + k * 0.42, 0.16, 0.14, 0.2, m.lite, bevel=0.02)
        # fluted window posts with blocks, a carved rosette and a small brass lamp
        for z in POSTS:
            if s < 0 and 11.5 < z < 15:
                continue
            X = s * 4.76
            b.bb(X, 4.85, z, 0.24, 3.6, 0.5, m.mid, bevel=0.03)
            for k in range(3):
                b.cc(X - s * 0.13, 4.75, z - 0.14 + k * 0.14, 0.045, 2.5, m.lite, seg=8)
            for y in (3.2, 6.42):
                b.bb(X - s * 0.05, y, z, 0.32, 0.4, 0.6, m.mid, bevel=0.04)
            b.rosette(X - s * 0.21, 6.42, z, m.lite, m.brass, -s, 0.8)
            for y in (3.36, 3.44):
                b.ss(X - s * 0.21, y - 0.2, z + (0.16 if y > 3.4 else -0.16), 0.035, m.brass, seg=6)
    # planked ceiling between the ribs, following the arch (half width 4.9, rise 1.35 above y 7.75)
    n = 17
    for k in range(n):
        a = math.pi * (k + 0.5) / n
        cx, cy = math.cos(a) * 4.86, 7.72 + math.sin(a) * 1.32
        t = math.atan2(math.cos(a) * 1.32, -math.sin(a) * 4.86)
        da = math.pi / n
        w = math.hypot(math.sin(a) * 4.86 * da, math.cos(a) * 1.32 * da)
        b.box((cx, -(Z0 + Z1) / 2, cy), (w - 0.02, Z1 - Z0 - 0.3, 0.06), m.ceil[k % 3], bevel=0.015, seg=1, rot=(0, -t, 0))
    for z in (-9.5, -4.2, 1, 6.2, 12.8):                                     # carved ceiling roses round the lamps
        for k in range(12):
            a = k * math.pi / 6
            b.ss(math.cos(a) * 0.86, 8.93, z + math.sin(a) * 0.86, 0.25, m.lite, scale=(1.1, 0.3, 0.55), rot=(0, 0, -a), seg=8)
        b.cc(0, 8.97, z, 0.75, 0.08, m.brass, seg=28)
    # bench ends: a framed panel with a rosette, a curled top
    for z in ROWS:
        for s in (-1, 1):
            X = s * 1.56
            b.frame(X, 0.25, 1.2, z - 0.8, z + 0.8, m.lite, -s, w=0.09, d=0.06)
            b.rosette(X, 0.72, z, m.mid, m.brass, -s, 1.1)
            for q, r in ((0, 0.24), (1, 0.15), (2, 0.07)):
                b.cc(X + s * 0.02 - s * q * 0.03, 1.55, z - 0.92, r, 0.12, m.lite if q % 2 else m.mid, ax="x", seg=16)
            for k in range(6):
                b.ss(X - s * 0.02, 1.32, z - 0.75 + k * 0.3, 0.035, m.brass, seg=6)
    # the partition behind the driver and the dashboard
    for z, s in ((10.76, -1), (11.03, 1)):
        for x0, x1 in ((1.9, 3.15), (3.35, 4.6)):
            for ww, dd in ((0.12, 0.06), (0.06, 0.1)):
                for y in (0.45, 2.75):
                    b.bb((x0 + x1) / 2, y, z + s * dd / 2, x1 - x0 + ww, ww, dd, m.lite)
                for x in (x0, x1):
                    b.bb(x, 1.6, z + s * dd / 2, ww, 2.3, dd, m.lite)
            b.bb((x0 + x1) / 2, 1.6, z + s * 0.03, x1 - x0 - 0.3, 1.9, 0.1, m.mid, bevel=0.05, seg=2)
    for x in (-3.4, -2.2, -1.0, 0.2):
        for ww, dd in ((0.1, 0.05), (0.05, 0.09)):
            for y in (1.75, 2.8):
                b.bb(x, y, 15.84 - dd / 2, 1.0 + ww, ww, dd, m.lite)
            for xx in (x - 0.5, x + 0.5):
                b.bb(xx, 2.27, 15.84 - dd / 2, ww, 1.05, dd, m.lite)
    # coat hooks, a fire bucket, an old suitcase on the front shelf
    b.cc(-2.2, 0.45, 9.9 - 20.8, 0.38, 0.75, m.iron, seg=20, r2=0.46)
    for x, w, h, mt in ((-1.6, 1.7, 0.75, m.mid), (-1.5, 1.2, 0.5, m.dark)):
        y = 3.2 + h / 2 + (0.75 if h < 0.6 else 0)
        b.bb(x, y, 16.35, w, h, 0.7, mt, bevel=0.06, seg=2)
        for xx in (-0.3, 0.3):
            b.bb(x + xx * w, y, 16.35, 0.12, h + 0.03, 0.73, m.brass, bevel=0.01)
    b.to_object("BusTrim")


def door_panel(m):
    """One leaf: z 0 .. W from the hinge, y 0 .. H; carved and studded on both sides."""
    b = Bus()
    W, H = 1.04, 7.55
    P, D, Q = m.paint
    for z in (0.1, W - 0.1):
        b.bb(0, H / 2, z, 0.2, H, 0.2, P, bevel=0.03, seg=2)
    for y, h in ((0.2, 0.4), (2.45, 0.34), (5.05, 0.24), (H - 0.18, 0.36)):
        b.bb(0, y, W / 2, 0.2, h, W, Q, bevel=0.03, seg=2)
    b.bb(0, 1.35, W / 2, 0.1, 2.0, W - 0.2, D, bevel=0)
    for s in (-1, 1):
        b.frame(s * 0.05, 0.52, 2.14, 0.3, W - 0.3, P, s, w=0.1, d=0.1)
        b.bb(s * 0.07, 1.33, W / 2, 0.09, 1.3, W - 0.78, Q, bevel=0.04, seg=2)
        b.rosette(s * 0.115, 1.33, W / 2, Q, m.brass, s, 0.75)
        for y0, y1 in ((2.72, 4.84), (5.26, 7.1)):                              # window beads and corner leaves
            b.frame(s * 0.03, y0, y1, 0.25, W - 0.25, m.brass, s, w=0.05, d=0.08)
            for yy in (y0 + 0.1, y1 - 0.1):
                for zz in (0.35, W - 0.35):
                    b.ss(s * 0.06, yy, zz, 0.09, Q, scale=(0.4, 1, 1), seg=8)
        b.rosette(s * 0.1, 2.45, W / 2, D, m.brass, s, 0.62)
        b.rosette(s * 0.1, H - 0.18, W / 2, D, m.brass, s, 0.62)
        b.bb(s * 0.105, 0.2, W / 2, 0.03, 0.3, W - 0.12, m.brass, bevel=0.01)    # kick plate
        for z in (0.1, W - 0.1):                                                 # studs all the way up
            for k in range(19):
                b.ss(s * 0.105, 0.45 + k * (H - 0.8) / 18, z, 0.034, m.brass, seg=6)
        for y in (0.95, 3.9, 6.85):                                              # strap hinges
            b.bb(s * 0.115, y, 0.22, 0.04, 0.16, 0.46, m.iron, bevel=0.015)
            b.ss(s * 0.125, y, 0.46, 0.1, m.iron, scale=(0.3, 1, 1), seg=8)
            for z in (0.12, 0.3):
                b.ss(s * 0.14, y, z, 0.035, m.brass, seg=6)
    for y in (0.95, 3.9, 6.85):
        b.cc(0, y, -0.01, 0.13, 0.4, m.iron, seg=12)
    b.bb(0, H / 2, W - 0.005, 0.1, H, 0.06, m.rubber, bevel=0.02)
    b.to_object("DoorPanel")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    L.reset()
    mm = mats()
    trim(mm)
    door_panel(mm)
    L.export_glb(os.path.join(OUT, "businterior.glb"))
    print("businterior exported")
