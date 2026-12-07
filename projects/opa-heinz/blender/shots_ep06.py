"""EP06 'Wenn du auf LSD bist und zum Zahnarzt musst' – shot builder (Blender, clay look, 24 fps).

v2 (EP01 style). Usage: python shots_ep06.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du, Opa Heinz (rollator with bike horn; this episode's gimmick:
his chattering dentures), Dr. Bohr (white coat, head mirror, mustache – on LSD he has eight arms).
Helpers shared with EP04/EP05 come from shots_ep04 / shots_ep05.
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
import sets_ep06 as E  # noqa: E402
import timeline_ep06 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, mouth_open, plain_lids, sleep_eyes, zees, setup_render)
from shots_ep05 import head_pt, point_at, glint  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep06-zahnarzt", "audio")
SEGS, _ = T.layout()
RANGES = {r["shot"]: r for r in T.shot_ranges()[0]}
SHOT = None


def F(t):
    return int(round(t * FPS)) + 1


def seg_f(seg_id):
    return F(SEGS[seg_id]["start"] - SHOT["start"])


def word_f(src, word_start):
    for sid, s in SEGS.items():
        if s["src"] == src and s["src_start"] - 0.05 <= word_start < s["src_end"]:
            return F(s["start"] + word_start - s["src_start"] - SHOT["start"])
    raise KeyError(word_start)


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
    env = _source_env(s["src"])
    a, b = int(s["src_start"] * FPS), int(s["src_end"] * FPS)
    vals = list(np.clip(env[a:b] * amp, 0, 1.2))
    vals = [v * (1.0 if i % 3 else 0.55) for i, v in enumerate(vals)]
    char.lipsync(vals, f0)


# ------------------------------------------------------------ cast ---
def toothless(o):
    """Opa without his dentures: the teeth row in his mouth is gone."""
    o.teeth.scale = (0, 0, 0)


def more_arms(c, per_side=3):
    """Six extra arms (three per side, below the real shoulders), each ending in a hand. Appended to c.arms,
    so arm()/hand_world() work with indices 2..7. Built with the root at the origin (local coords)."""
    loc, rot = c.root.location.copy(), c.root.rotation_euler.copy()
    c.root.location = (0, 0, 0)
    c.root.rotation_euler = (0, 0, 0)
    C.bpy.context.view_layer.update()
    armm = [ch for ch in c.arms[0].children if ch.name.startswith("arm")][0].data.materials[0]
    handm = [ch for ch in c.arms[0].children if ch.name.startswith("hand")][0].data.materials[0]
    extra = []
    for k in range(1, per_side + 1):
        for i, side in ((0, -1), (1, 1)):
            b = c.arms[i].location
            s = Vector((b.x + side * 0.04 * k, 0.0, b.z - 0.2 * k))
            piv = C.empty(tuple(s), f"{c.name}_xarm{side}_{k}", c.body)
            C.capsule(tuple(s), tuple(s + Vector((side * 0.1, -0.05, -0.52))), 0.12, armm, piv, "arm")
            C.sphere(tuple(s + Vector((side * 0.11, -0.06, -0.7))), 0.13, (0.95, 0.8, 1.1), handm, piv, name="hand")
            extra.append(piv)
    c.arms.extend(extra)
    c.root.location, c.root.rotation_euler = loc, rot
    C.bpy.context.view_layer.update()
    return extra


# fan pose for 8 arms (index -> (x, y, z) rotation); side -1 = arms 0,2,4,6 ; side +1 = 1,3,5,7
def fan_pose(i, spread=1.0):
    side = -1 if i % 2 == 0 else 1
    k = i // 2
    elev = (150, 112, 74, 40)[k] * spread
    return (R(-25 + 8 * k), R(-side * elev), 0)


def wave_arms(c, f0, f1, period=10, amp=14, spread=1.0, phase=0):
    for i in range(len(c.arms)):
        base = fan_pose(i, spread)
        f, s = f0, (1 if (i + phase) % 2 else -1)
        while f <= f1:
            c.arm(i, [(f, (base[0] + R(amp * 0.5) * s, base[1] + R(amp) * s, base[2]))])
            s = -s
            f += period // 2


def arm_tools(c, s=1.1):
    """A dental tool in each of the extra hands (and the real ones). Returns the tool groups."""
    tools = []
    for i, piv in enumerate(c.arms):
        hp = [ch for ch in piv.children if ch.name.startswith("hand")][0].matrix_world.translation.copy()
        side = -1 if i % 2 == 0 else 1
        t = E.TOOLS[i % 4](tuple(hp), s)
        t.rotation_euler = (0, R(-60), R(0 if side > 0 else 180))
        C._parent_keep(t, piv)
        tools.append(t)
    return tools


def zahnarzt(loc=(0, 0, 0), arms8=False, tools=True, **k):
    k.setdefault("lids", 0.15)
    z = Char("zahnarzt", loc, skin=(0.92, 0.72, 0.6), top=(0.97, 0.97, 0.97), pants=(0.88, 0.92, 0.94),
             shoes=(0.97, 0.97, 0.97), hair='neat', hair_col=(0.35, 0.25, 0.18), glasses=True, tie=True, pupils=0.1,
             iris=(0.25, 0.5, 0.35), mustache=(0.35, 0.25, 0.18), seed=71, **k)
    for ob in z.body.children:
        if ob.name.startswith(("tie", "knot")):
            ob.data.materials[0] = C.clay("mintie", E.MINT, bump=0)
    loc, rot = z.root.location.copy(), z.root.rotation_euler.copy()
    z.root.location = (0, 0, 0)
    z.root.rotation_euler = (0, 0, 0)
    C.bpy.context.view_layer.update()
    E.head_mirror(z.head, head_world(z))
    C.box((-0.3, -0.47, z.bz + 0.72), (0.36, 0.03, 0.14), C.clay("badge6", (0.97, 0.97, 0.97), bump=0), z.body, 0.02)
    S.sign_text("DR. BOHR", (-0.3, -0.49, z.bz + 0.7), 0.07, (0.1, 0.45, 0.4), parent=z.body)
    z.tools = []
    if arms8:
        more_arms(z)
        if tools:
            z.tools = arm_tools(z)
    z.root.location, z.root.rotation_euler = loc, rot
    C.bpy.context.view_layer.update()
    return z


def lsd_eyes(c, f0=1, size=2.1):
    """LSD face: huge pupils, lids wide, dreamy smile."""
    c.lids_to([(f0, 0.0)])
    c.lids = []
    c.pupil_size([(f0, size)])
    mouth_open(c, [(f0, (1.3, 0.8))])


def reclined_du(angle=-28, **k):
    """du in the dental chair; returns (du, pivot). The pivot (from sets_ep06.treatment_room) carries him."""
    piv = C.bpy.data.objects["dpiv"]
    rot = piv.rotation_euler.copy()
    piv.rotation_euler = (0, 0, 0)
    C.bpy.context.view_layer.update()
    d = du((0.0, 0.0, 0.34), seated=True, **k)
    C._parent_keep(d.root, piv)
    piv.rotation_euler = rot
    C.bpy.context.view_layer.update()
    return d


def note(loc, rgb, s=1.0, name="note"):
    """Music note: head + stem + flag, facing -y."""
    x, y, z = loc
    g = C.empty(loc, name)
    m = C.clay("note%s" % (rgb,), rgb, gloss=True)
    C.sphere((x, y, z), 0.1 * s, (1.3, 0.6, 1), m, g, seg=16)
    C.capsule((x + 0.11 * s, y, z), (x + 0.11 * s, y, z + 0.4 * s), 0.02 * s, m, g, "stem")
    C.capsule((x + 0.11 * s, y, z + 0.4 * s), (x + 0.25 * s, y, z + 0.25 * s), 0.025 * s, m, g, "flag")
    return g


NOTE_COLS = [(0.95, 0.2, 0.3), (1.0, 0.75, 0.1), (0.2, 0.75, 0.4), (0.3, 0.5, 1.0), (0.8, 0.3, 0.9)]


def notes_from(p, f0, f1, every=5, dirv=(0.6, -0.4, 1.2), seed=1, s=1.0):
    rnd = random.Random(seed)
    for i, st in enumerate(range(f0, f1, every)):
        g = note(tuple(p), NOTE_COLS[i % 5], s, "note")
        end = Vector(p) + Vector(dirv) * rnd.uniform(0.9, 1.3) + Vector((rnd.uniform(-0.4, 0.4), 0, rnd.uniform(-0.2, 0.3)))
        C.keys(g, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 3, (1.2, 1.2, 1.2)), (st + 20, (1, 1, 1)),
                            (st + 26, (0, 0, 0))])
        C.keys(g, "location", [(st, tuple(p)), (st + 26, tuple(end))])
        C.keys(g, "rotation_euler", [(st, (0, R(-15), 0)), (st + 13, (0, R(15), 0)), (st + 26, (0, R(-15), 0))])


def tooth_wiggle(tg, f, amp=1.15):
    C.keys(tg, "scale", [(1, (1, 1, 1)), (f - 1, (1, 1, 1)), (f + 2, (amp, amp, 1 / amp)), (f + 5, (0.95, 0.95, 1.05)),
                         (f + 8, (1, 1, 1))])


# ------------------------------------------------------------ v2 helpers ---
def at_origin(c, fn):
    """Run fn with c's root at the origin (unrotated), so props built in head/body coordinates line up."""
    loc, rot = c.root.location.copy(), c.root.rotation_euler.copy()
    c.root.location = (0, 0, 0)
    c.root.rotation_euler = (0, 0, 0)
    C.bpy.context.view_layer.update()
    fn()
    c.root.location, c.root.rotation_euler = loc, rot
    C.bpy.context.view_layer.update()


def kittel(o):
    """Opa in a white doctor's coat with head mirror and an 'OBERARZT' badge."""
    for nm in ("opa_top", "opa_topd"):
        m = C.bpy.data.materials.get(nm)
        if m:
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.96, 0.96, 0.97, 1)

    def build():
        E.head_mirror(o.head, head_world(o), name="opamirror")
        C.box((-0.3, -0.5, o.bz + 0.74), (0.52, 0.03, 0.15), C.clay("badge7", (0.97, 0.97, 0.97), bump=0), o.body, 0.02)
        S.sign_text("OBERARZT", (-0.3, -0.52, o.bz + 0.72), 0.075, (0.85, 0.15, 0.2), parent=o.body)
    at_origin(o, build)


def rave_look(c, col=1, shades=False):
    def build():
        E.glow_necklace(c.head, head_world(c), col, name=c.name + "_neckl")
        if shades:
            E.sunglasses(c.head, head_world(c), name=c.name + "_shades")
    at_origin(c, build)


def stick_in_hand(c, side, col, f=1):
    hp = hand_world(c, side, f)
    g = E.glowstick(tuple(hp + Vector((0, -0.05, -0.1))), col, None, 0.4)
    attach(g, c.arms[side], f)
    return g


def dance(c, f0, f1, period=12, arms=(0, 1), up=(R(-170), 0, 0), down=(R(-70), 0, 0), bob=0.12, phase=0):
    """Rave dance: bounce on the beat, sway, arms pump alternately."""
    half = period // 2
    for i, f in enumerate(range(f0, f1 + period, half)):
        k = (i + phase) % 2
        C.key_idx(c.body, "location", 2, [(f, bob if k else 0.0)])
        C.key_idx(c.body, "rotation_euler", 1, [(f, R(6) if (i // 2) % 2 else R(-6))])
        C.key_idx(c.head, "rotation_euler", 0, [(f, R(10) if k else R(-6))])
        for j, side in enumerate(arms):
            pose = up if (k + j) % 2 else down
            sx = -1 if side % 2 == 0 else 1
            c.arm(side, [(f, (pose[0], pose[1], pose[2] + R(-12 * sx)))])


def sparkles(center, f0, f1, n=14, r=1.0, seed=3, s=0.06):
    """Small emissive rainbow dots circling around a point (LSD sparkle)."""
    rnd = random.Random(seed)
    for i in range(n):
        piv = C.empty(tuple(center), "sparkpiv")
        a0 = rnd.uniform(0, 360)
        rr = r * rnd.uniform(0.7, 1.2)
        C.sphere(tuple(Vector(center) + Vector((rr, 0, rnd.uniform(-0.4, 0.5)))), s * rnd.uniform(0.7, 1.4), (1, 1, 1),
                 C.emit("spark%d" % (i % 5), E.NEON[i % 5], 6), piv, seg=10, name="spark")
        C.keys(piv, "rotation_euler", [(f0, (0, 0, R(a0))), (f1, (0, 0, R(a0 + rnd.choice((-1, 1)) * 300)))])
        C.set_linear(piv)
        C.keys(piv, "scale", [(1, (0, 0, 0)), (f0, (0, 0, 0)), (f0 + 4, (1, 1, 1))])


def rave_opa(loc, rot=0.0, n=100, kittel_on=False):
    o = opa(loc, rot_z=rot)
    rave_look(o, 3, shades=True)
    if kittel_on:
        kittel(o)
    stick_in_hand(o, 0, 0, 1)
    return o


# ------------------------------------------------------------ shots v2 ---
def s01_rave(n):
    """Rave: du and Opa (sunglasses, glow necklace, rollator) dance under lasers and the disco ball."""
    h = E.rave()
    d = du((-0.85, 0.2, 0.0), rot_z=R(10))
    rave_look(d, 1)
    lsd_eyes(d, size=1.5)
    mouth_open(d, [(1, (1.6, 1.4))])
    stick_in_hand(d, 1, 2, 1)
    dance(d, 1, n, period=10, arms=(0, 1))
    o = rave_opa((0.85, 0.0, 0.0), R(-10))
    o.arm(0, [(1, (R(-170), 0, R(10)))])
    f_op = word_f("narrator", 1.451)
    for f in range(1, n + 10, 5):
        o.arm(0, [(f, (R(-170 + (20 if (f // 5) % 2 else 0)), 0, R(12)))])
    honk(o, f_op, 3)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op, (R(-44), 0, R(4))), (f_op + 14, (R(-50), 0, 0))])
    for i, f in enumerate(range(1, n + 10, 5)):
        C.key_idx(o.body, "location", 2, [(f, 0.08 if i % 2 else 0.0)])
    mouth_open(o, [(1, (1.5, 0.7))])
    for i, g in enumerate(h["lasers"]):
        C.keys(g, "rotation_euler", [(1, (0, 0, R(-40 + i * 16))), (n, (0, 0, R(-40 + i * 16 + (35 if i % 2 else -35))))])
    C.keys(h["ball"], "rotation_euler", [(1, (0, 0, 0)), (n, (0, 0, R(120)))])
    c, tgt = cam((0.0, -5.6, 2.0), (0.0, 0.4, 1.7), 30, [(1, (0.0, -6.2, 1.9)), (n, (0.0, -5.2, 2.0))])


def s02_morgen(n):
    """Morning in front of the practice: both still in rave gear, du squints into the sun, Opa honks."""
    tg = E.praxis_exterior()
    d = du((-0.8, -1.0, 0.0), rot_z=R(12))
    rave_look(d, 1)
    o = opa((0.95, -1.3, 0.0), rot_z=R(-12))
    rave_look(o, 3, shades=True)
    f_za = word_f("narrator", 3.922)
    tooth_wiggle(tg, f_za)
    honk(o, f_za + 2, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_za, (R(-44), 0, R(4))), (f_za + 12, (R(-50), 0, 0))])
    mouth_open(o, [(1, (1.4, 0.7))])
    d.lids_to([(1, 0.75)])
    d.lids = []
    d.arm(0, [(1, (R(-150), 0, R(40)))])   # hand over the eyes against the sun
    mouth_open(d, [(1, (1.2, 0.5))])
    shake_body(d, 1, n, amp=2, period=8)
    cam((0.2, -7.6, 2.6), (0.05, -1.1, 2.0), 34, [(1, (0.2, -8.0, 2.7)), (n, (0.1, -7.2, 2.55))])


def s03_lsd(n):
    """Extreme close-up of du: pupils go huge, rainbow sparkles start circling his head. Opa peeks in, shades on."""
    E.waiting_room()
    d = du((0.3, 1.2, 0.1), seated=True)
    rave_look(d, 1)
    f_ls = word_f("narrator", 5.928)
    d.lids_to([(1, 0.2), (f_ls - 4, 0.2), (f_ls, 0.0)])
    d.lids = []
    d.pupil_size([(1, 1.0), (f_ls - 4, 1.0), (f_ls + 2, 1.9)])
    mouth_open(d, [(1, (1, 1)), (f_ls, (1, 1)), (f_ls + 3, (1.6, 0.8))])
    C.key_idx(d.head, "rotation_euler", 1, [(f_ls, 0), (f_ls + 10, R(8)), (f_ls + 20, R(-8)), (n + 5, R(6))])
    hw = head_world(d)
    sparkles(hw, f_ls, n + 20, n=16, r=1.0)
    o = opa((-0.6, 1.2, 0.1), seated=True, rollator=False)
    rave_look(o, 3, shades=True)
    C.key_idx(o.head, "rotation_euler", 2, [(1, R(-30))])
    mouth_open(o, [(1, (1.4, 0.6))])
    cam((0.0, -2.8, 2.3), (hw.x - 0.35, hw.y, hw.z - 0.3), 36, [(1, (-0.1, -3.0, 2.3)), (n, (0.0, -2.5, 2.3))])


def s04_normal(n):
    """'Du musst normal wirken. Easy.' – du sits bolt upright with a frozen grin, Opa copies him. Both thumbs up."""
    h = E.waiting_room()
    AQ = Vector(h["aq"])
    d = du((0.3, 1.2, 0.1), seated=True)
    rave_look(d, 1)
    lsd_eyes(d, size=2.0)
    o = opa((-0.6, 1.2, 0.1), seated=True, rollator=False)
    rave_look(o, 3, shades=True)
    f_no = word_f("narrator", 6.976)
    f_ea = word_f("narrator", 7.99)
    for c in (d, o):
        C.keys(c.body, "rotation_euler", [(1, (0, 0, 0)), (f_no - 2, (0, 0, 0)), (f_no + 2, (R(-6), 0, 0))])
        C.key_idx(c.head, "rotation_euler", 0, [(1, 0), (f_no - 2, 0), (f_no + 2, R(-4))])
        c.arm(0, [(1, (R(-40), 0, R(10))), (f_no - 2, (R(-40), 0, R(10))), (f_no + 2, (R(-55), 0, R(-4)))])
        c.arm(1, [(1, (R(-40), 0, R(-10))), (f_no - 2, (R(-40), 0, R(-10))), (f_no + 2, (R(-55), 0, R(4))),
                  (f_ea - 3, (R(-55), 0, R(4))), (f_ea + 2, (R(-150), 0, R(-30)))])
    mouth_open(d, [(f_no, (1.3, 0.8)), (f_no + 3, (2.0, 0.55))])
    mouth_open(o, [(1, (1.4, 0.6)), (f_no + 3, (1.9, 0.5))])
    # 'Easy' – the whale in the aquarium behind gives a thumbs up too (squeezed in, spouting)
    wg, sp, eyes = E.whale(tuple(AQ + Vector((-0.05, 0.0, -0.05))), 0.62)
    C.keys(sp, "scale", [(1, (0, 0, 0)), (f_ea, (0, 0, 0)), (f_ea + 3, (1.2, 1.2, 2.4))])
    cam((-0.2, -4.4, 2.0), (-0.15, 1.2, 1.5), 30, [(1, (-0.2, -4.6, 2.0)), (n, (-0.2, -4.0, 1.95))])


def s05_hand(n):
    """The dentist (eight arms) at the door – du stands up and shakes one hand, very formally."""
    E.waiting_room()
    z = zahnarzt((-3.0, 0.5, 0.0), arms8=True, tools=False, rot_z=R(65))
    wave_arms(z, 1, n + 10, period=16, amp=6, spread=0.6)
    z.arm(0, [(1, (R(-80), 0, R(-10)))])
    d = du((-0.85, 0.5, 0.0), rot_z=R(-65))
    rave_look(d, 1)
    lsd_eyes(d, size=2.0)
    f_ha = word_f("narrator", 9.841)
    d.arm(1, [(1, (R(-40), 0, 0)), (f_ha - 6, (R(-40), 0, 0)), (f_ha, (R(-85), 0, R(10))), (f_ha + 3, (R(-75), 0, R(10))),
              (f_ha + 6, (R(-85), 0, R(10))), (f_ha + 9, (R(-75), 0, R(10)))])
    mouth_open(d, [(1, (1.9, 0.55))])
    z.lids_to([(1, 0.1)])
    z.lids = []
    mouth_open(z, [(1, (1.3, 0.7))])
    o = opa((0.3, 1.3, 0.1), seated=True, rollator=False)
    rave_look(o, 3, shades=True)
    o.arm(1, [(f, (R(-160), 0, R(-20 + (25 if (f // 5) % 2 else 0)))) for f in range(1, n + 10, 5)])
    cam((-1.9, -4.6, 2.0), (-1.9, 0.5, 1.6), 28, [(1, (-1.9, -4.8, 2.0)), (n, (-1.9, -4.3, 2.0))])


def s06_acht(n):
    """'Allen acht.' – du pumps hand after hand, the eight arms queue up."""
    E.waiting_room()
    z = zahnarzt((-3.0, 0.5, 0.0), arms8=True, tools=False, rot_z=R(65))
    for i in range(8):
        base = (R(-80 + 10 * (i // 2)), R((-1 if i % 2 == 0 else 1) * 20), 0)
        z.arm(i, [(1, base), (2 + i * 2, (base[0] - R(10), base[1], 0)), (3 + i * 2, base)])
    d = du((-0.85, 0.5, 0.0), rot_z=R(-65))
    rave_look(d, 1)
    lsd_eyes(d, size=2.0)
    d.arm(1, [(f, (R(-85 if (f // 2) % 2 else -70), 0, R(10))) for f in range(1, n + 4, 2)])
    shake_body(d, 1, n, amp=3, period=2)
    mouth_open(d, [(1, (1.9, 0.55))])
    mouth_open(z, [(1, (1.1, 1.6))])
    c, tgt = cam((-1.9, -3.5, 1.9), (-1.9, 0.5, 1.6), 26, [(1, (-1.9, -3.5, 1.9)), (n, (-1.9, -3.2, 1.9))])
    C.shake(c, 1, n, amp=0.02, seed=4)


def s07_auf(n):
    """POV from the chair: Dr. Bohr leans in under the lamp, all arms with tools closing in.
    'Einmal ganz weit aufmachen!'"""
    h = E.treatment_room()
    for ch in h["dpiv"].children_recursive:
        ch.hide_render = True
    z = zahnarzt((0.0, -1.3, 0.0), arms8=True, rot_z=R(180))
    C.keys(z.body, "rotation_euler", [(1, (R(10), 0, 0)), (n, (R(16), 0, 0))])
    speak(z, "Z1", 1.1)
    wave_arms(z, 1, n + 10, period=12, amp=10, spread=0.8)
    z.lids_to([(1, 0.0)])
    z.lids = []
    z.pupil_size([(1, 1.2)])
    for b in z.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.08)])
    hw = head_world(z)
    c, tgt = cam((0.05, 1.5, 1.35), (0.0, -0.8, 2.5), 20, [(1, (0.05, 1.5, 1.35)), (n, (0.05, 1.2, 1.4))])
    tgt_moves([(1, (0.0, -0.7, 2.6)), (n, (0.0, -0.6, 2.5))])


def s08_regenbogen(n):
    """'Du machst den Mund auf. Ein Regenbogen kommt raus.'"""
    E.treatment_room()
    d = reclined_du()
    rave_look(d, 1)
    lsd_eyes(d)
    z = zahnarzt((1.15, -0.25, 0.0), arms8=True, rot_z=R(-90))
    wave_arms(z, 1, n + 10, period=14, amp=8, spread=0.7)
    f_au = word_f("narrator", 11.947)
    f_re = word_f("narrator", 12.515)
    f_ra = word_f("narrator", 13.289)
    mouth_open(d, [(1, (1.3, 0.8)), (f_au - 3, (1.3, 0.8)), (f_au + 1, (1.7, 2.8))])
    C.keys(z.body, "rotation_euler", [(1, (R(10), 0, 0)), (f_re, (R(10), 0, 0)), (f_re + 6, (R(-14), 0, 0))])
    for b in z.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_re + 4, b.location[2] + 0.1)])
    mouth_open(z, [(1, (1, 1)), (f_re + 2, (1.1, 2.2))])
    mp = head_pt(d, (0, -0.66, -0.3), f_re)
    grp = C.empty(tuple(mp), "rainbow")
    cols = [(1.0, 0.1, 0.1), (1.0, 0.5, 0.05), (1.0, 0.92, 0.1), (0.15, 0.85, 0.25), (0.15, 0.45, 1.0), (0.6, 0.2, 0.95)]
    R0 = 1.6
    ctr = mp + Vector((0, -R0 - 0.05, 0.0))
    for i, col in enumerate(cols):
        C.torus(tuple(ctr), R0 + 0.12 * (2.5 - i), 0.06, C.emit("rb%d" % i, col, 1.6), grp,
                rot=(R(-90), 0, R(90)), name="rbband", half=True)
    C.keys(grp, "scale", [(1, (0, 0, 0)), (f_re - 1, (0, 0, 0)), (f_re + 10, (1.05, 1.05, 1.05)), (f_ra, (1, 1, 1)),
                          (n, (1.04, 1.04, 1.04))])
    C.keys(grp, "rotation_euler", [(f_re, (R(-40), 0, 0)), (f_ra, (R(0), 0, 0)), (n, (R(4), 0, 0))])
    cam((-3.6, -1.8, 2.6), (0.0, -1.2, 2.3), 26, [(1, (-3.4, -1.0, 2.4)), (f_re, (-3.6, -1.6, 2.6)), (n, (-4.0, -2.0, 2.8))])
    tgt_moves([(1, (0.1, 0.0, 2.0)), (f_re, (0.0, -0.6, 2.4)), (f_ra, (0.0, -1.3, 2.7)), (n, (0.0, -1.4, 2.8))])


def _rainbow_light():
    for (x, z), col in zip(((-1.0, 2.6), (-0.4, 3.2), (0.3, 2.9)), ((1.0, 0.2, 0.2), (0.2, 1.0, 0.3), (0.3, 0.4, 1.0))):
        S.point_light((x, -1.3, z), 120, col, 0.3)


def s09_karies(n):
    """Dentist, stunned in rainbow light, mirror in hand: 'Das ist kein Karies.'"""
    E.treatment_room()
    _rainbow_light()
    z = zahnarzt((1.15, -0.25, 0.0), arms8=True, rot_z=R(-90))
    speak(z, "Z2")
    wave_arms(z, 1, n + 10, period=24, amp=4, spread=0.6)
    z.lids_to([(1, 0.0)])
    z.lids = []
    z.pupil_size([(1, 0.6)])
    for b in z.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.12)])
    if z.glasses:
        C.keys(z.glasses, "location", [(1, z.glasses.location.copy()), (12, z.glasses.location + Vector((0, 0, -0.12)))])
    hw = head_world(z)
    cam((hw.x - 2.6, hw.y - 0.9, hw.z + 0.05), (hw.x, hw.y, hw.z - 0.3), 34,
        [(1, (hw.x - 2.7, hw.y - 0.9, hw.z + 0.05)), (n, (hw.x - 2.2, hw.y - 0.8, hw.z + 0.05))])


def s10_chat(n):
    """du in the chair types on his phone (chat comes in post), rainbow still pouring out of his mouth."""
    E.treatment_room()
    d = reclined_du()
    rave_look(d, 1)
    lsd_eyes(d)
    mouth_open(d, [(1, (1.7, 2.6))])
    d.arm(0, [(1, (R(-110), 0, R(25)))])
    d.arm(1, [(1, (R(-105), 0, R(-25)))])
    hp = hand_world(d, 0, 1)
    ph = C.phone(tuple(hp + Vector((0.15, -0.15, 0.1))))
    attach(ph, d.arms[0], 1)
    for f in range(1, n + 4, 2):
        d.arm(1, [(f, (R(-105 + (6 if (f // 2) % 2 else 0)), 0, R(-25)))])
    mp = head_pt(d, (0, -0.66, -0.3), 1)
    grp = C.empty(tuple(mp), "rainbow")
    cols = [(1.0, 0.1, 0.1), (1.0, 0.5, 0.05), (1.0, 0.92, 0.1), (0.15, 0.85, 0.25), (0.15, 0.45, 1.0), (0.6, 0.2, 0.95)]
    ctr = mp + Vector((0, -1.65, 0.0))
    for i, col in enumerate(cols):
        C.torus(tuple(ctr), 1.6 + 0.12 * (2.5 - i), 0.06, C.emit("rb%d" % i, col, 1.6), grp,
                rot=(R(-90), 0, R(90)), name="rbband", half=True)
    hw = head_world(d)
    cam((hw.x - 1.6, hw.y - 2.6, hw.z + 0.6), (hw.x, hw.y - 0.5, hw.z - 0.4), 30,
        [(1, (hw.x - 1.7, hw.y - 2.8, hw.z + 0.6)), (n, (hw.x - 1.5, hw.y - 2.4, hw.z + 0.55))])


def s11_regelt(n):
    """Opa in the waiting room listens to the voice note, phone at his ear, lowers his shades: on it."""
    E.waiting_room()
    o = opa((-0.6, 1.2, 0.1), seated=True, rollator=False)
    rave_look(o, 3, shades=True)
    o.arm(1, [(1, (R(-150), 0, R(-55)))])
    hp = hand_world(o, 1, 1)
    ph = C.phone(tuple(hp + Vector((-0.1, -0.1, 0.1))))
    attach(ph, o.arms[1], 1)
    shades = [ob for ob in C.bpy.data.objects if ob.name.startswith("opa_shades")]
    for sh in shades:
        C.keys(sh, "location", [(1, sh.location.copy()), (8, sh.location.copy()), (13, sh.location + Vector((0, 0, -0.12)))])
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (12, b.location[2] - 0.06)])
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (6, R(8)), (11, 0), (16, R(8)), (21, 0)])
    mouth_open(o, [(1, (1, 1)), (12, (1.5, 0.5))])
    hw = head_world(o)
    cam((hw.x + 0.3, hw.y - 3.0, hw.z - 0.1), (hw.x, hw.y, hw.z - 0.3), 36,
        [(1, (hw.x + 0.3, hw.y - 3.1, hw.z - 0.1)), (n, (hw.x + 0.3, hw.y - 2.6, hw.z - 0.1))])


def s12_tuer(n):
    """The door flies open: Opa Heinz – in a white coat, head mirror, shades and glowsticks – rolls in."""
    E.treatment_room()
    d = reclined_du()
    rave_look(d, 1)
    lsd_eyes(d)
    z = zahnarzt((1.15, -0.25, 0.0), arms8=True, rot_z=R(-90))
    wave_arms(z, 1, n + 10, period=14, amp=8, spread=0.7)
    # door in the left wall, swings open
    door = C.empty((-4.05, -1.0, 0.0), "doorpiv")
    C.box((-4.05, -1.7, 1.55), (0.08, 1.4, 3.1), C.clay("trdoor", (0.98, 0.98, 0.98), bump=0.02), door, 0.03, "door")
    f_pl = word_f("narrator", 16.164)
    f_op = word_f("narrator", 17.579)
    f_ki = word_f("narrator", 18.647)
    C.keys(door, "rotation_euler", [(1, (0, 0, 0)), (f_pl, (0, 0, 0)), (f_pl + 4, (0, 0, R(-105))), (f_pl + 8, (0, 0, R(-95)))])
    o = rave_opa((-4.8, -1.7, 0.0), R(90), kittel_on=True)
    walk(o, [(1, (-4.8, -1.7, 0)), (f_pl + 4, (-4.8, -1.7, 0)), (f_op, (-1.9, -1.6, 0))], bob=0.04, step=10)
    C.keys(o.root, "rotation_euler", [(f_op, (0, 0, R(90))), (f_op + 6, (0, 0, R(30)))])
    honk(o, f_op + 2, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op + 2, (R(-44), 0, R(4))), (f_op + 12, (R(-50), 0, 0))])
    glint(head_world(o, 0.6, f_ki) + Vector((0, -0.7, 0.0)), f_ki, o.head)
    mouth_open(o, [(1, (1.5, 0.6))])
    d.look([(1, (-30, 0))])
    z.look([(1, (0, 0)), (f_pl + 4, (30, 0))])
    mouth_open(z, [(1, (1, 1)), (f_pl + 6, (1.1, 1.9))])
    cam((0.0, -6.8, 2.6), (-0.6, -0.6, 1.8), 26, [(1, (0.0, -6.8, 2.6)), (n, (-0.4, -5.6, 2.5))])
    tgt_moves([(1, (-1.4, -1.0, 1.8)), (f_op, (-0.8, -0.8, 1.9)), (n, (-1.2, -1.2, 2.1))])


def s13_wer(n):
    """Dentist, eyes narrowed: 'Und wer sind Sie?'"""
    E.treatment_room()
    z = zahnarzt((0.9, -0.6, 0.0), arms8=True, rot_z=R(-40))
    speak(z, "Z3")
    wave_arms(z, 1, n + 10, period=24, amp=4, spread=0.5)
    z.lids_to([(1, 0.55)])
    z.lids = []
    z.look([(1, (20, -5))])
    for i, b in enumerate(z.brows):
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    hw = head_world(z)
    cam((hw.x - 2.0, hw.y - 3.0, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.45), 34,
        [(1, (hw.x - 2.1, hw.y - 3.2, hw.z + 0.1)), (n, (hw.x - 1.8, hw.y - 2.7, hw.z + 0.1))])


def s14_oberarzt(n):
    """Hero shot, low angle: 'Ich bin der Oberarzt.' (head mirror glints) – 'Seit 1971.' (shades come off)."""
    E.treatment_room()
    o = rave_opa((-1.5, -1.6, 0.0), R(30), kittel_on=True)
    speak(o, "O1")
    speak(o, "O2")
    f_ob = word_f("opa", 0.927)
    f_19 = word_f("opa", 2.137)
    glint(head_world(o, 0.6, f_ob) + Vector((0.2, -0.75, 0.0)), f_ob + 2, o.head)
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (f_ob, R(-10))])
    shades = [ob for ob in C.bpy.data.objects if ob.name.startswith("opa_shades")]
    for sh in shades:
        p0 = sh.location.copy()
        C.keys(sh, "location", [(1, p0), (f_19 - 4, p0), (f_19 + 4, p0 + Vector((0, -0.25, 0.9)))])
        C.keys(sh, "scale", [(1, sh.scale.copy()), (f_19 + 4, sh.scale.copy()), (f_19 + 6, (0, 0, 0))])
    o.arm(1, [(1, (R(-50), 0, 0)), (f_19 - 6, (R(-50), 0, 0)), (f_19, (R(-165), 0, R(-15))), (f_19 + 10, (R(-60), 0, 0))])
    o.lids_to([(1, 0.35), (f_19 + 4, 0.1)])
    o.lids = []
    wink(o, f_19 + 16, hold=8)
    hw = head_world(o)
    c, tgt = cam((hw.x + 0.9, hw.y - 3.2, hw.z - 0.9), (hw.x, hw.y, hw.z - 0.3), 30,
                 [(1, (hw.x + 0.9, hw.y - 3.4, hw.z - 0.9)), (n, (hw.x + 0.7, hw.y - 2.6, hw.z - 0.7))])


def s15_zaehne(n):
    """Dentist, sceptical, leaning in: 'Haben Sie überhaupt Zähne?'"""
    E.treatment_room()
    z = zahnarzt((0.9, -0.6, 0.0), arms8=True, rot_z=R(-40))
    speak(z, "Z4")
    wave_arms(z, 1, n + 10, period=24, amp=4, spread=0.5)
    C.keys(z.body, "rotation_euler", [(1, (0, 0, 0)), (n, (R(12), 0, 0))])
    for i, b in enumerate(z.brows):
        C.key_idx(b, "location", 2, [(1, b.location[2] + (0.13 if i else -0.03))])
    z.lids_to([(1, 0.4)])
    z.lids = []
    hw = head_world(z)
    cam((hw.x - 2.0, hw.y - 3.0, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.45), 34,
        [(1, (hw.x - 2.0, hw.y - 3.0, hw.z + 0.1)), (n, (hw.x - 1.6, hw.y - 2.4, hw.z + 0.05))])


def s16_zweipaar(n):
    """'Hier.' – one set of dentures. 'Zwei Paar.' – the second. Both chatter at the dentist."""
    E.treatment_room()
    o = opa((-1.5, -1.6, 0.0), rot_z=R(30), rollator=False)
    rave_look(o, 3)
    kittel(o)
    toothless(o)
    speak(o, "O3", 1.1)
    speak(o, "O4", 1.1)
    f_hi = word_f("opa", 4.275)
    f_zw = word_f("opa", 4.835)
    HOLD = (R(-120), 0, R(15))
    o.arm(0, [(1, (R(-50), 0, 0)), (f_hi - 4, (R(-50), 0, 0)), (f_hi + 1, HOLD)])
    o.arm(1, [(1, (R(-50), 0, 0)), (f_zw - 4, (R(-50), 0, 0)), (f_zw + 1, (R(-120), 0, R(-15)))])
    for side, f0 in ((0, f_hi + 1), (1, f_zw + 1)):
        hp = hand_world(o, side, f0)
        g, jaw = E.dentures(tuple(hp + Vector((0.0, -0.18, 0.15))), 1.5)
        attach(g, o.arms[side], f0)
        C.keys(g, "scale", [(1, (0, 0, 0)), (f0 - 2, (0, 0, 0)), (f0 + 1, (1.3, 1.3, 1.3)), (f0 + 4, (1, 1, 1))])
        E.chatter(jaw, f0 + 2, n + 5, period=4 if side else 3)
    o.lids_to([(1, 0.3)])
    o.lids = []
    hw = head_world(o)
    cam((hw.x + 0.6, hw.y - 3.6, hw.z - 0.5), (hw.x, hw.y, hw.z - 0.6), 30,
        [(1, (hw.x + 0.6, hw.y - 3.8, hw.z - 0.5)), (n, (hw.x + 0.5, hw.y - 3.2, hw.z - 0.5))])


def s17_gluck(n):
    """du sits up, beaming. Opa (coat) thumbs up next to him. Behind them the dentist hops – dentures on his finger."""
    h = E.treatment_room()
    C.keys(h["dpiv"], "rotation_euler", [(1, (R(-6), 0, 0))])
    d = reclined_du()
    rave_look(d, 1)
    lsd_eyes(d, size=1.6)
    mouth_open(d, [(1, (2.0, 1.2))])
    d.arm(1, [(1, (R(-150), 0, R(-25)))])
    o = opa((-1.3, -1.1, 0.0), rot_z=R(15), rollator=False)
    rave_look(o, 3, shades=True)
    kittel(o)
    o.arm(0, [(1, (R(-150), 0, R(30)))])
    mouth_open(o, [(1, (1.5, 0.7))])
    z = zahnarzt((1.6, 0.6, 0.0), arms8=True, tools=False, rot_z=R(-30))
    wave_arms(z, 1, n + 10, period=6, amp=22, spread=0.9)
    hp = hand_world(z, 1, 1)
    g, jaw = E.dentures(tuple(hp + Vector((0, -0.1, 0.0))), 1.3)
    attach(g, z.arms[1], 1)
    E.chatter(jaw, 1, n + 5, period=3)
    C.key_idx(z.root, "location", 2, [(f, 0.25 if (f // 4) % 2 else 0.0) for f in range(1, n + 6, 4)])
    mouth_open(z, [(1, (1.4, 2.4))])
    cam((0.2, -5.2, 2.3), (0.1, -0.4, 1.9), 28, [(1, (0.2, -5.4, 2.3)), (n, (0.1, -4.8, 2.3))])


def s18_rave(n):
    """Back at the rave: the dentist dances with eight glowsticks, Opa (rollator, shades) and du next to him.
    Opa winks, thumbs up, honks."""
    h = E.rave()
    z = zahnarzt((0.0, 0.6, 0.0), arms8=True, tools=False)
    rave_look(z, 4, shades=True)
    for i in range(8):
        stick_in_hand(z, i, i, 1)
    wave_arms(z, 1, n + 10, period=10, amp=26, spread=0.95)
    for i, f in enumerate(range(1, n + 10, 5)):
        C.key_idx(z.body, "location", 2, [(f, 0.12 if i % 2 else 0.0)])
    mouth_open(z, [(1, (1.6, 1.4))])
    d = du((-1.45, -0.2, 0.0), rot_z=R(15))
    rave_look(d, 1)
    lsd_eyes(d, size=1.5)
    stick_in_hand(d, 1, 2, 1)
    dance(d, 1, n, period=10)
    o = rave_opa((1.5, -0.3, 0.0), R(-15))
    for i, f in enumerate(range(1, n + 10, 5)):
        C.key_idx(o.body, "location", 2, [(f, 0.08 if i % 2 else 0.0)])
    f_end = seg_f("END")
    o.arm(0, [(f, (R(-170 + (20 if (f // 5) % 2 else 0)), 0, R(12))) for f in range(1, f_end - 20, 5)] +
          [(f_end - 8, (R(-150), 0, R(30)))])
    wink(o, f_end - 6, hold=12)
    honk(o, f_end + 4, 2)
    for f in range(8, f_end - 30, 24):
        honk(o, f, 1)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_end + 2, (R(-44), 0, R(4))), (f_end + 14, (R(-50), 0, 0))])
    mouth_open(o, [(1, (1.5, 0.7))])
    for i, g in enumerate(h["lasers"]):
        C.keys(g, "rotation_euler", [(1, (0, 0, R(-40 + i * 16))), (n, (0, 0, R(-40 + i * 16 + (60 if i % 2 else -60))))])
    C.keys(h["ball"], "rotation_euler", [(1, (0, 0, 0)), (n, (0, 0, R(300)))])
    c, tgt = cam((0.0, -7.4, 2.2), (0.0, 0.3, 1.8), 28, [(1, (0.0, -8.0, 2.2)), (f_end - 10, (0.0, -6.6, 2.1)),
                                                        (n, (0.0, -6.2, 2.1))])
    tgt_moves([(1, (0.0, 0.3, 1.8)), (f_end - 10, (0.1, 0.0, 1.9)), (n, (0.15, 0.0, 1.95))])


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
    plain_lids()
    tgt = C.bpy.data.objects.get("cam_target")
    if tgt and not (tgt.animation_data and tgt.animation_data.action):
        drift(tgt, n)
    for m in C.bpy.data.materials:
        if m.node_tree and "Principled BSDF" in m.node_tree.nodes:
            m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0
    setup_render()
    sc.cycles.transparent_max_bounces = 16
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
