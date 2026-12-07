"""EP06 sets: dental practice exterior ('ZAHNARZT DR. BOHR' with a giant clay tooth), waiting room with aquarium,
treatment room with the dental chair. Props: Opa's dentures (chattering), whale, bonbon jar, dental tools.
Same clay look and scale as sets_ep05 (characters ~2.5 units tall, facing -y). Generic, no real brands."""
import math
import random

import bpy

from claylib import clay, emit, glass, sphere, box, cyl, torus, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, tiles, planks, plane, area_light, point_light, plant, tree, wall_clock

R = math.radians
MINT = (0.45, 0.78, 0.72)
WHITE = (0.96, 0.96, 0.95)
STEEL = (0.78, 0.8, 0.84)


def _metal(name, rgb=STEEL, rough=0.2):
    m = clay(name, rgb, rough=rough, bump=0)
    m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    return m


# ------------------------------------------------------------ props ---
def dentures(loc, s=1.0, parent=None, name="gebiss"):
    """Opa's dentures: pink gum arches with white teeth, upper fixed, lower on a hinge (group 'jaw', rotate x to
    chatter: negative opens). Front faces -y. Origin at the hinge (back middle)."""
    x, y, z = loc
    g = empty(loc, name, parent)
    gum = clay("gum", (0.92, 0.45, 0.5), rough=0.3, bump=0.02)
    tooth = clay("dtooth", (0.99, 0.98, 0.92), rough=0.15, bump=0)
    jaw = empty(loc, name + "_jaw", g)
    for part, dz, sgn in ((g, 0.06, 1), (jaw, -0.06, -1)):
        ring = torus((x, y - 0.12 * s, z + dz * s), 0.16 * s, 0.055 * s, gum, None, rot=(0, 0, R(180)), half=True,
                     name="gumarch")
        ring.scale = (1.0, 1.15, 1.0)
        _parent_keep(ring, part)
        for i in range(8):
            a = R(-80 + i * (160 / 7))
            tx, ty = x + math.sin(a) * 0.16 * s, y - 0.12 * s - math.cos(a) * 0.18 * s
            t = box((tx, ty, z + (dz - sgn * 0.045) * s), (0.055 * s, 0.04 * s, 0.07 * s), tooth, None, 0.012 * s,
                    "dtooth")
            t.rotation_euler[2] = a
            _parent_keep(t, part)
    return g, jaw


def chatter(jaw, f0, f1, period=3, amp=22):
    """Clack the lower jaw open/shut."""
    f, o = f0, True
    while f <= f1:
        jaw.rotation_euler[0] = R(-amp) if o else 0.0
        jaw.keyframe_insert("rotation_euler", index=0, frame=f)
        o = not o
        f += max(1, period // 2) if o else period - period // 2
    jaw.rotation_euler[0] = 0.0
    jaw.keyframe_insert("rotation_euler", index=0, frame=f1 + 2)


def bonbon_jar(loc, s=1.0, parent=None, name="bonbonglas", seed=4):
    """Big glass jar full of colourful wrapped sweets, red lid, 'BONBONS' label. Origin at its bottom."""
    x, y, z = loc
    g = empty(loc, name, parent)
    cyl((x, y, z + 0.4 * s), 0.3 * s, 0.8 * s, glass("jarglass", (0.85, 0.95, 1.0), 0.18), g, verts=40, name="jar")
    cyl((x, y, z + 0.84 * s), 0.27 * s, 0.1 * s, clay("jarlid", (0.85, 0.12, 0.12), gloss=True), g, verts=40,
        bevel=0.02, name="jarlid")
    rnd = random.Random(seed)
    cols = [(0.95, 0.2, 0.25), (1.0, 0.8, 0.1), (0.2, 0.7, 0.35), (0.25, 0.45, 0.95), (0.95, 0.5, 0.1),
            (0.8, 0.3, 0.85)]
    for i in range(34):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0, 0.2) * s
        sphere((x + math.cos(a) * r, y + math.sin(a) * r, z + rnd.uniform(0.08, 0.66) * s), 0.07 * s, (1.4, 1, 1),
               clay("bonbon%d" % (i % 6), cols[i % 6], gloss=True), g, seg=12, name="bonbon")
    box((x, y - 0.3 * s, z + 0.45 * s), (0.36 * s, 0.01, 0.16 * s), clay("jarlabel", (0.98, 0.95, 0.85), bump=0), g,
        0.01, "jarlabel")
    sign_text("BONBONS", (x, y - 0.315 * s, z + 0.42 * s), 0.07 * s, (0.75, 0.1, 0.1), parent=g)
    return g


def bonbon(loc, parent=None, rgb=(0.95, 0.2, 0.25), s=1.0):
    """Single wrapped sweet (candy + two twisted wrapper ends) along x."""
    x, y, z = loc
    g = empty(loc, "bonbon1", parent)
    m = clay("bonbonred", rgb, gloss=True)
    sphere((x, y, z), 0.1 * s, (1.3, 1, 1), m, g, seg=16)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.08 * s, radius2=0.0, depth=0.12 * s,
                                        location=(x + sx * 0.17 * s, y, z), rotation=(0, R(90 * sx), 0))
        c = bpy.context.object
        c.data.materials.append(m)
        _parent_keep(c, g)
    return g


def drill(loc, s=1.0, parent=None):
    """Dental handpiece: slim white body, steel head with burr at +x end. Origin at the back end (held)."""
    x, y, z = loc
    g = empty(loc, "drill", parent)
    capsule((x, y, z), (x + 0.42 * s, y, z), 0.035 * s, clay("drillbody", (0.95, 0.95, 0.96), gloss=True), g, "drillb")
    met = _metal("drillsteel")
    capsule((x + 0.42 * s, y, z), (x + 0.52 * s, y, z - 0.02 * s), 0.03 * s, met, g, "drillneck")
    capsule((x + 0.52 * s, y, z - 0.02 * s), (x + 0.52 * s, y, z - 0.11 * s), 0.008 * s, met, g, "burr")
    capsule((x - 0.25 * s, y, z - 0.05 * s), (x, y, z), 0.02 * s, clay("hose", (0.2, 0.2, 0.22), bump=0), g, "hose")
    return g


def mirror_tool(loc, s=1.0, parent=None):
    x, y, z = loc
    g = empty(loc, "mirror", parent)
    met = _metal("toolsteel")
    capsule((x, y, z), (x + 0.36 * s, y, z), 0.014 * s, met, g, "mirrorstick")
    cyl((x + 0.4 * s, y, z), 0.05 * s, 0.01 * s, _metal("mirrorface", (0.95, 0.97, 1.0), 0.02), g,
        rot=(0, R(70), 0), name="mirrorhead")
    return g


def pliers(loc, s=1.0, parent=None):
    x, y, z = loc
    g = empty(loc, "pliers", parent)
    met = _metal("toolsteel")
    for sy in (-0.03, 0.03):
        capsule((x, y + sy * s, z), (x + 0.42 * s, y - sy * 0.3 * s, z), 0.018 * s, met, g, "pliersarm")
    return g


def suction(loc, s=1.0, parent=None):
    x, y, z = loc
    g = empty(loc, "suction", parent)
    capsule((x, y, z), (x + 0.35 * s, y, z + 0.05 * s), 0.03 * s, clay("sucker", (0.35, 0.6, 0.95), gloss=True), g,
            "sucker")
    return g


TOOLS = (drill, mirror_tool, pliers, suction)


def head_mirror(head, hw, name="headmirror"):
    """ENT/dentist head mirror on a band around the head (hw = head world point)."""
    from mathutils import Vector
    band = torus(tuple(hw + Vector((0, 0.02, 0.38))), 0.62, 0.04, clay("hmband", (0.15, 0.15, 0.18), bump=0), None,
                 name=name + "band")
    band.scale = (1.0, 1.0, 1.0)
    disc = cyl(tuple(hw + Vector((0, -0.66, 0.55))), 0.22, 0.04, _metal("hmdisc", (0.92, 0.94, 0.98), 0.05), None,
               rot=(R(70), 0, 0), name=name)
    rim = torus(tuple(hw + Vector((0, -0.665, 0.55))), 0.22, 0.025, _metal("hmrim", (0.6, 0.6, 0.65)), None,
                rot=(R(70), 0, 0), name=name + "rim")
    for o in (band, disc, rim):
        _parent_keep(o, head)
    return disc


def whale(loc, s=1.0, parent=None):
    """Cartoon whale facing -x (head left), origin at body centre. Returns (group, spout group, eye objects)."""
    x, y, z = loc
    g = empty(loc, "whale", parent)
    body = clay("whalebody", (0.28, 0.42, 0.7), bump=0.05, rough=0.5)
    belly = clay("whalebelly", (0.85, 0.88, 0.9), bump=0.03)
    sphere((x, y, z), 0.7 * s, (1.35, 0.75, 0.72), body, g, seg=40, name="whalebody")
    sphere((x - 0.15 * s, y - 0.12 * s, z - 0.22 * s), 0.6 * s, (1.25, 0.6, 0.42), belly, g, seg=32, name="whalebelly")
    capsule((x + 0.8 * s, y, z + 0.05 * s), (x + 1.25 * s, y, z + 0.25 * s), 0.16 * s, body, g, "whaletail")
    for sy in (-1, 1):
        f = sphere((x + 1.32 * s, y + sy * 0.22 * s, z + 0.33 * s), 0.24 * s, (0.6, 1.2, 0.18), body, g, name="fluke")
        f.rotation_euler = (R(sy * 20), R(-30), 0)
        fin = sphere((x - 0.2 * s, y + sy * 0.5 * s, z - 0.25 * s), 0.18 * s, (1.3, 0.5, 0.2), body, g, name="fin")
        fin.rotation_euler = (R(sy * 40), 0, 0)
    eyes = []
    for sy in (-1, 1):
        e = sphere((x - 0.62 * s, y + sy * 0.4 * s, z + 0.08 * s), 0.1 * s, (1, 0.6, 1),
                   clay("eyewhite", (0.97, 0.97, 0.96), rough=0.12, bump=0), g, name="whaleeye")
        sphere((x - 0.68 * s, y + sy * 0.45 * s, z + 0.09 * s), 0.055 * s, (1, 0.6, 1),
               clay("dark", (0.03, 0.025, 0.025), rough=0.25, bump=0), g, name="whalepupil")
        eyes.append(e)
    capsule((x - 0.9 * s, y - 0.3 * s, z - 0.12 * s), (x - 0.6 * s, y - 0.5 * s, z - 0.15 * s), 0.025 * s,
            clay("dark", (0.03, 0.025, 0.025), rough=0.25, bump=0), g, "whalesmile")
    sp = empty((x - 0.2 * s, y, z + 0.5 * s), "spout", g)
    wm = clay("spoutwater", (0.6, 0.85, 1.0), gloss=True)
    for i in range(7):
        a = i / 7 * 2 * math.pi
        sphere((x - 0.2 * s + math.cos(a) * 0.12 * s, y + math.sin(a) * 0.12 * s, z + (0.75 + 0.1 * (i % 2)) * s),
               0.08 * s, (1, 1, 1.4), wm, sp, seg=12, name="spoutdrop")
    capsule((x - 0.2 * s, y, z + 0.45 * s), (x - 0.2 * s, y, z + 0.75 * s), 0.05 * s, wm, sp, "spoutjet")
    return g, sp, eyes


def fish(loc, rgb=(1.0, 0.5, 0.1), s=1.0, parent=None, name="fish"):
    x, y, z = loc
    g = empty(loc, name, parent)
    m = clay(name + "m", rgb, gloss=True)
    sphere((x, y, z), 0.1 * s, (1.4, 0.6, 1), m, g, seg=16)
    sphere((x + 0.15 * s, y, z), 0.07 * s, (0.4, 0.3, 1.2), m, g, seg=12)
    sphere((x - 0.08 * s, y - 0.06 * s, z + 0.02 * s), 0.02 * s, (1, 1, 1), clay("dark", (0.03, 0.025, 0.025)), g, seg=8)
    return g


# ------------------------------------------------------------ exterior ---
def praxis_exterior():
    """Practice front at y=4: white facade, door, 'ZAHNARZT' sign, giant clay tooth above, 'DR. BOHR' plate."""
    world_color((0.6, 0.75, 0.95), 0.9)
    plane((0, -2, 0), (60, 30), tiles("pave6", (0.72, 0.7, 0.68), scale=1.0, rough=0.5), name="pave")
    fac = clay("facade6", (0.98, 0.72, 0.55), bump=0.05, rough=0.7)
    box((0, 6.5, 4.5), (18, 5, 9), fac, bevel=0, name="building")
    box((0, 4.02, 0.08), (18, 0.05, 0.16), clay("plinth", (0.5, 0.5, 0.52), bump=0.1), bevel=0)
    box((0, 3.98, 1.5), (1.9, 0.12, 3.0), glass("doorglass", (0.6, 0.8, 0.95), 0.6), bevel=0.02, name="door")
    box((0, 3.96, 1.5), (2.1, 0.08, 3.2), clay("doorframe", (0.85, 0.85, 0.87), bump=0), bevel=0.03)
    for x in (-4.5, 4.5):
        for zz in (1.8, 5.4):
            box((x, 3.98, zz), (2.4, 0.1, 1.8), clay("win6", (0.35, 0.5, 0.65), gloss=True), bevel=0.02)
            box((x, 3.95, zz - 0.95), (2.6, 0.2, 0.12), clay("sill", (0.85, 0.85, 0.85), bump=0), bevel=0.02)
    box((0, 3.9, 3.75), (5.6, 0.12, 0.85), clay("signmint", MINT, bump=0), bevel=0.04, name="sign")
    sign_text("ZAHNARZT", (0, 3.82, 3.58), 0.55, (0.98, 0.98, 0.98), extrude=0.03)
    # giant tooth on the sign
    tm = clay("bigtooth", (0.99, 0.99, 0.96), rough=0.2, bump=0)
    tg = empty((0, 3.7, 5.2), "bigtooth")
    sphere((0, 3.7, 5.35), 0.75, (1.15, 0.7, 0.75), tm, tg, name="toothcrown")
    for sx in (-0.35, 0.35):
        capsule((sx, 3.7, 5.0), (sx * 0.8, 3.7, 4.45), 0.28, tm, tg, "toothroot")
    for sx in (-0.25, 0.25):
        sphere((sx, 3.18, 5.45), 0.09, (1, 0.5, 1), clay("dark", (0.03, 0.025, 0.025), rough=0.25, bump=0), tg,
               name="tootheye")
    torus((0, 3.17, 5.2), 0.18, 0.03, clay("dark", (0.03, 0.025, 0.025)), tg, rot=(R(90), 0, 0), half=True,
          name="toothsmile")
    box((2.1, 3.9, 2.0), (1.1, 0.05, 0.7), clay("brass6", (0.85, 0.7, 0.35), gloss=True), bevel=0.02)
    sign_text("DR. BOHR", (2.1, 3.86, 2.08), 0.17, (0.1, 0.1, 0.1))
    sign_text("ALLE KASSEN", (2.1, 3.86, 1.82), 0.1, (0.1, 0.1, 0.1))
    tree((-7.5, 2.5, 0), 1.3, seed=5)
    tree((7.5, 2.2, 0), 1.2, seed=6)
    for x in (-2.0, 2.2):
        plant((x, 3.2, 0), 1.2)
    sun = bpy.data.lights.new("sun", 'SUN')
    sun.energy = 3.2
    sun.color = (1.0, 0.95, 0.85)
    so = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (R(50), R(10), R(30))
    area_light((0, -9, 4), (0, 2, 1.5), 400, (1.0, 0.97, 0.92), 6)
    return tg


# ------------------------------------------------------------ waiting room ---
def waiting_room():
    """Back wall y=2.0 with a row of chairs (du sits at x=-0.6), aquarium on a low cabinet at x=1.9,
    door 'BEHANDLUNG 1' on the left wall area (x=-3.2). Returns handles."""
    world_color((0.95, 0.85, 0.6), 0.35)
    h = {}
    plane((0, 0, 0), (20, 20), tiles("wrfloor", (0.45, 0.7, 0.92), scale=0.7, rough=0.35), name="wrfloor")
    wall = clay("wrwall", (0.99, 0.78, 0.35), bump=0.03)
    box((0, 2.2, 3.0), (14, 0.2, 6), wall, bevel=0, name="wrback")
    for sx in (-5.2, 5.2):
        box((sx, -1.0, 3.0), (0.2, 7, 6), wall, bevel=0)
    box((0, 2.08, 0.5), (14, 0.05, 1.0), clay("dado", (0.2, 0.5, 0.9), bump=0.02), bevel=0)
    # chairs
    seat = clay("wrchair", (0.95, 0.55, 0.2), gloss=True)
    leg = _metal("chairleg")
    for x in (-2.4, -1.5, -0.6, 0.3):
        box((x, 1.2, 0.45), (0.75, 0.7, 0.1), seat, bevel=0.04)
        box((x, 1.55, 0.95), (0.75, 0.08, 0.8), seat, bevel=0.04)
        for sx in (-0.3, 0.3):
            cyl((x + sx, 1.2, 0.22), 0.025, 0.44, leg)
    # door
    box((-3.6, 2.08, 1.55), (1.4, 0.1, 3.1), clay("wrdoor", (0.97, 0.97, 0.97), bump=0.02), bevel=0.03, name="wrdoor")
    box((-3.6, 2.02, 2.6), (1.0, 0.03, 0.3), clay("doorsign", MINT, bump=0), bevel=0.01)
    sign_text("BEHANDLUNG 1", (-3.6, 2.0, 2.55), 0.11, (1, 1, 1))
    sphere((-3.05, 2.0, 1.5), 0.06, (1, 1, 1), leg)
    # aquarium on a cabinet
    box((1.9, 1.6, 0.45), (1.8, 0.8, 0.9), clay("aqcab", (0.55, 0.38, 0.25), bump=0.05), bevel=0.03)
    AQ = (1.9, 1.6, 1.4)
    h["aq"] = AQ
    box((AQ[0], AQ[1], AQ[2]), (1.6, 0.7, 1.0), glass("aqglass", (0.85, 0.95, 1.0), 0.15), bevel=0.01, name="aqglass")
    box((AQ[0], AQ[1], AQ[2] - 0.06), (1.54, 0.64, 0.84), glass("aqwater", (0.35, 0.7, 0.9), 0.35), bevel=0.0,
        name="aqwater")
    box((AQ[0], AQ[1], AQ[2] - 0.45), (1.54, 0.64, 0.08), clay("gravel", (0.8, 0.7, 0.5), bump=0.6), bevel=0.0)
    h["lid"] = box((AQ[0], AQ[1], AQ[2] + 0.52), (1.66, 0.76, 0.06), clay("aqlid", (0.15, 0.15, 0.17), bump=0),
                   bevel=0.01, name="aqlid")
    pm = clay("aqplant", (0.2, 0.65, 0.3), bump=0.1)
    for i, px in enumerate((-0.55, -0.4, 0.5)):
        capsule((AQ[0] + px, AQ[1] + 0.15, AQ[2] - 0.42), (AQ[0] + px + 0.05, AQ[1] + 0.15, AQ[2] + 0.05 - 0.1 * i),
                0.04, pm, None, "aqplant")
    point_light((AQ[0], AQ[1], AQ[2] + 0.35), 25, (0.6, 0.85, 1.0), 0.2)
    # coffee table + magazines, plant, clock, poster
    box((-1.0, -0.2, 0.4), (1.4, 0.7, 0.06), clay("wrtable", (0.9, 0.88, 0.84), bump=0.02), bevel=0.02)
    for sx in (-0.6, 0.6):
        cyl((-1.0 + sx, -0.2, 0.2), 0.03, 0.4, leg)
    for k, col in enumerate(((0.9, 0.3, 0.3), (0.3, 0.6, 0.9), (0.95, 0.85, 0.3))):
        box((-1.2 + k * 0.25, -0.2, 0.45 + k * 0.012), (0.36, 0.48, 0.012), clay("mag%d" % k, col, bump=0), bevel=0.0,
            rot=(0, 0, R(-15 + k * 18)))
    plant((-4.5, 1.6, 0), 1.4)
    wall_clock((-1.0, 2.08, 3.2), 0.35)
    box((0.4, 2.08, 2.6), (1.3, 0.04, 1.7), clay("poster6", (0.98, 0.97, 0.93), bump=0), bevel=0.01)
    sphere((0.4, 2.03, 2.8), 0.32, (1.1, 0.4, 0.9), clay("bigtooth", (0.99, 0.99, 0.96), rough=0.2, bump=0))
    sign_text("ZAHNSEIDE", (0.4, 2.02, 2.25), 0.13, (0.1, 0.5, 0.45))
    sign_text("RETTET LEBEN", (0.4, 2.02, 2.05), 0.1, (0.1, 0.1, 0.1))
    for x in (-2.0, 1.5):
        box((x, 0.3, 5.95), (1.6, 0.8, 0.08), emit("wrlamp", (1.0, 0.98, 0.94), 4), bevel=0.01)
        point_light((x, 0.3, 5.6), 170, (1.0, 0.97, 0.9), 0.6)
    area_light((0, -7, 3.5), (0, 1.5, 1.4), 360, (1.0, 0.97, 0.94), 7)
    area_light((4, -2, 4), (0, 1, 1.2), 150, (0.9, 0.95, 1.0), 3)
    return h


# ------------------------------------------------------------ treatment room ---
def treatment_room(chair_angle=-28):
    """Dental chair at the origin facing -y, reclined about the hip pivot (empty 'dpiv' at z=0.9 that also
    carries the patient). Lamp overhead (empty 'dlamp'), tray to the right (x=1.25). Back wall y=2.6.
    Returns handles: dpiv, lamp, tray (world point of the tray top), lampface."""
    world_color((0.7, 0.85, 1.0), 0.35)
    h = {}
    plane((0, 0, 0), (20, 20), planks("trfloor", (0.75, 0.5, 0.3), scale=0.6), name="trfloor")
    wall = clay("trwall", (0.45, 0.75, 0.98), bump=0.02)
    box((0, 2.7, 3.0), (14, 0.2, 6), wall, bevel=0, name="trback")
    for sx in (-4.2, 4.2):
        box((sx, -0.5, 3.0), (0.2, 8, 6), wall, bevel=0)
    box((0, 2.58, 0.6), (14, 0.05, 1.2), clay("trdado", (0.15, 0.75, 0.6), bump=0.02), bevel=0)
    # cabinets + sink on the back wall
    box((-2.4, 2.25, 0.5), (2.4, 0.6, 1.0), clay("trcab", (0.97, 0.97, 0.97), bump=0.02), bevel=0.03)
    box((-2.4, 2.25, 1.02), (2.5, 0.65, 0.06), clay("trtop", (0.3, 0.32, 0.35), bump=0.02), bevel=0.01)
    cyl((-2.0, 2.2, 1.06), 0.22, 0.04, _metal("sink"), verts=32)
    capsule((-2.0, 2.45, 1.05), (-2.0, 2.3, 1.35), 0.03, _metal("tap"), None, "tap")
    box((2.6, 2.4, 3.3), (1.4, 0.05, 1.8), clay("xray", (0.12, 0.14, 0.18), bump=0), bevel=0.02)
    tm = emit("xraytooth", (0.85, 0.9, 1.0), 1.2)
    for i in range(6):
        sphere((2.05 + i * 0.22, 2.36, 3.55), 0.09, (0.9, 0.5, 1.3), tm, None, seg=12, name="xt")
        sphere((2.05 + i * 0.22, 2.36, 3.05), 0.09, (0.9, 0.5, 1.3), tm, None, seg=12, name="xt")
    box((-0.4, 2.58, 3.4), (1.2, 0.04, 1.5), clay("poster7", (0.98, 0.97, 0.93), bump=0), bevel=0.01)
    sign_text("2X TÄGLICH", (-0.4, 2.54, 3.6), 0.15, (0.1, 0.5, 0.45))
    sign_text("PUTZEN!", (-0.4, 2.54, 3.3), 0.2, (0.85, 0.15, 0.15))
    # chair: base + column fixed, everything else under the pivot
    seatm = clay("dchair", (0.95, 0.3, 0.45), gloss=True)
    base = clay("dbase", (0.9, 0.9, 0.92), bump=0)
    cyl((0, -0.1, 0.06), 0.5, 0.12, base, verts=40, bevel=0.03)
    cyl((0, -0.1, 0.4), 0.16, 0.6, base, verts=32)
    piv = empty((0, 0, 0.9), "dpiv")
    h["dpiv"] = piv
    box((0, -0.25, 0.64), (1.0, 1.0, 0.16), seatm, piv, 0.06, "dseat")
    box((0, -0.85, 0.42), (0.9, 0.7, 0.12), seatm, piv, 0.05, "dlegrest").rotation_euler[0] = R(-30)
    box((0, 0.58, 1.55), (1.0, 0.18, 1.55), seatm, piv, 0.07, "dback")
    sphere((0, 0.62, 2.55), 0.32, (1.3, 0.5, 0.8), seatm, piv, name="dheadrest")
    for sx in (-0.6, 0.6):
        box((sx, -0.1, 0.95), (0.14, 0.8, 0.1), seatm, piv, 0.04, "darmrest")
    piv.rotation_euler[0] = R(chair_angle)
    # spittoon on the left
    cyl((-1.0, 0.2, 0.55), 0.06, 1.1, base, verts=16)
    sphere((-1.0, 0.0, 1.15), 0.24, (1, 1, 0.45), clay("spit", (0.97, 0.97, 0.97), rough=0.15, bump=0))
    # lamp on an arm from the ceiling
    lamp = empty((0.3, -0.9, 3.6), "dlamp")
    h["lamp"] = lamp
    capsule((0.3, 0.6, 6.0), (0.3, 0.2, 4.2), 0.05, base, lamp, "lamparm")
    capsule((0.3, 0.2, 4.2), (0.3, -0.9, 3.8), 0.05, base, lamp, "lamparm")
    sphere((0.3, -0.9, 3.6), 0.38, (1.3, 0.8, 0.5), clay("lamphead", (0.95, 0.95, 0.97), gloss=True), lamp,
           name="lamphead")
    lf = sphere((0.3, -0.9, 3.42), 0.3, (1.2, 0.7, 0.2), emit("lampface", (1.0, 0.98, 0.9), 6), lamp, name="lampface")
    h["lampface"] = lf
    bpy.ops.object.light_add(type='SPOT', location=(0.3, -0.9, 3.4))
    sp = bpy.context.object
    sp.data.energy = 220
    sp.data.spot_size = R(50)
    sp.data.color = (1.0, 0.98, 0.92)
    sp.rotation_euler = (R(-15), 0, 0)
    _parent_keep(sp, lamp)
    # tray on a swing arm (right)
    tray = (1.25, -0.6, 1.6)
    h["tray"] = tray
    cyl((1.25, 0.6, 0.8), 0.06, 1.6, base, verts=16)
    capsule((1.25, 0.6, 1.55), (1.25, -0.4, 1.55), 0.05, base, None, "trayarm")
    box(tray, (0.9, 0.6, 0.04), _metal("traysteel"), None, 0.01, "tray")
    for i, fn in enumerate((mirror_tool, pliers, suction)):
        o = fn((1.0, -0.8 + i * 0.18, 1.64), 0.9)
    for x in (-1.6, 1.6):
        box((x, 0.0, 5.95), (1.6, 0.8, 0.08), emit("trlamp", (1.0, 0.99, 0.97), 4), bevel=0.01)
        point_light((x, 0.0, 5.6), 140, (1.0, 0.98, 0.94), 0.6)
    area_light((0, -7, 3.5), (0, 1.5, 1.4), 330, (1.0, 0.96, 0.9), 7)
    area_light((3.5, -2, 3.5), (0, 0, 1.4), 120, (1.0, 0.85, 0.95), 3)
    return h


# ------------------------------------------------------------ rave ---
NEON = [(1.0, 0.1, 0.6), (0.1, 0.9, 1.0), (0.6, 1.0, 0.1), (1.0, 0.75, 0.05), (0.6, 0.2, 1.0)]


def rave(seed=2):
    """Dark purple club: glowing dance floor tiles, DJ booth with 'RAVE' neon sign at the back (y=4), disco ball,
    coloured spot lights, laser beams (handles 'lasers' to animate), smoke-free. Dancers stand around y=0."""
    world_color((0.12, 0.05, 0.2), 0.4)
    h = {}
    rnd = random.Random(seed)
    box((0, 0, -0.05), (16, 14, 0.1), clay("ravebase", (0.05, 0.03, 0.08), bump=0), bevel=0)
    tiles_ = []
    for ix in range(-5, 6):
        for iy in range(-4, 5):
            col = NEON[(ix * 3 + iy * 7) % 5]
            t = box((ix * 1.0, iy * 1.0 + 0.5, 0.0), (0.94, 0.94, 0.04), emit("tile%d" % ((ix * 3 + iy * 7) % 5),
                    col, 1.2), None, 0.02, "dtile")
            tiles_.append(t)
    h["tiles"] = tiles_
    wall = clay("ravewall", (0.18, 0.06, 0.3), bump=0.05)
    box((0, 5.2, 3.5), (16, 0.2, 7), wall, bevel=0)
    for sx in (-6.5, 6.5):
        box((sx, 0, 3.5), (0.2, 14, 7), wall, bevel=0)
    # DJ booth + sign
    box((0, 4.2, 0.6), (3.2, 1.0, 1.2), clay("booth", (0.1, 0.1, 0.12), gloss=True), bevel=0.05)
    box((0, 3.68, 0.6), (3.0, 0.04, 0.12), emit("boothline", (0.1, 0.9, 1.0), 4), bevel=0.01)
    for sx in (-0.7, 0.7):
        cyl((sx, 4.2, 1.22), 0.35, 0.05, clay("deck", (0.2, 0.2, 0.22), gloss=True))
    sign_text("RAVE", (0, 5.05, 3.6), 1.2, (1.0, 0.2, 0.7), extrude=0.05)
    for o in bpy.data.objects:
        if o.type == 'FONT' and o.data.body == "RAVE":
            o.data.materials.clear()
            o.data.materials.append(emit("ravesign", (1.0, 0.15, 0.65), 6))
    for x in (-4.5, 4.5):    # speakers
        box((x, 4.4, 1.5), (1.4, 1.0, 3.0), clay("speaker", (0.08, 0.08, 0.1), bump=0), bevel=0.05)
        for z in (0.8, 2.0):
            cyl((x, 3.88, z), 0.45, 0.05, clay("cone", (0.25, 0.25, 0.28), gloss=True), rot=(R(90), 0, 0))
    # disco ball
    ball = sphere((0, 1.0, 5.6), 0.6, (1, 1, 1), _metal("discoball", (0.9, 0.9, 0.95), 0.05), seg=16, name="discoball")
    for poly in ball.data.polygons:
        poly.use_smooth = False
    h["ball"] = ball
    capsule((0, 1.0, 6.2), (0, 1.0, 7.0), 0.02, clay("wire", (0.1, 0.1, 0.1)), None, "wire")
    # lasers from the booth
    lasers = []
    for i in range(6):
        g = empty((0, 4.0, 2.2), "laser%d" % i)
        capsule((0, 4.0, 2.2), (0, -6.0, 2.2 + rnd.uniform(-0.5, 2.5)), 0.015,
                emit("laser%d" % (i % 5), NEON[i % 5], 12), g, "laserbeam")
        g.rotation_euler[2] = R(-40 + i * 16)
        lasers.append(g)
    h["lasers"] = lasers
    # coloured lights
    for (x, y), col in zip(((-3, -1), (3, -1), (-2, 3), (2, 3), (0, -3)), NEON):
        point_light((x, y, 4.0), 260, col, 0.5)
    area_light((0, -7, 3), (0, 1, 1.5), 160, (0.8, 0.6, 1.0), 6)
    return h


def glowstick(loc, col=0, parent=None, length=0.35, axis=(0, 0, 1)):
    from mathutils import Vector
    a = Vector(loc)
    return capsule(tuple(a), tuple(a + Vector(axis) * length), 0.03, emit("glow%d" % col, NEON[col % 5], 5), parent,
                   "glowstick")


def glow_necklace(head_obj, hw, col=1, name="neckl"):
    """Glow necklace around the neck (hw = head world point)."""
    from mathutils import Vector
    o = torus(tuple(hw + Vector((0, 0, -0.62))), 0.32, 0.03, emit("glow%d" % col, NEON[col % 5], 5), None,
              rot=(R(-12), 0, 0), name=name)
    _parent_keep(o, head_obj.parent)
    return o


def sunglasses(head_obj, hw, name="shades"):
    from mathutils import Vector
    m = clay("shades", (0.02, 0.02, 0.03), gloss=True)
    objs = []
    for sx in (-0.24, 0.24):
        o = sphere(tuple(hw + Vector((sx, -0.6, 0.08))), 0.21, (1.1, 0.35, 0.8), m, None, name=name)
        objs.append(o)
    objs.append(capsule(tuple(hw + Vector((-0.08, -0.66, 0.12))), tuple(hw + Vector((0.08, -0.66, 0.12))), 0.03, m, None,
                        name + "bridge"))
    for o in objs:
        _parent_keep(o, head_obj)
    return objs
