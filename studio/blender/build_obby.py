"""Characters for "The Obby That Never Ends": the gamer (hero), Pip, the Checkpoint Keeper and a tintable player.

Run: .venv/bin/python blender/build_obby.py [gamer pip keeper player]  -> assets/<name>.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X. Cane, flags and claws are added in Three.js.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
from build_pirates import legs, arms  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def sneakers(b, sole, top, lace):
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, -0.06, 0.12), (1.06, 1.2, 0.24), sole, bone, bevel=0.06)
        b.box((x, -0.02, 0.42), (1.04, 1.1, 0.4), top, bone, bevel=0.08)
        for k in range(3):
            b.box((x, -0.57, 0.36 + k * 0.1), (0.5, 0.04, 0.04), lace, bone, bevel=0.01)


def gamer():
    """The hero: red varsity jacket with white sleeves stripe, black tee, blue jeans, white sneakers,
    spiky brown hair and big black headphones around the neck."""
    L.reset()
    rig = L.make_rig("GamerRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e9bf98", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    red = L.mat("knit_red", "#c8282e", 0.8)
    white = L.mat("knit_white", "#f2efe8", 0.8)
    tee = L.mat("cloth_black", "#1e1e24", 0.85)
    denim = L.mat("denim_blue", "#3a5a8a", 0.85)
    sole = L.mat("plastic_sole", "#f4f4f4", 0.5)
    shoe = L.mat("plastic_shoe", "#e8e8ec", 0.45)
    lace = L.mat("plastic_lace", "#d02a30", 0.5)
    hair = L.mat("hair_brown", "#4a2a16", 0.45)
    phones = L.mat("plastic_phones", "#18181c", 0.3)
    pad = L.mat("glow_phones", "#40e0ff", 0.2, 0.0, 2.0)
    gold = L.mat("metal_zip", "#d8b048", 0.3, 1.0)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), red, "Torso", bevel=0.08)
    b.box((0, -0.02, 3.05), (0.7, 1.02, 1.9), tee, "Torso", bevel=0.04)                    # open jacket shows tee
    b.box((0, -0.53, 3.05), (0.05, 0.03, 1.9), gold, "Torso", bevel=0.01)
    b.box((0, 0, 2.1), (2.04, 1.04, 0.2), white, "Torso", bevel=0.04)                       # ribbed hem
    b.box((-0.62, -0.52, 3.5), (0.36, 0.04, 0.44), white, "Torso", bevel=0.04)             # letter patch
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.12), (1.0, 1.0, 1.76), red, bone, bevel=0.08)
        b.box((x, 0, 3.0), (1.04, 1.04, 0.22), white, bone, bevel=0.03)                     # sleeve stripe
        b.box((x, 0, 2.38), (1.06, 1.06, 0.16), white, bone, bevel=0.03)                    # cuff
        b.box((x, 0, 2.12), (0.94, 0.94, 0.34), skin, bone, bevel=0.08)
    legs(b, denim, shoe, boot_h=0.62)
    sneakers(b, sole, shoe, lace)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(5)
    for k in range(16):                                                                       # spikes
        a = rnd.uniform(0, 2 * math.pi)
        el = rnd.uniform(0.35, 1.2)
        x, y = math.cos(a) * math.cos(el) * 0.6, math.sin(a) * math.cos(el) * 0.6
        if y < -0.25 and el < 0.8:
            continue
        b.cyl((x, y, 5.05 + math.sin(el) * 0.4), 0.2, 0.55, hair, "Head", radius2=0.02, seg=8,
              rot=(-y * 1.1, x * 1.1, 0))
    b.sphere((0, 0.05, 5.1), 0.68, hair, "Head", scale=(1.0, 1.0, 0.55), seg=24, cut_below=0.0)
    for x in (-0.38, -0.1, 0.18, 0.42):
        b.sphere((x, -0.58, 5.02), 0.18, hair, "Head", scale=(1.0, 0.5, 0.9), seg=10, rot=(0, 0.5, 0))
    # headphones resting around the neck
    b.cyl((0, 0.05, 4.05), 0.82, 0.18, phones, "Torso", seg=32, rot=(0.25, 0, 0))
    for s in (1, -1):
        b.cyl((0.8 * s, -0.2, 4.0), 0.32, 0.22, phones, "Torso", rot=(0, 1.5708, 0), seg=20)
        b.cyl((0.92 * s, -0.2, 4.0), 0.22, 0.04, pad, "Torso", rot=(0, 1.5708, 0), seg=20)
    b.to_object("Gamer", rig)
    L.export_glb(os.path.join(OUT, "gamer.glb"))


def pip():
    """Pip: a blue hoodie with the hood down behind his head, white drawstrings, kangaroo pocket, khaki pants,
    red sneakers with long white shoelaces, a mop of blond hair."""
    L.reset()
    rig = L.make_rig("PipRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f0cfa8", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    blue = L.mat("knit_blue", "#2f6fd0", 0.85)
    blue_dk = L.mat("knit_bluedark", "#1f4fa0", 0.85)
    string = L.mat("plastic_string", "#f4f4f4", 0.5)
    pants = L.mat("canvas_khaki", "#a89070", 0.9)
    sole = L.mat("plastic_sole", "#f4f4f4", 0.5)
    shoe = L.mat("plastic_shoe", "#d23a2a", 0.45)
    lace = L.mat("plastic_lace", "#ffffff", 0.5)
    hair = L.mat("hair_blond", "#e0b850", 0.45)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), blue, "Torso", bevel=0.1)
    b.box((0, -0.04, 2.55), (1.3, 1.02, 0.7), blue_dk, "Torso", bevel=0.06)                # pocket
    b.box((0, 0, 2.1), (2.04, 1.04, 0.2), blue_dk, "Torso", bevel=0.04)
    for s in (1, -1):
        b.box((0.22 * s, -0.55, 3.55), (0.06, 0.05, 0.75), string, "Torso", bevel=0.02)   # drawstrings
        b.sphere((0.22 * s, -0.56, 3.15), 0.06, string, "Torso", seg=8)
    b.sphere((0, 0.42, 4.25), 0.78, blue, "Torso", scale=(1.0, 0.55, 0.7), seg=24)         # hood down
    b.sphere((0, 0.52, 4.3), 0.6, blue_dk, "Torso", scale=(1.0, 0.45, 0.6), seg=20)
    arms(b, blue, blue_dk, skin)
    legs(b, pants, shoe, boot_h=0.6)
    sneakers(b, sole, shoe, lace)
    b.box((-0.5, -0.62, 0.3), (0.06, 0.04, 0.5), lace, "RightLeg", bevel=0.01)              # the loose shoelace
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(8)
    b.sphere((0, 0.06, 5.08), 0.7, hair, "Head", scale=(1.02, 1.02, 0.6), seg=24, cut_below=0.0)
    for k in range(22):
        a = rnd.uniform(0, 2 * math.pi)
        el = rnd.uniform(0.0, 1.2)
        x, y, z = math.cos(a) * math.cos(el) * 0.66, math.sin(a) * math.cos(el) * 0.66, 5.0 + math.sin(el) * 0.42
        if y < -0.3 and z < 5.2:
            continue
        b.sphere((x, y, z), 0.24, hair, "Head", seg=10)
    for x in (-0.4, -0.12, 0.16, 0.42):
        b.sphere((x, -0.55, 5.12), 0.22, hair, "Head", scale=(1.0, 0.6, 1.0), seg=10)
    b.to_object("Pip", rig)
    L.export_glb(os.path.join(OUT, "pip.glb"))


def keeper():
    """The Checkpoint Keeper: a small cheerful showman. Tall black-and-white checkered top hat with a gold band,
    purple tailcoat with long tails, red waistcoat with gold buttons, a big yellow bow tie, white gloves,
    striped trousers, shiny black shoes and a curly moustache (face decal)."""
    L.reset()
    rig = L.make_rig("KeeperRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f0c8a8", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    coat = L.mat("cloth_purple", "#5a2a8a", 0.75)
    coat_dk = L.mat("cloth_purpledark", "#3a1a60", 0.75)
    vest = L.mat("cloth_vest", "#c02030", 0.7)
    gold = L.mat("metal_gold", "#e0b040", 0.3, 1.0)
    bow = L.mat("plastic_bow", "#f8d020", 0.4)
    glove = L.mat("plastic_glove", "#f8f8f8", 0.5)
    pants = L.mat("cloth_stripe", "#30303a", 0.8)
    stripe = L.mat("plastic_stripe", "#e8e8f0", 0.6)
    shoe = L.mat("plastic_shoeblack", "#101014", 0.2)
    hatb = L.mat("plastic_hatblack", "#141418", 0.35)
    hatw = L.mat("plastic_hatwhite", "#f4f4f4", 0.35)
    hband = L.mat("metal_hatband", "#e0b040", 0.3, 1.0)
    hair = L.mat("hair_grey", "#8a8a90", 0.5)
    flag = L.mat("glow_flag", "#40ff80", 0.3, 0.0, 1.5)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), coat, "Torso", bevel=0.08)
    b.box((0, -0.03, 3.0), (0.9, 1.0, 1.9), vest, "Torso", bevel=0.05)
    for z in (2.4, 2.8, 3.2):
        b.sphere((0, -0.54, z), 0.08, gold, "Torso", seg=10)
    for s in (1, -1):
        b.box((0.55 * s, -0.53, 3.5), (0.3, 0.04, 0.9), coat_dk, "Torso", bevel=0.03, rot=(0, 0.25 * s, 0))   # lapels
        b.box((0.55 * s, 0.25, 1.4), (0.75, 0.2, 1.5), coat, "Torso", bevel=0.06, rot=(0.12, 0, 0.05 * s))   # tails
    b.box((0, -0.56, 3.88), (0.22, 0.12, 0.22), bow, "Torso", bevel=0.04)
    for s in (1, -1):
        b.box((0.26 * s, -0.56, 3.88), (0.34, 0.1, 0.3), bow, "Torso", bevel=0.06, rot=(0, 0.25 * s, 0))
    b.box((0, 0, 2.1), (2.04, 1.04, 0.2), coat_dk, "Torso", bevel=0.04)
    b.box((0.75, -0.52, 3.55), (0.25, 0.04, 0.25), flag, "Torso", bevel=0.02)                 # flag badge
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.12), (1.0, 1.0, 1.76), coat, bone, bevel=0.08)
        b.box((x, 0, 2.38), (1.06, 1.06, 0.18), coat_dk, bone, bevel=0.03)
        b.box((x, 0, 2.12), (0.98, 0.98, 0.36), glove, bone, bevel=0.1)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.17), (1.0, 1.0, 1.68), pants, bone, bevel=0.06)
        for k in range(3):
            b.box((x - 0.3 + k * 0.3, -0.51, 1.2), (0.07, 0.03, 1.6), stripe, bone, bevel=0.01)
        b.box((x, -0.12, 0.2), (1.04, 1.3, 0.4), shoe, bone, bevel=0.12)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    for s in (1, -1):
        b.sphere((0.64 * s, 0.1, 4.8), 0.24, hair, "Head", scale=(0.6, 1.1, 1.0), seg=10)
    # checkered top hat: brim, gold band, a 6x3 checker cylinder made of panels
    b.cyl((0, 0, 5.22), 1.0, 0.1, hatb, "Head", seg=40)
    b.cyl((0, 0, 5.38), 0.66, 0.22, hband, "Head", seg=36)
    n, rows, h = 16, 4, 0.36
    for r in range(rows):
        for i in range(n):
            a = (i + 0.5) / n * 2 * math.pi
            m = hatb if (i + r) % 2 else hatw
            b.box((math.cos(a) * 0.62, math.sin(a) * 0.62, 5.67 + r * h), (0.26, 0.08, h), m, "Head", bevel=0.0,
                  rot=(0, 0, a + 1.5708))
    b.cyl((0, 0, 5.49 + rows * h), 0.64, 0.06, hatb, "Head", seg=32)
    b.to_object("Keeper", rig)
    L.export_glb(os.path.join(OUT, "keeper.glb"))


def player():
    """A player on the course, tinted per person in Three.js (cloth_shirt, canvas_pants, plastic_cap, hair_dark, skin)."""
    L.reset()
    rig = L.make_rig("PlayerRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e9bf98", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    shirt = L.mat("cloth_shirt", "#3a8a5a", 0.85)
    pants = L.mat("canvas_pants", "#3a4a6a", 0.9)
    shoe = L.mat("plastic_shoe", "#e8e8ec", 0.45)
    cap = L.mat("plastic_cap", "#e04040", 0.4)
    hair = L.mat("hair_dark", "#3a2316", 0.45)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), shirt, "Torso", bevel=0.08)
    arms(b, shirt, None, skin)
    legs(b, pants, shoe, boot_h=0.5)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.08, 5.0), 0.68, hair, "Head", scale=(1.0, 1.0, 0.55), seg=20, cut_below=0.0)
    b.sphere((0, 0.02, 5.12), 0.7, cap, "Head", scale=(1.0, 1.0, 0.6), seg=24, cut_below=0.0)
    b.box((0, -0.75, 5.12), (1.0, 0.7, 0.08), cap, "Head", bevel=0.04)                        # brim
    b.to_object("Player", rig)
    L.export_glb(os.path.join(OUT, "player.glb"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["gamer", "pip", "keeper", "player"]:
        globals()[w]()
    print("obby characters exported")
