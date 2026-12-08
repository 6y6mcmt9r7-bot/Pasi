"""EP09 sets: the 'JGA' club (the EP06 club re-dressed) and a bright wedding chapel (stained-glass windows, flower arch,
red carpet, pews with bows, a giant three-tier Hochzeitstorte Opa bursts out of, the Rednerpult).
Same clay look and scale as sets_ep08 (characters ~2.5 units tall, facing -y). Generic, no real brands."""
import math
import random

import bpy

from claylib import clay, emit, sphere, box, cyl, torus, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, planks, tiles, plane, area_light, point_light
import sets_ep06 as E6

R = math.radians
GOLD = (0.95, 0.72, 0.2)
PINK = (1.0, 0.45, 0.65)
FLOWERS = [(1.0, 0.45, 0.65), (0.98, 0.98, 0.96), (1.0, 0.75, 0.3), (0.85, 0.35, 0.85), (1.0, 0.3, 0.35)]


# ------------------------------------------------------------ club ---
def jga():
    """The EP06 club as the bachelor party: 'JGA KEVIN' neon sign, disco ball, lasers."""
    h = E6.rave()
    for o in bpy.data.objects:
        if o.type == 'FONT' and o.data.body == "RAVE":
            o.data.body = "JGA KEVIN"
            o.data.size = 0.95
            o.location.z = 3.7
    return h


# ------------------------------------------------------------ props ---
def flower(loc, s=1.0, rgb=PINK, parent=None):
    x, y, z = loc
    m = clay("flower%s" % (rgb,), rgb, gloss=True)
    g = empty(loc, "flower", parent)
    for k in range(5):
        a = k / 5 * 2 * math.pi
        sphere((x + math.cos(a) * 0.07 * s, y, z + math.sin(a) * 0.07 * s), 0.065 * s, (1, 0.5, 1), m, g, seg=10)
    sphere((x, y - 0.02, z), 0.05 * s, (1, 0.6, 1), clay("flowermid", (1.0, 0.85, 0.2)), g, seg=10)
    return g


def torte(loc, s=1.0):
    """Three-tier wedding cake with pink roses and a top tier that can fly off (handle 'deckel').
    The middle is hollow enough for Opa to burst out (the tiers are separate groups). Returns handles."""
    x, y, z = loc
    h = {}
    g = empty(loc, "torte")
    icing = clay("icing", (0.99, 0.97, 0.94), rough=0.35, bump=0.05)
    pinkic = clay("pinkicing", (1.0, 0.6, 0.75), gloss=True)
    box((x, y, z + 0.45 * s), (1.6 * s, 1.2 * s, 0.9 * s), clay("caketable", (0.98, 0.96, 0.9), bump=0), g, 0.04)
    tiers = []
    for i, (r, hgt) in enumerate(((0.75, 0.55), (0.55, 0.5), (0.36, 0.45))):
        zz = z + 0.9 * s + sum((0.55, 0.5, 0.45)[:i]) * s
        tg = empty((x, y, zz), "tier%d" % i, g)
        cyl((x, y, zz + hgt * s / 2), r * s, hgt * s, icing, tg, verts=40, bevel=0.04)
        torus((x, y, zz + hgt * s - 0.02), r * s, 0.04 * s, pinkic, tg, name="drip")
        for k in range(8):
            a = k / 8 * 2 * math.pi + i
            flower((x + math.cos(a) * r * s * 1.01, y + math.sin(a) * r * s * 1.01, zz + hgt * s * 0.45), 0.8 * s,
                   FLOWERS[k % 5], tg)
        tiers.append(tg)
    h["tiers"] = tiers
    top = z + 0.9 * s + 1.5 * s
    deckel = empty((x, y, top), "deckel", tiers[2])
    for sx in (-0.12, 0.12):    # bride + groom figurines
        cyl((x + sx * s, y, top + 0.15 * s), 0.06 * s, 0.3 * s,
            clay("fig%d" % (sx > 0), (0.98, 0.98, 0.98) if sx < 0 else (0.1, 0.1, 0.12)), deckel, verts=16)
        sphere((x + sx * s, y, top + 0.36 * s), 0.07 * s, (1, 1, 1), clay("figskin", (0.95, 0.78, 0.65)), deckel)
    h["deckel"] = deckel
    h["top"] = (x, y, top)
    return h


def lectern(loc, s=1.0):
    x, y, z = loc
    g = empty(loc, "pult")
    wood = clay("pultwood", (0.6, 0.38, 0.2), bump=0.05)
    box((x, y, z + 0.55 * s), (0.6 * s, 0.4 * s, 1.1 * s), wood, g, 0.03)
    box((x, y - 0.05, z + 1.18 * s), (0.75 * s, 0.5 * s, 0.08 * s), wood, g, 0.02).rotation_euler[0] = R(-15)
    box((x, y - 0.06, z + 1.24 * s), (0.5 * s, 0.35 * s, 0.02 * s), clay("speechpaper", (0.99, 0.99, 0.97), bump=0),
        g, 0.0).rotation_euler[0] = R(-15)
    capsule((x + 0.15 * s, y - 0.1, z + 1.2 * s), (x + 0.05 * s, y - 0.3, z + 1.55 * s), 0.015 * s,
            clay("micstand", (0.15, 0.15, 0.17), bump=0), g, "mic")
    sphere((x + 0.05 * s, y - 0.32, z + 1.6 * s), 0.05 * s, (1, 1, 1.3), clay("mic", (0.2, 0.2, 0.22), gloss=True), g)
    return g


def headphones(head_obj, hw, name="opa_phones"):
    from mathutils import Vector
    band = torus(tuple(hw + Vector((0, 0.0, 0.05))), 0.7, 0.05, clay("phoneband", (0.12, 0.12, 0.14), gloss=True),
                 None, rot=(0, R(90), 0), half=True, name=name + "band")
    cups = []
    for sx in (-0.7, 0.7):
        cups.append(cyl(tuple(hw + Vector((sx, 0.0, 0.05))), 0.2, 0.14, clay("phonecup", (1.0, 0.25, 0.4), gloss=True),
                        None, rot=(0, R(90), 0), name=name + "cup"))
    for o in [band] + cups:
        _parent_keep(o, head_obj)
    return [band] + cups


def bowtie(c, rgb=(0.9, 0.12, 0.2), name="fliege"):
    """Bow tie at the collar (built in body coords; call with the root at the origin)."""
    ty = -0.41 * 1.1
    m = clay(name, rgb, gloss=True)
    g = empty((0, ty - 0.1, c.bz + 0.95), name, c.body)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.12, depth=0.22,
                                        location=(sx * 0.11, ty - 0.1, c.bz + 0.95), rotation=(0, R(-90 * sx), 0))
        o = bpy.context.object
        o.scale = (1, 0.5, 1)
        o.data.materials.append(m)
        _parent_keep(o, g)
    sphere((0, ty - 0.13, c.bz + 0.95), 0.06, (1, 0.7, 1), m, g)
    return g


def vinyl(loc, s=1.0, parent=None):
    x, y, z = loc
    g = empty(loc, "vinyl", parent)
    cyl((x, y, z), 0.35 * s, 0.02 * s, clay("vinyl", (0.05, 0.05, 0.06), gloss=True), g, rot=(R(90), 0, 0), verts=40)
    cyl((x, y - 0.012, z), 0.12 * s, 0.01 * s, clay("vinyllabel", (1.0, 0.8, 0.2), bump=0), g, rot=(R(90), 0, 0))
    return g


# ------------------------------------------------------------ chapel ---
def kirche():
    """Wedding chapel. Back wall y=3.2 with three stained-glass windows, flower arch over the altar at (0, 2.4),
    red carpet down the aisle, pews from y=-1 forward on both sides, the Torte at (-3.0, 0.6) (handles 'torte'),
    the lectern at (2.6, 0.4) ('pult'). Couple stands at (-0.7, 1.4) / (0.7, 1.4), the Pfarrer at (0, 2.2).
    Returns handles."""
    world_color((1.0, 0.9, 0.85), 0.35)
    h = {}
    plane((0, 0, 0), (24, 24), planks("chapelfloor", (0.8, 0.6, 0.4), scale=0.6), name="chapelfloor")
    wall = clay("chapelwall", (1.0, 0.82, 0.62), bump=0.03)
    box((0, 3.3, 3.5), (16, 0.2, 7), wall, bevel=0, name="chapelback")
    for sx in (-5.2, 5.2):
        box((sx, -1.0, 3.5), (0.2, 10, 7), wall, bevel=0)
    box((0, 3.18, 0.5), (16, 0.05, 1.0), clay("chapeldado", (0.55, 0.35, 0.85), bump=0.02), bevel=0)
    # stained glass: arched coloured panes
    cols = [(1.0, 0.25, 0.3), (0.2, 0.5, 1.0), (1.0, 0.8, 0.15), (0.3, 0.85, 0.4), (0.8, 0.3, 0.95)]
    for wx in (-2.8, 0.0, 2.8):
        for i in range(3):
            for j in range(4):
                box((wx - 0.42 + i * 0.42, 3.17, 2.4 + j * 0.42), (0.38, 0.03, 0.38),
                    emit("glass%d" % ((i + j + int(wx)) % 5), cols[(i + j + int(wx)) % 5], 2.0), bevel=0.0)
        sphere((wx, 3.17, 4.1), 0.64, (1, 0.05, 0.55), emit("glassarch", (1.0, 0.6, 0.2), 2.0), seg=24)
        box((wx, 3.15, 3.0), (1.36, 0.02, 1.8), clay("leading", (0.15, 0.12, 0.1), bump=0), bevel=0)
    # flower arch
    arch = clay("archwhite", (0.98, 0.97, 0.95), bump=0.02)
    for sx in (-1.3, 1.3):
        capsule((sx, 2.6, 0.0), (sx, 2.6, 2.8), 0.06, arch, None, "archpost")
    torus((0, 2.6, 2.8), 1.3, 0.06, arch, None, rot=(R(90), 0, 0), half=True, name="archtop")
    rnd = random.Random(3)
    for k in range(34):
        a = R(rnd.uniform(-5, 185))
        r = 1.3 + rnd.uniform(-0.1, 0.1)
        flower((math.cos(a) * r, 2.5, 2.8 + math.sin(a) * r), rnd.uniform(1.3, 1.9), FLOWERS[k % 5])
    for sx in (-1.3, 1.3):
        for k in range(6):
            flower((sx + rnd.uniform(-0.1, 0.1), 2.5, 0.4 + k * 0.42), 1.5, FLOWERS[(k + 2) % 5])
    # altar table
    box((0, 2.95, 0.5), (1.8, 0.5, 1.0), clay("altar", (0.98, 0.97, 0.95), bump=0.02), bevel=0.03)
    box((0, 2.68, 0.75), (0.6, 0.03, 0.9), clay("altarcloth", (0.85, 0.2, 0.3), bump=0), bevel=0.0)
    for sx in (-0.7, 0.7):
        cyl((sx, 2.95, 1.35), 0.06, 0.7, clay("candle", (0.99, 0.97, 0.9), bump=0))
        sphere((sx, 2.95, 1.75), 0.06, (1, 1, 1.8), emit("flame", (1.0, 0.7, 0.2), 10))
        point_light((sx, 2.8, 1.8), 15, (1.0, 0.7, 0.3), 0.1)
    box((0, 3.18, 5.2), (3.6, 0.05, 0.6), clay("namesign", (0.98, 0.95, 0.88), bump=0), bevel=0.03)
    sign_text("JENNY & KEVIN", (0, 3.14, 5.1), 0.32, (0.85, 0.2, 0.4))
    # carpet + pews
    box((0, -1.5, 0.01), (1.4, 10, 0.02), clay("carpet9", (0.85, 0.12, 0.2), bump=0.2), bevel=0)
    # no pews (they block the camera); tall flower stands line the aisle instead, further back
    for side in (-1, 1):
        for k in range(2):
            x, y = side * 2.0, -1.6 - k * 1.8
            cyl((x, y, 0.5), 0.08, 1.0, clay("standgold", (0.95, 0.75, 0.3), gloss=True), verts=16)
            for q in range(7):
                a = q / 7 * 2 * math.pi
                flower((x + math.cos(a) * 0.18, y - 0.1, 1.15 + math.sin(a) * 0.18), 1.6, FLOWERS[(q + k) % 5])
    h["torte"] = torte((-3.0, 0.6, 0.0))
    h["pult"] = lectern((2.6, 0.4, 0.0))
    for x in (-2.0, 2.0):
        box((x, 0.0, 6.95), (1.6, 0.8, 0.08), emit("chapellamp", (1.0, 0.97, 0.9), 4), bevel=0.01)
        point_light((x, 0.0, 6.6), 170, (1.0, 0.95, 0.85), 0.6)
    area_light((0, -7, 3.5), (0, 1.5, 1.4), 380, (1.0, 0.95, 0.88), 7)
    area_light((4.5, -2, 4), (0, 1, 1.2), 140, (1.0, 0.85, 0.95), 3)
    area_light((-4.5, -2, 4), (-3, 1.5, 1.2), 140, (0.9, 0.9, 1.0), 3)
    return h
