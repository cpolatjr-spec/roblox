"""Characters for the pirate series: the lookout (hero), Pip, Captain Rook and a tintable sailor.

Run: .venv/bin/python blender/build_pirates.py [lookout pip captain sailor]  -> assets/<name>.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X. Props held in hands (sword, harpoon) are added in Three.js.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
SKIN = "#f0c8a0"


def arms(b, sleeve, cuff, skin, length=1.76):
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 4.0 - length / 2), (1.0, 1.0, length), sleeve, bone, bevel=0.08)
        if cuff:
            b.box((x, 0, 4.0 - length + 0.1), (1.05, 1.05, 0.2), cuff, bone, bevel=0.04)
        b.box((x, 0, 2.12), (0.94, 0.94, 0.34), skin, bone, bevel=0.08)


def legs(b, pants, boot, boot_h=0.34, cuff=None):
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.17), (1.0, 1.0, 1.68), pants, bone, bevel=0.06)
        b.box((x, -0.03, boot_h / 2), (1.04, 1.1, boot_h), boot, bone, bevel=0.08)
        if cuff:
            b.box((x, 0, boot_h + 0.06), (1.1, 1.1, 0.14), cuff, bone, bevel=0.04)


def lookout():
    """The hero: navy-striped sailor shirt, brown leather vest, red bandana, messy brown hair, tall boots."""
    L.reset()
    rig = L.make_rig("LookoutRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", SKIN, 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    white = L.mat("cloth_white", "#f2eee4", 0.8)
    navy = L.mat("cloth_navy", "#22305a", 0.8)
    vest = L.mat("leather_brown", "#6b4026", 0.6)
    vest_dk = L.mat("leather_dark", "#4a2a18", 0.6)
    belt = L.mat("leather_black", "#22191a", 0.5)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    pants = L.mat("canvas_tan", "#8a6a48", 0.9)
    boot = L.mat("leather_boot", "#3a2418", 0.5)
    red = L.mat("cloth_red", "#c0262c", 0.7)
    red_dk = L.mat("cloth_reddark", "#8e1b22", 0.7)
    hair = L.mat("hair_brown", "#4a2a16", 0.45)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), white, "Torso", bevel=0.08)
    for z in (2.35, 2.85, 3.35, 3.8):                                                     # stripes
        b.box((0, 0, z), (2.03, 1.03, 0.2), navy, "Torso", bevel=0.03)
    for s in (1, -1):                                                                      # open vest
        b.box((0.66 * s, -0.03, 3.0), (0.7, 1.08, 2.02), vest, "Torso", bevel=0.07)
        b.box((0.33 * s, -0.56, 3.05), (0.07, 0.04, 1.85), vest_dk, "Torso", bevel=0.02)
    b.box((0, 0.03, 3.0), (2.04, 1.0, 2.0), vest, "Torso", bevel=0.07)                    # vest back
    b.box((0, 0, 2.2), (2.06, 1.08, 0.26), belt, "Torso", bevel=0.04)
    b.box((0, -0.55, 2.2), (0.4, 0.06, 0.32), gold, "Torso", bevel=0.03)
    b.box((0, -0.585, 2.2), (0.22, 0.04, 0.16), belt, "Torso", bevel=0.01)
    b.cyl((-0.75, -0.3, 2.05), 0.17, 0.5, vest_dk, "Torso", seg=12)                        # spyglass pouch
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.55), (1.0, 1.0, 0.9), white, bone, bevel=0.08)                      # rolled sleeves
        b.box((x, 0, 3.75), (1.03, 1.03, 0.16), navy, bone, bevel=0.03)
        b.box((x, 0, 3.08), (1.06, 1.06, 0.18), white, bone, bevel=0.05)
        b.box((x, 0, 2.55), (0.96, 0.96, 0.98), skin, bone, bevel=0.08)
        b.box((x, 0, 2.62), (1.0, 1.0, 0.26), vest_dk, bone, bevel=0.05)                   # leather wrist band
    legs(b, pants, boot, boot_h=0.9, cuff=vest_dk)

    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(5)
    for k in range(14):                                                                    # messy hair under the bandana
        a = math.radians(-20 + k * 16)
        x, y = math.cos(a) * 0.62, math.sin(a) * 0.62
        b.sphere((x, y, 4.98 + rnd.uniform(-0.12, 0.02)), 0.2, hair, "Head", scale=(0.7, 0.7, 1.2), seg=12,
                 rot=(0.3 * math.sin(a), -0.3 * math.cos(a), 0))
    for x in (-0.42, -0.15, 0.12, 0.4):                                                    # fringe
        b.sphere((x, -0.6, 4.98), 0.17, hair, "Head", scale=(1.0, 0.5, 0.9), seg=10, rot=(0, 0.4, 0))
    b.sphere((0, 0.02, 5.12), 0.74, red, "Head", scale=(1.0, 1.0, 0.72), seg=30, cut_below=0.0)   # bandana
    b.cyl((0, 0, 5.12), 0.76, 0.16, red_dk, "Head", seg=36)
    b.sphere((0.0, 0.78, 5.05), 0.16, red_dk, "Head", seg=12)                              # knot + tails
    b.box((0.16, 0.86, 4.7), (0.18, 0.06, 0.6), red, "Head", bevel=0.03, rot=(0.25, 0.3, 0))
    b.box((-0.12, 0.88, 4.66), (0.18, 0.06, 0.68), red, "Head", bevel=0.03, rot=(0.2, -0.35, 0))
    b.to_object("Lookout", rig)
    L.export_glb(os.path.join(OUT, "lookout.glb"))


def pip():
    """Pip: green tunic with a rope belt, patched shorts, orange curly hair, a little gold earring."""
    L.reset()
    rig = L.make_rig("PipRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f5d6b8", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    green = L.mat("cloth_green", "#3d8a46", 0.85)
    green_dk = L.mat("cloth_greendark", "#2a6633", 0.85)
    rope = L.mat("canvas_rope", "#c9a870", 0.9)
    shorts = L.mat("canvas_brown", "#6a4a30", 0.9)
    patch = L.mat("canvas_patch", "#b0553a", 0.9)
    boot = L.mat("leather_boot", "#3a2418", 0.5)
    hair = L.mat("hair_orange", "#d0641e", 0.45)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), green, "Torso", bevel=0.08)
    b.box((0, -0.5, 3.75), (0.7, 0.05, 0.4), green_dk, "Torso", bevel=0.03)                # V neck
    b.cyl((0, 0, 2.3), 1.08, 0.18, rope, "Torso", seg=24)                                    # rope belt (round)
    b.box((0.4, -0.58, 2.05), (0.1, 0.08, 0.45), rope, "Torso", bevel=0.03)
    b.box((-0.55, -0.51, 3.2), (0.42, 0.04, 0.42), patch, "Torso", bevel=0.02)
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.0), (0.96, 0.96, 2.0), skin, bone, bevel=0.08)
        b.box((x, 0, 3.62), (1.03, 1.03, 0.78), green, bone, bevel=0.08)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.2), (0.96, 0.96, 1.6), skin, bone, bevel=0.06)
        b.box((x, 0, 1.62), (1.02, 1.02, 0.8), shorts, bone, bevel=0.06)
        b.box((x, -0.03, 0.3), (1.04, 1.1, 0.6), boot, bone, bevel=0.08)
    b.box((0.75, -0.52, 1.7), (0.32, 0.04, 0.32), patch, "LeftLeg", bevel=0.02)

    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(11)
    for k in range(26):                                                                     # curls
        a = rnd.uniform(0, 2 * math.pi)
        el = rnd.uniform(0.15, 1.2)
        x, y, z = math.cos(a) * math.cos(el) * 0.62, math.sin(a) * math.cos(el) * 0.62, 5.02 + math.sin(el) * 0.42
        if y < -0.3 and z < 5.25:
            continue
        b.sphere((x, y, z), 0.24, hair, "Head", seg=12)
    for x in (-0.4, -0.12, 0.16, 0.42):
        b.sphere((x, -0.55, 5.18), 0.2, hair, "Head", seg=12)
    b.cyl((0.68, -0.05, 4.45), 0.09, 0.03, gold, "Head", rot=(0, 1.5708, 0), seg=16)        # earring
    b.to_object("Pip", rig)
    L.export_glb(os.path.join(OUT, "pip.glb"))


def captain():
    """Captain Rook: long navy coat with gold trim, red sash, tricorn hat, grey beard, tall black boots."""
    L.reset()
    rig = L.make_rig("CaptainRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e8b892", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    coat = L.mat("cloth_coat", "#1d2a52", 0.75)
    coat_dk = L.mat("cloth_coatdark", "#141c3a", 0.75)
    gold = L.mat("metal_gold", "#d9ab45", 0.3, 1.0)
    shirt = L.mat("cloth_white", "#f2eee4", 0.8)
    sash = L.mat("cloth_red", "#a3202a", 0.7)
    pants = L.mat("canvas_cream", "#d8ccb0", 0.9)
    boot = L.mat("leather_black", "#1a1414", 0.45)
    hat = L.mat("leather_hat", "#1b1716", 0.55)
    beard = L.mat("hair_grey", "#9a9a9e", 0.5)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), coat, "Torso", bevel=0.08)
    b.box((0, -0.5, 3.35), (0.7, 0.06, 1.3), shirt, "Torso", bevel=0.03)                    # shirt front
    for k in range(3):                                                                      # cravat ruffle
        b.sphere((0, -0.58, 3.75 - k * 0.2), 0.16 - k * 0.02, shirt, "Torso", scale=(1.4, 0.6, 0.8), seg=12)
    for s in (1, -1):
        b.box((0.42 * s, -0.53, 3.05), (0.08, 0.04, 1.95), gold, "Torso", bevel=0.01)          # trim
        for z in (3.55, 3.15, 2.75):
            b.cyl((0.6 * s, -0.54, z), 0.08, 0.05, gold, "Torso", rot=(1.5708, 0, 0), seg=16)
    b.box((0, 0, 2.3), (2.07, 1.08, 0.36), sash, "Torso", bevel=0.05)
    b.box((0.7, -0.56, 2.05), (0.3, 0.08, 0.55), sash, "Torso", bevel=0.04, rot=(0, 0.2, 0))
    for s in (1, -1):                                                                        # coat tails at the back
        b.box((0.52 * s, 0.42, 1.35), (0.95, 0.16, 1.5), coat, "Torso", bevel=0.05, rot=(-0.08, 0, 0))
        b.box((0.52 * s, 0.5, 0.65), (0.97, 0.18, 0.12), gold, "Torso", bevel=0.02)
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.12), (1.0, 1.0, 1.76), coat, bone, bevel=0.08)
        b.box((x, 0, 2.38), (1.1, 1.1, 0.34), coat_dk, bone, bevel=0.05)                       # big cuffs
        b.box((x, 0, 2.56), (1.12, 1.12, 0.05), gold, bone, bevel=0.01)
        b.box((x, 0, 2.12), (0.94, 0.94, 0.34), skin, bone, bevel=0.08)
        b.box((x + 0.12 * side, 0, 4.0), (1.2, 1.1, 0.14), gold, bone, bevel=0.04)             # epaulette
        for k in range(5):
            b.cyl((x + 0.12 * side + (k - 2) * 0.22, -0.5, 3.84), 0.04, 0.3, gold, bone, seg=6)
    legs(b, pants, boot, boot_h=1.0, cuff=boot)

    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, -0.38, 4.1), 0.5, beard, "Head", scale=(1.15, 0.6, 0.75), seg=20)           # beard
    b.sphere((0, -0.5, 3.86), 0.28, beard, "Head", scale=(1.0, 0.7, 1.0), seg=14)
    for s in (1, -1):
        b.sphere((0.6 * s, -0.12, 4.5), 0.16, beard, "Head", scale=(0.6, 0.9, 1.7), seg=12)
        b.sphere((0.55 * s, 0.25, 4.85), 0.2, beard, "Head", scale=(0.6, 1.0, 1.0), seg=12)
    # tricorn: crown + brim folded up on three sides
    b.cyl((0, 0, 5.35), 0.7, 0.55, hat, "Head", seg=32)
    b.cyl((0, 0, 5.1), 1.15, 0.08, hat, "Head", seg=36)
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3        # one point to the front
        cx, cy = math.cos(a + math.pi / 3) * 0.95, math.sin(a + math.pi / 3) * 0.95
        b.box((cx, cy, 5.38), (1.4, 0.12, 0.62), hat, "Head", bevel=0.05, rot=(0.25, 0, a + math.pi / 3 + math.pi / 2))
        b.box((cx * 1.02, cy * 1.02, 5.68), (1.42, 0.13, 0.05), gold, "Head", bevel=0.01, rot=(0.25, 0, a + math.pi / 3 + math.pi / 2))
    b.sphere((0.75, -0.25, 5.55), 0.14, gold, "Head", seg=12)                                 # cockade
    b.to_object("Captain", rig)
    L.export_glb(os.path.join(OUT, "captain.glb"))


def sailor():
    """A villager of the Driftwood. Materials are tinted per person in Three.js (cloth_shirt, cloth_vest,
    canvas_pants, cloth_scarf, hair_*, skin)."""
    L.reset()
    rig = L.make_rig("SailorRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", SKIN, 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    shirt = L.mat("cloth_shirt", "#e8e0cc", 0.85)
    vest = L.mat("cloth_vest", "#7a3b2a", 0.85)
    pants = L.mat("canvas_pants", "#4a5a7a", 0.9)
    scarf = L.mat("cloth_scarf", "#d0a030", 0.8)
    boot = L.mat("leather_boot", "#3a2418", 0.5)
    belt = L.mat("leather_black", "#22191a", 0.5)
    hair = L.mat("hair_dark", "#3a2316", 0.45)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), shirt, "Torso", bevel=0.08)
    for s in (1, -1):
        b.box((0.62 * s, -0.02, 3.05), (0.78, 1.06, 1.9), vest, "Torso", bevel=0.07)
    b.box((0, 0.03, 3.05), (2.03, 1.0, 1.9), vest, "Torso", bevel=0.07)
    b.box((0, 0, 2.2), (2.05, 1.06, 0.24), belt, "Torso", bevel=0.04)
    b.cyl((0, 0, 3.95), 0.62, 0.22, scarf, "Torso", seg=24)
    arms(b, shirt, None, skin)
    legs(b, pants, boot, boot_h=0.5)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.05, 5.0), 0.7, hair, "Head", scale=(1.0, 1.0, 0.55), seg=24, cut_below=-0.1)
    b.box((0, 0.42, 4.75), (1.3, 0.4, 0.8), hair, "Head", bevel=0.18)
    b.to_object("Sailor", rig)
    L.export_glb(os.path.join(OUT, "sailor.glb"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["lookout", "pip", "captain", "sailor"]:
        globals()[w]()
    print("pirate characters exported")
