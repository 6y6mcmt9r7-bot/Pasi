"""EP11 sets: Opa's room in the 'Seniorenresidenz Abendsonne' (invented) and the bright common room
(Gemeinschaftsraum: 'SENIORENNACHMITTAG' bunting, a row of chairs, the blood-pressure stand, a big red NOTRUF button,
a staircase with a Treppenlift on the left, a 'ZIEL' banner for the rollator race). Same clay look and scale as
sets_ep10 (characters ~2.5 units tall, facing -y). Generic, no real brands."""
import math
import random

import bpy

from claylib import clay, emit, sphere, box, cyl, torus, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, planks, tiles, plane, area_light, point_light, window, wall_clock, picture, plant
from sets_ep03 import bunting
import sets_ep10 as E10

R = math.radians


# ------------------------------------------------------------ props ---
def seat(x, y, rot_z=0.0, rgb=(0.85, 0.35, 0.3), name="seat"):
    """Padded chair; a seated Char goes at (x, y, 0.1) with the same rot_z (backrest behind it)."""
    g = empty((x, y, 0), name)
    wood = clay("seatwood", (0.6, 0.4, 0.22), bump=0.05)
    pad = clay("seatpad%s" % (rgb,), rgb, bump=0.15)
    box((x, y, 0.45), (0.75, 0.72, 0.12), pad, g, 0.05)
    box((x, y + 0.4, 1.0), (0.75, 0.1, 0.95), pad, g, 0.05)
    for dx in (-0.3, 0.3):
        for dy in (-0.28, 0.3):
            cyl((x + dx, y + dy, 0.2), 0.035, 0.4, wood, g, verts=12)
    g.rotation_euler[2] = rot_z
    # rotate about the chair centre
    for ob in g.children:
        pass
    return g


def baggie_powder(loc, parent=None):
    """Small zip bag with white powder, a little heap spilled next to it."""
    x, y, z = loc
    g = empty(loc, "speedbag", parent)
    box((x, y, z + 0.06), (0.26, 0.04, 0.16), clay("bagplastic", (0.9, 0.95, 1.0), rough=0.15, bump=0), g, 0.01)
    box((x, y, z + 0.035), (0.22, 0.03, 0.06), clay("speedpowder", (1.0, 0.98, 0.95), rough=0.9, bump=0.2), g, 0.01)
    box((x, y, z + 0.14), (0.26, 0.045, 0.015), clay("zip", (0.9, 0.2, 0.25), bump=0), g, 0.0)
    sphere((x + 0.25, y - 0.05, z + 0.005), 0.06, (1.2, 1, 0.35), clay("speedpowder", (1.0, 0.98, 0.95), rough=0.9,
                                                                       bump=0.2), g, seg=12, name="powderheap")
    return g


def notruf(loc):
    """Wall-mounted emergency button: yellow box, big red mushroom button facing -y, 'NOTRUF' label. Returns
    the button (for a light-up)."""
    x, y, z = loc
    box((x, y, z), (0.6, 0.12, 0.6), clay("notrufbox", (1.0, 0.82, 0.05), gloss=True), bevel=0.04)
    cyl((x, y - 0.08, z), 0.1, 0.08, clay("notrufbase", (0.2, 0.2, 0.22)), rot=(R(90), 0, 0))
    b = sphere((x, y - 0.15, z), 0.2, (1, 0.6, 1), emit("notrufred", (1.0, 0.08, 0.05), 0.6), seg=24, name="notrufbtn")
    box((x, y, z - 0.48), (0.8, 0.06, 0.2), clay("notruflabel", (0.98, 0.98, 0.96), bump=0), bevel=0.01)
    sign_text("NOTRUF", (x, y - 0.035, z - 0.52), 0.13, (0.85, 0.1, 0.1))
    return b


def goggles(head_obj, hw, name="goggles"):
    """Racing goggles on the forehead/eyes (built at world coords, parented to the head)."""
    from mathutils import Vector
    rim = clay("gogglerim", (0.15, 0.15, 0.17), gloss=True)
    lens = clay("gogglelens", (1.0, 0.6, 0.1), rough=0.05, bump=0)
    objs = []
    for sx in (-0.24, 0.24):
        objs.append(torus(tuple(hw + Vector((sx, -0.64, 0.24))), 0.14, 0.04, rim, None, rot=(R(90), 0, 0), name=name))
        objs.append(sphere(tuple(hw + Vector((sx, -0.64, 0.24))), 0.12, (1, 0.35, 1), lens, None, seg=16, name=name + "l"))
    objs.append(torus(tuple(hw + Vector((0, 0.0, 0.24))), 0.67, 0.04, clay("gogglestrap", (0.9, 0.15, 0.15), bump=0),
                      None, name=name + "strap"))
    for o in objs:
        _parent_keep(o, head_obj)
    return objs


def bp_cuff(loc, parent=None):
    """Blood-pressure cuff (wraps an upper arm) with a hose and the rubber pump bulb (handle 'bulb')."""
    x, y, z = loc
    g = empty(loc, "cuff", parent)
    cyl((x, y, z), 0.22, 0.35, clay("cuffblue", (0.2, 0.35, 0.8), bump=0.1), g, verts=24)
    return g


def bulb(loc, parent=None):
    x, y, z = loc
    g = empty(loc, "bulb", parent)
    sphere((x, y, z), 0.13, (1, 1, 1.35), clay("bulbblack", (0.08, 0.08, 0.09), gloss=True), g, seg=20)
    cyl((x, y, z + 0.2), 0.03, 0.12, clay("bulbvalve", (0.75, 0.75, 0.78), rough=0.2, bump=0), g, verts=12)
    return g


def ziel(y=-1.8, x0=-3.0, x1=3.0, z=3.1):
    """Finish banner across the room facing the camera: two posts, a black-white chequer band, 'ZIEL'."""
    post = clay("zielpost", (0.95, 0.95, 0.97), gloss=True)
    for x in (x0, x1):
        cyl((x, y, z / 2), 0.07, z, post, verts=16)
    w = x1 - x0
    n = 16
    for i in range(n):
        for j in range(2):
            box((x0 + (i + 0.5) * w / n, y, z - 0.15 - j * 0.22), (w / n, 0.05, 0.22),
                clay("chk%d" % ((i + j) % 2), (0.05, 0.05, 0.05) if (i + j) % 2 else (0.98, 0.98, 0.98), bump=0),
                bevel=0)
    box((0, y - 0.02, z + 0.35), (2.0, 0.06, 0.5), clay("zielsign", (0.9, 0.12, 0.15), gloss=True), bevel=0.04)
    sign_text("ZIEL", (0, y - 0.06, z + 0.26), 0.36, (1.0, 1.0, 1.0))


def treppenlift(top=(-5.2, 2.25, 3.3), bottom=(-1.9, 2.25, 0.55)):
    """Rail along the stairs + a lift chair on a carriage (handle 'chair' = an empty at the seat; seat top z 0.5
    above its origin, facing -y). Returns (chair_empty, top, bottom)."""
    railm = clay("liftrail", (0.85, 0.85, 0.88), rough=0.2, bump=0)
    capsule((top[0] - 0.4, top[1] + 0.25, top[2] + 0.35), (bottom[0] + 0.3, bottom[1] + 0.25, bottom[2] + 0.35),
            0.06, railm, None, "liftrail")
    ch = empty(bottom, "liftchair")
    x, y, z = bottom
    cm = clay("liftseat", (0.95, 0.6, 0.1), gloss=True)
    box((x, y + 0.2, z + 0.45), (0.85, 0.75, 0.12), cm, ch, 0.05)
    box((x, y + 0.6, z + 1.05), (0.85, 0.1, 1.0), cm, ch, 0.05)
    for sx in (-0.45, 0.45):
        box((x + sx, y + 0.25, z + 0.75), (0.08, 0.6, 0.08), cm, ch, 0.03)
    box((x, y - 0.25, z + 0.05), (0.6, 0.4, 0.05), clay("liftfoot", (0.3, 0.3, 0.33), bump=0), ch, 0.02)
    box((x, y + 0.4, z + 0.3), (0.3, 0.35, 0.5), clay("liftmotor", (0.85, 0.85, 0.88), bump=0), ch, 0.04)
    return ch, top, bottom


# ------------------------------------------------------------ Opa's room ---
def zimmer():
    """Opa's room, afternoon light: floral-green wallpaper, window with curtains, bed, armchair, framed photo,
    a little round table at (0, 0.6) with the speed bag. Returns handles ('table_top' z)."""
    world_color((1.0, 0.9, 0.75), 0.5)
    h = {}
    plane((0, 0, 0), (30, 30), planks("roomfloor", (0.72, 0.5, 0.32), scale=0.7), name="roomfloor")
    wall = clay("wallpaper11", (0.72, 0.86, 0.68), bump=0.08)
    box((0, 3.4, 3.5), (18, 0.2, 7), wall, bevel=0, name="roomback")
    for sx in (-6.0, 6.0):
        box((sx, -1.0, 3.5), (0.2, 10, 7), wall, bevel=0)
    rnd = random.Random(4)
    for k in range(60):
        sphere((rnd.uniform(-6, 6), 3.29, rnd.uniform(1.3, 6.5)), 0.07, (1, 0.2, 1),
               clay("wpflower%d" % (k % 3), ((1.0, 0.85, 0.9), (0.98, 0.95, 0.8), (0.9, 0.95, 1.0))[k % 3], bump=0),
               seg=10)
    box((0, 3.28, 0.5), (18, 0.04, 1.0), clay("wainscot", (0.98, 0.95, 0.88), bump=0.02), bevel=0)
    window((2.2, 3.3, 2.5), 1.8, 1.4, sky=(0.65, 0.85, 1.0), curtains=(0.95, 0.55, 0.6))
    picture((-1.2, 3.28, 2.6), 0.9, 0.7, art_rgb=(0.9, 0.7, 0.4), mountain=True)
    wall_clock((-3.0, 3.28, 3.1), 0.35)
    from sets_ep04 import bed
    bed((-3.6, 1.6, 0.0), rgb=(0.95, 0.85, 0.6))
    plant((3.8, 2.6, 0.0), 1.2)
    tbl = clay("roundtable", (0.65, 0.42, 0.25), bump=0.05)
    cyl((0, 0.6, 1.1), 0.6, 0.07, tbl, verts=32, bevel=0.02)
    cyl((0, 0.6, 0.55), 0.06, 1.1, tbl, verts=12)
    cyl((0, 0.6, 0.03), 0.35, 0.06, tbl, verts=24)
    cyl((0, 0.6, 1.14), 0.5, 0.01, clay("doily", (0.98, 0.97, 0.95), bump=0), verts=24)
    h["table_top"] = 1.15
    baggie_powder((-0.05, 0.55, 1.15))
    area_light((0, -8, 4), (0, 1, 1.4), 420, (1.0, 0.92, 0.8), 7)
    area_light((-5, -2, 3.5), (0, 1, 1.3), 140, (1.0, 0.75, 0.85), 3)
    area_light((5, -3, 3.5), (0, 1, 1.3), 120, (0.8, 0.9, 1.0), 3)
    point_light((0, 0.0, 5.5), 120, (1.0, 0.9, 0.75), 0.6)
    return h


# ------------------------------------------------------------ common room ---
CHAIRS = [(-2.4, 1.3), (-1.2, 1.3), (0.0, 1.3), (1.2, 1.3)]


def saal(chairs=True, stairs=True, cart=True, zielband=False):
    """Gemeinschaftsraum. Back wall y=3.6 (warm yellow) with 'SENIORENNACHMITTAG' bunting, windows, the NOTRUF
    button at (3.4, 3.45, 1.7); a row of padded chairs at y=1.3 (CHAIRS, facing -y); the blood-pressure stand left
    of the middle chair; stairs on the left (rising to -x) with the Treppenlift. Returns handles."""
    world_color((1.0, 0.92, 0.8), 0.5)
    h = {}
    plane((0, 0, 0), (30, 30), planks("saalfloor", (0.78, 0.56, 0.35), scale=0.6), name="saalfloor")
    wall = clay("saalwall", (1.0, 0.88, 0.6), bump=0.04)
    box((0, 3.7, 3.5), (20, 0.2, 7), wall, bevel=0, name="saalback")
    for sx in (-7.0, 7.0):
        box((sx, -1.0, 3.5), (0.2, 10, 7), wall, bevel=0)
    box((0, 3.58, 0.55), (20, 0.04, 1.1), clay("saaldado", (0.55, 0.75, 0.55), bump=0.02), bevel=0)
    for wx in (0.6, 4.6):
        window((wx, 3.58, 2.6), 1.8, 1.6, sky=(0.6, 0.85, 1.0), curtains=(0.95, 0.75, 0.3))
    bunting(-3.2, 5.6, 4.6, 3.5, "SENIORENNACHMITTAG")
    wall_clock((2.6, 3.58, 4.0), 0.4)
    h["notruf"] = notruf((3.4, 3.5, 1.7))
    plant((6.2, 2.8, 0.0), 1.4)
    plant((-0.9, 3.1, 0.0), 1.1)
    if chairs:
        cols = [(0.85, 0.35, 0.3), (0.3, 0.55, 0.85), (0.95, 0.7, 0.2), (0.45, 0.7, 0.4)]
        for (x, y), c in zip(CHAIRS, cols):
            seat(x, y, rgb=c)
    if cart:
        h["cart"] = E10.gauge_cart((0.6, 2.2, 0.0), rot_z=R(-10), label="mmHg")
    if stairs:
        sm = clay("stairs", (0.85, 0.75, 0.62), bump=0.05)
        for k in range(10):
            x = -2.1 - k * 0.34
            box((x, 2.9, (k + 1) * 0.16), (0.36, 1.3, (k + 1) * 0.32), sm, bevel=0.01)
        box((-6.1, 2.9, 1.65), (1.6, 1.3, 3.3), sm, bevel=0.01)
        for k in range(6):
            capsule((-2.1 - k * 0.68, 2.3, (2 * k + 1) * 0.32), (-2.1 - k * 0.68, 2.3, (2 * k + 1) * 0.32 + 1.0), 0.03,
                    clay("baluster", (0.98, 0.97, 0.95), bump=0), None, "baluster")
        h["lift"] = treppenlift()
    if zielband:
        ziel()
    area_light((0, -8, 4.5), (0, 1, 1.4), 460, (1.0, 0.95, 0.85), 8)
    area_light((5, -3, 4), (0, 1, 1.2), 150, (1.0, 0.8, 0.9), 3)
    area_light((-5, -3, 4), (0, 1, 1.2), 150, (0.85, 0.9, 1.0), 3)
    for x in (-2.5, 2.5):
        point_light((x, 0.5, 6.0), 140, (1.0, 0.92, 0.8), 0.8)
    return h
