"""EP13 sets: the departure gate (big window with a plane outside, board 'MALLORCA', a palm), the cabin of a holiday
jet (blue seat rows 3+3 facing -y, round windows with sky, overhead bins, seatbelt signs, a red-yellow NOTAUSGANG door
with a big red lever on the right wall, the toilet door 'BESETZT', a ceiling speaker) and the cockpit (windshield full of
sky and clouds, dials, two seats, yokes). Front of the plane is at -y. Same clay look and scale as before. Invented
airline 'Sonnenflieger', no real brands."""
import math
import random

import bpy
from mathutils import Vector

from claylib import clay, emit, sphere, box, cyl, torus, capsule, empty, world_color, _parent_keep
from sets2 import sign_text, plane, area_light, point_light, tiles, plant, wall_clock

R = math.radians
SEAT_BLUE = (0.15, 0.3, 0.78)
NAVY = (0.08, 0.12, 0.35)


# ------------------------------------------------------------ props ---
def pill(loc, parent=None, name="pill"):
    """Pink heart-shaped pill."""
    x, y, z = loc
    g = empty(loc, name, parent)
    m = clay("pillpink", (1.0, 0.45, 0.75), gloss=True)
    for sx in (-1, 1):
        sphere((x + sx * 0.035, y, z + 0.02), 0.045, (1, 0.5, 1), m, g, seg=12, name="pilllobe")
    sphere((x, y, z - 0.025), 0.05, (1.1, 0.5, 1.0), m, g, seg=12, name="pilltip")
    return g


def airseat(x, y, rgb=SEAT_BLUE, name="airseat"):
    """Plane seat facing -y; a seated Char goes at (x, y, 0.1)."""
    g = empty((x, y, 0), name)
    pad = clay("airseat%s" % (rgb,), rgb, bump=0.1)
    box((x, y, 0.45), (0.8, 0.75, 0.14), pad, g, 0.06)
    box((x, y + 0.42, 1.15), (0.8, 0.14, 1.3), pad, g, 0.07)
    box((x, y + 0.36, 1.68), (0.6, 0.04, 0.28), clay("headrest", (0.96, 0.96, 0.98), bump=0), g, 0.02)
    for sx in (-0.42, 0.42):
        box((x + sx, y + 0.05, 0.72), (0.06, 0.6, 0.06), clay("armrest", (0.3, 0.3, 0.33), bump=0), g, 0.02)
    box((x, y, 0.2), (0.6, 0.6, 0.35), clay("seatbase", (0.35, 0.35, 0.38), bump=0), g, 0.03)
    return g


def round_window(x, y, z, side, sky=(0.55, 0.8, 1.0)):
    """Rounded cabin window on a side wall (side=-1 left wall, +1 right wall)."""
    rot = (0, R(90), 0)
    box((x - side * 0.03, y, z), (0.04, 0.55, 0.75), clay("winframe", (0.95, 0.95, 0.97), bump=0), bevel=0.2)
    box((x - side * 0.06, y, z), (0.02, 0.42, 0.6), emit("sky13", sky, 1.3), bevel=0.18)


def plane_model(loc, s=1.0):
    """Simple white holiday jet seen from the side (nose to -x), yellow tail with a sun."""
    x, y, z = loc
    w = clay("jetwhite", (0.97, 0.97, 0.98), gloss=True)
    capsule((x - 4.0 * s, y, z), (x + 4.0 * s, y, z), 0.8 * s, w, None, "jetbody")
    box((x, y - 0.6 * s, z - 0.2 * s), (2.2 * s, 4.0 * s, 0.12 * s), w, None, 0.06, "jetwing")
    tail = box((x + 3.8 * s, y, z + 1.2 * s), (1.0 * s, 0.12 * s, 1.6 * s), clay("jettail", (1.0, 0.75, 0.1), gloss=True),
               None, 0.06, "jettail")
    tail.rotation_euler[1] = R(-20)
    for k in range(9):
        sphere((x - 2.6 * s + k * 0.6 * s, y - 0.78 * s, z + 0.2 * s), 0.1 * s, (1, 0.4, 1),
               clay("jetwin", (0.2, 0.3, 0.5), gloss=True), seg=10, name="jetwin")
    box((x, y - 0.81 * s, z - 0.15 * s), (6.0 * s, 0.02 * s, 0.14 * s), clay("jetstripe", (1.0, 0.45, 0.1), bump=0),
        None, 0.02, "jetstripe")


# ------------------------------------------------------------ gate ---
def gate():
    """Departure gate: tiled floor, back wall with a huge window onto the apron (plane outside), board 'MALLORCA',
    a row of chairs, a potted palm at (1.6, 0.9) for du to hug. Returns handles."""
    world_color((0.9, 0.95, 1.0), 0.5)
    h = {}
    plane((0, 0, 0), (30, 30), tiles("gatefloor", (0.88, 0.88, 0.9), scale=0.6), name="gatefloor")
    wall = clay("gatewall", (0.85, 0.9, 0.98), bump=0.03)
    box((0, 4.2, 0.4), (20, 0.2, 0.8), wall, bevel=0)
    box((0, 4.2, 6.2), (20, 0.2, 1.6), wall, bevel=0)
    box((0, 4.4, 3.2), (20, 0.05, 5.0), emit("apronsky", (0.4, 0.7, 1.0), 1.0), bevel=0)
    for k in range(7):
        box((-9 + k * 3, 4.15, 3.2), (0.15, 0.25, 5.0), clay("mullion", (0.75, 0.78, 0.82), bump=0), bevel=0.02)
    plane_model((0.5, 6.0, 1.8), 0.9)
    for sx in (-8.0, 8.0):
        box((sx, 0, 3.5), (0.2, 10, 7), wall, bevel=0)
    # board
    box((-2.4, 4.0, 4.4), (3.2, 0.15, 1.2), clay("board", (0.06, 0.08, 0.15), bump=0), bevel=0.04)
    sign_text("MALLORCA  10:15", (-2.4, 3.9, 4.6), 0.3, (1.0, 0.85, 0.1))
    sign_text("BOARDING", (-2.4, 3.9, 4.12), 0.28, (0.3, 1.0, 0.4))
    # chairs
    for k in range(4):
        x = -3.4 + k * 0.95
        box((x, 1.8, 0.45), (0.8, 0.7, 0.12), clay("gatechair", (0.2, 0.45, 0.85), gloss=True), bevel=0.05)
        box((x, 2.15, 0.95), (0.8, 0.1, 0.9), clay("gatechair", (0.2, 0.45, 0.85), gloss=True), bevel=0.05)
    # palm
    px, py = 1.6, 0.9
    cyl((px, py, 0.35), 0.45, 0.7, clay("palmpot", (0.85, 0.45, 0.25)), verts=24)
    for k in range(6):
        sphere((px + 0.02 * (k % 2), py, 0.8 + k * 0.38), 0.16, (1, 1, 1.5), clay("palmtrunk", (0.6, 0.42, 0.25)), seg=14,
               name="trunk")
    leaf = clay("palmleaf", (0.25, 0.7, 0.3), bump=0.05)
    for k in range(7):
        a = k * 360 / 7
        lf = sphere((px + 0.55 * math.cos(R(a)), py + 0.55 * math.sin(R(a)), 3.0), 0.5, (1.4, 0.35, 0.12), leaf,
                    seg=16, name="palmleaf")
        lf.rotation_euler = (0, R(25), R(a))
    h["palm"] = (px, py)
    area_light((0, -8, 4.5), (0, 1, 1.4), 480, (1.0, 0.96, 0.9), 8)
    area_light((5, -3, 4), (0, 1, 1.2), 150, (1.0, 0.8, 0.9), 3)
    area_light((-5, -3, 4), (0, 1, 1.2), 150, (0.8, 0.9, 1.0), 3)
    return h


# ------------------------------------------------------------ cabin ---
COLS = {"L3": -2.6, "L2": -1.75, "L1": -0.9, "R1": 0.9, "R2": 1.75, "R3": 2.6}
ROWS = [0.0, 1.5, 3.0, 4.5]
EXIT_ROW = 0.0          # du's row: R3 = window by the emergency exit, R2 = the neighbour, R1 = Opa's seat


def cabin(front=True, exit_door=True):
    """Cabin interior. Walls at x=+-3.3, ceiling 4.3, front bulkhead at y=-4.6 with the cockpit door (x=0) and the
    toilet door 'BESETZT' (x=-2.0). Returns handles: 'lever' (pivot empty of the emergency lever), 'speaker',
    'cockpitdoor' (hinge empty), 'exit' (lever world position)."""
    world_color((1.0, 0.95, 0.9), 0.5)
    h = {}
    plane((0, 0, 0), (30, 30), clay("cabinfloor", (0.3, 0.35, 0.55), bump=0.2), name="cabinfloor")
    box((0, 0.5, 0.005), (1.0, 14, 0.01), clay("aislecarpet", (0.7, 0.15, 0.2), bump=0.25), bevel=0)
    wall = clay("cabinwall", (0.98, 0.88, 0.72), bump=0.02)
    for sx in (-1, 1):
        box((sx * 3.35, 0.5, 2.2), (0.12, 14, 4.4), wall, bevel=0)
        for ry in ROWS:
            if exit_door and sx == 1 and abs(ry - EXIT_ROW) < 0.1:
                continue
            round_window(sx * 3.27, ry - 0.2, 2.15, sx)
        # overhead bins
        box((sx * 2.55, 0.5, 3.6), (1.5, 14, 0.75), clay("bins", (1.0, 0.72, 0.35), bump=0), bevel=0.08)
        box((sx * 1.82, 0.5, 3.3), (0.06, 14, 0.12), clay("binlip", (0.7, 0.72, 0.78), bump=0), bevel=0.02)
    box((0, 0.5, 4.35), (7, 14, 0.1), clay("cabinceil", (0.7, 0.82, 0.95), bump=0), bevel=0)
    for ry in ROWS:
        for sx in (-1, 1):
            box((sx * 1.6, ry - 0.3, 3.18), (0.35, 0.18, 0.1), clay("panel", (0.85, 0.85, 0.88), bump=0), bevel=0.02)
            sphere((sx * 1.6, ry - 0.42, 3.15), 0.05, (1, 1, 1), emit("seatbeltsign", (1.0, 0.8, 0.2), 4), seg=10,
                   name="beltsign")
        for name, x in COLS.items():
            airseat(x, ry, name="seat_%s_%s" % (name, ry))
    # emergency exit door on the right wall at du's row
    if exit_door:
        ex, ey = 3.27, EXIT_ROW - 0.1
        box((ex, ey, 1.9), (0.06, 1.2, 2.6), clay("exitdoor", (0.92, 0.92, 0.94), bump=0), bevel=0.1)
        for dz in (0.62, 3.18):
            box((ex - 0.04, ey, dz), (0.04, 1.2, 0.08), clay("exitred", (0.9, 0.1, 0.1), bump=0), bevel=0.01)
        for dy in (-0.6, 0.6):
            box((ex - 0.04, ey + dy, 1.9), (0.04, 0.08, 2.6), clay("exitred", (0.9, 0.1, 0.1), bump=0), bevel=0.01)
        box((ex - 0.06, ey + 0.1, 2.45), (0.02, 0.4, 0.4), emit("sky13", (0.55, 0.8, 1.0), 2.2), bevel=0.15)
        box((ex - 0.05, ey, 3.0), (0.03, 0.9, 0.22), clay("exitsign", (0.15, 0.7, 0.3), bump=0), bevel=0.01)
        sign_text("NOTAUSGANG", (ex - 0.08, ey, 2.95), 0.13, (1, 1, 1), rot=(R(90), 0, R(-90)))
        piv = empty((ex - 0.1, ey - 0.35, 1.55), "leverpiv")
        box((ex - 0.18, ey - 0.35, 1.55), (0.12, 0.12, 0.12), clay("leverbase", (0.2, 0.2, 0.22), bump=0), piv, 0.02)
        capsule((ex - 0.25, ey - 0.35, 1.55), (ex - 0.25, ey - 0.35, 2.05), 0.06, clay("leverred", (0.95, 0.08, 0.08),
                                                                                     gloss=True), piv, "lever")
        sphere((ex - 0.25, ey - 0.35, 2.1), 0.1, (1, 1, 1), clay("leverknob", (1.0, 0.85, 0.1), gloss=True), piv,
               name="leverknob")
        h["lever"] = piv
        h["exit"] = Vector((ex - 0.25, ey - 0.35, 1.9))
    # front bulkhead with cockpit door and toilet
    if front:
        fy = -4.6
        box((0, fy, 2.2), (7, 0.15, 4.4), clay("bulkhead", (0.85, 0.82, 0.78), bump=0.02), bevel=0)
        hinge = empty((-0.55, fy + 0.12, 0), "cockpitdoorpiv")
        box((0, fy + 0.12, 1.25), (1.1, 0.08, 2.5), clay("cockpitdoor", (0.35, 0.45, 0.7), bump=0), hinge, 0.04)
        sphere((0.35, fy + 0.18, 1.3), 0.06, (1, 1, 1), clay("doorknob", (0.85, 0.86, 0.9), rough=0.2), hinge, seg=10)
        box((0, fy + 0.17, 2.2), (0.4, 0.02, 0.3), clay("peephole", (0.2, 0.2, 0.25), bump=0), hinge, 0.02)
        sign_text("COCKPIT", (0, fy + 0.18, 2.0), 0.16, (1, 1, 1), parent=hinge, rot=(R(90), 0, R(180)))
        h["cockpitdoor"] = hinge
        box((-2.0, fy + 0.12, 1.25), (1.0, 0.08, 2.5), clay("wcdoor", (0.75, 0.88, 0.95), bump=0), bevel=0.04)
        box((-2.0, fy + 0.17, 2.25), (0.6, 0.02, 0.22), emit("besetzt", (1.0, 0.15, 0.1), 4), bevel=0.02, name="wcsign")
        sign_text("WC", (-2.0, fy + 0.18, 1.85), 0.3, (0.2, 0.3, 0.6), rot=(R(90), 0, R(180)))
        sign_text("SONNENFLIEGER", (2.0, fy + 0.09, 3.4), 0.22, (1.0, 0.55, 0.1), rot=(R(90), 0, R(180)))
    # ceiling speaker
    spk = empty((0, 0.6, 4.25), "speaker")
    cyl((0, 0.6, 4.27), 0.25, 0.05, clay("spkgrill", (0.3, 0.3, 0.33), bump=0.3), spk, verts=24)
    torus((0, 0.6, 4.25), 0.25, 0.03, clay("spkring", (0.85, 0.85, 0.88), rough=0.2), spk)
    h["speaker"] = spk
    for y in (-2.5, 0.5, 3.5):
        box((0, y, 4.29), (0.6, 1.8, 0.03), emit("cabinlight", (1.0, 0.95, 0.85), 1.2), bevel=0)
    area_light((0, -4.0, 3.9), (0, 1.5, 1.4), 220, (1.0, 0.95, 0.9), 3)
    area_light((0, 6, 3.8), (0, 0, 1.4), 120, (1.0, 0.85, 0.75), 4)
    return h


# ------------------------------------------------------------ cockpit ---
def cockpit():
    """Cockpit seen from behind the seats? No: from the front-ish side so faces read. The windshield (sky + clouds) is at
    y=-2.2 behind the camera? -> Here the windshield is at y=+2.4 (behind the pilots, seen past them), the pilots sit
    facing -y towards the camera like everywhere else. Two seats at x=-0.8 (Opa / rollator) and x=0.8, yokes in front
    of them at y=-0.6. Returns handles: 'seats', 'yokes' (world positions)."""
    world_color((0.8, 0.9, 1.0), 0.6)
    h = {}
    plane((0, 0, 0), (30, 30), clay("cockpitfloor", (0.25, 0.27, 0.32), bump=0.2), name="cockpitfloor")
    sky = emit("cockpitsky", (0.3, 0.6, 1.0), 0.9)
    box((0, 2.6, 2.4), (8, 0.1, 3.2), sky, bevel=0)
    cl = clay("cloud", (1.0, 1.0, 1.0), bump=0)
    rnd = random.Random(3)
    for k in range(9):
        sphere((rnd.uniform(-3.5, 3.5), 2.5, rnd.uniform(1.3, 3.4)), rnd.uniform(0.25, 0.45), (1.6, 0.3, 0.8), cl,
               seg=14, name="cloud")
    frame = clay("cockpitframe", (0.3, 0.32, 0.38), bump=0.05)
    for x in (-3.0, -1.0, 1.0, 3.0):
        box((x, 2.45, 2.4), (0.15, 0.2, 3.2), frame, bevel=0.03)
    box((0, 2.45, 4.1), (8, 0.3, 0.4), frame, bevel=0.03)
    box((0, 2.45, 0.6), (8, 0.3, 1.2), frame, bevel=0.03)
    # dashboard under the windshield with dials
    box((0, 2.1, 1.25), (6, 0.6, 0.4), clay("dash", (0.12, 0.13, 0.16), bump=0), bevel=0.05)
    cols = [(0.2, 1.0, 0.4), (1.0, 0.8, 0.1), (0.3, 0.8, 1.0), (1.0, 0.3, 0.3)]
    for k in range(10):
        x = -2.7 + k * 0.6
        cyl((x, 1.8, 1.3), 0.17, 0.03, clay("dial", (0.05, 0.05, 0.07), bump=0), rot=(R(90), 0, 0), verts=20)
        cyl((x, 1.78, 1.3), 0.13, 0.02, emit("dialglow%d" % (k % 4), cols[k % 4], 2.5), rot=(R(90), 0, 0), verts=20)
    for i in range(14):
        sphere((-2.6 + i * 0.4, 1.85, 1.08), 0.04, (1, 1, 1), emit("btn%d" % (i % 4), cols[i % 4], 4), seg=8,
               name="btn")
    seats, yokes = [], []
    for x in (-0.85, 0.85):
        g = empty((x, 0.4, 0), "pilotseat")
        sm = clay("pilotseat", (0.2, 0.2, 0.24), bump=0.1)
        box((x, 0.4, 0.45), (0.85, 0.8, 0.14), sm, g, 0.06)
        box((x, 0.85, 1.2), (0.85, 0.14, 1.4), sm, g, 0.06)
        box((x, 0.4, 0.2), (0.5, 0.5, 0.35), clay("seatbase", (0.35, 0.35, 0.38), bump=0), g, 0.03)
        seats.append((x, 0.4))
        # yoke in front (towards the camera)
        yk = Vector((x, -0.45, 1.25))
        capsule((x, -0.45, 0.0), (x, -0.45, 1.05), 0.05, frame, None, "yokecol")
        capsule((x - 0.32, -0.45, 1.25), (x + 0.32, -0.45, 1.25), 0.05, clay("yoke", (0.1, 0.1, 0.12), gloss=True),
                None, "yoke")
        for sx in (-0.32, 0.32):
            capsule((x + sx, -0.45, 1.05), (x + sx, -0.45, 1.3), 0.055, clay("yoke", (0.1, 0.1, 0.12), gloss=True),
                    None, "yoke")
        yokes.append(yk)
    h["seats"], h["yokes"] = seats, yokes
    area_light((0, -6, 3.5), (0, 1, 1.4), 260, (1.0, 0.95, 0.9), 5)
    return h


def pilot_cap(c, hw):
    """White pilot cap with black brim and gold badge replacing Opa's flat cap (world coords, parented to head)."""
    for ob in list(c.head.children_recursive):
        if ob.name.startswith(("cap", "brim")):
            ob.hide_render = True
            ob.hide_viewport = True
    objs = [sphere(tuple(hw + Vector((0, 0.05, 0.5))), 0.66, (1.0, 1.0, 0.42), clay("pilotcapwhite", (0.97, 0.97, 0.98),
                                                                                    bump=0.02), None, name="pcap"),
            cyl(tuple(hw + Vector((0, 0.05, 0.38))), 0.58, 0.18, clay("pilotband", (0.05, 0.06, 0.12), bump=0), None,
                verts=32, name="pband"),
            sphere(tuple(hw + Vector((0, -0.52, 0.3))), 0.38, (1.0, 0.6, 0.12), clay("pilotbrim", (0.05, 0.05, 0.08),
                                                                                     gloss=True), None, name="pbrim"),
            sphere(tuple(hw + Vector((0, -0.6, 0.46))), 0.09, (1.3, 0.4, 0.8), clay("pilotbadge", (1.0, 0.8, 0.2),
                                                                                    gloss=True), None, name="pbadge")]
    objs[-1].rotation_euler[0] = R(-10)
    for o in objs:
        _parent_keep(o, c.head)
    return objs
