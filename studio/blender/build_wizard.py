"""Characters for "The Wand Nobody Wanted": the hero (wiz), Pip, Draven, Headmaster Grimvale, the ice girl, the fire kid
and a plain student (recoloured in Three.js for the crowds).

Run: .venv/bin/python blender/build_wizard.py [wiz pip draven grimvale icegirl firekid student]  -> assets/<name>.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X. Wands, the stick and the staff are added in Three.js.
Spellhollow Academy robes: long robes split per leg (so walking works), a sash belt with a brass buckle, a hood
folded on the back, wide sleeves with a lighter cuff.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def robe(b, cloth, dark, trim, belt, buckle, skin, shoe, star=None, w=2.0):
    """Robe torso with a V neck, crossed front trim, sash belt, hood on the back, wide sleeves; long robe legs."""
    b.box((0, 0, 3.0), (w, 1.0, 2.0), cloth, "Torso", bevel=0.08)
    b.box((0, -0.5, 3.62), (0.5, 0.05, 0.7), dark, "Torso", bevel=0.02)                          # V neck shadow
    for s in (1, -1):
        b.box((0.2 * s, -0.53, 3.2), (0.16, 0.05, 1.6), trim, "Torso", bevel=0.02, rot=(0, -0.28 * s, 0))   # front trim
    b.box((0, 0, 2.3), (w + 0.06, 1.06, 0.26), belt, "Torso", bevel=0.03)                     # sash belt
    b.box((0, -0.55, 2.3), (0.3, 0.06, 0.3), buckle, "Torso", bevel=0.03)
    b.box((-0.45, -0.52, 2.0), (0.18, 0.05, 0.45), belt, "Torso", bevel=0.02, rot=(0, 0.15, 0))  # sash tail
    b.sphere((0, 0.6, 3.75), 0.62, dark, "Torso", scale=(1.25, 0.45, 0.6), seg=18)               # hood on the back
    b.sphere((0, 0.72, 3.62), 0.4, trim, "Torso", scale=(1.2, 0.3, 0.5), seg=14)
    if star:
        b.cyl((0.55, -0.53, 3.35), 0.16, 0.04, star, "Torso", rot=(1.5708, 0, 0), seg=5)       # crest (a star)
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = (w / 2 + 0.5) * side
        b.box((x, 0, 3.15), (1.0, 1.0, 1.72), cloth, bone, bevel=0.08)
        b.box((x, 0, 2.38), (1.16, 1.16, 0.26), trim, bone, bevel=0.05)                        # wide cuff
        b.box((x, 0, 2.08), (0.9, 0.9, 0.3), skin, bone, bevel=0.08)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.2), (1.06, 1.06, 1.64), cloth, bone, bevel=0.05)                        # robe panel
        b.box((x, 0, 0.42), (1.1, 1.1, 0.14), trim, bone, bevel=0.03)                          # hem trim
        b.box((x, -0.06, 0.17), (0.9, 1.1, 0.34), shoe, bone, bevel=0.08)


def tufts(b, hair, rnd, n, z, r0=0.2, r1=0.6, size=0.22):
    for k in range(n):
        a = math.radians(rnd.uniform(0, 360))
        r = rnd.uniform(r0, r1)
        b.sphere((math.cos(a) * r, math.sin(a) * r + 0.06, z + rnd.uniform(-0.05, 0.08)), size, hair, "Head",
                 scale=(0.8, 0.8, 0.9), seg=10, rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0))


def wiz():
    """The hero: messy chestnut hair, a worn midnight-blue apprentice robe with a patched elbow, brown sash."""
    L.reset()
    rig = L.make_rig("WizRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f0c8a0", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    cloth = L.mat("knit_robeblue", "#2c3a6a", 0.85)
    dark = L.mat("knit_robebluedark", "#1c2446", 0.85)
    trim = L.mat("cloth_trimsilver", "#9aa6c8", 0.7)
    belt = L.mat("leather_sash", "#6a4422", 0.6)
    buckle = L.mat("metal_buckle", "#d4a640", 0.35, 1.0)
    patch = L.mat("cloth_patch", "#7a5a3a", 0.9)
    shoe = L.mat("leather_boot", "#3a2416", 0.4)
    hair = L.mat("hair_chestnut", "#6a3a1c", 0.45)
    robe(b, cloth, dark, trim, belt, buckle, skin, shoe)
    b.box((-1.5, -0.51, 3.0), (0.45, 0.04, 0.45), patch, "RightArm", bevel=0.02)                 # patched sleeve
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(3)
    b.sphere((0, 0.06, 5.12), 0.7, hair, "Head", scale=(1.0, 1.0, 0.62), seg=28, cut_below=0.0)
    tufts(b, hair, rnd, 16, 5.42)
    for x in (-0.42, -0.14, 0.14, 0.42):
        b.sphere((x, -0.6, 5.12), 0.17, hair, "Head", scale=(1.0, 0.5, 0.9), seg=10, rot=(0, 0.5 * x, 0))
    for s in (1, -1):
        b.sphere((0.66 * s, 0.0, 4.92), 0.16, hair, "Head", scale=(0.5, 0.9, 1.3), seg=10)
    b.to_object("Wiz", rig)
    L.export_glb(os.path.join(OUT, "wiz.glb"))


def pip():
    """Pip, the best friend: bright orange curly hair in two puffs, a teal robe with gold trim, freckles in the decal."""
    L.reset()
    rig = L.make_rig("PipRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f4d0b0", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    cloth = L.mat("knit_robeteal", "#1f7a78", 0.85)
    dark = L.mat("knit_robetealdark", "#135250", 0.85)
    trim = L.mat("cloth_trimgold", "#e0b448", 0.6)
    belt = L.mat("leather_sashpip", "#5a2a1a", 0.6)
    buckle = L.mat("metal_buckle", "#d4a640", 0.35, 1.0)
    shoe = L.mat("leather_boot", "#3a2416", 0.4)
    hair = L.mat("hair_orange", "#e0621c", 0.45)
    star = L.mat("metal_star", "#f0d070", 0.3, 1.0)
    robe(b, cloth, dark, trim, belt, buckle, skin, shoe, star=star)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(7)
    b.sphere((0, 0.06, 5.1), 0.71, hair, "Head", scale=(1.0, 1.0, 0.64), seg=28, cut_below=0.0)
    tufts(b, hair, rnd, 14, 5.4, size=0.2)
    for x in (-0.44, -0.15, 0.15, 0.44):
        b.sphere((x, -0.6, 5.12), 0.16, hair, "Head", scale=(1.0, 0.5, 0.8), seg=10)
    for s in (1, -1):
        b.sphere((0.68 * s, 0.1, 5.35), 0.34, hair, "Head", seg=16)                              # two puffs
        for k in range(6):
            a = k * 1.05
            b.sphere((0.68 * s + math.cos(a) * 0.26, 0.1 + math.sin(a) * 0.26, 5.35 + math.sin(a * 2) * 0.12), 0.15, hair, "Head", seg=8)
        b.sphere((0.64 * s, 0.0, 4.85), 0.17, hair, "Head", scale=(0.5, 0.9, 1.3), seg=10)
    b.to_object("Pip", rig)
    L.export_glb(os.path.join(OUT, "pip.glb"))


def draven():
    """Draven, the Headmaster's favourite: slick black hair with a tall swept quiff, black robe with blood-red trim."""
    L.reset()
    rig = L.make_rig("DravenRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e6c6ac", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    cloth = L.mat("knit_robeblack", "#16141c", 0.8)
    dark = L.mat("knit_robeblackdark", "#0a090e", 0.8)
    trim = L.mat("cloth_trimred", "#a8142a", 0.6)
    belt = L.mat("leather_sashred", "#5a0a14", 0.5)
    buckle = L.mat("metal_silver", "#c8ccd8", 0.25, 1.0)
    shoe = L.mat("leather_shoe", "#0c0a0c", 0.3)
    hair = L.mat("hair_black", "#141218", 0.35)
    gem = L.mat("glow_redgem", "#ff2030", 0.2, 0.0, 3.0)
    robe(b, cloth, dark, trim, belt, buckle, skin, shoe)
    b.box((0.55, -0.53, 3.4), (0.22, 0.05, 0.22), gem, "Torso", bevel=0.04, rot=(0, 0.785, 0))  # red gem pin
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.1, 5.12), 0.69, hair, "Head", scale=(1.0, 1.05, 0.55), seg=28, cut_below=0.0)
    b.sphere((0.05, -0.3, 5.5), 0.36, hair, "Head", scale=(1.3, 1.2, 0.8), seg=18, rot=(0.5, 0, 0))   # quiff
    b.sphere((0.15, -0.5, 5.62), 0.22, hair, "Head", scale=(1.2, 1.1, 0.7), seg=14, rot=(0.7, 0, 0))
    for s in (1, -1):
        b.sphere((0.65 * s, 0.1, 4.95), 0.14, hair, "Head", scale=(0.5, 1.1, 1.3), seg=10)
    b.to_object("Draven", rig)
    L.export_glb(os.path.join(OUT, "draven.glb"))


def grimvale():
    """Headmaster Grimvale: tall (scaled up in Three.js), deep plum robe with gold stars, high collar, long grey beard,
    a tall crooked pointed hat with a gold band, a red gem amulet."""
    L.reset()
    rig = L.make_rig("GrimvaleRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#d8c2b0", 0.6)
    face = L.mat("face", "#ffffff", 0.6)
    cloth = L.mat("knit_robeplum", "#3a1440", 0.8)
    dark = L.mat("knit_robeplumdark", "#220a28", 0.8)
    trim = L.mat("cloth_trimgold", "#d8a83c", 0.55)
    belt = L.mat("leather_sashblack", "#120a12", 0.5)
    buckle = L.mat("metal_buckle", "#d4a640", 0.35, 1.0)
    shoe = L.mat("leather_shoe", "#0c0a0c", 0.3)
    beard = L.mat("hair_grey", "#b4b0b8", 0.5)
    star = L.mat("metal_star", "#f0d070", 0.3, 1.0)
    gem = L.mat("glow_redgem", "#ff2030", 0.2, 0.0, 3.0)
    robe(b, cloth, dark, trim, belt, buckle, skin, shoe, w=2.1)
    rnd = random.Random(11)
    for k in range(9):                                                                              # gold stars
        bone = ("Torso", "LeftLeg", "RightLeg", "LeftArm", "RightArm")[k % 5]
        x = {"Torso": rnd.uniform(-0.8, 0.8), "LeftLeg": 0.5, "RightLeg": -0.5, "LeftArm": 1.55, "RightArm": -1.55}[bone]
        z = {"Torso": rnd.uniform(2.6, 3.7), "LeftLeg": rnd.uniform(0.7, 1.7), "RightLeg": rnd.uniform(0.7, 1.7),
             "LeftArm": rnd.uniform(2.7, 3.6), "RightArm": rnd.uniform(2.7, 3.6)}[bone]
        b.cyl((x + (0.25 if bone == "Torso" and abs(x) < 0.3 else 0), -0.56, z), 0.1, 0.03, star, bone, rot=(1.5708, 0, 0), seg=5)
    for s in (1, -1):                                                                               # high collar
        b.box((0.62 * s, -0.2, 4.15), (0.7, 0.12, 0.7), dark, "Torso", bevel=0.04, rot=(0.25, 0, 0.35 * s))
    b.cyl((0, -0.56, 3.55), 0.17, 0.08, buckle, "Torso", rot=(1.5708, 0, 0), seg=16)                # amulet
    b.cyl((0, -0.6, 3.55), 0.11, 0.06, gem, "Torso", rot=(1.5708, 0, 0), seg=12)
    b.head((0, 0, 4.66), 0.62, 1.34, skin, face)
    b.sphere((0, -0.42, 4.05), 0.56, beard, "Head", scale=(1.15, 0.6, 1.0), seg=20)                   # long beard
    b.sphere((0, -0.56, 3.55), 0.4, beard, "Head", scale=(1.0, 0.7, 1.4), seg=16)
    b.sphere((0, -0.6, 3.0), 0.26, beard, "Head", scale=(1.0, 0.7, 1.5), seg=14)
    b.sphere((0, -0.6, 2.6), 0.14, beard, "Head", scale=(1.0, 0.7, 1.4), seg=12)
    for s in (1, -1):
        b.sphere((0.6 * s, 0.05, 4.8), 0.2, beard, "Head", scale=(0.6, 1.1, 1.4), seg=12)
        b.sphere((0.2 * s, -0.66, 4.36), 0.14, beard, "Head", scale=(1.5, 0.6, 0.55), seg=12)
        b.box((0.25 * s, -0.66, 5.08), (0.3, 0.08, 0.08), beard, "Head", bevel=0.03, rot=(0, -0.35 * s, 0))  # angry brows
    b.cyl((0, 0.0, 5.42), 1.15, 0.1, cloth, "Head", seg=32)                                          # hat brim
    b.cyl((0, 0.0, 5.62), 0.66, 0.32, trim, "Head", radius2=0.6, seg=28)                             # gold band
    b.cyl((0, 0.05, 6.15), 0.62, 0.8, cloth, "Head", radius2=0.36, seg=24)                           # hat cone
    b.cyl((0, 0.18, 6.85), 0.36, 0.7, cloth, "Head", radius2=0.16, seg=20, rot=(-0.35, 0, 0))       # crooked tip
    b.cyl((0, 0.42, 7.3), 0.16, 0.4, cloth, "Head", radius2=0.02, seg=16, rot=(-0.9, 0, 0))
    b.cyl((0.0, -0.58, 5.62), 0.1, 0.03, star, "Head", rot=(1.5708, 0, 0), seg=5)
    b.to_object("Grimvale", rig)
    L.export_glb(os.path.join(OUT, "grimvale.glb"))


def icegirl():
    """The girl with red braids (gets the ice wand): two long red braids, a pale blue robe with white trim."""
    L.reset()
    rig = L.make_rig("IceRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f2cfb4", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    cloth = L.mat("knit_robeice", "#5a8ac8", 0.85)
    dark = L.mat("knit_robeicedark", "#3a6098", 0.85)
    trim = L.mat("cloth_trimwhite", "#eef4fa", 0.7)
    belt = L.mat("leather_sashice", "#2a3a68", 0.6)
    buckle = L.mat("metal_silver", "#c8ccd8", 0.25, 1.0)
    shoe = L.mat("leather_boot", "#3a2416", 0.4)
    hair = L.mat("hair_red", "#b8301c", 0.45)
    robe(b, cloth, dark, trim, belt, buckle, skin, shoe)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.05, 5.1), 0.71, hair, "Head", scale=(1.0, 1.0, 0.64), seg=28, cut_below=0.0)
    b.box((0, -0.05, 5.5), (0.06, 1.3, 0.1), trim, "Head", bevel=0.02)                              # parting
    for x in (-0.4, -0.13, 0.13, 0.4):
        b.sphere((x, -0.6, 5.12), 0.17, hair, "Head", scale=(1.0, 0.5, 0.8), seg=10, rot=(0, 0.4, 0))
    for s in (1, -1):
        for k in range(6):                                                                           # braids
            b.sphere((0.72 * s, 0.0, 4.75 - k * 0.3), 0.17 - k * 0.012, hair, "Head", scale=(1.0, 1.0, 1.15), seg=10)
        b.sphere((0.72 * s, 0.0, 2.95), 0.1, trim, "Head", seg=8)                                   # ties
    b.to_object("IceGirl", rig)
    L.export_glb(os.path.join(OUT, "icegirl.glb"))


def firekid():
    """The tiny kid with the giant fire wand (scaled down in Three.js): spiky blond hair, a red robe with orange trim."""
    L.reset()
    rig = L.make_rig("FireRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#c88c64", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    cloth = L.mat("knit_robered", "#a8281c", 0.85)
    dark = L.mat("knit_robereddark", "#701a12", 0.85)
    trim = L.mat("cloth_trimorange", "#ff9a2a", 0.6)
    belt = L.mat("leather_sashfire", "#3a1a10", 0.6)
    buckle = L.mat("metal_buckle", "#d4a640", 0.35, 1.0)
    shoe = L.mat("leather_boot", "#3a2416", 0.4)
    hair = L.mat("hair_blond", "#e8c040", 0.45)
    robe(b, cloth, dark, trim, belt, buckle, skin, shoe)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.06, 5.12), 0.7, hair, "Head", scale=(1.0, 1.0, 0.6), seg=28, cut_below=0.0)
    rnd = random.Random(5)
    for k in range(12):                                                                              # spikes
        a = k * 0.52
        r = 0.42 if k % 2 else 0.2
        b.cyl((math.cos(a) * r, math.sin(a) * r + 0.06, 5.55), 0.16, 0.5, hair, "Head", radius2=0.02, seg=8,
              rot=(rnd.uniform(-0.4, 0.4) + math.sin(a) * 0.5, -math.cos(a) * 0.5, 0))
    b.to_object("FireKid", rig)
    L.export_glb(os.path.join(OUT, "firekid.glb"))


def student():
    """A plain student for crowds (recoloured per clone in Three.js): grey-violet robe, short brown hair."""
    L.reset()
    rig = L.make_rig("StudentRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e0b090", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    cloth = L.mat("knit_robe", "#5a4a7a", 0.85)
    dark = L.mat("knit_robedark", "#3a2e52", 0.85)
    trim = L.mat("cloth_trim", "#c8b070", 0.7)
    belt = L.mat("leather_sash", "#4a2a1a", 0.6)
    buckle = L.mat("metal_buckle", "#d4a640", 0.35, 1.0)
    shoe = L.mat("leather_boot", "#2a1a10", 0.4)
    hair = L.mat("hair_brown", "#3a2414", 0.45)
    robe(b, cloth, dark, trim, belt, buckle, skin, shoe)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.08, 5.08), 0.69, hair, "Head", scale=(1.0, 1.0, 0.58), seg=24, cut_below=0.0)
    for x in (-0.4, -0.13, 0.13, 0.4):
        b.sphere((x, -0.6, 5.1), 0.16, hair, "Head", scale=(1.0, 0.5, 0.8), seg=10)
    b.to_object("Student", rig)
    L.export_glb(os.path.join(OUT, "student.glb"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["wiz", "pip", "draven", "grimvale", "icegirl", "firekid", "student"]:
        globals()[w]()
    print("wizard characters exported")
