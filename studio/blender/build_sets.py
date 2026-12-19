"""Interior + props for the 2-minute film: the throne hall (with hinged doors) and the floating supply cart.

Run: .venv/bin/python blender/build_sets.py   -> assets/throne.glb, assets/cart.glb
Blender coords: the hall runs along Y; the throne is at +Y, the doors at -Y (camera side).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def throne_hall():
    L.reset()
    b = L.Builder(grime=True)
    floor = L.mat("stone_slab", "#6f6678", 0.6)
    wall = L.mat("plaster_darkstone", "#3a3446", 0.9)
    trim = L.mat("plaster_trim", "#544c62", 0.9)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    carpet = L.mat("cloth_crimson", "#8a1626", 0.9)
    purple = L.mat("cloth_purple", "#4a1f6e", 0.85)
    win = L.mat("glow_purple", "#b04dff", 0.4, emit=3.0)
    fire = L.mat("glow_fire", "#ff8a2a", 0.4, emit=9.0)
    iron = L.mat("metal_iron", "#2a2c30", 0.45, 0.8)
    b.box((0, 0, -0.25), (40, 96, 0.5), floor, bevel=0.0)
    b.box((0, -2, 0.04), (6, 84, 0.08), carpet, bevel=0.02)
    for x in (-3.1, 3.1):
        b.box((x, -2, 0.07), (0.25, 84, 0.1), gold, bevel=0.02)
    for s in (-1, 1):
        b.box((19.5 * s, 0, 14), (3, 96, 28), wall, bevel=0.2)
        for y in range(-40, 41, 10):
            b.cyl((12.5 * s, y, 12), 1.4, 24, trim, seg=20)
            b.box((12.5 * s, y, 24.4), (3.6, 3.6, 0.9), gold, bevel=0.1)
            b.box((12.5 * s, y, 0.4), (3.4, 3.4, 0.8), trim, bevel=0.1)
        for y in range(-35, 40, 10):
            b.box((18.1 * s, y, 13), (0.3, 4.0, 14), win, bevel=0.05)              # tall windows
            b.box((17.9 * s, y, 20.3), (0.5, 4.6, 0.5), gold, bevel=0.05)
            b.box((17.6 * s, y + 5, 15), (0.15, 3.0, 9), purple, bevel=0.03)        # banners
            b.box((17.5 * s, y + 5, 16.5), (0.1, 1.3, 1.3), gold, bevel=0.05, rot=(math.radians(45), 0, 0))
    b.box((0, 0, 28.6), (40, 96, 1.2), wall, bevel=0.0)                            # ceiling
    b.box((0, 48.5, 14), (40, 1, 28), wall, bevel=0.1)                             # back wall
    b.box((0, 48.0, 20), (14, 0.4, 14), purple, bevel=0.05)                        # giant banner behind the throne
    b.box((0, 47.7, 22), (4, 0.3, 4), gold, bevel=0.1, rot=(0, math.radians(45), 0))
    b.box((0, -48.5, 22), (40, 1, 12), wall, bevel=0.1)                            # wall above the doors
    for s in (-1, 1):
        b.box((13 * s, -48.5, 8), (14, 1, 16), wall, bevel=0.1)
    # dais + throne
    for k, (w, d, h) in enumerate(((16, 12, 0.6), (12, 9, 1.2), (8, 6, 1.8))):
        b.box((0, 41 - k * 0.5, h / 2), (w, d, h), trim if k % 2 == 0 else floor, bevel=0.1)
    b.box((0, 41.5, 2.6), (3.6, 3.2, 1.6), purple, bevel=0.2)                      # seat
    b.box((0, 43.0, 6.0), (3.8, 0.7, 8.0), gold, bevel=0.15)                       # backrest
    b.box((0, 42.6, 6.0), (2.8, 0.2, 6.6), purple, bevel=0.1)
    for k in range(5):
        x = (k - 2) * 0.8
        b.cyl((x, 43.0, 10.4 + (0.8 if k == 2 else 0.3)), 0.2, 1.4 + (1.0 if k == 2 else 0), gold, radius2=0.0, seg=8)
    for s in (-1, 1):
        b.box((1.95 * s, 41.5, 3.6), (0.4, 3.2, 0.5), gold, bevel=0.08)
    # braziers along the carpet and beside the throne
    for (x, y) in [(-5.5, y) for y in range(-36, 33, 12)] + [(5.5, y) for y in range(-36, 33, 12)] + [(-6.5, 40), (6.5, 40)]:
        b.cyl((x, y, 1.6), 0.35, 3.2, iron, seg=12)
        b.cyl((x, y, 3.35), 0.9, 0.5, iron, radius2=0.5, seg=16)
        b.sphere((x, y, 3.8), 0.55, fire, scale=(1, 1, 1.3), seg=10, smooth=False)
    b.to_object("Hall")
    # hinged doors: separate objects whose origin sits on the hinge
    for s, name in ((-1, "DoorL"), (1, "DoorR")):
        d = L.Builder(grime=True)
        wood = L.mat("wood_doordark", "#3a2416", 0.8)
        d.box((-s * 3, 0, 8), (6, 0.8, 16), wood, bevel=0.1)
        for z in (3, 8, 13):
            d.box((-s * 3, -0.45, z), (5.8, 0.15, 0.35), iron, bevel=0.04)
        d.cyl((-s * 5.2, -0.5, 8), 0.35, 0.2, gold, rot=(math.pi / 2, 0, 0), seg=16)
        ob = d.to_object(name)
        ob.location = (6 * s, -48.5, 0)
    L.export_glb(os.path.join(OUT, "throne.glb"))


def cart():
    L.reset()
    b = L.Builder(grime=True)
    wood = L.mat("wood_brown", "#6a4128", 0.8)
    dark = L.mat("wood_navydark", "#2a1d3d", 0.8)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    purple = L.mat("cloth_purple", "#4a1f6e", 0.85)
    glow = L.mat("glow_purple", "#b04dff", 0.3, emit=6.0)
    crate = L.mat("wood_crate", "#a67a4a", 0.8)
    b.box((0, 0, 1.6), (3.2, 6.0, 0.4), wood, bevel=0.06)
    for s in (-1, 1):
        b.box((1.55 * s, 0, 2.3), (0.15, 6.0, 1.2), wood, bevel=0.04)
        b.box((0, 2.95 * s, 2.3), (3.2, 0.15, 1.2), wood, bevel=0.04)
        for y in (-1.9, 1.9):
            b.cyl((1.75 * s, y, 1.1), 0.85, 0.25, dark, rot=(0, math.pi / 2, 0), seg=20)
            b.cyl((1.85 * s, y, 1.1), 0.22, 0.2, gold, rot=(0, math.pi / 2, 0), seg=12)
    for (x, y, z, sz) in ((-0.7, -1.5, 2.4, 1.2), (0.6, -1.3, 2.3, 1.0), (0.0, 0.5, 2.5, 1.3), (-0.6, 2.0, 2.3, 1.0), (0.7, 1.9, 2.3, 0.9), (0.1, 0.4, 3.5, 0.9)):
        b.box((x, y, z), (sz, sz, sz), crate, bevel=0.06)
    b.cyl((0, -2.6, 4.2), 0.07, 3.4, dark, seg=8)
    b.box((0.55, -2.6, 5.0), (1.0, 0.05, 1.4), purple, bevel=0.02)                 # pennant
    b.box((0.55, -2.65, 5.05), (0.4, 0.05, 0.4), gold, bevel=0.02, rot=(0, math.radians(45), 0))
    for y in (-2.2, 0, 2.2):                                                        # floating runes underneath
        b.box((0, y, 0.25), (2.2, 0.5, 0.08), glow, bevel=0.03)
    b.to_object("Cart")
    L.export_glb(os.path.join(OUT, "cart.glb"))


if __name__ == "__main__":
    throne_hall()
    cart()
    print("sets exported")
