"""Characters for "In This Town, Presents Open YOU": Sam (hero), Milo, the Gift Maker, the little boy inside his coat,
the mailman, the teacher and two plain townspeople (recoloured in Three.js for crowds, toys and the family).

Run: .venv/bin/python blender/build_presents.py [sam milo giftmaker giftboy mailman teacher townie townie2]  -> assets/<name>.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X. Sam's red scarf is added in Three.js (he gives it away).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
FRONT = (1.5708, 0, 0)


def start(name, skin="#f0c8a0"):
    L.reset()
    rig = L.make_rig(name + "Rig")
    b = L.Builder(L.BONES)
    return rig, b, L.mat("skin", skin, 0.55), L.mat("face", "#ffffff", 0.6)


def finish(b, rig, name):
    b.to_object(name.capitalize(), rig)
    L.export_glb(os.path.join(OUT, name + ".glb"))


def winter(b, coat, dark, zipm, pants, boot, fur, glove, skin):
    """Puffer jacket with stitched ribs, zip, pockets, mittens, trousers and fur-topped boots."""
    b.box((0, 0, 3.0), (1.96, 0.96, 1.96), dark, "Torso", bevel=0.08)
    for k in range(4):
        b.box((0, 0, 2.27 + k * 0.49), (2.08, 1.1, 0.46), coat, "Torso", bevel=0.17, seg=4)
    b.box((0, -0.56, 3.0), (0.1, 0.05, 1.9), zipm, "Torso", bevel=0.02)
    for s in (1, -1):
        b.box((0.62 * s, -0.55, 2.5), (0.5, 0.07, 0.12), dark, "Torso", bevel=0.03, rot=(0, 0.25 * s, 0))
    b.box((0, 0.02, 4.0), (1.15, 1.0, 0.24), dark, "Torso", bevel=0.1)                              # collar
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.15), (0.9, 0.9, 1.7), dark, bone, bevel=0.08)
        for k in range(3):
            b.box((x, 0, 2.62 + k * 0.5), (1.03, 1.03, 0.47), coat, bone, bevel=0.17, seg=4)
        b.box((x, 0, 2.05), (0.86, 0.9, 0.52), glove, bone, bevel=0.2, seg=4)
        b.box((x - 0.42 * side, -0.2, 2.16), (0.28, 0.34, 0.36), glove, bone, bevel=0.12)            # thumb
        b.box((x, 0, 2.33), (0.98, 0.98, 0.14), fur, bone, bevel=0.06)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.35), (0.96, 0.96, 1.36), pants, bone, bevel=0.06)
        b.box((x, 0, 0.42), (1.04, 1.04, 0.6), boot, bone, bevel=0.1)
        b.box((x, 0, 0.74), (1.12, 1.12, 0.2), fur, bone, bevel=0.09)
        b.box((x, -0.12, 0.13), (1.06, 1.26, 0.26), boot, bone, bevel=0.08)


def tufts(b, hair, rnd, n, z, r0=0.2, r1=0.6, size=0.22):
    for _ in range(n):
        a, r = math.radians(rnd.uniform(0, 360)), rnd.uniform(r0, r1)
        b.sphere((math.cos(a) * r, math.sin(a) * r + 0.06, z + rnd.uniform(-0.05, 0.08)), size, hair, "Head",
                 scale=(0.8, 0.8, 0.9), seg=10, rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0))


def fringe(b, hair, z=5.12, xs=(-0.42, -0.14, 0.14, 0.42), r=0.17):
    for x in xs:
        b.sphere((x, -0.6, z), r, hair, "Head", scale=(1.0, 0.5, 0.9), seg=10, rot=(0, 0.5 * x, 0))


def beanie(b, wool, band, pom):
    b.sphere((0, 0.04, 5.16), 0.75, wool, "Head", scale=(1.0, 1.0, 0.82), seg=28, cut_below=0.0)
    b.cyl((0, 0.04, 5.2), 0.77, 0.3, band, "Head", seg=32)
    for k in range(16):
        a = k / 16 * math.tau
        b.box((math.cos(a) * 0.77, math.sin(a) * 0.77 + 0.04, 5.2), (0.07, 0.07, 0.28), wool, "Head", bevel=0.02, rot=(0, 0, a))
    b.sphere((0, 0.04, 5.86), 0.24, pom, "Head", seg=14)


def sam():
    """The hero: messy chestnut hair, a bright blue puffer jacket, jeans, brown boots."""
    rig, b, skin, face = start("sam")
    winter(b, L.mat("knit_robeblue", "#2f6fe0", 0.7), L.mat("knit_robebluedark", "#1c3f8c", 0.8), L.mat("metal_zip", "#d8dce8", 0.3, 1.0),
           L.mat("denim_jeans", "#3a4e7a", 0.85), L.mat("leather_boot", "#7a4a26", 0.5), L.mat("cloth_fur", "#f2ece0", 0.9),
           L.mat("knit_glove", "#f0b030", 0.85), skin)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    hair, rnd = L.mat("hair_chestnut", "#7a4420", 0.45), random.Random(3)
    b.sphere((0, 0.06, 5.12), 0.7, hair, "Head", scale=(1.0, 1.0, 0.62), seg=28, cut_below=0.0)
    tufts(b, hair, rnd, 18, 5.42)
    fringe(b, hair)
    for s in (1, -1):
        b.sphere((0.66 * s, 0.0, 4.92), 0.16, hair, "Head", scale=(0.5, 0.9, 1.3), seg=10)
    finish(b, rig, "sam")


def milo():
    """Milo, the best friend: dark skin, black curls under a yellow bobble hat, a green jacket."""
    rig, b, skin, face = start("milo", "#9a6240")
    winter(b, L.mat("knit_robegreen", "#2fae5a", 0.7), L.mat("knit_robegreendark", "#1a6a36", 0.8), L.mat("metal_zip", "#d8dce8", 0.3, 1.0),
           L.mat("denim_dark", "#3a3440", 0.85), L.mat("leather_boot", "#2c2430", 0.5), L.mat("cloth_fur", "#f2ece0", 0.9),
           L.mat("knit_glove", "#e8483a", 0.85), skin)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    hair = L.mat("hair_black", "#17120f", 0.5)
    for k in range(18):
        a = k / 18 * math.tau
        if math.sin(a) < -0.55:
            continue
        b.sphere((math.cos(a) * 0.68, math.sin(a) * 0.68 + 0.04, 4.98 - (k % 2) * 0.1), 0.17, hair, "Head", seg=10)
    fringe(b, hair, 5.04, r=0.13)
    beanie(b, L.mat("knit_beanie", "#ffc21a", 0.85), L.mat("knit_beanieband", "#ff7a1a", 0.85), L.mat("cloth_pom", "#ffffff", 0.9))
    finish(b, rig, "milo")


def giftmaker():
    """The Gift Maker (scaled up in Three.js): a tall patchwork coat stitched from wrapping paper, a cracked-looking
    porcelain mask, a top hat wrapped like a present. His arms are ribbons (Three.js); only wide cuffs here."""
    rig, b, skin, face = start("giftmaker", "#f4f0ea")
    coat, dark = L.mat("cloth_coat", "#3c1650", 0.8), L.mat("cloth_coatdark", "#200a2e", 0.8)
    gold, black = L.mat("metal_gold", "#e0b040", 0.3, 1.0), L.mat("leather_black", "#141018", 0.35)
    red = L.mat("cloth_red", "#c8142c", 0.6)
    pats = [L.mat("cloth_patch%d" % i, c, 0.75) for i, c in enumerate(("#c8142c", "#1c7a4a", "#d89a20", "#7a2a9a", "#1f5fae", "#d8d0c0"))]
    rnd = random.Random(4)
    b.box((0, 0, 3.0), (2.1, 1.1, 2.1), coat, "Torso", bevel=0.12)
    b.box((0, -0.57, 3.0), (0.62, 0.06, 2.0), red, "Torso", bevel=0.03)                              # red ribbon down the front
    for k in range(4):
        b.sphere((0, -0.63, 2.3 + k * 0.45), 0.09, gold, "Torso", seg=12)
    for s in (1, -1):
        b.box((0.66 * s, -0.22, 4.12), (0.8, 0.14, 0.9), dark, "Torso", bevel=0.05, rot=(0.25, 0, 0.35 * s))   # high collar
        b.box((1.05 * s, 0, 3.95), (0.9, 1.0, 0.36), gold, "Torso", bevel=0.14)                        # epaulettes
        for k in range(5):
            b.cyl((1.05 * s + (k - 2) * 0.17, -0.45, 3.7), 0.05, 0.3, gold, "Torso", seg=8)
    b.box((0, -0.6, 4.02), (0.95, 0.24, 0.42), red, "Torso", bevel=0.12)                              # neck bow
    for s in (1, -1):
        b.sphere((0.55 * s, -0.66, 4.02), 0.36, red, "Torso", scale=(1.25, 0.45, 0.85), seg=16)
    b.sphere((0, -0.76, 4.02), 0.16, gold, "Torso", seg=12)
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.6 * side
        b.box((x, 0, 3.3), (0.95, 0.95, 1.1), coat, bone, bevel=0.12)
        b.cyl((x, 0, 2.68), 0.78, 0.42, gold, bone, radius2=0.56, seg=24)                              # bell cuff the ribbons come out of
        b.cyl((x, 0, 2.46), 0.7, 0.04, black, bone, seg=24)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):                                              # the long coat, split per leg
        x = 0.56 * side
        b.box((x, 0, 1.2), (1.16, 1.26, 1.9), coat, bone, bevel=0.1)
        b.box((x, 0, 0.3), (1.3, 1.42, 0.24), gold, bone, bevel=0.08)
        b.box((x, -0.1, 0.12), (0.9, 1.3, 0.26), black, bone, bevel=0.08)
        for k in range(4):
            w, h = rnd.uniform(0.35, 0.5), rnd.uniform(0.35, 0.5)
            px, pz = x + rnd.uniform(-0.25, 0.25), 0.72 + k * 0.42
            b.box((px, -0.645, pz), (w, 0.04, h), pats[(k + (side > 0) * 3) % 6], bone, bevel=0.02, rot=(0, rnd.uniform(-0.2, 0.2), 0))
    for k, (px, pz) in enumerate(((0.72, 3.3), (-0.7, 2.7), (0.68, 2.45), (-0.72, 3.45))):
        b.box((px, -0.57, pz), (0.5, 0.05, 0.5), pats[k], "Torso", bevel=0.02, rot=(0, 0.15 * (k % 2 * 2 - 1), 0))
        for j in (-1, 1):
            b.box((px + 0.27 * j, -0.6, pz), (0.04, 0.03, 0.42), pats[5], "Torso", bevel=0.01, rot=(0, 0.15 * (k % 2 * 2 - 1), 0))
    # the head is the sculpted mask (sculpt_giftmaker.py), attached to the Head bone in Three.js
    hat = L.mat("cloth_hat", "#101014", 0.6)
    b.cyl((0, 0, 5.36), 1.12, 0.1, hat, "Head", seg=36)
    b.box((0, 0, 6.05), (1.3, 1.3, 1.36), hat, "Head", bevel=0.05)                                     # a gift-box top hat
    b.box((0, 0, 6.05), (0.3, 1.34, 1.4), red, "Head", bevel=0.02)
    b.box((0, 0, 6.05), (1.34, 0.3, 1.4), red, "Head", bevel=0.02)
    for a in (0.6, 2.54, 3.74, 5.68):
        b.sphere((math.cos(a) * 0.4, math.sin(a) * 0.34, 6.95), 0.34, red, "Head", scale=(1.2, 0.6, 0.75), seg=14, rot=(0, 0, a))
    b.sphere((0, 0, 6.92), 0.18, gold, "Head", seg=12)
    finish(b, rig, "giftmaker")


def giftboy():
    """The little boy inside the coat (scaled down in Three.js): pale messy hair, worn striped pyjamas, bare feet."""
    rig, b, skin, face = start("giftboy", "#f2d4bc")
    a, c = L.mat("knit_pyjama", "#8fa8c8", 0.9), L.mat("knit_stripe", "#e6e2d4", 0.9)
    patch = L.mat("cloth_patch", "#b07a4a", 0.9)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), a, "Torso", bevel=0.08)
    for k in range(4):
        b.box((0, 0, 2.2 + k * 0.5), (2.03, 1.03, 0.2), c, "Torso", bevel=0.03)
    b.box((0.5, -0.53, 2.7), (0.5, 0.04, 0.5), patch, "Torso", bevel=0.02, rot=(0, 0.15, 0))
    for k in range(3):
        b.sphere((0, -0.54, 2.5 + k * 0.5), 0.07, patch, "Torso", seg=10)
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.15), (0.98, 0.98, 1.7), a, bone, bevel=0.08)
        for k in range(3):
            b.box((x, 0, 2.55 + k * 0.5), (1.01, 1.01, 0.18), c, bone, bevel=0.03)
        b.box((x, 0, 2.1), (0.88, 0.88, 0.42), skin, bone, bevel=0.12)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.2), (0.98, 0.98, 1.6), a, bone, bevel=0.06)
        for k in range(3):
            b.box((x, 0, 0.7 + k * 0.5), (1.01, 1.01, 0.18), c, bone, bevel=0.03)
        b.box((x, -0.08, 0.2), (0.86, 1.06, 0.4), skin, bone, bevel=0.12)
    b.box((-0.5, -0.52, 1.0), (0.44, 0.04, 0.4), patch, "RightLeg", bevel=0.02)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    hair, rnd = L.mat("hair_pale", "#e8d8a8", 0.5), random.Random(9)
    b.sphere((0, 0.06, 5.1), 0.71, hair, "Head", scale=(1.0, 1.0, 0.64), seg=28, cut_below=0.0)
    tufts(b, hair, rnd, 22, 5.42, size=0.24)
    fringe(b, hair, 5.08, r=0.19)
    for s in (1, -1):
        b.sphere((0.66 * s, 0.02, 4.9), 0.19, hair, "Head", scale=(0.5, 0.9, 1.3), seg=10)
    finish(b, rig, "giftboy")


def mailman():
    """The mailman: navy uniform with brass buttons, peaked cap, a leather satchel full of letters."""
    rig, b, skin, face = start("mailman", "#e0b090")
    navy, dk = L.mat("knit_robenavy", "#234a94", 0.8), L.mat("knit_robenavydark", "#152c5c", 0.8)
    brass, bag = L.mat("metal_brass", "#e0b040", 0.3, 1.0), L.mat("leather_bag", "#8a5228", 0.5)
    shoe, env, red = L.mat("leather_shoe", "#17120f", 0.3), L.mat("cloth_envelope", "#f4ecd8", 0.8), L.mat("cloth_red", "#c8202c", 0.7)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), navy, "Torso", bevel=0.08)
    b.box((0, 0, 2.2), (2.05, 1.05, 0.24), shoe, "Torso", bevel=0.03)
    for k in range(3):
        for s in (1, -1):
            b.sphere((0.22 * s, -0.53, 2.6 + k * 0.42), 0.07, brass, "Torso", seg=10)
    b.box((0.05, -0.53, 3.1), (0.24, 0.05, 2.3), bag, "Torso", bevel=0.02, rot=(0, 0.75, 0))            # strap
    b.box((1.0, -0.42, 2.0), (0.9, 0.5, 0.9), bag, "Torso", bevel=0.08)
    for k in range(3):
        b.box((0.8 + k * 0.2, -0.42, 2.52), (0.3, 0.1, 0.3), env, "Torso", bevel=0.01, rot=(0.2, 0.2 * (k - 1), 0))
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.15), (1.0, 1.0, 1.72), navy, bone, bevel=0.08)
        b.box((x, 0, 2.4), (1.05, 1.05, 0.16), brass, bone, bevel=0.03)
        b.box((x, 0, 2.08), (0.9, 0.9, 0.4), skin, bone, bevel=0.1)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.2), (0.98, 0.98, 1.6), dk, bone, bevel=0.06)
        b.box((x + 0.48 * side, 0, 1.2), (0.05, 0.2, 1.6), red, bone, bevel=0.01)
        b.box((x, -0.08, 0.2), (0.98, 1.14, 0.4), shoe, bone, bevel=0.1)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    hair = L.mat("hair_brown", "#3a2414", 0.5)
    for s in (1, -1):
        b.sphere((0.64 * s, 0.1, 4.9), 0.17, hair, "Head", scale=(0.5, 1.2, 1.2), seg=10)
    b.cyl((0, 0.02, 5.2), 0.71, 0.3, dk, "Head", seg=32)
    b.cyl((0, 0.02, 5.48), 0.72, 0.36, navy, "Head", radius2=0.92, seg=32)
    b.cyl((0, 0.02, 5.68), 0.92, 0.08, navy, "Head", seg=32)
    b.box((0, -0.78, 5.1), (1.0, 0.5, 0.07), shoe, "Head", bevel=0.03, rot=(0.25, 0, 0))
    b.cyl((0, -0.76, 5.42), 0.17, 0.06, brass, "Head", rot=FRONT, seg=16)
    finish(b, rig, "mailman")


def teacher():
    """The teacher: a red Christmas cardigan with white snowflakes, tartan skirt, round glasses, a grey bun with a pencil."""
    rig, b, skin, face = start("teacher", "#f2cdb4")
    red, dk, white = L.mat("knit_robecard", "#c02838", 0.85), L.mat("knit_robecarddark", "#7a1624", 0.85), L.mat("cloth_white", "#f4f0e8", 0.8)
    skirt, shoe = L.mat("knit_skirt", "#2a5a40", 0.85), L.mat("leather_shoe", "#3a1c14", 0.35)
    gold = L.mat("metal_gold", "#e0b040", 0.3, 1.0)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), red, "Torso", bevel=0.08)
    b.box((0, -0.51, 3.55), (0.6, 0.05, 0.85), white, "Torso", bevel=0.03)
    for k in range(3):
        b.sphere((0, -0.54, 2.3 + k * 0.35), 0.07, gold, "Torso", seg=10)
    for x, z in ((0.65, 2.7), (-0.65, 2.7), (0.68, 3.5), (-0.68, 3.5)):                                # snowflakes
        for r in (0, 1.047, 2.094):
            b.box((x, -0.525, z), (0.42, 0.03, 0.06), white, "Torso", bevel=0.01, rot=(0, r, 0))
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.15), (1.0, 1.0, 1.72), red, bone, bevel=0.08)
        b.box((x, 0, 2.38), (1.04, 1.04, 0.2), white, bone, bevel=0.04)
        b.box((x, 0, 2.08), (0.88, 0.88, 0.38), skin, bone, bevel=0.1)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.45), (1.08, 1.12, 1.2), skirt, bone, bevel=0.06)
        for z in (1.1, 1.6):
            b.box((x, 0, z), (1.1, 1.14, 0.09), red, bone, bevel=0.02)
        b.box((x, 0, 0.6), (0.8, 0.8, 0.7), dk, bone, bevel=0.06)
        b.box((x, -0.08, 0.18), (0.9, 1.1, 0.36), shoe, bone, bevel=0.1)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    hair = L.mat("hair_silver", "#a89c98", 0.5)
    b.sphere((0, 0.08, 5.08), 0.72, hair, "Head", scale=(1.0, 1.0, 0.66), seg=28, cut_below=0.0)
    b.sphere((0, 0.25, 5.74), 0.38, hair, "Head", seg=18)
    b.cyl((0.1, 0.25, 5.8), 0.05, 1.3, L.mat("wood_pencil", "#f0b020", 0.6), "Head", rot=(0, 1.2, 0), seg=8)
    fringe(b, hair, 5.14, (-0.44, -0.2, 0.2, 0.44), 0.2)
    for s in (1, -1):
        b.sphere((0.66 * s, 0.05, 4.95), 0.18, hair, "Head", scale=(0.5, 1.0, 1.3), seg=10)
        for k in range(14):                                                                              # glasses rims
            a = k / 14 * math.tau
            b.sphere((0.27 * s + math.cos(a) * 0.23, -0.66 + abs(0.27 * s + math.cos(a) * 0.23) * 0.16, 4.69 + math.sin(a) * 0.23), 0.032, gold, "Head", seg=6)
    b.box((0, -0.69, 4.7), (0.1, 0.04, 0.04), gold, "Head", bevel=0.01)
    finish(b, rig, "teacher")


def _townie(name, long_hair):
    rig, b, skin, face = start(name, "#e0b090")
    winter(b, L.mat("knit_robe", "#8a4a9a", 0.75), L.mat("knit_robedark", "#4a2454", 0.8), L.mat("metal_zip", "#d8dce8", 0.3, 1.0),
           L.mat("denim_plain", "#3a3a4e", 0.85), L.mat("leather_boot", "#4a3020", 0.5), L.mat("cloth_fur", "#f2ece0", 0.9),
           L.mat("knit_glove", "#d8d0c0", 0.85), skin)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    hair = L.mat("hair_brown", "#4a2c18", 0.45)
    b.sphere((0, 0.08, 5.08), 0.71, hair, "Head", scale=(1.0, 1.0, 0.64), seg=26, cut_below=0.0)
    fringe(b, hair, 5.1)
    if long_hair:
        b.box((0, 0.5, 4.4), (1.3, 0.36, 1.6), hair, "Head", bevel=0.16, seg=4)
        for s in (1, -1):
            b.box((0.66 * s, 0.12, 4.5), (0.22, 0.6, 1.4), hair, "Head", bevel=0.1, seg=4)
    else:
        for s in (1, -1):
            b.sphere((0.65 * s, 0.08, 4.95), 0.16, hair, "Head", scale=(0.5, 1.1, 1.2), seg=10)
        b.box((0, 0.5, 4.85), (1.2, 0.3, 0.7), hair, "Head", bevel=0.12, seg=4)
    finish(b, rig, name)


def townie():
    _townie("townie", False)


def townie2():
    _townie("townie2", True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["sam", "milo", "giftmaker", "giftboy", "mailman", "teacher", "townie", "townie2"]:
        globals()[w]()
    print("presents characters exported")
