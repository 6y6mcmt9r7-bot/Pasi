"""Detailed clay character (v2): iris eyes with lids, grin with teeth, hoodie details,
mitten hands, sneakers. Same public API as the v1 Char so shots keep working:
root, torso, arms, head, eyes, pupils, brows, mouth, teeth, glasses, hz, bz,
blink(), pupil_size(), nod(), wobble(), talk(), arm(), sweat(), look()."""
import math
import random

import bpy
import bmesh
from mathutils import Vector

from claylib import (clay, emit, sphere, box, cyl, torus, capsule, empty, _parent_keep, key_idx)

R = math.radians
ALL = []  # every character built in this scene (for idle animation)


def _bend(o, k=1.0, axis_out=2):
    """Bend a mesh into a smile: z += k * x^2 (in local coords)."""
    for v in o.data.vertices:
        v.co.z += k * v.co.x ** 2


def _half(o, keep_above=0.0):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    kill = [v for v in bm.verts if v.co.z < keep_above - 1e-4]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(o.data)
    bm.free()


def _cap(c, r, ang, mat):
    """Spherical cap facing -y (for iris/pupil) centred on c."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=36, radius=r, location=c, rotation=(R(90), 0, 0))
    o = bpy.context.object
    # after the 90deg X rotation the mesh +z pole points to world -y
    bm = bmesh.new()
    bm.from_mesh(o.data)
    kill = [v for v in bm.verts if v.co.z < r * math.cos(ang) - 1e-5]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.append(mat)
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o


def _subsurf(o, lv=2):
    m = o.modifiers.new("sub", 'SUBSURF')
    m.levels = m.render_levels = lv
    return o


def skin_mat(name, rgb, stubble=False):
    """Skin clay with fine freckle/stubble dots on the lower face (object space)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = 0.6
    p.inputs["Subsurface Weight"].default_value = 0.2
    p.inputs["Subsurface Radius"].default_value = (0.5, 0.25, 0.12)
    p.inputs["Subsurface Scale"].default_value = 0.05
    base = (*rgb, 1)
    dark = (rgb[0] * 0.62, rgb[1] * 0.55, rgb[2] * 0.5, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 55.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    dots = nt.nodes.new("ShaderNodeMapRange")  # distance < 0.12 -> 1
    dots.inputs["From Min"].default_value = 0.16
    dots.inputs["From Max"].default_value = 0.10
    nt.links.new(vor.outputs["Distance"], dots.inputs["Value"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    zone = nt.nodes.new("ShaderNodeMapRange")  # lower face only
    zone.inputs["From Min"].default_value = -0.05 if stubble else -0.02
    zone.inputs["From Max"].default_value = -0.25 if stubble else -0.12
    zone.inputs["To Max"].default_value = 0.85 if stubble else 0.35
    nt.links.new(sep.outputs["Z"], zone.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = 'MULTIPLY'
    nt.links.new(dots.outputs["Result"], mul.inputs[0])
    nt.links.new(zone.outputs["Result"], mul.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = base
    mix.inputs["B"].default_value = dark
    nt.links.new(mul.outputs["Value"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
    return m


class Char:
    def __init__(self, name, loc=(0, 0, 0), skin=(0.80, 0.50, 0.32), top=(0.03, 0.12, 0.7),
                 pants=(0.55, 0.55, 0.58), shoes=(0.95, 0.95, 0.95), hair='curly', pupils=0.11, mustache=None,
                 glasses=False, cap=False, tie=False, seated=False, rot_z=0.0, belly=1.0, seed=1, tired=False,
                 hearing_aid=False, outfit=None, iris=(0.35, 0.45, 0.55), lids=0.0, piercing=False,
                 stubble=False, eye_scale=1.0, hair_col=None):
        self.name = name
        self.root = empty((0, 0, 0), name + "_root")
        self.body = empty((0, 0, 0), name + "_body", self.root)  # idle sway pivot
        B = self.body
        outfit = outfit or ('hoodie' if not tie else 'shirt')
        self.outfit = outfit
        skin_m = skin_mat(name + "_skin", skin, stubble=stubble)
        top_m = clay(name + "_top", top, bump=0.04, rough=0.75)
        top_d = clay(name + "_topd", tuple(c * 0.8 for c in top), bump=0.04, rough=0.75)
        pants_m = clay(name + "_pants", pants, bump=0.05, rough=0.8)
        shoe_m = clay(name + "_shoe", shoes, bump=0.02, rough=0.5)
        sole_m = clay("sole", (0.97, 0.97, 0.95), bump=0.0, rough=0.5)
        if shoes[0] > 0.8:
            shoe_m = clay(name + "_shoeup", (0.08, 0.08, 0.09), bump=0.02, rough=0.5)
        dark = clay("dark", (0.03, 0.025, 0.025), rough=0.25, bump=0)
        white = clay("eyewhite", (0.97, 0.97, 0.96), rough=0.12, bump=0)
        tooth = clay("tooth", (0.98, 0.97, 0.9), rough=0.2, bump=0)
        metal = clay("metal", (0.8, 0.8, 0.82), rough=0.2, bump=0)
        metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0

        # ---------------- legs / shoes
        self.seated = seated
        if seated:
            for sx in (-0.21, 0.21):
                capsule((sx, 0, 0.55), (sx, -0.55, 0.5), 0.16, pants_m, B, name + "_thigh")
                capsule((sx, -0.6, 0.5), (sx, -0.65, 0.16), 0.15, pants_m, B, name + "_shin")
                torus((sx, -0.65, 0.2), 0.15, 0.045, pants_m, B, name="cuff")
                self._shoe((sx, -0.78, 0.0), shoe_m, sole_m, B)
        else:
            for sx in (-0.21, 0.21):
                capsule((sx, 0, 0.24), (sx, 0, 0.62), 0.16, pants_m, B, name + "_leg")
                torus((sx, 0, 0.26), 0.155, 0.05, pants_m, B, name="cuff")
                self._shoe((sx, -0.1, 0.0), shoe_m, sole_m, B)
        bz = 0.55

        # ---------------- torso
        tw = 1.12 * belly
        self.torso = box((0, 0, bz + 0.52), (tw, 0.82 * belly, 1.02), top_m, B, bevel=0.3, name=name + "_torso")
        _subsurf(self.torso, 2)
        ty = -0.41 * belly  # front surface
        if outfit == 'hoodie':
            # waistband, hood collar, strings, kangaroo pocket
            hem = torus((0, 0, bz + 0.1), 0.5, 0.09, top_m, B, name="hem")
            hem.scale = (tw / 1.0, 0.82 * belly / 0.95, 1)
            hood = torus((0, 0.04, bz + 1.02), 0.32, 0.11, top_d, B, name="hood")
            hood.scale = (1.15, 1.0, 1)
            for sx in (-0.11, 0.11):
                capsule((sx, ty - 0.05, bz + 0.92), (sx, ty - 0.06, bz + 0.6), 0.022, clay("string", (0.75, 0.75, 0.75), bump=0), B, "string")
                cyl((sx, ty - 0.06, bz + 0.55), 0.028, 0.08, metal, B, name="aglet")
            pk = box((0, ty - 0.02, bz + 0.3), (0.62, 0.08, 0.3), top_m, B, bevel=0.07, name="pocket")
            _subsurf(pk, 1)
        elif outfit == 'shirt':
            box((0, ty - 0.02, bz + 0.98), (0.34, 0.12, 0.14), white, B, 0.04, "collar")
            box((0, ty - 0.05, bz + 0.62), (0.1, 0.04, 0.48), clay("tie", (0.62, 0.08, 0.08), bump=0.02), B, 0.02, "tie")
            sphere((0, ty - 0.06, bz + 0.88), 0.06, (1.2, 0.6, 1), clay("tie", (0.62, 0.08, 0.08), bump=0.02), B, name="knot")
            for z in (0.7, 0.48, 0.26):
                sphere((0.24, ty - 0.01, bz + z), 0.035, (1, 0.5, 1), dark, B, name="button")
            sphere((-0.3, ty - 0.01, bz + 0.72), 0.06, (1.2, 0.3, 0.5), top_d, B, name="breastpocket")
        elif outfit == 'cardigan':
            box((0, ty - 0.01, bz + 0.6), (0.1, 0.04, 0.9), top_d, B, 0.02, "placket")
            for z in (0.85, 0.65, 0.45, 0.25):
                sphere((0.0, ty - 0.04, bz + z), 0.04, (1, 0.5, 1), clay("btn", (0.35, 0.25, 0.15), bump=0), B, name="button")
            box((0, ty + 0.02, bz + 0.98), (0.3, 0.1, 0.12), clay("shirtw", (0.9, 0.88, 0.8)), B, 0.04, "collar")
            hem = torus((0, 0, bz + 0.08), 0.5, 0.08, top_d, B, name="hem")
            hem.scale = (tw, 0.82 * belly / 0.95, 1)

        # ---------------- arms (pivot at shoulder)
        self.arms = []
        for side in (-1, 1):
            sx = side * tw * 0.5
            piv = empty((sx, 0, bz + 0.88), f"{name}_arm{side}", B)
            capsule((sx, 0, bz + 0.88), (sx + side * 0.1, -0.05, bz + 0.33), 0.14, top_m, piv, "arm")
            torus((sx + side * 0.1, -0.05, bz + 0.3), 0.12, 0.055, top_d if outfit != 'shirt' else top_m, piv, name="sleevecuff")
            hx, hy, hzz = sx + side * 0.11, -0.06, bz + 0.15
            sphere((hx, hy, hzz), 0.14, (0.95, 0.8, 1.1), skin_m, piv, name="hand")
            sphere((hx - side * 0.1, hy - 0.06, hzz + 0.05), 0.06, (1, 1, 1.25), skin_m, piv, name="thumb")
            self.arms.append(piv)

        # ---------------- head
        hz = bz + 1.62
        self.head = empty((0, 0, bz + 1.05), name + "_head", B)
        H = self.head
        sphere((0, 0, hz - 0.62), 0.22, (1, 1, 1), skin_m, H, name="neck")
        skull = sphere((0, 0, hz), 0.66, (1, 0.95, 0.97), skin_m, H, name=name + "_skull", seg=48)
        fy = -0.62  # face front
        nose_c = (0.95, 0.6, 0.55) if skin[0] < 0.86 else (0.98, 0.66, 0.6)
        sphere((0, fy - 0.04, hz - 0.08), 0.15, (1, 0.9, 0.85), clay(name + "_nose", nose_c, sss=0.3, bump=0.02), H, name="nose")
        if piercing:
            torus((0.0, fy - 0.12, hz - 0.2), 0.035, 0.009, metal, H, rot=(0, R(90), 0), name="ring")
        for sx in (-0.65, 0.65):
            sphere((sx, 0.02, hz - 0.03), 0.13, (0.45, 0.85, 1.05), skin_m, H, name="ear")
        cheek = clay("cheek", (0.95, 0.55, 0.5), sss=0.2, bump=0)
        for sx in (-0.42, 0.42):
            sphere((sx, fy + 0.17, hz - 0.22), 0.08, (1, 0.25, 0.55), cheek, H, name="blush")

        # eyes: pivot at eyeball centre -> eyeball, upper lid dome, iris group (sphere caps)
        self.eyes, self.pupils, self.lids = [], [], []
        er = 0.2 * eye_scale
        iris_m = clay(name + "_iris", iris, rough=0.15, bump=0)
        hl = emit("hl", (1, 1, 1), 3)
        for sx in (-0.24, 0.24):
            c = (sx, fy + 0.15, hz + 0.08)
            ep = empty(c, "eyepiv", H)
            sphere(c, er, mat=white, parent=ep, seg=40, name="eyeball")
            lid = sphere(c, er * 1.07, mat=skin_m, seg=40, name="lid")
            _half(lid, 0.0)
            _parent_keep(lid, ep)
            lid.rotation_euler[0] = R(-45) + R(135) * lids
            self.lids.append(lid)
            ig = empty(c, "irisgrp", ep)
            for rr, ang, mat_, nm in ((er * 1.02, math.asin(min(0.95, (pupils + 0.04) / er)), iris_m, "iris"),
                                      (er * 1.03, math.asin(min(0.9, pupils / er)), dark, "pupil")):
                o = _cap(c, rr, ang, mat_)
                o.name = nm
                _parent_keep(o, ig)
            sphere((sx + 0.06, c[1] - er * 0.93, c[2] + 0.07), 0.034, mat=hl, parent=ig, name="hl")
            sphere((sx - 0.035, c[1] - er * 0.98, c[2] - 0.035), 0.016, mat=hl, parent=ig, name="hl2")
            self.eyes.append(ep)
            self.pupils.append(ig)
        if tired:
            bag = clay("eyebag", (0.45, 0.2, 0.32), sss=0.2, bump=0)
            for sx in (-0.25, 0.25):
                b = sphere((sx * 1.05, fy + 0.1, hz - 0.1), 0.13, (1.0, 0.3, 0.3), bag, H, name="bag")
        if hearing_aid:
            sphere((0.69, 0.0, hz + 0.02), 0.07, (0.7, 1, 1.2), clay("aid", (0.85, 0.65, 0.55), gloss=True), H, name="aid")

        # brows (thick clay sausages)
        hair_rgb = {'curly': (0.2, 0.11, 0.06), 'neat': (0.14, 0.09, 0.06), 'old': (0.92, 0.92, 0.9),
                    'bun': (0.42, 0.16, 0.07)}[hair]
        if hair_col:
            hair_rgb = hair_col
        brow_m = clay(name + "_brow", hair_rgb if (hair != 'curly' or hair_col) else (0.1, 0.06, 0.04), bump=0.02)
        self.brows = []
        for sx in (-0.25, 0.25):
            b = capsule((sx - 0.11, fy + 0.05, hz + 0.36), (sx + 0.11, fy + 0.05, hz + 0.37), 0.045, brow_m, H, "brow")
            self.brows.append(b)

        # mouth: lip crescent + dark inside + upper teeth row, grouped for talk()
        mz = hz - 0.3
        self.mouth = empty((0, fy + 0.02, mz), name + "_mouth", H)
        lip = sphere((0, fy + 0.02, mz), 0.2, (1.25, 0.35, 0.42), clay("lip", (0.62, 0.08, 0.1), bump=0, rough=0.35), name="lip")
        _bend(lip, 2.2)
        _parent_keep(lip, self.mouth)
        inner = sphere((0, fy - 0.0, mz + 0.0), 0.17, (1.18, 0.35, 0.32), clay("mouthin", (0.18, 0.02, 0.03), bump=0), name="mouthin")
        _bend(inner, 2.4)
        _parent_keep(inner, self.mouth)
        self.teeth = empty((0, fy - 0.03, mz + 0.03), name + "_teeth", self.mouth)
        for i in range(-3, 4):
            x = i * 0.064
            if i == 1 and seed == 2:  # gap tooth for 'du'
                continue
            t = box((x, fy - 0.04, mz + 0.012 + 0.58 * x * x), (0.062, 0.03, 0.075), tooth, None, 0.014, "tooth")
            _parent_keep(t, self.teeth)

        # ---------------- hair
        rnd = random.Random(seed)
        if hair == 'curly':
            hm = clay(name + "_hair", hair_col or (0.11, 0.055, 0.03), rough=0.4, bump=0.02)
            pts = []
            for i in range(160):
                th = rnd.uniform(0, 2 * math.pi)
                ph = math.acos(rnd.uniform(-0.15, 1.0))
                d = Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
                if d.y < -0.35 and d.z < 0.42:  # face free (fringe reaches lower)
                    continue
                if d.z < 0.05 and d.y < 0.1:  # keep cheeks/ears
                    continue
                if any((d - q).length < 0.3 for q in pts):
                    continue
                pts.append(d)
                c = Vector((0, 0.04, hz + 0.06)) + Vector((d.x * 0.7, d.y * 0.7, d.z * 0.64))
                sphere(c, rnd.uniform(0.19, 0.25), mat=hm, parent=H, seg=20, name="curl")
        elif hair == 'neat':
            hm = clay(name + "_hair", hair_rgb, rough=0.4, bump=0.02)
            dome = sphere((0, 0.06, hz + 0.1), 0.68, (1.0, 1.0, 0.86), hm, H, name="hairdome")
            sphere((0.1, -0.42, hz + 0.47), 0.3, (1.6, 0.6, 0.38), hm, H, name="fringe")
            for sx in (-0.6, 0.6):
                sphere((sx, 0.02, hz + 0.15), 0.12, (0.5, 0.9, 1.3), hm, H, name="side")
        elif hair == 'bun':  # strict teacher: tight dome, side fringe, big bun on top-back
            hm = clay(name + "_hair", hair_rgb, rough=0.45, bump=0.03)
            sphere((0, 0.08, hz + 0.08), 0.69, (1.0, 1.0, 0.9), hm, H, name="hairdome")
            sphere((-0.18, -0.44, hz + 0.44), 0.32, (1.5, 0.55, 0.4), hm, H, name="fringe").rotation_euler[1] = R(12)
            for sx in (-0.62, 0.62):
                sphere((sx, 0.08, hz - 0.05), 0.16, (0.55, 1.0, 1.6), hm, H, name="side")
            sphere((0, 0.38, hz + 0.68), 0.33, (1, 1, 0.9), hm, H, name="bun")
            torus((0, 0.3, hz + 0.6), 0.2, 0.04, clay("scrunchie", (0.6, 0.15, 0.5), bump=0), H, rot=(R(55), 0, 0),
                  name="scrunchie")
            for sx in (-0.67, 0.67):
                sphere((sx, -0.02, hz - 0.22), 0.05, (1, 1, 1), clay("earring", (0.95, 0.8, 0.3), gloss=True), H,
                       name="earring")
        elif hair == 'old':
            hm = clay("whitehair", hair_col or (0.93, 0.93, 0.9), bump=0.03)
            for sx in (-0.58, 0.58):
                for dz, dy in ((0.15, 0.1), (0.0, 0.25)):
                    sphere((sx, dy, hz + dz), 0.17, (0.8, 1.2, 1), hm, H, name="tuft")
        if mustache:
            mm = clay(name + "_must", mustache, bump=0.03)
            for sx in (-0.14, 0.14):
                m = sphere((sx, fy - 0.06, hz - 0.2), 0.13, (1.35, 0.6, 0.55), mm, H, name="must")
                m.rotation_euler[1] = R(-14) if sx < 0 else R(14)
        self.glasses = None
        if glasses:
            gm = clay("frame", (0.08, 0.08, 0.08), rough=0.25, bump=0)
            gy = fy + 0.15 - er * 0.72 - 0.06
            self.glasses = empty((0, gy, hz + 0.08), name + "_glasses", H)
            for sx in (-0.24, 0.24):
                torus((sx, gy, hz + 0.08), 0.17, 0.022, gm, self.glasses, rot=(R(90), 0, 0), name="lens")
            capsule((-0.08, gy, hz + 0.12), (0.08, gy, hz + 0.12), 0.02, gm, self.glasses, "bridge")
            for sx in (-1, 1):
                capsule((sx * 0.41, gy, hz + 0.1), (sx * 0.64, 0.0, hz + 0.08), 0.018, gm, self.glasses, "temple")
        if cap:  # flat cap (Schiebermuetze)
            cm = clay("capm", (0.42, 0.36, 0.28), bump=0.06, rough=0.85)
            sphere((0, 0.04, hz + 0.33), 0.7, (1.02, 1.08, 0.5), cm, H, name="cap")
            sphere((0, -0.5, hz + 0.33), 0.42, (1.0, 0.75, 0.16), cm, H, name="brim")
            sphere((0, 0.0, hz + 0.62), 0.06, (1, 1, 0.6), cm, H, name="capbutton")
        self.hz, self.bz = hz, bz
        self.root.location = loc
        self.root.rotation_euler[2] = rot_z
        bpy.context.view_layer.update()
        self._lid_open = R(-45) + R(135) * lids
        ALL.append(self)

    def _shoe(self, loc, upper, sole, parent):
        x, y, z = loc
        sphere((x, y, z + 0.06), 0.19, (1, 1.55, 0.4), sole, parent, name="sole")
        sphere((x, y + 0.03, z + 0.13), 0.17, (0.95, 1.4, 0.6), upper, parent, name="shoe")

    # ---- animation helpers -------------------------------------------
    def blink(self, frames):
        for lid in self.lids:
            for f in frames:
                key_idx(lid, "rotation_euler", 0, [(f - 1, self._lid_open), (f, R(88)), (f + 1, self._lid_open)])

    def lids_to(self, pairs):
        """pairs (frame, openness 0=open .. 1=closed)"""
        for lid in self.lids:
            key_idx(lid, "rotation_euler", 0, [(f, R(-45) + R(135) * v) for f, v in pairs])

    def pupil_size(self, pairs):
        for p in self.pupils:
            for f, s in pairs:
                p.scale = (s, 1, s)
                p.keyframe_insert("scale", frame=f)

    def look(self, pairs):
        """pairs (frame, (yaw_deg, pitch_deg)) – rotate the iris groups (+yaw = look to screen left)."""
        for p in self.pupils:
            for f, (yaw, pitch) in pairs:
                p.rotation_euler = (R(pitch), 0, R(yaw))
                p.keyframe_insert("rotation_euler", frame=f)

    def nod(self, f0, f1, amp=0.08, period=6):
        f, sgn = f0, 1
        while f <= f1:
            self.head.rotation_euler[0] = sgn * amp
            self.head.keyframe_insert("rotation_euler", index=0, frame=f)
            sgn = -sgn
            f += period // 2

    def wobble(self, f0, f1, amp=0.05, period=8, axis=1):
        f, sgn = f0, 1
        while f <= f1:
            self.head.rotation_euler[axis] = sgn * amp
            self.head.keyframe_insert("rotation_euler", index=axis, frame=f)
            sgn = -sgn
            f += period // 2

    def talk(self, f0, f1, period=3):
        f, o = f0, True
        while f <= f1:
            self.mouth.scale = (1, 1, 1.25 if o else 0.55)
            self.mouth.keyframe_insert("scale", frame=f)
            o = not o
            f += max(1, period // 2) if o else period - period // 2
        self.mouth.scale = (1, 1, 1)
        self.mouth.keyframe_insert("scale", frame=f1 + 1)

    def lipsync(self, env, f0):
        """env: list of mouth-open values (0..1) per frame, starting at frame f0."""
        for i, v in enumerate(env):
            self.mouth.scale = (1 + 0.1 * v, 1, 0.6 + 0.9 * v)
            self.mouth.keyframe_insert("scale", frame=f0 + i)
        self.mouth.scale = (1, 1, 1)
        self.mouth.keyframe_insert("scale", frame=f0 + len(env))

    def arm(self, side, pairs):
        a = self.arms[side]
        for f, r in pairs:
            a.rotation_euler = r
            a.keyframe_insert("rotation_euler", frame=f)

    def sweat(self, n=2, seed=3):
        rnd = random.Random(seed)
        m = clay("sweat", (0.6, 0.85, 1.0), gloss=True)
        drops = []
        for i in range(n):
            sx = 0.5 if i % 2 == 0 else -0.5
            drops.append(sphere((sx + rnd.uniform(-0.05, 0.05), -0.42, self.hz + 0.25 - i * 0.1), 0.065,
                                (0.8, 0.6, 1.3), m, self.head, name="drop"))
        return drops

    def idle(self, n, seed=0):
        """Breathing, body sway and blinks – runs under whatever the shot keyed."""
        rnd = random.Random(hash(self.name) % 1000 + seed)
        per = 20
        for f in range(1, n + per, per // 2):
            up = (f // (per // 2)) % 2 == 0
            self.torso.scale = (1.0, 1.0, 1.0 + (0.018 if up else 0.0))
            self.torso.keyframe_insert("scale", frame=f)
        f = 1
        sgn = 1
        if self.body.animation_data and self.body.animation_data.action:
            f = n + 99  # the shot animates the body itself
        while f <= n + 30:
            self.body.rotation_euler[1] = sgn * R(1.2)
            self.body.rotation_euler[0] = sgn * R(0.6)
            self.body.keyframe_insert("rotation_euler", frame=f)
            sgn = -sgn
            f += rnd.randint(16, 26)
        # auto blinks if the shot keyed no lids
        if self.lids and not (self.lids[0].animation_data and self.lids[0].animation_data.action):
            f = rnd.randint(8, 20)
            while f < n - 2:
                self.blink([f])
                f += rnd.randint(30, 50)
