"""The Gift Maker's sculpted mask head: a carved porcelain-and-paint puppet face (distance-field sculpt meshed with
marching cubes, crevice shading baked into vertex colours), a separate puppet jaw that opens when he talks, individual
crooked teeth, veined glowing eyes, wispy hair strands and pointed ears.

Run: python3 blender/sculpt_giftmaker.py  (numpy + scikit-image)  then the glb is written by .venv/bin/python (bpy).
-> assets/gmhead.glb with nodes skull, jaw, eyeL, eyeR, hair (origin = centre of the head, front = -Y in Blender).
"""
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = "/tmp/gmhead.npz"


def sculpt():
    from skimage.measure import marching_cubes
    H = 0.0165
    xs, ys, zs = np.arange(-1.15, 1.15, H), np.arange(-1.2, 0.95, H), np.arange(-1.2, 1.0, H)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    X, Y, Z = X.astype(np.float32), Y.astype(np.float32), Z.astype(np.float32)
    A = np.abs(X)

    def ell(c, r, x=A):
        k0 = np.sqrt(((x - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2)
        return (k0 - 1) * min(r)

    def cap(a, b, ra, rb=None, x=A):
        rb = ra if rb is None else rb
        d = np.array(b, float) - np.array(a, float)
        h = np.clip(((x - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / (d @ d), 0, 1)
        return np.sqrt((x - a[0] - h * d[0]) ** 2 + (Y - a[1] - h * d[1]) ** 2 + (Z - a[2] - h * d[2]) ** 2) - (ra + (rb - ra) * h)

    def su(a, b, k):
        h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
        return b * (1 - h) + a * h - k * h * (1 - h)

    def ss(a, b, k):                                                         # a minus b, smooth
        return -su(-a, b, k)

    def seg2(p, q, x=X):                                                     # distance to a segment in the x-z plane
        d = np.array(q, float) - np.array(p, float)
        h = np.clip(((x - p[0]) * d[0] + (Z - p[1]) * d[1]) / (d @ d), 0, 1)
        return np.sqrt((x - p[0] - h * d[0]) ** 2 + (Z - p[1] - h * d[1]) ** 2)

    s = ell((0, .06, .12), (.72, .74, .86))
    s = su(s, ell((0, -.2, -.45), (.5, .5, .5)), .15)                        # muzzle
    s = su(s, ell((0, -.44, -.84), (.2, .24, .24)), .16)                     # long pointed chin
    s = su(s, cap((.07, -.72, .2), (.52, -.56, .42), .1, .075), .07)          # angry brow ridges
    s = su(s, ell((.44, -.5, -.1), (.22, .2, .15)), .1)                      # cheekbones
    n = su(cap((0, -.7, .2), (0, -.98, -.02), .075, .1), cap((0, -.98, -.02), (0, -1.0, -.2), .1, .055), .05)   # hooked nose
    n = su(n, ell((.09, -.8, -.14), (.08, .1, .07)), .05)
    s = su(s, n, .07)
    s = su(s, cap((.68, .05, .02), (1.02, .22, .42), .14, .02), .06)          # pointed ears
    s = ss(s, cap((.76, -.04, .08), (.95, .1, .34), .055, .015), .04)
    s = ss(s, ell((.29, -.78, .1), (.185, .2, .135)), .05)                    # eye sockets
    s = ss(s, ell((.62, -.42, -.36), (.16, .2, .2)), .12)                     # hollow cheeks
    for off, r in ((0, .02), (.07, .014)):                                      # smile folds
        s = ss(s, cap((.17 + off, -.8, -.12), (.52 + off, -.5, -.36), r), .03)
    for k in range(3):                                                          # bags under the eyes
        q = np.sqrt((A - .29) ** 2 + ((Z - .12) * 1.15) ** 2)
        s = s + .012 * np.exp(-((q - .2 - k * .045) / .011) ** 2) * (Z < .06) * (Y < -.3)
    for k in range(3):                                                          # crow's feet
        s = s + .012 * np.exp(-(seg2((.5, .1 - k * .03), (.68, .2 - k * .11), A) / .011) ** 2) * (Y < 0)
    f = np.clip((Z - .36) / .1, 0, 1) * np.clip((.8 - Z) / .1, 0, 1) * (Y < 0)   # forehead wrinkles
    s = s + .013 * f * np.maximum(0, np.sin(Z * 62 + np.cos(X * 7) * 1.6)) ** 3
    s = s + .012 * np.exp(-((A - .05) / .012) ** 2) * ((Z > .16) & (Z < .42) & (Y < -.4))  # frown lines
    curve = -.5 + .95 * A ** 1.6                                                 # the grin, corners up high
    ml = np.sqrt((Z - curve) ** 2) / np.sqrt(1 + (1.5 * A ** .6) ** 2)
    open_ = .1 * np.clip(1 - (A / .5) ** 4, 0, 1)
    lips = np.exp(-((ml - open_ - .035) / .03) ** 2) * (A < .54) * (Y < -.25)
    s = s - .03 * lips
    mouth = np.maximum(ml - open_, np.maximum(A - .5, Y + .32))
    s = np.maximum(s, -mouth)
    cr = [[(-.1, .95), (-.16, .72), (-.08, .6), (-.2, .44), (-.18, .3)], [(-.08, .6), (.06, .5), (.03, .4)], [(-.2, .44), (-.36, .5)],
          [(.62, -.02), (.5, -.12), (.52, -.24), (.38, -.34)], [(.5, -.12), (.4, -.1)], [(-.3, -.12), (-.38, -.26), (-.32, -.36)]]
    crack = np.full_like(s, 9)
    for pl in cr:
        for p, q in zip(pl, pl[1:]):
            crack = np.minimum(crack, seg2(p, q))
    crack = np.where(Y < .1, crack, 9)
    s = s + .03 * np.exp(-(crack / .011) ** 2)
    # the puppet jaw: everything under the mouth between two slits
    jw = np.maximum(np.maximum(A - .33 - .1 * np.clip((Z + 1.0) / .6, 0, 1), Z - curve), Y - .05)
    skull, jaw = np.maximum(s, -(jw - .014)), np.maximum(s, jw)
    rng = np.random.default_rng(3)

    def teeth(upper):
        t = np.full_like(s, 9)
        for k in range(-5, 6):
            x0 = k * .088; ax = abs(x0); z0 = -.5 + .95 * ax ** 1.6 + (.1 if upper else -.1) * (1 - (ax / .5) ** 4)
            y0 = -.64 + ax * ax * .75; ln = rng.uniform(.1, .17) * (1 if abs(k) < 4 else .7); w = rng.uniform(.036, .046)
            t = np.minimum(t, cap((x0, y0, z0 + (.04 if upper else -.04)), (x0 + rng.uniform(-.015, .015), y0 - .01, z0 - (ln if upper else -ln * .8)), w, .008, X))
        return t
    tu, tl = teeth(True), teeth(False)
    skull, jaw = np.minimum(skull, tu), np.minimum(jaw, tl)

    def mesh(sd, tth):
        v, fc, _, _ = marching_cubes(sd, 0.0, spacing=(H, H, H))
        from scipy.ndimage import map_coordinates as mc
        g = [np.gradient(sd, H, axis=a) for a in range(3)]
        at = lambda F: mc(F, (v / H).T, order=1, mode="nearest")
        nn = np.stack([at(q) for q in g], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
        ao = np.ones(len(v))
        for h in (.03, .07, .14, .26):                                            # crevice shading
            ao *= np.clip(.45 + .55 * mc(sd, ((v + nn * h) / H).T, order=1, mode="nearest") / h, .25, 1) ** .7
        p = v + np.array([xs[0], ys[0], zs[0]]); x, y, z = p.T; ax = np.abs(x)
        lerp = lambda c, d, k: c + (np.array(d) - c) * np.clip(k, 0, 1)[:, None]
        c = np.tile(np.array([.93, .87, .78]), (len(v), 1))
        nz = np.sin(x * 23 + np.sin(z * 17) * 2) * np.sin(z * 29 + y * 13) * .5 + .5
        c = lerp(c, [.66, .55, .42], nz * .3 + (z < -.6) * .1)                                       # aged glaze
        front = y < -.15
        c = lerp(c, [.82, .16, .16], np.exp(-((ax - .46) ** 2 + (z + .12) ** 2) / .017) * .9 * front)       # painted cheeks
        c = lerp(c, [.17, .05, .24], (np.clip((1 - (ax - .29).__abs__() / .2 - np.abs(z - .1) / .36) * 5, 0, 1)) * front * .92)  # harlequin diamonds
        c = lerp(c, [.5, .03, .07], np.clip(at(lips) * 1.6 - .3, 0, 1))                                  # lips
        c = lerp(c, [.1, .07, .09], np.exp(-((z - (.36 + ax * .38)) / .035) ** 2) * (ax > .07) * (ax < .58) * front)            # painted brows
        c = lerp(c, [.1, .02, .03], (at(mouth) < .012) * front * 1.0)                                  # inside of the mouth
        c = lerp(c, [.05, .03, .04], np.exp(-(at(crack) / .016) ** 2))
        k = np.clip(1 - at(tth) / .008, 0, 1); c = lerp(c, [.86, .74, .46], k); c = lerp(c, [.4, .26, .1], k * nz * .5)
        c = c * (np.array([.16, .08, .09]) + (1 - np.array([.16, .08, .09])) * ao[:, None])
        return p, fc[:, ::-1], c
    out = {}
    for nme, m in (("skull", mesh(skull, tu)), ("jaw", mesh(jaw, tl))):
        out[nme + "_v"], out[nme + "_f"], out[nme + "_c"] = m
        print(nme, len(m[0]), "verts")
    np.savez(TMP, **out)


def export():
    sys.path.insert(0, HERE)
    import bpy
    import math
    import random
    import r6lib as L
    L.reset()
    d = np.load(TMP)

    def add(name, v, f, c=None, m=None):
        me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
        if c is not None:
            a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
            a.data.foreach_set("color", np.concatenate([np.clip(c, 0, 1) ** 2.2, np.ones((len(c), 1))], 1).ravel().astype(np.float32))
            me.color_attributes.active_color = a
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(m)
        o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
    pm = L.mat("porcelain", "#ffffff", 0.28)
    for nme in ("skull", "jaw"):
        add(nme, d[nme + "_v"], d[nme + "_f"], d[nme + "_c"], pm)
    # wispy hair strands: thin curved ribbons of triangles hanging behind the ears and from the chin
    rnd = random.Random(2); V, F = [], []

    def strand(p, dirv, ln, w, curl):
        n = 9; base = len(V); ph = rnd.uniform(0, 6)
        for k in range(n):
            u = k / (n - 1)
            c = [p[0] + dirv[0] * u * ln + math.sin(ph + u * curl) * .05 * u, p[1] + dirv[1] * u * ln + math.cos(ph + u * curl) * .05 * u, p[2] + dirv[2] * u * ln - u * u * ln * .35]
            ww = w * (1 - u) + .003
            for a in (0, 2.1, 4.2):
                V.append((c[0] + math.cos(a) * ww, c[1] + math.sin(a) * ww, c[2]))
        for k in range(n - 1):
            for a in range(3):
                i, j = base + k * 3 + a, base + k * 3 + (a + 1) % 3
                F.append((i, j, j + 3, i + 3))
    for s in (1, -1):
        for _ in range(130):
            a = rnd.uniform(-.5, 1.6)
            strand((s * .7 * math.cos(a * .8), .06 + .7 * math.sin(a * .8), rnd.uniform(.3, .62)), (s * rnd.uniform(.15, .6), rnd.uniform(-.1, .5), rnd.uniform(-1, -.2)), rnd.uniform(.5, 1.05), .017, rnd.uniform(3, 7))
    me = bpy.data.meshes.new("hair"); me.from_pydata(V, [], F); me.update(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(L.mat("hairs_white", "#cfc6d8", 0.5))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("hair", me))
    L.export_glb(os.path.join(HERE, "..", "assets", "gmhead.glb"))
    print("gmhead exported")


if __name__ == "__main__":
    if "--export" in sys.argv:
        export()
    else:
        sculpt()
        subprocess.run([os.path.join(HERE, "..", ".venv", "bin", "python"), os.path.abspath(__file__), "--export"], check=True)
