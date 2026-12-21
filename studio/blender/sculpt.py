"""Sculpting kit for beasts (dragons, monsters, giants): real 3D bone structure, scales, horns, teeth and wet eyes.
Blocky people keep the simple Roblox head of r6lib; this is only for creatures.

A body part is a signed distance field (soft-blended ellipsoids and capsules), meshed with marching cubes. Then every
vertex is pushed out into scales, and crevice shading + colours are baked into the vertex colours. The colour alpha
stores "ember" (0 = glowing crack), which the page turns into light (see dressBeast in shared/beast.js).
Sculpt space: x = side, f = forward (= -Y in Blender, +Z in Three.js), z = up.
"""
import math

import bpy
import numpy as np
from scipy.spatial import cKDTree
from skimage import measure

import r6lib as L


# ---------- distance fields: p[..., 3] = x, f, z ----------
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def ell(p, c, r):
    q = p - np.array(c)
    r = np.array(r)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def cap(p, a, b, ra, rb=None):
    a, b = np.array(a, float), np.array(b, float)
    rb = ra if rb is None else rb
    t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * t)


def mirror(p):
    return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise3(p, freq, seed):
    """Smooth value noise in -1..1."""
    r = np.random.default_rng(seed).random((32, 32, 32)).astype(np.float32) * 2 - 1
    q = p * freq + 100.0
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * r[(i[..., 0] + dx) % 32, (i[..., 1] + dy) % 32, (i[..., 2] + dz) % 32]
    return out


def lin(h):
    return np.array(L.srgb_to_linear(h)[:3])


# ---------- field -> mesh ----------
def polygonise(field, lo, hi, res):
    """Marching cubes on `field`; a coarse pass first, so only cells near the surface are evaluated finely."""
    c = res * 6
    ax = [np.arange(l, h + c, c) for l, h in zip(lo, hi)]
    C = np.abs(field(np.stack(np.meshgrid(*ax, indexing="ij"), -1))) < c * 2.6
    n = [(len(a) - 1) * 6 + 1 for a in ax]
    D = np.full(n, 1.0, np.float32)
    near = np.zeros(n, bool)
    for i, j, k in np.argwhere(C):
        near[max(0, i * 6 - 3):i * 6 + 4, max(0, j * 6 - 3):j * 6 + 4, max(0, k * 6 - 3):k * 6 + 4] = True
    idx = np.argwhere(near)
    P = idx * res + np.array(lo)
    D[near] = np.concatenate([field(P[i:i + 400000]) for i in range(0, len(P), 400000)])
    v, f, _, _ = measure.marching_cubes(D, 0.0, spacing=(res,) * 3, mask=near)
    return v + np.array(lo), f


def field_normals(field, v, h=0.006):
    n = np.stack([field(v + np.eye(3)[i] * h) - field(v - np.eye(3)[i] * h) for i in range(3)], -1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def mesh_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for i in range(3):
        for k in range(3):
            n[:, k] += np.bincount(f[:, i], fn[:, k], len(v))
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def scales(v, size, seed=1):
    """Scale pattern: for every vertex the distance to its scale's edge (0..1), and a random number per scale.
    size = scale width at every vertex (array): small plates on the snout, big ones on the neck."""
    r = np.random.default_rng(seed)
    order = r.permutation(len(v))
    tree = cKDTree(v)
    dead = np.zeros(len(v), bool)
    pts = []
    for i in order:
        if dead[i]:
            continue
        pts.append(i)
        dead[tree.query_ball_point(v[i], size[i] * 0.82)] = True
    c = v[pts]
    d, k = cKDTree(c).query(v, k=2, workers=-1)
    return np.clip((d[:, 1] - d[:, 0]) / size, 0, 1), r.random(len(pts))[k[:, 0]], c[k[:, 0]]


def cavity(field, v, n, steps=((0.03, 0.8), (0.08, 0.7), (0.2, 0.5), (0.4, 0.3))):
    ao = np.ones(len(v))
    for s, w in steps:
        ao -= w * 0.5 * np.clip(1 - field(v + n * s) / s, 0, 1)
    return np.clip(ao, 0.12, 1)


# ---------- mesh -> Blender ----------
def add_mesh(name, v, f, mt, cols=None, uvs=None, parent=None, origin=(0, 0, 0), normals=None):
    """v in sculpt space. cols = [n, 3 or 4] linear RGB(+ember). origin = pivot of the object, e.g. the jaw hinge."""
    o = np.array(origin, float)
    vb = np.c_[v[:, 0] - o[0], -(v[:, 1] - o[1]), v[:, 2] - o[2]]
    me = bpy.data.meshes.new(name)
    f = np.asarray(f)[:, ::-1]                                                     # the mirror (f = -Y) flips faces
    me.vertices.add(len(vb))
    me.vertices.foreach_set("co", vb.astype(np.float32).ravel())
    m = f.shape[1]
    me.loops.add(f.size)
    me.loops.foreach_set("vertex_index", f.astype(np.int32).ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, m, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    me.materials.append(mt)
    if uvs is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uvs, np.float32)[f.ravel()].ravel())
    if cols is not None:
        c = np.asarray(cols, float)
        c = np.c_[c, np.ones(len(c))] if c.shape[1] == 3 else c
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.clip(c, 0, 1).astype(np.float32).ravel())
        me.color_attributes.active_color = a
    if normals is not None:
        me.normals_split_custom_set_from_vertices(np.c_[normals[:, 0], -normals[:, 1], normals[:, 2]].tolist())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
        po = np.array(parent["origin"])
    else:
        po = np.zeros(3)
    ob["origin"] = list(o)
    ob.location = (o[0] - po[0], -(o[1] - po[1]), o[2] - po[2])
    return ob


class Tubes:
    """Collects horns, teeth and spikes (curved, tapered, optionally ringed) into one mesh."""

    def __init__(self):
        self.v, self.f, self.c, self.n = [], [], [], 0

    def horn(self, pts, r0, base, tip, rings=0, ring_h=0.12, seg=14, n=40, flat=1.0, power=0.9, seed=0):
        pts = np.asarray(pts, float)
        t = np.linspace(0, 1, n)
        k = np.linspace(0, 1, len(pts))
        P = np.stack([np.interp(t, k, pts[:, i]) for i in range(3)], -1)
        for _ in range(max(2, n // 5)):                                            # round the corners off
            P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True)
        a = np.cross(T, [1.0, 0.02, 0.03] if abs(T[0, 0]) < 0.8 else [0, 0, 1.0])
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        b = np.cross(T, a)
        ph = (t ** 0.8 * rings) % 1 if rings else t * 0
        ridge = (1 - ph) ** 0.6 if rings else t * 0
        r = r0 * (1 - t) ** power * (1 + ring_h * (ridge - 0.5) * (rings > 0)) + r0 * 0.012
        g = np.linspace(0, 2 * math.pi, seg, endpoint=False)
        wob = 1 + 0.05 * np.sin(g * 3 + seed)
        V = P[:, None] + (a[:, None] * np.cos(g)[None, :, None] + b[:, None] * np.sin(g)[None, :, None] * flat) * (r[:, None] * wob)[..., None]
        col = lin(base) * (1 - t[:, None] ** 0.8) + lin(tip) * t[:, None] ** 0.8
        col = col * (0.45 + 0.55 * ridge[:, None] if rings else 1) * (0.35 + 0.65 * np.clip(t * 9, 0, 1))[:, None]
        C = np.repeat(col[:, None], seg, 1) * (1 + 0.10 * np.sin(g * 7 + seed))[None, :, None]
        i, j = np.meshgrid(np.arange(n - 1), np.arange(seg), indexing="ij")
        j2 = (j + 1) % seg
        q = np.stack([i * seg + j, i * seg + j2, (i + 1) * seg + j2, (i + 1) * seg + j], -1).reshape(-1, 4)
        # keep faces pointing out
        x = V.reshape(-1, 3)
        fn = np.cross(x[q[0, 1]] - x[q[0, 0]], x[q[0, 2]] - x[q[0, 0]])
        if fn @ (x[q[0]].mean(0) - P[:2].mean(0)) < 0:
            q = q[:, ::-1]
        self.v.append(x); self.f.append(q + self.n); self.c.append(C.reshape(-1, 3)); self.n += len(x)

    def pair(self, pts, *a, **k):
        self.horn(pts, *a, **k)
        self.horn(np.asarray(pts, float) * [-1, 1, 1], *a, **k)

    def build(self, name, mt, **k):
        return add_mesh(name, np.concatenate(self.v), np.concatenate(self.f), mt, np.concatenate(self.c), **k)


def eyeball(name, c, r, look, mt, parent=None):
    """Eyeball with a cornea bulge; its pole (iris in the middle of the texture) points along `look`."""
    z = np.array(look, float)
    z /= np.linalg.norm(z)
    x = np.cross([0, 0, 1.0], z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    nr, ns = 30, 44
    a = np.linspace(0, 2.0, nr + 1)[:, None]
    b = np.linspace(0, 2 * math.pi, ns, endpoint=False)[None]
    R = r + r * 0.09 * np.clip(1 - a / 0.45, 0, 1)
    d = (np.sin(a) * np.cos(b))[..., None] * x + (np.sin(a) * np.sin(b))[..., None] * y + (np.cos(a) * np.ones_like(b))[..., None] * z
    v = (np.array(c) + d * R[..., None]).reshape(-1, 3)
    uv = np.stack([0.5 + a / 3.8 * np.cos(b), 0.5 + a / 3.8 * np.sin(b)], -1).reshape(-1, 2)
    i, j = np.meshgrid(np.arange(nr), np.arange(ns), indexing="ij")
    j2 = (j + 1) % ns
    q = np.stack([i * ns + j, (i + 1) * ns + j, (i + 1) * ns + j2, i * ns + j2], -1).reshape(-1, 4)
    return add_mesh(name, v, q, mt, uvs=uv, parent=parent)
