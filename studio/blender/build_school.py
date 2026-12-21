"""Characters for "The Perfect Test": the new kid (hero), Maya, Principal Grimsby, a bearded old student, the hall monitor.

Run: .venv/bin/python blender/build_school.py [kid maya grimsby oldkid monitor]  -> assets/<name>.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X. Pencils, papers and the answer key are added in Three.js.
Greystone Academy uniform: charcoal-grey blazer with a crest, white shirt collar, red-and-gold tie.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def legs(b, pants, shoe, shoe_h=0.34, sock=None):
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.17), (1.0, 1.0, 1.68), pants, bone, bevel=0.06)
        if sock:
            b.box((x, 0, 0.62), (1.02, 1.02, 0.5), sock, bone, bevel=0.05)
        b.box((x, -0.06, shoe_h / 2), (1.04, 1.16, shoe_h), shoe, bone, bevel=0.08)


def uniform(b, blazer, blazer_dk, shirt, tie, tie2, crest, skin, cuffs=True):
    """Blazer torso with lapels, a shirt V, a striped tie, a crest on the chest pocket, and blazer sleeves."""
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), blazer, "Torso", bevel=0.08)
    b.box((0, -0.5, 3.55), (0.62, 0.05, 0.85), shirt, "Torso", bevel=0.02)                   # shirt V
    b.box((0, -0.53, 3.35), (0.2, 0.05, 1.0), tie, "Torso", bevel=0.02)                       # tie
    for z in (3.6, 3.25, 2.9):
        b.box((0, -0.555, z), (0.21, 0.02, 0.07), tie2, "Torso", bevel=0.01)                  # tie stripes
    b.box((0, -0.53, 3.88), (0.28, 0.06, 0.16), tie, "Torso", bevel=0.03)                     # knot
    for s in (1, -1):
        b.box((0.36 * s, -0.53, 3.45), (0.16, 0.05, 0.95), blazer_dk, "Torso", bevel=0.02, rot=(0, 0.35 * s, 0))   # lapels
        b.box((0.26 * s, -0.52, 4.0), (0.3, 0.06, 0.12), shirt, "Torso", bevel=0.02, rot=(0, -0.5 * s, 0))        # collar points
    b.box((0.55, -0.53, 3.35), (0.42, 0.05, 0.08), blazer_dk, "Torso", bevel=0.01)            # chest pocket
    b.cyl((0.55, -0.55, 3.15), 0.14, 0.04, crest, "Torso", rot=(1.5708, 0, 0), seg=16)        # crest
    for z in (2.7, 2.3):
        b.cyl((0.0, -0.53, z), 0.06, 0.04, crest, "Torso", rot=(1.5708, 0, 0), seg=10)        # buttons
    b.box((0, 0, 2.08), (2.04, 1.04, 0.16), blazer_dk, "Torso", bevel=0.03)                   # hem
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.15), (1.0, 1.0, 1.72), blazer, bone, bevel=0.08)
        if cuffs:
            b.box((x, 0, 2.36), (1.04, 1.04, 0.14), blazer_dk, bone, bevel=0.03)
            b.box((x, 0, 2.24), (0.96, 0.96, 0.1), shirt, bone, bevel=0.03)
        b.box((x, 0, 2.06), (0.94, 0.94, 0.3), skin, bone, bevel=0.08)


def kid():
    """The hero: new student, messy chestnut hair, grey blazer, grey trousers, black school shoes."""
    L.reset()
    rig = L.make_rig("KidRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f0c8a0", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    blazer = L.mat("knit_blazer", "#4a4f5c", 0.85)
    blazer_dk = L.mat("knit_blazerdark", "#33363f", 0.85)
    shirt = L.mat("cloth_shirt", "#f4f4f0", 0.8)
    tie = L.mat("cloth_tie", "#b42630", 0.7)
    tie2 = L.mat("cloth_tiegold", "#e0b040", 0.6)
    crest = L.mat("metal_crest", "#d4a640", 0.35, 1.0)
    pants = L.mat("denim_grey", "#5a5e68", 0.85)
    shoe = L.mat("leather_shoe", "#1a1416", 0.35)
    hair = L.mat("hair_chestnut", "#6a3a1c", 0.45)
    uniform(b, blazer, blazer_dk, shirt, tie, tie2, crest, skin)
    legs(b, pants, shoe)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(3)
    b.sphere((0, 0.06, 5.12), 0.7, hair, "Head", scale=(1.0, 1.0, 0.62), seg=28, cut_below=0.0)
    for k in range(16):                                                                          # messy tufts
        a = math.radians(rnd.uniform(0, 360))
        r = rnd.uniform(0.2, 0.6)
        b.sphere((math.cos(a) * r, math.sin(a) * r + 0.06, 5.42 + rnd.uniform(-0.05, 0.08)), 0.22, hair, "Head",
                 scale=(0.8, 0.8, 0.9), seg=10, rot=(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0))
    for x in (-0.42, -0.14, 0.14, 0.42):                                                         # fringe
        b.sphere((x, -0.6, 5.12), 0.17, hair, "Head", scale=(1.0, 0.5, 0.9), seg=10, rot=(0, 0.5 * x, 0))
    for s in (1, -1):
        b.sphere((0.66 * s, 0.0, 4.92), 0.16, hair, "Head", scale=(0.5, 0.9, 1.3), seg=10)        # sideburns
    b.to_object("Kid", rig)
    L.export_glb(os.path.join(OUT, "kid.glb"))


def maya():
    """Maya: long black hair in a high ponytail with a red band, same blazer, plaid skirt, white knee socks."""
    L.reset()
    rig = L.make_rig("MayaRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#d8a47c", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    blazer = L.mat("knit_blazer", "#4a4f5c", 0.85)
    blazer_dk = L.mat("knit_blazerdark", "#33363f", 0.85)
    shirt = L.mat("cloth_shirt", "#f4f4f0", 0.8)
    tie = L.mat("cloth_tie", "#b42630", 0.7)
    tie2 = L.mat("cloth_tiegold", "#e0b040", 0.6)
    crest = L.mat("metal_crest", "#d4a640", 0.35, 1.0)
    skirt = L.mat("cloth_plaid", "#7a2a34", 0.85)
    skirt2 = L.mat("cloth_plaiddark", "#3a2230", 0.85)
    sock = L.mat("knit_sock", "#f0f0ea", 0.9)
    shoe = L.mat("leather_shoe", "#1a1416", 0.35)
    hair = L.mat("hair_black", "#1c1418", 0.4)
    band = L.mat("plastic_band", "#d02a3a", 0.35)
    uniform(b, blazer, blazer_dk, shirt, tie, tie2, crest, skin)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.6), (1.08, 1.08, 0.8), skirt, bone, bevel=0.05)                         # skirt panels
        for k in range(3):
            b.box((x, -0.545, 1.35 + k * 0.25), (1.06, 0.02, 0.05), skirt2, bone, bevel=0.01)   # plaid lines
        b.box((x + 0.2 * side, -0.545, 1.6), (0.05, 0.02, 0.78), skirt2, bone, bevel=0.01)
        b.box((x, 0, 0.98), (0.92, 0.92, 0.6), skin, bone, bevel=0.06)
        b.box((x, 0, 0.5), (0.98, 0.98, 0.5), sock, bone, bevel=0.05)
        b.box((x, -0.06, 0.17), (1.04, 1.16, 0.34), shoe, bone, bevel=0.08)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.05, 5.1), 0.71, hair, "Head", scale=(1.0, 1.0, 0.66), seg=28, cut_below=0.0)
    for x in (-0.44, -0.16, 0.16, 0.44):                                                         # side-swept fringe
        b.sphere((x, -0.6, 5.1 + 0.08 * x), 0.17, hair, "Head", scale=(1.0, 0.5, 0.9), seg=10, rot=(0, 0.6, 0))
    for s in (1, -1):
        b.sphere((0.66 * s, 0.05, 4.75), 0.2, hair, "Head", scale=(0.5, 1.0, 2.0), seg=12)        # side locks
    b.cyl((0, 0.55, 5.45), 0.16, 0.18, band, "Head", rot=(1.2, 0, 0), seg=14)                   # hair band
    b.sphere((0, 0.78, 5.2), 0.26, hair, "Head", scale=(0.9, 0.9, 1.6), seg=14)                  # ponytail
    b.sphere((0, 0.86, 4.7), 0.2, hair, "Head", scale=(0.9, 0.9, 1.7), seg=14)
    b.sphere((0, 0.84, 4.3), 0.13, hair, "Head", scale=(0.9, 0.9, 1.6), seg=12)
    b.to_object("Maya", rig)
    L.export_glb(os.path.join(OUT, "maya.glb"))


def grimsby():
    """Principal Grimsby: tall and thin (scaled up in Three.js), black three-piece suit, red pen in the breast pocket,
    a tiny brass badge, slicked grey hair, round glasses, a long pale face."""
    L.reset()
    rig = L.make_rig("GrimsbyRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#d6c4b4", 0.6)
    face = L.mat("face", "#ffffff", 0.6)
    suit = L.mat("cloth_suit", "#1a1b22", 0.75)
    suit_dk = L.mat("cloth_suitdark", "#0e0f14", 0.75)
    vest = L.mat("cloth_vest", "#3a1c24", 0.75)
    shirt = L.mat("cloth_shirt", "#ecebe4", 0.8)
    tie = L.mat("cloth_tie", "#141418", 0.6)
    pen = L.mat("plastic_redpen", "#e0141c", 0.3)
    brass = L.mat("metal_brass", "#c89a44", 0.3, 1.0)
    glass = L.mat("metal_rim", "#c0c4cc", 0.25, 1.0)
    shoe = L.mat("leather_shoe", "#0c0a0c", 0.25)
    hair = L.mat("hair_grey", "#9a9aa2", 0.35)
    b.box((0, 0, 3.0), (1.8, 0.92, 2.0), suit, "Torso", bevel=0.08)
    b.box((0, -0.46, 3.3), (0.7, 0.05, 1.3), vest, "Torso", bevel=0.02)                        # waistcoat
    b.box((0, -0.49, 3.72), (0.36, 0.05, 0.5), shirt, "Torso", bevel=0.02)
    b.box((0, -0.51, 3.5), (0.14, 0.05, 0.85), tie, "Torso", bevel=0.02)
    for s in (1, -1):
        b.box((0.4 * s, -0.48, 3.35), (0.2, 0.05, 1.2), suit_dk, "Torso", bevel=0.02, rot=(0, 0.3 * s, 0))
    for z in (3.2, 2.95, 2.7):
        b.cyl((0.0, -0.5, z), 0.05, 0.04, brass, "Torso", rot=(1.5708, 0, 0), seg=10)
    b.box((-0.55, -0.48, 3.4), (0.42, 0.05, 0.08), suit_dk, "Torso", bevel=0.01)              # breast pocket (his right)
    b.cyl((-0.48, -0.5, 3.6), 0.045, 0.5, pen, "Torso", seg=10)                                # the red pen
    b.cyl((-0.48, -0.5, 3.88), 0.05, 0.08, brass, "Torso", seg=10)
    b.box((0.55, -0.49, 3.3), (0.26, 0.04, 0.16), brass, "Torso", bevel=0.02)                  # the tiny badge
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.4 * side
        b.box((x, 0, 3.15), (0.86, 0.9, 1.75), suit, bone, bevel=0.08)
        b.box((x, 0, 2.28), (0.8, 0.8, 0.1), shirt, bone, bevel=0.03)
        b.box((x, 0, 2.06), (0.78, 0.78, 0.3), skin, bone, bevel=0.08)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.45 * side
        b.box((x, 0, 1.17), (0.86, 0.9, 1.68), suit, bone, bevel=0.06)
        b.box((x, -0.1, 0.15), (0.9, 1.2, 0.3), shoe, bone, bevel=0.08)
    b.head((0, 0, 4.66), 0.62, 1.34, skin, face)
    b.sphere((0, 0.08, 5.2), 0.66, hair, "Head", scale=(1.0, 1.05, 0.5), seg=28, cut_below=0.0)  # slicked back
    b.box((0, 0.1, 5.38), (0.08, 1.2, 0.12), hair, "Head", bevel=0.03)                          # parting ridge
    for s in (1, -1):
        b.sphere((0.64 * s, 0.1, 4.95), 0.15, hair, "Head", scale=(0.5, 1.1, 1.3), seg=10)
        b.cyl((0.24 * s, -0.66, 4.8), 0.2, 0.04, glass, "Head", rot=(1.5708, 0, 0), seg=20)   # round glasses
        b.box((0.52 * s, -0.4, 4.82), (0.04, 0.5, 0.04), glass, "Head", bevel=0.01)
    b.box((0, -0.68, 4.82), (0.12, 0.04, 0.04), glass, "Head", bevel=0.01)
    b.to_object("Grimsby", rig)
    L.export_glb(os.path.join(OUT, "grimsby.glb"))


def oldkid():
    """A student who has been here 60 years: the same tight blazer, a long white beard, bald on top, bushy eyebrows."""
    L.reset()
    rig = L.make_rig("OldKidRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e0b898", 0.6)
    face = L.mat("face", "#ffffff", 0.6)
    blazer = L.mat("knit_blazer", "#4a4f5c", 0.85)
    blazer_dk = L.mat("knit_blazerdark", "#33363f", 0.85)
    shirt = L.mat("cloth_shirt", "#e8e4d8", 0.8)
    tie = L.mat("cloth_tie", "#b42630", 0.7)
    tie2 = L.mat("cloth_tiegold", "#e0b040", 0.6)
    crest = L.mat("metal_crest", "#d4a640", 0.35, 1.0)
    pants = L.mat("denim_grey", "#5a5e68", 0.85)
    shoe = L.mat("leather_shoe", "#1a1416", 0.35)
    beard = L.mat("hair_white", "#d8d8dc", 0.5)
    uniform(b, blazer, blazer_dk, shirt, tie, tie2, crest, skin)
    legs(b, pants, shoe)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, -0.42, 4.05), 0.56, beard, "Head", scale=(1.15, 0.6, 1.0), seg=20)              # long beard
    b.sphere((0, -0.56, 3.6), 0.38, beard, "Head", scale=(1.0, 0.7, 1.3), seg=16)
    b.sphere((0, -0.6, 3.15), 0.24, beard, "Head", scale=(1.0, 0.7, 1.4), seg=14)
    for s in (1, -1):
        b.sphere((0.62 * s, 0.05, 4.75), 0.2, beard, "Head", scale=(0.6, 1.1, 1.4), seg=12)     # side hair
        b.sphere((0.2 * s, -0.68, 4.36), 0.14, beard, "Head", scale=(1.5, 0.6, 0.55), seg=12)   # moustache
    b.sphere((0, 0.45, 4.9), 0.3, beard, "Head", scale=(1.6, 0.6, 1.0), seg=12)                 # back fringe
    b.to_object("OldKid", rig)
    L.export_glb(os.path.join(OUT, "oldkid.glb"))


def monitor():
    """The hall monitor: navy jacket, orange safety sash, peaked cap, a big ring of keys on his belt."""
    L.reset()
    rig = L.make_rig("MonitorRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#c89878", 0.6)
    face = L.mat("face", "#ffffff", 0.6)
    jacket = L.mat("cloth_navy", "#1e2a44", 0.8)
    jacket_dk = L.mat("cloth_navydark", "#141c30", 0.8)
    sash = L.mat("plastic_sash", "#ff7a1a", 0.4)
    metal = L.mat("metal_keys", "#d0c8a0", 0.3, 1.0)
    pants = L.mat("cloth_trousers", "#22242c", 0.85)
    shoe = L.mat("leather_shoe", "#0c0a0c", 0.3)
    cap = L.mat("cloth_cap", "#1a2440", 0.7)
    hair = L.mat("hair_brown", "#3a2414", 0.45)
    b.box((0, 0, 3.0), (2.1, 1.05, 2.0), jacket, "Torso", bevel=0.08)
    b.box((0, -0.55, 3.0), (2.0, 0.06, 0.3), sash, "Torso", bevel=0.02, rot=(0, 0.75, 0))      # sash across the chest
    b.box((0, 0.55, 3.0), (2.0, 0.06, 0.3), sash, "Torso", bevel=0.02, rot=(0, -0.75, 0))
    b.box((0, 0, 2.2), (2.14, 1.1, 0.2), jacket_dk, "Torso", bevel=0.03)                       # belt
    b.cyl((-0.8, -0.56, 2.05), 0.22, 0.04, metal, "Torso", rot=(1.5708, 0, 0), seg=18)       # key ring
    for k in range(5):
        a = -0.9 + k * 0.45
        b.box((-0.8 + math.sin(a) * 0.22, -0.6, 1.85 - math.cos(a) * 0.08), (0.06, 0.03, 0.32), metal, "Torso", bevel=0.01, rot=(0, a, 0))
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.15), (1.04, 1.04, 1.72), jacket, bone, bevel=0.08)
        b.box((x, 0, 2.06), (0.94, 0.94, 0.3), skin, bone, bevel=0.08)
    legs(b, pants, shoe)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, 0.1, 5.0), 0.68, hair, "Head", scale=(1.0, 1.0, 0.5), seg=24, cut_below=0.0)
    b.cyl((0, 0.02, 5.32), 0.72, 0.34, cap, "Head", seg=32)
    b.box((0, -0.7, 5.16), (1.1, 0.5, 0.06), jacket_dk, "Head", bevel=0.02, rot=(-0.2, 0, 0))
    b.cyl((0, -0.73, 5.33), 0.12, 0.05, metal, "Head", rot=(1.5708, 0, 0), seg=14)
    b.to_object("Monitor", rig)
    L.export_glb(os.path.join(OUT, "monitor.glb"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["kid", "maya", "grimsby", "oldkid", "monitor"]:
        globals()[w]()
    print("school characters exported")
