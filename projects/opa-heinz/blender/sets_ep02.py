"""EP02 sets: school at dusk, Opa's kitchen, the classroom (with trip effects) and the mushroom schoolyard.
Same clay look and scale as sets2 (characters ~2.5 units tall, they face -y)."""
import math
import random

import bpy

from claylib import clay, emit, glass, sphere, box, cyl, torus, capsule, empty, world_color, keys, set_linear
from sets2 import (sign_text, tiles, planks, panelled, asphalt_mat, grass_mat, plane, area_light, point_light,
                   plant, mug, wall_clock, picture, window, lamp_pendant, street_lamp, tree)

R = math.radians


# ------------------------------------------------------------ trip FX ---
def trippy(mat, f0, f1, speed=0.012, sat=1.25):
    """Insert a Hue/Saturation node in front of the material's base colour and cycle the hue f0..f1."""
    nt = mat.node_tree
    p = nt.nodes.get("Principled BSDF")
    if p is None:
        return
    base = p.inputs["Base Color"]
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value = sat
    if base.links:
        src = base.links[0].from_socket
        nt.links.new(src, hs.inputs["Color"])
    else:
        hs.inputs["Color"].default_value = base.default_value[:]
    nt.links.new(hs.outputs["Color"], base)
    h = hs.inputs["Hue"]
    for f in range(f0, f1 + 1, 6):
        h.default_value = 0.5 + ((f - f0) * speed) % 1.0 - 0.5
        h.keyframe_insert("default_value", frame=f)
    h.default_value = 0.5
    h.keyframe_insert("default_value", frame=max(1, f0 - 1))
    set_linear(nt)
    return hs


def breathe(obj, f0, f1, amp=0.06, period=24, axis=(1, 1, 1)):
    """Slow in/out scale pulse (breathing furniture, wobbling walls)."""
    base = obj.scale.copy()
    for f in range(f0, f1 + period, period // 4):
        k = 1 + amp * math.sin((f - f0) / period * 2 * math.pi)
        obj.scale = tuple(b * (1 + (k - 1) * a) for b, a in zip(base, axis))
        obj.keyframe_insert("scale", frame=f)
    obj.scale = base


def mushroom(loc, s=1.0, cap=(0.85, 0.1, 0.1), dots=True, seed=1, parent=None, name="shroom"):
    rnd = random.Random(seed)
    root = empty(loc, name, parent)
    stem_m = clay("stem", (0.95, 0.92, 0.82), bump=0.06)
    capm = clay("cap%s" % (cap,), cap, bump=0.04, rough=0.4)
    capsule((loc[0], loc[1], loc[2] + 0.05 * s), (loc[0], loc[1], loc[2] + 0.75 * s), 0.18 * s, stem_m, root, "stem")
    c = sphere((loc[0], loc[1], loc[2] + 0.78 * s), 0.55 * s, (1, 1, 0.55), capm, root, name="cap")
    sphere((loc[0], loc[1], loc[2] + 0.74 * s), 0.5 * s, (1, 1, 0.12), clay("gills", (0.9, 0.82, 0.7), bump=0.1), root, name="gills")
    if dots:
        dm = clay("dot", (0.98, 0.97, 0.95), bump=0)
        for i in range(9):
            a = rnd.uniform(0, 2 * math.pi)
            el = rnd.uniform(R(25), R(75))
            r = 0.55 * s
            x = loc[0] + math.cos(a) * math.cos(el) * r
            y = loc[1] + math.sin(a) * math.cos(el) * r
            z = loc[2] + 0.78 * s + math.sin(el) * r * 0.55
            sphere((x, y, z), 0.07 * s, (1, 1, 0.45), dm, root, name="dot")
    return root


def kid_chair(loc, rot_z=0.0, rgb=(0.95, 0.55, 0.1), parent=None):
    """Tiny school chair: seat top at z=0.36."""
    g = empty(loc, "kidchair", parent)
    g.rotation_euler[2] = rot_z
    m = clay("kidchair%s" % (rgb,), rgb, bump=0.02, rough=0.4)
    leg = clay("chairleg", (0.35, 0.35, 0.38), bump=0)
    x, y, z = loc
    box((x, y, z + 0.33), (0.55, 0.5, 0.06), m, g, 0.02, "seat")
    box((x, y + 0.27, z + 0.62), (0.55, 0.05, 0.38), m, g, 0.02, "back")
    for dx in (-0.23, 0.23):
        for dy in (-0.2, 0.2):
            cyl((x + dx, y + dy, z + 0.16), 0.025, 0.32, leg, g)
    return g


def kid_table(loc, w=1.2, rgb=(0.85, 0.75, 0.55)):
    m = clay("kidtable", rgb, bump=0.02)
    box((loc[0], loc[1], loc[2] + 0.55), (w, 0.6, 0.05), m, bevel=0.02, name="kidtable")
    for dx in (-w / 2 + 0.06, w / 2 - 0.06):
        for dy in (-0.25, 0.25):
            cyl((loc[0] + dx, loc[1] + dy, loc[2] + 0.27), 0.025, 0.54, clay("chairleg", (0.35, 0.35, 0.38), bump=0))


def kids_drawing(loc, w=0.7, h=0.55, seed=1, rot_z=0.0):
    rnd = random.Random(seed)
    g = empty(loc, "drawing")
    g.rotation_euler[2] = rot_z
    x, y, z = loc
    box((x, y, z), (w, 0.01, h), clay("paper", (0.97, 0.97, 0.95), bump=0), g, 0.002)
    cols = [(0.95, 0.3, 0.2), (0.2, 0.55, 0.95), (0.25, 0.75, 0.3), (0.98, 0.8, 0.1), (0.7, 0.3, 0.8)]
    # sun + house + stick figure blobs
    sphere((x + w * 0.3, y - 0.01, z + h * 0.28), 0.07, (1, 0.2, 1), clay("crayon_sun", (0.98, 0.8, 0.1), bump=0), g)
    box((x - w * 0.1, y - 0.01, z - h * 0.12), (w * 0.35, 0.01, h * 0.35), clay("crayon%d" % seed, rnd.choice(cols), bump=0), g, 0)
    box((x - w * 0.1, y - 0.012, z + h * 0.1), (w * 0.4, 0.01, h * 0.12), clay("crayon_roof", (0.85, 0.2, 0.15), bump=0), g, 0,
        rot=(0, R(8), 0))
    capsule((x + w * 0.25, y - 0.012, z - h * 0.3), (x + w * 0.25, y - 0.012, z - h * 0.05), 0.012,
            clay("crayon_blk", (0.1, 0.1, 0.1), bump=0), g)
    return g


# ------------------------------------------------------------ school exterior (dusk) ---
def school_exterior():
    """Facade at y=3.5, sidewalk in front. Dusk sky, lit windows."""
    world_color((0.55, 0.42, 0.65), 0.55)
    plane((0, -2, 0), (40, 20), asphalt_mat(), name="street")
    plane((0, 0.5, 0.02), (30, 5.5), tiles("pave", (0.68, 0.66, 0.62), scale=1.6), name="sidewalk")
    brick = tiles("brick", (0.72, 0.32, 0.22), mortar=(0.85, 0.8, 0.72), scale=6.0)
    box((0, 3.6, 4), (20, 0.4, 8), brick, bevel=0, name="facade")
    box((0, 3.35, 0.4), (20, 0.12, 0.8), clay("plinth", (0.45, 0.45, 0.48), bump=0.1), bevel=0.02)
    # entrance with steps and glass door
    box((0, 3.3, 1.5), (2.4, 0.2, 3.0), clay("doorframe", (0.2, 0.35, 0.6), bump=0), bevel=0.04)
    box((0, 3.18, 1.45), (2.0, 0.05, 2.7), emit("doorglow", (1.0, 0.85, 0.55), 1.6), bevel=0)
    box((0, 3.15, 1.45), (0.06, 0.04, 2.7), clay("doorbar", (0.2, 0.35, 0.6), bump=0), bevel=0)
    for i in range(3):
        box((0, 2.8 - i * 0.35, 0.08 + i * 0.0), (3.4 + i * 0.4, 0.35, 0.16 - i * 0.04), clay("step", (0.7, 0.7, 0.72), bump=0.05),
            bevel=0.02)
    # big sign
    box((0, 3.3, 4.0), (7.2, 0.12, 0.9), clay("signboard", (0.97, 0.95, 0.88), bump=0), bevel=0.05)
    sign_text("GRUNDSCHULE AM PILZWEG", (0, 3.22, 3.88), 0.42, (0.15, 0.25, 0.55))
    # lit windows, two floors
    for x in (-7.5, -5.0, -2.6, 2.6, 5.0, 7.5):
        for z in (1.8, 5.4):
            if abs(x) < 3 and z < 3:
                continue
            box((x, 3.38, z), (1.6, 0.06, 1.5), clay("winframe", (0.95, 0.95, 0.93), bump=0), bevel=0.02)
            box((x, 3.34, z), (1.4, 0.03, 1.3), emit("winglow", (1.0, 0.82, 0.5), 1.2), bevel=0)
            box((x, 3.32, z), (0.05, 0.02, 1.3), clay("winframe", (0.95, 0.95, 0.93), bump=0), bevel=0)
            if z < 3:
                kids_drawing((x - 0.35, 3.3, z + 0.1), 0.45, 0.35, seed=int(x * 3 + 20))
    sign_text("ELTERNABEND 19 UHR", (-5.0, 3.26, 3.0), 0.22, (0.95, 0.95, 0.9))
    # trees, lamps, bike stand, poster
    for x, s, sd in ((-9, 1.2, 1), (9.5, 1.1, 3), (-11.5, 0.9, 2)):
        tree((x, 2.3, 0), s, sd)
    street_lamp((-3.6, 1.6, 0))
    street_lamp((4.2, 1.6, 0))
    for i in range(4):
        torus((5.2 + i * 0.45, 2.4, 0.4), 0.35, 0.03, clay("bikestand", (0.5, 0.5, 0.55), bump=0), rot=(R(90), 0, 0))
    # sky glow + warm door light + cool fill
    area_light((0, -6, 6), (0, 3, 2), 900, (1.0, 0.62, 0.45), 8)
    area_light((-6, -4, 3), (0, 2, 1.5), 250, (0.6, 0.6, 1.0), 4)
    point_light((0, 2.5, 2.8), 300, (1.0, 0.75, 0.45), 0.4)


# ------------------------------------------------------------ kitchen ---
def kitchen():
    """Back wall at y=2.0 with counter run; stove centre-left. Opa stands at the stove (x~-0.6, y~1.0)."""
    world_color((0.75, 0.78, 0.9), 0.5)
    plane((0, 0, 0), (14, 10), tiles("kfloor", (0.85, 0.82, 0.72), mortar=(0.6, 0.55, 0.5), scale=1.4), name="floor")
    wall = clay("kwall", (0.98, 0.9, 0.6), bump=0.05)
    box((0, 2.3, 3), (12, 0.2, 6), wall, bevel=0, name="backwall")
    box((-5.5, 0, 3), (0.2, 8, 6), wall, bevel=0, name="sidewall")
    # splash-back tiles
    box((0, 2.18, 1.55), (6.5, 0.04, 0.9), tiles("ktile", (0.3, 0.6, 0.62), mortar=(0.9, 0.9, 0.88), scale=6.0), bevel=0)
    # counter run
    cab = clay("cab", (0.55, 0.32, 0.18), bump=0.05)
    top = clay("ctop", (0.92, 0.92, 0.9), bump=0.02, rough=0.3)
    box((0, 1.75, 0.5), (6.5, 0.8, 1.0), cab, bevel=0.03, name="counter")
    box((0, 1.72, 1.04), (6.6, 0.86, 0.08), top, bevel=0.02, name="countertop")
    for x in (-2.6, -1.0, 0.6, 2.2):
        box((x, 1.34, 0.55), (1.45, 0.02, 0.8), clay("cabdoor", (0.6, 0.36, 0.2), bump=0.04), bevel=0.02)
        sphere((x + 0.55, 1.31, 0.8), 0.04, (1, 1, 1), clay("knob", (0.85, 0.75, 0.4), gloss=True))
    # upper cabinets
    for x in (-2.4, -0.8, 1.6, 3.0):
        box((x, 2.0, 2.65), (1.35, 0.5, 0.9), cab, bevel=0.03)
        sphere((x + 0.5, 1.74, 2.35), 0.035, (1, 1, 1), clay("knob", (0.85, 0.75, 0.4), gloss=True))
    # stove + pan with mushroom omelette
    box((-0.6, 1.72, 1.09), (0.9, 0.62, 0.04), clay("hob", (0.08, 0.08, 0.09), rough=0.15, bump=0), bevel=0.01)
    torus((-0.6, 1.62, 1.12), 0.15, 0.015, emit("ring", (1.0, 0.25, 0.05), 3.0))
    pan = empty((-0.6, 1.62, 1.15), "pan")
    cyl((-0.6, 1.62, 1.17), 0.34, 0.08, clay("panm", (0.15, 0.15, 0.16), rough=0.3, bump=0), pan, verts=40, bevel=0.02)
    cyl((-0.15, 1.45, 1.2), 0.03, 0.55, clay("handle", (0.1, 0.08, 0.06), bump=0), pan, rot=(0, R(90), R(-25)))
    om = cyl((-0.6, 1.62, 1.215), 0.3, 0.035, clay("omelett", (0.98, 0.82, 0.25), bump=0.15), pan, verts=40, bevel=0.015)
    rnd = random.Random(5)
    for i in range(9):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.05, 0.22)
        sphere((-0.6 + math.cos(a) * r, 1.62 + math.sin(a) * r, 1.24), 0.05, (1, 1, 0.45),
               clay("shroomslice", (0.65, 0.5, 0.38), bump=0.05), pan, name="slice")
    # steam puffs
    steam = []
    for i in range(4):
        s = sphere((-0.6 + (i - 1.5) * 0.12, 1.62, 1.5 + i * 0.15), 0.1, (1, 1, 1),
                   clay("steam", (0.97, 0.97, 0.97), bump=0), name="steam")
        steam.append(s)
    # props: fridge with magnets, window, clock, mushroom basket, spice rack, plant
    box((4.3, 1.6, 1.6), (1.2, 1.1, 3.2), clay("fridge", (0.93, 0.93, 0.92), rough=0.3, bump=0), bevel=0.08)
    for i, c in enumerate([(0.9, 0.2, 0.2), (0.2, 0.6, 0.9), (0.95, 0.8, 0.1)]):
        sphere((3.9 + i * 0.25, 1.04, 2.1 - i * 0.2), 0.06, (1, 0.4, 1), clay("magnet%d" % i, c, bump=0))
    window((-3.6, 2.2, 2.3), 1.8, 1.4, sky=(0.35, 0.3, 0.55), curtains=(0.85, 0.3, 0.3))
    wall_clock((1.6, 2.19, 3.6), 0.3)
    basket = cyl((1.4, 1.7, 1.2), 0.3, 0.2, clay("basket", (0.7, 0.5, 0.28), bump=0.3), verts=24, bevel=0.03)
    for i in range(5):
        mushroom((1.25 + (i % 3) * 0.15, 1.6 + (i // 3) * 0.18, 1.25), 0.22, cap=(0.6, 0.42, 0.28), dots=False, seed=i)
    sign_text("PILZE", (1.4, 1.39, 1.12), 0.08, (0.2, 0.15, 0.1))
    for i in range(5):
        cyl((-2.6 + i * 0.18, 2.0, 1.65), 0.05, 0.16, clay("spice%d" % i, [(0.8, 0.2, 0.1), (0.9, 0.7, 0.1), (0.3, 0.6, 0.2),
                                                                     (0.5, 0.3, 0.2), (0.9, 0.9, 0.85)][i], bump=0))
    box((-2.25, 2.05, 1.55), (1.0, 0.18, 0.04), cab, bevel=0.01)
    plant((-4.6, 1.8, 0), 1.0)
    picture((3.0, 2.19, 3.9), 0.7, 0.55, art_rgb=(0.9, 0.5, 0.2))
    lamp_pendant((-0.4, 0.8, 4.6), (0.95, 0.75, 0.3), 140)
    area_light((0, -5, 4), (0, 1.5, 1.5), 450, (1.0, 0.92, 0.82), 5)
    area_light((-4, -2, 3), (0, 1.5, 1.5), 120, (0.75, 0.8, 1.0), 3)
    return dict(pan=pan, omelett=om, steam=steam)


# ------------------------------------------------------------ classroom ---
def classroom(n, trip_from=1, trip=True, du_table=True):
    """Chalkboard on the back wall (y=4.2, facing -y). Teacher stands at (0, 3.2).
    Pupils' tables in rows between y=-1 and y=1.6; du sits at (-1.1, 0.0) on a kid chair (seat top 0.36),
    facing the board (+y) in wide shots. Returns handles for animation."""
    world_color((0.8, 0.85, 0.95), 0.55)
    floor_m = tiles("lino", (0.55, 0.68, 0.6), mortar=(0.5, 0.6, 0.55), scale=0.8)
    plane((0, 0, 0), (16, 14), floor_m, name="floor")
    wall_m = panelled("cwall", (0.88, 0.92, 0.72), stripes=5.0)
    back = box((0, 4.5, 3), (14, 0.2, 6), wall_m, bevel=0, name="backwall")
    side = box((-6.0, 0, 3), (0.2, 12, 6), wall_m, bevel=0, name="sidewall")
    side2 = box((6.0, 0, 3), (0.2, 12, 6), wall_m, bevel=0, name="sidewall2")
    front = box((0, -5.5, 3), (14, 0.2, 6), wall_m, bevel=0, name="frontwall")
    box((0, 4.38, 0.08), (14, 0.05, 0.16), clay("skirting", (0.95, 0.95, 0.93), bump=0), bevel=0.01)
    # chalkboard
    board = empty((0, 4.3, 2.4), "board")
    box((0, 4.33, 2.4), (5.4, 0.08, 2.0), clay("boardframe", (0.55, 0.38, 0.22), bump=0.04), board, 0.03)
    bm = clay("boardgreen", (0.08, 0.26, 0.18), rough=0.8, bump=0.06)
    box((0, 4.28, 2.4), (5.1, 0.04, 1.75), bm, board, 0, "boardface")
    box((0, 4.2, 1.42), (5.2, 0.14, 0.05), clay("ledge", (0.55, 0.38, 0.22), bump=0), board, 0.01)
    chalk = clay("chalk", (0.97, 0.97, 0.95), bump=0)
    sign_text("Elternabend 3b", (-1.2, 4.25, 3.0), 0.3, (0.97, 0.97, 0.95), align='CENTER')
    sign_text("1. Klassenkasse: 4,20 EUR", (-0.6, 4.25, 2.5), 0.19, (0.97, 0.97, 0.95))
    sign_text("2. Elternsprecher/in", (-0.85, 4.25, 2.2), 0.19, (0.97, 0.97, 0.95))
    sign_text("3. Muetzen im Winter!!", (-0.7, 4.25, 1.9), 0.19, (0.97, 0.97, 0.95))
    for i in range(3):
        cyl((1.6 + i * 0.25, 4.15, 1.47), 0.025, 0.18, chalk, rot=(0, R(90), 0))
    # dripping board: chalk-green drops that slide down and stretch (animated in the shot)
    drips = []
    rnd = random.Random(11)
    for i in range(10):
        x = rnd.uniform(-2.3, 2.3)
        d = sphere((x, 4.24, rnd.uniform(1.7, 3.1)), 0.06, (1, 0.6, 1.0),
                   clay("drip", (0.1, 0.32, 0.22), rough=0.15, bump=0), board, name="drip")
        d.scale = (0, 0, 0)
        drips.append(d)
    # teacher desk with apple, books, globe
    dm = clay("tdesk", (0.62, 0.42, 0.25), bump=0.05)
    box((1.9, 3.0, 0.95), (2.0, 0.9, 0.08), dm, bevel=0.02, name="tdesk")
    box((1.9, 3.35, 0.5), (2.0, 0.08, 0.9), dm, bevel=0.02)
    for x in (1.0, 2.8):
        box((x, 3.0, 0.47), (0.08, 0.85, 0.94), dm, bevel=0.01)
    sphere((1.4, 2.85, 1.07), 0.09, (1, 1, 0.95), clay("apple", (0.85, 0.1, 0.1), gloss=True))
    for i, c in enumerate([(0.2, 0.4, 0.8), (0.85, 0.3, 0.2), (0.3, 0.6, 0.3)]):
        box((2.3, 3.0, 1.03 + i * 0.07), (0.5, 0.35, 0.06), clay("book%d" % i, c, bump=0), bevel=0.01).rotation_euler[2] = R(i * 9)
    sphere((2.7, 3.05, 1.35), 0.2, (1, 1, 1), clay("globe", (0.2, 0.5, 0.85), bump=0.1))
    cyl((2.7, 3.05, 1.08), 0.06, 0.1, clay("globestand", (0.4, 0.3, 0.2), bump=0))
    # pupils' tables + chairs (du's chair is placed by the shot)
    for row, y in enumerate((-0.9, 0.9, 2.1)):
        for x in (-3.4, 1.4, 3.6):
            kid_table((x, y - 0.55, 0), 1.3)
            for dx in (-0.35, 0.35):
                kid_chair((x + dx, y, 0), R(180), rgb=[(0.95, 0.55, 0.1), (0.2, 0.55, 0.9), (0.3, 0.75, 0.35)][(row + int(x)) % 3])
    if du_table:
        kid_table((-1.1, -0.55, 0), 1.3)
    # wall decoration: drawings, alphabet strip, clock, windows on the left wall
    for i, x in enumerate((-5.2, -4.4, 3.8, 4.6, 5.4)):
        kids_drawing((x, 4.38, 3.3 - (i % 2) * 0.5), seed=i + 3)
    letters = "ABCDEFGHIJKLMNOP"
    for i, ch in enumerate(letters):
        x = -5.4 + i * 0.72
        if abs(x) < 2.9:
            continue
        box((x, 4.38, 4.6), (0.6, 0.02, 0.6), clay("abc%d" % (i % 4), [(0.95, 0.4, 0.3), (0.3, 0.6, 0.95), (0.95, 0.8, 0.2),
                                                                    (0.4, 0.8, 0.4)][i % 4], bump=0), bevel=0.01)
        sign_text(ch, (x, 4.36, 4.5), 0.35, (1, 1, 1))
    wall_clock((3.6, 4.38, 3.8), 0.32, t_h=7.0)
    for y in (-2.5, 0.5, 3.0):
        window((-5.88, y, 2.6), 1.8, 1.6, sky=(0.12, 0.12, 0.3), night=True, rot_z=R(90))
    plant((5.2, 3.6, 0), 1.1)
    plant((-5.2, 3.6, 0), 0.9)
    # coat hooks with tiny jackets
    for i, c in enumerate([(0.9, 0.3, 0.3), (0.3, 0.5, 0.9), (0.95, 0.8, 0.2)]):
        sphere((5.88, -1.5 + i * 0.6, 2.0), 0.18, (0.4, 1, 1.4), clay("jacket%d" % i, c, bump=0.1))
    # ceiling lights
    for x in (-2.5, 2.5):
        for y in (-1.5, 2.0):
            box((x, y, 5.9), (1.6, 0.4, 0.06), emit("tube", (1, 0.97, 0.9), 2.0), bevel=0.01)
    area_light((0, -4.5, 5.5), (0, 2.5, 1.5), 650, (1.0, 0.95, 0.88), 6)
    area_light((-4.5, 1, 4), (0, 1, 1.5), 180, (0.85, 0.85, 1.0), 4)
    area_light((4.5, -1, 4), (0, 1, 1.5), 140, (1.0, 0.85, 0.85), 3)
    if trip:
        for m in (wall_m, floor_m, bm):
            trippy(m, trip_from, n, speed=0.006)
    return dict(board=board, drips=drips, walls=[back, side, side2, front], wall_mat=wall_m)


# ------------------------------------------------------------ mushroom schoolyard ---
def pilzgarten(n):
    """Schoolyard in daylight, school facade at y=9, giant mushrooms everywhere, sign 'PILZGARTEN'."""
    world_color((0.6, 0.78, 1.0), 0.9)
    plane((0, 0, 0), (40, 30), asphalt_mat(), name="yard")
    # hopscotch
    for i in range(6):
        box((-3.0, -1.0 + i * 0.7, 0.01), (0.6, 0.6, 0.005), clay("hop%d" % (i % 3), [(0.95, 0.95, 0.9), (0.95, 0.75, 0.2),
                                                                                (0.5, 0.75, 0.95)][i % 3], bump=0),
            bevel=0)
    plane((6, 3, 0.01), (8, 6), grass_mat(), name="lawn")
    brick = tiles("brick", (0.72, 0.32, 0.22), mortar=(0.85, 0.8, 0.72), scale=6.0)
    box((0, 9.5, 4), (30, 0.4, 8), brick, bevel=0, name="facade")
    for x in (-9, -6, -3, 3, 6, 9):
        for z in (2.0, 5.5):
            box((x, 9.28, z), (1.8, 0.06, 1.6), clay("winframe", (0.95, 0.95, 0.93), bump=0), bevel=0.02)
            box((x, 9.24, z), (1.6, 0.03, 1.4), glass("schoolwin", (0.55, 0.7, 0.9), 0.6), bevel=0)
    box((0, 9.2, 4.0), (8.4, 0.12, 1.0), clay("signboard", (0.97, 0.95, 0.88), bump=0), bevel=0.05)
    sign_text("GRUNDSCHULE AM PILZWEG", (0, 9.12, 3.86), 0.46, (0.15, 0.25, 0.55))
    # the garden: giant mushrooms in many colours, gently swaying
    rnd = random.Random(21)
    caps = [(0.85, 0.1, 0.1), (0.95, 0.5, 0.1), (0.6, 0.2, 0.8), (0.15, 0.6, 0.85), (0.95, 0.8, 0.15), (0.9, 0.3, 0.6)]
    shrooms = []
    spots = [(-6, 4), (-3.5, 6), (-1, 5), (2.5, 6.5), (5, 4.5), (7.5, 6), (-8, 7), (4, 2), (-5.5, 1.5), (8.5, 2.5), (0.8, 3.0),
             (-2.2, 2.8)]
    for i, (x, y) in enumerate(spots):
        s = rnd.uniform(1.4, 3.2) if y > 3 else rnd.uniform(0.7, 1.3)
        m = mushroom((x, y, 0), s, cap=caps[i % len(caps)], seed=i)
        shrooms.append(m)
        ph = rnd.uniform(0, 6)
        for f in range(1, n + 30, 20):
            m.rotation_euler = (R(3) * math.sin(f / 20 + ph), R(3) * math.cos(f / 23 + ph), 0)
            m.keyframe_insert("rotation_euler", frame=f)
    # small mushroom carpet
    for i in range(30):
        mushroom((rnd.uniform(-9, 9), rnd.uniform(1, 8), 0), rnd.uniform(0.15, 0.35), cap=caps[i % len(caps)],
                 dots=i % 2 == 0, seed=100 + i)
    # wooden sign 'PILZGARTEN'
    post = clay("post", (0.55, 0.38, 0.22), bump=0.1)
    for x in (-1.6, 1.6):
        box((x + 3.0, 0.6, 1.0), (0.12, 0.12, 2.0), post, bevel=0.02)
    box((3.0, 0.55, 1.9), (3.6, 0.1, 0.8), clay("signwood", (0.78, 0.58, 0.35), bump=0.1), bevel=0.04)
    sign_text("PILZGARTEN", (3.0, 0.48, 1.78), 0.42, (0.35, 0.18, 0.08))
    sign_text("seit 2 Wochen", (3.0, 0.48, 1.6), 0.14, (0.35, 0.18, 0.08))
    for x, s, sd in ((-12, 1.3, 4), (12, 1.2, 5)):
        tree((x, 6, 0), s, sd)
    sphere((14, 25, 18), 2.0, (1, 1, 1), emit("sun", (1.0, 0.9, 0.6), 4))
    area_light((4, -8, 10), (0, 3, 1), 1600, (1.0, 0.95, 0.85), 10)
    area_light((-8, -4, 5), (0, 3, 1), 300, (0.75, 0.85, 1.0), 6)
    return dict(shrooms=shrooms)
