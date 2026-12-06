"""EP05 sets: court house exterior ('AMTSGERICHT'), court toilet stall, court room (stretchable along y),
holding cell with bars that can be taken apart. Same clay look and scale as sets_ep04 (characters ~2.5 units
tall, facing -y). Generic, no real emblems."""
import math
import random

import bpy

from claylib import clay, emit, sphere, box, cyl, torus, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, tiles, planks, panelled, plane, area_light, point_light, plant, tree

R = math.radians
WOOD = (0.55, 0.36, 0.2)
WOOD_L = (0.72, 0.52, 0.32)
STONE = (0.86, 0.83, 0.76)


# ------------------------------------------------------------ props ---
def house_key(loc, s=1.0, parent=None, powder=True):
    """Brass house key lying along x (bow at -x, tip at +x), a little heap of white powder on the blade tip.
    Origin at the bow centre. Returns (group, powder object or None)."""
    g = empty(loc, "housekey", parent)
    x, y, z = loc
    m = clay("keybrass", (0.88, 0.7, 0.32), rough=0.2, bump=0)
    m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    torus((x, y, z), 0.09 * s, 0.03 * s, m, g, rot=(R(90), 0, 0), name="keybow")
    box((x + 0.22 * s, y, z), (0.28 * s, 0.025 * s, 0.07 * s), m, g, 0.008, "keyblade")
    for i in range(4):
        box((x + (0.13 + i * 0.06) * s, y, z - 0.045 * s), (0.03 * s, 0.025 * s, 0.03 + 0.02 * (i % 2)), m, g, 0.004,
            "keytooth")
    pw = None
    if powder:
        pw = sphere((x + 0.3 * s, y, z + 0.05 * s), 0.055 * s, (1.3, 1.0, 0.55),
                    clay("kpowder", (0.97, 0.97, 0.97), rough=0.95, bump=0.5), g, name="kpowder")
    return g, pw


def gavel(loc, s=1.0, parent=None):
    """Judge's gavel, head along x, handle along -y. Origin at the handle end (held)."""
    g = empty(loc, "gavel", parent)
    x, y, z = loc
    m = clay("gavelwood", WOOD, bump=0.05, rough=0.4)
    capsule((x, y, z), (x, y + 0.42 * s, z), 0.025 * s, m, g, "gavelhandle")
    cyl((x, y + 0.45 * s, z), 0.075 * s, 0.3 * s, m, g, rot=(0, R(90), 0), name="gavelhead", bevel=0.01)
    for sx in (-0.15, 0.15):
        cyl((x + sx * s, y + 0.45 * s, z), 0.08 * s, 0.03 * s, clay("gavelband", (0.85, 0.7, 0.3), gloss=True), g,
            rot=(0, R(90), 0))
    return g


def briefcase(loc, parent=None, rot_z=0.0, name="briefcase"):
    x, y, z = loc
    g = empty(loc, name, parent)
    box((x, y, z + 0.22), (0.6, 0.18, 0.42), clay("leather", (0.35, 0.18, 0.08), bump=0.15, rough=0.6), g, 0.04)
    torus((x, y, z + 0.47), 0.09, 0.02, clay("leather", (0.35, 0.18, 0.08)), g, rot=(R(90), 0, 0), half=True)
    for sx in (-0.18, 0.18):
        box((x + sx, y - 0.095, z + 0.36), (0.06, 0.01, 0.05), clay("latch", (0.85, 0.7, 0.3), gloss=True), g, 0.005)
    g.rotation_euler[2] = rot_z
    return g


def chair(loc, rot_z=0.0, rgb=WOOD, name="chair", parent=None):
    x, y, z = loc
    g = empty(loc, name, parent)
    m = clay(name + "m", rgb, bump=0.04)
    box((x, y, z + 0.55), (0.6, 0.55, 0.08), m, g, 0.02)
    box((x, y + 0.26, z + 1.0), (0.6, 0.06, 0.8), m, g, 0.02)
    for sx in (-0.26, 0.26):
        for sy in (-0.23, 0.23):
            cyl((x + sx, y + sy, z + 0.27), 0.03, 0.54, m, g)
    g.rotation_euler[2] = rot_z
    return g


def name_plate(loc, text, parent=None, size=0.11):
    x, y, z = loc
    g = empty(loc, "plate", parent)
    bpy.ops.mesh.primitive_cylinder_add(vertices=3, radius=0.12, depth=0.9, location=(x, y, z + 0.06),
                                        rotation=(0, R(90), R(0)))
    o = bpy.context.object
    o.rotation_euler = (R(-30), R(90), 0)
    o.data.materials.append(clay("platewhite", (0.95, 0.95, 0.92), bump=0))
    _parent_keep(o, g)
    sign_text(text, (x, y - 0.1, z + 0.05), size, (0.05, 0.05, 0.05), parent=g, rot=(R(60), 0, 0))
    return g


def police_cap(head_obj, hw, name="pcap"):
    """Police peaked cap on a character head (hw = head world point from head_world)."""
    from mathutils import Vector
    navy = clay("capnavy", (0.1, 0.13, 0.28), bump=0.03)
    o1 = cyl(tuple(hw + Vector((0, 0.02, 0.62))), 0.5, 0.28, navy, None, name=name, bevel=0.03)
    o1.scale = (1.0, 1.0, 1.0)
    o2 = cyl(tuple(hw + Vector((0, 0.02, 0.48))), 0.47, 0.1, clay("capband", (0.95, 0.95, 0.95), bump=0), None,
             name=name + "band")
    o3 = sphere(tuple(hw + Vector((0, -0.42, 0.43))), 0.32, (1.0, 0.75, 0.12), clay("capbrim", (0.05, 0.05, 0.06),
                gloss=True), None, name=name + "brim")
    star = sphere(tuple(hw + Vector((0, -0.5, 0.62))), 0.07, (1, 0.4, 1), clay("capstar", (0.9, 0.75, 0.3), gloss=True),
                  None, name=name + "star")
    for o in (o1, o2, o3, star):
        _parent_keep(o, head_obj)


# ------------------------------------------------------------ exterior ---
def court_exterior():
    """Court house front at y=6: stone facade, 4 columns, steps, 'AMTSGERICHT' over the door. Square in front."""
    world_color((0.6, 0.75, 0.95), 0.9)
    plane((0, -2, 0), (60, 30), tiles("square5", (0.75, 0.73, 0.7), scale=1.0, rough=0.5), name="square")
    st = clay("stone5", STONE, bump=0.08, rough=0.7)
    box((0, 9.0, 4.5), (18, 6, 9), st, bevel=0, name="courthouse")
    for i in range(3):
        box((0, 5.6 - i * 0.45, 0.15 + i * 0.3), (10 - i * 0.0, 0.9 + i * 0.0, 0.3 + i * 0.6), st, bevel=0.02,
            name="step")
    for x in (-3.6, -1.2, 1.2, 3.6):
        cyl((x, 5.2, 3.4), 0.42, 5.4, clay("column5", (0.93, 0.91, 0.86), bump=0.04), verts=24)
        box((x, 5.2, 6.2), (1.1, 1.1, 0.3), st, bevel=0.02)
        box((x, 5.2, 0.85), (1.0, 1.0, 0.3), st, bevel=0.02)
    box((0, 5.2, 6.65), (10.0, 1.4, 0.6), st, bevel=0.03)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=6.0, depth=1.2, location=(0, 5.4, 8.1), rotation=(R(90), 0, 0))
    tri = bpy.context.object
    tri.scale = (1.0, 0.33, 1.0)
    tri.data.materials.append(st)
    box((0, 4.42, 6.65), (6.0, 0.1, 0.5), clay("signdark", (0.15, 0.18, 0.22), bump=0), bevel=0.01)
    sign_text("AMTSGERICHT", (0, 4.34, 6.48), 0.42, (0.95, 0.85, 0.5), extrude=0.03)
    box((0, 5.95, 1.9), (2.2, 0.1, 3.0), clay("door5", WOOD, bump=0.06), bevel=0.03)
    for x in (-6.8, 6.8):
        for zz in (2.0, 5.2):
            box((x, 5.95, zz), (1.4, 0.1, 1.8), clay("win5", (0.3, 0.4, 0.55), gloss=True), bevel=0.02)
    tree((-8.5, 2.5, 0), 1.3, seed=3)
    tree((8.5, 2.0, 0), 1.2, seed=4)
    sun = bpy.data.lights.new("sun", 'SUN')
    sun.energy = 3.2
    sun.color = (1.0, 0.95, 0.85)
    so = bpy.data.objects.new("sun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (R(50), R(10), R(30))
    area_light((0, -9, 4), (0, 2, 1.5), 400, (1.0, 0.97, 0.92), 6)


# ------------------------------------------------------------ toilet ---
def toilet_stall():
    """Narrow stall: back wall y=1.2 (tiles), side partitions at x=±1.0, toilet at the back. Camera from -y."""
    world_color((0.8, 0.85, 0.85), 0.5)
    plane((0, 0, 0), (12, 12), tiles("wcfloor", (0.55, 0.6, 0.62), scale=0.5, rough=0.3), name="wcfloor")
    wall = tiles("wcwall", (0.82, 0.9, 0.88), scale=0.35, rough=0.25)
    box((0, 1.25, 2.0), (6, 0.1, 4), None, bevel=0, name="wcback").data.materials.append(wall)
    part = clay("partition", (0.45, 0.6, 0.75), bump=0.02, rough=0.4)
    for sx in (-1.05, 1.05):
        box((sx, -0.3, 1.25), (0.06, 3.0, 2.3), part, bevel=0.02, name="partition")
    porcelain = clay("wcporc", (0.97, 0.97, 0.97), rough=0.15, bump=0)
    cyl((0, 0.75, 0.22), 0.22, 0.44, porcelain, verts=32, bevel=0.03)
    sphere((0, 0.6, 0.48), 0.33, (1.0, 1.2, 0.22), porcelain)
    torus((0, 0.6, 0.53), 0.26, 0.05, clay("wcseat", (0.95, 0.95, 0.95), bump=0), rot=(0, 0, 0))
    box((0, 1.05, 0.85), (0.65, 0.25, 0.6), porcelain, bevel=0.06)
    box((0.15, 1.05, 1.18), (0.18, 0.12, 0.05), clay("flush", (0.75, 0.76, 0.8), gloss=True), bevel=0.02)
    cyl((0.85, 0.6, 0.95), 0.12, 0.22, clay("tp", (0.98, 0.98, 0.97), bump=0.1), rot=(R(90), 0, R(90)))
    sign_text("DU STINKST", (-0.4, 1.19, 2.1), 0.1, (0.1, 0.1, 0.1))   # graffiti
    point_light((0, -0.2, 3.2), 120, (0.95, 1.0, 0.95), 0.3)
    area_light((0.5, -4, 2.5), (0, 0.5, 1.5), 260, (0.95, 1.0, 0.98), 3)


# ------------------------------------------------------------ court room ---
def courtroom(stretch_root=True):
    """Court room. Judge bench at the back (y=BENCH_Y, platform z=0.45), defence table left (x=-1.6, y=0.9),
    prosecution table right, spectator benches in front (y<-1.5). Everything hangs under the empty 'room'
    at the origin so f04 can stretch the room along y. Returns dict of handles."""
    world_color((0.9, 0.85, 0.78), 0.5)
    h = {}
    room = empty((0, 0, 0), "room")
    h["room"] = room
    fl = plane((0, 2, 0), (20, 30), planks("courtfloor", (0.58, 0.4, 0.25), scale=0.6), name="floor")
    fl.parent = room
    wall = clay("courtwall", (0.92, 0.88, 0.8), bump=0.03)
    pan = clay("courtpanel", WOOD, bump=0.06, rough=0.45)
    box((0, 7.0, 3.5), (20, 0.2, 7), wall, room, 0, "backwall")
    box((0, 6.88, 1.0), (20, 0.1, 2.0), pan, room, 0.01, "backpanel")
    for sx in (-6.5, 6.5):
        box((sx, 1.5, 3.5), (0.2, 14, 7), wall, room, 0, "sidewall")
        box((sx * 0.985, 1.5, 1.0), (0.1, 14, 2.0), pan, room, 0.01, "sidepanel")
        for wy in (-1.0, 2.5):
            box((sx * 0.98, wy, 3.6), (0.1, 1.6, 2.4), emit("courtwin", (0.95, 0.97, 1.0), 2.5), room, 0.02,
                "courtwindow")
    box((0, 1.5, 7.05), (20, 14, 0.1), clay("courtceil", (0.95, 0.93, 0.9), bump=0), room, 0, "ceiling")
    # judge bench
    BY = 5.0
    box((0, BY + 0.4, 0.22), (6.5, 2.2, 0.45), pan, room, 0.02, "platform")
    box((0, BY - 0.35, 1.05), (5.0, 0.6, 1.25), pan, room, 0.04, "bench")
    box((0, BY - 0.38, 1.72), (5.3, 0.8, 0.1), clay("benchtop", WOOD_L, bump=0.05), room, 0.02, "benchtop")
    for sx in (-1.6, 0.0, 1.6):
        box((sx, BY - 0.67, 1.05), (1.4, 0.02, 0.9), clay("benchinlay", (0.48, 0.3, 0.16), bump=0.08), room, 0.03)
    # clock + sign on the back wall
    box((0, 6.85, 4.4), (2.6, 0.1, 0.6), clay("saalsign", (0.15, 0.18, 0.22), bump=0), room, 0.02, "saalsign")
    sign_text("SAAL 3", (0, 6.78, 4.25), 0.42, (0.95, 0.85, 0.5), parent=room, extrude=0.03)
    cyl((0, 6.85, 5.6), 0.45, 0.08, clay("clockface", (0.97, 0.97, 0.95), bump=0), room, rot=(R(90), 0, 0))
    torus((0, 6.8, 5.6), 0.45, 0.05, clay("clockrim", (0.1, 0.1, 0.1)), room, rot=(R(90), 0, 0))
    capsule((0, 6.78, 5.6), (0, 6.78, 5.9), 0.025, clay("clockhand", (0.05, 0.05, 0.05)), room, "clockmin")
    capsule((0, 6.78, 5.6), (0.18, 6.78, 5.6), 0.03, clay("clockhand", (0.05, 0.05, 0.05)), room, "clockhr")
    # defence (left) and prosecution (right) tables
    tabm = clay("tablewood5", WOOD_L, bump=0.05)
    for tx, name in ((-1.7, "defence"), (1.9, "prosecution")):
        box((tx, 0.9, 0.95), (2.4, 1.0, 0.08), tabm, room, 0.02, name + "top")
        box((tx, 0.43, 0.5), (2.3, 0.05, 0.85), pan, room, 0.01, name + "front")
        for sx in (-1.1, 1.1):
            box((tx + sx, 0.9, 0.47), (0.08, 0.9, 0.9), pan, room, 0.01)
    h["defence"] = (-1.7, 0.9, 0.99)
    name_plate((-1.2, 0.6, 0.99), "RA HEINZ", room, 0.09)
    name_plate((1.9, 0.6, 0.99), "STAATSANWALT", room, 0.07)
    for k in range(3):   # files on the prosecution table
        box((2.2 + k * 0.05, 0.9, 1.03 + k * 0.05), (0.55, 0.4, 0.05), clay("file%d" % k, ((0.8, 0.3, 0.25),
            (0.3, 0.45, 0.75), (0.9, 0.8, 0.4))[k], bump=0), room, 0.01)
    # spectator benches
    for by in (-2.0, -3.2):
        for sx in (-3.2, 3.2):
            box((sx, by, 0.5), (4.5, 0.5, 0.1), pan, room, 0.02)
            box((sx, by + 0.25, 0.95), (4.5, 0.08, 0.8), pan, room, 0.02)
    # lights
    for x in (-3.5, 0, 3.5):
        for y in (0.0, 4.0):
            sphere((x, y, 6.3), 0.4, (1, 1, 0.4), emit("courtlamp", (1.0, 0.95, 0.85), 4), room)
            _parent_keep(point_light((x, y, 5.9), 140, (1.0, 0.94, 0.82), 0.4), room)
    area_light((0, -7, 4.5), (0, 3, 1.5), 700, (1.0, 0.96, 0.9), 8)
    area_light((-5, 1, 4), (0, 3, 1.2), 250, (0.95, 0.97, 1.0), 4)
    h["bench_y"] = BY
    return h


# ------------------------------------------------------------ cell ---
def cell():
    """Holding cell: concrete back wall y=2.2, cot on the right, bars at y=-0.6 (each bar its own object,
    returned in h['bars'], plus the two cross rails h['rails'])."""
    world_color((0.55, 0.58, 0.65), 0.4)
    plane((0, 0, 0), (20, 20), tiles("cellfloor", (0.5, 0.5, 0.52), scale=0.9, rough=0.6), name="cellfloor")
    con = clay("concrete", (0.68, 0.68, 0.66), bump=0.25, rough=0.9)
    box((0, 2.3, 3), (12, 0.2, 6), con, bevel=0)
    for sx in (-2.6, 2.6):
        box((sx, 0.8, 3), (0.2, 3.2, 6), con, bevel=0)
    box((1.6, 1.6, 0.45), (1.8, 0.9, 0.12), clay("cot", (0.35, 0.38, 0.3), bump=0.1), bevel=0.03)
    box((1.6, 1.6, 0.53), (1.7, 0.8, 0.08), clay("blanket", (0.45, 0.5, 0.35), bump=0.4, rough=0.95), bevel=0.04)
    for sx in (0.85, 2.35):
        cyl((1.6 + sx - 1.6, 1.6, 0.2), 0.04, 0.4, clay("cotleg", (0.3, 0.3, 0.3)))
    box((-1.5, 2.18, 3.6), (0.8, 0.05, 0.6), clay("cellwin", (0.75, 0.85, 1.0), gloss=True), bevel=0.01)
    for k in range(4):
        cyl((-1.8 + k * 0.2, 2.15, 3.6), 0.025, 0.6, clay("barm", (0.3, 0.3, 0.33), gloss=True))
    sign_text("|||| ||||", (-1.2, 2.18, 1.6), 0.2, (0.15, 0.15, 0.15))   # tally marks scratched in the wall
    barm = clay("cellbar", (0.32, 0.33, 0.36), rough=0.25, bump=0)
    barm.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8
    h = {"bars": [], "rails": []}
    for i in range(11):
        x = -2.5 + i * 0.5
        h["bars"].append(cyl((x, -0.6, 2.8), 0.05, 5.6, barm, name="bar%d" % i))
    for z in (0.35, 2.0, 5.2):
        h["rails"].append(box((0, -0.6, z), (5.2, 0.12, 0.12), barm, None, 0.02, "rail"))
    box((0, -0.66, 3.4), (1.2, 0.04, 0.4), clay("cellsign", (0.95, 0.95, 0.92), bump=0), bevel=0.01)
    sign_text("ZELLE 2", (0, -0.69, 3.32), 0.2, (0.6, 0.05, 0.05))
    point_light((0, 1.0, 5.4), 180, (1.0, 0.92, 0.75), 0.3)
    area_light((0.5, -6, 3.5), (0, 1, 1.5), 400, (0.85, 0.9, 1.0), 6)
    return h
