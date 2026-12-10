"""EP12 sets: Opa's room (from sets_ep11, two LSD 'Briefmarken' on a saucer instead of the speed bag) and the
hair salon 'Salon Haarmonie' (invented): pink/mint walls, black-white chequer floor, a gold mirror with bulbs, a red
barber chair in the middle, a hood dryer (Trockenhaube) on the left that can lift, a shelf with bottles, a pink neon
sign. Same clay look and scale as the other episodes (characters ~2.5 units tall, facing -y). No real brands."""
import math
import random

import bpy
from mathutils import Vector

from claylib import clay, emit, sphere, box, cyl, torus, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, plane, area_light, point_light, wall_clock, picture, plant, _mat
import sets_ep11 as E11

R = math.radians
RAINBOW = [(1.0, 0.12, 0.15), (1.0, 0.5, 0.05), (1.0, 0.88, 0.1), (0.2, 0.85, 0.3), (0.15, 0.55, 1.0),
           (0.55, 0.25, 0.95)]


# ------------------------------------------------------------ props ---
def stamp(loc, rgb=(1.0, 0.3, 0.7), parent=None, name="lsdstamp"):
    """Tiny 'Briefmarke' blotter square with a smiley-ish dot pattern."""
    x, y, z = loc
    g = empty(loc, name, parent)
    box((x, y, z), (0.16, 0.16, 0.012), clay("stamp%s" % (rgb,), rgb, bump=0), g, 0.005)
    sphere((x, y - 0.0, z + 0.008), 0.035, (1, 1, 0.2), clay("stampdot", (1.0, 0.95, 0.2), bump=0), g, seg=10)
    return g


def zimmer_lsd():
    """Opa's room from EP11 with a saucer and two colourful stamps on the table (speed bag removed)."""
    h = E11.zimmer()
    for ob in list(bpy.data.objects):
        if ob.name.startswith("speedbag") or (ob.parent and ob.parent.name.startswith("speedbag")):
            ob.hide_render = True
            ob.hide_viewport = True
        if ob.name.startswith("powderheap"):
            ob.hide_render = True
    cyl((0, 0.55, 1.16), 0.28, 0.03, clay("saucer", (0.98, 0.98, 1.0), gloss=True), verts=32, bevel=0.01)
    h["stamps"] = [stamp((-0.09, 0.5, 1.19), (1.0, 0.3, 0.7), name="stampA"),
                   stamp((0.1, 0.58, 1.19), (0.3, 0.75, 1.0), name="stampB")]
    return h


def clipper(loc, parent=None, name="clipper"):
    """Hair clipper: black body (long axis z), silver blade head on top, little cable. Handle 'blade'."""
    x, y, z = loc
    g = empty(loc, name, parent)
    capsule((x, y, z - 0.18), (x, y, z + 0.14), 0.075, clay("clipbody", (0.08, 0.08, 0.1), gloss=True), g, "clipbody")
    box((x, y, z + 0.24), (0.2, 0.06, 0.06), clay("clipblade", (0.85, 0.86, 0.9), rough=0.15, bump=0), g, 0.01)
    for i in range(7):
        box((x - 0.09 + i * 0.03, y - 0.01, z + 0.29), (0.012, 0.04, 0.05), clay("clipteeth", (0.75, 0.76, 0.8),
                                                                                 rough=0.2, bump=0), g, 0.0)
    sphere((x, y - 0.075, z), 0.025, (1, 1, 1), emit("cliplamp", (0.2, 1.0, 0.3), 4), g, seg=10, name="cliplamp")
    return g


def comb_scissors(loc, parent=None):
    """Pink comb + silver scissors fanned in one hand."""
    x, y, z = loc
    g = empty(loc, "combsc", parent)
    box((x - 0.05, y, z + 0.12), (0.05, 0.02, 0.38), clay("comb", (1.0, 0.4, 0.7), bump=0), g, 0.01)
    met = clay("scissors", (0.85, 0.86, 0.9), rough=0.15, bump=0)
    for a in (-12, 12):
        b = box((x + 0.08, y - 0.02, z + 0.18), (0.035, 0.02, 0.36), met, g, 0.01)
        b.rotation_euler[1] = R(a)
    for sx in (-0.05, 0.05):
        torus((x + 0.08 + sx, y - 0.02, z - 0.03), 0.05, 0.014, met, g, rot=(R(90), 0, 0), name="scissring")
    return g


def curlers(c, hw):
    """Opa's cap off, colourful curlers (Lockenwickler) on his head. Built at world coords, parented to the head."""
    for ob in list(c.head.children_recursive):
        if ob.name.startswith(("cap", "brim")):
            ob.hide_render = True
            ob.hide_viewport = True
    cols = [(1.0, 0.45, 0.7), (0.4, 0.75, 1.0), (1.0, 0.85, 0.3), (0.6, 0.9, 0.5)]
    dirs = [(-0.75, -0.25, 0.6), (-0.3, -0.45, 0.85), (0.3, -0.45, 0.85), (0.75, -0.25, 0.6), (-0.5, 0.35, 0.8),
            (0.0, 0.1, 1.0), (0.5, 0.35, 0.8), (0.0, -0.6, 0.75), (-0.85, 0.3, 0.4), (0.85, 0.3, 0.4)]
    ctr = hw + Vector((0, 0.08, 0.08))
    objs = []
    for i, dv in enumerate(dirs):
        dv = Vector(dv).normalized()
        p = ctr + Vector((dv.x * 0.66, dv.y * 0.66, dv.z * 0.6))
        o = cyl(tuple(p), 0.11, 0.32, clay("curler%d" % (i % 4), cols[i % 4], gloss=True), None,
                rot=(0, R(90), 0), verts=16, name="curler")
        objs.append(o)
    objs.append(sphere(tuple(ctr), 0.6, (1.0, 1.0, 0.85), clay("opascalp", (0.92, 0.92, 0.9), bump=0.05), None,
                       name="opanet"))
    for o in objs:
        _parent_keep(o, c.head)
    return objs


def mohawk(c, hw, height=1.0, name="mohawk"):
    """Rainbow mohawk (front to back over the crown) built at world coords, parented to the head."""
    objs = []
    n = len(RAINBOW)
    for i, col in enumerate(RAINBOW):
        t = i / (n - 1)
        y = -0.42 + t * 0.95
        z = 0.5 + 0.18 * math.sin(math.pi * (0.25 + 0.6 * t))
        o = sphere(tuple(hw + Vector((0, y, z + 0.12))), 0.22, (0.55, 0.8, 1.9 * height),
                   clay("mohawk%d" % i, col, rough=0.4, bump=0.02), None, seg=20, name=name)
        o.rotation_euler[0] = R(-25 + 40 * t)
        objs.append(o)
    for o in objs:
        _parent_keep(o, c.head)
    return objs


def checker_mat(name, a, b, scale=2.4):
    m, nt, p = _mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ch = nt.nodes.new("ShaderNodeTexChecker")
    ch.inputs["Scale"].default_value = scale
    ch.inputs["Color1"].default_value = (*a, 1)
    ch.inputs["Color2"].default_value = (*b, 1)
    nt.links.new(tc.outputs["Object"], ch.inputs["Vector"])
    nt.links.new(ch.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.25
    return m


def barber_chair(x, y):
    """Red barber chair, chrome pedestal. A seated Char goes at (x, y, 0.1)."""
    g = empty((x, y, 0), "barberchair")
    red = clay("chairred", (0.85, 0.1, 0.15), gloss=True)
    chrome = clay("chrome", (0.85, 0.86, 0.9), rough=0.12, bump=0)
    cyl((x, y, 0.04), 0.45, 0.08, chrome, g, verts=32, bevel=0.02)
    cyl((x, y, 0.25), 0.1, 0.4, chrome, g, verts=16)
    box((x, y, 0.45), (0.85, 0.8, 0.14), red, g, 0.06)
    box((x, y + 0.42, 1.1), (0.85, 0.12, 1.15), red, g, 0.06)
    for sx in (-0.48, 0.48):
        box((x + sx, y + 0.05, 0.75), (0.1, 0.7, 0.1), chrome, g, 0.03)
    box((x, y - 0.55, 0.2), (0.5, 0.25, 0.05), chrome, g, 0.02)
    return g


def trockenhaube(x, y):
    """Hood dryer: a pink chair at (x, y) and behind it a stand with a big dome on a hinge (handle 'hood' = the
    pivot empty; rotate x negative to lift the dome up and back). A seated Char goes at (x, y, 0.1)."""
    h = {}
    pad = clay("dryerchair", (1.0, 0.55, 0.75), gloss=True)
    box((x, y, 0.45), (0.8, 0.75, 0.14), pad, None, 0.06)
    box((x, y + 0.4, 1.0), (0.8, 0.12, 1.0), pad, None, 0.06)
    for dx in (-0.32, 0.32):
        for dy in (-0.3, 0.3):
            cyl((x + dx, y + dy, 0.2), 0.035, 0.4, clay("chrome", (0.85, 0.86, 0.9), rough=0.12, bump=0), None, verts=12)
    chrome = clay("chrome", (0.85, 0.86, 0.9), rough=0.12, bump=0)
    cyl((x, y + 0.75, 1.3), 0.05, 2.6, chrome, None, verts=12)
    cyl((x, y + 0.75, 0.03), 0.35, 0.06, chrome, None, verts=24)
    piv = empty((x, y + 0.7, 2.75), "hoodpiv")
    dome_m = clay("dryerdome", (0.98, 0.7, 0.85), gloss=True)
    d = sphere((x, y + 0.12, 2.42), 0.62, (1.0, 1.0, 0.9), dome_m, piv, seg=32, name="dryerdome")
    torus((x, y + 0.12, 2.12), 0.6, 0.06, chrome, piv, name="dryerrim")
    capsule((x, y + 0.7, 2.75), (x, y + 0.3, 2.85), 0.05, chrome, piv, "dryerarm")
    h["hood"] = piv
    h["dome"] = d
    return h


def salon(chair=(0.0, 0.6), dryer=(-2.5, 0.9)):
    """'Salon Haarmonie'. Back wall y=3.4 (pink) with a big gold mirror with bulbs behind the barber chair, a neon
    sign, shelves with bottles; mint side walls; chequer floor; hood dryer on the left; plant and a poster on the
    right. Returns handles ('dryer')."""
    world_color((1.0, 0.9, 0.92), 0.5)
    h = {}
    plane((0, 0, 0), (30, 30), checker_mat("salonfloor", (0.96, 0.96, 0.96), (0.12, 0.12, 0.14), 1.6),
          name="salonfloor")
    wall = clay("salonwall", (1.0, 0.68, 0.78), bump=0.04)
    box((0, 3.5, 3.5), (20, 0.2, 7), wall, bevel=0, name="salonback")
    mint = clay("salonmint", (0.55, 0.9, 0.8), bump=0.04)
    for sx in (-7.0, 7.0):
        box((sx, -1.0, 3.5), (0.2, 10, 7), mint, bevel=0)
    box((0, 3.38, 0.5), (20, 0.04, 1.0), mint, bevel=0)
    # gold mirror with bulbs
    gold = clay("gold", (1.0, 0.75, 0.2), gloss=True)
    mx, mz = chair[0], 2.35
    box((mx, 3.36, mz), (2.2, 0.08, 2.4), gold, bevel=0.06)
    box((mx, 3.31, mz), (1.9, 0.04, 2.1), clay("mirrorglass", (0.7, 0.85, 0.95), rough=0.05, bump=0), bevel=0.01)
    for i in range(6):
        for sx in (-1.18, 1.18):
            sphere((mx + sx, 3.28, mz - 1.0 + i * 0.4), 0.07, (1, 1, 1), emit("bulb", (1.0, 0.92, 0.7), 8), seg=12,
                   name="mirrorbulb")
    # neon sign
    sign_text("SALON HAARMONIE", (mx, 3.36, 4.25), 0.42, (1.0, 0.25, 0.65))
    for ob in bpy.data.objects:
        if ob.type == 'FONT' and ob.data.body == "SALON HAARMONIE":
            ob.data.materials.clear()
            ob.data.materials.append(emit("neonpink", (1.0, 0.2, 0.65), 6))
    box((mx, 3.39, 4.3), (4.6, 0.04, 0.8), clay("signboard", (0.15, 0.1, 0.25), bump=0), bevel=0.02)
    # shelves with bottles left and right of the mirror
    rnd = random.Random(12)
    for sx in (-2.3, 2.3):
        for k in range(2):
            z = 1.6 + k * 0.9
            box((mx + sx, 3.2, z), (1.4, 0.35, 0.06), clay("shelfwood", (0.95, 0.95, 0.97), bump=0), bevel=0.01)
            for j in range(5):
                col = RAINBOW[rnd.randrange(len(RAINBOW))]
                hgt = rnd.uniform(0.22, 0.4)
                cyl((mx + sx - 0.5 + j * 0.25, 3.18, z + 0.03 + hgt / 2), 0.07, hgt,
                    clay("bottle%d" % j, col, gloss=True), verts=16)
                cyl((mx + sx - 0.5 + j * 0.25, 3.18, z + 0.06 + hgt), 0.03, 0.06, clay("cap", (0.1, 0.1, 0.1)),
                    verts=10)
    # side counter with a hair dryer + comb jar on the right
    box((3.2, 2.6, 0.5), (1.6, 0.7, 1.0), clay("counter", (0.98, 0.98, 0.98), bump=0.02), bevel=0.04)
    cyl((2.8, 2.6, 1.15), 0.12, 0.3, clay("jar", (0.6, 0.85, 1.0), rough=0.1, bump=0), verts=20)
    for i in range(3):
        box((2.75 + i * 0.05, 2.6, 1.35), (0.03, 0.02, 0.35), clay("comb%d" % i, RAINBOW[i * 2], bump=0), bevel=0.005)
    picture((4.8, 3.38, 2.4), 1.0, 1.3, art_rgb=(0.9, 0.5, 0.8), mountain=False)
    plant((5.8, 2.6, 0.0), 1.3)
    plant((-5.8, 2.6, 0.0), 1.2)
    wall_clock((-4.5, 3.38, 3.4), 0.35)
    barber_chair(*chair)
    h["dryer"] = trockenhaube(*dryer)
    # hair clippings on the floor
    hm = clay("clippings", (0.2, 0.11, 0.06), bump=0)
    for k in range(25):
        sphere((chair[0] + rnd.uniform(-1.2, 1.2), chair[1] + rnd.uniform(-1.0, 0.2), 0.01), 0.05, (1.6, 0.6, 0.2), hm,
               seg=8, name="clip")
    area_light((0, -8, 4.5), (0, 1, 1.4), 460, (1.0, 0.95, 0.9), 8)
    area_light((5, -3, 4), (0, 1, 1.2), 160, (1.0, 0.7, 0.9), 3)
    area_light((-5, -3, 4), (0, 1, 1.2), 160, (0.7, 0.9, 1.0), 3)
    for x in (-2.5, 2.5):
        point_light((x, 0.5, 6.0), 140, (1.0, 0.92, 0.85), 0.8)
    return h
