"""EP10 sets: Opa's garage in the morning (Eierlikör on a standing table, his old car) and a bright TÜV hall
(Prüfstelle: grey floor with yellow-black edges, lift posts, roll-up door, strip lights, the exhaust tester on a cart
with a big needle gauge). Same clay look and scale as sets_ep09 (characters ~2.5 units tall, facing -y).
Generic, no real brands or logos."""
import math
import random

import bpy

from claylib import clay, emit, glass, sphere, box, cyl, torus, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, tiles, panelled, plane, area_light, point_light, window, car2

R = math.radians
YOLK = (1.0, 0.82, 0.25)
CAR_COL = (0.98, 0.55, 0.15)


# ------------------------------------------------------------ props ---
def bottle(loc, s=1.0, parent=None):
    """Eierlikör bottle: tall yellow-white body, neck, red cap, label 'EIERLIKÖR'."""
    x, y, z = loc
    g = empty(loc, "bottle", parent)
    cyl((x, y, z + 0.32 * s), 0.13 * s, 0.64 * s, clay("eggliqbottle", (1.0, 0.9, 0.55), rough=0.25, bump=0), g,
        verts=24, bevel=0.03)
    cyl((x, y, z + 0.75 * s), 0.05 * s, 0.24 * s, clay("eggliqbottle", (1.0, 0.9, 0.55), rough=0.25, bump=0), g,
        verts=16)
    cyl((x, y, z + 0.89 * s), 0.055 * s, 0.06 * s, clay("bottlecap", (0.85, 0.12, 0.15), gloss=True), g, verts=16)
    cyl((x, y, z + 0.34 * s), 0.132 * s, 0.26 * s, clay("eggliqlabel", (0.98, 0.97, 0.92), bump=0), g, verts=24)
    sign_text("EIERLIKÖR", (x, y - 0.135 * s, z + 0.36 * s), 0.055 * s, (0.75, 0.15, 0.1), parent=g, extrude=0.003)
    sphere((x, y - 0.133 * s, z + 0.27 * s), 0.035 * s, (1, 0.2, 1), clay("eggyolk", YOLK, gloss=True), g, seg=12)
    return g


def shot_glass(loc, s=1.0, parent=None, full=True, name="stamperl"):
    """Small glass with yellow Eierlikör. Origin at the bottom."""
    x, y, z = loc
    g = empty(loc, name, parent)
    cyl((x, y, z + 0.09 * s), 0.065 * s, 0.18 * s, glass("shotglass", (0.85, 0.92, 1.0), 0.18), g, verts=20,
        name=name + "_glass")
    liq = cyl((x, y, z + 0.07 * s), 0.055 * s, 0.12 * s, clay("eggliq", YOLK, rough=0.3, bump=0), g, verts=20,
              name=name + "_liq")
    if not full:
        liq.scale = (1, 1, 0.0)
    return g


def stehtisch(loc, parent=None):
    x, y, z = loc
    g = empty(loc, "stehtisch", parent)
    cyl((x, y, z + 1.15), 0.55, 0.06, clay("tabletop", (0.92, 0.9, 0.85), bump=0.02), g, verts=32, bevel=0.02)
    cyl((x, y, z + 0.58), 0.05, 1.15, clay("tableleg", (0.3, 0.3, 0.33), rough=0.3, bump=0), g, verts=12)
    cyl((x, y, z + 0.03), 0.3, 0.06, clay("tableleg", (0.3, 0.3, 0.33), rough=0.3, bump=0), g, verts=24)
    return g


def wrench(loc, s=1.0, parent=None, rot=(0, 0, 0), name="wrench"):
    x, y, z = loc
    g = empty(loc, name, parent)
    m = clay("chrome", (0.78, 0.8, 0.84), rough=0.15, bump=0)
    box((x, y, z), (0.06 * s, 0.03 * s, 0.5 * s), m, g, 0.01)
    torus((x, y, z + 0.28 * s), 0.07 * s, 0.025 * s, m, g, rot=(R(90), 0, 0))
    torus((x, y, z - 0.28 * s), 0.06 * s, 0.022 * s, m, g, rot=(R(90), 0, 0))
    g.rotation_euler = rot
    return g


def creeper(loc, parent=None, name="rollbrett"):
    """Mechanic's creeper: a padded red board on four castors (top at z=0.17 above loc). Long axis along y."""
    x, y, z = loc
    g = empty(loc, name, parent)
    box((x, y, z + 0.12), (0.7, 1.7, 0.06), clay("creeperwood", (0.55, 0.35, 0.2), bump=0.05), g, 0.02)
    box((x, y + 0.05, z + 0.16), (0.6, 1.5, 0.05), clay("creeperpad", (0.85, 0.15, 0.15), gloss=True), g, 0.02)
    box((x, y - 0.72, z + 0.22), (0.5, 0.22, 0.1), clay("creeperpad", (0.85, 0.15, 0.15), gloss=True), g, 0.04)
    for sx in (-0.3, 0.3):
        for sy in (-0.7, 0.7):
            sphere((x + sx, y + sy, z + 0.05), 0.05, (1, 1, 1), clay("castor", (0.1, 0.1, 0.1)), g, seg=10)
    return g


def gauge_cart(loc, rot_z=0.0, label="ABGAS"):
    """Exhaust tester on a cart: a big round gauge facing -y (green -> yellow -> red scale), a needle on a pivot
    (handle 'needle', rotation about y: +R(60) = far left/green, -R(65) = deep red), a red alarm lamp ('lamp',
    emission keyable), a display box. Returns handles."""
    x, y, z = loc
    h = {}
    g = empty((0, 0, 0), "gaugecart")
    body = clay("cartbody", (0.95, 0.95, 0.97), rough=0.3, bump=0)
    blue = clay("cartblue", (0.15, 0.4, 0.85), gloss=True)
    box((0, 0, 0.75), (0.9, 0.6, 1.1), body, g, 0.05)
    box((0, -0.31, 0.75), (0.92, 0.02, 0.2), blue, g, 0.0)
    for sx in (-0.38, 0.38):
        for sy in (-0.22, 0.22):
            sphere((sx, sy, 0.1), 0.1, (1, 1, 1), clay("castor", (0.1, 0.1, 0.1)), g, seg=12)
    # gauge
    gz = 1.75
    cyl((0, -0.05, gz), 0.55, 0.12, clay("gaugerim", (0.2, 0.2, 0.22), gloss=True), g, rot=(R(90), 0, 0), verts=48,
        bevel=0.03)
    cyl((0, -0.12, gz), 0.48, 0.02, clay("gaugeface", (0.99, 0.99, 0.97), bump=0), g, rot=(R(90), 0, 0), verts=48)
    zones = [(0.2, 0.8, 0.3)] * 6 + [(1.0, 0.8, 0.1)] * 4 + [(0.95, 0.15, 0.15)] * 6
    for i, col in enumerate(zones):
        a = R(150 - i * (120 / (len(zones) - 1)))
        r = 0.38
        o = box((r * math.cos(a), -0.14, gz + r * math.sin(a)), (0.1, 0.02, 0.06),
                clay("zone%s" % (col,), col, bump=0), g, 0.0)
        o.rotation_euler[1] = -(a - R(90))
    sign_text(label, (0, -0.145, gz - 0.2), 0.09, (0.15, 0.15, 0.2), parent=g, extrude=0.003)
    piv = empty((0, -0.16, gz), "needle", g)
    box((0, -0.16, gz + 0.19), (0.035, 0.015, 0.38), clay("needlered", (0.9, 0.1, 0.1), gloss=True), piv, 0.005)
    sphere((0, -0.17, gz), 0.05, (1, 0.5, 1), clay("needlehub", (0.1, 0.1, 0.1), gloss=True), g)
    h["needle"] = piv
    capsule((0, 0, 1.3), (0, 0, 1.25), 0.03, body, g, "gaugepost")
    # alarm lamp + display
    lm = emit("alarmlamp", (1.0, 0.1, 0.05), 0.0)
    h["lamp_mat"] = lm
    sphere((0, -0.05, gz + 0.68), 0.14, (1, 1, 0.8), lm, g, seg=20, name="lamp")
    cyl((0, -0.05, gz + 0.56), 0.12, 0.06, clay("lampbase", (0.2, 0.2, 0.22)), g)
    box((0, -0.32, 1.12), (0.5, 0.02, 0.22), emit("lcd", (0.3, 0.9, 0.5), 1.2), g, 0.01, "lcd")
    g.location = loc
    g.rotation_euler[2] = rot_z
    h["root"] = g
    return h


def old_car(loc=(0, 0, 0), rot_z=0.0, color=CAR_COL, plakette=False):
    """car2 without the driving-school sign, plus a rear plate, a tail pipe ('exhaust' world handle) and a big
    shiny inspection sticker on the rear plate ('plakette', scale-keyable)."""
    root = car2((0, 0, 0), color=color, rot_z=0.0, sign=False, name="heinzcar", plate="HZ-OH 71")
    h = {"root": root}
    trim = clay("cartrim", (0.12, 0.12, 0.13), bump=0, rough=0.4)
    box((0, 2.19, 0.62), (0.62, 0.02, 0.16), clay("plate", (0.97, 0.97, 0.95), bump=0), root, 0.01, "rplate")
    sign_text("HZ-OH 71", (0.05, 2.205, 0.6), 0.1, (0.05, 0.05, 0.05), rot=(R(90), 0, math.pi), parent=root,
              extrude=0.003)
    pipe = cyl((0.55, 2.3, 0.32), 0.07, 0.35, clay("pipe", (0.6, 0.6, 0.62), rough=0.2, bump=0), root,
               rot=(R(90), 0, 0), name="exhaust")
    cyl((0.55, 2.47, 0.32), 0.05, 0.02, clay("pipehole", (0.03, 0.03, 0.03), bump=0), root, rot=(R(90), 0, 0))
    pk = empty((-0.2, 2.21, 0.62), "plakette", root)
    cyl((-0.2, 2.215, 0.62), 0.075, 0.015, clay("plakette", (1.0, 0.45, 0.75), gloss=True), pk, rot=(R(90), 0, 0),
        verts=24)
    cyl((-0.2, 2.225, 0.62), 0.03, 0.008, clay("plakmid", (0.98, 0.98, 0.95), bump=0), pk, rot=(R(90), 0, 0))
    if not plakette:
        pk.scale = (0, 0, 0)
    h["plakette"] = pk
    root.location = loc
    root.rotation_euler[2] = rot_z
    bpy.context.view_layer.update()
    h["exhaust"] = pipe.matrix_world.translation.copy()
    return h


# ------------------------------------------------------------ garage ---
def garage():
    """Opa's garage, morning sun. Back wall y=3.4 with pegboard + tools and a 'WERKSTATT HEINZ' sign, a window with
    morning sky, workbench at x=-3, the standing table with the Eierlikör at (0, 0.6), the orange car parked side-on
    at the right (x=3.6). Returns handles ('table_top' z)."""
    world_color((1.0, 0.88, 0.7), 0.5)
    h = {}
    plane((0, 0, 0), (30, 30), tiles("garagefloor", (0.62, 0.62, 0.64), mortar=(0.5, 0.5, 0.52), scale=0.8),
          name="garagefloor")
    wall = clay("garagewall", (0.98, 0.85, 0.62), bump=0.05)
    box((0, 3.5, 3.5), (18, 0.2, 7), wall, bevel=0, name="garageback")
    for sx in (-6.0, 6.0):
        box((sx, -1.0, 3.5), (0.2, 10, 7), wall, bevel=0)
    box((-1.2, 3.38, 2.1), (2.6, 0.04, 1.4), clay("pegboard", (0.75, 0.55, 0.35), bump=0.3), bevel=0)
    rnd = random.Random(5)
    for k in range(5):
        wrench((-2.2 + k * 0.48, 3.33, 2.1 + rnd.uniform(-0.2, 0.2)), 1.0 + 0.2 * (k % 2), rot=(0, R(rnd.uniform(-15, 15)), 0))
    for k, col in enumerate(((0.9, 0.2, 0.2), (0.2, 0.5, 0.9), (1.0, 0.8, 0.1))):
        box((0.0 + k * 0.0, 3.33, 1.65 + k * 0.32), (0.4, 0.05, 0.06), clay("toolh%d" % k, col, gloss=True), bevel=0.01)
    box((-1.2, 3.35, 3.4), (2.8, 0.05, 0.5), clay("werkstattsign", (0.15, 0.3, 0.6), bump=0), bevel=0.02)
    sign_text("WERKSTATT HEINZ", (-1.2, 3.31, 3.33), 0.24, (1.0, 0.85, 0.2))
    window((2.0, 3.38, 2.4), 1.6, 1.2, sky=(1.0, 0.8, 0.55))
    # workbench + clutter
    bm = clay("bench", (0.6, 0.4, 0.22), bump=0.1)
    box((-3.6, 2.6, 0.95), (2.4, 0.9, 0.1), bm, bevel=0.02)
    for sx in (-4.7, -2.5):
        box((sx, 2.6, 0.45), (0.1, 0.8, 0.9), bm, bevel=0.01)
    box((-3.9, 2.6, 1.12), (0.5, 0.35, 0.25), clay("toolbox", (0.85, 0.12, 0.12), gloss=True), bevel=0.03)
    for k in range(3):
        cyl((-2.9 + k * 0.25, 2.5, 1.12), 0.09, 0.25, clay("oilcan%d" % k, ((0.2, 0.6, 0.3), (0.95, 0.7, 0.1),
                                                                         (0.2, 0.4, 0.85))[k], gloss=True), verts=16)
    # tyre stack
    for k in range(3):
        torus((-5.0, 1.0, 0.15 + k * 0.3), 0.45, 0.16, clay("tire", (0.07, 0.07, 0.07), bump=0.05))
    # the table
    stehtisch((0, 0.6, 0))
    h["table_top"] = 1.18
    bottle((0.25, 0.75, 1.18), 1.0)
    h["car"] = old_car((3.9, 1.0, 0), rot_z=R(90))
    sun = bpy.data.lights.new("sun10", 'SUN')
    sun.energy = 2.2
    sun.color = (1.0, 0.85, 0.65)
    so = bpy.data.objects.new("sun10", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (R(60), R(15), R(160))
    area_light((0, -8, 4), (0, 1, 1.4), 420, (1.0, 0.9, 0.78), 7)
    area_light((-5, -2, 3.5), (0, 1, 1.3), 140, (1.0, 0.7, 0.85), 3)
    area_light((5, -3, 3.5), (0, 1, 1.3), 120, (0.8, 0.9, 1.0), 3)
    point_light((0, 0.0, 5.5), 120, (1.0, 0.9, 0.75), 0.6)
    return h


# ------------------------------------------------------------ TÜV hall ---
def tuev_halle(car_loc=(0.0, 1.2, 0.0), car_rot=math.pi, cart=True, car=True):
    """Prüfstelle. Back wall y=4.5 (blue-grey panels) with a big 'PRÜFSTELLE' sign, a roll-up door at x=-4 open to a
    bright yard, yellow lift posts, strip lights, yellow/black safety stripes around the bay. The car stands in the
    bay (default: rear towards the camera at y=car_loc-2.15), the tester cart beside its tail pipe. Returns handles."""
    world_color((0.85, 0.9, 1.0), 0.45)
    h = {}
    plane((0, 0, 0), (30, 30), clay("hallfloor", (0.68, 0.7, 0.72), rough=0.35, bump=0.05), name="hallfloor")
    stripe_y, stripe_b = clay("stripey", (1.0, 0.82, 0.05), bump=0), clay("stripeb", (0.08, 0.08, 0.08), bump=0)
    for k in range(-16, 17):
        for yy in (-1.9, 3.6):
            box((k * 0.3, yy, 0.006), (0.15, 0.12, 0.01), stripe_y if k % 2 else stripe_b, bevel=0)
    wall = panelled("hallwall", (0.72, 0.8, 0.9), stripes=14)
    box((0, 4.6, 4), (20, 0.2, 8), wall, bevel=0, name="hallback")
    for sx in (-7.0, 7.0):
        box((sx, 0.0, 4), (0.2, 12, 8), clay("hallside", (0.78, 0.84, 0.92), bump=0.02), bevel=0)
    box((0, 4.45, 5.2), (5.6, 0.08, 1.0), clay("pruefsign", (0.1, 0.3, 0.75), gloss=True), bevel=0.04)
    sign_text("PRÜFSTELLE", (0, 4.4, 5.05), 0.6, (1.0, 1.0, 1.0))
    # roll-up door open to a sunny yard
    box((-4.3, 4.49, 1.9), (2.8, 0.04, 3.8), emit("yard", (0.75, 0.9, 1.0), 1.6), bevel=0)
    for k in range(4):
        box((-4.3, 4.45, 3.65 - k * 0.1), (2.9, 0.06, 0.05), clay("doorslat", (0.6, 0.62, 0.66), bump=0), bevel=0)
    for sx in (-5.75, -2.85):
        box((sx, 4.45, 1.95), (0.15, 0.15, 3.9), stripe_y, bevel=0.01)
    # lift posts
    for sx in (-2.0, 2.0):
        box((sx, 2.4, 1.8), (0.35, 0.35, 3.6), clay("liftpost", (1.0, 0.78, 0.05), gloss=True), bevel=0.04)
        box((sx * 0.8, 2.4, 0.18), (0.9, 0.18, 0.08), clay("liftarm", (0.3, 0.3, 0.33), bump=0), bevel=0.02)
    # tool chest
    box((4.4, 3.8, 0.7), (1.4, 0.7, 1.4), clay("toolchest", (0.85, 0.12, 0.12), gloss=True), bevel=0.04)
    for k in range(4):
        box((4.4, 3.44, 0.3 + k * 0.32), (1.2, 0.02, 0.05), clay("chesthandle", (0.8, 0.8, 0.82), rough=0.2, bump=0),
            bevel=0.01)
    for k in range(3):
        torus((5.6, 2.6, 0.15 + k * 0.3), 0.45, 0.16, clay("tire", (0.07, 0.07, 0.07), bump=0.05))
    # strip lights
    for x in (-3.0, 0.0, 3.0):
        box((x, 0.5, 7.4), (0.3, 4.0, 0.08), emit("striplight", (0.92, 0.97, 1.0), 6), bevel=0.01)
        point_light((x, 0.5, 6.8), 160, (0.95, 0.97, 1.0), 0.8)
    if car:
        h["car"] = old_car(car_loc, rot_z=car_rot)
    if car and cart:
        ex = h["car"]["exhaust"]
        h["cart"] = gauge_cart((ex.x - 1.3, ex.y - 0.3, 0.0), rot_z=R(15))
        # hose from the cart to the probe in the tail pipe
        capsule((ex.x - 1.05, ex.y - 0.25, 1.0), (ex.x - 0.4, ex.y - 0.5, 0.5), 0.035,
                clay("hose", (0.12, 0.12, 0.12), bump=0), None, "hose")
        capsule((ex.x - 0.4, ex.y - 0.5, 0.5), (ex.x, ex.y - 0.25, ex.z), 0.035,
                clay("hose", (0.12, 0.12, 0.12), bump=0), None, "hose")
    area_light((0, -8, 4.5), (0, 1, 1.4), 460, (1.0, 0.97, 0.92), 8)
    area_light((5, -3, 4), (0, 1, 1.2), 160, (0.85, 0.9, 1.0), 3)
    area_light((-5, -3, 4), (0, 1, 1.2), 160, (1.0, 0.85, 0.75), 3)
    return h
