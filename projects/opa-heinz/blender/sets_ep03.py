"""EP03 sets: Oma's dining room on her 80th birthday (Kaffeetafel), balloons, cake, door for Opa.
Same clay look and scale as sets2/sets_ep02 (characters ~2.5 units tall, they face -y).

Layout: the family sits in a row behind the long table, facing the camera (-y):
seats at y=SEAT_Y, x in SEATS; table top z=TABLE_Z between y=-0.6 and y=0.5; back wall y=2.4
with a door (opening) at x=DOOR_X."""
import math
import random

import bpy
from mathutils import Vector

from claylib import clay, emit, glass, sphere, box, cyl, torus, capsule, empty, world_color, keys, _parent_keep
from sets2 import (sign_text, tiles, planks, panelled, plane, area_light, point_light, plant, wall_clock, picture,
                   window, shelf_with_folders)

R = math.radians
SEAT_Y = 1.0
SEATS = dict(juergen=-3.0, gisela=-1.5, oma=0.0, du=1.5)
TABLE_Z = 0.88
DOOR_X = 4.3
WALL_Y = 2.4
BALLOON_COLS = [(0.9, 0.12, 0.15), (0.15, 0.45, 0.95), (0.98, 0.78, 0.1), (0.2, 0.75, 0.35), (0.85, 0.3, 0.75),
                (0.98, 0.5, 0.1)]


# ------------------------------------------------------------ props ---
def balloon(loc, rgb, s=1.0, string=1.1, parent=None, name="balloon"):
    """Party balloon. Returns the knot empty (bottom of the balloon); the string hangs down from it."""
    g = empty(loc, name, parent)
    x, y, z = loc
    m = clay("bal%s" % (rgb,), rgb, gloss=True)
    sphere((x, y, z + 0.36 * s), 0.3 * s, (1, 1, 1.18), m, g, name=name + "_body")
    sphere((x, y, z + 0.02 * s), 0.05 * s, (1, 1, 0.8), m, g, name=name + "_knot")
    if string:
        capsule((x, y, z), (x + 0.03, y, z - string), 0.006, clay("string2", (0.95, 0.95, 0.95), bump=0), g,
                name + "_string")
    return g


def flat_balloon(loc, rgb, rot=0.0, s=1.0):
    """An emptied balloon lying on the floor: a wrinkled flat blob with its neck."""
    m = clay("flatbal%s" % (rgb,), rgb, rough=0.3, bump=0.35)
    g = empty(loc, "flatbal")
    x, y, z = loc
    sphere((x, y, z + 0.03), 0.22 * s, (1.0, 0.7, 0.16), m, g, name="flatbody")
    capsule((x + 0.2 * s, y, z + 0.03), (x + 0.33 * s, y + 0.03, z + 0.03), 0.03 * s, m, g, "flatneck")
    g.rotation_euler[2] = rot
    return g


def dining_chair(loc, rgb=(0.45, 0.27, 0.15)):
    """Chair for a seated Char at root loc (seat under the thighs, back behind the torso)."""
    x, y, z = loc
    wood = clay("chairwood", rgb, bump=0.05)
    cush = clay("chaircush", (0.7, 0.25, 0.25), bump=0.15, rough=0.9)
    box((x, y - 0.22, 0.36), (0.75, 0.62, 0.07), wood, bevel=0.02, name="chairseat")
    box((x, y - 0.22, 0.41), (0.68, 0.55, 0.05), cush, bevel=0.03, name="chaircushion")
    for dx in (-0.32, 0.32):
        for dy in (-0.48, 0.05):
            cyl((x + dx, y + dy, 0.18), 0.035, 0.36, wood)
    for dx in (-0.32, 0.32):
        box((x + dx, y + 0.5, 0.85), (0.06, 0.06, 1.0), wood, bevel=0.01)
    box((x, y + 0.5, 1.25), (0.7, 0.06, 0.18), wood, bevel=0.02)
    box((x, y + 0.5, 0.95), (0.7, 0.05, 0.1), wood, bevel=0.02)


def cup_saucer(loc, rgb=(0.97, 0.97, 0.95)):
    x, y, z = loc
    porc = clay("porcelain", rgb, rough=0.2, bump=0)
    cyl((x, y, z + 0.01), 0.13, 0.02, porc, verts=32, bevel=0.005)
    cyl((x, y, z + 0.07), 0.07, 0.11, porc, verts=32, bevel=0.01)
    cyl((x, y, z + 0.115), 0.06, 0.01, clay("coffee", (0.25, 0.13, 0.06), rough=0.1, bump=0), verts=24)
    torus((x + 0.08, y, z + 0.075), 0.03, 0.01, porc, rot=(R(90), 0, 0), name="cuphandle")
    for i in range(10):  # little rose rim decor
        a = i / 10 * 2 * math.pi
        sphere((x + math.cos(a) * 0.071, y + math.sin(a) * 0.071, z + 0.11), 0.008, (1, 1, 1),
               clay("rosedecor", (0.85, 0.3, 0.4), bump=0), seg=8, name="decor")


def plate_slice(loc, rgb=(0.55, 0.3, 0.15)):
    x, y, z = loc
    cyl((x, y, z + 0.01), 0.2, 0.02, clay("porcelain", (0.97, 0.97, 0.95), rough=0.2, bump=0), verts=40, bevel=0.005)
    box((x, y, z + 0.08), (0.18, 0.14, 0.12), clay("slice", rgb, bump=0.1), bevel=0.02, name="slice",
        rot=(0, 0, R(20)))
    box((x, y, z + 0.15), (0.19, 0.15, 0.03), clay("cream", (0.98, 0.95, 0.88), bump=0.05), bevel=0.012,
        rot=(0, 0, R(20)))
    capsule((x + 0.14, y - 0.06, z + 0.03), (x + 0.22, y - 0.14, z + 0.03), 0.012,
            clay("fork", (0.8, 0.8, 0.82), rough=0.2, bump=0), name="fork")


def birthday_cake(loc, parent=None):
    """Big cream cake with '80', candles with flames. Returns the group empty (origin at the plate bottom)."""
    g = empty(loc, "cake", parent)
    x, y, z = loc
    cyl((x, y, z + 0.02), 0.5, 0.04, clay("plate", (0.97, 0.97, 0.97), bump=0), g, verts=48, bevel=0.01)
    cyl((x, y, z + 0.2), 0.4, 0.32, clay("cakecream", (0.98, 0.9, 0.92), bump=0.08), g, verts=48, bevel=0.04)
    cyl((x, y, z + 0.37), 0.41, 0.03, clay("cakeberry", (0.85, 0.15, 0.3), bump=0.1), g, verts=48, bevel=0.015)
    for i in range(12):
        a = i / 12 * 2 * math.pi
        sphere((x + math.cos(a) * 0.33, y + math.sin(a) * 0.33, z + 0.41), 0.05, (1, 1, 1),
               clay("cream", (0.98, 0.95, 0.88), bump=0.05), g, name="dollop")
        sphere((x + math.cos(a) * 0.33, y + math.sin(a) * 0.33, z + 0.47), 0.03, (1, 1, 1),
               clay("berry", (0.8, 0.05, 0.15), gloss=True), g, name="berry")
    sign_text("80", (x, y - 0.18, z + 0.6), 0.32, (0.95, 0.75, 0.15), rot=(R(90), 0, 0), parent=g, extrude=0.04)
    flames = []
    for i in range(5):
        a = (i / 5) * 2 * math.pi + 0.3
        cx, cy = x + math.cos(a) * 0.18, y + 0.05 + math.sin(a) * 0.12
        cyl((cx, cy, z + 0.48), 0.018, 0.16, clay("candle%d" % (i % 3), [(0.4, 0.7, 0.95), (0.95, 0.5, 0.7),
                                                                       (0.98, 0.85, 0.3)][i % 3], bump=0), g)
        fl = sphere((cx, cy, z + 0.6), 0.025, (1, 1, 1.8), emit("flame", (1.0, 0.65, 0.2), 12), g, name="flame")
        flames.append(fl)
    return g, flames


def coffee_pot(loc):
    x, y, z = loc
    porc = clay("porcelain", (0.97, 0.97, 0.95), rough=0.2, bump=0)
    sphere((x, y, z + 0.2), 0.16, (1, 1, 1.35), porc, name="pot")
    cyl((x, y, z + 0.42), 0.07, 0.04, porc)
    sphere((x, y, z + 0.46), 0.03, (1, 1, 1), porc)
    capsule((x - 0.14, y, z + 0.2), (x - 0.28, y, z + 0.36), 0.025, porc, name="spout")
    torus((x + 0.16, y, z + 0.22), 0.08, 0.02, porc, rot=(R(90), 0, 0), name="pothandle")
    for i in range(8):
        a = i / 8 * 2 * math.pi
        sphere((x + math.cos(a) * 0.15, y + math.sin(a) * 0.15, z + 0.2), 0.012, (1, 1, 1),
               clay("rosedecor", (0.85, 0.3, 0.4), bump=0), seg=8)


def bunting(x0, x1, z, y, text=None):
    """Paper flag garland along the back wall."""
    cols = [(0.95, 0.3, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.2), (0.4, 0.8, 0.4), (0.85, 0.45, 0.85)]
    n = int((x1 - x0) / 0.45)
    for i in range(n):
        x = x0 + i * (x1 - x0) / max(1, n - 1)
        sag = -0.25 * math.sin(math.pi * i / max(1, n - 1))
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.17, depth=0.01, location=(x, y, z + sag - 0.12),
                                        rotation=(R(90), 0, R(180)))
        o = bpy.context.object
        o.rotation_euler = (R(90), R(180), 0)
        o.data.materials.append(clay("flag%d" % (i % 5), cols[i % 5], bump=0.02))
    capsule((x0, y + 0.01, z), (x1, y + 0.01, z), 0.008, clay("string2", (0.95, 0.95, 0.95), bump=0), name="garland")


# ------------------------------------------------------------ room ---
def dining_room(cake=True, cups=True, slices=True):
    """Oma's dining room, afternoon. Returns handles."""
    world_color((0.85, 0.82, 0.78), 0.55)
    plane((0, -1, 0), (18, 14), planks("parkett", (0.6, 0.38, 0.22)), name="floor")
    rug = sphere((0, 0.0, 0.006), 1, (5.2, 2.2, 0.01), clay("rug3", (0.6, 0.18, 0.2), bump=0.3, rough=0.95), name="rug")
    sphere((0, 0.0, 0.009), 1, (4.7, 1.8, 0.01), clay("rugin", (0.85, 0.7, 0.45), bump=0.3, rough=0.95), name="rugin")
    wall_m = panelled("wallpaper3", (0.93, 0.83, 0.62), stripes=14.0)
    # back wall with a door opening at DOOR_X (width 1.5, height 2.75)
    lw = DOOR_X - 0.75 + 7.0
    box((-7.0 + lw / 2, WALL_Y, 3), (lw, 0.2, 6), wall_m, bevel=0, name="backwall")
    rw = 7.0 - (DOOR_X + 0.75)
    box((DOOR_X + 0.75 + rw / 2, WALL_Y, 3), (rw, 0.2, 6), wall_m, bevel=0, name="backwall2")
    box((DOOR_X, WALL_Y, 4.4), (1.5, 0.2, 3.3), wall_m, bevel=0, name="lintel")
    box((-7.0, 0, 3), (0.2, 12, 6), wall_m, bevel=0, name="sidewall")
    box((7.0, 0, 3), (0.2, 12, 6), wall_m, bevel=0, name="sidewall2")
    box((0, -2.0, 6.05), (14.4, 9.0, 0.1), clay("ceiling", (0.95, 0.93, 0.88), bump=0), bevel=0, name="ceiling")
    box((0, WALL_Y - 0.11, 0.08), (14, 0.05, 0.16), clay("skirting", (0.95, 0.95, 0.93), bump=0), bevel=0.01)
    box((0, WALL_Y - 0.11, 1.1), (14, 0.04, 0.06), clay("chairrail", (0.55, 0.35, 0.2), bump=0), bevel=0.01)
    # hallway behind the door
    box((DOOR_X, WALL_Y + 1.6, 3), (3.0, 0.2, 6), clay("hallwall", (0.85, 0.85, 0.8), bump=0.03), bevel=0)
    plane((DOOR_X, WALL_Y + 1.0, 0.005), (3, 2.4), tiles("hallfloor", (0.75, 0.72, 0.68), scale=1.4), name="hallfloor")
    point_light((DOOR_X, WALL_Y + 1.0, 2.6), 350, (1.0, 0.85, 0.6), 0.5)

    # long table with white table cloth (drapes towards the camera)
    tw, tdep = 8.4, 1.1
    ty = SEAT_Y - 0.5 - tdep / 2
    cloth = clay("tablecloth", (0.97, 0.96, 0.93), bump=0.06, rough=0.8)
    box((0, ty, TABLE_Z - 0.03), (tw + 0.1, tdep + 0.1, 0.05), cloth, bevel=0.02, name="tabletop")
    box((0, ty - tdep / 2 - 0.03, TABLE_Z - 0.25), (tw + 0.1, 0.04, 0.45), cloth, bevel=0.015, name="clothfront")
    for sx in (-1, 1):
        box((sx * (tw / 2 + 0.03), ty, TABLE_Z - 0.25), (0.04, tdep + 0.1, 0.45), cloth, bevel=0.015)
    lace = clay("lace", (0.9, 0.86, 0.75), bump=0.2)
    for i in range(42):
        x = -tw / 2 + 0.1 + i * (tw - 0.2) / 41
        sphere((x, ty - tdep / 2 - 0.05, TABLE_Z - 0.48), 0.05, (1, 0.4, 0.7), lace, seg=10, name="lace")
    box((0, ty, TABLE_Z + 0.002), (tw * 0.9, 0.35, 0.01), clay("runner", (0.75, 0.2, 0.25), bump=0.1), bevel=0)
    wood = clay("tablewood", (0.42, 0.25, 0.13), bump=0.05)
    for sx in (-tw / 2 + 0.2, tw / 2 - 0.2):
        for sy in (ty - 0.4, ty + 0.4):
            cyl((sx, sy, 0.3), 0.06, 0.6, wood)

    for nm, x in SEATS.items():
        dining_chair((x, SEAT_Y, 0))
    dining_chair((3.0, SEAT_Y, 0))

    # on the table
    h = {}
    if cake:
        h["cake"], h["flames"] = birthday_cake((0.0, ty - 0.05, TABLE_Z))
    if cups:
        for nm, x in SEATS.items():
            cup_saucer((x + 0.38, ty + 0.25, TABLE_Z))
        cup_saucer((3.38, ty + 0.25, TABLE_Z))
    if slices:
        for nm, x in SEATS.items():
            if nm != "oma":
                plate_slice((x - 0.1, ty + 0.05, TABLE_Z))
    coffee_pot((-0.85, ty + 0.1, TABLE_Z))
    coffee_pot((2.3, ty - 0.1, TABLE_Z))
    # flower vase + sugar bowl + milk jug
    cyl((-2.3, ty + 0.0, TABLE_Z + 0.15), 0.09, 0.3, clay("vase", (0.25, 0.45, 0.75), gloss=True), bevel=0.02)
    rnd = random.Random(8)
    for i in range(7):
        a = i / 7 * 2 * math.pi
        capsule((-2.3, ty, TABLE_Z + 0.3), (-2.3 + math.cos(a) * 0.15, ty + math.sin(a) * 0.12, TABLE_Z + 0.62), 0.012,
                clay("stalk", (0.2, 0.5, 0.2), bump=0))
        sphere((-2.3 + math.cos(a) * 0.15, ty + math.sin(a) * 0.12, TABLE_Z + 0.66), 0.07, (1, 1, 0.8),
               clay("flower%d" % (i % 3), [(0.95, 0.3, 0.35), (0.98, 0.85, 0.2), (0.95, 0.6, 0.8)][i % 3], bump=0.1),
               seg=16, name="flower")
    sphere((3.0, ty + 0.0, TABLE_Z + 0.08), 0.09, (1, 1, 0.8), clay("porcelain", (0.97, 0.97, 0.95), rough=0.2, bump=0))
    # room props: window (left of the back wall), pictures, clock, sideboard with photos, plant, chandelier
    window((-3.5, WALL_Y - 0.12, 2.9), 1.9, 1.5, sky=(0.65, 0.82, 1.0), curtains=(0.85, 0.75, 0.45))
    picture((-0.6, WALL_Y - 0.12, 3.1), 0.8, 0.6, (0.55, 0.75, 0.55))
    picture((0.6, WALL_Y - 0.12, 3.2), 0.5, 0.65, (0.9, 0.7, 0.45), mountain=False)
    picture((1.9, WALL_Y - 0.12, 3.0), 0.7, 0.55, (0.6, 0.65, 0.9))
    wall_clock((-5.5, WALL_Y - 0.12, 3.3), 0.32, t_h=3.0)
    sb = clay("sideboard", (0.4, 0.24, 0.12), bump=0.05)
    box((-5.4, WALL_Y - 0.45, 0.55), (2.2, 0.6, 1.1), sb, bevel=0.03)
    for i in range(3):
        box((-6.1 + i * 0.7, WALL_Y - 0.76, 0.55), (0.6, 0.02, 0.9), clay("sbdoor", (0.46, 0.28, 0.15), bump=0.04), bevel=0.02)
    for i, c in enumerate([(0.9, 0.85, 0.7), (0.8, 0.9, 0.95), (0.95, 0.8, 0.85)]):
        box((-6.0 + i * 0.55, WALL_Y - 0.4, 1.3), (0.3, 0.04, 0.38), clay("photoframe", (0.85, 0.7, 0.3), gloss=True), bevel=0.01,
            rot=(R(-10), 0, 0))
        box((-6.0 + i * 0.55, WALL_Y - 0.43, 1.3), (0.24, 0.01, 0.3), clay("photo%d" % i, c, bump=0), bevel=0,
            rot=(R(-10), 0, 0))
    plant((6.2, 1.8, 0), 1.2)
    plant((-6.3, 1.0, 0), 0.9, pot=(0.9, 0.9, 0.9))
    bunting(-5.2, 3.3, 4.6, WALL_Y - 0.14)
    box((-0.95, WALL_Y - 0.13, 4.05), (3.6, 0.03, 0.55), clay("bannerpaper", (0.98, 0.95, 0.85), bump=0), bevel=0.01)
    sign_text("ALLES GUTE, OMA!", (-0.95, WALL_Y - 0.155, 3.97), 0.36, (0.85, 0.15, 0.3))
    for x, c in ((-4.6, 0), (2.6, 2), (5.4, 4)):  # a few balloons taped to the wall
        balloon((x, WALL_Y - 0.4, 3.8), BALLOON_COLS[c], 1.0, string=0.6)
        balloon((x + 0.35, WALL_Y - 0.45, 3.6), BALLOON_COLS[c + 1], 0.9, string=0.6)
    # chandelier
    cyl((0, ty + 0.3, 5.3), 0.015, 1.4, clay("cord", (0.15, 0.12, 0.1), bump=0))
    torus((0, ty + 0.3, 4.55), 0.6, 0.04, clay("brass", (0.85, 0.7, 0.35), gloss=True))
    for i in range(5):
        a = i / 5 * 2 * math.pi
        sphere((math.cos(a) * 0.6, ty + 0.3 + math.sin(a) * 0.6, 4.7), 0.1, (1, 1, 1.3), emit("bulb3", (1, 0.9, 0.7), 6))
    point_light((0, ty + 0.3, 4.3), 280, (1.0, 0.85, 0.65), 0.6)
    # daylight from the window side + warm key + fill
    area_light((-5, -5, 5), (0, 0.8, 1.6), 700, (1.0, 0.93, 0.85), 6)
    area_light((5, -4, 4), (0, 0.8, 1.6), 260, (0.85, 0.88, 1.0), 4)
    area_light((0, -7, 2.5), (0, 1.0, 1.8), 220, (1.0, 0.95, 0.9), 5)
    h["table_y"] = ty
    return h


def door(x=DOOR_X, y=WALL_Y):
    """Door leaf in the opening of the back wall; returns the hinge empty (rotate z to open)."""
    fr = clay("doorframe3", (0.95, 0.95, 0.93), bump=0)
    box((x - 0.78, y - 0.12, 1.4), (0.1, 0.12, 2.8), fr, bevel=0.02)
    box((x + 0.78, y - 0.12, 1.4), (0.1, 0.12, 2.8), fr, bevel=0.02)
    box((x, y - 0.12, 2.8), (1.66, 0.12, 0.1), fr, bevel=0.02)
    hinge = empty((x - 0.72, y - 0.1, 0), "door_hinge")
    box((x, y - 0.1, 1.37), (1.42, 0.07, 2.72), clay("doorleaf3", (0.97, 0.95, 0.9), bump=0.03), hinge, 0.02, "doorleaf")
    for dz in (0.75, 2.0):
        box((x, y - 0.14, dz), (1.1, 0.02, 0.9), clay("doorpanel", (0.93, 0.9, 0.84), bump=0.02), hinge, 0.02)
    sphere((x + 0.55, y - 0.17, 1.25), 0.05, (1, 1, 1), clay("knob", (0.85, 0.75, 0.4), gloss=True), hinge)
    return hinge
