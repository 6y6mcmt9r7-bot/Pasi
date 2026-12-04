"""EP01 'Führerscheinprüfung' v2 – detailed sets, new characters, 24 fps, lip sync from the voice takes.
Usage: python3 shots2.py <shot_id> <out_dir> [--still N]
"""
import math
import os
import random
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import claylib as C  # noqa: E402
import sets2 as S  # noqa: E402
import timeline as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402

R = math.radians
FPS = T.FPS  # 24
AUDIO = os.path.join(HERE, "..", "ep01-fuehrerschein", "audio")
SEGS, _ = T.layout()
RANGES = {r["shot"]: r for r in T.shot_ranges()[0]}
SHOT = None  # current shot range dict


def F(t):
    """Seconds since shot start -> frame number."""
    return int(round(t * FPS)) + 1


def seg_f(seg_id):
    """First frame of a dialogue segment inside the current shot."""
    return F(SEGS[seg_id]["start"] - SHOT["start"])


# ------------------------------------------------------------ cast ---
def du(loc=(0, 0, 0), **k):
    k.setdefault("lids", 0.18)
    return Char("du", loc, pants=(0.5, 0.5, 0.52), seed=2, tired=True, pupils=0.12, piercing=True, **k)


def opa(loc=(0, 0, 0), **k):
    k.setdefault("lids", 0.25)
    return Char("opa", loc, skin=(0.88, 0.62, 0.48), top=(0.45, 0.5, 0.32), pants=(0.4, 0.35, 0.3),
                shoes=(0.3, 0.2, 0.15), hair='old', mustache=(0.93, 0.93, 0.92), cap=True, belly=1.1, pupils=0.085,
                hearing_aid=True, outfit='cardigan', **k)


def pruefer(loc=(0, 0, 0), **k):
    return Char("pr", loc, skin=(0.84, 0.58, 0.40), top=(0.93, 0.93, 0.91), pants=(0.25, 0.22, 0.2),
                shoes=(0.15, 0.1, 0.08), hair='neat', mustache=(0.25, 0.15, 0.08), glasses=True, tie=True,
                pupils=0.075, stubble=True, iris=(0.3, 0.45, 0.25), **k)


def head_world(c, dz=0.0):
    C.bpy.context.view_layer.update()
    return c.root.matrix_world @ Vector((0, 0, c.hz + dz))


# ------------------------------------------------------------ lip sync ---
_ENV = {}


def _source_env(src):
    if src not in _ENV:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(AUDIO, src + ".mp3"), "-ac", "1", "-ar", "16000",
                              "-f", "s16le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
        hop = 16000 // FPS
        n = len(x) // hop
        rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1))
        ref = np.percentile(rms[rms > 0.01], 90) if np.any(rms > 0.01) else 1
        v = np.clip((rms / ref - 0.12) / 0.75, 0, 1)
        _ENV[src] = v
    return _ENV[src]


def speak(char, seg_id, amp=1.0):
    """Key the character's mouth from the loudness of the voice segment."""
    s = SEGS[seg_id]
    env = _source_env(s["src"])
    a, b = int(s["src_start"] * FPS), int(s["src_end"] * FPS)
    vals = list(np.clip(env[a:b] * amp, 0, 1.2))
    # chatter: alternate open/closer on consecutive frames so syllables read
    vals = [v * (1.0 if i % 3 else 0.55) for i, v in enumerate(vals)]
    char.lipsync(vals, seg_f(seg_id))


# ------------------------------------------------------------ camera ---
def cam(loc, target, lens=40, moves=None, fstop=2.8):
    c, tgt = C.camera(loc, target, lens)
    c.data.dof.aperture_fstop = fstop
    if moves:
        C.keys(c, "location", moves)
    return c, tgt


def drift(tgt, n, amp=0.02, seed=1):
    """Soft handheld float on the camera target."""
    rnd = random.Random(seed)
    base = tgt.location.copy()
    for f in range(1, n + 24, 18):
        tgt.location = base + Vector((rnd.uniform(-amp, amp), 0, rnd.uniform(-amp, amp)))
        tgt.keyframe_insert("location", frame=f)
    tgt.location = base


def interior(n, speed=0.04):
    S.autobahn(n, -speed, sun_e=0.8)
    C.world_color((0.6, 0.77, 1.0), 0.5)
    props = S.car_interior2()
    d = du((-0.75, 0.45, 0.45), seated=True)
    p = pruefer((0.75, 0.45, 0.45), seated=True)
    # hands on the wheel
    d.arm(0, [(1, (R(-55), 0, R(-12)))])
    d.arm(1, [(1, (R(-55), 0, R(12)))])
    clip = C.box((1.05, -0.12, 1.25), (0.45, 0.04, 0.6), C.clay("clip", (0.75, 0.55, 0.3)), bevel=0.02,
                 rot=(R(-60), 0, 0))
    C.box((1.05, -0.15, 1.27), (0.38, 0.01, 0.48), C.clay("paper", (0.97, 0.97, 0.95), bump=0), clip, 0.002, rot=(R(-60), 0, 0))
    C._parent_keep(clip, p.root)
    p.arm(1, [(1, (R(-40), 0, R(-20)))])
    # whole cabin rumbles slightly
    return d, p, props


# ------------------------------------------------------------ shots ---
def s01_couch(n):
    S.living_room()
    d = du((-0.78, 0.85, 0.3), seated=True, rot_z=R(-10))
    o = opa((0.85, 0.85, 0.3), seated=True, rot_z=R(12))
    bpy = C.bpy
    nose = [x for x in bpy.data.objects if x.name.startswith("nose") and x.parent == d.head][0]

    home = Vector((-0.78, 0.85, 0.3))
    BX, HX = R(22), R(24)
    # clear the left half of the table top for the line
    for ob in list(bpy.data.objects):
        p0 = ob.matrix_world.translation
        if ob.type == 'MESH' and -0.85 < p0.x < 0.15 and -1.0 < p0.y < -0.2 and 0.66 < p0.z < 1.0:
            bpy.data.objects.remove(ob)
    d.root.location = (0, 0, 0)
    d.body.rotation_euler = (BX, 0, 0)
    d.head.rotation_euler = (HX, 0, 0)
    bpy.context.view_layer.update()
    OFF = nose.matrix_world.translation.copy()
    RY, RZ = -0.52 - OFF.y, 0.93 - OFF.z

    def nose_at(x):
        d.root.location = (x, RY, RZ)
        d.body.rotation_euler = (BX, 0, 0)
        d.head.rotation_euler = (HX, 0, 0)
        bpy.context.view_layer.update()
        return nose.matrix_world.translation.copy()

    # --- the line: du slides along it (left -> right), it shrinks toward its right end
    X0, X1 = -0.45, 0.0
    pa, pb = nose_at(X0), nose_at(X1)
    top = 0.647
    ly = (pa.y + pb.y) / 2
    white = C.clay("powder", (1.0, 1.0, 1.0), rough=0.9, bump=0.0)
    white.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1)
    white.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.35
    anchor = C.empty((pb.x + 0.04, ly, top), "line_anchor")  # right end; line shrinks toward it
    L = pb.x + 0.04 - (pa.x - 0.04)
    line = C.box((pb.x + 0.04 - L / 2, ly, top + 0.012), (L, 0.09, 0.035), white, anchor, bevel=0.01, name="line")
    C.key_idx(anchor, "scale", 0, [(1, 1.0), (3, 1.0), (14, 0.02)])
    C.keys(anchor, "scale", [(15, (0.02, 1, 1)), (16, (0, 0, 0))])
    # dark mirror tray under the lines so the powder reads
    tray_m = C.clay("tray", (0.06, 0.06, 0.08), rough=0.08, bump=0)
    C.box(((pa.x + pb.x) / 2 + 0.05, ly - 0.1, top - 0.004), (L + 0.3, 0.55, 0.02), tray_m, bevel=0.008, name="tray")
    # second, untouched line for Opa + bank card + spilled powder
    C.box(((pa.x + pb.x) / 2 + 0.05, ly - 0.2, top + 0.012), (L * 0.8, 0.06, 0.024), white, bevel=0.01, name="line2")
    C.box((pb.x + 0.35, ly - 0.05, top + 0.006), (0.3, 0.19, 0.012), C.clay("card", (0.1, 0.45, 0.9), bump=0),
          bevel=0.01, name="card", rot=(0, 0, R(20)))
    for i, (dx, dy) in enumerate([(0.1, 0.1), (0.25, -0.12), (-0.1, -0.25), (0.4, 0.15)]):
        C.sphere((pb.x + dx, ly + dy, top), 0.018, (1.4, 1, 0.4), white, name="crumb")

    # --- rolled banknote under the nose, parented to the head in the leaned pose
    p = nose_at(X0)
    note_m = C.clay("banknote", (0.25, 0.75, 0.3), rough=0.6, bump=0.02)
    tube = C.cyl((p.x, p.y + 0.02, (p.z + top) / 2 - 0.02), 0.045, p.z - top - 0.02, note_m, name="tube", verts=16)
    C.cyl((p.x, p.y + 0.02, (p.z + top) / 2 - 0.02), 0.048, 0.05, C.clay("noteband", (0.85, 0.75, 0.3), bump=0),
          tube, name="tubeband", verts=16)
    C._parent_keep(tube, d.head)
    C.keys(tube, "scale", [(1, (1, 1, 1)), (15, (1, 1, 1)), (16, (0, 0, 0))])
    # hand holding it (right arm reaches to the face while leaned)
    d.arm(0, [(1, (R(-30), 0, R(-8))), (15, (R(-30), 0, R(-8))), (19, (R(-20), 0, R(-10))), (n, (0, 0, R(-5)))])

    # --- body: slide along the line hunched over the table, then get flung back into the couch
    C.keys(d.root, "location", [(1, (X0, RY, RZ)), (3, (X0, RY, RZ)), (14, (X1, RY, RZ)),
                                (18, tuple(home + Vector((0, 0.08, 0.12)))), (21, tuple(home)), (n, tuple(home))])
    C.key_idx(d.body, "rotation_euler", 0, [(1, BX), (14, BX), (18, R(-14)), (22, R(-4)), (26, R(-8)), (n, R(-6))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, HX), (14, HX), (18, R(-25)), (22, R(-6)), (26, R(-14)), (n, R(-8))])
    d.pupil_size([(1, 0.7), (15, 0.7), (18, 1.45), (22, 1.3), (n, 1.35)])
    d.lids_to([(1, 0.55), (15, 0.55), (17, 0.0), (n, 0.02)])
    d.wobble(26, n, amp=0.07, period=8, axis=1)
    # powder on the nose tip + white puff
    d.root.location = home
    d.body.rotation_euler = (0, 0, 0)
    d.head.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    tip = nose.matrix_world @ Vector((0, -0.13, -0.06))
    dust = C.sphere(tuple(tip), 0.045, (1.3, 0.8, 0.7), white, name="nosedust")
    C._parent_keep(dust, nose)
    C.keys(dust, "scale", [(1, (0, 0, 0)), (15, (0, 0, 0)), (17, (1.2, 0.7, 0.8))])
    rnd = random.Random(7)
    for i in range(9):
        a = i / 9 * 2 * math.pi
        pf = C.sphere(tuple(tip), 0.06, (1, 1, 1), white, name="puff")
        C._parent_keep(pf, d.head)
        off = Vector((math.cos(a) * 0.35, -0.15 - rnd.uniform(0, 0.2), math.sin(a) * 0.3))
        C.keys(pf, "scale", [(1, (0, 0, 0)), (16, (0, 0, 0)), (18, (1, 1, 1)), (24, (0.6, 0.6, 0.6)), (27, (0, 0, 0))])
        C.keys(pf, "location", [(16, pf.location.copy()), (24, pf.location + off)])
    # --- Opa: watches, then fist pump, grins, nods
    o.arm(0, [(1, (0, 0, 0)), (22, (0, 0, 0)), (28, (R(-155), 0, R(12))), (34, (R(-140), 0, R(12))),
              (40, (R(-160), 0, R(12))), (n, (R(-150), 0, R(12)))])
    o.nod(28, n, amp=0.08, period=10)
    o.look([(1, (-30, -20)), (18, (-30, -20)), (22, (-15, 0))])
    # --- camera: close on the table (instantly readable), then pull back to the couch
    mx = (pa.x + pb.x) / 2
    c, tgt = cam((mx + 0.6, ly - 2.4, 1.05), (mx, ly + 0.1, 0.95), 30,
                 [(1, (mx + 0.6, ly - 2.4, 1.05)), (14, (mx + 0.5, ly - 2.2, 1.0)), (17, (mx + 0.7, ly - 2.6, 1.5)),
                  (30, (-0.1, -5.6, 2.0)), (n, (-0.3, -4.8, 2.05))])
    C.keys(tgt, "location", [(1, (mx, ly + 0.1, 0.95)), (14, (mx + 0.05, ly + 0.1, 0.95)),
                             (17, (-0.6, 0.2, 1.7)), (30, (0, 0.6, 1.7))])


def s02_car_outside(n):
    S.street_set()
    S.car2((3.4, -4.6, 0), rot_z=R(90))
    d = du((-0.6, -1.2, 0.16), rot_z=R(10))
    d.sweat(3)
    d.pupil_size([(1, 1.3)])
    d.wobble(1, n, amp=0.07, period=14, axis=1)
    C.key_idx(d.body, "rotation_euler", 1, [(1, R(-4)), (12, R(4)), (24, R(-4)), (36, R(4)), (48, R(-4))])
    d.arm(1, [(1, (0, 0, R(15))), (10, (R(-10), 0, R(40))), (20, (0, 0, R(15))), (30, (R(-10), 0, R(40))), (n, (0, 0, R(15)))])
    d.look([(1, (20, 0)), (20, (-20, 0)), (34, (10, 5))])
    cam((0.6, -11.5, 2.4), (0.6, 0.5, 2.3), 30, [(1, (0.6, -11.5, 2.4)), (n, (0.2, -9.6, 2.25))])


def s03_du_normal(n):
    S.street_set()
    d = du((0, -0.8, 0.16), lids=0.0)
    d.sweat(3)
    d.pupil_size([(1, 1.32)])
    d.mouth.scale = (1.3, 1, 1.45)  # forced grin
    # left eye twitches (lid flutter), head jitter
    lid = d.lids[0]
    C.key_idx(lid, "rotation_euler", 0, [(1, R(-45)), (14, R(-45)), (16, R(20)), (18, R(-45)), (28, R(-45)),
                                          (30, R(25)), (32, R(-45))])
    d.lids = []
    d.wobble(1, n, amp=0.025, period=4, axis=2)
    hw = head_world(d)
    cam((0, hw.y - 4.6, hw.z + 0.05), (0, hw.y, hw.z - 0.15), 42,
        [(1, (0, hw.y - 4.6, hw.z + 0.05)), (n, (0, hw.y - 3.7, hw.z))])


def s04_mirrors(n):
    d, p, props = interior(n)
    m = props['mirror']
    C.key_idx(m, "rotation_euler", 2, [(1, 0), (12, 0), (20, R(40)), (28, R(-40)), (36, R(30)), (44, R(-50)),
                                         (52, R(200)), (n, R(200))])
    C.key_idx(props['freshener'], "rotation_euler", 1, [(f, R(18) * math.sin(f / 4)) for f in range(1, n + 1, 4)])
    d.arm(1, [(1, (R(-55), 0, R(12))), (10, (R(-165), 0, R(-28))), (n - 8, (R(-165), 0, R(-28))), (n, (R(-55), 0, R(12)))])
    d.pupil_size([(1, 1.3)])
    d.look([(1, (-25, 15))])
    C.key_idx(p.head, "rotation_euler", 2, [(1, 0), (24, 0), (34, R(-28)), (n, R(-28))])
    p.look([(1, (0, 0)), (24, (0, 0)), (34, (25, 5))])
    cam((0, -3.0, 2.35), (0, 0.4, 2.15), 24, [(1, (0, -3.0, 2.35)), (n, (0, -2.7, 2.3))])


def s05_glasses(n):
    d, p, props = interior(n)
    d.pupil_size([(1, 1.3)])
    d.arm(1, [(1, (R(-55), 0, R(12))), (12, (R(-110), 0, R(-70))), (n, (R(-110), 0, R(-70)))])
    C.key_idx(d.head, "rotation_euler", 2, [(1, 0), (12, R(-20))])
    g = p.glasses
    C.key_idx(g, "rotation_euler", 1, [(1, 0), (22, 0), (28, R(28)), (n, R(28))])
    C.key_idx(g, "location", 2, [(1, g.location[2]), (22, g.location[2]), (28, g.location[2] - 0.09)])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (28, b.location[2]), (34, b.location[2] - 0.07)])
    p.lids_to([(1, 0), (28, 0), (34, 0.3)])
    hw = head_world(p)
    cam((0.2, hw.y - 3.1, hw.z + 0.1), (0.35, hw.y, hw.z - 0.15), 32,
        [(1, (0.2, hw.y - 3.1, hw.z + 0.1)), (n, (0.4, hw.y - 2.5, hw.z + 0.05))])


def s06_autobahn50(n):
    S.autobahn(n, -0.07)
    me = S.car2((3.6, 0, 0))
    C.key_idx(me, "location", 2, [(f, 0.015 * ((f // 3) % 2)) for f in range(1, n + 1, 3)])
    for i, (x, col, off) in enumerate([(0, (0.85, 0.1, 0.1), 2), (-3.6, (0.15, 0.3, 0.8), 22), (0, (0.95, 0.75, 0.1), 42)]):
        c = S.car2((x, 60, 0), color=col, sign=False, name="fast%d" % i, plate="B-RS %d" % (100 + i))
        C.keys(c, "location", [(1 + off, (x, 60, 0)), (20 + off, (x, -70, 0))])
        C.set_linear(c)
    cam((8.0, -9.0, 3.4), (3.6, 1.0, 1.0), 32, [(1, (8.0, -9.0, 3.4)), (n, (7.0, -7.4, 3.0))])


def s07_pruefer_stare(n):
    """'Der Prüfer schaut dir tief in die Augen': he turns to the lens, the camera crawls into his eyes
    (extreme close-up, eyes fill the frame, veins creep in), then pulls back for 'Warum schwitzen Sie so?'."""
    d, p, props = interior(n)
    t0 = seg_f("P1")
    # head + eyes: from the road straight into the lens, then lean in
    C.key_idx(p.head, "rotation_euler", 2, [(1, R(22)), (8, R(22)), (17, 0)])
    p.look([(1, (28, -4)), (8, (28, -4)), (15, (0, 0))])
    p.pupil_size([(1, 1.0), (20, 1.0), (44, 0.82), (n, 0.82)])
    p.lids_to([(1, 0.05), (20, 0.05), (40, 0.14), (n, 0.14)])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (20, b.location[2]), (44, b.location[2] - 0.07)])
        C.key_idx(b, "rotation_euler", 1, [(1, 0), (20, 0), (44, R(-14) if b.location[0] < 0 else R(14))])
    # pupils contract to pin points while he stares
    for ig in p.pupils:
        for ch in ig.children:
            if ch.name.startswith("pupil"):
                C.keys(ch, "scale", [(1, (1, 1, 1)), (24, (1, 1, 1)), (40, (0.55, 0.55, 1.01)), (n, (0.55, 0.55, 1.01))])
    p.lids = []  # no blinking: he does not blink
    # bloodshot eyes: thin red veins that grow in during the push
    vein_m = C.clay("vein", (0.8, 0.08, 0.08), rough=0.4, bump=0)
    rnd = random.Random(4)
    C.bpy.context.view_layer.update()
    for ep in p.eyes:
        c = ep.matrix_world.translation.copy()
        er = 0.2
        for i in range(8):
            ang = rnd.uniform(0, 2 * math.pi)
            d0 = Vector((math.cos(ang) * 0.95, -0.28, math.sin(ang) * 0.95)).normalized()
            d1 = Vector((math.cos(ang) * 0.6, -0.8, math.sin(ang) * 0.6)).normalized()
            p0, p1 = c + d0 * er * 1.0, c + d1 * er * 1.0
            v = C.capsule(tuple(p0), tuple(p1), 0.0065, vein_m, None, "vein")
            C._parent_keep(v, ep)
            C.keys(v, "scale", [(1, (0, 0, 0)), (22 + i * 2, (0, 0, 0)), (32 + i * 2, (1, 1, 1))])
    # camera: medium -> both eyes ('tief') -> crawl into one eye ('Augen') -> hold -> snap back for the line
    sc = C.bpy.context.scene
    sc.frame_set(44)
    e = (p.eyes[0].matrix_world.translation + p.eyes[1].matrix_world.translation) / 2
    e1 = p.eyes[0].matrix_world.translation.copy()  # one eye fills the frame
    if e1.x > e.x:
        e1 = p.eyes[1].matrix_world.translation.copy()
    sc.frame_set(1)
    hw = head_world(p)
    far = (hw.x - 0.15, hw.y - 4.2, hw.z + 0.05)
    both = (e.x, e.y - 2.15, e.z + 0.03)
    one = (e1.x, e1.y - 1.0, e1.z)
    c, tgt = cam(far, (hw.x, hw.y, hw.z - 0.15), 40, [(1, far), (17, (hw.x - 0.1, hw.y - 3.8, hw.z + 0.05)), (30, both),
                                                     (44, one), (t0, (one[0], one[1] + 0.06, one[2])),
                                                     (t0 + 5, (hw.x - 0.1, hw.y - 2.9, hw.z)), (n, (hw.x - 0.1, hw.y - 2.7, hw.z))],
                 fstop=5.6)
    C.keys(tgt, "location", [(1, (hw.x, hw.y, hw.z - 0.15)), (17, (hw.x, hw.y, hw.z - 0.1)), (30, tuple(e)),
                             (44, tuple(e1)), (t0, tuple(e1)), (t0 + 5, (hw.x, hw.y, hw.z - 0.15))])
    C.keys(c.data, "lens", [(1, 40), (17, 40), (30, 50), (44, 50), (t0, 52), (t0 + 5, 40)])
    # tiny tremor while holding on the eye
    for f in range(45, t0, 2):
        k = (f - 44) / (t0 - 44)
        c.location = (one[0] + rnd.uniform(-0.004, 0.004), one[1] + 0.06 * k, one[2] + rnd.uniform(-0.004, 0.004))
        c.keyframe_insert("location", frame=f)
    speak(p, "P1")


def s08_du_sitzheizung(n):
    d, p, props = interior(n)
    d.sweat(6, seed=9)
    d.pupil_size([(1, 1.3)])
    d.lids_to([(1, 0.0)])
    speak(d, "N8", amp=1.2)
    d.wobble(1, n, amp=0.05, period=6, axis=2)
    for b in d.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.05)])
    hw = head_world(d)
    cam((hw.x, hw.y - 3.5, hw.z), (hw.x, hw.y, hw.z - 0.15), 40, [(1, (hw.x, hw.y - 3.5, hw.z)), (n, (hw.x, hw.y - 3.1, hw.z))])


def s09_pruefer_keine(n):
    d, p, props = interior(n)
    C.key_idx(p.head, "rotation_euler", 2, [(1, R(-14))])
    p.look([(1, (22, 0))])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.06)])
        C.key_idx(b, "rotation_euler", 1, [(1, R(-12) if b.location.x < 0 else R(12))])
    p.lids_to([(1, 0.3)])
    speak(p, "P2")
    hw = head_world(p)
    c, tgt = cam((hw.x - 0.15, hw.y - 3.4, hw.z), (hw.x, hw.y, hw.z - 0.15), 40)
    C.shake(c, F(2.0), n, amp=0.035)


def s10_du_phone(n):
    d, p, props = interior(n)
    d.sweat(4)
    d.pupil_size([(1, 1.3)])
    hw = head_world(d)
    ph = C.phone((hw.x + 0.05, hw.y - 1.0, hw.z - 0.85))
    ph.rotation_euler[0] = R(-30)
    for side, rz in ((0, R(30)), (1, R(-30))):
        d.arm(side, [(1, (R(-62), 0, rz))])
    d.arm(1, [(f, (R(-62 - 4 * (f % 2)), 0, R(-30))) for f in range(1, n + 1, 3)])  # typing
    C.key_idx(d.head, "rotation_euler", 0, [(1, R(16)), (24, R(16)), (28, R(0)), (n, R(16))])
    d.look([(1, (0, -25)), (24, (0, -25)), (27, (-25, 5)), (31, (0, -25))])
    cam((hw.x + 0.25, hw.y - 3.5, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.5), 38)


def s11_heinz_regelt(n):
    S.living_room()
    o = opa((0.0, 0.9, 0.3), seated=True)
    hw = head_world(o)
    ph = C.phone((hw.x - 0.45, hw.y - 0.75, hw.z - 0.35))
    ph.rotation_euler[2] = R(-20)
    o.arm(0, [(1, (R(-110), 0, R(25)))])
    o.arm(1, [(1, (0, 0, 0)), (8, (R(-150), 0, R(-12))), (n, (R(-150), 0, R(-12)))])
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.04)])
    o.lids_to([(1, 0.35), (10, 0.45)])
    o.nod(8, n, amp=0.1, period=8)
    o.mouth.scale = (1.15, 1, 1.2)
    cam((0, hw.y - 3.6, hw.z - 0.3), (0, hw.y, hw.z - 0.35), 40,
        [(1, (0, hw.y - 4.0, hw.z - 0.3)), (n, (0, hw.y - 3.0, hw.z - 0.25))])


def s12_rollator(n):
    S.autobahn(n, -0.07)
    me = S.car2((3.6, 0, 0))
    o = opa((5.5, -0.3, 0))
    C.rollator((5.5, -1.05, 0), parent=o.root)
    # walking bob + waddle
    C.key_idx(o.root, "location", 2, [(f, 0.06 * ((f // 4) % 2)) for f in range(1, n + 1, 4)])
    C.key_idx(o.body, "rotation_euler", 1, [(f, R(4) * (1 if (f // 8) % 2 else -1)) for f in range(1, n + 1, 8)])
    for side in (0, 1):
        o.arm(side, [(1, (R(-50), 0, 0))])
    # knock knock on the window
    o.arm(0, [(1, (R(-50), 0, 0)), (30, (R(-50), 0, 0)), (36, (R(-70), 0, R(-80))), (40, (R(-70), 0, R(-60))),
              (44, (R(-70), 0, R(-80))), (48, (R(-70), 0, R(-60))), (56, (R(-50), 0, 0))])
    C.key_idx(o.head, "rotation_euler", 2, [(1, 0), (24, R(-28)), (n, R(-28))])
    cam((10.5, -5.5, 2.4), (4.9, 0, 1.4), 34, [(1, (10.5, -5.5, 2.4)), (n, (9.2, -4.0, 2.2))])


def _pruefer_to_window(n, seg):
    d, p, props = interior(n)
    C.key_idx(p.head, "rotation_euler", 2, [(1, R(45))])
    speak(p, seg)
    hw = head_world(p)
    cam((hw.x - 0.3, hw.y - 3.4, hw.z + 0.1), (hw.x + 0.15, hw.y, hw.z - 0.15), 40)
    return p


def s13_pruefer_wer(n):
    p = _pruefer_to_window(n, "P3")
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    p.lids_to([(1, 0.2)])


def s15_pruefer_seitwann(n):
    p = _pruefer_to_window(n, "P4")
    p.pupil_size([(1, 0.55)])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.06)])


def _opa_at_window(n, seg):
    S.autobahn(n, -0.07, sun_e=1.5)
    S.car_interior2()
    o = opa((2.55, 0.35, -0.2), rot_z=R(-90))
    C.rollator((3.3, 0.35, -0.2))
    speak(o, seg)
    hw = head_world(o)
    cam((-0.7, 0.0, hw.z + 0.05), (hw.x, hw.y, hw.z - 0.2), 30)
    return o


def s14_opa_fahrlehrer(n):
    o = _opa_at_window(n, "O1")
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.03)])
    o.nod(1, n, amp=0.05, period=12)


def s16_opa_1971(n):
    o = _opa_at_window(n, "O2")
    end = seg_f("O2") + int(SEGS["O2"]["end"] * 0 + (SEGS["O2"]["end"] - SEGS["O2"]["start"]) * FPS)
    # wink at the end
    C.key_idx(o.lids[1], "rotation_euler", 0, [(1, R(-45) + R(135) * 0.25), (end, R(-45) + R(135) * 0.25),
                                                (end + 3, R(88)), (end + 12, R(88)), (end + 15, R(-45) + R(135) * 0.25)])
    o.lids = []
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (end, 0), (end + 4, R(10))])


def s17_bestanden(n):
    S.street_set()
    d = du((-0.85, -0.8, 0.16), lids=0.0)
    p = pruefer((1.05, -0.6, 0.16), rot_z=R(-15))
    d.pupil_size([(1, 1.3)])
    d.mouth.scale = (1.35, 1, 1.6)
    d.arm(1, [(1, (R(-165), 0, R(-10)))])
    hand = head_world(d, 0.0)
    card = [C.box((hand.x + 0.7, hand.y - 0.2, hand.z + 1.05), (0.75, 0.04, 0.48), C.clay("card", (0.95, 0.6, 0.75)), bevel=0.04),
            S.sign_text("FÜHRERSCHEIN", (hand.x + 0.75, hand.y - 0.23, hand.z + 1.12), 0.085, (0.1, 0.1, 0.3), extrude=0.003),
            C.box((hand.x + 0.45, hand.y - 0.23, hand.z + 0.98), (0.18, 0.01, 0.2), C.clay("photo", (0.6, 0.7, 0.85), bump=0), bevel=0.01)]
    for o_ in card:
        C._parent_keep(o_, d.arms[1])
    C.key_idx(d.root, "location", 2, [(f, 0.16 + 0.3 * abs(math.sin(f / 5))) for f in range(1, n + 1, 2)])
    for side, rz in ((0, R(40)), (1, R(-40))):
        p.arm(side, [(f, (R(-80), 0, rz if (f // 4) % 2 else rz * 0.25)) for f in range(1, n + 1, 4)])
    p.mouth.scale = (1.1, 1, 1.2)
    C.confetti((0, -0.6, 2.6), n=140, f0=1, f1=n)
    cam((0, -8.8, 2.5), (0.1, -0.3, 2.0), 38, [(1, (0, -8.8, 2.5)), (n, (0, -7.8, 2.4))])


def s18_kegeln(n):
    S.bowling2()
    o = opa((-0.95, -2.0, 0), rot_z=R(10))
    p = pruefer((0.95, -2.0, 0), rot_z=R(-10))
    ball = C.sphere((1.6, -2.2, 0.95), 0.22, mat=C.clay("ball", (0.1, 0.2, 0.75), gloss=True), name="ball")
    p.arm(1, [(1, (R(-20), 0, 0)), (28, (R(35), 0, 0)), (40, (R(-75), 0, 0)), (52, (R(-20), 0, 0))])
    C.key_idx(p.body, "rotation_euler", 0, [(1, 0), (28, R(-6)), (40, R(12)), (52, 0)])
    C.keys(ball, "location", [(1, (1.6, -2.2, 0.95)), (28, (1.6, -1.7, 1.1)), (40, (1.2, -2.7, 0.5)),
                              (44, (0.6, -1.0, 0.22)), (80, (0.0, 6.9, 0.22))])
    C.keys(ball, "rotation_euler", [(44, (0, 0, 0)), (80, (R(-1400), 0, 0))])
    for i in range(10):
        pin = C.bpy.data.objects["pin%d" % i]
        rx = R(-70 - 20 * (i % 3))
        ry = R(35 * ((i % 4) - 1.5))
        C.keys(pin, "rotation_euler", [(78 + i // 3, (0, 0, 0)), (86 + i // 3, (rx, ry, R(20 * i)))])
        C.keys(pin, "location", [(78 + i // 3, tuple(pin.location)),
                                 (86 + i // 3, tuple(pin.location + Vector((0.3 * ((i % 4) - 1.5), 0.6, 0))))])
    # both look at the pins, then cheer, hug-lean, high-five
    for c in (o, p):
        c.look([(1, (0, 10)), (44, (0, 10)), (60, (0, 18)), (88, (0, 0))])
        c.arm(0, [(1, (0, 0, 0)), (84, (0, 0, 0)), (90, (R(-165), 0, R(15))), (n, (R(-160), 0, R(15)))])
        c.lids_to([(1, 0.2), (84, 0.2), (88, 0.0)])
        c.nod(90, n, amp=0.1, period=10)
        c.mouth.scale = (1, 1, 1)
        c.mouth.keyframe_insert("scale", frame=84)
        c.mouth.scale = (1.25, 1, 1.6)
        c.mouth.keyframe_insert("scale", frame=88)
    o.arm(1, [(1, (0, 0, 0)), (84, (0, 0, 0)), (90, (R(-165), 0, R(-15)))])
    C.key_idx(o.root, "location", 2, [(f, 0.25 * abs(math.sin(f / 5))) for f in range(88, n + 1, 2)])
    cam((0.0, -9.0, 2.6), (0.0, 0.5, 1.6), 32, [(1, (0.0, -9.0, 2.6)), (44, (0.0, -8.0, 2.4)), (84, (0.0, 2.0, 1.4)),
                                                 (96, (0.0, -7.6, 2.4)), (n, (0.0, -7.2, 2.4))])


# ------------------------------------------------------------ main ---
if __name__ == "__main__":
    shot = sys.argv[1]
    out = sys.argv[2]
    still = int(sys.argv[sys.argv.index("--still") + 1]) if "--still" in sys.argv else None
    SHOT = RANGES[shot]
    n = SHOT["frames"]
    C.reset()
    sc = C.bpy.context.scene
    sc.render.fps = FPS
    globals()[shot](n)
    for c in char2.ALL:
        c.idle(n)
    tgt = C.bpy.data.objects.get("cam_target")
    if tgt and not (tgt.animation_data and tgt.animation_data.action):
        drift(tgt, n)
    # subsurface is the slowest part of the render and barely visible on matte clay
    for m in C.bpy.data.materials:
        if m.node_tree and "Principled BSDF" in m.node_tree.nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
