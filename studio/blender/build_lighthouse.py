"""Characters for "The Lighthouse at the End of the World": the young keeper (hero) and the old keeper (villain).

Run: .venv/bin/python blender/build_lighthouse.py [keeper oldkeeper]  -> assets/<name>.glb
Character faces -Y in Blender (= +Z in Three.js). Left = +X. The lantern, key and crystal are added in Three.js.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import r6lib as L  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def legs(b, pants, boot, boot_h=0.34, cuff=None):
    for side, bone in ((1, "LeftLeg"), (-1, "RightLeg")):
        x = 0.5 * side
        b.box((x, 0, 1.17), (1.0, 1.0, 1.68), pants, bone, bevel=0.06)
        b.box((x, -0.03, boot_h / 2), (1.04, 1.1, boot_h), boot, bone, bevel=0.08)
        if cuff:
            b.box((x, 0, boot_h + 0.06), (1.1, 1.1, 0.14), cuff, bone, bevel=0.04)


def keeper():
    """The hero: open yellow oilskin raincoat over a chunky blue knit sweater, red knit beanie, brown hair, rubber boots."""
    L.reset()
    rig = L.make_rig("KeeperRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#f0c8a0", 0.55)
    face = L.mat("face", "#ffffff", 0.6)
    coat = L.mat("plastic_yellow", "#f2b81c", 0.35)
    coat_dk = L.mat("plastic_yellowdark", "#c98e10", 0.4)
    sweater = L.mat("knit_blue", "#2c4f86", 0.9)
    beanie = L.mat("knit_red", "#b8262c", 0.9)
    beanie_dk = L.mat("knit_reddark", "#8a1a20", 0.9)
    pants = L.mat("denim_blue", "#34466a", 0.85)
    boot = L.mat("plastic_boot", "#26303a", 0.4)
    metal = L.mat("metal_steel", "#b8bcc4", 0.35, 1.0)
    hair = L.mat("hair_brown", "#4a2a16", 0.45)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), sweater, "Torso", bevel=0.08)
    b.cyl((0, 0, 3.92), 0.6, 0.26, sweater, "Torso", seg=24)                                  # roll neck
    for s in (1, -1):                                                                          # open raincoat
        b.box((0.68 * s, -0.04, 2.95), (0.68, 1.1, 2.1), coat, "Torso", bevel=0.07)
        b.box((0.36 * s, -0.6, 2.95), (0.08, 0.05, 2.0), coat_dk, "Torso", bevel=0.02)       # coat edge
        for z in (3.5, 3.0, 2.5):
            b.cyl((0.42 * s, -0.62, z), 0.07, 0.05, metal, "Torso", rot=(1.5708, 0, 0), seg=12)   # snaps
        b.box((0.7 * s, -0.6, 2.25), (0.5, 0.05, 0.36), coat_dk, "Torso", bevel=0.03)        # pocket flaps
    b.box((0, 0.04, 2.95), (2.06, 1.04, 2.1), coat, "Torso", bevel=0.07)                      # coat back
    b.box((0, 0.1, 4.0), (1.9, 0.9, 0.22), coat_dk, "Torso", bevel=0.06)                      # collar
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.15), (1.04, 1.04, 1.72), coat, bone, bevel=0.08)
        b.box((x, 0, 2.36), (1.08, 1.08, 0.2), coat_dk, bone, bevel=0.04)
        b.box((x, 0, 2.22), (0.98, 0.98, 0.14), sweater, bone, bevel=0.04)                    # sweater cuff
        b.box((x, 0, 2.06), (0.94, 0.94, 0.3), skin, bone, bevel=0.08)
    legs(b, pants, boot, boot_h=0.95, cuff=boot)

    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    rnd = random.Random(7)
    for k in range(12):                                                                        # hair under the beanie
        a = math.radians(-10 + k * 17)
        x, y = math.cos(a) * 0.63, math.sin(a) * 0.63
        b.sphere((x, y, 4.92 + rnd.uniform(-0.1, 0.03)), 0.19, hair, "Head", scale=(0.7, 0.7, 1.15), seg=12)
    for x in (-0.4, -0.12, 0.16, 0.42):                                                        # fringe
        b.sphere((x, -0.6, 4.95), 0.16, hair, "Head", scale=(1.0, 0.5, 0.85), seg=10, rot=(0, 0.4, 0))
    b.sphere((0, 0.02, 5.08), 0.73, beanie, "Head", scale=(1.0, 1.0, 0.86), seg=30, cut_below=0.0)   # beanie
    b.cyl((0, 0, 5.12), 0.76, 0.24, beanie_dk, "Head", seg=36)                                  # folded brim
    b.sphere((0, 0.02, 5.78), 0.2, beanie_dk, "Head", seg=14)                                   # pompom
    b.to_object("Keeper", rig)
    L.export_glb(os.path.join(OUT, "keeper.glb"))


def oldkeeper():
    """The villain: long black oilskin coat with brass buttons, pale grey skin, big grey beard, peaked keeper's cap."""
    L.reset()
    rig = L.make_rig("OldKeeperRig")
    b = L.Builder(L.BONES)
    skin = L.mat("skin", "#c8b8a8", 0.6)
    face = L.mat("face", "#ffffff", 0.6)
    coat = L.mat("leather_coat", "#1a1c22", 0.55)
    coat_dk = L.mat("leather_coatdark", "#0e0f13", 0.55)
    brass = L.mat("metal_brass", "#b88a3a", 0.35, 1.0)
    scarf = L.mat("knit_grey", "#4a4a52", 0.9)
    pants = L.mat("canvas_dark", "#2a2a30", 0.9)
    boot = L.mat("leather_black", "#141012", 0.45)
    cap = L.mat("cloth_cap", "#16181e", 0.7)
    beard = L.mat("hair_grey", "#a8a8ae", 0.5)

    b.box((0, 0, 3.0), (2.0, 1.0, 2.0), coat, "Torso", bevel=0.08)
    b.cyl((0, -0.05, 3.9), 0.66, 0.3, scarf, "Torso", seg=24)
    b.box((0, -0.52, 3.0), (0.08, 0.05, 1.95), coat_dk, "Torso", bevel=0.02)
    for z in (3.5, 3.05, 2.6):
        for s in (1, -1):
            b.cyl((0.3 * s, -0.54, z), 0.09, 0.06, brass, "Torso", rot=(1.5708, 0, 0), seg=14)
    b.box((0, 0, 2.2), (2.06, 1.08, 0.24), coat_dk, "Torso", bevel=0.04)                     # belt
    b.box((0, -0.55, 2.2), (0.36, 0.06, 0.3), brass, "Torso", bevel=0.03)
    for s in (1, -1):                                                                           # long coat skirts over the legs
        b.box((0.52 * s, -0.05, 1.2), (1.0, 1.12, 1.55), coat, "LeftLeg" if s > 0 else "RightLeg", bevel=0.06)
    for side, bone in ((1, "LeftArm"), (-1, "RightArm")):
        x = 1.5 * side
        b.box((x, 0, 3.12), (1.04, 1.04, 1.76), coat, bone, bevel=0.08)
        b.box((x, 0, 2.38), (1.1, 1.1, 0.34), coat_dk, bone, bevel=0.05)
        b.box((x, 0, 2.1), (0.94, 0.94, 0.3), skin, bone, bevel=0.08)
        b.box((x, 0, 4.0), (1.12, 1.08, 0.16), coat_dk, bone, bevel=0.04)                     # shoulder cape
    legs(b, pants, boot, boot_h=0.7)

    b.head((0, 0, 4.62), 0.66, 1.24, skin, face)
    b.sphere((0, -0.4, 4.08), 0.54, beard, "Head", scale=(1.15, 0.62, 0.95), seg=20)           # long beard
    b.sphere((0, -0.52, 3.72), 0.32, beard, "Head", scale=(1.0, 0.7, 1.2), seg=14)
    for s in (1, -1):
        b.sphere((0.6 * s, -0.12, 4.5), 0.17, beard, "Head", scale=(0.6, 0.9, 1.8), seg=12)
        b.sphere((0.24 * s, -0.66, 4.34), 0.14, beard, "Head", scale=(1.4, 0.6, 0.55), seg=12)  # moustache
        b.sphere((0.42 * s, 0.3, 4.95), 0.2, beard, "Head", scale=(0.7, 1.0, 0.9), seg=12)
    b.cyl((0, 0.02, 5.3), 0.72, 0.42, cap, "Head", seg=32)                                       # keeper's cap
    b.cyl((0, 0.02, 5.52), 0.78, 0.08, cap, "Head", seg=32)
    b.cyl((0, 0.02, 5.12), 0.73, 0.1, coat_dk, "Head", seg=32)                                   # band
    b.box((0, -0.68, 5.1), (1.1, 0.5, 0.06), coat_dk, "Head", bevel=0.02, rot=(-0.25, 0, 0))   # peak
    b.cyl((0, -0.73, 5.27), 0.1, 0.05, brass, "Head", rot=(1.5708, 0, 0), seg=14)              # badge
    b.to_object("OldKeeper", rig)
    L.export_glb(os.path.join(OUT, "oldkeeper.glb"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for w in sys.argv[1:] or ["keeper", "oldkeeper"]:
        globals()[w]()
    print("lighthouse characters exported")
