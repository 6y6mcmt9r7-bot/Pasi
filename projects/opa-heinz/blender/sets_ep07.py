"""EP07 sets: 'SENIORENDISCO' (the EP06 club re-dressed), du's flat (kitchen table, big wardrobe Opa sleeps in,
front door). Props: shoebox full of receipts, hearts, briefcase, giant rubber stamp, folders, tie, mini disco ball.
Same clay look and scale as sets_ep06 (characters ~2.5 units tall, facing -y). Generic, no real brands."""
import math
import random

import bpy

from claylib import clay, emit, sphere, box, cyl, torus, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, planks, plane, area_light, point_light, plant, wall_clock, window, lamp_pendant, picture
import sets_ep06 as E6

R = math.radians
GOLD = (0.95, 0.72, 0.2)
PINK = (1.0, 0.3, 0.6)


# ------------------------------------------------------------ disco ---
def disco():
    """The EP06 club as 'SENIORENDISCO': pink neon sign, 'AB 80' sign, disco ball, lasers, a rollator parking spot."""
    h = E6.rave()
    for o in bpy.data.objects:
        if o.type == 'FONT' and o.data.body == "RAVE":
            o.data.body = "SENIORENDISCO"
            o.data.size = 0.62
            o.location.z = 3.9
    s = sign_text("AB 80", (0, 5.05, 2.75), 0.45, GOLD, extrude=0.04)
    s.data.materials.clear()
    s.data.materials.append(emit("ab80", GOLD, 5))
    # rollator parking sign + a parked rollator on the left
    box((-5.2, 3.2, 2.4), (1.2, 0.05, 0.6), clay("parksign", (0.15, 0.35, 0.85), bump=0), bevel=0.02)
    sign_text("ROLLATOR-PARKPLATZ", (-5.2, 3.16, 2.37), 0.09, (1, 1, 1))
    return h


# ------------------------------------------------------------ flat ---
def wohnung(night=False):
    """du's flat. Back wall y=2.4. Kitchen table centred at (0, 0.2) (top z=0.95), chairs at x=-1.2 / +1.2.
    Wardrobe at x=-2.4 against the back wall (doors: handles 'wdoorL'/'wdoorR', pivots at the outer edges, open by
    rotating z), front door at x=2.6 (pivot handle 'fdoor'). Returns handles."""
    world_color((1.0, 0.85, 0.7), 0.35)
    h = {}
    plane((0, 0, 0), (24, 24), planks("wofloor", (0.72, 0.46, 0.28), scale=0.6), name="wofloor")
    wall = clay("wowall", (1.0, 0.62, 0.38), bump=0.03)
    box((0, 2.55, 3.0), (16, 0.2, 6), wall, bevel=0, name="woback")
    for sx in (-5.6, 5.6):
        box((sx, -1.0, 3.0), (0.2, 8, 6), wall, bevel=0)
    box((0, 2.43, 0.12), (16, 0.05, 0.24), clay("skirting", (0.98, 0.96, 0.9), bump=0), bevel=0)
    # round pink rug under the table
    cyl((0, 0.1, 0.01), 2.2, 0.02, clay("rug", (0.95, 0.45, 0.6), bump=0.2), verts=64)
    # table
    top = clay("wotable", (0.98, 0.85, 0.3), gloss=True)
    box((0, 0.2, 0.95), (2.0, 1.2, 0.08), top, bevel=0.03, name="tabletop")
    for sx in (-0.85, 0.85):
        for sy in (-0.4, 0.8):
            cyl((sx, sy, 0.47), 0.05, 0.94, clay("tableleg", (0.55, 0.35, 0.2), bump=0.02))
    seat = clay("wochair", (0.2, 0.72, 0.68), gloss=True)
    for x, rz in ((-1.3, 1), (1.3, -1)):
        box((x, 0.2, 0.45), (0.7, 0.7, 0.1), seat, bevel=0.04)
        box((x - rz * 0.33, 0.2, 0.95), (0.08, 0.7, 0.8), seat, bevel=0.04)
        for dx in (-0.28, 0.28):
            for dy in (-0.28, 0.28):
                cyl((x + dx, 0.2 + dy, 0.22), 0.03, 0.44, clay("chairleg7", (0.55, 0.35, 0.2), bump=0))
    # mug + fruit bowl on the table
    cyl((0.55, 0.55, 1.08), 0.1, 0.2, clay("mug7", (0.3, 0.5, 0.95), gloss=True))
    bowl = sphere((-0.55, 0.65, 1.02), 0.25, (1, 1, 0.4), clay("bowl", (0.95, 0.95, 0.95), gloss=True))
    for i, c in enumerate(((0.95, 0.2, 0.2), (1.0, 0.8, 0.1), (0.3, 0.75, 0.25))):
        sphere((-0.65 + i * 0.1, 0.62 + (i % 2) * 0.06, 1.12), 0.09, (1, 1, 1), clay("fruit%d" % i, c, gloss=True))
    lamp_pendant((0, 0.2, 3.4), rgb=(0.95, 0.3, 0.45), energy=160)
    # wardrobe (Opa sleeps in it)
    WX, WY = -2.4, 2.0
    h["wardrobe"] = (WX, WY)
    body = clay("wardrobe", (0.35, 0.35, 0.9), gloss=True)
    inside = clay("wrinside", (0.12, 0.1, 0.2), bump=0)
    box((WX, WY + 0.1, 1.65), (2.0, 0.1, 3.3), inside, bevel=0)          # back panel (dark)
    for sx in (-1, 1):
        box((WX + sx * 0.98, WY - 0.3, 1.65), (0.06, 0.9, 3.3), body, bevel=0.02)
    box((WX, WY - 0.3, 3.3), (2.1, 0.95, 0.1), body, bevel=0.03)
    box((WX, WY - 0.3, 0.05), (2.0, 0.9, 0.1), body, bevel=0.02)
    capsule((WX - 0.9, WY - 0.3, 2.9), (WX + 0.9, WY - 0.3, 2.9), 0.025, clay("rod7", (0.7, 0.7, 0.72), bump=0), None,
            "wrod")
    rnd = random.Random(5)
    for i in range(9):
        x = WX - 0.75 + i * 0.19
        c = [(0.95, 0.3, 0.3), (1.0, 0.8, 0.2), (0.3, 0.8, 0.5), (0.95, 0.55, 0.15), (0.6, 0.3, 0.85)][i % 5]
        if abs(x - WX) < 0.35:
            continue          # space for Opa in the middle
        box((x, WY - 0.05, 2.2 - rnd.uniform(0, 0.4)), (0.12, 0.6, 1.2), clay("cloth%d" % (i % 5), c, bump=0.05),
            bevel=0.05)
    point_light((WX, WY - 0.6, 3.0), 30, (1.0, 0.8, 0.6), 0.2)
    for nm, sx in (("wdoorL", -1), ("wdoorR", 1)):
        piv = empty((WX + sx * 1.0, WY - 0.78, 0.0), nm)
        box((WX + sx * 0.5, WY - 0.78, 1.65), (0.98, 0.06, 3.2), body, piv, 0.02, "wdoor")
        sphere((WX + sx * 0.1, WY - 0.83, 1.7), 0.06, (1, 1, 1), clay("knob7", GOLD, gloss=True), piv, name="wknob")
        for zz in (0.9, 2.4):
            box((WX + sx * 0.5, WY - 0.815, zz), (0.7, 0.02, 0.9), clay("wpanel", (0.45, 0.45, 0.95), gloss=True), piv,
                0.02, "wpanel")
        h[nm] = piv
    # front door (right) with doorbell
    fd = empty((2.6 - 0.7, 2.42, 0.0), "fdoor")
    box((2.6, 2.42, 1.55), (1.4, 0.1, 3.1), clay("frontdoor", (0.9, 0.2, 0.25), gloss=True), fd, 0.03, "frontdoor")
    sphere((3.15, 2.35, 1.5), 0.07, (1, 1, 1), clay("knob7", GOLD, gloss=True), fd, name="fknob")
    fr7 = clay("doorframe7", (0.98, 0.96, 0.9), bump=0)
    for sx in (-0.75, 0.75):
        box((2.6 + sx, 2.4, 1.6), (0.12, 0.12, 3.2), fr7, bevel=0.02)
    box((2.6, 2.4, 3.18), (1.62, 0.12, 0.12), fr7, bevel=0.02)
    box((2.6, 2.445, 1.55), (1.4, 0.01, 3.1), clay("hallwall", (0.45, 0.75, 0.55), bump=0.03), bevel=0)
    h["fdoor"] = fd
    # back wall decoration: window with curtains, clock, picture, plant, shelf
    window((0.4, 2.42, 2.9), 1.6, 1.4, curtains=(0.3, 0.75, 0.45))
    h["clock"] = wall_clock((0.4, 2.42, 4.3), 0.3)
    picture((4.6, 2.44, 2.5), 0.9, 0.7, art_rgb=(0.95, 0.45, 0.2))
    plant((-0.95, 2.0, 0), 1.2)
    plant((5.0, 1.6, 0), 1.5)
    box((4.6, 2.2, 3.8), (1.4, 0.4, 0.06), clay("shelf7", (0.98, 0.96, 0.9), bump=0), bevel=0.01)
    for i, c in enumerate(((0.9, 0.3, 0.3), (0.2, 0.6, 0.9), (0.95, 0.8, 0.2))):
        box((4.1 + i * 0.25, 2.2, 4.05), (0.16, 0.3, 0.45), clay("book%d" % i, c, bump=0), bevel=0.01)
    area_light((0, -7, 3.5), (0, 1.5, 1.4), 380, (1.0, 0.95, 0.88), 7)
    area_light((4.5, -2, 4), (0, 1, 1.2), 140, (0.9, 0.95, 1.0), 3)
    area_light((-4.5, -2, 4), (-3, 1.5, 1.2), 120, (1.0, 0.85, 0.95), 3)
    return h


# ------------------------------------------------------------ props ---
def heart(loc, s=1.0, rgb=PINK, parent=None, name="heart", glow=2.5):
    """Puffy heart facing -y. Origin at its centre."""
    x, y, z = loc
    g = empty(loc, name, parent)
    m = emit("heart%s" % (rgb,), rgb, glow) if glow else clay("heartc", rgb, gloss=True)
    for sx in (-1, 1):
        sphere((x + sx * 0.11 * s, y, z + 0.06 * s), 0.14 * s, (1, 0.6, 1), m, g, seg=16, name="hlobe")
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.25 * s, radius2=0.0, depth=0.3 * s,
                                    location=(x, y, z - 0.1 * s), rotation=(R(180), 0, 0))
    c = bpy.context.object
    c.scale = (1, 0.55, 1)
    c.data.materials.append(m)
    for p in c.data.polygons:
        p.use_smooth = True
    _parent_keep(c, g)
    return g


def shoebox(loc, s=1.0, parent=None):
    """Battered shoebox, receipts sticking out. Returns (group, lid)."""
    x, y, z = loc
    g = empty(loc, "shoebox", parent)
    cm = clay("cardboard", (0.75, 0.55, 0.32), bump=0.1)
    box((x, y, z + 0.15 * s), (0.7 * s, 0.4 * s, 0.3 * s), cm, g, 0.02, "sbox")
    for i in range(7):
        box((x - 0.25 * s + i * 0.08 * s, y + (-0.08 + 0.05 * (i % 3)) * s, z + 0.33 * s), (0.06 * s, 0.002 + 0.01 * s,
            0.18 * s), clay("receipt", (0.98, 0.98, 0.95), bump=0), g, 0.0, "rc").rotation_euler[1] = R(-12 + i * 5)
    lid = empty((x, y + 0.2 * s, z + 0.3 * s), "sblid", g)
    box((x, y, z + 0.32 * s), (0.74 * s, 0.44 * s, 0.06 * s), clay("cardlid", (0.95, 0.4, 0.2), bump=0.05), lid, 0.02,
        "sblidbox")
    sign_text("SCHUHE 42", (x, y - 0.225 * s, z + 0.15 * s), 0.06 * s, (0.15, 0.1, 0.05), parent=g)
    return g, lid


def receipts_burst(center, f0, n=26, seed=2, spread=1.6, up=2.2):
    """Paper receipts flying up out of the box and fluttering down."""
    from mathutils import Vector
    rnd = random.Random(seed)
    m = clay("receipt", (0.98, 0.98, 0.95), bump=0)
    for i in range(n):
        p = box(tuple(center), (0.12, 0.004, 0.22), m, None, 0.0, "rflying")
        end = Vector(center) + Vector((rnd.uniform(-spread, spread), rnd.uniform(-0.8, 0.4), rnd.uniform(0.6, up)))
        land = end + Vector((rnd.uniform(-0.4, 0.4), 0, -rnd.uniform(0.6, 1.2)))
        d = rnd.randint(0, 4)
        p.scale = (0, 0, 0)
        p.keyframe_insert("scale", frame=1)
        p.keyframe_insert("scale", frame=f0 + d - 1)
        p.scale = (1, 1, 1)
        p.keyframe_insert("scale", frame=f0 + d)
        for f, loc in ((f0 + d, center), (f0 + d + 9, end), (f0 + d + 50, land)):
            p.location = loc
            p.keyframe_insert("location", frame=f)
        for f, r in ((f0 + d, (0, 0, 0)), (f0 + d + 50, (rnd.uniform(-6, 6), rnd.uniform(-6, 6), rnd.uniform(-3, 3)))):
            p.rotation_euler = r
            p.keyframe_insert("rotation_euler", frame=f)


def briefcase(loc, s=1.0, parent=None, rgb=(0.35, 0.2, 0.1), name="briefcase"):
    x, y, z = loc
    g = empty(loc, name, parent)
    box((x, y, z), (0.6 * s, 0.18 * s, 0.42 * s), clay(name + "m", rgb, gloss=True), g, 0.03, "bcase")
    torus((x, y, z + 0.24 * s), 0.09 * s, 0.02 * s, clay("handle7", (0.1, 0.08, 0.06), bump=0), g, rot=(R(90), 0, 0),
          half=True, name="bhandle")
    for sx in (-0.18, 0.18):
        box((x + sx * s, y - 0.095 * s, z + 0.15 * s), (0.06 * s, 0.01, 0.05 * s), clay("clasp", GOLD, gloss=True), g,
            0.005, "clasp")
    return g


def big_stamp(loc, s=1.0, parent=None):
    """Giant rubber stamp: wooden knob + handle, red rubber block. Origin at the bottom of the block."""
    x, y, z = loc
    g = empty(loc, "bigstamp", parent)
    box((x, y, z + 0.08 * s), (0.5 * s, 0.32 * s, 0.16 * s), clay("stampbase", (0.55, 0.32, 0.15), bump=0.05), g, 0.02)
    box((x, y, z + 0.015 * s), (0.48 * s, 0.3 * s, 0.03 * s), clay("stamprub", (0.85, 0.1, 0.15), bump=0), g, 0.005)
    cyl((x, y, z + 0.32 * s), 0.07 * s, 0.32 * s, clay("stamphandle", (0.6, 0.38, 0.18), bump=0.05), g, verts=20)
    sphere((x, y, z + 0.52 * s), 0.13 * s, (1, 1, 0.85), clay("stampknob", (0.85, 0.15, 0.2), gloss=True), g)
    return g


def paper_stack(loc, n=6, s=1.0, parent=None, seed=1):
    x, y, z = loc
    g = empty(loc, "papers", parent)
    rnd = random.Random(seed)
    for i in range(n):
        box((x + rnd.uniform(-0.03, 0.03), y + rnd.uniform(-0.03, 0.03), z + 0.01 + i * 0.018 * s),
            (0.42 * s, 0.6 * s, 0.012 * s), clay("paper7", (0.98, 0.98, 0.96), bump=0), g, 0.0,
            "paper").rotation_euler[2] = R(rnd.uniform(-6, 6))
    return g


def mini_discoball(loc, s=1.0, parent=None):
    b = sphere(loc, 0.28 * s, (1, 1, 1), E6._metal("discoball", (0.9, 0.9, 0.95), 0.05), parent, seg=14,
               name="minidisco")
    for poly in b.data.polygons:
        poly.use_smooth = False
    return b
