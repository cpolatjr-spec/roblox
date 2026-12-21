"""Characters for "Never Take the Last Bus": the hero, Leo, Nora, Sam, Ruby, the Driver and little Walter.

Run: .venv/bin/python blender/build_bus.py [theo leo nora sam ruby driver walter]  -> assets/<name>.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X. The other missing kids are recoloured clones (engine.js).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def start(name, skin="#f0c8a0"):
    L.reset()
    rig = L.make_rig(name + "Rig")
    return rig, L.Builder(L.BONES), L.mat("skin", skin, 0.55), L.mat("face", "#ffffff", 0.6)


def finish(b, rig, name):
    b.to_object(name.capitalize(), rig)
    L.export_glb(os.path.join(OUT, name + ".glb"))


def legs(b, pants, shoe, sole, sock=None, shorts=None, skin=None):
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        if shorts:
            b.box((x, 0, 1.55), (1.04, 1.04, 0.92), shorts, bone, bevel=0.06)
            b.box((x, 0, 0.9), (0.92, 0.92, 0.6), skin, bone, bevel=0.06)
        else:
            b.box((x, 0, 1.17), (1.0, 1.0, 1.68), pants, bone, bevel=0.06)
            b.box((x, 0, 0.5), (1.05, 1.05, 0.16), pants, bone, bevel=0.04)                     # turn-up
        if sock:
            b.box((x, 0, 0.55), (0.98, 0.98, 0.45), sock, bone, bevel=0.05)
        b.box((x, -0.06, 0.24), (1.05, 1.2, 0.3), shoe, bone, bevel=0.09)
        b.box((x, -0.07, 0.07), (1.09, 1.26, 0.14), sole, bone, bevel=0.03)
        for k in range(3):
            b.box((x, -0.5 + k * 0.13, 0.4 + k * 0.012), (0.5, 0.05, 0.03), sole, bone, bevel=0.01)   # laces


def sleeves(b, top, cuff, skin, short=False, stripe=None):
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        if short:
            b.box((x, 0, 3.55), (1.04, 1.04, 0.95), top, bone, bevel=0.08)
            b.box((x, 0, 3.1), (1.07, 1.07, 0.1), cuff, bone, bevel=0.03)
            b.box((x, 0, 2.5), (0.94, 0.94, 1.2), skin, bone, bevel=0.08)
        else:
            b.box((x, 0, 3.15), (1.0, 1.0, 1.72), top, bone, bevel=0.08)
            b.box((x, 0, 2.34), (1.05, 1.05, 0.2), cuff, bone, bevel=0.04)
            b.box((x, 0, 2.08), (0.94, 0.94, 0.34), skin, bone, bevel=0.08)
        if stripe:
            for z in (3.7, 3.35):
                b.box((x, 0, z), (1.03, 1.03, 0.12), stripe, bone, bevel=0.02)


def cap_hair(b, hair, seed=3, tufts=14, z=5.12):
    rnd = random.Random(seed)
    b.sphere((0, 0.06, z), 0.7, hair, "Head", scale=(1.0, 1.0, 0.62), seg=28, cut_below=0.0)
    for _ in range(tufts):
        a, r = math.radians(rnd.uniform(0, 360)), rnd.uniform(0.2, 0.6)
        b.sphere((math.cos(a) * r, math.sin(a) * r + 0.06, z + 0.3 + rnd.uniform(-0.05, 0.08)), 0.22, hair, "Head",
                 scale=(0.8, 0.8, 0.9), seg=10, rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0))
    for s in (1, -1):
        b.sphere((0.66 * s, 0.0, 4.92), 0.16, hair, "Head", scale=(0.5, 0.9, 1.3), seg=10)


def fringe(b, hair, tilt=0.5, z=5.12):
    for x in (-0.42, -0.14, 0.14, 0.42):
        b.sphere((x, -0.6, z), 0.17, hair, "Head", scale=(1.0, 0.5, 0.9), seg=10, rot=(0, tilt * x, 0))


def theo():
    """The hero: a red hoodie with a hood and a white drawstring, blue jeans, white trainers, brown hair, a yellow backpack."""
    rig, b, skin, face = start("Theo")
    red, dk = L.mat("knit_red", "#d23a30", 0.85), L.mat("knit_reddark", "#8e2420", 0.85)
    white, jean = L.mat("cloth_white", "#f4f2ea", 0.7), L.mat("denim_blue", "#3c5f96", 0.85)
    shoe, bag = L.mat("leather_white", "#e8e8ec", 0.45), L.mat("cloth_bag", "#f0b428", 0.8)
    bagd, buckle = L.mat("cloth_bagdark", "#a87414", 0.8), L.mat("metal_buckle", "#c8ccd4", 0.3, 1.0)
    hair = L.mat("hair_brown", "#5a3018", 0.45)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), red, "Torso", bevel=0.09)
    b.box((0, 0, 2.1), (2.05, 1.05, 0.2), dk, "Torso", bevel=0.04)
    b.box((0, -0.52, 2.6), (1.25, 0.08, 0.62), dk, "Torso", bevel=0.05)                       # kangaroo pocket
    b.sphere((0, 0.28, 4.0), 0.72, dk, "Torso", scale=(1.15, 0.75, 0.42), seg=20)              # hood
    for s in (1, -1):
        b.cyl((0.24 * s, -0.55, 3.6), 0.035, 0.62, white, "Torso", seg=8)
        b.sphere((0.24 * s, -0.56, 3.28), 0.06, white, "Torso", seg=8)
        b.box((0.62 * s, -0.52, 3.3), (0.2, 0.07, 1.4), bagd, "Torso", bevel=0.02)             # straps
        b.box((0.62 * s, -0.56, 3.1), (0.26, 0.05, 0.14), buckle, "Torso", bevel=0.02)
    b.box((0, 0.82, 3.1), (1.5, 0.7, 1.7), bag, "Torso", bevel=0.16)
    b.box((0, 1.2, 2.75), (1.1, 0.24, 0.8), bagd, "Torso", bevel=0.08)
    b.box((0, 1.2, 3.55), (1.2, 0.1, 0.08), buckle, "Torso", bevel=0.02)
    sleeves(b, red, dk, skin)
    legs(b, jean, shoe, white)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    cap_hair(b, hair)
    fringe(b, hair)
    finish(b, rig, "theo")


def leo():
    """Leo, the best friend: green and white striped shirt, orange cap worn backwards, black curls, tan shorts."""
    rig, b, skin, face = start("Leo", "#9a6844")
    top, stripe = L.mat("knit_main", "#2f9e5a", 0.85), L.mat("knit_stripe", "#f0f0e4", 0.85)
    shorts, sock = L.mat("cloth_shorts", "#c8a468", 0.8), L.mat("knit_sock", "#f0f0ea", 0.9)
    shoe, sole = L.mat("leather_shoe", "#c23a2a", 0.4), L.mat("cloth_sole", "#f0eee6", 0.7)
    cap, capd, hair = L.mat("cloth_cap", "#f07a1e", 0.75), L.mat("cloth_capdark", "#b4520e", 0.75), L.mat("hair_black", "#17120f", 0.5)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), top, "Torso", bevel=0.08)
    for z in (2.35, 2.8, 3.25, 3.7):
        b.box((0, 0, z), (2.03, 1.03, 0.2), stripe, "Torso", bevel=0.02)
    sleeves(b, top, stripe, skin, short=True, stripe=stripe)
    legs(b, None, shoe, sole, sock=sock, shorts=shorts, skin=skin)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(8)
    for k in range(22):                                                                          # curls under the cap
        a = k / 22 * math.tau
        if math.sin(a) < -0.75:
            continue
        b.sphere((math.cos(a) * 0.64, math.sin(a) * 0.64 + 0.04, 4.98 + rnd.uniform(-0.12, 0.06)), 0.19, hair, "Head", seg=10)
    b.sphere((0, 0.03, 5.14), 0.72, cap, "Head", scale=(1.0, 1.0, 0.68), seg=28, cut_below=0.0)
    b.box((0, 0.84, 5.14), (1.05, 0.6, 0.08), capd, "Head", bevel=0.03, rot=(-0.15, 0, 0))    # peak at the back
    b.sphere((0, 0.03, 5.62), 0.09, capd, "Head", seg=10)
    finish(b, rig, "leo")


def nora():
    """Nora: purple dungaree dress over a yellow shirt, two long brown plaits with ribbons."""
    rig, b, skin, face = start("Nora", "#f2ceb0")
    top, dress = L.mat("knit_main", "#f2c63c", 0.85), L.mat("denim_dress", "#7a4ab4", 0.8)
    dk, btn = L.mat("denim_dressdark", "#543084", 0.8), L.mat("metal_button", "#e8c860", 0.3, 1.0)
    sock, shoe, sole = L.mat("knit_sock", "#f4f0f4", 0.9), L.mat("leather_shoe", "#3a2038", 0.4), L.mat("cloth_sole", "#e8e4e0", 0.7)
    hair, rib = L.mat("hair_brown", "#7a4420", 0.45), L.mat("cloth_ribbon", "#e8407a", 0.6)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), top, "Torso", bevel=0.08)
    b.box((0, -0.05, 2.75), (1.5, 1.04, 1.1), dress, "Torso", bevel=0.05)
    b.box((0, 0, 2.2), (2.06, 1.06, 0.5), dress, "Torso", bevel=0.05)
    b.box((0, -0.59, 2.95), (0.7, 0.04, 0.5), dk, "Torso", bevel=0.02)
    for s in (1, -1):
        b.box((0.58 * s, -0.5, 3.6), (0.24, 0.07, 0.8), dress, "Torso", bevel=0.02)
        b.box((0.58 * s, 0.5, 3.4), (0.24, 0.07, 1.2), dress, "Torso", bevel=0.02)
        b.cyl((0.58 * s, -0.57, 3.24), 0.09, 0.05, btn, "Torso", rot=(1.5708, 0, 0), seg=14)
    sleeves(b, top, top, skin, short=True)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        b.box((0.5 * side, 0, 1.62), (1.1, 1.14, 0.8), dress, bone, bevel=0.06)
        b.box((0.5 * side, 0, 1.26), (1.13, 1.17, 0.1), dk, bone, bevel=0.03)
        b.box((0.5 * side, 0, 0.95), (0.92, 0.92, 0.6), skin, bone, bevel=0.06)
        b.box((0.5 * side, 0, 0.55), (0.98, 0.98, 0.5), sock, bone, bevel=0.05)
        b.box((0.5 * side, -0.06, 0.2), (1.05, 1.18, 0.36), shoe, bone, bevel=0.09)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.05, 5.1), 0.71, hair, "Head", scale=(1.0, 1.0, 0.66), seg=28, cut_below=0.0)
    fringe(b, hair, 0.3, 5.08)
    for s in (1, -1):
        b.sphere((0.68 * s, 0.05, 4.8), 0.2, hair, "Head", scale=(0.6, 1.0, 1.5), seg=12)
        for k in range(4):
            b.sphere(((0.78 + k * 0.02) * s, 0.1, 4.45 - k * 0.27), 0.19 - k * 0.015, hair, "Head", seg=12)
        b.box((0.84 * s, 0.1, 3.5), (0.36, 0.14, 0.18), rib, "Head", bevel=0.05, rot=(0, 0.3 * s, 0))
    finish(b, rig, "nora")


def sam():
    """Sam: blue and grey baseball jacket, round glasses, blond bowl cut."""
    rig, b, skin, face = start("Sam", "#f6d4b4")
    top, slv = L.mat("knit_main", "#2c56a8", 0.85), L.mat("leather_sleeve", "#d8d4c8", 0.6)
    shirt, dk = L.mat("cloth_shirt", "#f0f0ec", 0.8), L.mat("knit_dark", "#1a2c5a", 0.85)
    pants, shoe, sole = L.mat("cloth_pants", "#4a4438", 0.85), L.mat("leather_shoe", "#2a2a30", 0.4), L.mat("cloth_sole", "#f0f0ea", 0.7)
    hair, rim, btn = L.mat("hair_blond", "#e0b54e", 0.45), L.mat("metal_rim", "#2a2a2e", 0.35, 0.8), L.mat("metal_button", "#e0e4ea", 0.3, 1.0)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), top, "Torso", bevel=0.08)
    b.box((0, -0.5, 3.1), (0.5, 0.05, 1.7), shirt, "Torso", bevel=0.02)
    b.box((0, 0, 2.1), (2.05, 1.05, 0.22), dk, "Torso", bevel=0.04)
    b.box((0, 0, 3.98), (1.2, 0.98, 0.16), dk, "Torso", bevel=0.04)
    for z in (2.5, 2.9, 3.3, 3.7):
        b.cyl((0.36, -0.53, z), 0.055, 0.05, btn, "Torso", rot=(1.5708, 0, 0), seg=10)
    b.box((-0.62, -0.53, 3.35), (0.44, 0.05, 0.5), shirt, "Torso", bevel=0.02)                 # letter patch
    b.box((-0.62, -0.56, 3.35), (0.12, 0.04, 0.36), dk, "Torso", bevel=0.01)
    sleeves(b, slv, dk, skin)
    legs(b, pants, shoe, sole)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.04, 5.02), 0.74, hair, "Head", scale=(1.0, 1.0, 0.72), seg=30, cut_below=0.0)
    for k in range(13):                                                                          # straight fringe all round
        a = math.pi + (k / 12) * math.pi
        b.box((math.cos(a) * 0.67, math.sin(a) * 0.67, 5.02), (0.2, 0.1, 0.34), hair, "Head", bevel=0.04, rot=(0, 0, a + math.pi / 2))
    for s in (1, -1):
        for k in range(14):                                                                      # round glasses
            a = k / 14 * math.tau
            b.box((0.26 * s + math.cos(a) * 0.2, -0.69, 4.72 + math.sin(a) * 0.2), (0.1, 0.05, 0.045), rim, "Head", bevel=0.01, rot=(0, -a - math.pi / 2, 0))
    b.box((0, -0.7, 4.76), (0.12, 0.04, 0.04), rim, "Head", bevel=0.01)
    finish(b, rig, "sam")


def ruby():
    """Ruby: teal raincoat with a white collar, big curly red hair, freckly pale skin, yellow boots."""
    rig, b, skin, face = start("Ruby", "#f8dcc8")
    top, dk = L.mat("plastic_main", "#1a9aa0", 0.35), L.mat("plastic_dark", "#0e6468", 0.35)
    white, boot, sole = L.mat("cloth_white", "#f6f4ee", 0.7), L.mat("plastic_boot", "#f4c020", 0.3), L.mat("cloth_sole", "#6a5418", 0.7)
    pants, hair, btn = L.mat("cloth_pants", "#3a3a54", 0.85), L.mat("hair_red", "#d2481c", 0.5), L.mat("metal_button", "#f0e0a0", 0.3, 1.0)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), top, "Torso", bevel=0.1)
    b.box((0, 0, 2.12), (2.14, 1.14, 0.3), dk, "Torso", bevel=0.06)
    b.box((0, -0.52, 3.0), (0.1, 0.05, 1.9), dk, "Torso", bevel=0.02)
    for z in (2.5, 3.0, 3.5):
        b.cyl((0.18, -0.54, z), 0.08, 0.05, btn, "Torso", rot=(1.5708, 0, 0), seg=12)
    for s in (1, -1):
        b.box((0.32 * s, -0.5, 3.9), (0.5, 0.1, 0.2), white, "Torso", bevel=0.04, rot=(0, 0.35 * s, 0))
    sleeves(b, top, dk, skin)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        b.box((0.5 * side, 0, 1.4), (1.0, 1.0, 1.2), pants, bone, bevel=0.06)
        b.box((0.5 * side, 0, 0.55), (1.08, 1.08, 0.75), boot, bone, bevel=0.08)
        b.box((0.5 * side, -0.08, 0.17), (1.1, 1.28, 0.32), boot, bone, bevel=0.1)
        b.box((0.5 * side, -0.08, 0.05), (1.13, 1.31, 0.1), sole, bone, bevel=0.03)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.08, 5.1), 0.72, hair, "Head", scale=(1.0, 1.0, 0.66), seg=28, cut_below=0.0)
    rnd = random.Random(4)
    for k in range(46):
        a = rnd.uniform(-0.35, math.pi + 0.35)
        z = rnd.uniform(4.1, 5.5)
        r = 0.78 if z < 5.1 else 0.55
        b.sphere((math.cos(a) * r, math.sin(a) * r * 0.9 + 0.1, z), rnd.uniform(0.18, 0.27), hair, "Head", seg=10)
    fringe(b, hair, 0.6, 5.2)
    finish(b, rig, "ruby")


def uniform(b, coat, coat_d, brass, skin_or_glove, white, tie):
    b.box((0, 0, 3.0), (2.0, 1.02, 2.0), coat, "Torso", bevel=0.08)
    b.box((0, -0.5, 3.62), (0.5, 0.06, 0.75), white, "Torso", bevel=0.02)
    b.box((0, -0.54, 3.5), (0.18, 0.05, 0.9), tie, "Torso", bevel=0.02)
    b.box((0, 0, 2.12), (2.06, 1.08, 0.24), coat_d, "Torso", bevel=0.04)
    for s in (1, -1):
        b.box((0.36 * s, -0.54, 3.5), (0.24, 0.06, 1.0), coat_d, "Torso", bevel=0.03, rot=(0, 0.33 * s, 0))
        for z in (2.45, 2.8):
            b.cyl((0.28 * s, -0.55, z), 0.08, 0.06, brass, "Torso", rot=(1.5708, 0, 0), seg=14)
        b.box((0.95 * s, 0, 4.0), (0.5, 0.9, 0.1), brass, "Torso", bevel=0.03)                 # epaulettes
    b.box((0.62, -0.55, 3.25), (0.42, 0.05, 0.2), brass, "Torso", bevel=0.02)                  # badge
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.15), (1.0, 1.0, 1.72), coat, bone, bevel=0.08)
        for z in (2.42, 2.62):
            b.box((x, 0, z), (1.03, 1.03, 0.07), brass, bone, bevel=0.02)
        b.box((x, 0, 2.08), (0.95, 0.95, 0.36), skin_or_glove, bone, bevel=0.09)


def peaked_cap(b, cap, dark, brass, z=5.22, big=1.0):
    b.cyl((0, 0.02, z), 0.72 * big, 0.3, dark, "Head", seg=36)
    b.cyl((0, 0.04, z + 0.28), 0.92 * big, 0.3, cap, "Head", seg=36)
    b.sphere((0, 0.04, z + 0.4), 0.9 * big, cap, "Head", scale=(1, 1, 0.22), seg=32)
    b.box((0, -0.8 * big, z - 0.12), (1.25 * big, 0.62, 0.07), dark, "Head", bevel=0.03, rot=(0.28, 0, 0))
    b.box((0, -0.74 * big, z + 0.02), (1.1 * big, 0.05, 0.06), brass, "Head", bevel=0.02)
    b.cyl((0, -0.88 * big, z + 0.3), 0.18, 0.08, brass, "Head", rot=(1.5708, 0, 0), seg=18)


def driver():
    """The Driver: a tall grey figure in a midnight-blue uniform with brass buttons, white gloves and a big peaked cap."""
    rig, b, skin, face = start("Driver", "#8f97a0")
    coat, cd = L.mat("cloth_coat", "#1b2340", 0.75), L.mat("cloth_coatdark", "#0d1122", 0.75)
    brass, glove = L.mat("metal_brass", "#d8a23c", 0.3, 1.0), L.mat("cloth_glove", "#dcdce0", 0.7)
    white, tie = L.mat("cloth_shirt", "#c4c8d0", 0.8), L.mat("cloth_tie", "#6a1420", 0.7)
    shoe, hair = L.mat("leather_shoe", "#08080a", 0.25), L.mat("hair_grey", "#5a6068", 0.5)
    uniform(b, coat, cd, brass, glove, white, tie)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        b.box((0.5 * side, 0, 1.17), (1.0, 1.0, 1.68), coat, bone, bevel=0.06)
        b.box((1.0 * side, 0, 1.17), (0.05, 0.16, 1.66), brass, bone, bevel=0.01)
        b.box((0.5 * side, -0.08, 0.17), (1.04, 1.24, 0.34), shoe, bone, bevel=0.09)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    for s in (1, -1):
        b.sphere((0.66 * s, 0.05, 4.85), 0.17, hair, "Head", scale=(0.5, 1.1, 1.6), seg=10)
    b.sphere((0, 0.5, 4.8), 0.3, hair, "Head", scale=(1.6, 0.6, 1.1), seg=12)
    peaked_cap(b, coat, cd, brass)
    finish(b, rig, "driver")


def walter():
    """Little Walter, the first missing kid: old-fashioned shirt, braces, short trousers and the Driver's cap, far too big."""
    rig, b, skin, face = start("Walter", "#f4d0ae")
    shirt, brace = L.mat("cloth_shirt", "#ece4d0", 0.8), L.mat("leather_brace", "#6a3c1c", 0.5)
    shorts, dk = L.mat("cloth_shorts", "#4a4e5c", 0.85), L.mat("cloth_shortsdark", "#343844", 0.85)
    sock, shoe, sole = L.mat("knit_sock", "#8a3030", 0.9), L.mat("leather_shoe", "#3a2214", 0.4), L.mat("leather_sole", "#1e120a", 0.6)
    hair, brass = L.mat("hair_sandy", "#b07a3c", 0.45), L.mat("metal_brass", "#d8a23c", 0.3, 1.0)
    cap, cd, tie = L.mat("cloth_coat", "#1b2340", 0.75), L.mat("cloth_coatdark", "#0d1122", 0.75), L.mat("cloth_tie", "#a02a2a", 0.6)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), shirt, "Torso", bevel=0.08)
    b.box((0, 0, 2.15), (2.04, 1.04, 0.32), shorts, "Torso", bevel=0.04)
    for s in (1, -1):
        b.box((0.55 * s, -0.52, 3.1), (0.18, 0.05, 1.8), brace, "Torso", bevel=0.02)
        b.box((0.55 * s, 0.52, 3.1), (0.18, 0.05, 1.8), brace, "Torso", bevel=0.02)
        b.box((0.55 * s, -0.56, 2.4), (0.24, 0.05, 0.16), brass, "Torso", bevel=0.02)
        b.box((0.18 * s, -0.55, 3.85), (0.3, 0.1, 0.24), tie, "Torso", bevel=0.05, rot=(0, 0.3 * s, 0))   # bow tie
    sleeves(b, shirt, shirt, skin, short=True)
    legs(b, None, shoe, sole, sock=sock, shorts=shorts, skin=skin)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.08, 5.0), 0.71, hair, "Head", scale=(1.0, 1.0, 0.55), seg=26, cut_below=0.0)
    for s in (1, -1):
        b.sphere((0.66 * s, 0.0, 4.85), 0.18, hair, "Head", scale=(0.5, 1.0, 1.4), seg=10)
    fringe(b, hair, 0.8, 5.02)
    peaked_cap(b, cap, cd, brass, z=5.2, big=1.14)
    finish(b, rig, "walter")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["theo", "leo", "nora", "sam", "ruby", "driver", "walter"]:
        globals()[w]()
    print("bus characters exported")
