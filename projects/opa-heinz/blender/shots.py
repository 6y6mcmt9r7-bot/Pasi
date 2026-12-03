"""EP01 'Führerscheinprüfung' – one function per shot. Usage:
    python3 shots.py <shot_id> <out_dir> [--still N]
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import claylib as C  # noqa: E402
import timeline as T  # noqa: E402
from mathutils import Vector  # noqa: E402

R = math.radians


# ------------------------------------------------------------ cast ---
def du(loc=(0, 0, 0), seated=False, rot_z=0.0, pupils=0.12):
    c = C.Char("du", loc, pupils=pupils, seated=seated, rot_z=rot_z, seed=2, tired=True)
    return c


def opa(loc=(0, 0, 0), seated=False, rot_z=0.0):
    return C.Char("opa", loc, skin=C.SKIN_OLD, top=(0.45, 0.5, 0.32), pants=(0.4, 0.35, 0.3),
                  shoes=(0.3, 0.2, 0.15), hair='old', mustache=(0.93, 0.93, 0.92), cap=True, belly=1.1,
                  pupils=0.09, seated=seated, rot_z=rot_z, hearing_aid=True)


def pruefer(loc=(0, 0, 0), seated=False, rot_z=0.0):
    return C.Char("pr", loc, skin=C.SKIN_PR, top=(0.45, 0.3, 0.18), pants=(0.25, 0.22, 0.2),
                  shoes=(0.15, 0.1, 0.08), hair='neat', mustache=(0.25, 0.15, 0.08), glasses=True, tie=True,
                  pupils=0.07, seated=seated, rot_z=rot_z)


def head_world(c):
    C.bpy.context.view_layer.update()
    return c.root.matrix_world @ Vector((0, 0, c.hz))


# ------------------------------------------------------------ sets ---
def street_set():
    C.world_color((0.6, 0.78, 1.0), 0.55)
    C.floor((0.45, 0.45, 0.47))
    C.box((0, -1.5, 0.06), (30, 2.5, 0.12), C.clay("sidewalk", (0.72, 0.7, 0.68)), bevel=0.02)
    C.wall((0.93, 0.82, 0.62), y=5, w=40, h=12)
    winm = C.clay("win", (0.35, 0.55, 0.75), gloss=True)
    frame = C.clay("winframe", (0.97, 0.97, 0.95))
    for x in (-6, -2.5, 1, 4.5, 8):
        for z in (2.2, 5.2):
            C.box((x, 4.88, z), (1.4, 0.05, 1.6), frame, bevel=0.03)
            C.box((x, 4.84, z), (1.2, 0.05, 1.4), winm, bevel=0.02)
    C.box((-4, 4.85, 1.2), (1.3, 0.1, 2.4), C.clay("door", (0.55, 0.15, 0.12)), bevel=0.05)
    C.text3d("FAHRSCHULE HEINZE", (2.6, 4.82, 3.75), 0.42, C.clay("shoptxt", (0.85, 0.1, 0.1)))


def interior_set(scroll_frames, speed=0.35):
    grp = C.road_world(scroll_frames, speed=-speed)
    grp.location[0] = -3.6  # we drive in the right lane
    C.bpy.context.view_layer.update()
    props = C.car_interior()
    d = du((-0.75, 0.45, 0.42), seated=True)
    p = pruefer((0.75, 0.45, 0.42), seated=True)
    clip = C.box((0.95, -0.25, 1.35), (0.45, 0.04, 0.6), C.clay("clip", (0.75, 0.55, 0.3)), bevel=0.02,
                 rot=(R(-60), 0, 0))
    C._parent_keep(clip, p.root)
    return d, p, props


def light_interior():
    C.three_point((0, 0, 2.1), key_e=380)


# ------------------------------------------------------------ shots ---
def s01_couch(n):
    C.room_night()
    d = du((-0.6, 0.85, 0.3), seated=True, rot_z=R(-12), pupils=0.11)
    o = opa((0.75, 0.85, 0.3), seated=True, rot_z=R(15))
    C.three_point((0, 0.6, 1.8), key_e=260, warm=(1.0, 0.6, 0.9))
    cam, tgt = C.camera((0, -5.6, 2.0), (0, 0.7, 1.8), lens=36)
    C.keys(cam, "location", [(1, (0, -5.6, 2.0)), (n, (0, -4.4, 2.05))])
    # sniff: head down then jerk up, pupils blow up
    d.head.rotation_euler[0] = 0
    C.key_idx(d.head, "rotation_euler", 0, [(1, 0.0), (4, 0.35), (7, -0.22), (9, -0.12), (n, -0.1)])
    d.pupil_size([(1, 0.8), (7, 0.8), (9, 1.3), (n, 1.3)])
    d.blink([20])
    # Opa: approving fist up
    o.arm(0, [(1, (0, 0, 0)), (12, (0, 0, 0)), (16, (R(-150), 0, R(10))), (n, (R(-150), 0, R(10)))])
    o.nod(16, n, amp=0.08, period=6)
    o.talk(2, 6)


def s02_car_outside(n):
    street_set()
    C.car((1.6, 2.2, 0), rot_z=R(90))
    d = du((-0.6, -1.0, 0.12))
    d.sweat(3)
    d.pupil_size([(1, 1.25)])
    d.wobble(1, n, amp=0.08, period=8, axis=1)
    d.arm(1, [(1, (0, 0, R(10))), (6, (0, 0, R(35))), (12, (0, 0, R(10))), (18, (0, 0, R(35)))])
    C.three_point((0, -0.5, 1.6), key_e=420)
    cam, tgt = C.camera((0.2, -9.0, 2.0), (0.4, 0.5, 1.9), lens=34)
    C.keys(cam, "location", [(1, (0.2, -9.0, 2.0)), (n, (0.0, -8.0, 2.0))])


def s03_du_normal(n):
    street_set()
    d = du((0, -0.6, 0.12))
    d.sweat(2)
    d.pupil_size([(1, 1.25)])
    d.mouth.scale = (1.35, 1, 1.5)
    d.teeth.scale = (1.4, 1, 1.4)
    # eye twitch on the left eye
    e = d.eyes[0]
    C.key_idx(e, "scale", 2, [(1, 1.1), (8, 1.1), (9, 0.55), (10, 1.1), (14, 1.1), (15, 0.55), (16, 1.1)])
    C.three_point((0, -0.6, 2.2), key_e=420)
    hw = head_world(d)
    cam, tgt = C.camera((0, hw.y - 3.2, hw.z + 0.1), (0, hw.y, hw.z), lens=50)
    C.keys(cam, "location", [(1, (0, hw.y - 3.2, hw.z + 0.1)), (n, (0, hw.y - 2.4, hw.z + 0.05))])


def s04_mirrors(n):
    d, p, props = interior_set(n)
    m = props['mirror']
    C.key_idx(m, "rotation_euler", 2, [(1, 0), (6, 0), (10, R(40)), (14, R(-40)), (20, R(30)), (26, R(-50)),
                                         (30, R(200)), (n, R(200))])
    d.arm(1, [(1, (0, 0, 0)), (5, (R(-165), 0, R(-25))), (n - 4, (R(-165), 0, R(-25))), (n, (0, 0, 0))])
    d.pupil_size([(1, 1.25)])
    C.key_idx(p.head, "rotation_euler", 2, [(1, 0), (12, 0), (18, R(-25)), (n, R(-25))])
    light_interior()
    cam, tgt = C.camera((0, -3.6, 2.4), (0, 0.4, 2.1), lens=26)


def s05_glasses(n):
    d, p, props = interior_set(n)
    d.pupil_size([(1, 1.25)])
    d.arm(1, [(1, (0, 0, 0)), (6, (R(-100), 0, R(-70))), (n, (R(-100), 0, R(-70)))])
    g = p.glasses
    C.key_idx(g, "rotation_euler", 1, [(1, 0), (12, 0), (14, R(28)), (n, R(28))])
    C.key_idx(g, "location", 2, [(1, g.location[2]), (12, g.location[2]), (14, g.location[2] - 0.08)])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (14, b.location[2]), (17, b.location[2] - 0.06)])
    light_interior()
    hw = head_world(p)
    cam, tgt = C.camera((0.3, hw.y - 3.0, hw.z + 0.1), (0.4, hw.y, hw.z - 0.1), lens=34)


def s06_autobahn50(n):
    grp = C.road_world(n, speed=-0.12)
    me = C.car((3.6, 0, 0))
    C.key_idx(me, "location", 2, [(f, 0.02 * (f % 2)) for f in range(1, n + 1, 2)])
    for i, (x, col, off) in enumerate([(0, (0.85, 0.1, 0.1), 0), (-3.6, (0.15, 0.25, 0.7), 10)]):
        c = C.car((x, 40, 0), color=col, sign=False, name="fast%d" % i)
        C.keys(c, "location", [(1 + off, (x, 40, 0)), (14 + off, (x, -60, 0))])
        C.set_linear(c)
    C.three_point((3.6, 0, 1.0), key_e=380)
    cam, tgt = C.camera((7.5, 6.5, 3.2), (3.4, 0, 1.0), lens=34)
    C.keys(cam, "location", [(1, (7.5, 6.5, 3.2)), (n, (7.0, 5.6, 3.0))])


def s07_pruefer_stare(n):
    d, p, props = interior_set(n)
    C.key_idx(p.head, "rotation_euler", 2, [(1, R(-12))])
    p.pupil_size([(1, 1.0), (20, 0.7)])
    for b in p.brows:
        b.rotation_mode = 'XYZ'
    seg, _ = T.layout()
    talk0 = int((seg["P1"]["start"] - seg["N7"]["start"]) * T.FPS) + 1
    p.talk(talk0, talk0 + int(1.7 * T.FPS))
    light_interior()
    hw = head_world(p)
    cam, tgt = C.camera((hw.x, hw.y - 3.4, hw.z), (hw.x, hw.y, hw.z + 0.05), lens=42)
    C.keys(cam, "location", [(1, (hw.x, hw.y - 3.4, hw.z)), (talk0, (hw.x, hw.y - 2.4, hw.z + 0.05)),
                             (n, (hw.x, hw.y - 2.25, hw.z + 0.05))])


def s08_du_sitzheizung(n):
    d, p, props = interior_set(n)
    d.sweat(5, seed=9)
    d.pupil_size([(1, 1.25)])
    d.mouth.scale = (1.3, 1, 1.2)
    d.talk(2, n - 2, period=4)
    d.wobble(1, n, amp=0.06, period=4, axis=2)
    light_interior()
    hw = head_world(d)
    cam, tgt = C.camera((hw.x, hw.y - 2.4, hw.z), (hw.x, hw.y, hw.z), lens=50)


def s09_pruefer_keine(n):
    d, p, props = interior_set(n)
    C.key_idx(p.head, "rotation_euler", 2, [(1, R(-12))])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    p.talk(1, int(2.0 * T.FPS))
    light_interior()
    hw = head_world(p)
    cam, tgt = C.camera((hw.x, hw.y - 2.5, hw.z), (hw.x, hw.y, hw.z - 0.05), lens=42)
    C.shake(cam, int(2.1 * T.FPS), n, amp=0.04)


def s10_du_phone(n):
    d, p, props = interior_set(n)
    d.sweat(4)
    d.pupil_size([(1, 1.25)])
    for side, rz in ((0, R(35)), (1, R(-35))):
        d.arm(side, [(1, (R(-70), 0, rz))])
    hw = head_world(d)
    C.phone((hw.x, hw.y - 0.95, hw.z - 0.55))
    C.key_idx(d.head, "rotation_euler", 0, [(1, R(12))])
    light_interior()
    cam, tgt = C.camera((hw.x + 0.2, hw.y - 2.8, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.3), lens=42)


def s11_heinz_regelt(n):
    C.room_night()
    C.world_color((0.9, 0.85, 0.8), 0.5)
    o = opa((0, 0.0, 0.0))
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.04)])
    o.arm(0, [(1, (0, 0, 0)), (4, (R(-150), 0, R(10))), (n, (R(-150), 0, R(10)))])
    o.nod(4, n, amp=0.1, period=6)
    C.three_point((0, 0, 2.0), key_e=380)
    hw = head_world(o)
    cam, tgt = C.camera((0, hw.y - 3.2, hw.z - 0.2), (0, hw.y, hw.z - 0.25), lens=40)
    C.keys(cam, "location", [(1, (0, hw.y - 3.6, hw.z - 0.2)), (n, (0, hw.y - 2.8, hw.z - 0.2))])


def s12_rollator(n):
    grp = C.road_world(n, speed=-0.12)
    me = C.car((3.6, 0, 0))
    o = opa((5.4, -0.2, 0))
    C.rollator((5.4, -0.95, 0), parent=o.root)
    # walking bob
    C.key_idx(o.root, "location", 2, [(f, 0.06 * (f % 2)) for f in range(1, n + 1, 2)])
    C.key_idx(o.root, "rotation_euler", 1, [(f, R(3) * (1 if (f // 2) % 2 else -1)) for f in range(1, n + 1, 2)])
    # knock at the window
    o.arm(0, [(1, (0, 0, 0)), (6, (0, 0, 0)), (9, (R(-60), 0, R(-80))), (11, (R(-60), 0, R(-60))),
              (13, (R(-60), 0, R(-80))), (15, (R(-60), 0, R(-60))), (18, (0, 0, 0))])
    C.key_idx(o.head, "rotation_euler", 2, [(1, 0), (6, R(-25)), (n, R(-25))])
    C.three_point((4.5, 0, 1.0), key_e=380)
    cam, tgt = C.camera((10.0, -4.5, 2.3), (4.9, 0, 1.3), lens=36)
    C.keys(cam, "location", [(1, (10.0, -4.5, 2.3)), (n, (9.2, -3.8, 2.2))])


def _pruefer_to_window(n, talk_s):
    d, p, props = interior_set(n)
    C.key_idx(p.head, "rotation_euler", 2, [(1, R(40))])
    p.talk(1, int(talk_s * T.FPS))
    light_interior()
    hw = head_world(p)
    cam, tgt = C.camera((hw.x + 0.45, hw.y - 2.4, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.05), lens=42)
    return p


def s13_pruefer_wer(n):
    p = _pruefer_to_window(n, 1.5)
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])


def s15_pruefer_seitwann(n):
    p = _pruefer_to_window(n, 0.95)
    p.pupil_size([(1, 0.6)])


def _opa_at_window(n, talk_s):
    C.road_world(n, speed=-0.35).location[0] = -3.6
    C.car_interior()
    o = opa((2.4, 0.3, 0.0), rot_z=R(-90))
    C.three_point((2.4, 0.3, 2.0), key_e=420)
    o.talk(1, int(talk_s * T.FPS), period=3)
    hw = head_world(o)
    cam, tgt = C.camera((0.6, 0.15, hw.z + 0.15), (hw.x, hw.y, hw.z - 0.1), lens=36)
    return o


def s14_opa_fahrlehrer(n):
    o = _opa_at_window(n, 1.5)
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.03)])


def s16_opa_1971(n):
    o = _opa_at_window(n, 2.3)
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (int(2.3 * T.FPS), 0), (int(2.3 * T.FPS) + 3, R(10))])
    o.blink([int(2.4 * T.FPS)])


def s17_bestanden(n):
    street_set()
    d = du((-0.8, -0.6, 0.12))
    p = pruefer((1.0, -0.4, 0.12), rot_z=R(-15))
    d.pupil_size([(1, 1.25)])
    d.mouth.scale = (1.4, 1, 1.6)
    d.arm(1, [(1, (R(-160), 0, R(-10)))])
    card = C.box((-0.1, -0.75, 3.15), (0.7, 0.04, 0.45), C.clay("card", (0.95, 0.6, 0.75)), bevel=0.04)
    C.text3d("FÜHRERSCHEIN", (-0.1, -0.78, 3.2), 0.085, C.clay("cardtxt", (0.1, 0.1, 0.3)), extrude=0.005)
    C.key_idx(d.root, "location", 2, [(f, 0.12 * (f % 2) + 0.12) for f in range(1, n + 1, 3)])
    for side, rz in ((0, R(40)), (1, R(-40))):
        p.arm(side, [(f, (R(-80), 0, rz if (f // 2) % 2 else rz * 0.3)) for f in range(1, n + 1, 2)])
    C.confetti((0, -0.6, 2.5), n=110, f0=1, f1=n)
    C.three_point((0, -0.5, 1.8), key_e=440)
    cam, tgt = C.camera((0, -8.2, 2.4), (0.1, -0.3, 1.9), lens=40)


def s18_kegeln(n):
    C.bowling_set()
    o = opa((-0.9, -2.0, 0), rot_z=R(10))
    p = pruefer((0.9, -2.0, 0), rot_z=R(-10))
    ball_m = C.clay("ball", (0.1, 0.2, 0.75), gloss=True)
    ball = C.sphere((1.55, -2.2, 0.9), 0.22, mat=ball_m, name="ball")
    p.arm(1, [(1, (R(-20), 0, 0)), (14, (R(30), 0, 0)), (20, (R(-70), 0, 0)), (26, (R(-20), 0, 0))])
    C.keys(ball, "location", [(1, (1.55, -2.2, 0.9)), (19, (1.4, -2.6, 0.9)), (22, (0.6, -1.0, 0.22)),
                              (40, (0.0, 6.9, 0.22))])
    # pins fall
    for i in range(6):
        pin = C.bpy.data.objects["pin%d" % i]
        C.keys(pin, "rotation_euler", [(40, (0, 0, 0)), (44, (R(-80 + 25 * (i % 3)), R(30 * (i % 2) - 15), 0))])
    # cheering
    for c in (o, p):
        c.arm(0, [(1, (0, 0, 0)), (40, (0, 0, 0)), (44, (R(-160), 0, R(15))), (n, (R(-160), 0, R(15)))])
        c.nod(44, n, amp=0.1, period=6)
    o.arm(1, [(40, (0, 0, 0)), (44, (R(-160), 0, R(-15)))])
    o.talk(44, 56)
    C.three_point((0, -1.5, 1.6), key_e=380, warm=(1.0, 0.75, 0.9), cool=(0.6, 0.8, 1.0))
    cam, tgt = C.camera((0.0, -8.5, 2.6), (0.0, 0.5, 1.5), lens=34)
    C.keys(cam, "location", [(1, (0.0, -8.5, 2.6)), (40, (0.0, -7.2, 2.4)), (n, (0.0, -7.0, 2.4))])


# ------------------------------------------------------------ main ---
if __name__ == "__main__":
    shot = sys.argv[1]
    out = sys.argv[2]
    still = None
    if "--still" in sys.argv:
        still = int(sys.argv[sys.argv.index("--still") + 1])
    ranges, _ = T.shot_ranges()
    n = {r["shot"]: r["frames"] for r in ranges}[shot]
    C.reset()
    globals()[shot](n)
    sc = C.bpy.context.scene
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
