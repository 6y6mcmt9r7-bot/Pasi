"""EP14 set: an indoor public pool ('Hallenbad') in the clay look. Turquoise water (opaque, glossy, ripples), white
rounded pool rim, red/white lane ropes, light tiled deck, big windows on the back wall, a ten-metre diving tower on the
back deck (platform over the deep end, ladder on its back), a 3 m board, the lifeguard's high chair on the left deck,
a bench and a basket of pool noodles. Props: the little 'K' bag, Schwimmfluegel, flower swim caps, splashes, ripples,
the '10' score card. Pool: x -5.5..5.5, y 0..11, water surface at WATER_Z. People standing in the water: root z IN_Z.
"""
import math
import random

import bpy
from mathutils import Vector

from claylib import clay, emit, sphere, box, cyl, torus, capsule, empty, world_color, keys, _parent_keep
from sets2 import sign_text, plane, area_light, tiles

R = math.radians
WATER_Z = -0.12
IN_Z = -1.22                 # root height of somebody standing chest-deep in the pool
POOL_X, POOL_Y = 5.5, 11.0   # half width, length (y from 0)
TOWER = Vector((3.4, 11.85, 7.18))   # centre of the ten-metre platform's top surface
TOWER_EDGE_Y = 10.1          # front edge of the platform (over the water)
LADDER_Y = 13.68
CHAIR = Vector((-7.2, 2.0, 2.25))    # lifeguard seat top
NOODLE_COLS = [(1.0, 0.3, 0.6), (0.2, 0.85, 0.4), (1.0, 0.8, 0.1), (0.3, 0.6, 1.0), (1.0, 0.45, 0.1)]


def water_mat():
    m = bpy.data.materials.new("poolwater")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.06, 0.58, 0.85, 1)
    p.inputs["Roughness"].default_value = 0.06
    p.inputs["Emission Color"].default_value = (0.05, 0.45, 0.65, 1)
    p.inputs["Emission Strength"].default_value = 0.35
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 2.2
    n.inputs["Detail"].default_value = 3.0
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.35
    b.inputs["Distance"].default_value = 0.1
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])
    return m


# ------------------------------------------------------------ props ---
def k_bag(loc, parent=None, name="kbag"):
    """Tiny zip bag with white powder and a big 'K'."""
    x, y, z = loc
    g = empty(loc, name, parent)
    box((x, y, z), (0.26, 0.03, 0.3), clay("kbagclear", (0.85, 0.9, 0.95), gloss=True), g, 0.03, "kbag_b")
    box((x, y - 0.005, z - 0.05), (0.22, 0.035, 0.16), clay("kpowder", (0.99, 0.99, 0.99), bump=0.3), g, 0.04,
        "kbag_p")
    box((x, y, z + 0.14), (0.26, 0.04, 0.03), clay("kzip", (0.9, 0.2, 0.2), bump=0), g, 0.01, "kbag_z")
    sign_text("K", (x, y - 0.03, z - 0.09), 0.16, (0.9, 0.1, 0.1), parent=g)
    return g


def noodle_basket(x, y):
    box((x, y, 0.35), (0.9, 0.9, 0.7), clay("noodlebasket", (0.3, 0.32, 0.36), bump=0.1), bevel=0.05)
    rnd = random.Random(4)
    for i in range(7):
        c = NOODLE_COLS[i % 5]
        cyl((x + rnd.uniform(-0.28, 0.28), y + rnd.uniform(-0.28, 0.28), 1.2), 0.1, 1.9,
            clay("noodle%d" % (i % 5), c, bump=0.05), rot=(rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), 0),
            verts=16, name="noodle")


def lifeguard_chair():
    x, y, z = CHAIR
    w = clay("chairwhite", (0.96, 0.96, 0.97), bump=0.02)
    for sx in (-0.45, 0.45):
        for sy in (-0.45, 0.45):
            capsule((x + sx * 1.3, y + sy * 1.3, 0.0), (x + sx, y + sy, z - 0.1), 0.06, w, None, "chairleg")
    for k in range(5):
        zz = 0.4 + k * 0.4
        capsule((x - 0.6 + k * 0.03, y - 0.62, zz), (x + 0.6 - k * 0.03, y - 0.62, zz), 0.04, w, None, "rung")
    box((x, y, z - 0.07), (1.0, 1.0, 0.14), clay("chairseat", (0.95, 0.2, 0.15), bump=0.05), bevel=0.05,
        name="chairseat")
    box((x, y + 0.48, z + 0.55), (1.0, 0.1, 1.0), w, bevel=0.05, name="chairback")
    box((x, y + 0.42, z + 0.78), (0.9, 0.04, 0.3), clay("chairsign", (0.95, 0.2, 0.15), bump=0), bevel=0.02)
    # parasol
    capsule((x + 0.45, y + 0.5, z), (x + 0.45, y + 0.5, z + 2.4), 0.04, w, None, "parapole")
    for i in range(8):
        a = i * 45
        lf = sphere((x + 0.45 + 0.6 * math.cos(R(a)), y + 0.5 + 0.6 * math.sin(R(a)), z + 2.3), 0.62,
                    (1.0, 0.55, 0.12), clay("parasol%d" % (i % 2), (0.95, 0.2, 0.15) if i % 2 else (0.98, 0.98, 0.98),
                                           bump=0), name="parasol")
        lf.rotation_euler = (0, R(-12), R(a))


def tower():
    """Ten-metre tower on the back deck: concrete column, blue platform reaching over the deep end, railings,
    '10 m' sign, ladder on the back face."""
    tx, ty, tz = TOWER
    con = clay("concrete", (0.86, 0.86, 0.84), bump=0.15)
    box((tx, 13.0, tz / 2), (1.2, 1.2, tz), con, bevel=0.05, name="towercol")
    plat = box((tx, ty, tz - 0.13), (1.8, 2 * (ty - TOWER_EDGE_Y), 0.26), clay("platform", (0.15, 0.45, 0.85), bump=0.08),
               bevel=0.04, name="platform")
    box((tx, TOWER_EDGE_Y + 0.05, tz - 0.05), (1.8, 0.1, 0.04), clay("platedge", (1.0, 0.85, 0.1), bump=0), bevel=0.01)
    rail = clay("rail", (0.85, 0.87, 0.9), rough=0.25)
    for sx in (-0.88, 0.88):
        capsule((tx + sx, 11.0, tz + 1.0), (tx + sx, 13.4, tz + 1.0), 0.04, rail, None, "rail")
        for yy in (11.0, 12.2, 13.4):
            capsule((tx + sx, yy, tz), (tx + sx, yy, tz + 1.0), 0.035, rail, None, "railpost")
    box((tx, TOWER_EDGE_Y - 0.01, tz - 0.13), (1.0, 0.03, 0.22), clay("tensign", (0.98, 0.98, 0.98), bump=0), bevel=0.02)
    sign_text("10 m", (tx, TOWER_EDGE_Y - 0.04, tz - 0.2), 0.2, (0.9, 0.1, 0.1))
    # ladder on the back
    for sx in (-0.38, 0.38):
        capsule((tx + sx, LADDER_Y, 0.0), (tx + sx, LADDER_Y, tz + 1.0), 0.045, rail, None, "ladderrail")
    for k in range(int(tz / 0.36)):
        zz = 0.35 + k * 0.36
        capsule((tx - 0.38, LADDER_Y, zz), (tx + 0.38, LADDER_Y, zz), 0.035, rail, None, "rung")
    # 3 m board (decoration)
    box((-2.8, 12.8, 1.5), (0.8, 0.8, 3.0), con, bevel=0.04)
    box((-2.8, 11.6, 3.05), (0.7, 3.2, 0.12), clay("board3", (0.15, 0.45, 0.85), bump=0.05), bevel=0.04)


def pool():
    """The whole hall. Returns handles."""
    world_color((0.85, 0.95, 1.0), 0.65)
    h = {}
    deck = tiles("deck", (0.9, 0.92, 0.93), scale=0.7)
    for loc, size in (((0, -7, -0.25), (26, 14, 0.5)), ((-9.25, 8, -0.25), (7.5, 16, 0.5)),
                      ((9.25, 8, -0.25), (7.5, 16, 0.5)), ((0, 13.75, -0.25), (11, 5.5, 0.5))):
        box(loc, size, deck, bevel=0, name="deck")
    # basin: tiled walls (only the strip above the water shows) + water
    blue = tiles("pooltile", (0.55, 0.8, 0.95), scale=0.5)
    for loc, size in (((0, 0.0, -0.8), (11, 0.1, 1.6)), ((0, POOL_Y, -0.8), (11, 0.1, 1.6)),
                      ((-POOL_X, 5.5, -0.8), (0.1, 11, 1.6)), ((POOL_X, 5.5, -0.8), (0.1, 11, 1.6))):
        box(loc, size, blue, bevel=0, name="basinwall")
    plane((0, POOL_Y / 2, WATER_Z), (2 * POOL_X, POOL_Y), water_mat(), name="water")
    rim = clay("rim", (0.98, 0.98, 0.97), bump=0.02)
    for loc, size in (((0, -0.05, 0.02), (11.6, 0.42, 0.14)), ((0, POOL_Y + 0.05, 0.02), (11.6, 0.42, 0.14)),
                      ((-POOL_X - 0.05, 5.5, 0.02), (0.42, 11.6, 0.14)), ((POOL_X + 0.05, 5.5, 0.02), (0.42, 11.6, 0.14))):
        box(loc, size, rim, bevel=0.06, name="rim")
    # lane ropes
    for lx in (-3.7, 3.7):
        for k in range(30):
            yy = 0.4 + k * 0.35
            sphere((lx, yy, WATER_Z + 0.02), 0.11, (1, 1.3, 0.8),
                   clay("lane%d" % (k % 2), (0.95, 0.15, 0.15) if (k // 3) % 2 else (0.98, 0.98, 0.98), gloss=True),
                   seg=10, name="lanebead")
    # walls with big windows
    wall = tiles("hallwall", (0.75, 0.9, 0.93), scale=0.9)
    box((0, 16.2, 5), (26, 0.3, 10), wall, bevel=0, name="backwall")
    for k in range(5):
        x = -8 + k * 4
        box((x, 16.0, 4.6), (3.4, 0.05, 4.2), emit("hallsky", (0.55, 0.82, 1.0), 1.4), bevel=0, name="window")
        box((x, 15.98, 4.6), (0.12, 0.08, 4.2), clay("winbar", (0.95, 0.95, 0.95), bump=0), bevel=0.01)
    for sx in (-12.5, 12.5):
        box((sx, 2, 5), (0.3, 30, 10), wall, bevel=0, name="sidewall")
    box((0, 2, 10.0), (26, 30, 0.3), clay("hallceil", (0.95, 0.97, 1.0), bump=0), bevel=0)
    for x in (-6, 0, 6):
        for y in (-2, 5, 12):
            box((x, y, 9.82), (2.4, 1.2, 0.05), emit("ceillight", (1.0, 0.97, 0.9), 2.5), bevel=0)
    # signs
    box((-4.5, 16.0, 7.9), (6.6, 0.1, 1.2), clay("signboard", (0.1, 0.35, 0.75), bump=0), bevel=0.06)
    sign_text("HALLENBAD", (-4.5, 15.9, 7.75), 0.75, (1, 1, 1))
    box((-9.2, 16.0, 2.6), (3.6, 0.08, 1.1), clay("signwhite", (0.98, 0.98, 0.98), bump=0), bevel=0.04)
    sign_text("SENIORENSCHWIMMEN", (-9.2, 15.92, 2.75), 0.26, (0.1, 0.3, 0.7))
    sign_text("DI 10-12 UHR", (-9.2, 15.92, 2.35), 0.24, (0.9, 0.2, 0.2))
    box((-12.3, -1.5, 2.6), (0.08, 3.4, 1.0), clay("signred", (0.9, 0.12, 0.12), bump=0), bevel=0.04)
    sign_text("NICHT VOM RAND SPRINGEN!", (-12.22, -1.5, 2.5), 0.2, (1, 1, 1), rot=(R(90), 0, R(-90)))
    tower()
    lifeguard_chair()
    noodle_basket(7.2, -1.2)
    # bench on the front deck
    bm = clay("bench", (0.85, 0.55, 0.3), bump=0.1)
    box((-3.2, -3.2, 0.5), (2.4, 0.6, 0.12), bm, bevel=0.04, name="bench")
    for sx in (-1.0, 1.0):
        box((-3.2 + sx, -3.2, 0.22), (0.12, 0.5, 0.45), clay("benchleg", (0.4, 0.4, 0.42), bump=0), bevel=0.02)
    # towels on the bench
    box((-3.8, -3.2, 0.6), (0.7, 0.5, 0.1), clay("towelpink", (1.0, 0.5, 0.7), bump=0.3), bevel=0.04)
    box((-2.7, -3.2, 0.6), (0.7, 0.5, 0.1), clay("towelyel", (1.0, 0.85, 0.3), bump=0.3), bevel=0.04)
    area_light((0, -9, 7), (0, 4, 1.0), 900, (1.0, 0.97, 0.92), 10)
    area_light((-8, 6, 7), (0, 5, 0), 300, (0.85, 0.95, 1.0), 6)
    area_light((8, 6, 7), (0, 5, 0), 300, (0.85, 0.95, 1.0), 6)
    area_light((3.4, 6, 9), (3.4, 12, 6), 260, (1.0, 0.95, 0.9), 4)
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT':
            ob.visible_camera = False
            ob.visible_glossy = False
    h["tower"] = TOWER
    return h


# ------------------------------------------------------------ fx ---
SPLASH_M = None


def _splash_mat():
    global SPLASH_M
    if SPLASH_M is None:
        SPLASH_M = clay("splash", (0.75, 0.93, 1.0), gloss=True)
    return SPLASH_M


def ripple(loc, f0, f1=None, r1=1.6, name="ripple"):
    """Expanding white ring on the water surface."""
    f1 = f1 or f0 + 22
    x, y = loc[0], loc[1]
    t = torus((x, y, WATER_Z + 0.01), 0.3, 0.035, clay("ripplew", (0.92, 0.98, 1.0), gloss=True), name=name)
    t.scale = (0.2, 0.2, 1)
    keys(t, "scale", [(1, (0.0, 0.0, 0.0)), (f0, (0.2, 0.2, 1)), (f1, (r1 / 0.3, r1 / 0.3, 0.3)),
                      (f1 + 1, (0, 0, 0))])
    return t


def splash(loc, f0, n=24, h=2.2, spread=1.4, seed=1, s=0.13, dur=18):
    """Droplets thrown up and out from loc (on the water), falling back; plus two ripples."""
    rnd = random.Random(seed)
    x, y = loc[0], loc[1]
    z0 = WATER_Z + 0.05
    for i in range(n):
        d = sphere((x, y, z0), s * rnd.uniform(0.6, 1.4), (1, 1, 1.25), _splash_mat(), seg=10, name="drop")
        a = rnd.uniform(0, 2 * math.pi)
        rr = spread * rnd.uniform(0.3, 1.0)
        hh = h * rnd.uniform(0.5, 1.0)
        dd = int(dur * rnd.uniform(0.8, 1.2))
        pts = []
        for k in range(5):
            u = k / 4
            pts.append((f0 + int(u * dd), (x + math.cos(a) * rr * u, y + math.sin(a) * rr * u * 0.7,
                                           z0 + 4 * hh * u * (1 - u))))
        keys(d, "location", pts)
        keys(d, "scale", [(1, (0, 0, 0)), (f0 - 1, (0, 0, 0)), (f0 + 1, (1, 1, 1)), (f0 + dd - 1, (1, 1, 1)),
                          (f0 + dd, (0, 0, 0))])
    ripple(loc, f0, f0 + 20, r1=spread * 1.2)
    ripple(loc, f0 + 6, f0 + 30, r1=spread * 1.8)


def column_splash(loc, f0, h=4.5, w=1.1, n=60, seed=5):
    """Huge cannonball splash: a white water column + a wide droplet crown."""
    x, y = loc[0], loc[1]
    col = sphere((x, y, WATER_Z), w, (1, 1, 1), _splash_mat(), seg=24, name="watercol")
    keys(col, "scale", [(1, (0, 0, 0)), (f0, (0.2, 0.2, 0.1)), (f0 + 5, (0.9, 0.9, h / w * 0.55)),
                        (f0 + 14, (0.7, 0.7, h / w * 0.45)), (f0 + 26, (0.4, 0.4, 0.05)), (f0 + 27, (0, 0, 0))])
    splash(loc, f0, n=n, h=h, spread=3.2, seed=seed, s=0.2, dur=26)


def schwimmfluegel(c):
    """Orange arm floats on both upper arms (children of the arm pivots, pivot-local placement)."""
    m = clay("fluegel", (1.0, 0.5, 0.05), gloss=True)
    out = []
    for side, piv in zip((-1, 1), c.arms):
        t = torus((0, 0, 0), 0.19, 0.11, m, name="fluegel")
        t.parent = piv
        t.matrix_parent_inverse.identity()
        t.location = (side * 0.06, -0.025, -0.26)
        out.append(t)
    return out


def flower_cap(c, base=(0.98, 0.98, 1.0), flowers=((1.0, 0.35, 0.6), (1.0, 0.85, 0.15), (0.65, 0.4, 1.0)), seed=3):
    """Rubber swim cap with big flowers, hides the hair (build at origin, parented to the head)."""
    for ob in list(c.head.children_recursive):
        if ob.name.startswith(("hairdome", "fringe", "side", "bun", "scrunchie", "curl", "tuft")):
            ob.hide_render = True
            ob.hide_viewport = True
    hz = c.hz
    rr = 0.72
    cap = sphere((0, 0.04, hz + 0.05), rr, (1.0, 1.0, 0.95), clay("swimcap%s" % (base,), base, gloss=True), None,
                 seg=40, name="swimcap")
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(cap.data)
    kill = [v for v in bm.verts if v.co.z < -0.1 * rr - 0.55 * v.co.y]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(cap.data)
    bm.free()
    cap.modifiers.new("solid", 'SOLIDIFY').thickness = 0.03
    _parent_keep(cap, c.head)
    rnd = random.Random(seed)
    placed = 0
    for i in range(40):
        if placed >= 9:
            break
        th = rnd.uniform(0, 2 * math.pi)
        ph = rnd.uniform(0.1, 1.3)
        d = Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
        if d.z < -0.1 - 0.55 * d.y + 0.18:
            continue
        placed += 1
        c0 = Vector((0, 0.04, hz + 0.05)) + Vector((d.x * rr, d.y * rr, d.z * rr * 0.95)) * 1.02
        col = flowers[i % len(flowers)]
        tang1 = d.cross(Vector((0, 0, 1)))
        if tang1.length < 0.1:
            tang1 = Vector((1, 0, 0))
        tang1.normalize()
        tang2 = d.cross(tang1).normalized()
        for k in range(5):
            a = R(k * 72)
            off = (tang1 * math.cos(a) + tang2 * math.sin(a)) * 0.085
            sphere(tuple(c0 + off), 0.065, (1, 1, 1), clay("petal%s" % (col,), col, gloss=True), c.head, seg=10,
                   name="petal")
        sphere(tuple(c0 + d * 0.035), 0.05, (1, 1, 1), clay("petalc", (1.0, 0.9, 0.2), gloss=True), c.head, seg=10,
               name="petalc")


def score_card(loc, parent=None, num="10"):
    x, y, z = loc
    g = empty(loc, "scorecard", parent)
    box((x, y, z), (0.55, 0.04, 0.5), clay("scorewhite", (0.98, 0.98, 0.98), bump=0), g, 0.03)
    capsule((x, y + 0.02, z - 0.6), (x, y + 0.02, z - 0.22), 0.03, clay("scorestick", (0.6, 0.45, 0.3)), g, "stick")
    sign_text(num, (x, y - 0.03, z - 0.12), 0.34, (0.9, 0.1, 0.1), parent=g)
    return g
