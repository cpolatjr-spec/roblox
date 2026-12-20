"""Build the two original R6 characters for the bakery short.

Run: .venv/bin/python blender/build_characters.py   -> assets/baker.glb, assets/kid.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
SKIN = "#f0c8a0"


def body_base(b, skin, face_m):
    """Head + face decal shared by every character."""
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face_m)


def baker():
    L.reset()
    rig = L.make_rig("BakerRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", SKIN, 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    navy = L.mat("knit_navy", "#1f2b4d", 0.85)
    navy_dk = L.mat("knit_navydark", "#151c33", 0.85)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    white = L.mat("cloth_white", "#f3f0ea", 0.8)
    red = L.mat("cloth_red", "#c92b2f", 0.6)
    denim = L.mat("denim_grey", "#6d7583", 0.9)
    shoe = L.mat("leather_black", "#1c1c1f", 0.45)
    hair = L.mat("hair_brown", "#5e341b", 0.45)
    bread = L.mat("bread_crust", "#c47a32", 0.6)
    bread_l = L.mat("bread_light", "#ecc27a", 0.7)

    # Torso: double-breasted jacket
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), navy, "Torso", bevel=0.08)
    b.box((0, -0.03, 2.22), (2.04, 1.04, 0.26), navy_dk, "Torso", bevel=0.04)            # belt
    b.box((0, -0.53, 2.22), (0.42, 0.06, 0.3), gold, "Torso", bevel=0.03)                # buckle
    b.box((0, -0.565, 2.22), (0.24, 0.04, 0.14), navy_dk, "Torso", bevel=0.01)
    for x in (-0.56, 0.56):
        b.box((x, -0.51, 3.05), (0.06, 0.03, 1.55), gold, "Torso", bevel=0.01)           # piping
        for z in (3.45, 3.0, 2.58):
            b.cyl((x * 0.68, -0.53, z), 0.075, 0.05, gold, "Torso", rot=(1.5708, 0, 0), seg=16)
    b.box((0, -0.505, 3.78), (0.5, 0.03, 0.42), white, "Torso", bevel=0.02)              # shirt collar
    b.box((0, -0.47, 3.97), (2.0, 0.14, 0.1), white, "Torso", bevel=0.03)                # braid
    for s in (-1, 1):                                                                     # bow tie
        b.box((0.17 * s, -0.57, 3.72), (0.3, 0.07, 0.24), red, "Torso", bevel=0.03, rot=(0, 0.35 * s, 0))
    b.box((0, -0.6, 3.72), (0.12, 0.07, 0.13), red, "Torso", bevel=0.02)
    b.cyl((0, -0.64, 3.72), 0.05, 0.03, gold, "Torso", rot=(1.5708, 0, 0), seg=12)

    # Arms: sleeve, gold cuff, hand
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.12), (1.0, 1.0, 1.76), navy, bone, bevel=0.08)
        b.box((x, 0, 2.36), (1.05, 1.05, 0.2), navy_dk, bone, bevel=0.04)
        b.box((x, 0, 2.47), (1.06, 1.06, 0.05), gold, bone, bevel=0.01)
        b.box((x, 0, 2.12), (0.94, 0.94, 0.34), skin, bone, bevel=0.08)
        b.box((x, -0.47, 3.97), (1.0, 0.12, 0.1), white, bone, bevel=0.03)              # shoulder braid

    # Legs
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.17), (1.0, 1.0, 1.68), denim, bone, bevel=0.06)
        b.box((x, -0.03, 0.17), (1.02, 1.08, 0.34), shoe, bone, bevel=0.08)

    # Head, moustache is painted on the face decal; hair + chef hat are meshes
    body_base(b, skin, face)
    import math
    for k in range(8):                        # ring of hair tufts around the sides and back
        a = math.radians(5 + k * 24.3)        # 0 = character's left side, 90 = back
        x, y = math.cos(a) * 0.6, math.sin(a) * 0.6
        b.sphere((x, y, 5.02 - 0.04 * (k % 2)), 0.2, hair, "Head", scale=(0.6, 0.6, 1.05), seg=14,
                 rot=(0.25 * math.sin(a), -0.25 * math.cos(a), 0))
    for s in (-1, 1):                         # sideburns
        b.sphere((0.6 * s, -0.22, 4.78), 0.16, hair, "Head", scale=(0.6, 0.9, 1.6), seg=12)
    b.cyl((0, 0, 5.37), 0.69, 0.42, white, "Head", seg=32)
    for c, r in (((0, 0, 5.98), 0.72), ((0.45, -0.05, 5.86), 0.55), ((-0.45, 0.05, 5.86), 0.55),
                 ((0, -0.38, 5.84), 0.52), ((0, 0.38, 5.86), 0.52), ((0.15, 0, 6.38), 0.5)):
        b.sphere(c, r, white, "Head", seg=24)

    # The loaf he presents, held in the left hand (swings forward with the arm)
    b.sphere((1.5, -0.05, 1.62), 0.48, bread, "LeftArm", scale=(1.75, 0.95, 0.78), seg=28)
    for dx in (-0.45, 0.0, 0.45):
        b.sphere((1.5 + dx, -0.5, 1.64), 0.16, bread_l, "LeftArm", scale=(0.55, 0.35, 1.35), seg=12,
                 rot=(0, 0.5, 0))

    b.to_object("Baker", rig)
    L.export_glb(os.path.join(OUT, "baker.glb"))


def kid():
    L.reset()
    rig = L.make_rig("KidRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", SKIN, 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    green = L.mat("knit_green", "#3c9e47", 0.85)
    green_dk = L.mat("knit_greendark", "#2c7a37", 0.85)
    pants = L.mat("denim_black", "#24252b", 0.9)
    white = L.mat("cloth_white", "#f1efe9", 0.8)
    red = L.mat("cloth_red", "#d0373a", 0.6)
    beanie = L.mat("knit_mustard", "#e0a12a", 0.9)
    beanie_dk = L.mat("knit_mustarddark", "#c4831c", 0.9)
    hair = L.mat("hair_dark", "#3a2316", 0.45)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), green, "Torso", bevel=0.08)
    b.box((0, 0, 2.08), (2.03, 1.03, 0.16), green_dk, "Torso", bevel=0.04)               # hem
    b.box((0.5, -0.51, 3.35), (0.46, 0.04, 0.48), green_dk, "Torso", bevel=0.03)         # pocket
    b.box((0, -0.5, 3.93), (0.62, 0.04, 0.12), green_dk, "Torso", bevel=0.02)            # collar
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.0), (0.96, 0.96, 2.0), skin, bone, bevel=0.08)
        b.box((x, 0, 3.62), (1.03, 1.03, 0.78), green, bone, bevel=0.08)
        b.box((x, 0, 3.27), (1.05, 1.05, 0.1), green_dk, bone, bevel=0.03)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.17), (1.0, 1.0, 1.68), pants, bone, bevel=0.06)
        b.box((x, -0.04, 0.16), (1.03, 1.1, 0.32), white, bone, bevel=0.08)
        b.box((x, -0.6, 0.17), (0.6, 0.03, 0.09), red, bone, bevel=0.02)

    body_base(b, skin, face)
    for k, x in enumerate((-0.38, -0.1, 0.18, 0.42)):                                    # bangs
        b.sphere((x, -0.56, 5.02 - 0.03 * k), 0.2, hair, "Head", scale=(1.0, 0.55, 0.8), seg=12, rot=(0, 0.3, 0))
    b.cyl((0, 0, 5.12), 0.8, 0.36, beanie_dk, "Head", seg=36)                             # folded brim
    b.sphere((0, 0, 5.22), 0.78, beanie, "Head", scale=(1, 0.95, 0.85), seg=32, cut_below=0.0)
    b.sphere((0, 0, 5.98), 0.24, beanie, "Head", seg=18)                                  # pompom

    b.to_object("Kid", rig)
    L.export_glb(os.path.join(OUT, "kid.glb"))


def emperor():
    """The evil Emperor: black-and-gold armour, purple cape, spiked crown, orb of power."""
    import math
    L.reset()
    rig = L.make_rig("EmperorRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#b9b0c4", 0.5)
    face = L.mat("face", "#ffffff", 0.6)
    armor = L.mat("metal_black", "#1b1922", 0.35, 0.85)
    armor2 = L.mat("metal_blackmatte", "#25222e", 0.6, 0.6)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    cape = L.mat("cloth_purple", "#4a1f6e", 0.8)
    cape_in = L.mat("cloth_crimson", "#7a1424", 0.7)
    gem = L.mat("glow_purple", "#b04dff", 0.3, emit=6.0)

    # Torso armour + trims + glowing chest gem
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), armor, "Torso", bevel=0.1)
    b.box((0, -0.04, 2.15), (2.06, 1.08, 0.3), armor2, "Torso", bevel=0.05)
    for z in (2.32, 3.93):
        b.box((0, -0.53, z), (2.02, 0.05, 0.08), gold, "Torso", bevel=0.02)
    b.box((0, -0.53, 3.1), (0.7, 0.08, 0.7), gold, "Torso", bevel=0.06, rot=(0, math.radians(45), 0))
    b.box((0, -0.59, 3.1), (0.38, 0.08, 0.38), gem, "Torso", bevel=0.04, rot=(0, math.radians(45), 0))
    for x in (-0.62, 0.62):
        b.box((x, -0.53, 3.1), (0.07, 0.05, 1.5), gold, "Torso", bevel=0.02)
    b.box((0, 0.3, 4.15), (2.1, 0.5, 0.5), armor2, "Torso", bevel=0.1)                  # high collar
    for s, c in ((1, gold), (-1, gold)):
        b.box((0.95 * s, 0.32, 4.35), (0.25, 0.45, 0.55), armor, "Torso", bevel=0.08, rot=(0, 0.35 * s, 0))
    # Cape (outer purple, inner crimson), hangs from the shoulders
    b.box((0, 0.62, 2.1), (2.5, 0.1, 4.0), cape, "Torso", bevel=0.04, rot=(-0.1, 0, 0))
    b.box((0, 0.56, 2.15), (2.4, 0.04, 3.9), cape_in, "Torso", bevel=0.02, rot=(-0.1, 0, 0))

    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.0), (1.0, 1.0, 2.0), armor, bone, bevel=0.1)
        b.box((x, 0, 2.3), (1.07, 1.07, 0.32), gold, bone, bevel=0.05)
        b.box((x, 0, 2.1), (0.98, 0.98, 0.25), armor2, bone, bevel=0.06)
        b.sphere((x + 0.12 * side, 0, 3.95), 0.72, armor, bone, scale=(1.0, 0.95, 0.75), seg=24, cut_below=0.0)  # pauldron
        b.cyl((x + 0.12 * side, 0, 3.97), 0.74, 0.08, gold, bone, seg=24)
        for k in range(3):                                                                  # spikes
            b.cyl((x + (0.15 + 0.22 * k) * side, 0, 4.4 - 0.08 * k), 0.12, 0.6, gold, bone, radius2=0.0, seg=8,
                  rot=(0, -0.5 * side, 0))
    b.sphere((-1.5, -0.05, 1.55), 0.42, gem, "RightArm", seg=24)                           # orb of power
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.15), (1.0, 1.0, 1.7), armor2, bone, bevel=0.08)
        b.box((x, -0.52, 1.25), (0.62, 0.1, 0.5), gold, bone, bevel=0.05)                  # knee plate
        b.box((x, -0.04, 0.2), (1.05, 1.12, 0.4), armor, bone, bevel=0.08)

    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.cyl((0, 0, 5.3), 0.72, 0.36, gold, "Head", seg=36)                                    # crown band
    for k in range(8):
        a = k * math.pi / 4
        hgt = 0.95 if k % 2 == 0 else 0.6
        x, y = math.cos(a) * 0.62, math.sin(a) * 0.62
        b.cyl((x, y, 5.45 + hgt / 2), 0.16, hgt, gold, "Head", radius2=0.0, seg=8,
              rot=(0.18 * math.sin(a), -0.18 * math.cos(a), 0))
    for a in (-math.pi / 2, -math.pi / 2 + 0.75, -math.pi / 2 - 0.75):
        b.sphere((math.cos(a) * 0.73, math.sin(a) * 0.73, 5.3), 0.12, gem, "Head", seg=12)
    b.to_object("Emperor", rig)
    L.export_glb(os.path.join(OUT, "emperor.glb"))


def hero():
    """The hero: red hoodie, teal scarf, spiky black hair, a glowing right hand."""
    import math
    L.reset()
    rig = L.make_rig("HeroRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", SKIN, 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    red = L.mat("knit_red", "#b8262c", 0.85)
    red_dk = L.mat("knit_reddark", "#8e1b22", 0.85)
    scarf = L.mat("cloth_teal", "#1f8f8a", 0.8)
    jeans = L.mat("denim_blue", "#3a4f7a", 0.9)
    white = L.mat("cloth_white", "#f1efe9", 0.8)
    hair = L.mat("hair_black", "#1b1a20", 0.4)
    glow = L.mat("glow_cyan", "#5ff3ff", 0.3, emit=6.0)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), red, "Torso", bevel=0.08)
    b.box((0, 0, 2.08), (2.04, 1.04, 0.18), red_dk, "Torso", bevel=0.04)
    b.box((0, -0.51, 2.62), (1.1, 0.05, 0.6), red_dk, "Torso", bevel=0.04)                # pocket
    for x in (-0.22, 0.22):
        b.box((x, -0.53, 3.45), (0.06, 0.04, 0.7), white, "Torso", bevel=0.01)            # drawstrings
    b.sphere((0, 0.42, 4.05), 0.75, red_dk, "Torso", scale=(1.25, 0.75, 0.55), seg=24)    # bunched hood
    b.cyl((0, 0, 4.05), 0.78, 0.32, scarf, "Torso", seg=32)                                 # scarf wrap
    b.box((0.45, -0.55, 3.45), (0.38, 0.12, 1.1), scarf, "Torso", bevel=0.05, rot=(0, -0.15, 0))
    b.box((0.75, -0.5, 3.6), (0.34, 0.1, 0.8), scarf, "Torso", bevel=0.05, rot=(0, 0.3, 0))
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.1), (1.0, 1.0, 1.8), red, bone, bevel=0.08)
        b.box((x, 0, 2.26), (1.03, 1.03, 0.16), red_dk, bone, bevel=0.04)
        b.box((x, 0, 2.08), (0.94, 0.94, 0.3), glow if side < 0 else skin, bone, bevel=0.08)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.17), (1.0, 1.0, 1.68), jeans, bone, bevel=0.06)
        b.box((x, -0.04, 0.16), (1.03, 1.1, 0.32), white, bone, bevel=0.08)
        b.box((x, -0.6, 0.17), (0.6, 0.03, 0.09), red, bone, bevel=0.02)

    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = __import__("random").Random(3)
    for k in range(16):                                                                      # spiky hair
        a = -math.pi / 2 + (k - 7.5) * 0.36
        r = 0.45 + 0.15 * rnd.random()
        x, y = math.cos(a) * r, math.sin(a) * r + 0.1
        b.cyl((x, y, 5.28 + rnd.uniform(-0.05, 0.08)), 0.24, 0.7, hair, "Head", radius2=0.0, seg=6,
              rot=(0.9 * math.sin(a) * -1 + 0.3, 0.9 * math.cos(a), 0), smooth=False)
    b.sphere((0, 0.05, 5.2), 0.68, hair, "Head", scale=(1.0, 1.0, 0.45), seg=20)
    for x in (-0.35, -0.05, 0.25):                                                           # fringe
        b.cyl((x, -0.58, 5.05), 0.17, 0.55, hair, "Head", radius2=0.0, seg=6, rot=(2.6, 0.25 * x, 0), smooth=False)
    b.to_object("Hero", rig)
    L.export_glb(os.path.join(OUT, "hero.glb"))


def emperor2():
    """The Emperor for the 2-minute film: same armour, but the hero's face (older) and hair, mask is separate."""
    import math, random
    L.reset()
    rig = L.make_rig("EmperorRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", SKIN, 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    armor = L.mat("metal_black", "#1b1922", 0.35, 0.85)
    armor2 = L.mat("metal_blackmatte", "#25222e", 0.6, 0.6)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    cape = L.mat("cloth_purple", "#4a1f6e", 0.8)
    cape_in = L.mat("cloth_crimson", "#7a1424", 0.7)
    gem = L.mat("glow_purple", "#b04dff", 0.3, emit=6.0)
    hair = L.mat("hair_black", "#1b1a20", 0.4)
    grey = L.mat("hair_grey", "#8c8a92", 0.45)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), armor, "Torso", bevel=0.1)
    b.box((0, -0.04, 2.15), (2.06, 1.08, 0.3), armor2, "Torso", bevel=0.05)
    for z in (2.32, 3.93):
        b.box((0, -0.53, z), (2.02, 0.05, 0.08), gold, "Torso", bevel=0.02)
    b.box((0, -0.53, 3.1), (0.7, 0.08, 0.7), gold, "Torso", bevel=0.06, rot=(0, math.radians(45), 0))
    b.box((0, -0.59, 3.1), (0.38, 0.08, 0.38), gem, "Torso", bevel=0.04, rot=(0, math.radians(45), 0))
    for x in (-0.62, 0.62):
        b.box((x, -0.53, 3.1), (0.07, 0.05, 1.5), gold, "Torso", bevel=0.02)
    b.box((0, 0.3, 4.15), (2.1, 0.5, 0.5), armor2, "Torso", bevel=0.1)
    for s_ in (1, -1):
        b.box((0.95 * s_, 0.32, 4.35), (0.25, 0.45, 0.55), armor, "Torso", bevel=0.08, rot=(0, 0.35 * s_, 0))
    b.box((0, 0.62, 2.1), (2.5, 0.1, 4.0), cape, "Torso", bevel=0.04, rot=(-0.1, 0, 0))
    b.box((0, 0.56, 2.15), (2.4, 0.04, 3.9), cape_in, "Torso", bevel=0.02, rot=(-0.1, 0, 0))
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.0), (1.0, 1.0, 2.0), armor, bone, bevel=0.1)
        b.box((x, 0, 2.3), (1.07, 1.07, 0.32), gold, bone, bevel=0.05)
        b.box((x, 0, 2.1), (0.98, 0.98, 0.25), armor2, bone, bevel=0.06)
        b.sphere((x + 0.12 * side, 0, 3.95), 0.72, armor, bone, scale=(1.0, 0.95, 0.75), seg=24, cut_below=0.0)
        b.cyl((x + 0.12 * side, 0, 3.97), 0.74, 0.08, gold, bone, seg=24)
        for k in range(3):
            b.cyl((x + (0.15 + 0.22 * k) * side, 0, 4.4 - 0.08 * k), 0.12, 0.6, gold, bone, radius2=0.0, seg=8,
                  rot=(0, -0.5 * side, 0))
    b.sphere((-1.5, -0.05, 1.55), 0.42, gem, "RightArm", seg=24)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.15), (1.0, 1.0, 1.7), armor2, bone, bevel=0.08)
        b.box((x, -0.52, 1.25), (0.62, 0.1, 0.5), gold, bone, bevel=0.05)
        b.box((x, -0.04, 0.2), (1.05, 1.12, 0.4), armor, bone, bevel=0.08)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(3)                       # the hero's spiky hair, with grey streaks
    for k in range(16):
        a = -math.pi / 2 + (k - 7.5) * 0.36
        r = 0.45 + 0.15 * rnd.random()
        x, y = math.cos(a) * r, math.sin(a) * r + 0.1
        b.cyl((x, y, 5.28 + rnd.uniform(-0.05, 0.08)), 0.24, 0.7, grey if k % 4 == 1 else hair, "Head", radius2=0.0, seg=6,
              rot=(0.9 * math.sin(a) * -1 + 0.3, 0.9 * math.cos(a), 0), smooth=False)
    b.sphere((0, 0.05, 5.2), 0.68, hair, "Head", scale=(1.0, 1.0, 0.45), seg=20)
    b.cyl((0, 0, 5.45), 0.74, 0.32, gold, "Head", seg=36)                  # crown sits on top of the hair
    for k in range(8):
        a = k * math.pi / 4
        hgt = 0.95 if k % 2 == 0 else 0.6
        x, y = math.cos(a) * 0.64, math.sin(a) * 0.64
        b.cyl((x, y, 5.6 + hgt / 2), 0.16, hgt, gold, "Head", radius2=0.0, seg=8, rot=(0.18 * math.sin(a), -0.18 * math.cos(a), 0))
    for a in (-math.pi / 2, -math.pi / 2 + 0.75, -math.pi / 2 - 0.75):
        b.sphere((math.cos(a) * 0.75, math.sin(a) * 0.75, 5.45), 0.12, gem, "Head", seg=12)
    b.to_object("Emperor", rig)
    L.export_glb(os.path.join(OUT, "emperor2.glb"))


def mask():
    """The Emperor's mask, built around the head centre (origin) so it can be attached to the Head bone."""
    L.reset()
    b = L.Builder()
    black = L.mat("metal_maskblack", "#16141c", 0.3, 0.9)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    eyes = L.mat("glow_red", "#ff2a2a", 0.4, emit=8.0)
    b.cyl((0, 0, 0), 0.72, 1.18, black, seg=40, half=True)
    for z in (-0.57, 0.57):
        b.cyl((0, 0, z), 0.75, 0.07, gold, seg=40, half=True)
    b.box((0, -0.74, 0.05), (0.09, 0.08, 0.7), gold, bevel=0.02)
    for s in (-1, 1):
        b.box((0.25 * s, -0.71, 0.12), (0.32, 0.06, 0.08), eyes, bevel=0.02, rot=(0, -0.3 * s, 0))
        b.box((0.25 * s, -0.73, 0.24), (0.36, 0.05, 0.05), gold, bevel=0.01, rot=(0, -0.35 * s, 0))
        b.cyl((0.55 * s, -0.25, 0.75), 0.1, 0.5, gold, radius2=0.0, seg=8, rot=(0, 0.5 * s, 0))
    for k in range(3):
        b.box(((k - 1) * 0.14, -0.73, -0.32), (0.05, 0.05, 0.22), gold, bevel=0.01)
    b.to_object("Mask")
    L.export_glb(os.path.join(OUT, "mask.glb"))


def guard():
    """A Dome Guard: dark armour, a visored helmet, a staff with a purple crystal."""
    L.reset()
    rig = L.make_rig("GuardRig")
    b = L.Builder(L.BONES)
    armor = L.mat("metal_blackmatte", "#2a2536", 0.5, 0.7)
    trim = L.mat("metal_silver", "#9aa0b0", 0.35, 1.0)
    cloth = L.mat("cloth_purple", "#3d1a5c", 0.8)
    glow = L.mat("glow_purple", "#b04dff", 0.3, emit=6.0)
    wood = L.mat("wood_brown", "#3a2416", 0.8)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), armor, "Torso", bevel=0.1)
    b.box((0, -0.52, 3.0), (0.9, 0.06, 1.2), trim, "Torso", bevel=0.05)
    b.box((0, -0.56, 3.05), (0.3, 0.05, 0.3), glow, "Torso", bevel=0.03)
    b.box((0, -0.3, 1.7), (1.2, 0.2, 1.1), cloth, "Torso", bevel=0.04)          # tabard
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.0), (1.0, 1.0, 2.0), armor, bone, bevel=0.1)
        b.box((x + 0.1 * side, 0, 3.95), (1.25, 1.15, 0.45), trim, bone, bevel=0.12)
        b.box((x, 0, 2.2), (1.05, 1.05, 0.25), trim, bone, bevel=0.05)
    b.cyl((-1.5, -0.1, 2.0), 0.09, 7.0, wood, "RightArm", seg=8)                 # staff (held upright)
    b.sphere((-1.5, -0.1, 5.7), 0.32, glow, "RightArm", scale=(0.8, 0.8, 1.4), seg=10, smooth=False)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.15), (1.0, 1.0, 1.7), armor, bone, bevel=0.08)
        b.box((x, -0.05, 0.2), (1.05, 1.12, 0.4), trim, bone, bevel=0.08)
    b.box((0, 0, 4.7), (1.45, 1.35, 1.45), armor, "Head", bevel=0.2, seg=3)    # helmet
    b.box((0, -0.68, 4.75), (1.0, 0.06, 0.14), glow, "Head", bevel=0.03)        # visor slit
    b.box((0, 0.05, 5.55), (0.18, 1.2, 0.35), trim, "Head", bevel=0.06)         # crest
    b.to_object("Guard", rig)
    L.export_glb(os.path.join(OUT, "guard.glb"))


def mom():
    """The hero's mother: plum cardigan over a cream blouse, long brown hair, a long skirt."""
    L.reset()
    rig = L.make_rig("MomRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", SKIN, 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    plum = L.mat("knit_plum", "#7a3b5e", 0.85)
    plum_dk = L.mat("knit_plumdark", "#5c2a46", 0.85)
    cream = L.mat("cloth_cream", "#efe4cf", 0.8)
    skirt = L.mat("cloth_skirt", "#3c4a6b", 0.8)
    shoe = L.mat("leather_brown", "#4a2c1d", 0.6)
    hair = L.mat("hair_brown", "#5a3420", 0.45)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), cream, "Torso", bevel=0.08)
    for side in (1, -1):                                                                # open cardigan fronts
        b.box((0.62 * side, -0.02, 3.0), (0.78, 1.06, 2.02), plum, "Torso", bevel=0.08)
        b.box((0.24 * side, -0.53, 3.0), (0.08, 0.04, 1.9), plum_dk, "Torso", bevel=0.02)
    b.box((0, 0, 2.08), (2.05, 1.06, 0.16), plum_dk, "Torso", bevel=0.04)
    for k in range(3):
        b.sphere((0.32, -0.56, 3.55 - 0.45 * k), 0.07, gold, "Torso", seg=10)
    b.sphere((0, -0.52, 3.8), 0.09, gold, "Torso", seg=10)                                # pendant
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.15), (1.0, 1.0, 1.7), plum, bone, bevel=0.08)
        b.box((x, 0, 2.36), (1.04, 1.04, 0.16), plum_dk, bone, bevel=0.04)
        b.box((x, 0, 2.12), (0.94, 0.94, 0.34), skin, bone, bevel=0.08)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.2), (1.04, 1.04, 1.62), skirt, bone, bevel=0.06)
        b.box((x, -0.04, 0.17), (0.96, 1.06, 0.34), shoe, bone, bevel=0.08)

    body_base(b, skin, face)
    b.sphere((0, 0.04, 5.08), 0.72, hair, "Head", scale=(1.02, 1.0, 0.62), seg=28)       # crown
    b.box((0, 0.5, 4.2), (1.42, 0.42, 1.7), hair, "Head", bevel=0.2)                    # long hair down the back
    for side in (1, -1):
        b.box((0.66 * side, 0.08, 4.55), (0.2, 0.9, 1.15), hair, "Head", bevel=0.09)      # side locks
    b.sphere((-0.2, -0.5, 5.1), 0.28, hair, "Head", scale=(1.6, 0.5, 0.55), seg=16, rot=(0, 0.35, 0))  # side-swept fringe
    b.to_object("Mom", rig)
    L.export_glb(os.path.join(OUT, "mom.glb"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1:] or ["baker", "kid", "emperor", "hero", "emperor2", "mask", "guard"]
    for w in which:
        globals()[w]()
    print("characters exported")
