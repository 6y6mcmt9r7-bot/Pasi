"""EP04 'Wenn du auf Speed bist und zu IKEA musst' – shot builder (Blender, clay look, 24 fps).

Usage: python shots_ep04.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du, Opa Heinz (signature: rollator with bike horn and
'HEINZ' plate, wink + thumbs up), Björn (store employee, yellow shirt, blue lanyard).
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
import sets_ep04 as E  # noqa: E402
import timeline_ep04 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep04-ikea", "audio")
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


def opa(loc=(0, 0, 0), rollator=True, **k):
    """Opa Heinz. With rollator: parented to the root 0.7 in front, bike horn on the right grip, 'HEINZ' plate."""
    k.setdefault("lids", 0.25)
    o = Char("opa", loc, skin=(0.88, 0.62, 0.48), top=(0.45, 0.5, 0.32), pants=(0.4, 0.35, 0.3),
             shoes=(0.3, 0.2, 0.15), hair='old', mustache=(0.93, 0.93, 0.92), cap=True, belly=1.1, pupils=0.085,
             hearing_aid=True, outfit='cardigan', **k)
    o.rol = o.horn = o.bulb = None
    if rollator:
        rol = C.rollator((0, 0, 0))
        o.horn, o.bulb = E.horn(rol, (0.47, -0.05, 1.02))
        plate = C.box((0, -0.32, 0.58), (0.5, 0.03, 0.16), C.clay("plate4", (0.97, 0.97, 0.95), bump=0), rol, 0.02)
        S.sign_text("HEINZ", (0, -0.34, 0.555), 0.12, (0.05, 0.05, 0.05), parent=rol)
        rol.parent = o.root
        rol.location = (0, -0.7, 0)
        o.rol = rol
        o.arm(0, [(1, (R(-50), 0, 0))])
        o.arm(1, [(1, (R(-50), 0, 0))])
    return o


def honk(o, f, n=1):
    """Squeeze the horn bulb at frame f (n times)."""
    for i in range(n):
        g = f + i * 5
        C.keys(o.bulb, "scale", [(g - 1, (1, 1, 1)), (g + 1, (1.25, 1.25, 0.55)), (g + 4, (1, 1, 1))])


def bjoern(loc=(0, 0, 0), **k):
    k.setdefault("lids", 0.1)
    b = Char("bjoern", loc, skin=(0.95, 0.78, 0.66), top=(0.98, 0.8, 0.1), pants=(0.15, 0.2, 0.4),
             shoes=(0.15, 0.15, 0.18), hair='neat', hair_col=(0.95, 0.85, 0.45), pupils=0.1, iris=(0.3, 0.55, 0.85),
             tie=True, seed=21, **k)
    blue = C.clay("lanyard", E.BLUE, bump=0)
    for ob in b.body.children:
        if ob.name.startswith(("tie", "knot")):
            ob.data.materials[0] = blue
        if ob.name.startswith("button"):
            ob.hide_render = True
    C.bpy.context.view_layer.update()
    M = b.body.matrix_world
    tag = C.box(tuple(M @ Vector((0.0, -0.47, b.bz + 0.45))), (0.36, 0.03, 0.2),
                C.clay("nametag", (0.97, 0.97, 0.95), bump=0), b.body, 0.02, rot=(0, 0, b.root.rotation_euler[2]))
    S.sign_text("BJÖRN", tuple(M @ Vector((0.0, -0.49, b.bz + 0.43))), 0.09, E.BLUE, parent=b.body,
                rot=(R(90), 0, b.root.rotation_euler[2]))
    return b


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


# ------------------------------------------------------------ helpers ---
def cam(loc, target, lens=40, moves=None, fstop=2.8):
    c, tgt = C.camera(loc, target, lens)
    c.data.dof.aperture_fstop = fstop
    if moves:
        C.keys(c, "location", moves)
    return c, tgt


def tgt_moves(pairs):
    C.keys(C.bpy.data.objects["cam_target"], "location", pairs)


def drift(tgt, n, amp=0.02, seed=1):
    rnd = random.Random(seed)
    base = tgt.location.copy()
    for f in range(1, n + 24, 18):
        tgt.location = base + Vector((rnd.uniform(-amp, amp), 0, rnd.uniform(-amp, amp)))
        tgt.keyframe_insert("location", frame=f)
    tgt.location = base


def head_world(c, dz=0.0, f=1):
    C.bpy.context.scene.frame_set(f)
    C.bpy.context.view_layer.update()
    p = c.head.matrix_world @ Vector((0, 0, c.hz - c.bz - 1.05 + dz))
    C.bpy.context.scene.frame_set(1)
    return p


def hand_obj(c, side):
    return [ch for ch in c.arms[side].children_recursive if ch.name.startswith("hand")][0]


def hand_world(c, side, f):
    sc = C.bpy.context.scene
    sc.frame_set(f)
    C.bpy.context.view_layer.update()
    p = hand_obj(c, side).matrix_world.translation.copy()
    sc.frame_set(1)
    return p


def attach(obj, parent, f):
    """Parent obj to parent keeping its current world transform as seen at frame f."""
    sc = C.bpy.context.scene
    sc.frame_set(f)
    C._parent_keep(obj, parent)
    sc.frame_set(1)


def walk(char, pairs, bob=0.07, step=6):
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


def shake_body(c, f0, f1, amp=4.0, period=2, axis=1):
    sgn = 1
    for f in range(f0, f1 + 1, max(1, period // 2)):
        c.body.rotation_euler[axis] = sgn * R(amp)
        c.body.keyframe_insert("rotation_euler", index=axis, frame=f)
        sgn = -sgn
    c.body.rotation_euler[axis] = 0
    c.body.keyframe_insert("rotation_euler", index=axis, frame=f1 + 2)


def jitter_head(c, f0, f1, amp=4.0, seed=5):
    """Speed: tiny fast head twitches."""
    rnd = random.Random(seed)
    for f in range(f0, f1 + 1, 2):
        c.head.rotation_euler = (R(rnd.uniform(-amp, amp) * 0.5), R(rnd.uniform(-amp, amp) * 0.5),
                                 R(rnd.uniform(-amp, amp)))
        c.head.keyframe_insert("rotation_euler", frame=f)


def mouth_open(c, pairs):
    for f, (w, h) in pairs:
        c.mouth.scale = (w, 1, h)
        c.mouth.keyframe_insert("scale", frame=f)


def wired(c, f0=1, pupils=2.0):
    """Speed face: lids wide open, huge pupils, clenched grin."""
    c.lids_to([(f0, 0.0)])
    c.lids = []
    c.pupil_size([(f0, pupils)])
    mouth_open(c, [(f0, (1.6, 0.45))])
    for b in c.brows:
        C.key_idx(b, "location", 2, [(f0, b.location[2] + 0.08)])


def plain_lids():
    """Eyelids get a plain skin material (the stubble dots of skin_mat use object space and show on a closed lid)."""
    for c in char2.ALL:
        for ep in c.eyes:
            for ch in ep.children:
                if ch.name.startswith("lid"):
                    m = ch.data.materials[0]
                    mix = [nd for nd in m.node_tree.nodes if nd.type == 'MIX']
                    rgb = tuple(mix[0].inputs["A"].default_value[:3]) if mix else (0.85, 0.6, 0.5)
                    ch.data.materials[0] = C.clay("lidplain_" + c.name, rgb, sss=0.0, bump=0.0)


def sleep_eyes(c, f_close, f_open=None):
    """Lids fully shut from f_close (pupils + highlights hidden so nothing pokes through)."""
    pairs = [(1, 0.18), (max(1, f_close - 3), 0.18 if f_close > 3 else 1.0), (f_close, 1.0)]
    if f_open:
        pairs += [(f_open, 1.0), (f_open + 3, 0.1)]
    c.lids_to(pairs)
    c.lids = []
    for p in c.pupils:
        C.keys(p, "scale", [(1, (1, 1, 1) if f_close > 1 else (0, 0, 0)), (max(1, f_close - 1), (1, 1, 1) if f_close > 1 else (0, 0, 0)),
                            (f_close, (0, 0, 0))] + ([(f_open, (0, 0, 0)), (f_open + 1, (1, 1, 1))] if f_open else []))


def wink(o, f, hold=9):
    """Opa's signature wink (right eye)."""
    if len(o.lids) > 1:
        C.key_idx(o.lids[1], "rotation_euler", 0, [(1, o._lid_open), (f - 1, o._lid_open), (f + 2, R(88)),
                                                    (f + 2 + hold, R(88)), (f + 5 + hold, o._lid_open)])
        o.lids = [o.lids[0]]


def zees(c, f0, f1, every=14):
    """Snore Z letters rising from the head."""
    m = C.clay("zzz", (0.25, 0.35, 0.9), bump=0)
    hw = head_world(c)
    i = 0
    for st in range(f0, f1, every):
        z = S.sign_text("Z", tuple(hw + Vector((0.4, -0.3, 0.5))), 0.35 + 0.08 * (i % 3), (0.25, 0.35, 0.9),
                        extrude=0.03)
        p0 = hw + Vector((0.4, -0.3, 0.5))
        C.keys(z, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 4, (1, 1, 1)), (st + 26, (1, 1, 1)),
                            (st + 30, (0, 0, 0))])
        C.keys(z, "location", [(st, p0), (st + 30, p0 + Vector((0.5 + 0.2 * (i % 2), 0, 1.3)))])
        i += 1


def koettbullar_plate(loc, parent=None):
    x, y, z = loc
    g = C.empty(loc, "kplate", parent)
    C.cyl((x, y, z), 0.22, 0.03, C.clay("porcelain", (0.97, 0.97, 0.95), rough=0.2, bump=0), g, verts=32, bevel=0.01)
    rnd = random.Random(3)
    for i in range(7):
        a = i / 7 * 2 * math.pi
        C.sphere((x + math.cos(a) * 0.11, y + math.sin(a) * 0.11, z + 0.05), 0.05, (1, 1, 0.9),
                 C.clay("meatball", (0.45, 0.25, 0.12), bump=0.4), g, seg=16, name="ball")
    C.sphere((x, y, z + 0.05), 0.05, (1, 1, 0.9), C.clay("meatball", (0.45, 0.25, 0.12), bump=0.4), g, seg=16)
    C.sphere((x + 0.12, y - 0.1, z + 0.03), 0.05, (1.2, 1, 0.4), C.clay("lingon", (0.75, 0.05, 0.15), gloss=True), g)
    return g


def blow_cap(o, f0, dirx=1.0, n=40):
    """Detach Opa's flat cap at f0 and send it spinning up and away."""
    parts = [ch for ch in o.head.children if ch.name.split(".")[0] in ("cap", "brim", "capbutton")]
    C.bpy.context.view_layer.update()
    hw = head_world(o, 0.33)
    piv = C.empty(tuple(hw), "cappiv")
    for p in parts:
        attach(p, piv, 1)
    C.keys(piv, "location", [(f0, hw), (f0 + 8, hw + Vector((dirx * 1.2, 0.3, 1.4))),
                             (f0 + 22, hw + Vector((dirx * 2.6, 0.8, 0.3))), (f0 + 30, hw + Vector((dirx * 3.0, 1.0, -2.0)))])
    C.keys(piv, "rotation_euler", [(f0, (0, 0, 0)), (f0 + 30, (R(200), R(90), R(700)))])
    return piv


# ------------------------------------------------------------ shots ---
def f01_parkplatz(n):
    """Store from above, crane down to Opa Heinz (honks his horn) and du in front of Opa's car."""
    E.parking_lot()
    S.car2((3.4, -1.2, 0), (0.85, 0.75, 0.55), rot_z=0, sign=False, name="opacar", plate="HZ-OH 87")
    o = opa((1.3, -4.0, 0.0), rot_z=R(-10))
    d = du((-0.4, -3.7, 0.0), rot_z=R(12))
    f_opa = word_f("narrator", 0.874)
    f_nur = word_f("narrator", 2.521)
    f_kau = word_f("narrator", 3.309)
    honk(o, f_opa + 4, 2)
    o.arm(1, [(f_opa, (R(-50), 0, 0)), (f_opa + 3, (R(-44), 0, R(4))), (f_opa + 12, (R(-50), 0, 0))])
    # 'Nur ein Regal kaufen' – Opa holds up the shopping list
    o.arm(0, [(f_nur - 4, (R(-50), 0, 0)), (f_nur + 2, (R(-165), 0, R(10)))])
    hp = hand_world(o, 0, f_nur + 2)
    grp = C.empty(tuple(hp), "notegrp")
    C.box(tuple(hp + Vector((0, -0.12, 0.28))), (0.42, 0.02, 0.5), C.clay("note", (0.98, 0.96, 0.86), bump=0), grp, 0.01)
    S.sign_text("1 REGAL", tuple(hp + Vector((0, -0.14, 0.4))), 0.09, (0.1, 0.1, 0.5), parent=grp)
    S.sign_text("KÖTTBULLAR", tuple(hp + Vector((0, -0.14, 0.26))), 0.075, (0.6, 0.1, 0.1), parent=grp)
    attach(grp, o.arms[0], f_nur + 2)
    C.keys(grp, "scale", [(1, (0, 0, 0)), (f_nur - 1, (0, 0, 0)), (f_nur + 2, (1.7, 1.7, 1.7))])
    o.look([(1, (-10, 0)), (f_opa, (0, 0)), (f_nur + 4, (0, 12))])
    mouth_open(o, [(1, (1, 1)), (f_opa + 2, (1.3, 1.2)), (f_nur, (1, 1))])
    # du: bored, hands in the hoodie pocket, yawns at 'kaufen'
    d.arm(0, [(1, (R(-12), 0, R(30)))])
    d.arm(1, [(1, (R(-12), 0, R(-30)))])
    d.lids_to([(1, 0.45), (f_kau, 0.45), (f_kau + 4, 0.8), (n, 0.7)])
    d.lids = []
    mouth_open(d, [(1, (1, 1)), (f_kau, (1, 1)), (f_kau + 5, (1.2, 2.2)), (n, (1.1, 1.8))])
    C.key_idx(d.head, "rotation_euler", 0, [(f_kau, 0), (f_kau + 5, R(-14))])
    # camera: on the sign, then crane down to the two
    cam((0.3, -14.0, 7.5), (0.0, 11.0, 5.8), 34,
        [(1, (0.3, -14.0, 7.0)), (f_opa - 6, (0.3, -13.0, 6.2)), (f_opa + 8, (0.6, -10.6, 2.6)), (n, (0.6, -9.8, 2.4))])
    tgt_moves([(1, (0.0, 11.0, 5.8)), (f_opa - 6, (0.0, 11.0, 5.6)), (f_opa + 8, (0.45, -3.8, 1.85)),
               (n, (0.45, -3.8, 1.9))])


def f02_koettbullar(n):
    """Opa close: 'Nur ein Regal.' (finger up) – 'Und Köttbullar.' (dreamy, thought bubble with meatballs)."""
    E.parking_lot()
    S.car2((3.4, -1.2, 0), (0.85, 0.75, 0.55), rot_z=0, sign=False, name="opacar", plate="HZ-OH 87")
    o = opa((1.3, -4.0, 0.0), rot_z=R(-10))
    speak(o, "O1")
    f_und = word_f("opa", 1.853)
    o.arm(0, [(1, (R(-50), 0, 0)), (5, (R(-150), 0, R(15))), (f_und - 2, (R(-150), 0, R(15))),
              (f_und + 6, (R(-60), 0, R(30)))])
    o.look([(1, (0, 0)), (f_und, (0, 0)), (f_und + 5, (-15, 25))])
    o.lids_to([(1, 0.3), (f_und, 0.3), (f_und + 5, 0.55)])
    o.lids = []
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.03), (f_und, b.location[2] - 0.03),
                                     (f_und + 4, b.location[2] + 0.06)])
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (f_und, 0), (f_und + 8, R(-9))])
    # thought bubble
    hw = head_world(o)
    bub = C.empty(tuple(hw + Vector((-0.85, -0.2, 0.85))), "bubble")
    bc = hw + Vector((-0.85, -0.2, 0.85))
    wm = C.clay("bubble", (0.98, 0.98, 0.98), bump=0)
    C.sphere(tuple(bc), 0.62, (1.25, 0.35, 0.95), wm, bub)
    for i, (dx, dz, r) in enumerate(((0.55, -0.72, 0.13), (0.78, -0.92, 0.08))):
        C.sphere(tuple(bc + Vector((dx, 0, dz))), r, (1, 0.5, 1), wm, bub)
    kp = koettbullar_plate(tuple(bc + Vector((0, -0.28, -0.1))), bub)
    kp.rotation_euler[0] = R(65)
    C.keys(bub, "scale", [(1, (0, 0, 0)), (f_und + 2, (0, 0, 0)), (f_und + 7, (1.12, 1.12, 1.12)), (f_und + 10, (1, 1, 1))])
    cam((hw.x - 0.6, hw.y - 4.6, hw.z + 0.1), (hw.x - 0.4, hw.y, hw.z + 0.25), 36,
        [(1, (hw.x - 0.6, hw.y - 4.6, hw.z + 0.05)), (n, (hw.x - 0.6, hw.y - 4.2, hw.z + 0.15))])


def f03_speed(n):
    """Behind the car: du dips a finger into the baggie, licks it – and again. Eyes explode."""
    E.parking_lot()
    S.car2((1.9, 0.6, 0), (0.85, 0.75, 0.55), rot_z=0, sign=False, name="opacar", plate="HZ-OH 87")
    o = opa((-2.6, 2.6, 0.0), rot_z=R(180))   # in the background, facing the store, oblivious
    o.arm(0, [(1, (R(-50), 0, 0))])
    d = du((0.0, -1.6, 0.0))
    f_fs = word_f("narrator", 6.313)
    f_sp = word_f("narrator", 6.871)
    f_da = word_f("narrator", 7.959)
    f_ei = word_f("narrator", 8.365)
    BAG = (R(-72), 0, R(-28))          # right hand: holds the bag in front of the chest
    AT = (R(-72), 0, R(56))            # left hand at the bag
    IN = (R(-66), 0, R(58))            # finger in the bag
    MO = (R(-132), 0, R(34))           # finger at the mouth
    d.arm(1, [(1, (R(-10), 0, 0)), (6, BAG)])
    d.arm(0, [(1, (R(-10), 0, R(5))), (f_fs - 10, AT), (f_fs - 3, IN), (f_fs + 2, IN), (f_sp - 3, MO),
              (f_sp + 5, MO), (f_da - 7, AT), (f_da - 2, IN), (f_da + 1, IN), (f_ei - 3, MO), (f_ei + 4, MO),
              (f_ei + 9, (R(-40), 0, R(-20)))])
    hp = hand_world(d, 1, 8)
    bag = E.baggie(tuple(hp + Vector((-0.1, -0.16, 0.0))))
    bag.scale = (1.7, 1.7, 1.7)
    attach(bag, d.arms[1], 8)
    C.keys(bag, "scale", [(1, (0, 0, 0)), (5, (0, 0, 0)), (8, (1.7, 1.7, 1.7))])
    # white powder on the finger tip (the thumb sphere of the left hand reads as the finger)
    hp0 = hand_world(d, 0, f_fs + 2)
    tip = C.sphere(tuple(hp0 + Vector((0.06, -0.16, 0.1))), 0.07, (1, 1, 1),
                   C.clay("powder", (0.97, 0.97, 0.97), rough=0.95, bump=0.4), name="tip")
    attach(tip, d.arms[0], f_fs + 2)
    C.keys(tip, "scale", [(1, (0, 0, 0)), (f_fs, (0, 0, 0)), (f_fs + 1, (1, 1, 1)), (f_sp + 1, (1, 1, 1)),
                          (f_sp + 2, (0, 0, 0)), (f_da, (0, 0, 0)), (f_da + 1, (1.2, 1.2, 1.2)), (f_ei - 1, (1.2, 1.2, 1.2)),
                          (f_ei, (0, 0, 0))])
    # face: looks down at the bag, licks, first jolt, second: total overdrive
    d.look([(1, (0, 0)), (f_fs - 12, (0, 0)), (f_fs - 8, (-8, -30)), (f_sp - 4, (-8, -30)), (f_sp, (0, 0)),
            (f_da - 8, (-8, -30)), (f_ei - 4, (0, 0))])
    d.lids_to([(1, 0.3), (f_sp - 2, 0.4), (f_sp + 2, 0.0), (f_sp + 10, 0.15), (f_ei, 0.15), (f_ei + 2, 0.0)])
    d.lids = []
    d.pupil_size([(1, 1.0), (f_sp, 1.0), (f_sp + 2, 1.5), (f_ei, 1.5), (f_ei + 2, 2.3), (n, 2.2)])
    mouth_open(d, [(1, (1, 1)), (f_sp - 4, (1, 1)), (f_sp - 2, (0.8, 1.5)), (f_sp + 3, (1.3, 0.6)),
                   (f_ei - 3, (0.8, 1.5)), (f_ei + 2, (1.7, 0.45))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, 0), (f_fs - 10, R(10)), (f_sp - 4, R(8)), (f_sp, R(-14)),
                                            (f_sp + 6, 0), (f_da - 6, R(10)), (f_ei - 3, R(4)), (f_ei, R(-18))])
    for b in d.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_sp, b.location[2]), (f_sp + 2, b.location[2] + 0.07),
                                     (f_ei + 2, b.location[2] + 0.11)])
    shake_body(d, f_ei, n, amp=2.5, period=2, axis=1)
    jitter_head(d, f_ei + 3, n, amp=5)
    d.sweat(2)
    C.keys(d.torso, "scale", [(f, (1, 1.04 if (f // 3) % 2 else 1.0, 1)) for f in range(f_ei, n + 1, 3)])
    hw = head_world(d)
    c, tgt = cam((0.45, -5.2, 1.95), (0.0, -1.6, 1.65), 42,
                 [(1, (0.45, -5.4, 1.95)), (f_ei - 2, (0.4, -5.0, 1.95)), (f_ei + 2, (0.3, -5.7, 2.15)),
                  (n, (0.25, -5.5, 2.2))], fstop=4.0)
    tgt_moves([(1, (0.0, -1.6, 1.6)), (f_ei - 2, (0.0, -1.6, 1.7)), (f_ei + 2, (hw.x, hw.y, hw.z - 0.05)),
               (n, (hw.x, hw.y, hw.z - 0.05))])
    C.shake(c, f_ei + 2, n, amp=0.03, seed=4)


def f04_rennen(n):
    """Showroom: du shoots past twice as a blur; the second pass blows Opa's cap off."""
    E.showroom()
    sc = C.bpy.context.scene
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    o = opa((-0.9, -2.2, 0.0), rot_z=R(-15))
    d = du((-20, 0.4, 0.0), rot_z=R(90))
    wired(d)
    f1 = word_f("narrator", 9.501)
    f_zw = word_f("narrator", 11.792)
    # pass 1: left -> right along the walkway
    C.keys(d.root, "location", [(1, (-20, 0.4, 0)), (f1, (-6, 0.4, 0)), (f1 + 10, (6, 0.4, 0)), (f1 + 13, (14, 0.4, 0))])
    C.keys(d.root, "rotation_euler", [(1, (0, 0, R(90))), (f1 + 13, (0, 0, R(90))), (f1 + 14, (0, 0, R(-90))),
                                      (f_zw - 9, (0, 0, R(-90)))])
    # pass 2 ('Zweimal'): right -> left, closer, right behind Opa
    C.keys(d.root, "location", [(f_zw - 9, (14, -0.9, 0)), (f_zw - 5, (5, -0.9, 0)), (f_zw + 5, (-6, -0.9, 0)),
                                (f_zw + 9, (-14, -0.9, 0)), (n, (-22, -0.9, 0))])
    C.set_linear(d.root)
    C.key_idx(d.body, "rotation_euler", 0, [(1, R(22))])
    d.arm(0, [(f, (R(-70), 0, 0) if (f // 2) % 2 else (R(50), 0, 0)) for f in range(1, n + 1, 2)])
    d.arm(1, [(f, (R(50), 0, 0) if (f // 2) % 2 else (R(-70), 0, 0)) for f in range(1, n + 1, 2)])
    # Opa: head follows the blur, cap flies off on pass 2
    C.key_idx(o.head, "rotation_euler", 2, [(1, R(-30)), (f1 + 1, R(-30)), (f1 + 6, R(35)), (f_zw - 6, R(30)),
                                           (f_zw - 2, R(30)), (f_zw + 2, R(-40)), (n, R(-35))])
    o.look([(1, (20, 0)), (f1 + 6, (-20, 0)), (f_zw - 2, (-20, 0)), (f_zw + 2, (25, 0))])
    o.lids_to([(1, 0.25), (f_zw, 0.25), (f_zw + 1, 0.9), (f_zw + 4, 0.0), (f_zw + 12, 0.0), (f_zw + 16, 0.3)])
    o.lids = []
    blow_cap(o, f_zw - 1, dirx=-1.0)
    shake_body(o, f_zw, f_zw + 12, amp=5, period=2, axis=1)
    mouth_open(o, [(1, (1, 1)), (f_zw, (1, 1)), (f_zw + 3, (0.8, 1.7))])
    for m in [ch for ch in o.head.children if ch.name.startswith("must")]:
        C.key_idx(m, "rotation_euler", 2, [(f, R(12) if (f // 2) % 2 else R(-12)) for f in range(f_zw, f_zw + 14, 2)] +
                  [(f_zw + 16, 0)])
    cam((-0.2, -8.2, 2.1), (-0.3, 0.0, 1.8), 30, [(1, (-0.2, -8.2, 2.1)), (n, (-0.4, -7.6, 2.0))])


def f05_hej(n):
    """Björn waves cheerfully; du (back to camera) vibrates in the foreground."""
    E.showroom()
    b = bjoern((0.7, 1.2, 0.0), rot_z=R(-18))
    speak(b, "B1")
    b.arm(1, [(f, (R(-165), 0, R(-25) if (f // 4) % 2 else R(5))) for f in range(1, n + 1, 4)])
    mouth_open(b, [(1, (1.4, 1.0))])
    b.look([(1, (8, -4))])
    for br in b.brows:
        C.key_idx(br, "location", 2, [(1, br.location[2] + 0.05)])
    C.key_idx(b.root, "location", 2, [(f, 0.06 * abs(math.sin(f / 3))) for f in range(1, 14, 2)] + [(15, 0)])
    d = du((-1.55, -1.1, 0.0), rot_z=R(150))
    wired(d)
    shake_body(d, 1, n, amp=3, period=2, axis=1)
    jitter_head(d, 1, n, amp=5)
    d.arm(0, [(f, (R(-30 - (f % 5) * 6), 0, R(10))) for f in range(1, n + 1, 2)])
    hw = head_world(b)
    cam((-0.5, -5.8, 2.5), (hw.x - 0.55, hw.y, hw.z - 0.45), 36, [(1, (-0.5, -5.8, 2.5)), (n, (-0.4, -5.3, 2.45))])


def f06_kasse(n):
    """Checkout: a rising tower of boxes, a whole kitchen rolls in, du slaps down cash. Opa: one box, Köttbullar."""
    E.checkout()
    b = bjoern((3.8, 2.0, 0.0), rot_z=R(-50))
    d = du((1.75, 0.45, 0.0), rot_z=R(75))
    wired(d)
    shake_body(d, 1, n, amp=2, period=2, axis=1)
    jitter_head(d, 1, n, amp=3)
    f_ka = word_f("narrator", 13.25)
    f_ku = word_f("narrator", 14.58)
    f_bar = word_f("narrator", 15.682)
    # tower of 40 flat-packs behind du, popping in
    rnd = random.Random(5)
    for i in range(40):
        col, row = i % 3, i // 3
        p = (0.0 + col * 0.95 - 0.95, 2.6 + (i % 2) * 0.1, row * 0.24)
        fp = E.flatpack(p, (0.9, 0.5, 0.22), rot_z=R(rnd.uniform(-6, 6)), label=(i % 3 == 1))
        st = f_ka + int(i * 0.5)
        C.keys(fp, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 2, (1.15, 1.15, 1.15)), (st + 4, (1, 1, 1))])
    # the kitchen rolls in from the left
    kit = C.empty((-6.0, 0.6, 0), "kitchen")
    km = C.clay("kitchenfront", (0.95, 0.95, 0.93), bump=0.03)
    C.box((-6.0, 0.6, 0.55), (2.4, 0.7, 0.9), km, kit, 0.03)
    C.box((-6.0, 0.6, 1.02), (2.5, 0.75, 0.06), C.clay("worktop", E.WOOD, bump=0.05), kit, 0.02)
    C.box((-5.5, 0.6, 1.03), (0.6, 0.45, 0.04), C.clay("sink", (0.75, 0.76, 0.8), gloss=True), kit, 0.02)
    C.capsule((-5.5, 0.85, 1.05), (-5.5, 0.75, 1.4), 0.03, C.clay("tap", (0.75, 0.76, 0.8), gloss=True), kit)
    for i in range(3):
        C.box((-6.8 + i * 0.8, 0.24, 0.55), (0.72, 0.02, 0.8), C.clay("kdoor", (0.9, 0.9, 0.88), bump=0.02), kit, 0.02)
    C.box((-6.0, 0.6, 2.2), (2.4, 0.4, 0.7), km, kit, 0.03)
    C.keys(kit, "location", [(1, (-6.0, 0.6, 0)), (f_ku - 3, (-6.0, 0.6, 0)), (f_ku + 6, (5.0, 0.0, 0)),
                             (f_ku + 9, (4.75, 0.0, 0))])
    # cash: du slaps a stack down, bundles fly onto the belt
    d.arm(1, [(1, (R(-40), 0, 0)), (f_bar - 6, (R(-150), 0, 0)), (f_bar, (R(-75), 0, 0))])
    hp = hand_world(d, 1, f_bar)
    cs = E.cash_stack(tuple(hp + Vector((0.12, 0, -0.1))))
    attach(cs, d.arms[1], f_bar)
    C.keys(cs, "scale", [(1, (0, 0, 0)), (f_bar - 7, (0, 0, 0)), (f_bar - 5, (1, 1, 1))])
    for i in range(6):
        bn = E.cash_stack((3.2, 1.0, 0.95))
        p0 = Vector((2.3, 0.6, 1.2))
        p1 = Vector((2.6 + i * 0.28, 0.9 + (i % 2) * 0.15, 0.95))
        C.keys(bn, "scale", [(1, (0, 0, 0)), (f_bar, (0, 0, 0)), (f_bar + 1, (0.6, 0.6, 0.6))])
        C.keys(bn, "location", [(f_bar, p0), (f_bar + 4 + i, (p0 + p1) / 2 + Vector((0, 0, 0.9))), (f_bar + 8 + i, p1)])
        C.keys(bn, "rotation_euler", [(f_bar, (0, 0, 0)), (f_bar + 8 + i, (R(360), 0, R(90 * i)))])
    b.pupil_size([(1, 1.0), (f_ka + 4, 1.0), (f_ka + 8, 0.6), (f_bar + 2, 0.4)])
    b.lids_to([(1, 0.1), (f_ka + 4, 0.0)])
    b.lids = []
    mouth_open(b, [(1, (1.3, 1.0)), (f_ka + 4, (1.3, 1.0)), (f_ka + 8, (0.8, 1.8)), (f_bar + 2, (0.7, 2.2))])
    C.key_idx(b.head, "rotation_euler", 0, [(1, 0), (f_ka + 6, R(-12)), (f_ku + 4, R(-4)), (f_bar, R(10))])
    # Opa in the queue (right foreground) with one box and a plate of Köttbullar, deadpan
    o = opa((4.3, -1.0, 0.0), rot_z=R(-35))
    E.flatpack((0, 0, 0), (0.6, 0.15, 0.25), label=True, parent=None, name="opabox")
    ob = C.bpy.data.objects["opabox"]
    ob.parent = o.rol
    ob.location = (0, -0.12, 0.7)
    o.look([(1, (35, 0)), (f_ku, (35, 0)), (f_ku + 4, (-10, 0))])
    o.lids_to([(1, 0.45)])
    o.lids = []
    cam((2.2, -6.4, 2.9), (2.5, 0.9, 1.6), 30, [(1, (2.2, -6.4, 2.9)), (n, (2.4, -5.8, 2.8))])
    tgt_moves([(1, (2.4, 0.9, 1.7)), (f_ku, (2.2, 0.9, 1.6)), (f_bar, (2.6, 0.8, 1.4)), (n, (2.6, 0.8, 1.45))])


def f07_aufbau(n):
    """du assembles everything in the showroom at speed: shelves pop up around him, the manual flies away."""
    E.showroom()
    sc = C.bpy.context.scene
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.6
    d = du((0.0, -0.4, 0.0))
    wired(d)
    shake_body(d, 1, n, amp=3, period=2, axis=1)
    jitter_head(d, 1, n, amp=4)
    for side, sg in ((0, 1), (1, -1)):
        d.arm(side, [(f, (R(-100 + 40 * ((f // 2 + side) % 2)), 0, sg * R(20 + 25 * ((f // 3) % 2))))
                     for f in range(1, n + 1, 2)])
    f_oh = word_f("narrator", 18.565)
    rnd = random.Random(7)
    spots = [(-2.0, 0.9), (2.1, 1.0), (-1.3, 2.0), (1.3, 2.0), (-2.6, 2.5), (2.7, 2.4), (0.0, 2.9)]
    for i, (x, y) in enumerate(spots):
        sh = E.kallax((x, y, 0), 2, 3 + i % 3, rgb=(0.97, 0.96, 0.93) if i % 2 else E.WOOD, seed=20 + i)
        st = 3 + i * 6
        C.keys(sh, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 3, (1.15, 1.15, 1.3)), (st + 6, (1, 1, 1))])
    # boards and screws flying off du
    wood = C.clay("board", E.WOOD, bump=0.05)
    for i in range(16):
        o = C.box((0, -0.6, 1.4), (0.5, 0.06, 0.1), wood, None, 0.01, "board") if i % 2 else \
            C.cyl((0, -0.6, 1.4), 0.02, 0.12, C.clay("screw", (0.7, 0.7, 0.72), gloss=True), name="screw")
        st = 2 + i * 4
        end = Vector((rnd.uniform(-2.5, 2.5), rnd.uniform(-0.5, 2.5), rnd.uniform(0.2, 2.5)))
        C.keys(o, "location", [(st, (0, -0.6, 1.4)), (st + 6, tuple(end))])
        C.keys(o, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 1, (1, 1, 1)), (st + 6, (1, 1, 1)), (st + 7, (0, 0, 0))])
        C.keys(o, "rotation_euler", [(st, (0, 0, 0)), (st + 6, (R(rnd.uniform(200, 600)), R(90), R(rnd.uniform(0, 400))))])
    # the manual flies at the camera at 'Ohne Anleitung'
    man = C.empty((0.5, -0.9, 1.4), "manual")
    C.box((0.5, -0.9, 1.4), (0.42, 0.02, 0.6), C.clay("manualpaper", (0.97, 0.97, 0.95), bump=0), man, 0.01)
    S.sign_text("ANLEITUNG", (0.5, -0.92, 1.55), 0.07, (0.05, 0.05, 0.05), parent=man)
    C.box((0.5, -0.92, 1.3), (0.25, 0.01, 0.2), C.clay("manualdraw", (0.6, 0.6, 0.62), bump=0), man, 0.0)
    C.keys(man, "scale", [(1, (0, 0, 0)), (f_oh - 4, (0, 0, 0)), (f_oh - 2, (1, 1, 1))])
    C.keys(man, "location", [(f_oh - 2, (0.5, -0.9, 1.4)), (f_oh + 8, (0.9, -4.5, 2.4)), (f_oh + 14, (1.6, -6.8, 2.8))])
    C.keys(man, "rotation_euler", [(f_oh - 2, (0, 0, 0)), (f_oh + 14, (R(30), R(140), R(60)))])
    # Opa right foreground, eating Köttbullar, unimpressed
    o = opa((2.0, -2.3, 0.0), rot_z=R(-28), rollator=False)
    o.arm(0, [(1, (R(-80), 0, R(25)))])
    hp = hand_world(o, 0, 1)
    kp = koettbullar_plate(tuple(hp + Vector((0.05, -0.15, 0.12))))
    attach(kp, o.arms[0], 1)
    o.arm(1, [(f, (R(-105), 0, R(-25)) if (f // 12) % 2 else (R(-70), 0, R(-20))) for f in range(1, n + 1, 6)])
    mouth_open(o, [(f, (1.1, 0.5 if (f // 4) % 2 else 1.0)) for f in range(1, n + 1, 4)])
    o.look([(1, (35, 0))])
    o.lids_to([(1, 0.5)])
    o.lids = []
    cam((0.6, -7.4, 2.4), (0.3, 0.6, 1.6), 28, [(1, (0.6, -7.4, 2.4)), (n, (0.7, -6.8, 2.3))])


def f08_wohnen(n):
    """Björn panics; behind him du peeks out of a shelf fort with a night cap: home."""
    E.showroom()
    b = bjoern((-0.75, -0.8, 0.0), rot_z=R(10))
    speak(b, "B2", amp=1.2)
    b.arm(0, [(1, (R(-40), 0, 0)), (5, (R(-170), 0, R(45)))])
    b.arm(1, [(1, (R(-40), 0, 0)), (5, (R(-170), 0, R(-45)))])
    b.lids_to([(1, 0.0)])
    b.lids = []
    b.pupil_size([(1, 0.5)])
    b.look([(1, (0, 0))])
    for i, br in enumerate(b.brows):
        C.key_idx(br, "location", 2, [(1, br.location[2] + 0.1)])
        C.key_idx(br, "rotation_euler", 1, [(1, R(20) if i == 0 else R(-20))])
    C.key_idx(b.root, "location", 2, [(f, 0.12 * abs(math.sin(f / 2.5))) for f in range(1, n + 1, 2)])
    b.sweat(3)
    # shelf fort
    for i, (x, nz) in enumerate(((-1.9, 4), (-1.05, 4), (1.05, 4), (1.9, 4))):
        E.kallax((x, 2.4, 0), 2, nz, rgb=(0.97, 0.96, 0.93) if i % 2 else E.WOOD, seed=30 + i)
    E.kallax((0.0, 2.6, 0), 2, 3, seed=40)
    S.sign_text("ZUHAUSE", (0.0, 2.2, 1.45), 0.22, (0.85, 0.1, 0.2), extrude=0.02)
    d = du((1.1, 3.0, 0.1), rot_z=R(-10))
    wired(d)
    d.arm(1, [(f, (R(-160), 0, R(-25) if (f // 5) % 2 else R(5))) for f in range(1, n + 1, 5)])
    jitter_head(d, 1, n, amp=3)
    hw = head_world(d)
    cap_m = C.clay("nightcap", (0.85, 0.15, 0.2), bump=0.2)
    C.bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.55, depth=1.0, location=tuple(hw + Vector((0, 0.05, 0.75))),
                                      rotation=(R(-15), 0, R(-20)))
    cone = C.bpy.context.object
    cone.data.materials.append(cap_m)
    C._parent_keep(cone, d.head)
    C.sphere(tuple(hw + Vector((-0.16, 0.18, 1.25))), 0.12, (1, 1, 1), C.clay("pompom", (0.98, 0.98, 0.96), bump=0.3), d.head)
    bw = head_world(b)
    cam((0.3, -6.0, 2.4), (0.15, 0.8, 2.15), 32, [(1, (0.3, -6.0, 2.4)), (n, (0.2, -5.4, 2.4))])


def f09_teelichter(n):
    """Tea lights fly from a heap into six piles, each with a hand-written card. They are all white."""
    E.showroom()
    tz = 0.86
    C.box((0, 0.2, tz - 0.03), (3.2, 1.3, 0.06), C.clay("tabletop4", E.WOOD, bump=0.05), None, 0.02)
    for sx in (-1.45, 1.45):
        for sy in (-0.35, 0.75):
            C.cyl((sx, sy, tz / 2), 0.04, tz, C.clay("tableleg", (0.2, 0.2, 0.2)))
    d = du((0.0, 1.35, 0.0))
    wired(d)
    jitter_head(d, 1, n, amp=3)
    for side, sg in ((0, 1), (1, -1)):
        d.arm(side, [(f, (R(-70 + 15 * ((f // 2 + side) % 2)), 0, sg * R(10 + 30 * ((f // 2) % 3) / 2)))
                     for f in range(1, n + 1, 2)])
    labels = ["WEISS", "AUCH WEISS", "WEISSER", "ELFENBEIN?", "SCHNEE", "WEISS 2"]
    piles = [(-1.25 + i * 0.5, -0.15) for i in range(6)]
    for i, ((x, y), lb) in enumerate(zip(piles, labels)):
        C.box((x, y - 0.25, tz + 0.08), (0.42, 0.02, 0.16), C.clay("card", (0.98, 0.96, 0.86), bump=0), None, 0.005,
              rot=(R(-20), 0, 0))
        S.sign_text(lb, (x, y - 0.265, tz + 0.08), 0.05 if len(lb) > 6 else 0.065, (0.1, 0.1, 0.45),
                    rot=(R(70), 0, 0))
    rnd = random.Random(9)
    heap = Vector((0.0, 0.55, tz))
    for i in range(42):
        p0 = heap + Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.15, 0.15), 0.05 * (i % 4)))
        tl = E.tealight(tuple(p0))
        x, y = piles[i % 6]
        k = i // 6
        p1 = Vector((x + (k % 2) * 0.13 - 0.06, y + (k // 2 % 2) * 0.12, tz + 0.05 * (k // 4)))
        st = 2 + i
        C.keys(tl, "location", [(1, p0), (st, p0), (st + 2, (p0 + p1) / 2 + Vector((0, 0, 0.35))), (st + 4, p1)])
    cam((0.15, -2.6, 2.5), (0.0, 0.25, 1.15), 30, [(1, (0.15, -2.7, 2.5)), (n, (0.1, -2.3, 2.4))])


def f10_weiss(n):
    """Extreme close-up: du holds one tea light next to his face. Realisation. The eye twitches."""
    E.showroom()
    d = du((0.0, 0.0, 0.0))
    d.arm(1, [(1, (R(-118), 0, R(-32)))])
    hp = hand_world(d, 1, 1)
    tl = E.tealight(tuple(hp + Vector((-0.02, -0.2, 0.13))))
    tl.scale = (2.4, 2.4, 2.4)
    tl.rotation_euler[0] = R(-60)
    attach(tl, d.arms[1], 1)
    d.pupil_size([(1, 2.2), (8, 0.6), (14, 1.8), (20, 0.7), (n, 0.9)])
    d.look([(1, (-25, -5)), (10, (-25, -5)), (14, (0, 0))])
    d.lids = d.lids
    if len(d.lids) > 1:
        C.key_idx(d.lids[0], "rotation_euler", 0, [(1, R(-45))] + [(f, R(-45) if f % 4 else R(10)) for f in range(16, n, 2)])
        C.key_idx(d.lids[1], "rotation_euler", 0, [(1, R(-45))])
        d.lids = []
    mouth_open(d, [(1, (1.6, 0.45)), (10, (1.6, 0.45)), (14, (0.6, 0.9))])
    d.sweat(2, seed=8)
    jitter_head(d, 14, n, amp=2)
    hw = head_world(d)
    cam((hw.x + 0.1, hw.y - 3.3, hw.z - 0.1), (hw.x + 0.15, hw.y, hw.z - 0.3), 40,
        [(1, (hw.x + 0.1, hw.y - 3.3, hw.z - 0.1)), (n, (hw.x + 0.1, hw.y - 2.8, hw.z - 0.1))])


def f11_opakommt(n):
    """Hero shot: Opa Heinz rolls down the walkway in slow motion, honks, raises the Allen key – it glints."""
    E.showroom()
    S.area_light((-9, 2.0, 2.5), (0, -1, 1.8), 900, (1.0, 0.85, 0.6), 4)   # backlight
    o = opa((-6.0, 0.0, 0.0), rot_z=R(70))
    f_op = word_f("narrator", 24.185)
    f_la = word_f("narrator", 24.913)
    f_mi = word_f("narrator", 25.744)
    f_in = word_f("narrator", 26.13)
    walk(o, [(1, (-6.0, 0.0, 0)), (n, (-3.4, -0.7, 0))], bob=0.03, step=14)
    honk(o, f_op + 3, 1)
    o.arm(1, [(f_op, (R(-50), 0, 0)), (f_op + 3, (R(-44), 0, R(5))), (f_op + 9, (R(-50), 0, 0))])
    o.arm(0, [(f_mi - 6, (R(-50), 0, 0)), (f_mi + 2, (R(-170), 0, R(-5)))])
    hp = hand_world(o, 0, f_mi + 2)
    key = E.hexkey(tuple(hp + Vector((0.0, -0.05, 0.12))), s=1.3)
    key.rotation_euler[1] = R(180)
    attach(key, o.arms[0], f_mi + 2)
    C.keys(key, "scale", [(1, (0, 0, 0)), (f_mi - 3, (0, 0, 0)), (f_mi, (1, 1, 1))])
    star = C.sphere(tuple(hp + Vector((0.15, -0.1, 0.75))), 0.12, (1, 1, 1), C.emit("glint", (1.0, 0.95, 0.8), 40),
                    name="glint")
    attach(star, o.arms[0], f_mi + 2)
    C.keys(star, "scale", [(1, (0, 0, 0)), (f_in + 2, (0, 0, 0)), (f_in + 5, (1.6, 0.25, 1.6)), (f_in + 7, (0.3, 1.8, 0.3)),
                           (f_in + 10, (0, 0, 0))])
    o.look([(1, (-15, 0))])
    o.lids_to([(1, 0.45)])
    o.lids = []
    for br in o.brows:
        C.key_idx(br, "location", 2, [(1, br.location[2] - 0.05)])
    # du in the far background still vibrating
    d = du((3.0, 3.0, 0.0), rot_z=R(-40))
    wired(d)
    shake_body(d, 1, n, amp=4, period=2)
    # low hero camera
    cam((-1.2, -3.4, 0.7), (-5.0, 0.0, 2.0), 28, [(1, (-1.2, -3.6, 0.7)), (n, (-1.4, -3.3, 0.75))])
    tgt_moves([(1, (-5.6, 0.0, 2.1)), (n, (-3.6, -0.6, 2.2))])


def f12_hypnose(n):
    """'Guck mal hier, Junge. Hin und her.' – the Allen key swings, du's eyes follow, the lids drop."""
    E.showroom()
    d = du((0.0, 0.9, -0.3), seated=True)
    E.sofa((0.0, 1.35, -0.05), (0.45, 0.55, 0.7))
    o = opa((1.5, -0.5, 0.0), rot_z=R(-130), rollator=False)
    speak(o, "O2")
    o.arm(1, [(1, (R(-50), 0, 0)), (8, (R(-150), 0, R(-15)))])
    hp = hand_world(o, 1, 8)
    dh = head_world(d)
    top = dh + Vector((0.12, -1.0, 0.3))         # pendulum pivot in front of du's face, a bit to Opa's side
    piv = C.empty(tuple(top), "swing")
    smat = C.clay("string2", (0.95, 0.95, 0.95), bump=0)
    C.capsule(tuple(top), tuple(top + Vector((0, 0, -0.28))), 0.009, smat, piv)
    key = E.hexkey(tuple(top + Vector((-0.06, 0, -0.28))), s=0.85)
    C._parent_keep(key, piv)
    C.capsule(tuple(hp), tuple(top), 0.009, smat)   # string from Opa's hand to the pivot
    C.keys(piv, "scale", [(1, (0, 0, 0)), (7, (0, 0, 0)), (9, (1, 1, 1))])
    axis = Vector((0.0, 1.0))                      # swing left/right on screen
    f_hin = word_f("opa", 6.176)
    per = 16
    sw = []
    for i, f in enumerate(range(10, n + 1, per // 2)):
        amp = R(32)
        sgn = 1 if i % 2 else -1
        piv.rotation_mode = 'AXIS_ANGLE'
        piv.rotation_axis_angle = (sgn * amp, axis.x, axis.y, 0.0)
        piv.keyframe_insert("rotation_axis_angle", frame=f)
        sw.append((f, sgn))
    # du's eyes follow the key, lids sink, head nods off at the end
    d.look([(1, (0, 0))] + [(f + 2, (26 * s - 12, -10)) for f, s in sw])
    d.lids_to([(1, 0.0), (f_hin, 0.25), (int(n * 0.75), 0.7), (n - 14, 0.92), (n - 10, 1.0)])
    d.lids = []
    d.pupil_size([(1, 2.2), (f_hin, 1.6), (n - 11, 1.0), (n - 10, 0.0)])
    mouth_open(d, [(1, (1.6, 0.45)), (f_hin, (1.0, 0.8)), (n - 12, (1.0, 0.8)), (n - 6, (1.1, 1.5))])
    jitter_head(d, 1, f_hin, amp=3)
    C.key_idx(d.head, "rotation_euler", 0, [(f_hin + 1, 0), (n - 12, R(4)), (n - 4, R(22))])
    C.key_idx(d.head, "rotation_euler", 1, [(n - 12, 0), (n - 4, R(-10))])
    o.look([(1, (10, 5))])
    o.lids_to([(1, 0.5)])
    o.lids = []
    hw = head_world(d)
    cam((-0.9, -3.3, 2.05), (0.35, 0.15, 1.75), 34, [(1, (-0.9, -3.4, 2.05)), (n, (-0.6, -2.7, 2.0))])
    tgt_moves([(1, (0.4, 0.1, 1.75)), (n, (hw.x + 0.15, hw.y - 0.3, hw.z - 0.2))])


def f13_schlaf(n):
    """du sleeps 14 hours in the showroom bed (Z's, light cycles); Björn hands Opa the shelf for free."""
    h = E.showroom()
    grp, duvet = h["bed"]
    d = du((0.0, 2.55, 1.0))
    d.root.rotation_euler[0] = R(-90)
    sleep_eyes(d, 1)
    mouth_open(d, [(f, (1.1, 1.4 if (f // 24) % 2 else 0.8)) for f in range(1, n + 1, 12)])
    duvet.scale = (1.15, 0.85, 5.0)
    duvet.location = (0.0, -0.95, 1.05)
    zees(d, 4, n - 10, every=16)
    f_opa = word_f("narrator", 30.199)
    f_um = word_f("narrator", 31.272)
    # Opa + Björn in front of the bed: Björn hands over the shelf box, Opa tips his cap
    o = opa((6.5, 1.0, 0.0), rot_z=R(-60))
    b = bjoern((5.2, 1.5, 0.0), rot_z=R(60))
    walk(o, [(1, (6.5, 1.0, 0)), (f_opa - 14, (6.5, 1.0, 0)), (f_opa - 2, (3.0, 1.0, 0))], bob=0.04)
    walk(b, [(1, (5.2, 1.5, 0)), (f_opa - 14, (5.2, 1.5, 0)), (f_opa - 4, (1.7, 1.5, 0))], bob=0.06)
    b.arm(0, [(1, (R(-20), 0, 0)), (f_opa - 6, (R(-20), 0, 0)), (f_opa, (R(-80), 0, R(10)))])
    b.arm(1, [(1, (R(-20), 0, 0)), (f_opa - 6, (R(-20), 0, 0)), (f_opa, (R(-80), 0, R(-10)))])
    b.lids_to([(1, 0.55)])
    b.lids = []
    mouth_open(b, [(1, (0.9, 0.5))])
    for br in b.brows:
        C.key_idx(br, "rotation_euler", 1, [(1, 0)])
    fp = E.flatpack((0, 0, 0), (0.9, 0.2, 0.45), name="freebox")
    fb = C.bpy.data.objects["freebox"]
    C.keys(fb, "location", [(1, (2.2, 1.2, 0.95)), (f_opa, (2.2, 1.2, 0.95)), (f_um, (3.0, 0.35, 0.75))])
    C.keys(fb, "rotation_euler", [(1, (0, 0, R(-15)))])
    C.keys(fb, "scale", [(1, (0, 0, 0)), (f_opa - 8, (0, 0, 0)), (f_opa - 6, (1, 1, 1))])
    C.key_idx(o.head, "rotation_euler", 0, [(f_um, 0), (f_um + 4, R(12)), (f_um + 10, 0)])
    wink(o, f_um + 2)
    # 14 hours: room light dims and rises again (time lapse)
    for ob in C.bpy.data.objects:
        if ob.type == 'LIGHT' and ob.data.type == 'POINT':
            e0 = ob.data.energy
            ob.data.energy = e0
            ob.data.keyframe_insert("energy", frame=1)
            for f in range(6, f_opa - 6, 12):
                ob.data.energy = e0 * (0.15 if (f // 12) % 2 else 1.0)
                ob.data.keyframe_insert("energy", frame=f)
            ob.data.energy = e0
            ob.data.keyframe_insert("energy", frame=f_opa - 6)
    cam((0.6, -3.2, 3.3), (0.0, 3.6, 1.2), 30, [(1, (0.4, -2.6, 3.4)), (f_opa - 10, (0.6, -3.0, 3.2)),
                                                (f_opa, (1.9, -3.6, 2.8)), (n, (2.0, -3.8, 2.7))])
    tgt_moves([(1, (0.0, 3.9, 1.0)), (f_opa - 10, (0.0, 3.6, 1.1)), (f_opa, (2.2, 1.6, 1.6)), (n, (2.3, 1.5, 1.7))])


def f14_regelt(n):
    """Back at the car: Opa with the free shelf on the rollator, du asleep on the box. Wink, thumbs up, honk."""
    E.parking_lot()
    S.car2((3.4, -1.2, 0), (0.85, 0.75, 0.55), rot_z=0, sign=False, name="opacar", plate="HZ-OH 87")
    o = opa((1.3, -4.0, 0.0), rot_z=R(-10))
    speak(o, "O3")
    E.flatpack((0, 0, 0), (0.85, 0.2, 0.4), name="freebox2")
    fb = C.bpy.data.objects["freebox2"]
    fb.parent = o.rol
    fb.location = (0, -0.12, 0.66)
    f_r = word_f("opa", 10.925)
    wink(o, f_r + 2, hold=10)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_r - 2, (R(-50), 0, 0)), (f_r + 4, (R(-150), 0, R(30))), (n, (R(-150), 0, R(30)))])
    honk(o, f_r + 18, 2)
    o.arm(1, [(f_r + 14, (R(-50), 0, 0)), (f_r + 18, (R(-44), 0, R(4))), (f_r + 28, (R(-50), 0, 0))])
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (f_r, 0), (f_r + 6, R(-8))])
    mouth_open(o, [(f_r + 12, (1, 1)), (f_r + 16, (1.4, 1.0))])
    # du asleep, leaning on the car, Z's
    d = du((-0.6, -2.4, 0.0), rot_z=R(25))
    sleep_eyes(d, 1)
    C.key_idx(d.head, "rotation_euler", 1, [(1, R(18))])
    C.key_idx(d.body, "rotation_euler", 1, [(1, R(8))])
    zees(d, 6, n, every=18)
    hw = head_world(o)
    cam((hw.x - 0.4, hw.y - 4.2, hw.z - 0.1), (hw.x - 0.6, hw.y, hw.z - 0.35), 34,
        [(1, (hw.x - 0.4, hw.y - 4.2, hw.z - 0.1)), (n, (hw.x - 0.35, hw.y - 3.7, hw.z - 0.1))])


# ------------------------------------------------------------ main ---
def setup_gpu():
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
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == backend]
        if not gpus:
            continue
        for d in prefs.devices:
            d.use = d.type == backend
        sc.cycles.device = "GPU"
        print(f"[gpu] Cycles on {backend}: " + ", ".join(d.name for d in gpus), flush=True)
        return backend
    sc.cycles.device = "CPU"
    return "CPU"


def setup_render():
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
    plain_lids()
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
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
