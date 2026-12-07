"""EP08 sets: Opa's Kleingarten at golden hour (Laube, fence, gnome, fairy lights, his very suspicious 'TOMATEN'),
and a bright HR office (desk, cookie plate, small desk plant, giant Gummibaum in the corner Opa hides in).
Same clay look and scale as sets_ep07 (characters ~2.5 units tall, facing -y). Generic, no real brands."""
import math
import random

import bpy

from claylib import clay, emit, sphere, box, cyl, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, planks, tiles, plane, area_light, point_light, wall_clock, window, picture

R = math.radians
LEAF = (0.22, 0.62, 0.22)


# ------------------------------------------------------------ props ---
def hemp_plant(loc, s=1.0, parent=None, seed=1, name="tomate", pot=None):
    """Opa's 'tomato': a bushy plant with unmistakable seven-finger leaves. Optional clay pot (rgb)."""
    x, y, z = loc
    g = empty(loc, name, parent)
    rnd = random.Random(seed)
    leaf = clay("hempleaf", LEAF, bump=0.05)
    stem = clay("hempstem", (0.3, 0.5, 0.2), bump=0.02)
    if pot:
        cyl((x, y, z + 0.25 * s), 0.3 * s, 0.5 * s, clay("pot%s" % (pot,), pot, gloss=True), g, verts=24, bevel=0.03)
        z += 0.5 * s
    top = z + 1.5 * s
    capsule((x, y, z), (x, y, top), 0.04 * s, stem, g, "hstem")
    for k in range(7):
        hz = z + (0.35 + 0.17 * k) * s
        size = (1.0 - 0.1 * k) * s
        for side in range(2):
            a = R(rnd.uniform(0, 360)) if side == 0 else None
            a = R(90 * k + side * 180 + rnd.uniform(-20, 20))
            cx, cy = x + math.cos(a) * 0.32 * size, y + math.sin(a) * 0.32 * size
            capsule((x, y, hz), (cx, cy, hz + 0.05 * s), 0.015 * s, stem, g, "hpetiole")
            _leaf((cx, cy, hz + 0.05 * s), a, size * 0.9, leaf, g)
    _leaf((x, y, top + 0.05 * s), R(rnd.uniform(0, 360)), 0.7 * s, leaf, g, up=True)
    return g


def _leaf(c, a, s, mat, parent, up=False):
    """Seven narrow fingers fanned out from point c, pointing away along angle a (or upward)."""
    x, y, z = c
    for i, spread in enumerate((-75, -50, -25, 0, 25, 50, 75)):
        ln = (0.42 - abs(spread) / 75 * 0.22) * s
        b = a + R(spread)
        if up:
            d = (math.cos(b) * 0.55, math.sin(b) * 0.55, 0.85)
        else:
            d = (math.cos(b), math.sin(b), 0.35 + 0.15 * math.cos(R(spread)))
        n = math.sqrt(sum(v * v for v in d))
        e = (x + d[0] / n * ln, y + d[1] / n * ln, z + d[2] / n * ln)
        o = capsule((x, y, z), e, 0.035 * s, mat, parent, "hfinger")
        o.scale = (1.0, 1.0, 1.0)


def gummibaum(loc, s=1.0, parent=None, seed=4):
    """Big office rubber plant: dark glossy oval leaves on a few stems, in a big white pot. Returns (group, leaves)."""
    x, y, z = loc
    g = empty(loc, "gummibaum", parent)
    rnd = random.Random(seed)
    cyl((x, y, z + 0.4 * s), 0.55 * s, 0.8 * s, clay("gpot", (0.96, 0.96, 0.95), gloss=True), g, verts=32, bevel=0.04)
    cyl((x, y, z + 0.79 * s), 0.5 * s, 0.03 * s, clay("soil", (0.3, 0.2, 0.12), bump=0.5), g, verts=32)
    lm = clay("gleaf", (0.1, 0.42, 0.18), gloss=True)
    st = clay("gstem", (0.35, 0.25, 0.15), bump=0.05)
    leaves = []
    for k in range(4):
        a = R(k * 90 + rnd.uniform(-20, 20))
        top = (x + math.cos(a) * 0.35 * s, y + math.sin(a) * 0.35 * s, z + (2.6 + 0.25 * k) * s)
        capsule((x, y, z + 0.8 * s), top, 0.05 * s, st, g, "gstem")
        for j in range(6):
            t = 0.35 + j * 0.13
            px = x + (top[0] - x) * t
            py = y + (top[1] - y) * t
            pz = z + 0.8 * s + (top[2] - z - 0.8 * s) * t
            b = a + R(rnd.uniform(-80, 80))
            lf = sphere((px + math.cos(b) * 0.35 * s, py + math.sin(b) * 0.35 * s, pz - 0.05 * s), 0.3 * s,
                        (1.0, 0.45, 0.08), lm, g, seg=20, name="gleaf")
            lf.rotation_euler = (R(rnd.uniform(-30, 30)), R(rnd.uniform(-35, 35)), b)
            leaves.append(lf)
    return g, leaves


def watering_can(loc, s=1.0, parent=None, rgb=(0.2, 0.55, 0.95)):
    """Clay watering can, spout towards +x. Origin at the handle (held)."""
    x, y, z = loc
    g = empty(loc, "giesskanne", parent)
    m = clay("can%s" % (rgb,), rgb, gloss=True)
    cyl((x, y, z - 0.25 * s), 0.2 * s, 0.35 * s, m, g, verts=24, bevel=0.03)
    capsule((x + 0.15 * s, y, z - 0.3 * s), (x + 0.55 * s, y, z - 0.05 * s), 0.035 * s, m, g, "spout")
    cyl((x + 0.57 * s, y, z - 0.04 * s), 0.06 * s, 0.04 * s, m, g, rot=(0, R(60), 0))
    capsule((x - 0.15 * s, y, z - 0.1 * s), (x + 0.05 * s, y, z + 0.02 * s), 0.025 * s, m, g, "canhandle")
    return g


def gnome(loc, s=1.0, rot_z=0.0):
    x, y, z = loc
    g = empty(loc, "zwerg")
    cyl((x, y, z + 0.2 * s), 0.17 * s, 0.4 * s, clay("gnomecoat", (0.2, 0.45, 0.9)), g, verts=20)
    sphere((x, y, z + 0.5 * s), 0.14 * s, (1, 1, 1), clay("gnomeskin", (0.95, 0.75, 0.62)), g)
    sphere((x, y - 0.06 * s, z + 0.42 * s), 0.13 * s, (1, 0.7, 1.2), clay("gnomebeard", (0.97, 0.97, 0.97)), g)
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.15 * s, depth=0.4 * s, location=(x, y, z + 0.78 * s))
    c = bpy.context.object
    c.data.materials.append(clay("gnomehat", (0.9, 0.12, 0.15), gloss=True))
    _parent_keep(c, g)
    g.rotation_euler[2] = rot_z
    return g


def fairy_lights(a, b, n=14, sag=0.35):
    cols = [(1.0, 0.75, 0.3), (1.0, 0.4, 0.6), (0.5, 0.85, 1.0), (0.7, 1.0, 0.4)]
    pts = []
    for i in range(n + 1):
        t = i / n
        p = [a[k] + (b[k] - a[k]) * t for k in range(3)]
        p[2] -= sag * 4 * t * (1 - t)
        pts.append(p)
    wire = clay("flwire", (0.1, 0.1, 0.1), bump=0)
    for i in range(n):
        capsule(tuple(pts[i]), tuple(pts[i + 1]), 0.008, wire, None, "flw")
        sphere(tuple(pts[i]), 0.06, (1, 1, 1.3), emit("fl%d" % (i % 4), cols[i % 4], 8), None, seg=10, name="bulb")


def cookie_plate(loc, n=6, parent=None):
    """White plate with chocolate-chip cookies. Returns (plate group, list of cookie objects)."""
    x, y, z = loc
    g = empty(loc, "kekse", parent)
    cyl((x, y, z + 0.015), 0.32, 0.03, clay("plate8", (0.98, 0.98, 0.97), gloss=True), g, verts=32, bevel=0.01)
    cm = clay("cookie", (0.85, 0.6, 0.32), bump=0.4)
    choc = clay("choc", (0.25, 0.13, 0.06), bump=0)
    cookies = []
    for i in range(n):
        a = i / n * 2 * math.pi
        r = 0.15 if i else 0.0
        cx, cy, cz = x + math.cos(a) * r, y + math.sin(a) * r, z + 0.05 + (0.03 if i == 0 else 0)
        c = cyl((cx, cy, cz), 0.09, 0.03, cm, g, verts=20, bevel=0.012, name="cookie")
        for k in range(3):
            sphere((cx + 0.04 * math.cos(k * 2.1), cy + 0.04 * math.sin(k * 2.1), cz + 0.016), 0.014, (1, 1, 0.6),
                   choc, c, seg=8, name="chip")
        cookies.append(c)
    return g, cookies


def desk_plant(loc, parent=None):
    """Small succulent-ish desk plant in a pink pot. Returns (group, leaves)."""
    x, y, z = loc
    g = empty(loc, "zimmerpflanze", parent)
    cyl((x, y, z + 0.11), 0.12, 0.22, clay("dpot", (1.0, 0.45, 0.6), gloss=True), g, verts=20, bevel=0.02)
    lm = clay("dleaf", (0.35, 0.75, 0.35), gloss=True)
    leaves = []
    for i in range(7):
        a = i / 7 * 2 * math.pi
        lf = capsule((x, y, z + 0.22), (x + math.cos(a) * 0.14, y + math.sin(a) * 0.14, z + 0.42 + 0.06 * (i % 2)),
                     0.04, lm, g, "dleaf")
        leaves.append(lf)
    return g, leaves


# ------------------------------------------------------------ garden ---
def kleingarten():
    """Opa's allotment at golden hour. Lawn, picket fence at the back (y=3.5), Laube (shed) 'LAUBE HEINZ' at x=-3,
    a bed of 'TOMATEN' at x=+2.2 with a sign, garden gnome, fairy lights, two deck chairs around the origin."""
    world_color((1.0, 0.75, 0.55), 0.55)
    h = {}
    plane((0, 0, 0), (30, 30), clay("lawn", (0.35, 0.72, 0.3), bump=0.6), name="lawn")
    box((0, 9, 3), (30, 0.2, 8), emit("sunsetsky", (1.0, 0.45, 0.4), 0.55), bevel=0)
    sphere((2.5, 8.8, 2.6), 0.9, (1, 0.1, 1), emit("sun8", (1.0, 0.85, 0.45), 6), seg=24)
    fence = clay("fence", (0.98, 0.96, 0.9), bump=0.03)
    for i in range(-14, 15):
        box((i * 0.45, 3.5, 0.55), (0.12, 0.06, 1.1), fence, bevel=0.02)
    for zz in (0.35, 0.85):
        box((0, 3.48, zz), (13, 0.05, 0.08), fence, bevel=0.01)
    for i in range(6):
        sphere((-6 + i * 2.6, 5.5, 0.9), 1.3, (1.3, 1.0, 1.0), clay("hedge", (0.2, 0.5, 0.25), bump=0.8), seg=20)
    # Laube
    lw = clay("laube", (0.25, 0.6, 0.9), bump=0.05)
    box((-3.4, 2.3, 1.4), (2.8, 2.0, 2.8), lw, bevel=0.04)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.3, depth=1.2, location=(-3.4, 2.3, 3.4), rotation=(0, 0, R(45)))
    roof = bpy.context.object
    roof.scale = (1.0, 0.8, 1)
    roof.data.materials.append(clay("roof8", (0.85, 0.25, 0.2), bump=0.1))
    box((-3.4, 1.28, 1.05), (0.9, 0.06, 2.0), clay("laubedoor", (0.98, 0.85, 0.3), gloss=True), bevel=0.02)
    box((-2.4, 1.28, 1.7), (0.6, 0.05, 0.5), clay("laubewin", (0.98, 0.98, 0.9), bump=0), bevel=0.02)
    box((-3.4, 1.25, 2.45), (1.6, 0.05, 0.35), clay("laubesign", (0.98, 0.96, 0.9), bump=0), bevel=0.02)
    sign_text("LAUBE HEINZ", (-3.4, 1.22, 2.4), 0.16, (0.15, 0.3, 0.6))
    # tomato bed
    box((2.3, 1.6, 0.12), (2.6, 1.4, 0.24), clay("bed", (0.4, 0.26, 0.14), bump=0.5), bevel=0.03)
    for i, (px, py) in enumerate(((1.5, 1.3), (2.3, 1.9), (3.1, 1.3), (1.7, 2.1), (2.9, 2.1))):
        hemp_plant((px, py, 0.24), 1.0 + 0.1 * (i % 2), seed=i + 2)
    capsule((1.2, 0.85, 0.0), (1.2, 0.85, 1.0), 0.03, clay("stick", (0.55, 0.38, 0.2)), None, "signstick")
    box((1.2, 0.83, 1.05), (0.8, 0.04, 0.32), clay("bedsign", (0.98, 0.96, 0.88), bump=0), bevel=0.02)
    sign_text("TOMATEN", (1.2, 0.8, 1.0), 0.14, (0.85, 0.15, 0.15))
    gnome((0.6, 1.5, 0.0), 1.2, R(-20))
    fairy_lights((-2.0, 1.3, 2.9), (4.5, 3.3, 2.6))
    # two deck chairs
    for x, col in ((-0.9, (0.95, 0.35, 0.3)), (0.9, (0.3, 0.55, 0.95))):
        fm = clay("dcframe", (0.6, 0.42, 0.25), bump=0.05)
        box((x, 0.1, 0.4), (0.75, 0.9, 0.06), clay("dc%s" % (col,), col, bump=0.05), bevel=0.02).rotation_euler[0] = R(-25)
        box((x, 0.55, 0.85), (0.75, 0.06, 0.9), clay("dc%s" % (col,), col, bump=0.05), bevel=0.02).rotation_euler[0] = R(20)
        for sx in (-0.38, 0.38):
            capsule((x + sx, -0.3, 0.0), (x + sx, 0.65, 1.2), 0.03, fm, None, "dcleg")
    sun = bpy.data.lights.new("sun8", 'SUN')
    sun.energy = 2.6
    sun.color = (1.0, 0.82, 0.6)
    so = bpy.data.objects.new("sun8", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (R(65), R(-20), R(200))
    area_light((0, -8, 4), (0, 1, 1.4), 350, (1.0, 0.88, 0.75), 7)
    area_light((-5, -2, 3), (0, 1, 1.2), 120, (1.0, 0.6, 0.8), 3)
    return h


# ------------------------------------------------------------ office ---
def buero():
    """HR office. Back wall y=2.75, desk centred at (0.4, 0.6) (top z=1.04) with laptop, cookie plate (handle 'kekse',
    'cookies'), desk plant ('pflanze', 'pleaves'). Chefin sits at (1.75, 0.6), du at (-0.95, 0.6).
    Giant Gummibaum in the left corner at (-2.6, 1.6) (handle 'gummibaum', 'gleaves'). Returns handles."""
    world_color((0.85, 0.95, 1.0), 0.35)
    h = {}
    plane((0, 0, 0), (24, 24), tiles("carpet8", (0.95, 0.55, 0.25), mortar=(0.9, 0.5, 0.22), scale=0.4, rough=0.8),
          name="carpet")
    wall = clay("officewall", (0.3, 0.78, 0.82), bump=0.03)
    box((0, 2.75, 3.0), (16, 0.2, 6), wall, bevel=0, name="officeback")
    for sx in (-5.0, 5.0):
        box((sx, -1.0, 3.0), (0.2, 8, 6), wall, bevel=0)
    window((2.6, 2.62, 2.8), 2.0, 1.6, sky=(0.5, 0.78, 1.0), curtains=(0.98, 0.85, 0.3))
    for i, (bx, bh) in enumerate(((1.9, 0.9), (2.3, 1.3), (2.8, 0.7), (3.25, 1.1))):   # skyline in the window
        box((bx, 2.66, 2.0 + bh / 2), (0.35, 0.02, bh), clay("bldg%d" % (i % 2), (0.3, 0.4, 0.6) if i % 2 else
            (0.45, 0.55, 0.75), bump=0), bevel=0)
    # poster
    box((-0.5, 2.63, 3.4), (1.4, 0.04, 1.9), clay("poster8", (0.98, 0.95, 0.85), bump=0), bevel=0.02)
    sphere((-0.5, 2.58, 3.65), 0.32, (0.45, 0.3, 1.2), clay("rocket", (0.9, 0.2, 0.25), gloss=True))
    sign_text("TEAMWORK", (-0.5, 2.6, 2.95), 0.17, (0.15, 0.25, 0.6))
    sign_text("MACHT DEN TRAUM WAHR", (-0.5, 2.6, 2.72), 0.07, (0.2, 0.2, 0.2))
    h["clock"] = wall_clock((1.0, 2.63, 4.6), 0.3)
    # desk (du sits at x=-0.95 facing +x, the Chefin at x=1.75 facing -x, as in the EP07 kitchen)
    top = clay("desk8", (0.98, 0.98, 0.97), gloss=True)
    box((0.4, 0.6, 1.0), (2.0, 1.1, 0.08), top, bevel=0.03, name="desktop")
    box((0.4, 0.06, 0.5), (1.9, 0.05, 0.95), clay("deskfront", (0.95, 0.4, 0.55), gloss=True), bevel=0.02)
    for sx in (-0.55, 1.35):
        box((sx, 0.6, 0.5), (0.06, 1.0, 1.0), top, bevel=0.01)
    # laptop on the Chefin's side, screen facing her
    box((1.0, 0.7, 1.06), (0.42, 0.6, 0.03), clay("laptop", (0.75, 0.77, 0.8), gloss=True), bevel=0.01)
    lid = box((0.8, 0.7, 1.27), (0.03, 0.6, 0.42), clay("laptop", (0.75, 0.77, 0.8), gloss=True), bevel=0.01)
    lid.rotation_euler[1] = R(12)
    sphere((0.77, 0.7, 1.3), 0.05, (0.3, 1, 1), clay("logo8", (0.98, 0.98, 0.98), bump=0))
    # name plate, mug, cookies, desk plant
    box((0.6, 0.22, 1.09), (0.62, 0.1, 0.12), clay("nameplate", (0.95, 0.75, 0.3), gloss=True), bevel=0.02)
    sign_text("PERSONAL", (0.6, 0.16, 1.07), 0.065, (0.15, 0.15, 0.15))
    cyl((1.25, 1.0, 1.14), 0.09, 0.2, clay("mug8", (0.95, 0.3, 0.45), gloss=True))
    h["kekse"], h["cookies"] = cookie_plate((0.05, 0.45, 1.04))
    h["pflanze"], h["pleaves"] = desk_plant((-0.15, 0.95, 1.04))
    # chairs: Chefin (right), du (left)
    ch = clay("officechair", (0.2, 0.22, 0.28), gloss=True)
    box((1.75, 0.6, 0.45), (0.75, 0.75, 0.12), ch, bevel=0.05)
    box((2.12, 0.6, 1.05), (0.1, 0.75, 1.0), ch, bevel=0.06)
    cyl((1.75, 0.6, 0.2), 0.05, 0.4, ch)
    gc = clay("guestchair", (0.98, 0.8, 0.2), gloss=True)
    box((-0.95, 0.6, 0.45), (0.7, 0.7, 0.1), gc, bevel=0.05)
    box((-1.32, 0.6, 0.95), (0.08, 0.7, 0.8), gc, bevel=0.05)
    for dx in (-0.28, 0.28):
        for dy in (-0.28, 0.28):
            cyl((-0.95 + dx, 0.6 + dy, 0.22), 0.03, 0.44, clay("chairleg8", (0.3, 0.3, 0.32)))
    # the Gummibaum (Opa hides in it)
    h["gummibaum"], h["gleaves"] = gummibaum((-2.6, 1.6, 0.0), 1.25)
    # shelf with folders on the right
    import sets2
    sets2.shelf_with_folders((4.0, 2.3, 0.0), w=1.6, rows=3)
    for x in (-1.5, 1.8):
        box((x, 0.6, 5.95), (1.6, 0.8, 0.08), emit("offlamp", (1.0, 0.99, 0.96), 4), bevel=0.01)
        point_light((x, 0.6, 5.6), 150, (1.0, 0.97, 0.92), 0.6)
    area_light((0, -7, 3.5), (0, 1.5, 1.4), 360, (1.0, 0.95, 0.9), 7)
    area_light((4.5, -2, 4), (0, 1, 1.2), 140, (0.9, 0.95, 1.0), 3)
    area_light((-4.5, -2, 4), (-2, 1.5, 1.2), 120, (1.0, 0.85, 0.9), 3)
    return h
