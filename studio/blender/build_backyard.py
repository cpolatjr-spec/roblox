"""Characters for "Shrunk in the Backyard": the kid (hero), Mr. Grubbs (the smiling neighbour) and a tintable
neighbour for the people in the jars.

Run: .venv/bin/python blender/build_backyard.py [boy grubbs neighbour]  -> assets/<name>.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X. The spray bottle is a hand prop built in Three.js.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402
from build_pirates import legs, arms  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def boy():
    """The hero: red T-shirt with a white stripe, blue shorts, white sneakers, backwards blue cap, brown hair."""
    L.reset()
    rig = L.make_rig("BoyRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f0c8a0", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    red = L.mat("cloth_red", "#d83a32", 0.8)
    white = L.mat("cloth_white", "#f2efe8", 0.8)
    shorts = L.mat("denim_blue", "#3a5a9a", 0.9)
    shoe = L.mat("cloth_shoe", "#f4f4f4", 0.6)
    sole = L.mat("plastic_sole", "#e0503a", 0.5)
    cap = L.mat("cloth_cap", "#2a5ad0", 0.7)
    hair = L.mat("hair_brown", "#5a3420", 0.45)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), red, "Torso", bevel=0.08)
    b.box((0, 0, 3.05), (2.03, 1.03, 0.22), white, "Torso", bevel=0.03)                  # chest stripe
    b.box((0, -0.5, 3.93), (0.6, 0.04, 0.12), white, "Torso", bevel=0.02)               # collar
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.0), (0.96, 0.96, 2.0), skin, bone, bevel=0.08)
        b.box((x, 0, 3.6), (1.04, 1.04, 0.8), red, bone, bevel=0.08)
        b.box((x, 0, 3.24), (1.06, 1.06, 0.1), white, bone, bevel=0.03)
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.55), (1.0, 1.0, 0.95), shorts, bone, bevel=0.06)                  # shorts
        b.box((x, 0, 0.75), (0.94, 0.94, 0.7), skin, bone, bevel=0.06)                   # knees
        b.box((x, -0.06, 0.2), (1.04, 1.16, 0.4), shoe, bone, bevel=0.1)
        b.box((x, -0.06, 0.04), (1.08, 1.2, 0.09), sole, bone, bevel=0.03)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    for k, x in enumerate((-0.45, -0.18, 0.1, 0.38)):                                     # messy fringe
        b.sphere((x, -0.58, 5.08 - 0.04 * (k % 2)), 0.2, hair, "Head", scale=(1.0, 0.55, 0.75), seg=12, rot=(0, 0.4, 0))
    for s in (1, -1):
        b.sphere((0.66 * s, 0.05, 4.9), 0.22, hair, "Head", scale=(0.55, 1.1, 1.0), seg=10)
    b.sphere((0, 0.05, 5.2), 0.74, cap, "Head", scale=(1, 1, 0.62), seg=32, cut_below=0.0)  # cap dome
    b.box((0, 0.86, 5.18), (0.95, 0.62, 0.08), cap, "Head", bevel=0.03)                   # brim (backwards)
    b.sphere((0, 0.05, 5.67), 0.09, white, "Head", seg=10)
    b.to_object("Boy", rig)
    L.export_glb(os.path.join(OUT, "boy.glb"))


def grubbs():
    """Mr. Grubbs: wide straw hat, round glasses, grey side hair, green cardigan over a white shirt and a bow tie,
    tan trousers, brown shoes, gardening gloves."""
    L.reset()
    rig = L.make_rig("GrubbsRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f2c9a8", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    shirt = L.mat("cloth_white", "#f0ede4", 0.8)
    knit = L.mat("knit_green", "#4f7a3a", 0.85)
    knit_dk = L.mat("knit_greendark", "#3a5e2a", 0.85)
    pants = L.mat("cloth_tan", "#b49a6a", 0.85)
    shoe = L.mat("leather_brown", "#5a3a22", 0.45)
    glove = L.mat("cloth_glove", "#d8c070", 0.85)
    tie = L.mat("cloth_bow", "#b02a3a", 0.6)
    straw = L.mat("wood_straw", "#e2c47a", 0.85)
    band = L.mat("cloth_band", "#3a6a2a", 0.7)
    hair = L.mat("hair_grey", "#c8c8c4", 0.5)
    frame = L.mat("metal_glasses", "#2a2a2e", 0.3, 1.0)
    btn = L.mat("plastic_button", "#e8d8a0", 0.4)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), shirt, "Torso", bevel=0.08)
    for s in (1, -1):                                                                     # open cardigan
        b.box((0.62 * s, -0.02, 3.0), (0.78, 1.05, 2.02), knit, "Torso", bevel=0.06)
    b.box((0, 0.02, 3.0), (2.04, 0.96, 2.02), knit, "Torso", bevel=0.06)
    b.box((0, 0, 2.08), (2.06, 1.07, 0.2), knit_dk, "Torso", bevel=0.04)
    for z in (2.5, 2.95, 3.4):
        b.sphere((0.26, -0.55, z), 0.07, btn, "Torso", seg=8)
    b.box((0, -0.53, 3.8), (0.36, 0.08, 0.2), tie, "Torso", bevel=0.04)                  # bow tie
    for s in (1, -1):
        b.box((0.17 * s, -0.54, 3.8), (0.2, 0.06, 0.28), tie, "Torso", bevel=0.05)
    arms(b, knit, knit_dk, glove)
    legs(b, pants, shoe, boot_h=0.36)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    for s in (1, -1):                                                                     # grey tufts, round glasses
        b.sphere((0.64 * s, 0.12, 4.75), 0.24, hair, "Head", scale=(0.6, 1.2, 0.9), seg=10)
        b.cyl((0.27 * s, -0.68, 4.86), 0.2, 0.04, frame, "Head", seg=20, rot=(1.5708, 0, 0))
    b.box((0, -0.69, 4.9), (0.16, 0.03, 0.04), frame, "Head", bevel=0.01)
    b.cyl((0, 0, 5.2), 1.55, 0.08, straw, "Head", seg=40)                                   # wide straw hat
    b.cyl((0, 0, 5.5), 0.72, 0.6, straw, "Head", seg=32, radius2=0.66)
    b.cyl((0, 0, 5.3), 0.75, 0.18, band, "Head", seg=32)
    b.to_object("Grubbs", rig)
    L.export_glb(os.path.join(OUT, "grubbs.glb"))


def neighbour():
    """A neighbour, tinted per person in Three.js (cloth_shirt, canvas_pants, hair_dark, skin, plastic_hat)."""
    L.reset()
    rig = L.make_rig("NeighbourRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#e9bf98", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    shirt = L.mat("cloth_shirt", "#4a7ab0", 0.85)
    pants = L.mat("canvas_pants", "#3a3a48", 0.9)
    shoe = L.mat("leather_shoe", "#2a2020", 0.5)
    hat = L.mat("plastic_hat", "#e04a3a", 0.5)
    hair = L.mat("hair_dark", "#3a2316", 0.45)
    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), shirt, "Torso", bevel=0.08)
    arms(b, shirt, None, skin, length=1.2)
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        b.box((1.5 * side, 0, 2.6), (0.94, 0.94, 0.8), skin, bone, bevel=0.08)
    legs(b, pants, shoe, boot_h=0.3)
    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.box((0, 0.12, 5.12), (1.36, 1.2, 0.36), hair, "Head", bevel=0.16)
    b.box((0, 0.55, 4.75), (1.3, 0.3, 0.75), hair, "Head", bevel=0.14)
    b.cyl((0, -0.05, 5.32), 0.72, 0.16, hat, "Head", seg=28)                             # flat cap (hidden on most)
    b.to_object("Neighbour", rig)
    L.export_glb(os.path.join(OUT, "neighbour.glb"))


if __name__ == "__main__":
    want = sys.argv[1:] or ["boy", "grubbs", "neighbour"]
    for n in want:
        globals()[n]()
        print(n, "exported")
