"""Detailed sets (v2): living room, Fahrschule street, car interior, Autobahn, bowling alley.
Textured floors/walls (tiles, planks, panelling) and lots of props, like the reference."""
import math
import os
import random

import bpy
from mathutils import Vector

from claylib import (clay, emit, glass, sphere, box, cyl, torus, capsule, empty, _parent_keep, text3d,
                     world_color, set_linear, keys)

R = math.radians
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "InterDisplay-Bold.otf")


def sign_text(body, loc, size, rgb, rot=(R(90), 0, 0), parent=None, extrude=0.01, align='CENTER'):
    return text3d(body, loc, size, clay("txt%s" % (rgb,), rgb, bump=0, rough=0.4), rot=rot, extrude=extrude,
                  parent=parent, align=align, font=FONT)


# ------------------------------------------------------------ textures ---
def _mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]


def tiles(name, rgb, mortar=(0.55, 0.55, 0.57), scale=1.2, rough=0.35):
    """Square floor tiles with grout lines (object/world coordinates)."""
    m, nt, p = _mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0
    br.inputs["Color1"].default_value = (*rgb, 1)
    br.inputs["Color2"].default_value = (*(c * 0.94 for c in rgb), 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.3
    nt.links.new(br.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def planks(name, rgb, scale=1.0, rough=0.45):
    """Wooden floor planks (long bricks) with colour variation and grain."""
    m, nt, p = _mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.25, 1.0, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = scale * 2.2
    br.inputs["Mortar Size"].default_value = 0.008
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 0.25
    br.inputs["Color1"].default_value = (*rgb, 1)
    br.inputs["Color2"].default_value = (*(c * 0.82 for c in rgb), 1)
    br.inputs["Mortar"].default_value = (*(c * 0.45 for c in rgb), 1)
    br.inputs["Bias"].default_value = 0.0
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 3.0
    wave.inputs["Distortion"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs["Factor"].default_value = 0.18
    nt.links.new(br.outputs["Color"], mix.inputs["A"])
    nt.links.new(wave.outputs["Color"], mix.inputs["B"])
    nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.25
    nt.links.new(br.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def panelled(name, rgb, stripes=9.0, axis='X'):
    """Wall with soft vertical panel grooves (like the reference office walls)."""
    m, nt, p = _mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.bands_direction = axis
    wave.wave_profile = 'SAW'
    wave.inputs["Scale"].default_value = stripes
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.9
    ramp.color_ramp.elements[0].color = (*rgb, 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (*(c * 0.78 for c in rgb), 1)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.7
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.15
    nt.links.new(ramp.outputs["Color"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


def asphalt_mat():
    m, nt, p = _mat("asphalt2")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 180
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.2, 0.2, 0.22, 1)
    r.color_ramp.elements[1].color = (0.34, 0.34, 0.36, 1)
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.85
    return m


def grass_mat():
    m, nt, p = _mat("grass2")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 2.0
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (0.25, 0.5, 0.18, 1)
    r.color_ramp.elements[1].color = (0.42, 0.68, 0.26, 1)
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.9
    return m


def plane(loc, size, mat, rot=(0, 0, 0), name="plane"):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    return o


def area_light(loc, target, energy, color=(1, 1, 1), size=2.0, shape='SQUARE'):
    bpy.ops.object.light_add(type='AREA', location=loc)
    l = bpy.context.object
    l.data.energy = energy
    l.data.color = color
    l.data.size = size
    l.visible_camera = False
    l.visible_glossy = False
    l.rotation_mode = 'QUATERNION'
    l.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    return l


def point_light(loc, energy, color=(1, 0.85, 0.7), radius=0.2):
    bpy.ops.object.light_add(type='POINT', location=loc)
    l = bpy.context.object
    l.data.energy = energy
    l.data.color = color
    l.data.shadow_soft_size = radius
    return l


# ------------------------------------------------------------ props ---
def plant(loc, s=1.0, pot=(0.75, 0.4, 0.25)):
    x, y, z = loc
    cyl((x, y, z + 0.25 * s), 0.22 * s, 0.5 * s, clay("pot", pot), bevel=0.02)
    leaf = clay("leafp", (0.18, 0.5, 0.22), bump=0.02)
    rnd = random.Random(int(x * 10 + y))
    for i in range(9):
        a = i / 9 * 2 * math.pi
        l = sphere((x + math.cos(a) * 0.16 * s, y + math.sin(a) * 0.16 * s, z + (0.75 + rnd.uniform(0, 0.4)) * s),
                   0.16 * s, (0.6, 0.6, 1.6), leaf, seg=16, name="leaf")
        l.rotation_euler = (math.sin(a) * R(25), -math.cos(a) * R(25), 0)


def mug(loc, rgb=(0.95, 0.95, 0.95)):
    x, y, z = loc
    cyl((x, y, z + 0.07), 0.06, 0.14, clay("mug", rgb, bump=0), bevel=0.01)
    torus((x + 0.065, y, z + 0.075), 0.035, 0.012, clay("mug", rgb, bump=0), rot=(R(90), 0, 0), name="handle")


def wall_clock(loc, r=0.35, rot_z=0.0, t_h=4.0):
    g = empty((0, 0, 0), "clock")
    cyl((0, 0, 0), r, 0.06, clay("clockrim", (0.15, 0.12, 0.1), bump=0), g, rot=(R(90), 0, 0), bevel=0.02)
    cyl((0, -0.025, 0), r * 0.88, 0.02, clay("clockface", (0.97, 0.97, 0.95), bump=0), g, rot=(R(90), 0, 0))
    dark = clay("dark", (0.03, 0.025, 0.025), rough=0.25, bump=0)
    for i in range(12):
        a = i / 12 * 2 * math.pi
        box((math.sin(a) * r * 0.72, -0.04, math.cos(a) * r * 0.72), (0.02, 0.01, 0.07 if i % 3 else 0.11), dark, g,
            0, rot=(0, a, 0))
    ah = t_h / 12 * 2 * math.pi
    box((math.sin(ah) * r * 0.22, -0.05, math.cos(ah) * r * 0.22), (0.03, 0.01, r * 0.45), dark, g, 0, rot=(0, ah, 0))
    box((0, -0.055, r * 0.32), (0.02, 0.01, r * 0.66), dark, g, 0)
    g.location = loc
    g.rotation_euler[2] = rot_z
    return g


def picture(loc, w, h, art_rgb=(0.3, 0.5, 0.8), rot_z=0.0, mountain=True):
    g = empty((0, 0, 0), "pic")
    box((0, 0, 0), (w, 0.05, h), clay("picframe", (0.12, 0.1, 0.09), bump=0), g, 0.01)
    box((0, -0.03, 0), (w * 0.86, 0.01, h * 0.86), clay("picbg%s" % (art_rgb,), art_rgb, bump=0), g, 0)
    if mountain:
        m = clay("mount", (0.25, 0.3, 0.38), bump=0)
        cone = bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=w * 0.3, depth=0.01, location=(0, -0.04, -h * 0.1),
                                               rotation=(R(90), 0, 0))
        o = bpy.context.object
        o.data.materials.append(m)
        _parent_keep(o, g)
        sphere((w * 0.22, -0.04, h * 0.25), w * 0.08, (1, 0.1, 1), clay("sun", (0.98, 0.9, 0.6), bump=0), g)
    g.location = loc
    g.rotation_euler[2] = rot_z
    return g


def shelf_with_folders(loc, w=2.2, rows=3, rot_z=0.0, seed=1):
    g = empty((0, 0, 0), "shelf")
    wood = clay("shelfwood", (0.88, 0.88, 0.86), bump=0.02)
    h = rows * 0.55 + 0.1
    for sx in (-w / 2, w / 2):
        box((sx, 0, h / 2), (0.05, 0.45, h), wood, g, 0.01)
    for r in range(rows + 1):
        box((0, 0, 0.05 + r * 0.55), (w, 0.45, 0.04), wood, g, 0.01)
    box((0, 0.22, h / 2), (w, 0.02, h), wood, g, 0)
    cols = [(0.1, 0.5, 0.2), (0.9, 0.75, 0.1), (0.15, 0.3, 0.8), (0.85, 0.2, 0.15), (0.95, 0.5, 0.1), (0.5, 0.2, 0.6)]
    rnd = random.Random(seed)
    for r in range(rows):
        x = -w / 2 + 0.08
        c = rnd.choice(cols)
        while x < w / 2 - 0.12:
            if rnd.random() < 0.25:
                c = rnd.choice(cols)
            fw = 0.075
            box((x + fw / 2, -0.02, 0.07 + r * 0.55 + 0.21), (fw, 0.36, 0.42), clay("folder%s" % (c,), c, bump=0.01), g, 0.01)
            box((x + fw / 2, -0.205, 0.07 + r * 0.55 + 0.18), (0.035, 0.005, 0.12), clay("label", (0.95, 0.95, 0.93), bump=0), g, 0)
            x += fw + 0.006
            if rnd.random() < 0.06:
                x += 0.25
    g.location = loc
    g.rotation_euler[2] = rot_z
    return g


def desk(loc, w=1.8, rot_z=0.0, monitor=True, chair=True):
    g = empty((0, 0, 0), "desk")
    top = clay("desktop", (0.93, 0.93, 0.92), bump=0.01)
    leg = clay("deskleg", (0.55, 0.56, 0.58), rough=0.35, bump=0)
    box((0, 0, 0.78), (w, 0.85, 0.05), top, g, 0.02)
    for sx in (-w / 2 + 0.06, w / 2 - 0.06):
        for sy in (-0.36, 0.36):
            box((sx, sy, 0.38), (0.04, 0.04, 0.76), leg, g, 0.01)
    if monitor:
        box((0, 0.15, 1.2), (0.75, 0.05, 0.46), clay("monframe", (0.08, 0.08, 0.09), bump=0), g, 0.02)
        box((0, 0.12, 1.2), (0.68, 0.01, 0.39), emit("monscreen", (0.15, 0.45, 0.9), 1.2), g, 0)
        box((0, 0.2, 0.92), (0.06, 0.05, 0.25), leg, g, 0.01)
        box((0, 0.2, 0.81), (0.28, 0.2, 0.02), leg, g, 0.01)
        box((0, -0.18, 0.815), (0.55, 0.17, 0.025), clay("keyb", (0.85, 0.85, 0.85), bump=0), g, 0.01)
    box((-0.55, -0.05, 0.82), (0.32, 0.24, 0.05), clay("paper", (0.97, 0.97, 0.95), bump=0), g, 0.002)
    if chair:
        cm = clay("chairblk", (0.1, 0.1, 0.11), bump=0.02)
        box((0, -0.75, 0.5), (0.55, 0.5, 0.1), cm, g, 0.05)
        box((0, -1.0, 0.85), (0.5, 0.08, 0.55), cm, g, 0.05)
        cyl((0, -0.75, 0.25), 0.04, 0.45, leg, g)
        for i in range(5):
            a = i / 5 * 2 * math.pi
            capsule((0, -0.75, 0.05), (math.sin(a) * 0.3, -0.75 + math.cos(a) * 0.3, 0.05), 0.025, leg, g, "chairleg")
    g.location = loc
    g.rotation_euler[2] = rot_z
    return g


def window(loc, w, h, sky=(0.55, 0.75, 1.0), night=False, curtains=None, rot_z=0.0):
    g = empty((0, 0, 0), "window")
    fr = clay("winframe2", (0.97, 0.97, 0.96), bump=0)
    box((0, 0.02, 0), (w, 0.04, h), emit("sky%s" % (sky,), sky, 1.0 if not night else 0.6), g, 0)
    for sx in (-w / 2, 0, w / 2):
        box((sx, 0, 0), (0.07, 0.1, h + 0.07), fr, g, 0.015)
    for sz in (-h / 2, h / 2):
        box((0, 0, sz), (w + 0.07, 0.1, 0.07), fr, g, 0.015)
    box((0, -0.08, -h / 2 - 0.05), (w + 0.25, 0.22, 0.05), fr, g, 0.015)  # sill
    if night:
        sphere((w * 0.25, 0.0, h * 0.22), 0.13, (1, 0.2, 1), emit("moon", (1, 0.95, 0.8), 5), g)
        rnd = random.Random(3)
        for i in range(14):
            sphere((rnd.uniform(-w / 2, w / 2) * 0.9, 0.0, rnd.uniform(-h / 2, h / 2) * 0.9), 0.012, (1, 0.2, 1),
                   emit("star", (1, 1, 0.9), 6), g)
    if curtains:
        cm = clay("curtain%s" % (curtains,), curtains, bump=0.03)
        for sx in (-1, 1):
            for k in range(4):
                capsule((sx * (w / 2 + 0.08 + k * 0.09), -0.12, h / 2 + 0.2), (sx * (w / 2 + 0.1 + k * 0.1), -0.12, -h / 2 - 0.3),
                        0.07, cm, g, "fold")
        cyl((0, -0.15, h / 2 + 0.25), 0.025, w + 1.2, clay("rod", (0.3, 0.25, 0.2), bump=0), g, rot=(0, R(90), 0))
    g.location = loc
    g.rotation_euler[2] = rot_z
    return g


def lamp_pendant(loc, rgb=(0.9, 0.65, 0.15), energy=120):
    x, y, z = loc
    cyl((x, y, z + 1.0), 0.01, 2.0, clay("cord", (0.05, 0.05, 0.05), bump=0))
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.45, radius2=0.04, depth=0.35, location=(x, y, z))
    o = bpy.context.object
    o.data.materials.append(clay("lampshade", rgb, bump=0))
    for p in o.data.polygons:
        p.use_smooth = True
    sphere((x, y, z - 0.15), 0.08, mat=emit("bulb", (1, 0.9, 0.7), 8))
    point_light((x, y, z - 0.3), energy)


# ------------------------------------------------------------ living room ---
def living_room(night=True):
    """Couch faces -y (camera side). Characters sit at y~0.85, seat height 0.45."""
    world_color((0.05, 0.05, 0.12) if night else (0.8, 0.85, 0.95), 0.25 if night else 0.7)
    plane((0, 0, 0), (16, 12), planks("floorwood", (0.62, 0.36, 0.2)), name="floor")
    wall_m = panelled("wall_lr", (0.5, 0.42, 0.72), stripes=6.0)
    box((0, 1.8, 3), (14, 0.2, 6), wall_m, bevel=0, name="backwall")
    box((-5.5, 0, 3), (0.2, 8, 6), wall_m, bevel=0, name="sidewall")
    box((0, 1.69, 0.08), (14, 0.05, 0.16), clay("skirting", (0.95, 0.95, 0.93), bump=0), bevel=0.01)
    # rug
    rug = sphere((0, -0.3, 0.005), 1, (2.6, 1.6, 0.01), clay("rug", (0.75, 0.25, 0.3), bump=0.25, rough=0.95), name="rug")
        # couch with cushions and pillows
    cm = clay("couch", (0.1, 0.42, 0.42), bump=0.08, rough=0.9)
    cm2 = clay("couch2", (0.08, 0.36, 0.36), bump=0.08, rough=0.9)
    box((0, 0.95, 0.25), (3.4, 1.05, 0.35), cm2, bevel=0.1, name="couchbase")
    for x in (-0.82, 0.82):
        box((x, 0.85, 0.5), (1.6, 0.95, 0.2), cm, bevel=0.09, name="seatcushion")
        box((x, 1.35, 1.0), (1.6, 0.3, 0.85), cm, bevel=0.14, name="backcushion")
    for x in (-1.78, 1.78):
        box((x, 0.95, 0.65), (0.3, 1.05, 0.85), cm2, bevel=0.13, name="armrest")
    sphere((-1.45, 1.15, 0.85), 0.28, (0.5, 1.0, 1.0), clay("pillow1", (0.95, 0.75, 0.2), bump=0.1), name="pillow").rotation_euler = (0, R(-10), R(15))
    sphere((1.45, 1.15, 0.85), 0.28, (0.5, 1.0, 1.0), clay("pillow2", (0.9, 0.45, 0.6), bump=0.1), name="pillow").rotation_euler = (0, R(10), R(-15))
    for x in (-1.5, 1.5):
        for y in (0.5, 1.4):
            cyl((x, y, 0.04), 0.05, 0.08, clay("couchfoot", (0.25, 0.15, 0.1), bump=0))
    # coffee table + snacks
    tm = clay("table", (0.95, 0.95, 0.93), bump=0.02)
    box((0, -0.6, 0.6), (1.7, 0.85, 0.07), tm, bevel=0.03, name="tabletop")
    box((0, -0.6, 0.25), (1.5, 0.7, 0.03), tm, bevel=0.01, name="tableshelf")
    for x in (-0.75, 0.75):
        for y in (-0.95, -0.25):
            box((x, y, 0.3), (0.06, 0.06, 0.6), clay("leg", (0.3, 0.3, 0.3), bump=0), bevel=0.01)
    for i, col in enumerate([(0.1, 0.6, 0.2), (0.95, 0.75, 0.1), (0.15, 0.3, 0.9), (0.85, 0.15, 0.15)]):
        x = -0.55 + i * 0.2
        cyl((x, -0.72 + 0.06 * (i % 2), 0.76), 0.055, 0.24, clay("can%d" % i, col, gloss=True), bevel=0.01)
        cyl((x, -0.72 + 0.06 * (i % 2), 0.885), 0.045, 0.01, clay("canlid", (0.8, 0.8, 0.82), bump=0))
    # crushed can lying down + chips bowl + remote + pizza box
    cyl((0.55, -0.45, 0.68), 0.05, 0.2, clay("can1", (0.95, 0.75, 0.1), gloss=True), rot=(0, R(90), R(30)))
    bowl = sphere((0.35, -0.75, 0.66), 0.2, (1, 1, 0.45), clay("bowl", (0.95, 0.4, 0.2), bump=0), name="bowl")
    rnd = random.Random(4)
    for i in range(12):
        sphere((0.35 + rnd.uniform(-0.12, 0.12), -0.75 + rnd.uniform(-0.12, 0.12), 0.73 + rnd.uniform(0, 0.04)),
               0.045, (1, 1, 0.3), clay("chip", (0.95, 0.75, 0.3), bump=0.1), seg=12, name="chip").rotation_euler = (
            rnd.uniform(0, 1), rnd.uniform(0, 1), 0)
    box((-0.1, -0.35, 0.65), (0.08, 0.25, 0.03), clay("remote", (0.1, 0.1, 0.1), bump=0), bevel=0.01, name="remote")
    box((0.0, -0.6, 0.29), (0.9, 0.55, 0.06), clay("pizzabox", (0.78, 0.62, 0.42), bump=0.02), bevel=0.01, name="pizza")
    # window with curtains + moon
    window((2.6, 1.68, 2.7), 1.7, 1.4, sky=(0.05, 0.07, 0.25), night=night, curtains=(0.85, 0.6, 0.25))
    # pictures, clock, shelf with books, plant, floor lamp, TV glow from the camera side
    picture((-1.8, 1.68, 2.6), 0.9, 0.7, (0.45, 0.7, 0.9))
    picture((-0.6, 1.68, 2.9), 0.5, 0.6, (0.95, 0.75, 0.4), mountain=False)
    wall_clock((0.6, 1.68, 2.8), 0.3)
    shelf_with_folders((-3.6, 1.45, 0), w=1.6, rows=3, seed=5)
    plant((3.8, 1.2, 0), 1.2)
    plant((-2.6, 1.3, 0), 0.8, pot=(0.9, 0.9, 0.9))
    # floor lamp
    cyl((-4.3, 0.9, 0.02), 0.25, 0.04, clay("lampbase", (0.15, 0.15, 0.15), bump=0))
    cyl((-4.3, 0.9, 1.0), 0.025, 2.0, clay("lampbase", (0.15, 0.15, 0.15), bump=0))
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.35, radius2=0.22, depth=0.4, location=(-4.3, 0.9, 2.05))
    bpy.context.object.data.materials.append(emit("lampglow", (1.0, 0.75, 0.45), 1.5))
    point_light((-4.3, 0.9, 1.9), 220, (1.0, 0.65, 0.4), 0.3)
    if night:
        # TV glow (off-screen, in front of the couch) + moody purple fill
        area_light((0, -4.5, 1.2), (0, 0.9, 1.2), 260, (0.55, 0.7, 1.0), 1.5)
        area_light((3.5, -1.5, 3.5), (0, 0.9, 1.0), 220, (1.0, 0.55, 0.85), 3)
        area_light((-3, -3, 3.5), (0, 0.9, 1.4), 200, (1.0, 0.85, 0.7), 3)
    return {}


# ------------------------------------------------------------ street ---
def car2(loc=(0, 0, 0), color=(0.95, 0.95, 0.96), rot_z=0.0, sign=True, name="car", plate="HZ-FS 71"):
    """Rounded clay hatchback facing -y."""
    root = empty((0, 0, 0), name)
    body = clay(name + "_body", color, rough=0.25, bump=0)
    trim = clay("cartrim", (0.12, 0.12, 0.13), bump=0, rough=0.4)
    win = glass("carwin", (0.2, 0.3, 0.45), 0.85)
    win.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.02
    tire = clay("tire", (0.07, 0.07, 0.07), bump=0.05)
    rim = clay("rim", (0.8, 0.8, 0.83), rough=0.2, bump=0)
    ch = box((0, 0, 0.78), (2.0, 4.3, 0.85), body, root, 0.35, "chassis")
    cab = box((0, 0.35, 1.5), (1.78, 2.3, 0.8), body, root, 0.35, "cabin")
    from char2 import _subsurf
    _subsurf(ch, 1)
    _subsurf(cab, 1)
    box((0, -0.86, 1.5), (1.6, 0.06, 0.62), win, root, 0.1, "windshield", rot=(R(-28), 0, 0))
    box((0, 1.52, 1.5), (1.55, 0.06, 0.56), win, root, 0.1, "rearwin", rot=(R(25), 0, 0))
    for sx in (-0.9, 0.9):
        box((sx, 0.38, 1.53), (0.05, 1.95, 0.52), win, root, 0.08, "sidewin")
        box((sx * 1.005, 0.35, 1.53), (0.06, 0.06, 0.55), trim, root, 0.01, "bpillar")
        for sy in (-1.35, 1.4):
            cyl((sx * 1.0, sy, 0.42), 0.42, 0.34, tire, root, rot=(0, R(90), 0), name="tire", bevel=0.06)
            cyl((sx * 1.09, sy, 0.42), 0.25, 0.08, rim, root, rot=(0, R(90), 0), name="rim", bevel=0.02)
            for k in range(5):
                a = k / 5 * 2 * math.pi
                box((sx * 1.13, sy + math.cos(a) * 0.12, 0.42 + math.sin(a) * 0.12), (0.02, 0.06, 0.06), trim, root, 0)
        # door line, handle, side mirror
        box((sx * 1.0, 0.1, 0.85), (0.01, 0.015, 0.6), trim, root, 0, "doorline")
        box((sx * 1.01, -0.2, 1.05), (0.04, 0.22, 0.05), trim, root, 0.01, "handle")
        sphere((sx * 1.05, -0.65, 1.38), 0.13, (0.7, 1.0, 0.6), body, root, name="sidemirror")
    for sx in (-0.62, 0.62):
        sphere((sx, -2.12, 0.88), 0.17, (1.1, 0.4, 0.75), emit("head_l", (1, 0.97, 0.85), 2.5), root, name="headl")
        sphere((sx, 2.12, 0.9), 0.14, (1.2, 0.4, 0.7), emit("tail_l", (1, 0.1, 0.05), 2.5), root, name="taill")
    box((0, -2.15, 0.55), (1.8, 0.12, 0.22), trim, root, 0.05, "bumperf")
    box((0, 2.15, 0.55), (1.8, 0.12, 0.22), trim, root, 0.05, "bumperr")
    box((0, -2.19, 0.62), (0.62, 0.02, 0.16), clay("plate", (0.97, 0.97, 0.95), bump=0), root, 0.01, "plate")
    box((-0.28, -2.2, 0.62), (0.06, 0.02, 0.15), clay("eublue", (0.05, 0.15, 0.6), bump=0), root, 0, "eu")
    sign_text(plate, (0.04, -2.205, 0.6), 0.1, (0.05, 0.05, 0.05), parent=root, extrude=0.003)
    if sign:
        box((0, 0.35, 2.05), (0.95, 0.36, 0.3), clay("sign", (0.98, 0.85, 0.1), bump=0), root, 0.08, "roofsign")
        for sgn in (-1, 1):
            sign_text("FAHRSCHULE", (0, 0.35 + sgn * 0.185, 2.04), 0.13, (0.05, 0.05, 0.05),
                      rot=(R(90), 0, 0 if sgn < 0 else math.pi), parent=root, extrude=0.004)
        for sx in (-0.92, 0.92):
            sign_text("FAHRSCHULE HEINZE", (sx * 1.01, 0.1, 0.9), 0.14, (0.85, 0.1, 0.1),
                      rot=(R(90), 0, R(90) if sx > 0 else R(-90)), parent=root, extrude=0.004)
    root.location = loc
    root.rotation_euler[2] = rot_z
    bpy.context.view_layer.update()
    return root


def street_lamp(loc):
    x, y, z = loc
    m = clay("lamppost", (0.25, 0.27, 0.3), rough=0.35, bump=0)
    cyl((x, y, 2.0), 0.07, 4.0, m)
    capsule((x, y, 4.0), (x, y - 0.6, 4.15), 0.05, m)
    sphere((x, y - 0.75, 4.05), 0.18, (1.3, 1, 0.5), emit("streetbulb", (1, 0.95, 0.8), 1.5))


def tree(loc, s=1.0, seed=1, parent=None):
    rnd = random.Random(seed)
    x, y, z = loc
    cyl((x, y, z + 1.1 * s), 0.14 * s, 2.2 * s, clay("trunk", (0.42, 0.27, 0.16), bump=0.15), parent)
    leaf = clay("leaf", (0.25, 0.55, 0.22), bump=0.05)
    leaf2 = clay("leaf2", (0.32, 0.65, 0.25), bump=0.05)
    for i in range(6):
        sphere((x + rnd.uniform(-0.5, 0.5) * s, y + rnd.uniform(-0.5, 0.5) * s, z + (2.5 + rnd.uniform(0, 0.9)) * s),
               rnd.uniform(0.6, 0.85) * s, mat=leaf if i % 2 else leaf2, parent=parent, seg=20, name="crown")


def street_set(with_car=True):
    """Facade at y=5 with the Fahrschule shop; sidewalk; road towards camera (-y)."""
    world_color((0.62, 0.78, 1.0), 0.9)
    plane((0, -8, 0), (60, 30), asphalt_mat(), name="road")
    sw = tiles("sidewalk", (0.78, 0.76, 0.73), mortar=(0.6, 0.58, 0.56), scale=0.6)
    box((0, 1.25, 0.08), (40, 7.5, 0.16), sw, bevel=0, name="sidewalk")
    box((0, -2.55, 0.1), (40, 0.25, 0.2), clay("curb", (0.65, 0.65, 0.66), bump=0.05), bevel=0.03, name="curb")
    lm = clay("lane", (0.97, 0.97, 0.97), bump=0)
    for x in range(-20, 21, 4):
        box((x, -7.5, 0.005), (2.0, 0.15, 0.01), lm, bevel=0)
    facade = panelled("facade", (0.95, 0.86, 0.66), stripes=0.8, axis='Z')
    box((0, 5.2, 5), (40, 0.4, 10), facade, bevel=0, name="facade")
    box((0, 4.98, 0.4), (40, 0.1, 0.8), clay("plinth", (0.55, 0.5, 0.48), bump=0.1), bevel=0.02)
    # shop window + door + awning + sign
    shopglass = glass("shopwin", (0.35, 0.5, 0.65), 0.95)
    box((3.0, 4.98, 1.6), (4.0, 0.06, 2.0), shopglass, bevel=0, name="shopwin")
    fr = clay("shopframe", (0.2, 0.22, 0.25), bump=0)
    for x in (1.0, 3.0, 5.0):
        box((x, 4.95, 1.6), (0.1, 0.12, 2.1), fr, bevel=0.01)
    for z in (0.58, 2.62):
        box((3.0, 4.95, z), (4.1, 0.12, 0.1), fr, bevel=0.01)
    sign_text("THEORIE  •  PRAXIS  •  ALLE KLASSEN", (3.0, 4.93, 2.25), 0.16, (0.97, 0.97, 0.97), extrude=0.003)
    box((-0.4, 4.98, 1.3), (1.3, 0.1, 2.6), clay("door", (0.55, 0.15, 0.12), bump=0.02), bevel=0.04, name="door")
    box((-0.4, 4.92, 1.6), (0.9, 0.03, 1.2), shopglass, bevel=0.02)
    sphere((0.05, 4.9, 1.25), 0.05, mat=clay("knob", (0.85, 0.7, 0.3), rough=0.2, bump=0))
    awn = clay("awning", (0.85, 0.12, 0.12), bump=0.03)
    awn2 = clay("awning2", (0.97, 0.97, 0.95), bump=0.03)
    for i in range(14):
        box((-1.3 + i * 0.5 + 0.25, 4.45, 3.1), (0.5, 1.2, 0.06), awn if i % 2 == 0 else awn2, bevel=0.01,
            rot=(R(-22), 0, 0), name="awn")
    box((2.2, 4.98, 3.95), (6.6, 0.15, 0.9), clay("signboard", (0.08, 0.2, 0.55), bump=0), bevel=0.05, name="signboard")
    sign_text("FAHRSCHULE HEINZE", (2.2, 4.88, 3.95), 0.5, (0.98, 0.98, 0.96), extrude=0.02)
    # upper windows with sills and flower boxes
    for x in (-6.5, -3.2, 1.0, 4.4, 7.8):
        window((x, 5.0, 6.2), 1.4, 1.6, sky=(0.5, 0.65, 0.85))
        box((x, 4.82, 5.3), (1.3, 0.25, 0.22), clay("flowerbox", (0.45, 0.3, 0.2), bump=0.02), bevel=0.02)
        for k in range(5):
            sphere((x - 0.5 + k * 0.25, 4.82, 5.48), 0.11, mat=clay("flower%d" % (k % 3), [(0.95, 0.2, 0.3), (0.95, 0.8, 0.1), (0.9, 0.4, 0.8)][k % 3], bump=0), seg=12)
    for x in (-6.5, -3.2):
        window((x, 5.0, 1.8), 1.4, 1.6, sky=(0.5, 0.65, 0.85))
    # street furniture
    street_lamp((-4.8, -1.8, 0))
    street_lamp((8.5, -1.8, 0))
    tree((-8.5, 0.5, 0.16), 1.0, 2)
    tree((10.5, 0.8, 0.16), 1.1, 5)
    bin_m = clay("bin", (0.2, 0.45, 0.25), bump=0.02)
    cyl((-2.2, 3.9, 0.6), 0.3, 0.9, bin_m, bevel=0.03)
    cyl((-2.2, 3.9, 1.08), 0.32, 0.06, bin_m, bevel=0.02)
    bench = clay("bench", (0.55, 0.35, 0.2), bump=0.05)
    for z, y in ((0.55, 3.9), (0.95, 4.25)):
        box((-6.0, y, z), (1.8, 0.35 if z < 0.8 else 0.08, 0.06 if z < 0.8 else 0.4), bench, bevel=0.02)
    for x in (-6.8, -5.2):
        box((x, 4.0, 0.35), (0.06, 0.4, 0.4), clay("benchleg", (0.2, 0.2, 0.22), bump=0), bevel=0.01)
    plant((5.6, 4.4, 0.16), 1.2, pot=(0.6, 0.6, 0.62))
    # sun + sky fill
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 10))
    sun = bpy.context.object
    sun.data.energy = 3.2
    sun.data.angle = R(8)
    sun.data.color = (1.0, 0.95, 0.85)
    sun.rotation_euler = (R(50), R(-15), R(-30))
    return {}


# ------------------------------------------------------------ car interior ---
def car_interior2():
    """Cabin seen from the front (camera at -y). Driver (du) at x=-0.75, Prüfer at x=+0.75."""
    d = {}
    dash = clay("dash", (0.16, 0.16, 0.18), bump=0.05, rough=0.7)
    dash2 = clay("dash2", (0.26, 0.26, 0.28), bump=0.05, rough=0.7)
    seat = clay("seat", (0.18, 0.18, 0.2), bump=0.1, rough=0.9)
    seat2 = clay("seat2", (0.32, 0.32, 0.36), bump=0.15, rough=0.9)
    chrome = clay("chrome", (0.85, 0.85, 0.88), rough=0.15, bump=0)
    chrome.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    # dashboard sits in front of the camera (low in frame) -> visible when the camera is behind it
    box((0, -1.25, 1.25), (3.2, 0.9, 0.38), dash, bevel=0.15, name="dash")
    box((0, -0.85, 1.43), (3.0, 0.15, 0.06), dash2, bevel=0.02, name="dashtrim")
    # vents
    for x in (-1.25, -0.25, 0.25, 1.25):
        box((x, -0.8, 1.32), (0.3, 0.04, 0.12), clay("vent", (0.05, 0.05, 0.05), bump=0), bevel=0.02)
    # centre console with screen
    box((0, -0.7, 0.95), (0.45, 0.7, 0.6), dash2, bevel=0.06, name="console")
    box((0, -0.78, 1.55), (0.5, 0.05, 0.3), clay("screenfr", (0.05, 0.05, 0.05), bump=0), bevel=0.02)
    box((0, -0.81, 1.55), (0.45, 0.01, 0.25), emit("navi", (0.2, 0.55, 0.95), 1.0), bevel=0)
    capsule((0, -0.4, 1.0), (0, -0.25, 1.15), 0.04, dash, None, "gearstick")
    sphere((0, -0.24, 1.18), 0.07, mat=clay("gearknob", (0.1, 0.1, 0.1), gloss=True))
    # steering wheel with spokes + horn pad
    wheel = empty((-0.75, -0.62, 1.68), "steer")
    wheel.rotation_euler = (R(70), 0, 0)
    wm = clay("wheel", (0.08, 0.08, 0.09), bump=0.06)
    o = torus((-0.75, -0.62, 1.68), 0.36, 0.05, wm, rot=(R(70), 0, 0), name="rim")
    _parent_keep(o, wheel)
    o = cyl((-0.75, -0.62, 1.68), 0.13, 0.08, wm, rot=(R(70), 0, 0), bevel=0.03, name="hub")
    _parent_keep(o, wheel)
    for a in (R(0), R(180), R(270)):
        p1 = Vector((math.cos(a) * 0.32, 0, math.sin(a) * 0.32))
        p1.rotate(__import__("mathutils").Euler((R(70 - 90), 0, 0)))
        cap = capsule((-0.75, -0.62, 1.68), (-0.75 + p1.x, -0.62 + p1.y, 1.68 + p1.z), 0.035, wm, None, "spoke")
        _parent_keep(cap, wheel)
    d['wheel'] = wheel
    cyl((-0.75, -0.85, 1.5), 0.06, 0.5, dash, rot=(R(70), 0, 0), name="column")
    # gauge cluster behind the wheel
    box((-0.75, -0.95, 1.5), (0.7, 0.1, 0.22), clay("cluster", (0.03, 0.03, 0.04), bump=0), bevel=0.04)
    for gx in (-0.92, -0.58):
        cyl((gx, -0.9, 1.5), 0.08, 0.01, emit("gauge", (0.9, 0.5, 0.2), 1.0), rot=(R(90), 0, 0))
    # seats with headrests + seatbelts
    for x in (-0.75, 0.75):
        box((x, 0.5, 0.65), (0.95, 0.95, 0.3), seat, bevel=0.12, name="seatbase")
        box((x, 0.95, 1.5), (0.92, 0.28, 1.4), seat, bevel=0.16, name="seatback")
        box((x, 0.82, 1.5), (0.5, 0.05, 1.1), seat2, bevel=0.05, name="seatinsert")
        box((x, 0.95, 2.48), (0.5, 0.22, 0.34), seat, bevel=0.1, name="headrest")
        for sx in (-0.15, 0.15):
            cyl((x + sx, 0.95, 2.25), 0.015, 0.2, chrome)
    # roof, pillars, doors (the frame of every interior shot)
    roofm = clay("roofliner", (0.78, 0.76, 0.72), bump=0.08, rough=0.95)
    box((0, 0.2, 3.15), (3.4, 3.6, 0.12), roofm, bevel=0.05, name="roof")
    for x in (-1.6, 1.6):
        box((x, -1.05, 2.25), (0.14, 0.14, 1.95), dash, bevel=0.04, rot=(R(-25), 0, 0), name="apillar")
        box((x, 1.4, 2.25), (0.2, 0.2, 1.9), roofm, bevel=0.04, name="bpillar")
        box((x * 1.03, 0.2, 0.9), (0.12, 2.6, 0.9), dash2, bevel=0.05, name="doorpanel")
        box((x * 1.0, 0.2, 1.38), (0.16, 2.6, 0.06), dash, bevel=0.02, name="windowline")
        box((x * 0.98, -0.2, 1.1), (0.05, 0.35, 0.06), chrome, bevel=0.01, name="doorhandle")
    # rear-view mirror + "Wunderbaum" air freshener
    mirror = box((0, -1.05, 2.85), (0.6, 0.09, 0.2), clay("mirror", (0.12, 0.12, 0.12), bump=0), bevel=0.06, name="rvmirror")
    g = box((0, -1.0, 2.85), (0.53, 0.02, 0.14), clay("mirrorglass", (0.75, 0.82, 0.9), gloss=True), mirror, 0.02)
    d['mirror'] = mirror
    capsule((0, -1.05, 3.1), (0, -1.05, 2.95), 0.02, dash, None, "mirrorstem")
    fres = empty((0.0, -1.08, 2.73), "freshener")
    cyl((0.0, -1.08, 2.62), 0.004, 0.2, clay("string2", (0.9, 0.9, 0.9), bump=0), fres)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.12, depth=0.01, location=(0, -1.08, 2.42), rotation=(R(90), 0, 0))
    t = bpy.context.object
    t.scale = (0.8, 1.6, 1)
    t.data.materials.append(clay("tree", (0.1, 0.75, 0.25), bump=0))
    _parent_keep(t, fres)
    d['freshener'] = fres
    # cabin lights: soft daylight from the windshield + bounce
    area_light((0, -3.0, 2.6), (0, 0.5, 1.8), 110, (1.0, 0.97, 0.92), 3.0)
    area_light((-3.0, 0.0, 2.5), (0, 0.4, 1.8), 60, (0.8, 0.88, 1.0), 2)
    area_light((3.0, 0.0, 2.5), (0, 0.4, 1.8), 60, (0.8, 0.88, 1.0), 2)
    area_light((0, 0.4, 3.0), (0, 0.4, 1.0), 40, (1, 0.95, 0.9), 1.5)
    return d


# ------------------------------------------------------------ autobahn ---
def autobahn(scroll_frames=60, speed=1.0, lanes=3, gantry=True, sun_e=3.0):
    """Road along +y. Static ground, moving dressing in the returned group 'scroll'."""
    world_color((0.6, 0.77, 1.0), 0.9)
    plane((0, 50, -0.01), (400, 400), grass_mat(), name="grass")
    grp = empty((0, 0, 0), "scroll")
    half = lanes * 1.8
    box((0, 50, 0.0), (half * 2 + 1.5, 400, 0.04), asphalt_mat(), bevel=0, name="road")
    lm = clay("lane", (0.97, 0.97, 0.97), bump=0)
    for sx in (-half - 0.3, half + 0.3):
        box((sx, 50, 0.025), (0.16, 400, 0.01), lm, bevel=0)
    for i in range(1, lanes):
        x = -half + i * 3.6
        for y in range(-60, 200, 9):
            box((x, y, 0.03), (0.15, 4.5, 0.01), lm, grp, bevel=0)
    rail = clay("rail", (0.75, 0.77, 0.8), rough=0.3, bump=0)
    for x in (-half - 1.1, half + 1.1):
        box((x, 50, 0.65), (0.08, 400, 0.32), rail, bevel=0.03)
        for y in range(-60, 200, 4):
            box((x, y, 0.33), (0.12, 0.12, 0.66), rail, grp, bevel=0.01)
    rnd = random.Random(5)
    for y in range(-40, 220, 9):
        for side in (-1, 1):
            x = side * rnd.uniform(9, 18)
            tree((x, y, 0), rnd.uniform(0.8, 1.3), seed=y * 7 + side, parent=grp)
    # distant hills
    hill = clay("hill", (0.35, 0.6, 0.3), bump=0.02)
    for i in range(10):
        sphere((rnd.uniform(-80, 80), rnd.uniform(150, 220), -4), rnd.uniform(15, 30), (1.6, 1, 0.5), hill, seg=24, name="hill")
    if gantry:  # blue autobahn sign gantry with the speed limit
        for y in (40, 140):
            g = empty((0, y, 0), "gantry")
            gm = clay("gantry", (0.6, 0.62, 0.65), rough=0.4, bump=0)
            for x in (-half - 1.6, half + 1.6):
                cyl((x, y, 2.9), 0.15, 5.8, gm, g)
            box((0, y, 5.6), (half * 2 + 3.4, 0.3, 0.3), gm, g, 0.03)
            box((-2.5, y - 0.2, 4.7), (3.6, 0.08, 1.6), clay("bluesign", (0.05, 0.25, 0.75), bump=0), g, 0.05)
            sign_text("Fahrschule  ↑  1971", (-2.5, y - 0.25, 4.7), 0.38, (0.97, 0.97, 0.97), parent=g, extrude=0.003)
            cyl((2.8, y - 0.2, 4.7), 0.75, 0.06, clay("signwhite", (0.97, 0.97, 0.97), bump=0), g, rot=(R(90), 0, 0))
            torus((2.8, y - 0.24, 4.7), 0.66, 0.09, clay("signred", (0.85, 0.08, 0.08), bump=0), g, rot=(R(90), 0, 0))
            sign_text("50", (2.8, y - 0.27, 4.7), 0.7, (0.05, 0.05, 0.05), parent=g, extrude=0.003)
            _parent_keep(g, grp)
    # clouds
    cm = clay("cloud", (0.98, 0.98, 1.0), bump=0, rough=1.0)
    for i in range(8):
        cx, cy, cz = rnd.uniform(-60, 60), rnd.uniform(90, 200), rnd.uniform(25, 45)
        for k in range(4):
            sphere((cx + k * 3.5, cy, cz + rnd.uniform(-1, 1)), rnd.uniform(3, 5), (1, 0.6, 0.6), cm, seg=16, name="cloud")
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 10))
    sun = bpy.context.object
    sun.data.energy = sun_e
    sun.data.angle = R(8)
    sun.data.color = (1.0, 0.95, 0.85)
    sun.rotation_euler = (R(45), R(20), R(-35))
    for f in (1, scroll_frames):
        grp.location[1] = -(f - 1) * speed
        grp.keyframe_insert("location", index=1, frame=f)
    set_linear(grp)
    return grp


# ------------------------------------------------------------ bowling ---
def bowling2():
    world_color((0.06, 0.02, 0.12), 0.35)
    plane((0, 0, 0), (40, 30), tiles("carpet", (0.2, 0.08, 0.3), mortar=(0.12, 0.05, 0.2), scale=0.3, rough=0.95), name="carpet")
    wallm = panelled("bwall", (0.16, 0.06, 0.3), stripes=3)
    box((0, 9, 4), (30, 0.2, 8), wallm, bevel=0, name="backwall")
    lane = planks("lane_wood", (0.85, 0.62, 0.36), scale=3, rough=0.15)
    gut = clay("gutter", (0.12, 0.12, 0.14), rough=0.3, bump=0)
    for x in (-2.6, 0, 2.6):
        box((x, 3, 0.03), (1.7, 12, 0.06), lane, bevel=0, name="lane")
        for sx in (-1.0, 1.0):
            cyl((x + sx, 3, 0.05), 0.16, 12, gut, rot=(R(90), 0, 0), name="gutter")
        for k in range(7):  # arrows
            bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.05, depth=0.01, location=(x - 0.6 + k * 0.2, 0.5, 0.065))
            bpy.context.object.data.materials.append(clay("arrow", (0.35, 0.2, 0.1), bump=0))
    pin = clay("pin", (0.98, 0.98, 0.96), rough=0.15, bump=0)
    red = clay("pinred", (0.85, 0.05, 0.05), rough=0.2, bump=0)
    for i, (px, py) in enumerate([(0, 0), (-0.18, 0.3), (0.18, 0.3), (-0.36, 0.6), (0, 0.6), (0.36, 0.6),
                                  (-0.54, 0.9), (-0.18, 0.9), (0.18, 0.9), (0.54, 0.9)]):
        g = empty((px, 7 + py, 0), "pin%d" % i)
        sphere((px, 7 + py, 0.22), 0.12, (1, 1, 1.6), pin, g, seg=24)
        sphere((px, 7 + py, 0.58), 0.065, (1, 1, 1.4), pin, g, seg=24)
        cyl((px, 7 + py, 0.46), 0.055, 0.05, red, g)
        for x in (-2.6, 2.6):  # pins on the side lanes (static)
            sphere((x + px, 7 + py, 0.22), 0.12, (1, 1, 1.6), pin, seg=16)
            sphere((x + px, 7 + py, 0.58), 0.065, (1, 1, 1.4), pin, seg=16)
    # pinsetter hood, score screens, neon
    box((0, 8.2, 1.6), (8.4, 1.4, 0.9), clay("hood", (0.1, 0.1, 0.12), bump=0), bevel=0.05)
    for x in (-2.6, 0, 2.6):
        box((x, 7.55, 1.6), (1.6, 0.05, 0.6), emit("hoodlogo%d" % x, (0.95, 0.3, 0.6), 1.8), bevel=0.02)
    for x in (-2.6, 2.6):
        box((x * 0.6, -1.0, 3.3), (1.6, 0.1, 0.9), clay("tvframe", (0.05, 0.05, 0.05), bump=0), bevel=0.03)
        box((x * 0.6, -1.06, 3.3), (1.45, 0.01, 0.78), emit("score", (0.2, 0.35, 0.9), 1.4), bevel=0)
        cyl((x * 0.6, -1.0, 4.0), 0.03, 1.0, clay("tvpole", (0.2, 0.2, 0.2), bump=0))
    for x, col in ((-6.5, (1.0, 0.1, 0.6)), (6.5, (0.1, 0.8, 1.0))):
        box((x, 8.85, 3.5), (4.5, 0.05, 0.12), emit("neon%s" % x, col, 10), bevel=0)
        box((x, 8.85, 5.2), (4.5, 0.05, 0.12), emit("neon%s" % x, col, 10), bevel=0)
    text3d("KEGELN", (0, 8.85, 4.4), 1.0, emit("neontxt", (1.0, 0.85, 0.1), 7), extrude=0.03, font=FONT)
    # ball return
    box((-1.3, -1.6, 0.4), (0.5, 1.4, 0.6), clay("ballret", (0.3, 0.1, 0.45), bump=0), bevel=0.15)
    for i, col in enumerate([(0.9, 0.2, 0.2), (0.95, 0.75, 0.1), (0.2, 0.75, 0.3)]):
        sphere((-1.3, -2.0 + i * 0.4, 0.82), 0.18, mat=clay("rball%d" % i, col, gloss=True))
    area_light((0, -4, 4.5), (0, 0, 1.4), 650, (1.0, 0.85, 0.9), 4)
    area_light((-4, -2, 3), (0, -1, 1.4), 220, (1.0, 0.3, 0.8), 2)
    area_light((4, -2, 3), (0, -1, 1.4), 220, (0.3, 0.8, 1.0), 2)
    area_light((0, 6.5, 3.2), (0, 7.5, 0), 300, (1, 1, 1), 3)
    return {}
