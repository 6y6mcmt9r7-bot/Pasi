"""EP02 'Wenn du auf Pilzen bist und Elternabend hast' – shot builder (Blender, clay look, 24 fps).

Usage: python3 shots_ep02.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Same cast/look as EP01 (shots2.py) + Frau Schröder.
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
import sets_ep02 as E  # noqa: E402
import timeline_ep02 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep02-elternabend", "audio")
SEGS, _ = T.layout()
RANGES = {r["shot"]: r for r in T.shot_ranges()[0]}
SHOT = None


def F(t):
    return int(round(t * FPS)) + 1


def seg_f(seg_id):
    return F(SEGS[seg_id]["start"] - SHOT["start"])


def word_f(src, word_start):
    """Frame (in the current shot) at which a word that starts at word_start (source seconds) is heard."""
    for sid, s in SEGS.items():
        if s["src"] == src and s["src_start"] - 0.05 <= word_start < s["src_end"]:
            return F(s["start"] + word_start - s["src_start"] - SHOT["start"])
    raise KeyError(word_start)


# ------------------------------------------------------------ cast ---
def du(loc=(0, 0, 0), **k):
    k.setdefault("lids", 0.18)
    return Char("du", loc, pants=(0.5, 0.5, 0.52), seed=2, tired=True, pupils=0.12, piercing=True, **k)


def opa(loc=(0, 0, 0), **k):
    k.setdefault("lids", 0.25)
    return Char("opa", loc, skin=(0.88, 0.62, 0.48), top=(0.45, 0.5, 0.32), pants=(0.4, 0.35, 0.3),
                shoes=(0.3, 0.2, 0.15), hair='old', mustache=(0.93, 0.93, 0.92), cap=True, belly=1.1, pupils=0.085,
                hearing_aid=True, outfit='cardigan', **k)


def lehrerin(loc=(0, 0, 0), **k):
    k.setdefault("lids", 0.32)
    return Char("ls", loc, skin=(0.9, 0.7, 0.58), top=(0.5, 0.22, 0.5), pants=(0.2, 0.2, 0.28), shoes=(0.25, 0.12, 0.1),
                hair='bun', glasses=True, pupils=0.08, iris=(0.25, 0.4, 0.7), outfit='cardigan', seed=5, **k)


def parent_npc(loc, i, **k):
    tops = [(0.85, 0.45, 0.15), (0.2, 0.6, 0.55), (0.75, 0.75, 0.8), (0.6, 0.15, 0.2)]
    skins = [(0.85, 0.6, 0.45), (0.6, 0.4, 0.28), (0.92, 0.75, 0.62), (0.78, 0.52, 0.36)]
    hairs = ['neat', 'curly', 'bun', 'neat']
    return Char("p%d" % i, loc, skin=skins[i % 4], top=tops[i % 4], hair=hairs[i % 4], seed=10 + i, pupils=0.09,
                lids=0.3, glasses=(i == 2), outfit='hoodie' if i % 2 else 'cardigan', **k)


# ------------------------------------------------------------ lip sync ---
_ENV = {}


def _source_env(src):
    if src not in _ENV:
        path = os.path.join(AUDIO, src + ".mp3")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
        hop = 16000 // FPS
        n = len(x) // hop
        rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1))
        ref = np.percentile(rms[rms > 0.01], 90) if np.any(rms > 0.01) else 1
        _ENV[src] = np.clip((rms / ref - 0.12) / 0.75, 0, 1)
    return _ENV[src]


def speak(char, seg_id, amp=1.0):
    s = SEGS[seg_id]
    f0 = seg_f(seg_id)
    if not os.path.exists(os.path.join(AUDIO, s["src"] + ".mp3")):  # preview without the takes
        char.talk(f0, f0 + int((s["src_end"] - s["src_start"]) * FPS))
        return
    env = _source_env(s["src"])
    a, b = int(s["src_start"] * FPS), int(s["src_end"] * FPS)
    vals = list(np.clip(env[a:b] * amp, 0, 1.2))
    vals = [v * (1.0 if i % 3 else 0.55) for i, v in enumerate(vals)]
    char.lipsync(vals, f0)


# ------------------------------------------------------------ camera ---
def cam(loc, target, lens=40, moves=None, fstop=2.8):
    c, tgt = C.camera(loc, target, lens)
    c.data.dof.aperture_fstop = fstop
    if moves:
        C.keys(c, "location", moves)
    return c, tgt


def drift(tgt, n, amp=0.02, seed=1):
    rnd = random.Random(seed)
    base = tgt.location.copy()
    for f in range(1, n + 24, 18):
        tgt.location = base + Vector((rnd.uniform(-amp, amp), 0, rnd.uniform(-amp, amp)))
        tgt.keyframe_insert("location", frame=f)
    tgt.location = base


def head_world(c, dz=0.0):
    C.bpy.context.view_layer.update()
    return c.root.matrix_world @ Vector((0, 0, c.hz + dz))


def walk(char, pairs, bob=0.07, step=6):
    """Keys root location along (frame, (x,y,z)) with a stepping bob and body sway."""
    C.keys(char.root, "location", pairs)
    f0, f1 = pairs[0][0], pairs[-1][0]
    for f in range(f0, f1 + 1, step // 2):
        up = (f - f0) // (step // 2) % 2 == 0
        char.body.location[2] = bob if up else 0.0
        char.body.keyframe_insert("location", index=2, frame=f)
        char.body.rotation_euler[1] = R(3) if (f - f0) // step % 2 else R(-3)
        char.body.keyframe_insert("rotation_euler", index=1, frame=f)
    char.body.location[2] = 0
    char.body.keyframe_insert("location", index=2, frame=f1 + 3)
    char.body.rotation_euler[1] = 0
    char.body.keyframe_insert("rotation_euler", index=1, frame=f1 + 3)


# ------------------------------------------------------------ props ---
def cake(loc, parent=None):
    g = C.empty(loc, "cake", parent)
    x, y, z = loc
    C.cyl((x, y, z + 0.02), 0.42, 0.04, C.clay("plate", (0.97, 0.97, 0.97), bump=0), g, verts=40, bevel=0.01)
    C.cyl((x, y, z + 0.16), 0.34, 0.24, C.clay("sponge", (0.55, 0.32, 0.18), bump=0.1), g, verts=40, bevel=0.03)
    C.cyl((x, y, z + 0.3), 0.35, 0.05, C.clay("cream", (0.98, 0.95, 0.88), bump=0.05), g, verts=40, bevel=0.025)
    for i in range(8):
        a = i / 8 * 2 * math.pi
        C.sphere((x + math.cos(a) * 0.27, y + math.sin(a) * 0.27, z + 0.35), 0.045, (1, 1, 1),
                 C.clay("cream", (0.98, 0.95, 0.88), bump=0.05), g, name="dollop")
    E.mushroom((x, y, z + 0.32), 0.22, cap=(0.85, 0.1, 0.1), parent=g, seed=3)
    S.sign_text("LIEBE", (x, y - 0.35, z + 0.17), 0.08, (0.95, 0.2, 0.4), parent=g)
    return g


def door(loc, rot_z=0.0):
    """Door in a frame; returns hinge empty (rotate z to open). Backlit opening."""
    x, y, z = loc
    fr = C.clay("doorframe2", (0.95, 0.95, 0.93), bump=0)
    C.box((x - 0.75, y, 1.35), (0.12, 0.25, 2.7), fr, bevel=0.02)
    C.box((x + 0.75, y, 1.35), (0.12, 0.25, 2.7), fr, bevel=0.02)
    C.box((x, y, 2.75), (1.62, 0.25, 0.12), fr, bevel=0.02)
    hinge = C.empty((x - 0.68, y - 0.02, 0), "door_hinge")
    leaf = C.box((x, y - 0.02, 1.33), (1.34, 0.07, 2.62), C.clay("doorleaf", (0.35, 0.55, 0.75), bump=0.03), hinge, 0.02,
                 "doorleaf")
    C.sphere((x + 0.5, y - 0.08, 1.25), 0.05, (1, 1, 1), C.clay("knob", (0.85, 0.75, 0.4), gloss=True), hinge)
    C.box((x, y - 0.06, 2.0), (0.6, 0.01, 0.4), C.clay("doorsign", (0.97, 0.97, 0.9), bump=0), hinge, 0.01)
    S.sign_text("3b", (x, y - 0.075, 1.93), 0.18, (0.2, 0.2, 0.25), parent=hinge)
    # bright hallway behind
    C.box((x, y + 0.6, 1.35), (1.4, 0.05, 2.6), C.emit("hall", (1.0, 0.9, 0.7), 2.5), bevel=0)
    return hinge


def broom(loc, parent=None):
    g = C.empty(loc, "broom", parent)
    x, y, z = loc
    C.capsule((x, y, z), (x, y, z + 2.2), 0.03, C.clay("broomstick", (0.6, 0.42, 0.25), bump=0), g)
    C.box((x, y, z - 0.05), (0.7, 0.14, 0.12), C.clay("broomhead", (0.25, 0.25, 0.28), bump=0), g, 0.03)
    for i in range(12):
        C.box((x - 0.3 + i * 0.055, y, z - 0.18), (0.03, 0.1, 0.18), C.clay("bristle", (0.85, 0.7, 0.35), bump=0), g, 0)
    return g


def third_eye(char, f_open):
    """A third eye pops open in the middle of the forehead (built in head-local space)."""
    C.bpy.context.scene.frame_set(1)
    C.bpy.context.view_layer.update()
    M = char.head.matrix_world
    hz_l = char.hz - char.head.location[2] - (char.body.location[2] if False else 0)
    # head pivot sits 0.57 below the skull centre (hz = bz+1.62, pivot = bz+1.05)
    base = Vector((0, -0.49, 0.57 + 0.38))

    def W(v):
        return tuple(M @ (base + Vector(v)))
    piv = C.empty(W((0, 0, 0)), "eye3")
    white = C.clay("eyewhite", (0.97, 0.97, 0.96), rough=0.12, bump=0)
    C.sphere(W((0, 0, 0)), 0.16, (1, 1, 1), white, piv, name="eye3ball")
    C.sphere(W((0, -0.15, 0)), 0.085, (1, 0.35, 1), C.clay("eye3iris", (0.6, 0.2, 0.75), bump=0), piv, name="eye3iris")
    C.sphere(W((0, -0.178, 0)), 0.045, (1, 0.3, 1), C.clay("dark", (0.03, 0.025, 0.025), rough=0.25, bump=0), piv,
             name="eye3pupil")
    C.sphere(W((0.03, -0.19, 0.04)), 0.018, (1, 1, 1), C.emit("hl", (1, 1, 1), 3), piv, name="eye3hl")
    C._parent_keep(piv, char.head)
    C.keys(piv, "scale", [(1, (0, 0, 0)), (max(1, f_open - 1), (0, 0, 0)), (f_open + 3, (1.3, 1.3, 1.3)),
                          (f_open + 6, (1, 1, 1))])
    if f_open <= 1:
        C.keys(piv, "scale", [(1, (1, 1, 1))])
        piv.animation_data_clear()
        piv.scale = (1, 1, 1)
    return piv


# ------------------------------------------------------------ shots ---
def e01_schule(n):
    E.school_exterior()
    d = du((-4.5, 0.6, 0.0), rot_z=R(-60))
    walk(d, [(1, (-4.5, 0.6, 0.0)), (60, (-0.8, 0.9, 0.0))])
    C.key_idx(d.root, "rotation_euler", 2, [(1, R(-60)), (58, R(-60)), (66, R(0))])
    d.pupil_size([(1, 1.0)])
    d.arm(0, [(1, (R(-10), 0, 0)), (n, (R(-10), 0, 0))])
    d.look([(1, (-30, 5)), (60, (-30, 5)), (66, (0, 0))])
    d.sweat(2)
    cam((-2.0, -9.0, 2.2), (-1.5, 1.0, 2.0), 30, [(1, (-2.5, -9.0, 2.2)), (66, (-0.9, -7.0, 2.1)), (n, (-0.8, -6.4, 2.1))])
    tgt = C.bpy.data.objects["cam_target"]
    C.keys(tgt, "location", [(1, (-3.5, 1.0, 1.9)), (60, (-0.8, 1.0, 2.0)), (n, (-0.8, 1.0, 2.1))])


def e02_kueche(n):
    k = E.kitchen()
    o = opa((-0.6, 0.85, 0.0), rot_z=R(0))
    d = du((1.6, 0.4, 0.0), rot_z=R(-25))
    # flip the omelette at 'Omelett' and catch it
    f_om = word_f("narrator", 5.36)
    om = k["omelett"]
    z0 = om.location[2]
    C.key_idx(om, "location", 2, [(1, z0), (f_om - 2, z0), (f_om + 6, z0 + 0.9), (f_om + 14, z0)])
    C.key_idx(om, "rotation_euler", 0, [(f_om - 2, 0), (f_om + 14, R(360))])
    C.key_idx(k["pan"], "location", 2, [(f_om - 4, k["pan"].location[2]), (f_om - 2, k["pan"].location[2] - 0.06),
                                         (f_om, k["pan"].location[2] + 0.08), (f_om + 4, k["pan"].location[2])])
    o.arm(1, [(1, (R(-60), 0, R(-25))), (f_om - 4, (R(-60), 0, R(-25))), (f_om - 1, (R(-75), 0, R(-25))),
              (f_om + 3, (R(-50), 0, R(-25))), (n, (R(-60), 0, R(-25)))])
    # 'Für die Nerven': turns to du, thumbs up, wink
    f_nv = word_f("narrator", 6.83)
    C.key_idx(o.root, "rotation_euler", 2, [(1, 0), (f_nv - 6, 0), (f_nv, R(-35))])
    o.arm(0, [(1, (0, 0, 0)), (f_nv - 4, (0, 0, 0)), (f_nv + 2, (R(-150), 0, R(20))), (n, (R(-145), 0, R(20)))])
    o.look([(1, (0, -15)), (f_nv - 6, (0, -15)), (f_nv, (-15, 0))])
    if o.lids:
        C.key_idx(o.lids[1], "rotation_euler", 0, [(f_nv + 4, o._lid_open), (f_nv + 6, R(88)), (f_nv + 14, R(88)),
                                                    (f_nv + 17, o._lid_open)])
        o.lids = [o.lids[0]]
    d.look([(1, (35, -10))])
    d.pupil_size([(1, 1.0)])
    for st in k["steam"]:
        z = st.location[2]
        C.keys(st, "location", [(1, st.location.copy()), (n, st.location + Vector((0, 0, 1.2)))])
        C.keys(st, "scale", [(1, (0.6, 0.6, 0.6)), (n // 2, (1.4, 1.4, 1.4)), (n, (0, 0, 0))])
    cam((0.3, -6.2, 2.4), (0.2, 1.2, 1.6), 32, [(1, (0.3, -6.2, 2.4)), (f_om - 6, (-0.3, -4.6, 2.2)),
                                               (f_om + 10, (-0.5, -3.6, 2.0)), (f_nv, (0.2, -5.6, 2.3)), (n, (0.2, -5.2, 2.3))])
    tgt = C.bpy.data.objects["cam_target"]
    C.keys(tgt, "location", [(1, (0.2, 1.2, 1.7)), (f_om - 6, (-0.5, 1.5, 1.4)), (f_om + 10, (-0.6, 1.5, 1.4)),
                             (f_nv, (0.1, 0.9, 1.9))])


def classroom_with_du(n, du_loc=(-1.1, 0.05, 0.02), facing_board=False, parents=True, **kw):
    cls = E.classroom(n, **kw)
    ch = E.kid_chair((du_loc[0], du_loc[1] + 0.15, 0), R(180) if facing_board else 0.0, rgb=(0.95, 0.3, 0.6))
    d = du((du_loc[0], du_loc[1], du_loc[2]), seated=True, rot_z=R(180) if facing_board else 0.0)
    ps = []
    if parents:
        for i, (x, y) in enumerate([(-3.75, 0.9), (1.05, 0.9), (3.95, 2.1), (-3.05, 2.1)]):
            ps.append(parent_npc((x, y, 0.02), i, seated=True, rot_z=R(180)))
    return cls, ch, d, ps


def e03_stuhl(n):
    cls, ch, d, ps = classroom_with_du(n, trip_from=1, du_table=False)
    # the chair breathes (and du with it); walls breathe too
    f_at = word_f("narrator", 10.64)
    for f in range(1, n + 1, 6):
        amp = 0.04 if f < f_at - 6 else 0.11
        k = math.sin((f - 1) / 24 * 2 * math.pi)
        ch.scale = (1 + amp * k * 0.5, 1 + amp * k * 0.5, 1 + amp * k)
        ch.keyframe_insert("scale", frame=f)
        d.root.location[2] = 0.02 + 0.36 * amp * k
        d.root.keyframe_insert("location", index=2, frame=f)
    for w in cls["walls"]:
        E.breathe(w, 1, n, amp=0.015, period=30, axis=(1, 1, 0.5))
    d.look([(1, (0, -35)), (f_at - 8, (0, -35)), (f_at, (-10, -10))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, R(14)), (f_at - 8, R(14)), (f_at, R(0))])
    d.pupil_size([(1, 1.25), (f_at, 1.45)])
    d.lids_to([(1, 0.2), (f_at - 2, 0.2), (f_at + 2, 0.0)])
    d.lids = []
    cam((1.2, -4.2, 1.1), (-1.1, 0.1, 1.15), 28, [(1, (1.6, -4.6, 1.0)), (n, (0.6, -3.6, 1.05))])


def e04_kasse(n):
    cls = E.classroom(n)
    l = lehrerin((0.4, 3.3, 0.0), rot_z=R(0))
    speak(l, "L1")
    l.arm(0, [(1, (R(-20), 0, R(10))), (6, (R(-110), 0, R(60))), (n, (R(-110), 0, R(60)))])  # points at the board
    pointer = C.capsule((-0.65, 3.25, 2.1), (-1.6, 3.9, 2.6), 0.025, C.clay("pointer", (0.6, 0.42, 0.25), bump=0))
    C._parent_keep(pointer, l.arms[0])
    l.nod(10, n, amp=0.05, period=12)
    hw = head_world(l)
    cam((hw.x + 0.6, hw.y - 5.2, hw.z - 0.3), (hw.x - 0.2, hw.y, hw.z - 0.6), 30,
        [(1, (hw.x + 0.6, hw.y - 5.2, hw.z - 0.3)), (n, (hw.x + 0.4, hw.y - 4.4, hw.z - 0.2))])


def e05_tafel(n):
    cls = E.classroom(n)
    l = lehrerin((0.4, 3.3, 0.0))
    f_tr = word_f("narrator", 11.96)
    f_ey = word_f("narrator", 13.72)
    rnd = random.Random(2)
    for i, dr in enumerate(cls["drips"]):
        f0 = f_tr - 4 + i * 2
        z0 = dr.location[2]
        C.keys(dr, "scale", [(1, (0, 0, 0)), (f0, (0, 0, 0)), (f0 + 4, (1, 0.6, 1.2)), (f0 + 30, (0.8, 0.6, 3.5))])
        C.key_idx(dr, "location", 2, [(f0, z0), (f0 + 30, z0 - rnd.uniform(0.5, 1.0)), (n, z0 - rnd.uniform(1.2, 1.6))])
    third_eye(l, f_ey)
    l.look([(1, (0, 0))])
    # camera: board drips (wide) -> push onto her face for the third eye
    hw = head_world(l)
    cam((0.0, -2.0, 2.6), (0.0, 4.2, 2.4), 28, [(1, (0.0, -2.0, 2.6)), (f_ey - 10, (0.2, -0.5, 2.6)),
                                               (f_ey, (hw.x, hw.y - 3.2, hw.z + 0.2)), (n, (hw.x, hw.y - 2.8, hw.z + 0.2))])
    tgt = C.bpy.data.objects["cam_target"]
    C.keys(tgt, "location", [(1, (0.0, 4.2, 2.4)), (f_ey - 10, (0.2, 4.0, 2.4)), (f_ey, (hw.x, hw.y, hw.z + 0.15))])


def e06_sprecher(n):
    cls, ch, d, ps = classroom_with_du(n, facing_board=True)
    l = lehrerin((0.4, 3.3, 0.0))
    third_eye(l, 1)
    speak(l, "L2")
    l.look([(1, (25, -5)), (20, (-25, -5)), (40, (10, -5))])
    C.key_idx(l.head, "rotation_euler", 2, [(1, R(15)), (20, R(-15)), (40, R(5))])
    for p in ps:
        C.key_idx(p.head, "rotation_euler", 0, [(1, R(10))])  # parents stare at their tables
    hw = head_world(l)
    cam((4.6, 3.6, 3.0), (-0.8, 0.2, 1.4), 24, [(1, (4.8, 3.8, 3.1)), (n, (4.4, 3.3, 2.9))])


def e07_strecken(n):
    cls, ch, d, ps = classroom_with_du(n, parents=True)
    # du stretches both arms up – at the same moment every parent turns round
    d.arm(0, [(1, (0, 0, 0)), (6, (R(-170), 0, R(-15))), (n, (R(-172), 0, R(-15)))])
    d.arm(1, [(1, (0, 0, 0)), (6, (R(-170), 0, R(15))), (n, (R(-172), 0, R(15)))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, 0), (8, R(-12))])
    d.lids_to([(1, 0.2), (6, 0.85), (20, 0.85), (24, 0.1)])
    d.lids = []
    d.mouth.scale = (1.2, 1, 1.7)
    d.mouth.keyframe_insert("scale", frame=8)
    for i, p in enumerate(ps):
        C.key_idx(p.root, "rotation_euler", 2, [(1, R(180)), (9, R(180)), (13, R(370)), (15, R(360))])
        p.look([(1, (0, 0)), (12, (0, 0)), (14, (25 if p.root.location.x < -1.1 else -25, -8))])
        p.lids_to([(1, 0.3), (12, 0.3), (14, 0.0)])
        p.lids = []
    cam((-1.1, -5.0, 2.2), (-1.1, 0.3, 1.9), 26, [(1, (-1.1, -4.8, 2.2)), (n, (-1.1, -5.6, 2.4))])


def e08_glueckwunsch(n):
    cls, ch, d, ps = classroom_with_du(n, parents=False)
    d.arm(0, [(1, (R(-172), 0, R(-15))), (12, (R(-120), 0, R(-15))), (n, (R(-120), 0, R(-15)))])
    d.arm(1, [(1, (R(-172), 0, R(15))), (12, (R(-120), 0, R(15))), (n, (R(-120), 0, R(15)))])
    d.pupil_size([(1, 1.35)])
    # melting confetti: falls, then stretches downward
    C.confetti((-1.1, -0.2, 4.5), n=90, f0=2, f1=n, spread=2.2)
    for o in C.bpy.data.objects:
        if o.name.startswith("conf"):
            C.keys(o, "scale", [(2, (1, 1, 1)), (n - 10, (1, 1, 1)), (n, (0.6, 1, 3.0))])
    d.mouth.scale = (1.3, 1, 1.5)
    d.mouth.keyframe_insert("scale", frame=1)
    cam((-1.1, -4.4, 2.0), (-1.1, 0.2, 2.0), 28, [(1, (-1.1, -4.4, 2.0)), (n, (-1.1, -3.9, 2.0))])


def e09_whatsapp(n):
    cls, ch, d, ps = classroom_with_du(n, parents=False)
    ph = C.phone((-1.1, -0.55, 1.35))
    ph.rotation_euler[0] = R(-60)
    d.arm(0, [(1, (R(-70), 0, R(-25)))])
    d.arm(1, [(1, (R(-70), 0, R(25)))])
    d.look([(1, (0, -30)), (60, (0, -30)), (70, (0, 0))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, R(12)), (60, R(12)), (68, 0)])
    d.pupil_size([(1, 1.35)])
    d.mouth.scale = (1.35, 1, 1.4)
    d.mouth.keyframe_insert("scale", frame=1)
    for w in cls["walls"]:
        E.breathe(w, 1, n, amp=0.02, period=24, axis=(1, 1, 0.6))
    cam((-1.1, -4.0, 1.9), (-1.1, 0.2, 1.7), 28, [(1, (-0.6, -4.2, 2.0)), (n, (-1.4, -3.6, 1.9))])


def e10_tuer(n):
    cls, ch, d, ps = classroom_with_du(n, facing_board=True)
    l = lehrerin((0.4, 3.3, 0.0))
    third_eye(l, 1)
    hinge = door((-4.4, 4.45, 0))
    f_tu = word_f("narrator", 21.04)
    f_op = word_f("narrator", 21.76)
    C.key_idx(hinge, "rotation_euler", 2, [(1, 0), (f_tu - 2, 0), (f_tu + 4, R(-100)), (f_tu + 8, R(-92))])
    o = opa((-4.4, 6.0, 0.0), rot_z=0.0)
    rol = C.rollator((0, 0, 0))
    rol.location = (-4.4, 5.3, 0)
    C._parent_keep(rol, o.root)
    ck = cake((-4.4, 5.25, 1.05))
    C._parent_keep(ck, o.root)
    walk(o, [(1, (-4.4, 6.0, 0)), (f_op - 6, (-4.4, 6.0, 0)), (f_op + 14, (-4.4, 4.0, 0))], bob=0.05)
    C.key_idx(o.root, "rotation_euler", 2, [(1, 0)])
    o.arm(0, [(1, (R(-50), 0, 0))])
    o.arm(1, [(1, (R(-50), 0, 0))])
    S.point_light((-4.4, 6.5, 2.4), 900, (1.0, 0.85, 0.6), 0.6)
    l.look([(1, (0, 0)), (f_tu, (40, 0))])
    C.key_idx(l.head, "rotation_euler", 2, [(1, 0), (f_tu, 0), (f_tu + 6, R(35))])
    for p in ps:
        C.key_idx(p.head, "rotation_euler", 2, [(1, 0), (f_tu + 2, 0), (f_tu + 8, R(30))])
    cam((-4.0, 1.2, 1.75), (-4.4, 4.6, 1.35), 30, [(1, (-3.9, 1.0, 1.8)), (f_tu, (-4.0, 1.2, 1.75)),
                                                 (n, (-4.05, 1.25, 1.7))])


def lehrerin_close(n, seg, mood="flat"):
    cls = E.classroom(n)
    l = lehrerin((0.4, 3.3, 0.0))
    third_eye(l, 1)
    speak(l, seg)
    if mood == "irritated":
        for b in l.brows:
            C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
        l.lids_to([(1, 0.4)])
    elif mood == "suspicious":
        l.lids_to([(1, 0.32), (8, 0.55)])
        C.key_idx(l.root, "location", 1, [(1, 3.3), (10, 3.0)])
        C.key_idx(l.head, "rotation_euler", 0, [(1, 0), (10, R(12))])
        l.look([(1, (0, 0)), (8, (0, -25))])
    l.lids = []
    hw = head_world(l)
    cam((hw.x - 0.6, hw.y - 3.6, hw.z), (hw.x, hw.y, hw.z - 0.2), 38,
        [(1, (hw.x - 0.6, hw.y - 3.6, hw.z)), (n, (hw.x - 0.5, hw.y - 3.2, hw.z))])
    return l


def e11_wer(n):
    lehrerin_close(n, "L4", "irritated")


def opa_close(n, seg):
    cls = E.classroom(n)
    o = opa((-1.8, 2.6, 0.0), rot_z=R(25))
    ck = cake((-1.75, 1.95, 1.2))
    C._parent_keep(ck, o.root)
    o.arm(0, [(1, (R(-60), 0, R(-10)))])
    o.arm(1, [(1, (R(-60), 0, R(10)))])
    speak(o, seg)
    hw = head_world(o)
    c, tgt = cam((hw.x + 1.4, hw.y - 3.6, hw.z - 0.2), (hw.x, hw.y, hw.z - 0.45), 34,
                 [(1, (hw.x + 1.4, hw.y - 3.6, hw.z - 0.2)), (n, (hw.x + 1.2, hw.y - 3.1, hw.z - 0.2))])
    return o, ck


def e12_caterer(n):
    o, ck = opa_close(n, "O1")
    o.look([(1, (-20, 0))])


def e13_wasdrin(n):
    l = lehrerin_close(n, "L5", "suspicious")


def e14_liebe(n):
    o, ck = opa_close(n, "O2")
    o.look([(1, (-20, 0))])
    if o.lids:  # slow wink at the end of 'Liebe'
        C.key_idx(o.lids[1], "rotation_euler", 0, [(1, o._lid_open), (16, o._lid_open), (20, R(88)), (30, R(88)),
                                                    (34, o._lid_open)])
        o.lids = [o.lids[0]]
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (16, 0), (22, R(-8))])


def e15_pilzgarten(n):
    E.pilzgarten(n)
    o = opa((-0.6, 0.4, 0.0), rot_z=R(10))
    hat = C.box((-0.6, 0.45, 2.95), (0.9, 0.8, 0.1), C.clay("hmcap", (0.15, 0.3, 0.6), bump=0), bevel=0.04)
    C._parent_keep(hat, o.head)
    b = broom((-0.25, -0.35, 0.25))
    C._parent_keep(b, o.arms[1])
    # sweeping: arm swings, broom goes with it
    o.arm(1, [(f, (R(-35), 0, R(-35) if (f // 12) % 2 else R(5))) for f in range(1, n + 1, 12)])
    o.arm(0, [(f, (R(-30), 0, R(25) if (f // 12) % 2 else R(-5))) for f in range(1, n + 1, 12)])
    C.key_idx(o.body, "rotation_euler", 2, [(f, R(8) if (f // 12) % 2 else R(-8)) for f in range(1, n + 1, 12)])
    o.lids_to([(1, 0.2)])
    o.look([(1, (-10, 0))])
    o.mouth.scale = (1.25, 1, 1.3)
    o.mouth.keyframe_insert("scale", frame=1)
    l = lehrerin((2.4, 2.2, 0.0), rot_z=R(-15))
    flower = E.mushroom((2.4, 2.2, 3.15), 0.35, cap=(0.95, 0.5, 0.1), seed=9)
    C._parent_keep(flower, l.head)
    l.arm(1, [(f, (R(-160), 0, R(-10) if (f // 10) % 2 else R(15))) for f in range(1, n + 1, 10)])  # waves
    l.mouth.scale = (1.3, 1, 1.4)
    l.mouth.keyframe_insert("scale", frame=1)
    l.lids_to([(1, 0.0)])
    l.pupil_size([(1, 1.3)])
    d = du((-3.0, 1.8, 0.0), rot_z=R(20))
    d.pupil_size([(1, 1.4)])
    d.arm(0, [(1, (R(-165), 0, R(-10)))])
    d.arm(1, [(1, (R(-165), 0, R(10)))])
    C.key_idx(d.root, "location", 2, [(f, 0.35 * abs(math.sin(f / 6))) for f in range(1, n + 1, 3)])
    cam((0.3, -6.0, 1.8), (0.0, 1.5, 1.9), 26, [(1, (1.2, -5.2, 1.4)), (90, (0.3, -6.4, 2.0)), (n, (0.0, -7.6, 2.5))])


# ------------------------------------------------------------ main ---
def setup_gpu():
    """Switch Cycles to the GPU. Tries OPTIX (NVIDIA RTX), CUDA, HIP (AMD), ONEAPI, METAL in that order,
    or only $GPU_BACKEND if set. Falls back to CPU (with a warning) if none has a device.
    Returns the backend name or 'CPU'."""
    sc = C.bpy.context.scene
    if os.environ.get("GPU_BACKEND", "").upper() == "CPU":
        sc.cycles.device = "CPU"
        return "CPU"
    prefs = C.bpy.context.preferences.addons["cycles"].preferences
    order = [os.environ["GPU_BACKEND"].upper()] if os.environ.get("GPU_BACKEND") else \
        ["OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"]
    for backend in order:
        try:
            prefs.compute_device_type = backend
        except TypeError:  # backend not compiled into this bpy build
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == backend]
        if not gpus:
            continue
        for d in prefs.devices:
            d.use = d.type == backend  # all GPUs of this backend, no CPU co-rendering
        sc.cycles.device = "GPU"
        print(f"[gpu] Cycles on {backend}: " + ", ".join(d.name for d in gpus), flush=True)
        return backend
    print("[gpu] WARNING: no GPU backend found, rendering on CPU", flush=True)
    sc.cycles.device = "CPU"
    return "CPU"


def setup_render():
    """EP02 speed settings: inverted-hull outlines instead of Freestyle, GPU, 8 samples ($SAMPLES overrides)."""
    sc = C.bpy.context.scene
    sc.render.use_freestyle = False
    setup_gpu()
    sc.cycles.samples = int(os.environ.get("SAMPLES", "8"))
    sc.cycles.transparent_max_bounces = 4
    C.outline_hulls()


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
    for m in C.bpy.data.materials:
        if m.node_tree and "Principled BSDF" in m.node_tree.nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0
    setup_render()
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
