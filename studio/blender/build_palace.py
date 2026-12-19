"""The Emperor's palace: a dark spired castle on a rocky hill (seen on the horizon).

Run: .venv/bin/python blender/build_palace.py   -> assets/palace.glb   (front faces -Y)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def build():
    L.reset()
    b = L.Builder(grime=True)
    rock = L.mat("stone_slab", "#6b6274", 0.9)
    wall = L.mat("plaster_darkstone", "#3d3848", 0.9)
    trim = L.mat("plaster_trim", "#5a5368", 0.9)
    roof = L.mat("wood_roofdark", "#2a1d3d", 0.8)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    win = L.mat("glow_red", "#ff4a3d", 0.5, emit=5.0)
    gem = L.mat("glow_purple", "#b04dff", 0.3, emit=6.0)

    b.sphere((0, 0, -6), 60, rock, scale=(1.0, 0.8, 0.42), seg=24, cut_below=0.0, smooth=False)   # hill
    base = 19.0
    # curtain wall with crenellations
    for s in (-1, 1):
        b.box((0, 22 * s, base + 5), (52, 3, 10), wall, bevel=0.3)
        b.box((26 * s, 0, base + 5), (3, 44, 10), wall, bevel=0.3)
        for k in range(13):
            b.box((-24 + k * 4, 22 * s - 0 * s, base + 10.8), (2, 3.2, 1.6), trim, bevel=0.15)
    def tower(x, y, r, h, roof_h):
        b.cyl((x, y, base + h / 2), r, h, wall, seg=24)
        b.cyl((x, y, base + h + 0.6), r + 0.8, 1.2, trim, seg=24)
        b.cyl((x, y, base + h + 1.2 + roof_h / 2), r + 0.9, roof_h, roof, radius2=0.0, seg=24, smooth=False)
        b.cyl((x, y, base + h + 1.2 + roof_h + 1.2), 0.25, 2.4, gold, seg=8)
        for k in range(3):
            zz = base + h * (0.35 + 0.22 * k)
            b.box((x, y - r + 0.1, zz), (1.1, 0.4, 2.0), win, bevel=0.1)
    for x, y in ((-26, -22), (26, -22), (-26, 22), (26, 22)):
        tower(x, y, 4.5, 20, 12)
    tower(-12, -8, 5.5, 34, 16)
    tower(12, -8, 5.5, 34, 16)
    # central keep + great spire
    b.box((0, 4, base + 18), (20, 18, 36), wall, bevel=0.4)
    b.box((0, -5.2, base + 30), (8, 0.6, 10), win, bevel=0.2)
    b.cyl((0, 4, base + 36 + 13), 7.5, 26, roof, radius2=0.0, seg=32, smooth=False)
    b.cyl((0, 4, base + 36 + 26 + 4), 0.5, 8, gold, seg=8)
    b.sphere((0, 4, base + 36 + 26 + 8.5), 1.4, gem, seg=16)
    # gate
    b.box((0, -23.6, base + 4), (8, 1, 8), L.mat("wood_brown", "#4a2a1a", 0.8), bevel=0.2)
    b.to_object("Palace")
    L.export_glb(os.path.join(OUT, "palace.glb"))


if __name__ == "__main__":
    build()
    print("palace exported")
