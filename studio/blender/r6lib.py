"""Shared modelling helpers for Roblox-style scenes (run inside Blender's bpy module).

Material naming convention (read by the Three.js side to attach procedural textures):
  knit_*, denim_*, leather_*, cloth_*, wood_*, plaster_*, stone_*, metal_*, bread_*,
  glow_* (emissive), glass_* (transparent), skin, face (2D expression decal), clock_face.
UVs are box-projected in world units (1 UV unit = 1 stud) unless a part asks for a 0..1 decal UV.
"""
import math

import bpy  # noqa: F401  (must be imported before bmesh/mathutils)
import bmesh
from mathutils import Euler, Vector

BONES = {
    "Root":     ((0, 0, 2.0),    None),
    "Torso":    ((0, 0, 2.0),    "Root"),
    "Head":     ((0, 0, 4.0),    "Torso"),
    "LeftArm":  ((1.5, 0, 3.6),  "Torso"),
    "RightArm": ((-1.5, 0, 3.6), "Torso"),
    "LeftLeg":  ((0.5, 0, 2.0),  "Root"),
    "RightLeg": ((-0.5, 0, 2.0), "Root"),
}


def srgb_to_linear(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


_MATS = {}


def mat(name, color, rough=0.7, metal=0.0, emit=0.0):
    """Get or create a Principled material (name doubles as the texture hint for Three.js)."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb_to_linear(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = srgb_to_linear(color)
        b.inputs["Emission Strength"].default_value = emit
    _MATS[name] = m
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()


class Builder:
    """Accumulates primitives into one mesh with materials, box UVs and (optionally) bone weights."""

    GRIME_KINDS = ("plaster", "wood", "metal", "cloth", "canvas", "glow")

    def __init__(self, bones=None, grime=False):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()
        self.grime = grime
        self.col = self.bm.loops.layers.float_color.new("Col") if grime else None
        self.bones = list(bones) if bones else []
        self.dl = self.bm.verts.layers.deform.verify() if self.bones else None
        self.mats = []

    def _mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _merge(self, tmp, m, bone, smooth, decal_uv=None):
        """Copy a temporary bmesh into the builder, assigning material, weight and UVs."""
        tmp.normal_update()
        mi = self._mi(m)
        gi = self.bones.index(bone) if bone and self.bones else None
        vmap = {}
        for v in tmp.verts:
            nv = self.bm.verts.new(v.co)
            if gi is not None:
                nv[self.dl][gi] = 1.0
            vmap[v] = nv
        for f in tmp.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
            except ValueError:
                continue
            nf.material_index = mi
            nf.smooth = smooth
            if self.col is not None:
                dirty = m.name.split("_")[0] in self.GRIME_KINDS and not m.name.startswith("glow")
                for nlo in nf.loops:
                    z = nlo.vert.co.z
                    g = 0.5 + 0.5 * min(1.0, max(0.0, z / 2.6)) ** 0.7 if dirty else 1.0
                    nlo[self.col] = (g, g * 0.98, g * 0.95, 1.0)
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for lo, nlo in zip(f.loops, nf.loops):
                co = lo.vert.co
                if decal_uv:
                    (x0, x1), (z0, z1) = decal_uv
                    nlo[self.uv].uv = ((co.x - x0) / (x1 - x0), (co.z - z0) / (z1 - z0))
                elif ax == 0:
                    nlo[self.uv].uv = (co.y * (1 if n.x > 0 else -1), co.z)
                elif ax == 1:
                    nlo[self.uv].uv = (co.x * (-1 if n.y > 0 else 1), co.z)
                else:
                    nlo[self.uv].uv = (co.x, co.y)
        tmp.free()

    @staticmethod
    def _place(tmp, center, rot, scale=None):
        if scale:
            bmesh.ops.scale(tmp, vec=Vector(scale), verts=tmp.verts)
        if rot:
            bmesh.ops.rotate(tmp, verts=tmp.verts, cent=(0, 0, 0), matrix=Euler(rot).to_matrix())
        bmesh.ops.translate(tmp, vec=Vector(center), verts=tmp.verts)

    def box(self, center, size, m, bone=None, bevel=0.06, seg=3, rot=None):
        t = bmesh.new()
        bmesh.ops.create_cube(t, size=1.0)
        bmesh.ops.scale(t, vec=Vector(size), verts=t.verts)
        if bevel > 0:
            b = min(bevel, min(size) * 0.49)
            bmesh.ops.bevel(t, geom=list(t.verts) + list(t.edges), offset=b, segments=seg,
                            profile=0.5, affect="EDGES", clamp_overlap=True)
        self._place(t, center, rot)
        self._merge(t, m, bone, smooth=False)

    def sphere(self, center, radius, m, bone=None, scale=(1, 1, 1), seg=20, rot=None, cut_below=None, smooth=True):
        t = bmesh.new()
        bmesh.ops.create_uvsphere(t, u_segments=seg, v_segments=max(8, seg // 2), radius=radius)
        if cut_below is not None:  # keep only the part above local z = cut_below (before scaling)
            bmesh.ops.bisect_plane(t, geom=list(t.verts) + list(t.edges) + list(t.faces),
                                   plane_co=(0, 0, cut_below), plane_no=(0, 0, -1), clear_outer=True)
        self._place(t, center, rot, scale)
        self._merge(t, m, bone, smooth=smooth)

    def cyl(self, center, radius, depth, m, bone=None, radius2=None, seg=24, rot=None,
            half=False, smooth=True, decal=False):
        """Cylinder along local Z. half=True keeps only the lower half (for awning scallops)."""
        t = bmesh.new()
        bmesh.ops.create_cone(t, cap_ends=True, cap_tris=False, segments=seg, radius1=radius,
                              radius2=radius if radius2 is None else radius2, depth=depth)
        if half:
            bmesh.ops.bisect_plane(t, geom=list(t.verts) + list(t.edges) + list(t.faces),
                                   plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_outer=True)
        self._place(t, center, rot)
        uv = None
        if decal:
            cx, _, cz = center
            uv = ((cx - radius, cx + radius), (cz - radius, cz + radius))
        self._merge(t, m, bone, smooth=smooth, decal_uv=uv)

    def head(self, center, radius, height, skin, face_m, bone="Head", bevel=0.24, face_w=1.06, face_h=0.98):
        """Classic rounded-cylinder head + a face decal shell following its curve."""
        t = bmesh.new()
        bmesh.ops.create_cone(t, cap_ends=True, cap_tris=False, segments=40, radius1=radius,
                              radius2=radius, depth=height)
        t.normal_update()
        rims = list({e for f in t.faces if abs(f.normal.z) > 0.9 for e in f.edges})
        bmesh.ops.bevel(t, geom=rims, offset=bevel, segments=5, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
        t.normal_update()
        # face shell: copy of the front-facing faces, pushed out slightly
        s2 = bmesh.new()
        vm = {}
        for f in t.faces:
            if f.normal.y < -0.05 and abs(f.normal.z) < 0.97:
                vs = []
                for v in f.verts:
                    if v not in vm:
                        r = Vector((v.co.x, v.co.y, 0))
                        r = r.normalized() * 0.014 if r.length > 1e-6 else Vector((0, 0, 0))
                        vm[v] = s2.verts.new(v.co + r + Vector((0, 0, 0)))
                    vs.append(vm[v])
                try:
                    s2.faces.new(vs)
                except ValueError:
                    pass
        self._place(t, center, None)
        self._merge(t, skin, bone, smooth=True)
        self._place(s2, center, None)
        cx, _, cz = center
        self._merge(s2, face_m, bone, smooth=True,
                    decal_uv=((cx - face_w / 2, cx + face_w / 2), (cz - face_h / 2, cz + face_h / 2)))

    def decal(self, center, w, h, m, bone=None):
        """Vertical quad facing -Y (towards the camera), UV 0..1."""
        t = bmesh.new()
        cx, cy, cz = center
        vs = [t.verts.new((cx + x * w / 2, cy, cz + z * h / 2)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        t.faces.new(vs)
        self._merge(t, m, bone, smooth=False, decal_uv=((cx - w / 2, cx + w / 2), (cz - h / 2, cz + h / 2)))

    def to_object(self, name, parent=None):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        for g in self.bones:
            ob.vertex_groups.new(name=g)
        if parent:
            ob.parent = parent
            ob.modifiers.new("Armature", "ARMATURE").object = parent
        return ob


def make_rig(name):
    data = bpy.data.armatures.new(name + "Data")
    rig = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for bn, (head, parent) in BONES.items():
        b = data.edit_bones.new(bn)
        b.head = Vector(head)
        b.tail = Vector(head) + Vector((0, 0, 0.8))
        b.roll = 0.0
        if parent:
            b.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def text_object(name, body, font_path, size, location, m, extrude=0.06, spacing=1.0):
    """Extruded text standing upright, facing -Y."""
    cu = bpy.data.curves.new(name, type="FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(font_path)
    cu.size = size
    cu.extrude = extrude
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_character = spacing
    ob = bpy.data.objects.new(name + "_curve", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    me.materials.append(m)
    tob = bpy.data.objects.new(name, me)
    tob.location = location
    tob.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.scene.collection.objects.link(tob)
    return tob


def export_glb(path):
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True,
                              export_skins=True, export_animations=False, export_apply=False,
                              export_texcoords=True, export_normals=True,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False)
