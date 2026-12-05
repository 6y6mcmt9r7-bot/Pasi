import os
"""Clay-style building blocks for the 'Opa Heinz' shorts (Blender 5.x, bpy).

Everything is procedural: characters, props and sets are assembled from
primitives with a clay material (soft subsurface, fingerprint bump).
"""
import math
import random

import bpy
import bmesh
from mathutils import Vector

FPS = 12
RES = (720, 1280)


# ---------------------------------------------------------------- scene ---
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 10
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.render.image_settings.file_format = 'PNG'
    import os
    if os.environ.get("PREVIEW"):
        sc.render.resolution_percentage = 50
        sc.cycles.samples = 6
    sc.cycles.samples = 10 if not os.environ.get("PREVIEW") else 8
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 1
    if not os.environ.get("PREVIEW"):
        sc.render.resolution_percentage = 80  # 576x1024, upscaled in post (same as the reference)
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_adaptive_sampling = True
    sc.view_settings.view_transform = 'Standard'
    for lk in ('Medium Contrast',):
        try:
            sc.view_settings.look = lk
            break
        except TypeError:
            pass
    # thin dark outlines like the reference (Freestyle)
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.8 * sc.render.resolution_percentage / 100
    fs = sc.view_layers[0].freestyle_settings
    fs.crease_angle = math.radians(120)
    ls = fs.linesets[0]
    ls.select_by_visibility = True
    ls.select_by_edge_types = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = False
    ls.select_external_contour = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("outline")
    ls.linestyle.color = (0.09, 0.05, 0.04)
    ls.linestyle.alpha = 0.85
    ls.linestyle.thickness = 1.0
    w = bpy.data.worlds.new("world")
    sc.world = w
    w.use_nodes = True
    return sc


def world_color(rgb, strength=0.6):
    w = bpy.context.scene.world
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*rgb, 1)
    bg.inputs[1].default_value = strength


# ------------------------------------------------------------ materials ---
_MATS = {}


def clay(name, rgb, rough=0.55, sss=0.12, bump=0.12, gloss=False):
    key = (name, tuple(rgb), rough, gloss)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = 0.12 if gloss else rough
    p.inputs["Subsurface Weight"].default_value = sss
    p.inputs["Subsurface Radius"].default_value = (0.4, 0.2, 0.1)
    p.inputs["Subsurface Scale"].default_value = 0.05
    if bump > 0 and not gloss:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 38.0
        n.inputs["Detail"].default_value = 6.0
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = 0.02
        nt.links.new(n.outputs["Fac"], b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    _MATS[key] = m
    return m


def emit(name, rgb, strength=3.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Emission Color"].default_value = (*rgb, 1)
    p.inputs["Emission Strength"].default_value = strength
    return m


def glass(name="glass", rgb=(0.6, 0.75, 0.9), alpha=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = 0.05
    p.inputs["Alpha"].default_value = alpha
    return m


# ------------------------------------------------------------ primitives ---
def _finish(o, mat, smooth=True, sub=0, parent=None):
    if mat:
        o.data.materials.append(mat)
    if smooth:
        for poly in o.data.polygons:
            poly.use_smooth = True
    if sub:
        m = o.modifiers.new("sub", 'SUBSURF')
        m.levels = sub
        m.render_levels = sub
    if parent:
        _parent_keep(o, parent)
    return o


def sphere(loc, r=1.0, scale=(1, 1, 1), mat=None, parent=None, seg=32, name="sph"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    return _finish(o, mat, parent=parent)


def box(loc, size=(1, 1, 1), mat=None, parent=None, bevel=0.05, name="box", rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("bev", 'BEVEL')
        b.width = bevel
        b.segments = 4
        b.limit_method = 'NONE'
    return _finish(o, mat, parent=parent)


def cyl(loc, r=0.1, depth=1.0, mat=None, parent=None, rot=(0, 0, 0), name="cyl", verts=32, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    if bevel:
        b = o.modifiers.new("bev", 'BEVEL')
        b.width = bevel
        b.segments = 3
        b.limit_method = 'ANGLE'
    return _finish(o, mat, parent=parent)


def torus(loc, R=0.5, r=0.08, mat=None, parent=None, rot=(0, 0, 0), name="tor", half=False):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot,
                                     major_segments=48, minor_segments=16)
    o = bpy.context.object
    o.name = name
    if half:  # keep the lower half: a smile
        bm = bmesh.new()
        bm.from_mesh(o.data)
        kill = [v for v in bm.verts if v.co.y > 0.02]
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        bm.to_mesh(o.data)
        bm.free()
    return _finish(o, mat, parent=parent)


def capsule(a, b, r, mat, parent=None, name="cap"):
    """Single-mesh capsule between points a and b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=(0, 0, 0))
    o = bpy.context.object
    o.name = name
    for v in o.data.vertices:
        if v.co.z > 1e-5:
            v.co.z += L / 2
        elif v.co.z < -1e-5:
            v.co.z -= L / 2
    o.location = (a + b) / 2
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return _finish(o, mat, parent=parent)


def empty(loc, name="e", parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if parent:
        _parent_keep(o, parent)
    return o


def _parent_keep(child, parent):
    bpy.context.view_layer.update()
    mw = child.matrix_world.copy()
    child.parent = parent
    child.matrix_world = mw


def text3d(body, loc, size=0.5, mat=None, rot=(math.radians(90), 0, 0), extrude=0.02, parent=None,
           align='CENTER', font=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = body
    o.data.size = size
    o.data.extrude = extrude
    o.data.align_x = align
    o.data.align_y = 'CENTER'
    if font:
        o.data.font = bpy.data.fonts.load(font)
    if mat:
        o.data.materials.append(mat)
    if parent:
        _parent_keep(o, parent)
    return o


# ------------------------------------------------------------ keyframes ---
def key(obj, path, frame, value, interp='BEZIER'):
    setattr(obj, path, value) if not isinstance(value, (list, tuple)) else setattr(obj, path, value)
    obj.keyframe_insert(data_path=path, frame=frame)


def keys(obj, path, pairs):
    for f, v in pairs:
        setattr(obj, path, v)
        obj.keyframe_insert(data_path=path, frame=f)


def key_idx(obj, path, idx, pairs):
    for f, v in pairs:
        getattr(obj, path)[idx] = v
        obj.keyframe_insert(data_path=path, index=idx, frame=f)


# ------------------------------------------------------------ characters ---
SKIN = (0.80, 0.50, 0.32)
SKIN_OLD = (0.88, 0.62, 0.48)
SKIN_PR = (0.84, 0.58, 0.40)


class Char:
    """A clay figure. root -> body; head_pivot -> head parts; arm pivots."""

    def __init__(self, name, loc=(0, 0, 0), skin=SKIN, top=(0.12, 0.28, 0.85), pants=(0.55, 0.55, 0.58),
                 shoes=(0.95, 0.95, 0.95), hair='curly', pupils=0.11, mustache=None, glasses=False,
                 cap=False, tie=False, seated=False, rot_z=0.0, belly=1.0, seed=1, tired=False, hearing_aid=False):
        self.name = name
        self.root = empty((0, 0, 0), name + "_root")
        self._loc, self._rot = loc, rot_z
        skin_m = clay(name + "_skin", skin, sss=0.25)
        top_m = clay(name + "_top", top)
        pants_m = clay(name + "_pants", pants)
        shoe_m = clay(name + "_shoe", shoes)
        dark = clay("dark", (0.04, 0.03, 0.03), rough=0.3)
        white = clay("eyewhite", (0.97, 0.97, 0.95), rough=0.15, bump=0)
        R = self.root

        # legs / shoes
        if seated:
            for sx in (-0.2, 0.2):
                capsule((sx, 0, 0.55), (sx, -0.55, 0.5), 0.15, pants_m, R, name + "_thigh")
                capsule((sx, -0.6, 0.5), (sx, -0.65, 0.1), 0.14, pants_m, R, name + "_shin")
                sphere((sx, -0.75, 0.08), 0.17, (1, 1.5, 0.6), shoe_m, R, name="shoe")
        else:
            for sx in (-0.2, 0.2):
                capsule((sx, 0, 0.2), (sx, 0, 0.6), 0.15, pants_m, R, name + "_leg")
                sphere((sx, -0.08, 0.1), 0.18, (1, 1.5, 0.65), shoe_m, R, name="shoe")
        bz = 0.55 if not seated else 0.55
        # torso
        self.torso = sphere((0, 0, bz + 0.5), 0.55, (1.0 * belly, 0.85 * belly, 1.0), top_m, R, name=name + "_torso")
        if top == (0.12, 0.28, 0.85):  # hoodie strings + pocket
            for sx in (-0.1, 0.1):
                capsule((sx, -0.44, bz + 0.85), (sx, -0.47, bz + 0.6), 0.025, white, R, "string")
            sphere((0, -0.43, bz + 0.3), 0.3, (1.1, 0.25, 0.45), top_m, R, name="pocket")
        if tie:
            box((0, -0.44, bz + 0.88), (0.22, 0.1, 0.12), white, R, 0.03, "collar")
            box((0, -0.47, bz + 0.6), (0.09, 0.04, 0.4), clay("tie", (0.6, 0.08, 0.08)), R, 0.02, "tie")
            for z in (0.55, 0.35):
                sphere((0.22, -0.45, bz + z), 0.035, mat=dark, parent=R, name="button")

        # arms (pivot at shoulder)
        self.arms = []
        for side in (-1, 1):
            piv = empty((side * 0.5, 0, bz + 0.85), f"{name}_arm{side}", R)
            capsule((side * 0.5, 0, bz + 0.85), (side * 0.62, -0.05, bz + 0.3), 0.13, top_m, piv, "arm")
            sphere((side * 0.64, -0.06, bz + 0.18), 0.15, mat=skin_m, parent=piv, name="hand")
            self.arms.append(piv)

        # head
        hz = bz + 1.55
        self.head = empty((0, 0, bz + 1.05), name + "_head", R)
        H = self.head
        sphere((0, 0, hz), 0.62, (1, 0.95, 0.95), skin_m, H, name=name + "_skull", seg=48)
        sphere((0, -0.6, hz - 0.08), 0.13, (1, 0.9, 0.85), clay(name + "_nose", tuple(min(1, c * 1.08) for c in skin) if skin != SKIN else (0.93, 0.58, 0.5), sss=0.3), H, name="nose")
        for sx in (-0.62, 0.62):
            sphere((sx, 0, hz - 0.02), 0.12, (0.5, 1, 1), skin_m, H, name="ear")
        # eyes
        self.pupils = []
        self.eyes = []
        for sx in (-0.22, 0.22):
            e = sphere((sx, -0.5, hz + 0.08), 0.17, (1, 0.6, 1.1), white, H, name="eye")
            p = sphere((sx * 1.0, -0.6, hz + 0.07), pupils, (1, 0.4, 1), dark, H, name="pupil")
            hl = sphere((sx + 0.04, -0.66, hz + 0.13), 0.03, mat=emit("hl", (1, 1, 1), 2), parent=H, name="hl")
            self.eyes.append(e)
            self.pupils.append(p)
        if tired:  # purple eye bags
            bag = clay("eyebag", (0.45, 0.25, 0.42), sss=0.2)
            for sx in (-0.22, 0.22):
                sphere((sx, -0.47, hz - 0.08), 0.14, (1.1, 0.4, 0.45), bag, H, name="bag")
        if hearing_aid:
            sphere((0.66, -0.05, hz + 0.02), 0.07, (0.7, 1, 1.2), clay("aid", (0.85, 0.65, 0.55), gloss=True), H, name="aid")
        # brows
        self.brows = []
        for sx in (-0.23, 0.23):
            b = capsule((sx - 0.09, -0.55, hz + 0.32), (sx + 0.09, -0.55, hz + 0.3 + (0.02 if sx > 0 else 0.02)),
                        0.035, dark if hair != 'old' else clay("whitehair", (0.92, 0.92, 0.9)), H, "brow")
            self.brows.append(b)
        # mouth
        self.mouth = torus((0, -0.53, hz - 0.28), 0.17, 0.035, clay("lip", (0.55, 0.08, 0.1)), H,
                           rot=(math.radians(90), 0, 0), name="mouth", half=True)
        self.teeth = box((0, -0.55, hz - 0.33), (0.22, 0.04, 0.07), white, H, 0.02, "teeth")
        # hair
        rnd = random.Random(seed)
        if hair == 'curly':
            hm = clay(name + "_hair", (0.22, 0.12, 0.07))
            for i in range(70):
                th = rnd.uniform(0, 2 * math.pi)
                ph = rnd.uniform(0.0, 1.25)
                if math.sin(th) < -0.3 and ph > 0.85:  # keep forehead free
                    continue
                d = Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
                c = Vector((0, 0, hz)) + d * 0.6
                sphere(c, rnd.uniform(0.14, 0.2), mat=hm, parent=H, seg=16, name="curl")
        elif hair == 'neat':
            hm = clay(name + "_hair", (0.18, 0.12, 0.08))
            sphere((0, 0.05, hz + 0.12), 0.64, (1.02, 1.0, 0.85), hm, H, name="hairdome")
            box((0, -0.28, hz + 0.48), (0.9, 0.5, 0.18), hm, H, 0.08, "fringe")
        elif hair == 'old':
            hm = clay("whitehair", (0.92, 0.92, 0.9))
            for sx in (-0.55, 0.55):
                sphere((sx, 0.15, hz + 0.12), 0.2, (0.8, 1.3, 1), hm, H, name="tuft")
        if mustache:
            mm = clay(name + "_must", mustache)
            for sx in (-0.13, 0.13):
                sphere((sx, -0.6, hz - 0.2), 0.12, (1.3, 0.6, 0.55), mm, H, name="must")
        if glasses:
            gm = clay("frame", (0.1, 0.1, 0.1), rough=0.3)
            self.glasses = empty((0, -0.66, hz + 0.08), name + "_glasses", H)
            for sx in (-0.22, 0.22):
                torus((sx, -0.66, hz + 0.08), 0.15, 0.022, gm, self.glasses, rot=(math.radians(90), 0, 0), name="lens")
            capsule((-0.07, -0.68, hz + 0.1), (0.07, -0.68, hz + 0.1), 0.02, gm, self.glasses, "bridge")
        if cap:  # flat cap (Schiebermuetze)
            cm = clay("capm", (0.38, 0.33, 0.26))
            sphere((0, 0.04, hz + 0.3), 0.66, (1.02, 1.05, 0.55), cm, H, name="cap")
            sphere((0, -0.45, hz + 0.33), 0.4, (1.0, 0.8, 0.18), cm, H, name="brim")
        self.hz = hz
        self.bz = bz
        self.root.location = loc
        self.root.rotation_euler[2] = rot_z
        bpy.context.view_layer.update()

    # ---- animation helpers -------------------------------------------
    def blink(self, frames):
        for e in self.eyes:
            for f in frames:
                keys_idx = [(f - 1, 1.1), (f, 0.1), (f + 1, 1.1)]
                key_idx(e, "scale", 2, keys_idx)

    def pupil_size(self, pairs):
        for p in self.pupils:
            for f, s in pairs:
                p.scale = (s, 0.4, s)
                p.keyframe_insert("scale", frame=f)

    def nod(self, f0, f1, amp=0.08, period=6):
        f = f0
        sgn = 1
        while f <= f1:
            self.head.rotation_euler[0] = sgn * amp
            self.head.keyframe_insert("rotation_euler", index=0, frame=f)
            sgn = -sgn
            f += period // 2

    def wobble(self, f0, f1, amp=0.05, period=8, axis=1):
        f = f0
        sgn = 1
        while f <= f1:
            self.head.rotation_euler[axis] = sgn * amp
            self.head.keyframe_insert("rotation_euler", index=axis, frame=f)
            sgn = -sgn
            f += period // 2

    def talk(self, f0, f1, period=3):
        f = f0
        o = True
        while f <= f1:
            self.mouth.scale = (1, 1, 1.0 if o else 0.4)
            self.mouth.keyframe_insert("scale", frame=f)
            o = not o
            f += max(1, period // 2) if o else period - period // 2
        self.mouth.scale = (1, 1, 1)
        self.mouth.keyframe_insert("scale", frame=f1 + 1)

    def arm(self, side, pairs):
        """side: 0 = character's right (-x), 1 = left (+x). pairs (frame, (rx, ry, rz))."""
        a = self.arms[side]
        for f, r in pairs:
            a.rotation_euler = r
            a.keyframe_insert("rotation_euler", frame=f)

    def sweat(self, n=2, seed=3):
        rnd = random.Random(seed)
        m = clay("sweat", (0.6, 0.85, 1.0), gloss=True)
        drops = []
        for i in range(n):
            x = rnd.uniform(-0.35, 0.35)
            sx = 0.42 if i % 2 == 0 else -0.42
            drops.append(sphere((sx + rnd.uniform(-0.05, 0.05), -0.4, self.hz + 0.2 - i * 0.08), 0.07,
                                (0.8, 0.6, 1.3), m, self.head, name="drop"))
        return drops


# --------------------------------------------------------------- lights ---
def three_point(target=(0, 0, 1.5), key_e=320, warm=(1.0, 0.88, 0.75), cool=(0.7, 0.8, 1.0)):
    def area(loc, e, col, size):
        bpy.ops.object.light_add(type='AREA', location=loc)
        l = bpy.context.object
        l.data.energy = e
        l.data.color = col
        l.data.size = size
        d = Vector(target) - Vector(loc)
        l.rotation_mode = 'QUATERNION'
        l.rotation_quaternion = d.to_track_quat('-Z', 'Y')
        return l
    t = Vector(target)
    area(t + Vector((-3, -4, 3)), key_e, warm, 3)
    area(t + Vector((4, -3, 1)), key_e * 0.35, cool, 4)
    area(t + Vector((1, 4, 3)), key_e * 0.6, (1, 1, 1), 2)


def camera(loc, target, lens=40):
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = lens
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = loc
    tgt = empty(target, "cam_target")
    c = cam.constraints.new('TRACK_TO')
    c.target = tgt
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = tgt
    cam.data.dof.aperture_fstop = 2.8
    return cam, tgt


def shake(cam, f0, f1, amp=0.03, seed=0):
    rnd = random.Random(seed)
    base = cam.location.copy()
    for f in range(f0, f1 + 1, 1):
        cam.location = base + Vector((rnd.uniform(-amp, amp), 0, rnd.uniform(-amp, amp)))
        cam.keyframe_insert("location", frame=f)


# ----------------------------------------------------------------- sets ---
def floor(rgb=(0.6, 0.6, 0.62), size=40, z=0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    o = bpy.context.object
    o.data.materials.append(clay("floor", rgb, bump=0.05))
    return o


def wall(rgb, y=2.5, w=20, h=10, x=0):
    return box((x, y, h / 2), (w, 0.2, h), clay("wall" + str(rgb), rgb, bump=0.03), bevel=0)


def room_night():
    world_color((0.05, 0.05, 0.12), 0.3)
    floor((0.55, 0.32, 0.2))
    wall((0.42, 0.32, 0.62), y=1.6)
    # window with moon
    box((1.6, 1.48, 2.9), (1.4, 0.05, 1.2), clay("night", (0.03, 0.05, 0.2), bump=0), bevel=0)
    for x in (0.9, 2.3):
        box((x, 1.45, 2.9), (0.08, 0.08, 1.3), clay("frame_w", (0.95, 0.95, 0.95)), bevel=0.02)
    for z in (2.25, 3.55):
        box((1.6, 1.45, z), (1.48, 0.08, 0.08), clay("frame_w", (0.95, 0.95, 0.95)), bevel=0.02)
    sphere((2.0, 1.42, 3.2), 0.16, (1, 0.2, 1), emit("moon", (1, 0.95, 0.8), 4))
    # couch
    cm = clay("couch", (0.12, 0.42, 0.3))
    box((0, 0.9, 0.45), (3.2, 1.0, 0.5), cm, bevel=0.15)
    box((0, 1.3, 1.05), (3.2, 0.35, 1.0), cm, bevel=0.15)
    for x in (-1.6, 1.6):
        box((x, 0.9, 0.8), (0.35, 1.0, 0.7), cm, bevel=0.12)
    # coffee table
    tm = clay("table", (0.92, 0.92, 0.9))
    box((0, -0.6, 0.62), (1.6, 0.8, 0.08), tm, bevel=0.03)
    for x in (-0.7, 0.7):
        for y in (-0.9, -0.3):
            cyl((x, y, 0.3), 0.05, 0.6, clay("leg", (0.3, 0.3, 0.3)))
    # energy cans
    for i, col in enumerate([(0.1, 0.6, 0.2), (0.9, 0.7, 0.1), (0.15, 0.3, 0.9)]):
        cyl((-0.4 + i * 0.25, -0.7, 0.78), 0.06, 0.24, clay("can%d" % i, col, gloss=True))
    # lamp
    bpy.ops.object.light_add(type='POINT', location=(-2.0, 0.2, 2.6))
    l = bpy.context.object
    l.data.energy = 250
    l.data.color = (1.0, 0.55, 0.85)


def road_world(scroll_frames=60, speed=1.0, lanes=3):
    """Autobahn: asphalt, dashed lanes, guardrails, grass, trees. Returns the scroll group."""
    world_color((0.55, 0.75, 0.98), 0.55)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.01))
    bpy.context.object.data.materials.append(clay("grass", (0.32, 0.6, 0.25)))
    grp = empty((0, 0, 0), "scroll")
    asphalt = clay("asphalt", (0.28, 0.28, 0.3), bump=0.2)
    box((0, 0, 0.0), (lanes * 3.6 + 1.0, 400, 0.04), asphalt, bevel=0)
    lm = clay("lane", (0.97, 0.97, 0.97), bump=0)
    for i in range(1, lanes):
        x = -lanes * 1.8 + i * 3.6
        for y in range(-60, 140, 6):
            box((x, y, 0.03), (0.15, 2.6, 0.01), lm, grp, bevel=0)
    rail = clay("rail", (0.75, 0.77, 0.8), rough=0.35)
    for x in (-lanes * 1.8 - 0.8, lanes * 1.8 + 0.8):
        box((x, 0, 0.7), (0.08, 400, 0.3), rail, bevel=0.02)
        for y in range(-60, 140, 4):
            box((x, y, 0.35), (0.1, 0.1, 0.7), rail, grp, bevel=0.01)
    rnd = random.Random(5)
    trunk = clay("trunk", (0.4, 0.25, 0.15))
    leaf = clay("leaf", (0.2, 0.5, 0.2))
    for y in range(-40, 160, 7):
        for side in (-1, 1):
            x = side * rnd.uniform(9, 16)
            cyl((x, y, 0.8), 0.18, 1.6, trunk, grp)
            sphere((x, y, 2.3), rnd.uniform(0.9, 1.3), mat=leaf, parent=grp, seg=16)
    for f in (1, scroll_frames):
        grp.location[1] = -(f - 1) * speed
        grp.keyframe_insert("location", index=1, frame=f)
    fc = grp.animation_data.action.fcurves if hasattr(grp.animation_data.action, "fcurves") else None
    set_linear(grp)
    return grp


def set_linear(obj):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    act = ad.action
    curves = []
    if hasattr(act, "fcurves"):
        curves = list(act.fcurves)
    else:  # Blender 5 layered actions
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    curves += list(cb.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


def car(loc=(0, 0, 0), color=(0.92, 0.92, 0.94), rot_z=0.0, sign=True, name="car"):
    root = empty((0, 0, 0), name)
    body = clay(name + "_body", color, rough=0.3)
    win = clay("window", (0.15, 0.22, 0.35), gloss=True)
    tire = clay("tire", (0.08, 0.08, 0.08))
    rim = clay("rim", (0.75, 0.75, 0.78), rough=0.3)
    box((0, 0, 0.75), (1.9, 4.2, 0.8), body, root, 0.3, "chassis")
    box((0, 0.25, 1.45), (1.7, 2.2, 0.75), body, root, 0.3, "cabin")
    box((0, -0.88, 1.45), (1.55, 0.05, 0.6), win, root, 0.08, "windshield", rot=(math.radians(-25), 0, 0))
    box((0, 1.38, 1.45), (1.5, 0.05, 0.55), win, root, 0.08, "rearwin", rot=(math.radians(25), 0, 0))
    for sx in (-0.86, 0.86):
        box((sx, 0.25, 1.48), (0.05, 1.9, 0.5), win, root, 0.06, "sidewin")
        for sy in (-1.35, 1.35):
            cyl((sx * 1.04, sy, 0.42), 0.4, 0.3, tire, root, rot=(0, math.radians(90), 0), name="tire")
            cyl((sx * 1.1, sy, 0.42), 0.22, 0.1, rim, root, rot=(0, math.radians(90), 0), name="rim")
    for sx in (-0.6, 0.6):
        sphere((sx, -2.08, 0.85), 0.16, (1, 0.4, 0.8), emit("head_l", (1, 0.95, 0.8), 2), root, name="headl")
        sphere((sx, 2.08, 0.85), 0.14, (1, 0.4, 0.7), emit("tail_l", (1, 0.1, 0.05), 2), root, name="taill")
    if sign:
        box((0, 0.25, 2.0), (0.9, 0.35, 0.3), clay("sign", (0.98, 0.85, 0.1)), root, 0.06, "roofsign")
        for sgn in (-1, 1):
            text3d("FAHRSCHULE", (0, 0.25 + sgn * 0.18, 2.0), 0.12, clay("signtxt", (0.05, 0.05, 0.05)),
                   rot=(math.radians(90), 0, 0 if sgn < 0 else math.pi), parent=root, extrude=0.005)
    root.location = loc
    root.rotation_euler[2] = rot_z
    bpy.context.view_layer.update()
    return root


def car_interior(driver_side=-1):
    """Interior seen from the front. Returns dict of props."""
    d = {}
    dash = clay("dash", (0.2, 0.2, 0.22))
    seat = clay("seat", (0.15, 0.15, 0.17))
    box((0, -1.2, 1.2), (3.0, 0.8, 0.35), dash, bevel=0.15, name="dash")
    for x in (-0.75, 0.75):
        box((x, 0.5, 0.8), (0.95, 0.9, 0.3), seat, bevel=0.12)
        box((x, 0.95, 1.6), (0.9, 0.25, 1.3), seat, bevel=0.15)
        box((x, 0.95, 2.45), (0.5, 0.2, 0.35), seat, bevel=0.1)
    d['wheel'] = torus((-0.75, -0.75, 1.65), 0.38, 0.05, clay("wheel", (0.1, 0.1, 0.1)),
                       rot=(math.radians(70), 0, 0), name="steer")
    d['mirror'] = box((0, -1.1, 2.85), (0.6, 0.08, 0.2), clay("mirror", (0.15, 0.15, 0.15)), bevel=0.05, name="rvmirror")
    box((0, -1.06, 2.85), (0.52, 0.02, 0.14), clay("mirrorglass", (0.8, 0.85, 0.9), gloss=True), d['mirror'], 0.02)
    roof = clay("roof", (0.85, 0.85, 0.85))
    box((0, 0, 3.1), (3.2, 3.5, 0.1), roof, bevel=0)
    for x in (-1.55, 1.55):
        box((x, -1.0, 2.2), (0.12, 0.12, 1.9), roof, bevel=0.03, rot=(math.radians(-20), 0, 0))
    return d


def rollator(loc, parent=None):
    r = empty((0, 0, 0), "rollator")
    tube = clay("tube", (0.85, 0.15, 0.12), rough=0.3)
    tire = clay("tire", (0.08, 0.08, 0.08))
    for sx in (-0.35, 0.35):
        capsule((sx, 0.2, 0.15), (sx, 0.0, 1.0), 0.03, tube, r, "rtube")
        capsule((sx, -0.35, 0.15), (sx, -0.1, 1.0), 0.03, tube, r, "rtube")
        for sy in (0.2, -0.35):
            cyl((sx, sy, 0.12), 0.12, 0.06, tire, r, rot=(0, math.radians(90), 0), name="rwheel")
    capsule((-0.38, -0.05, 1.0), (0.38, -0.05, 1.0), 0.035, clay("grip", (0.1, 0.1, 0.1)), r, "grip")
    box((0, -0.12, 0.55), (0.6, 0.35, 0.25), clay("basket", (0.25, 0.25, 0.25)), r, 0.03, "basket")
    r.location = loc
    bpy.context.view_layer.update()
    if parent:
        _parent_keep(r, parent)
    return r


def bowling_set():
    world_color((0.08, 0.02, 0.15), 0.4)
    floor((0.15, 0.1, 0.2))
    wall((0.18, 0.06, 0.32), y=8, w=30)
    lane = clay("lane_wood", (0.82, 0.6, 0.35), rough=0.25)
    for x in (-2.2, 0, 2.2):
        box((x, 3, 0.02), (1.6, 12, 0.04), lane, bevel=0)
    pin = clay("pin", (0.97, 0.97, 0.95), rough=0.2)
    red = clay("pinred", (0.8, 0.05, 0.05), rough=0.2)
    for i, (px, py) in enumerate([(0, 0), (-0.2, 0.3), (0.2, 0.3), (-0.4, 0.6), (0, 0.6), (0.4, 0.6)]):
        g = empty((px, 7 + py, 0), "pin%d" % i)
        sphere((px, 7 + py, 0.25), 0.13, (1, 1, 1.6), pin, g, seg=24)
        sphere((px, 7 + py, 0.62), 0.07, (1, 1, 1.4), pin, g, seg=24)
        cyl((px, 7 + py, 0.5), 0.065, 0.05, red, g)
    for x, col in ((-5, (1.0, 0.1, 0.6)), (5, (0.1, 0.8, 1.0))):
        box((x, 7.8, 3.5), (3.5, 0.05, 0.15), emit("neon%s" % x, col, 8), bevel=0)
    text3d("KEGELN", (0, 7.85, 4.2), 0.9, emit("neontxt", (1.0, 0.85, 0.1), 6), extrude=0.02)


def confetti(center, n=120, f0=1, f1=24, seed=7, spread=3.0):
    rnd = random.Random(seed)
    cols = [(1, 0.2, 0.4), (0.2, 0.7, 1), (1, 0.85, 0.1), (0.3, 0.9, 0.3), (1, 0.5, 0.1)]
    mats = [clay("conf%d" % i, c, bump=0) for i, c in enumerate(cols)]
    cx, cy, cz = center
    for i in range(n):
        o = box((cx, cy, cz), (0.12, 0.02, 0.08), mats[i % len(mats)], bevel=0, name="conf")
        start = Vector((cx + rnd.uniform(-spread, spread), cy + rnd.uniform(-1, 1), cz + rnd.uniform(1.5, 3.5)))
        end = start + Vector((rnd.uniform(-0.5, 0.5), 0, -rnd.uniform(3, 5)))
        o.location = start
        o.rotation_euler = (rnd.uniform(0, 6), rnd.uniform(0, 6), 0)
        o.keyframe_insert("location", frame=f0)
        o.keyframe_insert("rotation_euler", frame=f0)
        o.location = end
        o.rotation_euler = (rnd.uniform(0, 12), rnd.uniform(0, 12), rnd.uniform(0, 6))
        o.keyframe_insert("location", frame=f1)
        o.keyframe_insert("rotation_euler", frame=f1)


def phone(loc, parent=None):
    p = empty(loc, "phone", parent)
    box(loc, (0.28, 0.04, 0.5), clay("phonebody", (0.1, 0.1, 0.12), rough=0.3), p, 0.04)
    box((loc[0], loc[1] - 0.025, loc[2]), (0.24, 0.01, 0.44), emit("screen", (0.6, 0.8, 1.0), 1.5), p, 0.02)
    return p


def render_shot(outdir, f0, f1):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = f0, f1
    sc.frame_step = int(os.environ.get("STEP", "1"))  # STEP=2: render on twos (claymation look, half the time)
    sc.render.filepath = outdir.rstrip("/") + "/"
    sc.render.use_overwrite = False  # resume: keep frames already on disk
    sc.render.use_placeholder = False
    bpy.ops.render.render(animation=True)


def outline_hulls(thickness=0.014, max_dim=7.0, color=(0.09, 0.05, 0.04)):
    """Cheap toon outlines (inverted hull): a flipped, slightly larger shell per mesh whose camera-facing side is
    transparent, so only the rim shows. About half the cost of Freestyle in Cycles."""
    m = bpy.data.materials.get("outline_hull")
    if m is None:
        m = bpy.data.materials.new("outline_hull")
        m.use_nodes = True
        nt = m.node_tree
        for nd in list(nt.nodes):
            nt.nodes.remove(nd)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*color, 1)
        em.inputs["Strength"].default_value = 1.0
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        lp = nt.nodes.new("ShaderNodeLightPath")
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        nt.links.new(lp.outputs["Is Camera Ray"], inv.inputs[1])
        mx = nt.nodes.new("ShaderNodeMath")
        mx.operation = 'MAXIMUM'
        nt.links.new(geo.outputs["Backfacing"], mx.inputs[0])
        nt.links.new(inv.outputs["Value"], mx.inputs[1])
        nt.links.new(mx.outputs["Value"], mix.inputs["Fac"])  # only camera rays see the dark rim
        nt.links.new(em.outputs["Emission"], mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    done = set()
    for o in bpy.data.objects:
        if o.type not in ('MESH', 'FONT') or o.data in done:
            continue
        if max(o.dimensions) > max_dim or min(o.dimensions) < 1e-4 and o.type == 'MESH' and len(o.data.polygons) <= 1:
            continue
        if o.type == 'FONT':
            continue
        done.add(o.data)
        mats = o.data.materials
        if len(mats) == 0:
            continue
        if m.name not in [x.name for x in mats if x]:
            mats.append(m)
        s = o.modifiers.new("hull", 'SOLIDIFY')
        sc = max(o.scale) if max(o.scale) > 0 else 1.0
        s.thickness = thickness / sc
        s.offset = 1.0
        s.use_flip_normals = True
        s.use_rim = False
        s.material_offset = len(mats) - 1
    return m
