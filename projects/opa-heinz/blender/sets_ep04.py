"""EP04 sets: Swedish-style furniture store (blue box with a yellow band) – parking lot, showroom hall,
checkout. Same clay look and scale as sets_ep03 (characters ~2.5 units tall, facing -y).

The store is generic ('HEJ MÖBEL'), no real logos. Showroom: big hall, grey floor with a yellow walkway arrow
line, room sets (sofa corner, shelves, bed), price tags, hanging lamps."""
import math
import random

import bpy
from mathutils import Vector

from claylib import clay, emit, sphere, box, cyl, torus, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, tiles, planks, plane, area_light, point_light, plant, asphalt_mat, car2

R = math.radians
BLUE = (0.05, 0.22, 0.62)
YELLOW = (0.98, 0.8, 0.08)
WOOD = (0.86, 0.7, 0.48)
BOX_COL = (0.72, 0.55, 0.36)


# ------------------------------------------------------------ props ---
def kallax(loc, nx=2, nz=4, rgb=(0.97, 0.96, 0.93), rot_z=0.0, parent=None, name="shelf", fill=0.5, seed=1):
    """Cube shelf (nx by nz cells of 0.4). Origin at the bottom centre. Returns the group empty."""
    g = empty(loc, name, parent)
    x, y, z = loc
    m = clay("shelfm%s" % (rgb,), rgb, bump=0.03, rough=0.5)
    c = 0.42
    w, h = nx * c, nz * c
    t = 0.045
    for i in range(nx + 1):
        box((x - w / 2 + i * c, y, z + h / 2), (t, 0.4, h + t), m, g, 0.01, name + "_v")
    for j in range(nz + 1):
        box((x, y, z + j * c), (w + t, 0.4, t), m, g, 0.01, name + "_h")
    box((x, y + 0.19, z + h / 2), (w, 0.02, h), m, g, 0.0, name + "_back")
    rnd = random.Random(seed)
    cols = [(0.85, 0.3, 0.3), (0.3, 0.55, 0.85), (0.95, 0.8, 0.3), (0.4, 0.7, 0.45), (0.9, 0.9, 0.88)]
    for i in range(nx):
        for j in range(nz):
            if rnd.random() < fill:
                cx, cz = x - w / 2 + (i + 0.5) * c, z + j * c + t
                if rnd.random() < 0.5:   # storage box
                    box((cx, y - 0.02, cz + 0.16), (0.33, 0.33, 0.31), clay("sbox%d" % ((i + j * 3) % 5),
                        cols[(i + j * 3) % 5], bump=0.1, rough=0.8), g, 0.03, "sbox")
                else:                    # books / vase
                    for k in range(3):
                        box((cx - 0.1 + k * 0.08, y, cz + 0.13), (0.06, 0.25, 0.26), clay("book%d" % k,
                            cols[(k + i) % 5], bump=0.02), g, 0.01, "book")
    g.rotation_euler[2] = rot_z
    return g


def flatpack(loc, s=(0.9, 0.2, 1.4), rot_z=0.0, parent=None, label=True, name="flatpack"):
    """Brown flat-pack box with a white label."""
    x, y, z = loc
    o = box((x, y, z + s[2] / 2), s, clay("cardboard", BOX_COL, bump=0.15, rough=0.9), parent, 0.015, name,
            rot=(0, 0, rot_z))
    if label:
        c, sn = math.cos(rot_z), math.sin(rot_z)
        dy = -s[1] / 2 - 0.006
        box((x - sn * dy, y + c * dy, z + s[2] * 0.62), (s[0] * 0.5, 0.01, s[2] * 0.2),
            clay("boxlabel", (0.97, 0.97, 0.95), bump=0), o, 0.0, "label", rot=(0, 0, rot_z))
    return o


def sofa(loc, rgb=(0.55, 0.62, 0.7), rot_z=0.0, name="sofa"):
    g = empty(loc, name)
    x, y, z = loc
    m = clay(name + "m", rgb, bump=0.25, rough=0.9)
    box((x, y, z + 0.3), (2.2, 0.9, 0.4), m, g, 0.12)
    box((x, y + 0.38, z + 0.75), (2.2, 0.25, 0.7), m, g, 0.12)
    for sx in (-1.05, 1.05):
        box((x + sx, y, z + 0.55), (0.25, 0.9, 0.55), m, g, 0.1)
    for sx in (-0.5, 0.5):
        box((x + sx, y - 0.05, z + 0.56), (0.95, 0.75, 0.16), clay(name + "c", tuple(c * 1.1 for c in rgb),
            bump=0.3, rough=0.9), g, 0.07)
    for sx in (-0.9, 0.9):
        for sy in (-0.35, 0.35):
            cyl((x + sx, y + sy, z + 0.05), 0.04, 0.1, clay("sofaleg", (0.3, 0.2, 0.1)), g)
    sphere((x - 0.6, y + 0.2, z + 0.85), 0.2, (1, 0.5, 1), clay("pillow1", (0.95, 0.75, 0.3), bump=0.2), g)
    g.rotation_euler[2] = rot_z
    return g


def bed(loc, rgb=(0.92, 0.92, 0.95), rot_z=0.0, name="bed"):
    """Double bed, headboard at +y. Returns (group, duvet)."""
    g = empty(loc, name)
    x, y, z = loc
    wood = clay("bedwood", WOOD, bump=0.05)
    box((x, y, z + 0.2), (1.8, 2.2, 0.3), wood, g, 0.04)
    box((x, y + 1.12, z + 0.6), (1.9, 0.1, 1.1), wood, g, 0.04)
    box((x, y, z + 0.45), (1.7, 2.1, 0.25), clay("mattress", (0.97, 0.97, 0.97), bump=0.05), g, 0.08)
    for sx in (-0.42, 0.42):
        box((x + sx, y + 0.82, z + 0.65), (0.7, 0.35, 0.18), clay("pillow", (0.98, 0.98, 1.0), bump=0.15), g, 0.08)
    duvet = box((x, y - 0.25, z + 0.62), (1.75, 1.55, 0.14), clay("duvet", rgb, bump=0.3, rough=0.9), g, 0.07,
                "duvet")
    g.rotation_euler[2] = rot_z
    return g, duvet


def price_tag(loc, text, parent=None, rot_z=0.0):
    x, y, z = loc
    g = empty(loc, "tag", parent)
    box((x, y, z), (0.55, 0.02, 0.32), clay("tagyellow", YELLOW, bump=0), g, 0.02)
    sign_text(text, (x, y - 0.015, z - 0.06), 0.16, (0.05, 0.05, 0.05), parent=g)
    g.rotation_euler[2] = rot_z
    return g


def floor_lamp(loc):
    x, y, z = loc
    cyl((x, y, z + 0.02), 0.2, 0.04, clay("lampbase", (0.15, 0.15, 0.15)), bevel=0.01)
    cyl((x, y, z + 0.8), 0.02, 1.6, clay("lampbase", (0.15, 0.15, 0.15)))
    sphere((x, y, z + 1.65), 0.28, (1, 1, 0.7), emit("lampshade", (1.0, 0.9, 0.7), 3))


def tealight(loc, parent=None):
    x, y, z = loc
    g = empty(loc, "tealight", parent)
    cyl((x, y, z + 0.022), 0.06, 0.045, clay("tealightcup", (0.85, 0.86, 0.88), rough=0.25, bump=0), g, verts=16)
    cyl((x, y, z + 0.046), 0.052, 0.004, clay("wax", (0.98, 0.98, 0.96), bump=0), g, verts=16)
    cyl((x, y, z + 0.06), 0.005, 0.025, clay("wick", (0.1, 0.1, 0.1)), g, verts=6)
    return g


def hexkey(loc, s=1.0, parent=None):
    """L-shaped Allen key (Inbusschlüssel), shiny. Origin at the short leg's tip (held between the fingers)."""
    g = empty(loc, "hexkey", parent)
    x, y, z = loc
    m = clay("hexmetal", (0.75, 0.76, 0.8), rough=0.15, bump=0)
    m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    capsule((x, y, z), (x + 0.12 * s, y, z), 0.025 * s, m, g, "hexshort")
    capsule((x + 0.12 * s, y, z), (x + 0.12 * s, y, z - 0.55 * s), 0.025 * s, m, g, "hexlong")
    return g


def cash_stack(loc, parent=None):
    x, y, z = loc
    g = empty(loc, "cash", parent)
    for i in range(4):
        box((x, y, z + 0.03 + i * 0.05), (0.5, 0.25, 0.05), clay("money", (0.55, 0.78, 0.5), bump=0.05), g, 0.01)
    box((x, y, z + 0.12), (0.08, 0.26, 0.21), clay("band", (0.95, 0.9, 0.85), bump=0), g, 0.005)
    return g


def baggie(loc, parent=None):
    """Tiny zip baggie with white powder. Origin at its bottom."""
    g = empty(loc, "baggie", parent)
    x, y, z = loc
    from claylib import glass
    box((x, y, z + 0.11), (0.16, 0.02, 0.22), glass("bagplastic", (0.9, 0.95, 1.0), 0.35), g, 0.01, "bag")
    box((x, y, z + 0.215), (0.165, 0.03, 0.02), clay("zip", (0.85, 0.2, 0.2), bump=0), g, 0.005, "zipline")
    box((x, y, z + 0.075), (0.145, 0.024, 0.13), clay("powder", (0.97, 0.97, 0.97), rough=0.95, bump=0.4), g, 0.01,
        "powder")
    return g


def horn(parent, loc):
    """Opa Heinz's signature bike horn on the rollator grip: rubber bulb + brass trumpet."""
    x, y, z = loc
    g = empty(loc, "horn", parent)
    bulb = sphere((x, y, z), 0.11, (1, 1, 1.2), clay("hornbulb", (0.1, 0.1, 0.1), gloss=True), g, name="hornbulb")
    brass = clay("hornbrass", (0.9, 0.72, 0.3), rough=0.2, bump=0)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    capsule((x, y, z + 0.1), (x, y - 0.05, z + 0.35), 0.03, brass, g, "horntube")
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.12, radius2=0.03, depth=0.2, location=(x, y - 0.12, z + 0.38),
                                    rotation=(R(-70), 0, 0))
    c = bpy.context.object
    c.data.materials.append(brass)
    _parent_keep(c, g)
    return g, bulb


# ------------------------------------------------------------ store exterior ---
def store_box(x0=-14, x1=14, y=12.0, h=9.0):
    """The big blue store box with a yellow band and the sign."""
    blue = clay("storeblue", BLUE, bump=0.04, rough=0.6)
    box(((x0 + x1) / 2, y + 3, h / 2), (x1 - x0, 6, h), blue, bevel=0, name="store")
    box(((x0 + x1) / 2, y - 0.02, h - 1.0), (x1 - x0, 0.1, 1.2), clay("storeyellow", YELLOW, bump=0), bevel=0)
    box((0, y - 0.1, 6.0), (7.2, 0.15, 2.2), clay("signbg", YELLOW, bump=0), bevel=0.05)
    sign_text("HEJ MÖBEL", (0, y - 0.2, 5.65), 1.3, BLUE, extrude=0.06)
    # entrance
    box((-4.0, y - 0.05, 1.6), (3.0, 0.1, 3.2), clay("entrglass", (0.25, 0.35, 0.5), gloss=True), bevel=0.02)
    box((-4.0, y - 0.1, 3.3), (3.4, 0.2, 0.25), clay("storeyellow", YELLOW, bump=0), bevel=0.02)


def parking_lot():
    world_color((0.6, 0.75, 0.95), 0.9)
    plane((0, 0, 0), (70, 50), asphalt_mat(), name="lot")
    line = clay("parkline", (0.97, 0.97, 0.95), bump=0)
    for i in range(-6, 7):
        box((i * 3.0 + 1.5, -1.0, 0.006), (0.12, 5.0, 0.01), line, bevel=0)
    store_box()
    # trolleys, lamp posts, a few cars
    for x in (-10, 8):
        cyl((x, 4.0, 3.5), 0.12, 7.0, clay("post", (0.6, 0.6, 0.62)))
        box((x, 4.0, 7.0), (1.5, 0.4, 0.15), clay("post", (0.6, 0.6, 0.62)), bevel=0.03)
    for x, c in ((-6.0, (0.8, 0.1, 0.1)), (9.0, (0.2, 0.2, 0.22)), (-12.0, (0.9, 0.9, 0.92))):
        car2((x, 0.0, 0), c, rot_z=0, sign=False, name="pcar", plate="HM-%d" % abs(int(x)))
    sky_sun = bpy.data.lights.new("sun", 'SUN')
    sky_sun.energy = 3.2
    sky_sun.color = (1.0, 0.95, 0.85)
    so = bpy.data.objects.new("sun", sky_sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (R(50), R(10), R(30))
    area_light((0, -8, 4), (0, 2, 1.5), 400, (1.0, 0.97, 0.92), 6)


# ------------------------------------------------------------ showroom ---
def showroom(lamps=True):
    """Store hall. Main walkway along x at y≈0 (yellow arrows), room sets behind (y>1.5).
    Returns handles: dict with 'bed' (group, duvet), 'sofa'."""
    world_color((0.85, 0.85, 0.88), 0.6)
    plane((0, 3, 0), (40, 24), tiles("hallfloor4", (0.72, 0.72, 0.74), scale=0.6, rough=0.3), name="floor")
    # walkway with arrows
    box((0, 0, 0.004), (40, 1.8, 0.005), clay("walkway", (0.8, 0.8, 0.82), bump=0), bevel=0)
    for i in range(-8, 9):
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.3, depth=0.01, location=(i * 2.2, 0, 0.01),
                                        rotation=(0, 0, R(-90)))
        bpy.context.object.data.materials.append(clay("arrow", YELLOW, bump=0))
    wallm = clay("hallwall4", (0.95, 0.95, 0.93), bump=0.02)
    box((0, 7.5, 3.5), (40, 0.2, 7), wallm, bevel=0, name="backwall")
    box((0, 7.4, 6.2), (40, 0.1, 0.8), clay("storeblue", BLUE, bump=0.04), bevel=0)
    box((0, 3, 7.05), (40, 24, 0.1), clay("ceil4", (0.55, 0.57, 0.6), bump=0.02), bevel=0, name="ceiling")
    for x in range(-15, 16, 5):  # ceiling ducts
        cyl((x, 3, 6.6), 0.25, 24, clay("duct", (0.7, 0.72, 0.75), rough=0.3), rot=(R(90), 0, 0))
    h = {}
    # room set 1 (left): living room – sofa, shelves, lamp, rug, partition walls
    for xc, col in ((-6.0, (0.9, 0.82, 0.7)), (0.0, (0.75, 0.85, 0.8)), (6.0, (0.85, 0.8, 0.9))):
        box((xc, 6.0, 1.6), (5.6, 0.12, 3.2), clay("setwall%d" % int(xc), col, bump=0.03), bevel=0.01)
        for sx in (-2.8, 2.8):
            box((xc + sx, 4.2, 1.6), (0.12, 3.6, 3.2), clay("setwall%d" % int(xc), col, bump=0.03), bevel=0.01)
        sphere((xc, 3.8, 0.008), 1, (2.2, 1.4, 0.01), clay("setrug%d" % int(xc), tuple(c * 0.7 for c in col),
               bump=0.3, rough=0.95))
    h["sofa"] = sofa((-6.0, 4.6, 0), (0.45, 0.55, 0.7))
    kallax((-7.9, 5.6, 0), 2, 4, seed=3)
    kallax((-4.1, 5.6, 0), 2, 4, rgb=(0.2, 0.18, 0.16), seed=4)
    floor_lamp((-3.6, 4.3, 0))
    box((-6.0, 3.3, 0.22), (1.1, 0.6, 0.06), clay("coffeetable", WOOD, bump=0.05), bevel=0.02)
    price_tag((-6.0, 2.6, 0.8), "199,-")
    # set 2 (middle): bedroom
    h["bed"] = bed((0.0, 4.4, 0), (0.55, 0.75, 0.95))
    for sx in (-1.3, 1.3):
        box((sx, 5.2, 0.3), (0.5, 0.45, 0.6), clay("nightstand", WOOD, bump=0.05), bevel=0.03)
        sphere((sx, 5.2, 0.85), 0.16, (1, 1, 1.2), emit("nightlamp", (1.0, 0.88, 0.65), 3))
    price_tag((1.8, 2.7, 0.8), "349,-")
    # set 3 (right): work corner with shelves
    for i, x in enumerate((4.6, 6.0, 7.4)):
        kallax((x, 5.6, 0), 2, 5 if i != 1 else 3, rgb=(0.97, 0.96, 0.93) if i != 1 else WOOD, seed=10 + i)
    box((6.0, 4.0, 0.75), (2.0, 0.8, 0.06), clay("desk4", WOOD, bump=0.05), bevel=0.02)
    for sx in (-0.9, 0.9):
        cyl((6.0 + sx, 4.0, 0.37), 0.03, 0.74, clay("deskleg", (0.2, 0.2, 0.2)))
    price_tag((6.0, 2.6, 0.8), "49,99")
    plant((-9.2, 2.5, 0), 1.0, pot=(0.95, 0.95, 0.95))
    plant((9.2, 2.5, 0), 1.2, pot=(0.95, 0.95, 0.95))
    # front side (y<-1): shelves of tealight bags, flat-pack stacks
    for x in (-8, 8):
        for k in range(3):
            flatpack((x + k * 0.25, -2.2 - k * 0.05, 0), (1.0, 0.18, 1.6), rot_z=R(5 * k))
    if lamps:
        for x in range(-12, 13, 4):
            for y in (0.0, 4.5):
                cyl((x, y, 6.3), 0.01, 1.2, clay("cord", (0.15, 0.12, 0.1), bump=0))
                sphere((x, y, 5.65), 0.35, (1, 1, 0.45), clay("lampshade4", (0.97, 0.97, 0.95), bump=0))
                point_light((x, y, 5.4), 160, (1.0, 0.95, 0.85), 0.4)
    area_light((0, -8, 5), (0, 3, 1.5), 900, (1.0, 0.97, 0.93), 10)
    area_light((-8, -2, 5), (0, 3, 1), 300, (0.95, 0.97, 1.0), 5)
    area_light((8, -2, 5), (0, 3, 1), 300, (1.0, 0.95, 0.9), 5)
    return h


def checkout():
    """Checkout lane: conveyor desk at x≈0, y=1; cashier side +y. Returns the desk top z."""
    world_color((0.85, 0.85, 0.88), 0.6)
    plane((0, 3, 0), (40, 24), tiles("hallfloor4", (0.72, 0.72, 0.74), scale=0.6, rough=0.3), name="floor")
    wallm = clay("hallwall4", (0.95, 0.95, 0.93), bump=0.02)
    box((0, 6.0, 3.5), (40, 0.2, 7), wallm, bevel=0)
    box((0, 5.9, 4.2), (14, 0.1, 1.2), clay("storeyellow", YELLOW, bump=0), bevel=0)
    sign_text("KASSE", (0, 5.82, 3.95), 0.8, BLUE, extrude=0.04)
    box((0, 3, 7.05), (40, 24, 0.1), clay("ceil4", (0.55, 0.57, 0.6), bump=0.02), bevel=0)
    for xc in (-3.2, 3.2):
        box((xc, 1.0, 0.45), (2.6, 0.9, 0.9), clay("counter", (0.25, 0.3, 0.4), bump=0.03), bevel=0.04)
        box((xc, 1.0, 0.92), (2.6, 0.7, 0.04), clay("belt", (0.08, 0.08, 0.09), rough=0.6, bump=0.1), bevel=0.01)
        box((xc + 1.0, 1.3, 1.25), (0.5, 0.1, 0.35), clay("screen", (0.12, 0.12, 0.14)), bevel=0.02)
    for x in range(-12, 13, 4):
        point_light((x, 1.5, 5.6), 200, (1.0, 0.96, 0.88), 0.4)
    area_light((0, -8, 5), (0, 2, 1.5), 900, (1.0, 0.97, 0.93), 10)
    area_light((-6, -3, 4), (0, 2, 1), 300, (0.95, 0.97, 1.0), 5)
    return 0.94
