"""Characters for the Crystal Deep series: the young miner (hero), Nib, the Crystal Baron, a mine guard and a
tintable villager-miner.

Run: .venv/bin/python blender/build_crystal.py [miner nib baron mguard villager]  -> assets/<name>.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X. Hand props (pickaxe, knife, bag, crystal) are added in Three.js.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
from build_pirates import legs, arms  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def helmet(b, shell, band, lamp_rim, lamp_glow, z=5.02):
    """A miner's hard hat with a brim and a headlamp at the front."""
    b.sphere((0, 0.02, z), 0.76, shell, "Head", scale=(1.0, 1.04, 0.78), seg=32, cut_below=0.0)
    b.cyl((0, -0.02, z + 0.02), 0.9, 0.08, shell, "Head", seg=40, rot=(0.08, 0, 0))            # brim
    b.cyl((0, 0, z + 0.12), 0.78, 0.12, band, "Head", seg=36)
    b.box((0, 0, z + 0.62), (0.18, 1.4, 0.14), shell, "Head", bevel=0.05)                     # ridge
    b.cyl((0, -0.8, z + 0.3), 0.2, 0.16, lamp_rim, "Head", rot=(1.5708, 0, 0), seg=20)
    b.cyl((0, -0.88, z + 0.3), 0.15, 0.04, lamp_glow, "Head", rot=(1.5708, 0, 0), seg=20)


def miner():
    """The hero: yellow hard hat with headlamp, rust-orange work shirt, denim overalls, tool belt, soot on the cheeks."""
    L.reset()
    rig = L.make_rig("MinerRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e9bf98", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    shirt = L.mat("cloth_rust", "#b8552a", 0.85)
    shirt_dk = L.mat("cloth_rustdark", "#8a3a1c", 0.85)
    denim = L.mat("denim_blue", "#3a5a8a", 0.85)
    belt = L.mat("leather_belt", "#4a2c18", 0.55)
    brass = L.mat("metal_brass", "#c89a40", 0.35, 1.0)
    boot = L.mat("leather_boot", "#3a2418", 0.5)
    glove = L.mat("leather_glove", "#7a5030", 0.6)
    hat = L.mat("plastic_hat", "#f0b81c", 0.35)
    band = L.mat("leather_band", "#2a1a10", 0.5)
    rim = L.mat("metal_rim", "#8a8a90", 0.3, 1.0)
    lamp = L.mat("glow_lamp", "#fff4c8", 0.2, 0.0, 6.0)
    hair = L.mat("hair_brown", "#3a2414", 0.45)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), shirt, "Torso", bevel=0.08)
    b.box((0, -0.03, 2.75), (1.5, 1.04, 1.5), denim, "Torso", bevel=0.06)                      # overall bib
    b.box((0, 0.03, 2.75), (1.5, 1.04, 1.5), denim, "Torso", bevel=0.06)
    for s in (1, -1):
        b.box((0.55 * s, 0, 3.7), (0.22, 1.06, 0.62), denim, "Torso", bevel=0.03)              # straps
        b.cyl((0.55 * s, -0.54, 3.45), 0.08, 0.05, brass, "Torso", rot=(1.5708, 0, 0), seg=14)
    b.box((0, -0.54, 2.85), (0.62, 0.04, 0.5), denim, "Torso", bevel=0.02)                     # pocket
    b.box((0, -0.565, 3.08), (0.62, 0.03, 0.05), shirt_dk, "Torso", bevel=0.01)
    b.box((0, 0, 2.15), (2.06, 1.08, 0.26), belt, "Torso", bevel=0.04)                         # tool belt
    b.box((0, -0.56, 2.15), (0.3, 0.06, 0.3), brass, "Torso", bevel=0.03)
    for x in (-0.75, 0.75):
        b.box((x, -0.5, 1.98), (0.38, 0.24, 0.42), belt, "Torso", bevel=0.05)                  # pouches
    b.cyl((-0.95, 0.2, 2.0), 0.1, 0.6, rim, "Torso", seg=10)                                    # hammer handle-ish tool
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.12), (1.0, 1.0, 1.76), shirt, bone, bevel=0.08)
        b.box((x, 0, 3.4), (1.04, 1.04, 0.16), shirt_dk, bone, bevel=0.03)                       # rolled sleeve
        b.box((x, 0, 2.28), (1.04, 1.04, 0.66), glove, bone, bevel=0.08)                        # work gloves
        b.box((x, 0, 2.6), (1.1, 1.1, 0.14), glove, bone, bevel=0.04)
    legs(b, denim, boot, boot_h=0.7, cuff=boot)
    for s in (1, -1):
        b.box((0.5 * s, -0.52, 1.25), (0.5, 0.04, 0.4), denim, "LeftLeg" if s > 0 else "RightLeg", bevel=0.02)   # knee patch
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    for x in (-0.38, -0.12, 0.14, 0.4):                                                          # fringe under the hat
        b.sphere((x, -0.58, 4.98), 0.16, hair, "Head", scale=(1.0, 0.5, 0.9), seg=10, rot=(0, 0.4, 0))
    for s in (1, -1):
        b.sphere((0.64 * s, 0.1, 4.85), 0.2, hair, "Head", scale=(0.6, 1.1, 1.0), seg=10)
    helmet(b, hat, band, rim, lamp)
    b.to_object("Miner", rig)
    L.export_glb(os.path.join(OUT, "miner.glb"))


def nib():
    """Nib: brass goggles on a mop of black curls, green shirt, brown suspenders, red neckerchief, patched trousers."""
    L.reset()
    rig = L.make_rig("NibRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#b97a50", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    green = L.mat("cloth_green", "#3f8a4a", 0.85)
    green_dk = L.mat("cloth_greendark", "#2a6633", 0.85)
    sus = L.mat("leather_brown", "#6b4026", 0.6)
    red = L.mat("cloth_red", "#c0262c", 0.7)
    pants = L.mat("canvas_brown", "#5e4a36", 0.9)
    patch = L.mat("canvas_patch", "#b08a3a", 0.9)
    boot = L.mat("leather_boot", "#2e1e14", 0.5)
    hair = L.mat("hair_black", "#1b1714", 0.45)
    brass = L.mat("metal_brass", "#c89a40", 0.35, 1.0)
    lens = L.mat("glow_lens", "#7fe9ff", 0.1, 0.0, 1.2)
    strap = L.mat("leather_strap", "#2a1a10", 0.5)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), green, "Torso", bevel=0.08)
    for s in (1, -1):
        b.box((0.5 * s, 0, 3.0), (0.22, 1.06, 2.02), sus, "Torso", bevel=0.03)
        b.cyl((0.5 * s, -0.54, 2.4), 0.07, 0.05, brass, "Torso", rot=(1.5708, 0, 0), seg=12)
    b.cyl((0, 0, 3.95), 0.64, 0.24, red, "Torso", seg=24)
    b.box((0, -0.55, 3.7), (0.4, 0.06, 0.45), red, "Torso", bevel=0.05, rot=(0, 0.785, 0))
    b.box((0.55, -0.52, 2.55), (0.4, 0.04, 0.4), green_dk, "Torso", bevel=0.02)
    b.box((0, 0, 2.12), (2.04, 1.06, 0.22), strap, "Torso", bevel=0.04)
    arms(b, green, green_dk, skin)
    legs(b, pants, boot, boot_h=0.55)
    b.box((-0.5, -0.52, 1.4), (0.4, 0.04, 0.42), patch, "RightLeg", bevel=0.02)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(21)
    for k in range(30):                                                                          # curls
        a = rnd.uniform(0, 2 * math.pi)
        el = rnd.uniform(0.1, 1.3)
        x, y, z = math.cos(a) * math.cos(el) * 0.64, math.sin(a) * math.cos(el) * 0.64, 5.0 + math.sin(el) * 0.46
        if y < -0.3 and z < 5.25:
            continue
        b.sphere((x, y, z), 0.25, hair, "Head", seg=12)
    for x in (-0.42, -0.14, 0.14, 0.42):
        b.sphere((x, -0.52, 5.22), 0.21, hair, "Head", seg=12)
    b.cyl((0, 0, 5.2), 0.72, 0.12, strap, "Head", seg=36)                                       # goggle strap
    for s in (1, -1):
        b.cyl((0.27 * s, -0.66, 5.3), 0.22, 0.18, brass, "Head", rot=(1.5708 - 0.5, 0, 0), seg=20)
        b.cyl((0.27 * s, -0.74, 5.34), 0.16, 0.04, lens, "Head", rot=(1.5708 - 0.5, 0, 0), seg=20)
    b.to_object("Nib", rig)
    L.export_glb(os.path.join(OUT, "nib.glb"))


def baron():
    """The Crystal Baron: gold plate armour, a long coat studded with glowing crystal shards, a tall crystal collar,
    slicked white-gold hair and a crystal circlet. His eyes glow gold (face decal)."""
    L.reset()
    rig = L.make_rig("BaronRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e8c4a4", 0.5)
    face = L.mat("face", "#ffffff", 0.6)
    gold = L.mat("metal_gold", "#e0b040", 0.25, 1.0)
    gold_dk = L.mat("metal_golddark", "#9a7020", 0.35, 1.0)
    coat = L.mat("cloth_violet", "#3a1a5a", 0.7)
    coat_dk = L.mat("cloth_violetdark", "#24103a", 0.7)
    cry = L.mat("glow_crystal", "#c98cff", 0.1, 0.0, 2.5)
    cry2 = L.mat("glow_crystalblue", "#7fd8ff", 0.1, 0.0, 2.2)
    boot = L.mat("leather_black", "#1a1414", 0.45)
    hair = L.mat("hair_white", "#efe4c0", 0.4)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), gold, "Torso", bevel=0.1)                                # breastplate
    b.box((0, -0.52, 3.05), (0.12, 0.06, 1.7), gold_dk, "Torso", bevel=0.02)
    for z in (2.35, 2.65):
        b.box((0, 0, z), (2.06, 1.06, 0.08), gold_dk, "Torso", bevel=0.02)
    b.cyl((0, -0.56, 3.3), 0.2, 0.08, cry, "Torso", rot=(1.5708, 0, 0), seg=6)                 # chest gem
    for s in (1, -1):                                                                             # open coat panels
        b.box((0.86 * s, -0.02, 2.6), (0.34, 1.1, 2.9), coat, "Torso", bevel=0.05)
        b.box((0.98 * s, 0.45, 1.3), (0.5, 0.16, 1.8), coat, "Torso", bevel=0.05, rot=(-0.06, 0, 0))
    b.box((0, 0.5, 1.6), (2.04, 0.14, 2.4), coat, "Torso", bevel=0.05, rot=(-0.08, 0, 0))       # coat tail
    b.box((0, 0.58, 0.45), (2.06, 0.16, 0.12), gold, "Torso", bevel=0.02)
    rnd = random.Random(3)
    for k in range(26):                                                                           # crystal shards on the coat
        x, z = rnd.uniform(-0.95, 0.95), rnd.uniform(0.6, 3.6)
        m = cry if k % 3 else cry2
        b.cyl((x, 0.62 + (3.6 - z) * 0.05, z), 0.09, 0.4 + rnd.random() * 0.4, m, "Torso", radius2=0.0, seg=5,
              rot=(-1.2 - rnd.random() * 0.6, rnd.uniform(-0.4, 0.4), 0))
    for k in range(9):                                                                            # tall crystal collar
        a = math.pi * (0.15 + 0.7 * k / 8)
        x, y = math.cos(a) * 0.62, math.sin(a) * 0.45 + 0.08
        b.cyl((x, y, 4.3), 0.1, 0.9 + 0.3 * math.sin(a), cry if k % 2 else cry2, "Torso", radius2=0.0, seg=5,
              rot=(-0.35 * math.sin(a) - 0.1, 0.35 * math.cos(a), 0))
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.12), (1.0, 1.0, 1.76), coat, bone, bevel=0.08)
        b.sphere((x + 0.1 * side, 0, 3.85), 0.68, gold, bone, scale=(1.0, 0.9, 0.6), seg=20)    # pauldrons
        b.cyl((x + 0.3 * side, 0, 4.25), 0.1, 0.5, cry, bone, radius2=0.0, seg=5, rot=(0, 0.5 * side, 0))
        b.box((x, 0, 2.4), (1.08, 1.08, 0.7), gold, bone, bevel=0.08)                            # gauntlets
        b.box((x, 0, 2.12), (0.96, 0.96, 0.3), coat_dk, bone, bevel=0.06)
    legs(b, coat_dk, boot, boot_h=1.1, cuff=gold)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.12, 5.0), 0.72, hair, "Head", scale=(1.0, 1.1, 0.55), seg=24, cut_below=-0.15)
    b.box((0, 0.5, 4.7), (1.3, 0.35, 0.9), hair, "Head", bevel=0.18)
    b.cyl((0, 0, 5.18), 0.74, 0.1, gold, "Head", seg=36)                                       # circlet
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.35
        b.cyl((math.cos(a) * 0.74, math.sin(a) * 0.74, 5.42), 0.08, 0.5 - abs(k - 2) * 0.1, cry, "Head", radius2=0.0, seg=5)
    b.to_object("Baron", rig)
    L.export_glb(os.path.join(OUT, "baron.glb"))


def mguard():
    """A mine guard: dark iron helmet with a crystal lamp, iron chest plate over a grey tunic, purple sash (Baron's colour)."""
    L.reset()
    rig = L.make_rig("MGuardRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#d2a07a", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    iron = L.mat("metal_iron", "#4a4c54", 0.4, 1.0)
    iron_dk = L.mat("metal_irondark", "#2a2b30", 0.45, 1.0)
    tunic = L.mat("cloth_grey", "#5a5a62", 0.85)
    sash = L.mat("cloth_violet", "#5a2a8a", 0.7)
    boot = L.mat("leather_black", "#1a1414", 0.45)
    cry = L.mat("glow_crystal", "#c98cff", 0.1, 0.0, 2.5)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), tunic, "Torso", bevel=0.08)
    b.box((0, 0, 3.15), (2.08, 1.08, 1.6), iron, "Torso", bevel=0.1)
    for z in (2.6, 3.0, 3.4):
        b.box((0, -0.55, z), (1.6, 0.03, 0.05), iron_dk, "Torso", bevel=0.01)
    b.box((0, 0, 2.2), (2.08, 1.1, 0.3), sash, "Torso", bevel=0.04)
    arms(b, tunic, iron, skin)
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        b.sphere((1.55 * side, 0, 3.85), 0.62, iron, bone, scale=(1.0, 0.9, 0.55), seg=18)
    legs(b, tunic, boot, boot_h=0.9, cuff=iron)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.02, 5.0), 0.76, iron, "Head", scale=(1.0, 1.04, 0.85), seg=30, cut_below=0.0)
    b.cyl((0, 0, 5.02), 0.8, 0.12, iron_dk, "Head", seg=36)
    b.box((0, 0, 5.55), (0.16, 1.5, 0.3), iron_dk, "Head", bevel=0.05)                         # crest
    b.cyl((0, -0.78, 5.25), 0.14, 0.4, cry, "Head", radius2=0.0, seg=5, rot=(1.2, 0, 0))
    b.to_object("MGuard", rig)
    L.export_glb(os.path.join(OUT, "mguard.glb"))


def villager():
    """A miner of Glimmer Hollow, tinted per person in Three.js (cloth_shirt, cloth_apron, canvas_pants, plastic_hat, hair_dark, skin)."""
    L.reset()
    rig = L.make_rig("VillagerRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e9bf98", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    shirt = L.mat("cloth_shirt", "#7a6a5a", 0.85)
    apron = L.mat("cloth_apron", "#5a4030", 0.85)
    pants = L.mat("canvas_pants", "#4a5a7a", 0.9)
    boot = L.mat("leather_boot", "#3a2418", 0.5)
    belt = L.mat("leather_black", "#22191a", 0.5)
    hat = L.mat("plastic_hat", "#d8a020", 0.4)
    band = L.mat("leather_band", "#2a1a10", 0.5)
    rim = L.mat("metal_rim", "#8a8a90", 0.3, 1.0)
    lamp = L.mat("glow_lamp", "#fff0c0", 0.2, 0.0, 4.0)
    hair = L.mat("hair_dark", "#3a2316", 0.45)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), shirt, "Torso", bevel=0.08)
    b.box((0, -0.03, 2.6), (1.7, 1.04, 1.7), apron, "Torso", bevel=0.06)
    b.box((0, 0, 2.15), (2.05, 1.06, 0.24), belt, "Torso", bevel=0.04)
    arms(b, shirt, None, skin)
    legs(b, pants, boot, boot_h=0.6)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    for s in (1, -1):
        b.sphere((0.64 * s, 0.1, 4.85), 0.2, hair, "Head", scale=(0.6, 1.1, 1.0), seg=10)
    b.box((0, 0.5, 4.75), (1.2, 0.3, 0.7), hair, "Head", bevel=0.15)
    helmet(b, hat, band, rim, lamp)
    b.to_object("Villager", rig)
    L.export_glb(os.path.join(OUT, "villager.glb"))


def golem():
    """A crystal golem (the Baron's guard): rough stone blocks, glowing crystal eyes, crystals growing out of its back
    and shoulders, heavy boulder fists. Scaled up about 2.8x in Three.js."""
    L.reset()
    rig = L.make_rig("GolemRig")
    b = L.Builder(L.BONES)
    st = L.mat("rock_golem", "#8a8296", 0.9)
    st2 = L.mat("rock_golemdark", "#5e5868", 0.9)
    moss = L.mat("rock_moss", "#4a6a5a", 0.95)
    eye = L.mat("glow_eye", "#9fe8ff", 0.1, 0.0, 5.0)
    cry = L.mat("glow_crystal", "#c98cff", 0.1, 0.0, 2.6)
    cry2 = L.mat("glow_crystalblue", "#7fd8ff", 0.1, 0.0, 2.4)
    rnd = random.Random(7)
    b.box((0, 0, 3.0), (2.3, 1.3, 2.1), st, "Torso", bevel=0.22)
    b.box((0, -0.1, 2.2), (2.0, 1.25, 0.6), st2, "Torso", bevel=0.18)
    for k in range(9):                                                    # chips and plates on the chest
        x, z = rnd.uniform(-0.9, 0.9), rnd.uniform(2.3, 3.8)
        b.box((x, -0.62, z), (rnd.uniform(0.3, 0.6), 0.14, rnd.uniform(0.25, 0.5)), st2 if k % 2 else st, "Torso", bevel=0.06,
              rot=(0, rnd.uniform(-0.3, 0.3), rnd.uniform(-0.4, 0.4)))
    b.box((0.5, -0.6, 3.6), (0.7, 0.1, 0.3), moss, "Torso", bevel=0.05)
    for k in range(14):                                                   # crystals growing out of the back
        x, z = rnd.uniform(-0.9, 0.9), rnd.uniform(2.3, 4.1)
        ln = rnd.uniform(0.6, 1.5)
        b.cyl((x, 0.6 + ln * 0.3, z), rnd.uniform(0.14, 0.26), ln, cry if k % 3 else cry2, "Torso", radius2=0.0, seg=6,
              rot=(-1.1 - rnd.uniform(0, 0.5), rnd.uniform(-0.5, 0.5), 0))
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.65 * side
        b.sphere((x, 0, 3.8), 0.78, st2, bone, scale=(1.0, 0.95, 0.75), seg=12)       # boulder shoulder
        b.box((x, 0, 3.05), (1.1, 1.1, 1.4), st, bone, bevel=0.2)
        b.box((x, 0, 2.05), (1.35, 1.3, 0.95), st2, bone, bevel=0.25)                  # big fist
        for k in range(3):
            b.cyl((x + side * 0.4, rnd.uniform(-0.2, 0.3), 3.9 + k * 0.1), 0.13, 0.7 + k * 0.2, cry if k % 2 else cry2, bone, radius2=0.0, seg=6,
                  rot=(rnd.uniform(-0.3, 0.3), side * (0.5 + k * 0.2), 0))
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.55 * side
        b.box((x, 0, 1.2), (1.05, 1.1, 1.7), st, bone, bevel=0.18)
        b.box((x, -0.08, 0.28), (1.2, 1.35, 0.56), st2, bone, bevel=0.15)
    b.box((0, -0.02, 4.75), (1.3, 1.15, 1.2), st, "Head", bevel=0.22)
    b.box((0, -0.25, 5.2), (1.45, 0.9, 0.3), st2, "Head", bevel=0.1)                    # heavy brow
    for s in (1, -1):
        b.box((0.3 * s, -0.6, 4.85), (0.3, 0.06, 0.16), eye, "Head", bevel=0.03)
    b.box((0, -0.6, 4.45), (0.6, 0.05, 0.08), st2, "Head", bevel=0.02)                  # mouth slit
    for k in range(4):
        b.cyl((rnd.uniform(-0.4, 0.4), 0.1, 5.35), 0.12, 0.6 + k * 0.15, cry, "Head", radius2=0.0, seg=6, rot=(-0.4 + k * 0.1, rnd.uniform(-0.6, 0.6), 0))
    b.to_object("Golem", rig)
    L.export_glb(os.path.join(OUT, "golem.glb"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["miner", "nib", "baron", "mguard", "villager"]:
        globals()[w]()
    print("crystal characters exported")
