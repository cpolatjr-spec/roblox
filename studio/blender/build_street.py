"""Build the evening bakery street set.

Run: .venv/bin/python blender/build_street.py   -> assets/street.glb
Blender coords: camera looks from -Y towards +Y; shop fronts sit at y = 10.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
FONT = "/usr/share/fonts/truetype/google-fonts/ofl/crimsontext/CrimsonText-Regular.ttf"
R90 = math.pi / 2


def window(b, cx, z0, w, h, frame, glow, sill, y=9.9, cols=2, rows=2, shutters=None):
    """Glowing window with a frame, mullions, sill and optional shutters."""
    b.box((cx, y + 0.05, z0 + h / 2), (w, 0.2, h), glow, bevel=0.0)
    t = 0.18
    for x in (cx - w / 2, cx + w / 2):
        b.box((x, y - 0.12, z0 + h / 2), (t, 0.3, h + t), frame, bevel=0.04)
    for z in (z0, z0 + h):
        b.box((cx, y - 0.12, z), (w + t, 0.3, t), frame, bevel=0.04)
    for i in range(1, cols):
        b.box((cx - w / 2 + w * i / cols, y - 0.08, z0 + h / 2), (0.1, 0.16, h), frame, bevel=0.02)
    for i in range(1, rows):
        b.box((cx, y - 0.08, z0 + h * i / rows), (w, 0.16, 0.1), frame, bevel=0.02)
    b.box((cx, y - 0.35, z0 - 0.12), (w + 0.7, 0.8, 0.22), sill, bevel=0.05)
    if shutters:
        for s in (-1, 1):
            b.box((cx + s * (w / 2 + 0.55), y - 0.15, z0 + h / 2), (0.85, 0.14, h + 0.1), shutters, bevel=0.04)


def awning(b, x0, x1, z_front, z_back, y_front, y_back, c1, c2, stripe=1.0):
    """Sloped striped awning with scalloped front edge."""
    n = int(round((x1 - x0) / stripe))
    dy, dz = y_back - y_front, z_back - z_front
    length = math.hypot(dy, dz)
    ang = math.atan2(dz, dy)
    for i in range(n):
        x = x0 + stripe * (i + 0.5)
        m = c1 if i % 2 == 0 else c2
        b.box((x, (y_front + y_back) / 2, (z_front + z_back) / 2), (stripe, length, 0.1), m,
              bevel=0.02, rot=(ang, 0, 0))
        # scallop: half disc hanging under the front edge
        b.cyl((x, y_front + 0.02, z_front), stripe / 2, 0.1, m, rot=(R90, 0, 0), half=True, seg=24)


def house(b, x0, x1, height, wall, trim, roof, y=10.0, depth=8.0):
    cx = (x0 + x1) / 2
    w = x1 - x0
    b.box((cx, y + depth / 2, height / 2), (w, depth, height), wall, bevel=0.1)
    b.box((cx, y - 0.25, 0.5), (w + 0.1, 0.5, 1.0), trim, bevel=0.06)                  # plinth
    b.box((cx, y - 0.35, height - 0.3), (w + 0.4, 0.9, 0.6), trim, bevel=0.08)         # cornice
    # gabled roof (two slabs)
    rh = 3.2
    for s in (-1, 1):
        b.box((cx, y + depth / 2 + s * depth / 4, height + rh / 2 - 0.2),
              (w + 0.8, math.hypot(depth / 2, rh) + 0.5, 0.4), roof, bevel=0.06,
              rot=(-s * math.atan2(rh, depth / 2), 0, 0))
    b.box((cx + w * 0.25, y + depth * 0.6, height + rh + 0.4), (0.9, 0.9, 2.5), trim, bevel=0.06)  # chimney


def village_house(name, w, height, wall, roof, loc, rotz, glow, frame, trim, floors=2):
    """A standalone house, front facing -Y at local y=0, placed and rotated as its own object."""
    hb = L.Builder(grime=True)
    house(hb, -w / 2, w / 2, height, wall, trim, roof, y=0.0, depth=7.0)
    cols = max(1, int(w // 4))
    for f in range(floors):
        z0 = 1.6 + f * 4.6
        for c in range(cols):
            cx = -w / 2 + w * (c + 0.5) / cols
            if f == 0 and c == cols // 2:
                hb.box((cx, -0.15, 1.8), (2.2, 0.3, 3.6), frame, bevel=0.06)               # door
                hb.box((cx, -0.32, 2.9), (1.3, 0.1, 1.0), glow, bevel=0.03)
                continue
            if z0 + 2.8 < height - 1.0:
                window(hb, cx, z0, 2.0, 2.6, frame, glow, trim, y=-0.1, shutters=roof if (c + f) % 2 else None)
    ob = hb.to_object(name)
    ob.location = loc
    ob.rotation_euler = (0, 0, rotz)
    return ob


def village(trim, glow, *roofs):
    """Fill the dome: a taller row behind the shops, houses down both sides, a few in the corners.
    All corners checked against the dome (centre (0, 8, 0) in Blender, radius 60)."""
    import random
    rnd = random.Random(11)
    walls = [L.mat(n, c, 0.9) for n, c in (("plaster_mint", "#9cc9a6"), ("plaster_lavender", "#a99ad0"), ("plaster_peach", "#eaa880"),
                                             ("plaster_sky", "#86b3d9"), ("plaster_butter", "#ead27a"), ("plaster_rose", "#d98a9a"))]
    frames = [L.mat("wood_white", "#efeae0", 0.7), L.mat("wood_navy", "#203f7a", 0.7)]
    spots = []
    for k, x in enumerate((-30, -15, 0, 15, 30)):                                   # back row (taller, behind the shops)
        spots.append((x, 22.0, 0.0, 13.5, 14 + (k % 3) * 2.5))
    for s in (-1, 1):                                                               # side rows facing the square
        for k, y in enumerate((-18.0, -5.0)):
            spots.append((37.0 * s, y, 0.0, 12.0, 11 + (k % 2) * 2.5))
        spots.append((18.0 * s, -30.0, math.pi + s * 0.25, 11.0, 11.0))            # front row, facing the square
        spots.append((33.0 * s, -26.0, s * -0.55, 10.0, 10.5))                       # front corners
    n = 0
    for (x, y, rz, w, h) in spots:
        if abs(x) > 35 and rz == 0.0:                                               # side houses face the centre
            rz = -math.pi / 2 if x > 0 else math.pi / 2
        # check the house corners (incl. roof) against the dome
        d, total_h = 7.0, h + 3.4
        ok = True
        for cx in (-w / 2, w / 2):
            for cy in (0, d):
                wx = x + cx * math.cos(rz) - cy * math.sin(rz)
                wy = y + cx * math.sin(rz) + cy * math.cos(rz)
                if wx * wx + (wy - 8) ** 2 + total_h ** 2 > 57.5 ** 2:
                    ok = False
        if not ok:
            print("skipped house at", x, y, "(would poke through the dome)")
            continue
        village_house(f"House{n}", w, h, rnd.choice(walls), rnd.choice(roofs), (x, y, 0), rz, glow, rnd.choice(frames), trim,
                      floors=3 if h > 14 else 2)
        n += 1
    print("village houses:", n)


def build():
    L.reset()
    b = L.Builder(grime=True)

    # Materials
    cobble = L.mat("stone_cobble", "#a99a88", 0.85)
    slab = L.mat("stone_slab", "#cbbfae", 0.8)
    orange = L.mat("plaster_orange", "#df9443", 0.9)
    pink = L.mat("plaster_pink", "#e7a0a2", 0.9)
    teal = L.mat("plaster_teal", "#6aa79c", 0.9)
    cream = L.mat("plaster_cream", "#f0e3c6", 0.85)
    navy = L.mat("wood_navy", "#203f7a", 0.7)
    brown = L.mat("wood_brown", "#7a4a2a", 0.75)
    shelf = L.mat("wood_light", "#b9824f", 0.75)
    roof_red = L.mat("wood_roofred", "#8e3a34", 0.8)
    roof_teal = L.mat("wood_roofteal", "#2f6a68", 0.8)
    roof_blue = L.mat("wood_roofblue", "#2d3f6b", 0.8)
    aw_blue = L.mat("cloth_blue", "#24508f", 0.85)
    aw_cream = L.mat("cloth_cream", "#efe1c2", 0.85)
    aw_green = L.mat("cloth_green", "#2f7f6c", 0.85)
    glow_win = L.mat("glow_window", "#ffd58a", 0.5, emit=4.0)
    glow_shop = L.mat("glow_shop", "#ffc477", 0.6, emit=2.5)
    glow_lamp = L.mat("glow_lamp", "#ffe2a8", 0.4, emit=8.0)
    glass = L.mat("glass_shop", "#ffe9c4", 0.05)
    iron = L.mat("metal_iron", "#2a2c30", 0.45, 0.8)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    clock = L.mat("clock_face", "#f3ead6", 0.6)
    crust = L.mat("bread_crust", "#c47a32", 0.6)
    crust_l = L.mat("bread_light", "#e2ac62", 0.7)
    leaf = L.mat("cloth_leaf", "#3f7d3a", 0.8)
    flower = L.mat("cloth_flower", "#e2445a", 0.6)
    pot = L.mat("plaster_pot", "#b5603a", 0.85)

    # Ground: cobbled street + raised pavement in front of the shops
    b.box((0, 0, -0.1), (150, 140, 0.2), cobble, bevel=0.0)
    b.box((0, 8.0, 0.15), (80, 4.0, 0.3), slab, bevel=0.05)
    b.box((0, 6.0, 0.15), (80, 0.35, 0.32), cream, bevel=0.06)                          # kerb

    # --- Bakery (x -9..9) ---
    b.box((0, 14, 9.0), (18, 8, 18), orange, bevel=0.1)
    b.box((0, 9.75, 0.6), (18.1, 0.5, 1.2), navy, bevel=0.06)                           # base
    for x in (-8.75, 8.75):                                                               # pilasters
        b.box((x, 9.7, 9), (0.7, 0.6, 18), cream, bevel=0.08)
    b.box((0, 9.55, 17.6), (19.4, 1.2, 0.8), cream, bevel=0.1)                          # cornice
    b.box((0, 9.75, 12.85), (18.2, 0.5, 0.3), cream, bevel=0.05)                        # string course

    # Shop window (x -7.5..2.5, z 1.2..7.8): glowing interior, shelves, bread, glass, frame
    wx0, wx1, wz0, wz1 = -7.5, 2.5, 1.3, 7.8
    wcx = (wx0 + wx1) / 2
    b.box((wcx, 10.0, (wz0 + wz1) / 2), (wx1 - wx0, 0.2, wz1 - wz0), glow_shop, bevel=0.0)
    for z in (2.6, 4.6, 6.4):
        b.box((wcx, 9.55, z), (wx1 - wx0 - 0.3, 0.8, 0.14), shelf, bevel=0.03)
        for i, x in enumerate([wcx - 4 + k * 1.45 for k in range(6)]):
            if z == 2.6:   # round loaves
                b.sphere((x, 9.5, z + 0.36), 0.42, crust, scale=(1.0, 0.85, 0.7), seg=18)
            elif z == 4.6:  # baguettes leaning
                b.sphere((x, 9.5, z + 0.5), 0.17, crust, scale=(1, 1, 3.4), rot=(0, 0.25, 0), seg=14)
            else:          # buns
                b.sphere((x - 0.3, 9.5, z + 0.25), 0.3, crust_l, scale=(1, 0.9, 0.75), seg=14)
                b.sphere((x + 0.35, 9.5, z + 0.25), 0.3, crust, scale=(1, 0.9, 0.75), seg=14)
    b.box((wcx, 9.05, (wz0 + wz1) / 2), (wx1 - wx0, 0.05, wz1 - wz0), glass, bevel=0.0)
    window(b, wcx, wz0, wx1 - wx0, wz1 - wz0, navy, glow_shop, navy, y=9.15, cols=3, rows=1)

    # Door (x 4..7.4)
    b.box((5.7, 9.6, 3.6), (3.1, 0.3, 6.4), navy, bevel=0.06)
    b.box((5.7, 9.42, 5.2), (2.1, 0.1, 2.4), glow_win, bevel=0.03)
    b.box((5.7, 9.38, 5.2), (0.1, 0.12, 2.4), navy, bevel=0.01)
    b.box((5.7, 9.38, 2.3), (2.1, 0.1, 2.2), L.mat("wood_navydark", "#172e5a", 0.7), bevel=0.04)
    b.sphere((6.9, 9.3, 3.6), 0.13, gold, seg=12)
    b.box((5.7, 9.45, 7.0), (3.5, 0.4, 0.3), cream, bevel=0.05)

    # Awning over window and door + sign board + lamps
    awning(b, -9.0, 8.0, 8.3, 9.9, 6.9, 9.95, aw_blue, aw_cream)
    b.box((0, 9.55, 11.15), (13.5, 0.5, 2.5), navy, bevel=0.08)
    for z in (9.95, 12.35):
        b.box((0, 9.28, z), (13.6, 0.12, 0.12), cream, bevel=0.03)
    for x in (-6.75, 6.75):
        b.box((x, 9.28, 11.15), (0.12, 0.12, 2.52), cream, bevel=0.03)
    for x in (-7.8, 7.8):                                                                  # wall lanterns
        b.box((x, 9.4, 11.3), (0.12, 0.7, 0.12), iron, bevel=0.02)
        b.box((x, 8.95, 11.0), (0.5, 0.5, 0.7), glow_lamp, bevel=0.06)
        b.box((x, 8.95, 11.45), (0.66, 0.66, 0.14), iron, bevel=0.03)
        b.box((x, 8.95, 10.6), (0.56, 0.56, 0.1), iron, bevel=0.03)
    for x in (-3.5, 3.5):                                                                  # sign spotlights
        b.box((x, 9.0, 12.6), (1.8, 0.25, 0.14), glow_lamp, bevel=0.03)

    # Upper floor: windows with shutters + flower boxes, big clock in the middle
    for x in (-6.0, 6.0):
        window(b, x, 13.6, 2.8, 3.2, navy, glow_win, cream, cols=2, rows=2, shutters=navy)
        b.box((x, 9.35, 13.25), (2.9, 0.6, 0.45), pot, bevel=0.05)
        for k in range(5):
            fx = x - 1.1 + k * 0.55
            b.sphere((fx, 9.3, 13.6), 0.26, leaf, seg=10)
            b.sphere((fx + 0.1, 9.15, 13.8), 0.13, flower, seg=10)
    b.cyl((0, 9.7, 15.3), 2.35, 0.5, navy, rot=(R90, 0, 0), seg=48)
    b.cyl((0, 9.45, 15.3), 2.12, 0.1, gold, rot=(R90, 0, 0), seg=48)
    b.cyl((0, 9.4, 15.3), 1.98, 0.1, clock, rot=(R90, 0, 0), seg=48, smooth=False, decal=True)

    # --- Neighbours ---
    house(b, -24.5, -9.4, 16.5, pink, cream, roof_red)
    window(b, -17.0, 1.4, 6.5, 5.0, L.mat("wood_white", "#efeae0", 0.7), glow_shop, cream, cols=3, rows=1)
    awning(b, -21.0, -13.0, 7.3, 8.4, 7.6, 9.95, aw_green, aw_cream)
    for x in (-20.5, -13.5):
        window(b, x, 10.5, 2.4, 3.2, L.mat("wood_white", "#efeae0", 0.7), glow_win, cream, shutters=roof_red)
    house(b, 9.4, 25.0, 20.0, teal, cream, roof_teal)
    window(b, 17.0, 1.4, 5.5, 5.0, L.mat("wood_white", "#efeae0", 0.7), glow_shop, cream, cols=2, rows=1)
    awning(b, 13.0, 21.0, 7.3, 8.4, 7.6, 9.95, aw_blue, aw_cream)
    for x in (13.5, 20.5):
        for z in (10.5, 15.0):
            window(b, x, z, 2.4, 3.0, L.mat("wood_white", "#efeae0", 0.7),
                   glow_win if (x + z) % 3 else L.mat("glow_dim", "#e9b46a", 0.6, emit=1.2), cream)
    house(b, -40, -24.6, 22.0, L.mat("plaster_blue", "#7b8fc4", 0.9), cream, roof_blue)
    house(b, 25.1, 40, 15.0, L.mat("plaster_yellow", "#e8c766", 0.9), cream, roof_red)
    for x in (-34, -29):
        window(b, x, 12.0, 2.4, 3.0, cream, glow_win, cream)
    for x in (29, 35):
        window(b, x, 8.0, 2.4, 3.0, cream, glow_win, cream)

    # Street lamp (left) and props (right)
    lx, ly = -10.5, 7.2
    b.cyl((lx, ly, 0.5), 0.45, 1.0, iron, seg=16)
    b.cyl((lx, ly, 5.0), 0.16, 9.0, iron, seg=12)
    b.box((lx, ly, 9.65), (1.1, 1.1, 0.16), iron, bevel=0.04)
    b.box((lx, ly, 10.35), (0.85, 0.85, 1.2), glow_lamp, bevel=0.08)
    for dx in (-0.45, 0.45):
        for dy in (-0.45, 0.45):
            b.box((lx + dx, ly + dy, 10.35), (0.08, 0.08, 1.25), iron, bevel=0.0)
    b.cyl((lx, ly, 11.1), 0.75, 0.35, iron, radius2=0.25, seg=16)

    cx, cy = 8.3, 7.4                                                                     # bread crate
    b.box((cx, cy, 0.95), (2.2, 1.4, 1.3), brown, bevel=0.06)
    for k in range(6):
        b.sphere((cx - 0.8 + k * 0.32, cy, 1.9), 0.15, crust, scale=(1, 1, 3.2), rot=(0, 0.3 - k * 0.1, 0), seg=12)
    b.box((cx + 2.0, cy + 0.6, 0.8), (1.2, 1.2, 1.0), brown, bevel=0.06)                 # second crate
    b.sphere((cx + 2.0, cy + 0.6, 1.5), 0.42, crust, scale=(1, 0.9, 0.6), seg=16)
    b.cyl((-12.8, 7.9, 0.9), 0.75, 1.5, pot, radius2=0.95, seg=20)                       # potted shrub
    b.sphere((-12.8, 7.9, 2.4), 1.0, leaf, seg=14)

    # --- Set dressing: pebbles, weeds, leaves, a flour sack ---
    import random
    rnd = random.Random(5)
    rock = L.mat("rock_pebble", "#8e8476", 0.9)
    rock2 = L.mat("rock_pebbledark", "#6e665c", 0.9)
    grass = L.mat("cloth_grass", "#5f7d35", 0.85)
    leafc = [L.mat("cloth_leafdry", "#b8662b", 0.8), L.mat("cloth_leafdry2", "#8a4a22", 0.8),
             L.mat("cloth_leafdry3", "#c99a3a", 0.8)]
    feet = [(-1.95, 0.0), (2.15, -0.3)]
    def clear(x, y):
        return all((x - fx) ** 2 + (y - fy) ** 2 > 1.4 ** 2 for fx, fy in feet)
    for _ in range(140):
        x, y = rnd.uniform(-11, 11), rnd.uniform(-7, 5.6)
        if not clear(x, y):
            continue
        r = rnd.uniform(0.05, 0.17)
        b.sphere((x, y, r * 0.25), r, rock if rnd.random() < 0.6 else rock2, scale=(1, rnd.uniform(0.7, 1.2), 0.55),
                 seg=6, rot=(0, 0, rnd.uniform(0, 3.14)), smooth=False)
    def tuft(x, y, z, size):
        for _ in range(rnd.randint(5, 9)):
            h = size * rnd.uniform(0.5, 1.0)
            a, tilt = rnd.uniform(0, 6.28), rnd.uniform(0.1, 0.5)
            b.cyl((x + rnd.uniform(-0.12, 0.12), y + rnd.uniform(-0.12, 0.12), z + h / 2), 0.045, h, grass,
                  radius2=0.0, seg=4, rot=(tilt * math.cos(a), tilt * math.sin(a), 0), smooth=False)
    for x in [rnd.uniform(-20, 20) for _ in range(26)]:
        tuft(x, 6.25 + rnd.uniform(-0.15, 0.1), 0.05, rnd.uniform(0.35, 0.7))       # along the kerb
    for x in [rnd.uniform(-20, 20) for _ in range(18)]:
        tuft(x, 9.55, 0.3, rnd.uniform(0.3, 0.55))                                  # wall base
    for _ in range(10):
        x, y = rnd.uniform(-10, 10), rnd.uniform(-6, 5)
        if clear(x, y):
            tuft(x, y, 0.0, rnd.uniform(0.2, 0.4))                                  # between cobbles
    for _ in range(45):
        x, y = rnd.uniform(-11, 11), rnd.uniform(-7, 6)
        if clear(x, y):
            b.box((x, y, 0.03), (0.22, 0.14, 0.02), rnd.choice(leafc), bevel=0.0,
                  rot=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.uniform(0, 3.14)))
    sack = L.mat("canvas_sack", "#d8ccb0", 0.9)
    b.sphere((6.9, 7.3, 0.85), 0.75, sack, scale=(0.85, 0.7, 1.15), seg=18)
    b.cyl((6.9, 7.3, 1.85), 0.25, 0.35, sack, seg=10)

    b.to_object("Street")
    village(cream, glow_win, roof_red, roof_teal, roof_blue)
    L.text_object("BakerySign", "BAKERY", FONT, 1.9, (0, 9.25, 11.05),
                  L.mat("wood_signtext", "#f2e6c8", 0.6), extrude=0.07, spacing=1.35)
    L.export_glb(os.path.join(OUT, "street.glb"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build()
    print("street exported")
