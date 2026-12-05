"""EP03 'Wenn du auf Lachgas bist und Familienfeier hast' – shot builder (Blender, clay look, 24 fps).

Usage: python shots_ep03.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Same cast/look as EP01/EP02 + Oma, Tante Gisela, Onkel Jürgen.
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
import sets_ep03 as E  # noqa: E402
import timeline_ep03 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep03-familienfeier", "audio")
SEGS, _ = T.layout()
RANGES = {r["shot"]: r for r in T.shot_ranges()[0]}
SHOT = None
SY = E.SEAT_Y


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


def oma(loc=(0, 0, 0), **k):
    k.setdefault("lids", 0.3)
    return Char("oma", loc, skin=(0.9, 0.68, 0.56), top=(0.92, 0.55, 0.68), pants=(0.35, 0.3, 0.4),
                shoes=(0.3, 0.2, 0.2), hair='bun', hair_col=(0.95, 0.95, 0.93), glasses=True, pupils=0.08,
                iris=(0.35, 0.55, 0.4), outfit='cardigan', seed=7, **k)


def gisela(loc=(0, 0, 0), **k):
    k.setdefault("lids", 0.35)
    c = Char("gisela", loc, skin=(0.93, 0.74, 0.62), top=(0.62, 0.12, 0.32), pants=(0.25, 0.22, 0.3),
             shoes=(0.2, 0.1, 0.12), hair='curly', hair_col=(0.68, 0.55, 0.85), pupils=0.075,
             iris=(0.45, 0.35, 0.2), outfit='cardigan', seed=11, **k)
    pearls(c)
    return c


def juergen(loc=(0, 0, 0), **k):
    k.setdefault("lids", 0.3)
    return Char("juergen", loc, skin=(0.92, 0.6, 0.5), top=(0.62, 0.76, 0.92), pants=(0.3, 0.3, 0.35),
                shoes=(0.2, 0.15, 0.1), hair='old', hair_col=(0.5, 0.4, 0.3), mustache=(0.45, 0.33, 0.22),
                tie=True, belly=1.25, pupils=0.085, seed=13, stubble=True, **k)


def pearls(c):
    m = C.clay("pearl", (0.97, 0.95, 0.9), gloss=True)
    for i in range(16):
        a = R(-170) + i / 15 * R(160)
        C.sphere((math.cos(a) * 0.33, -0.36 + math.sin(a) * 0.12 + 0.12, c.bz + 1.0 - 0.08 * math.sin(-a)),
                 0.045, (1, 1, 1), m, c.body, seg=12, name="pearl")


def family(seated=True, skip=()):
    """The family at the Kaffeetafel. Returns dict name -> Char."""
    out = {}
    ctor = dict(juergen=juergen, gisela=gisela, oma=oma, du=du)
    for nm, x in E.SEATS.items():
        if nm in skip:
            continue
        out[nm] = ctor[nm]((x, SY, 0.02), seated=seated)
    return out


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


def tgt_moves(pairs):
    C.keys(C.bpy.data.objects["cam_target"], "location", pairs)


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


def turn_heads(chars, f, yaws, settle=5):
    """Every Char in chars turns its head (z) to yaw (deg) at frame f; eyes follow."""
    for c, yaw in zip(chars, yaws):
        C.key_idx(c.head, "rotation_euler", 2, [(1, 0), (max(1, f), 0), (f + settle, R(yaw))])
        c.look([(1, (0, 0)), (max(1, f), (0, 0)), (f + settle - 2, (-yaw * 0.6, 0))])


def stare_at_du(fam, f=1, keep=()):
    """Family members turn to du (du sits at screen right, +x)."""
    yaws = dict(juergen=24, gisela=28, oma=38)
    cs = [fam[k] for k in yaws if k in fam and k not in keep]
    turn_heads(cs, f, [yaws[c.name] for c in cs])


def shake_body(c, f0, f1, amp=4.0, period=3, axis=1):
    sgn = 1
    for f in range(f0, f1 + 1, max(1, period // 2) or 1):
        c.body.rotation_euler[axis] = sgn * R(amp)
        c.body.keyframe_insert("rotation_euler", index=axis, frame=f)
        sgn = -sgn
    c.body.rotation_euler[axis] = 0
    c.body.keyframe_insert("rotation_euler", index=axis, frame=f1 + 2)


def mouth_open(c, pairs):
    for f, (w, h) in pairs:
        c.mouth.scale = (w, 1, h)
        c.mouth.keyframe_insert("scale", frame=f)


def laugh_mouth(c, f0, f1, period=4):
    """Ha-ha-ha: big open mouth pumping."""
    f, o = f0, True
    while f <= f1:
        c.mouth.scale = (1.35, 1, 2.1 if o else 1.4)
        c.mouth.keyframe_insert("scale", frame=f)
        o = not o
        f += period // 2


def tears(c, f0, f1, n=6, seed=3, col=(0.45, 0.75, 1.0)):
    """Drops roll out of both eyes and fall."""
    rnd = random.Random(seed)
    m = C.clay("tear", col, gloss=True)
    C.bpy.context.scene.frame_set(1)
    C.bpy.context.view_layer.update()
    M = c.head.matrix_world
    for i in range(n):
        sx = -0.3 if i % 2 else 0.3
        st = f0 + int(i * (f1 - f0) / max(1, n))
        p0 = M @ Vector((sx, -0.5, 0.57 + 0.02))
        o = C.sphere(tuple(p0), 0.05, (0.8, 0.7, 1.2), m, name="tear")
        C._parent_keep(o, c.head)
        loc0 = o.location.copy()
        C.keys(o, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 2, (1, 1, 1)), (st + 14, (1, 1, 1.4))])
        C.keys(o, "location", [(st, loc0), (st + 4, loc0 + Vector((sx * 0.1, -0.03, -0.12))),
                               (st + 14, loc0 + Vector((sx * 0.3, -0.25, -1.3 - rnd.uniform(0, 0.3))))])


# ------------------------------------------------------------ props ---
def glass_fork(parent, loc):
    """Sparkling-wine glass + fork held in one hand (parented to the arm pivot)."""
    x, y, z = loc
    g = C.empty(loc, "glass", parent)
    gm = C.glass("wineglass", (0.85, 0.92, 1.0), 0.3)
    C.cyl((x, y, z - 0.2), 0.08, 0.015, gm, g, verts=24)
    C.cyl((x, y, z - 0.1), 0.012, 0.2, gm, g, verts=12)
    C.cyl((x, y, z + 0.07), 0.07, 0.18, gm, g, verts=24)
    C.cyl((x, y, z + 0.05), 0.06, 0.12, C.clay("sekt", (0.98, 0.85, 0.4), gloss=True), g, verts=24)
    return g


# ------------------------------------------------------------ shots ---
def f01_kaffeetisch(n):
    h = E.dining_room()
    fam = family()
    o, g, j, d = fam["oma"], fam["gisela"], fam["juergen"], fam["du"]
    o.mouth.scale = (1.25, 1, 1.3)
    o.mouth.keyframe_insert("scale", frame=1)
    o.lids_to([(1, 0.35)])
    o.lids = []
    g.arm(1, [(1, (R(-60), 0, R(-10)))])   # holds her cup
    j.arm(0, [(1, (R(-55), 0, R(15)))])
    d.look([(1, (-20, -5)), (40, (-20, -5)), (48, (0, 5))])
    d.pupil_size([(1, 1.15)])
    for fl in h["flames"]:
        C.keys(fl, "scale", [(f, (1, 1, 1.6 + 0.4 * math.sin(f))) for f in range(1, n + 1, 3)])
    # slow push in on the table from wide
    cam((0.4, -7.0, 2.7), (-0.2, 0.8, 1.85), 30, [(1, (0.5, -7.4, 2.8)), (n, (0.3, -6.2, 2.5))])


def f02_ballon(n):
    """Du (standing in the hallway corner) empties a balloon – clearly visible – then the reveal: lots of them."""
    E.dining_room()
    fam = family(skip=("du",))
    for c in fam.values():
        c.look([(1, (0, 0))])
    x, y = 2.6, -2.2
    d = du((x, y, 0.0), rot_z=R(-58))  # three-quarter profile: the balloon sits to the left of the face
    hw = head_world(d)
    # arms up to the mouth holding the balloon neck
    d.arm(0, [(1, (R(-128), 0, R(38)))])
    d.arm(1, [(1, (R(-128), 0, R(-38)))])
    f_end = word_f("narrator", 4.42) + 6     # 'geleert.' – balloon is empty
    f_nur = word_f("narrator", 5.12)
    f_gl = word_f("narrator", 6.46)          # 'Glaubst du.' – reveal
    # balloon: knot at the mouth, body in front of the face (towards the camera), shrinks onto the mouth
    C.bpy.context.view_layer.update()
    M = d.head.matrix_world
    mouth = M @ Vector((0, -0.66, 0.57 - 0.3))
    bal_piv = C.empty(tuple(mouth), "bal_piv")
    bm = C.clay("bal_inh", (0.15, 0.45, 0.95), gloss=True)
    fwd = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
    body_c = mouth + fwd * 0.52 + Vector((0, 0, -0.04))
    C.sphere(tuple(body_c), 0.42, (1, 1, 1), bm, bal_piv, name="bal_inh_body")
    C.capsule(tuple(mouth), tuple(mouth + fwd * 0.14), 0.05, bm, bal_piv, "bal_neck")
    C.bpy.context.view_layer.update()
    # deflate in breaths (3 big pulls) with a wobble each time
    sc = [(1, 1.0), (6, 1.0)]
    pulls = [(6, 0.78), (16, 0.82), (20, 0.55), (28, 0.6), (31, 0.3), (f_end, 0.09)]
    sc += pulls + [(f_end + 3, 0.0)]
    for f, s in sc:
        bal_piv.scale = (s, s * (1.05 if s > 0.2 else 1), s)
        bal_piv.keyframe_insert("scale", frame=f)
    # du: chest and cheeks inflate with each pull, eyes go glassy, pupils blow up
    for f, s in [(1, 1.0), (6, 1.0), (16, 1.06), (20, 1.06), (28, 1.12), (31, 1.12), (f_end, 1.18), (f_end + 10, 1.0)]:
        d.torso.scale = (1.0 + (s - 1) * 0.5, 1.0 + (s - 1) * 1.2, 1.0 + (s - 1) * 0.4)
        d.torso.keyframe_insert("scale", frame=f)
    C.keys(d.head, "scale", [(1, (1, 1, 1)), (6, (1, 1, 1)), (f_end, (1.1, 1.06, 1.0)), (f_end + 4, (1.12, 1.08, 0.98)),
                            (f_end + 12, (1, 1, 1))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, R(-4)), (f_end, R(-12)), (f_end + 12, R(4))])
    d.pupil_size([(1, 1.0), (10, 1.15), (f_end, 1.75), (n, 1.8)])
    d.lids_to([(1, 0.1), (f_end - 4, 0.15), (f_end + 6, 0.55), (n, 0.5)])
    d.lids = []
    d.look([(1, (0, 0)), (f_end + 4, (12, 14)), (f_end + 14, (-10, 6)), (f_gl, (0, 0))])
    for b in d.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_end, b.location[2] + 0.07)])
    mouth_open(d, [(1, (0.7, 0.6)), (f_end, (0.7, 0.6)), (f_end + 3, (1.3, 1.6)), (f_end + 8, (1.25, 1.2))])
    # 'Nur einen.' – right arm shows ONE finger... (mitten: holds up the limp balloon), left arm drops
    d.arm(0, [(f_end, (R(-128), 0, R(38))), (f_end + 6, (R(-10), 0, R(5)))])
    d.arm(1, [(f_end, (R(-128), 0, R(-38))), (f_nur - 2, (R(-165), 0, R(-35))), (f_gl + 4, (R(-165), 0, R(-35)))])
    # the emptied skin dangles from the raised hand (appears when the balloon is gone)
    sc_ = C.bpy.context.scene
    sc_.frame_set(f_nur)
    C.bpy.context.view_layer.update()
    hand = [ch for ch in d.arms[1].children_recursive if ch.name.startswith("hand")][0]
    hp = hand.matrix_world.translation.copy()
    sc_.frame_set(1)
    limp = C.empty(tuple(hp), "limp")
    lm = C.clay("bal_limp", (0.15, 0.45, 0.95), rough=0.3, bump=0.3)
    C.capsule(tuple(hp + Vector((0, 0, 0.05))), tuple(hp + Vector((0, 0, -0.12))), 0.035, lm, limp, "limpneck")
    C.sphere(tuple(hp + Vector((0, 0, -0.3))), 0.15, (0.75, 0.35, 1.35), lm, limp, name="limpbody")
    sc_.frame_set(f_nur)
    C._parent_keep(limp, d.arms[1])
    sc_.frame_set(1)
    C.keys(limp, "scale", [(1, (0, 0, 0)), (f_end + 1, (0, 0, 0)), (f_end + 4, (1, 1, 1))])
    shake_body(d, f_end + 8, n, amp=1.5, period=6, axis=1)  # tipsy sway
    # the reveal: a carpet of emptied balloons around du
    rnd = random.Random(4)
    piles = []
    for i in range(22):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.55, 1.9)
        fb = E.flat_balloon((x + math.cos(a) * r, y + math.sin(a) * r * 0.8, 0.0), E.BALLOON_COLS[i % 6],
                            rnd.uniform(0, 6.3), rnd.uniform(0.8, 1.2))
        piles.append(fb)
    # camera: close on the face (balloon clearly in frame) -> pull back + tilt down for the reveal
    hw = head_world(d)
    mid = (hw + mouth + fwd * 0.45) / 2 + Vector((0.12, 0, 0))  # between the eyes and the balloon
    c, tgt = cam((mid.x + 0.9, mid.y - 4.6, hw.z + 0.1), tuple(mid), 40,
                 [(1, (mid.x + 0.9, mid.y - 4.8, hw.z + 0.15)), (f_end, (mid.x + 0.8, mid.y - 4.1, hw.z + 0.05)),
                  (f_gl - 4, (mid.x + 0.8, mid.y - 4.3, hw.z + 0.1)), (f_gl + 10, (x + 0.8, y - 6.2, hw.z + 1.6)),
                  (n, (x + 0.8, y - 6.6, hw.z + 1.8))])
    tgt_moves([(1, tuple(mid)), (f_end, tuple(mid)), (f_end + 8, (hw.x, hw.y, hw.z - 0.2)),
               (f_gl - 4, (hw.x, hw.y, hw.z - 0.15)), (f_gl + 10, (x, y, 0.9)), (n, (x, y, 0.85))])
    c.data.dof.aperture_fstop = 4.0


def gisela_close(n, seg, mood="curious"):
    E.dining_room()
    fam = family()
    g = fam["gisela"]
    speak(g, seg, amp=1.1)
    gw = head_world(g)
    if mood == "curious":   # leans in, cup in hand, eyebrows up
        g.arm(1, [(1, (R(-62), 0, R(-15)))])
        C.key_idx(g.body, "rotation_euler", 0, [(1, 0), (10, R(-6))])
        C.key_idx(g.head, "rotation_euler", 2, [(1, R(20))])
        g.look([(1, (-25, 0))])
        for b in g.brows:
            C.key_idx(b, "location", 2, [(1, b.location[2] + 0.05)])
    elif mood == "suspicious":  # squints at du
        g.lids_to([(1, 0.35), (8, 0.6)])
        g.lids = []
        C.key_idx(g.head, "rotation_euler", 2, [(1, R(10)), (10, R(28))])
        C.key_idx(g.head, "rotation_euler", 0, [(1, 0), (10, R(8))])
        g.look([(1, (-25, -5))])
        for i, b in enumerate(g.brows):
            C.key_idx(b, "location", 2, [(1, b.location[2]), (8, b.location[2] - 0.06)])
            C.key_idx(b, "rotation_euler", 1, [(8, R(-15) if i == 0 else R(15))])
    elif mood == "angry":   # jumps up, arms in the air
        C.key_idx(g.root, "location", 2, [(1, 0.02), (6, 0.45), (n, 0.45)])
        g.arm(0, [(1, (0, 0, 0)), (6, (R(-150), 0, R(-25)))])
        g.arm(1, [(1, (0, 0, 0)), (6, (R(-150), 0, R(25)))])
        g.wobble(6, n, amp=0.08, period=6, axis=1)
        g.lids_to([(1, 0.1)])
        g.lids = []
        g.pupil_size([(1, 0.8)])
        g.look([(1, (0, -10))])
        for i, b in enumerate(g.brows):
            C.key_idx(b, "location", 2, [(1, b.location[2] - 0.07)])
            C.key_idx(b, "rotation_euler", 1, [(1, R(-20) if i == 0 else R(20))])
    elif mood == "helium":  # holds a balloon, eyes huge – her own voice is squeaky now
        bal = E.balloon((gw.x + 0.55, gw.y - 0.3, gw.z - 0.15), E.BALLOON_COLS[4], 0.9, string=0.9)
        C.keys(bal, "location", [(f, (gw.x + 0.55, gw.y - 0.3, gw.z - 0.15 + 0.04 * math.sin(f / 5))) for f in range(1, n + 1, 4)])
        g.arm(1, [(1, (R(-120), 0, R(-20)))])
        g.pupil_size([(1, 0.7), (6, 1.5)])
        g.lids_to([(1, 0.0)])
        g.lids = []
        C.key_idx(g.head, "rotation_euler", 1, [(1, 0), (8, R(-10)), (20, R(8)), (34, R(-6))])
        for b in g.brows:
            C.key_idx(b, "location", 2, [(1, b.location[2] + 0.09)])
        o = fam["oma"]
        C.key_idx(o.head, "rotation_euler", 2, [(1, R(-30))])
        o.look([(1, (20, 0))])
    hw = head_world(g)
    dz = 0.45 if mood == "angry" else 0.0
    cam((hw.x + 0.5, hw.y - 3.4, hw.z - 0.05 + dz * 0.6), (hw.x + 0.1, hw.y, hw.z - 0.3), 36,
        [(1, (hw.x + 0.5, hw.y - 3.4, hw.z - 0.05 + dz * 0.6)), (n, (hw.x + 0.35, hw.y - 3.0, hw.z - 0.05 + dz * 0.6))])
    if mood == "angry":
        tgt_moves([(1, (hw.x + 0.1, hw.y, hw.z - 0.3)), (6, (hw.x + 0.1, hw.y, hw.z + 0.1))])
    return g, fam


def f03_beruflich(n):
    gisela_close(n, "G1", "curious")


def f04_lachen(n):
    """Du laughs, head back, shaking – the family stares (nobody laughs along)."""
    E.dining_room()
    fam = family()
    d = fam["du"]
    f_ni = word_f("narrator", 9.4)  # 'Niemand lacht mit.'
    laugh_mouth(d, 1, n, period=4)
    C.key_idx(d.head, "rotation_euler", 0, [(1, R(-8)), (6, R(-22)), (n, R(-18))])
    d.wobble(1, n, amp=0.06, period=4, axis=1)
    shake_body(d, 1, n, amp=5, period=4, axis=0)
    d.lids_to([(1, 0.85)])
    d.lids = []
    d.arm(0, [(1, (R(-40), 0, R(35)))])
    d.arm(1, [(1, (R(-40), 0, R(-35)))])
    tears(d, 10, n, n=6, col=(0.55, 0.8, 1.0))
    stare_at_du(fam, 2)
    for k in ("oma", "gisela", "juergen"):
        c = fam[k]
        c.lids_to([(1, 0.3), (f_ni - 2, 0.3), (f_ni + 2, 0.55)])
        c.lids = []
        mouth_open(c, [(1, (0.8, 0.5))])
    # wide over the table, then push into du
    cam((0.6, -5.6, 2.4), (0.6, 0.9, 2.0), 32, [(1, (0.6, -5.6, 2.4)), (f_ni - 6, (1.2, -4.4, 2.35)), (n, (0.4, -5.0, 2.4))])
    tgt_moves([(1, (0.7, 0.9, 2.0)), (f_ni - 6, (1.4, 0.9, 2.15)), (f_ni + 6, (-0.2, 0.9, 2.05)), (n, (-0.4, 0.9, 2.05))])


def f05_ventilator(n):
    """Everyone's head chops and stretches like seen through a spinning fan."""
    E.dining_room()
    fam = family()
    for nm, c in fam.items():
        ph = hash(nm) % 3
        C.key_idx(c.head, "rotation_euler", 2, [(f, R(9) if (f + ph) % 2 else R(-9)) for f in range(1, n + 1)])
        C.keys(c.head, "scale", [(f, (1.12, 1, 0.92) if (f + ph) % 4 < 2 else (0.92, 1, 1.1)) for f in range(1, n + 1, 2)])
        if nm != "du":
            c.talk(1, n, period=2)
    d = fam["du"]
    d.pupil_size([(1, 1.8)])
    d.lids_to([(1, 0.5)])
    d.lids = []
    mouth_open(d, [(1, (1.3, 1.5))])
    cam((-0.8, -5.2, 2.3), (-0.75, 0.9, 2.05), 30, [(1, (-0.4, -5.4, 2.35)), (n, (-1.1, -4.8, 2.25))])


def f06_krank(n):
    gisela_close(n, "G2", "suspicious")


def f07_rede(n):
    """Du climbs onto the chair and taps the glass – the family looks up."""
    E.dining_room()
    fam = family(skip=("du",))
    x = E.SEATS["du"]
    d = du((x, SY - 0.2, 0.0), rot_z=0.0)
    f_un = word_f("narrator", 14.52)  # 'Ungefragt.'
    # climb: up onto the seat (z 0.44) in the first frames
    C.keys(d.root, "location", [(1, (x, SY - 0.6, 0.0)), (8, (x, SY - 0.3, 0.6)), (12, (x, SY - 0.22, 0.44))])
    glass_fork(d.arms[1], (x + 0.68, SY - 0.48, 1.35))
    d.arm(1, [(1, (R(-20), 0, R(-10))), (12, (R(-95), 0, R(-15)))])
    d.arm(0, [(f, (R(-85), 0, R(20) if (f // 3) % 2 else R(28))) for f in range(12, n + 1, 3)])  # taps the glass
    d.arm(0, [(1, (R(-20), 0, R(10))), (11, (R(-85), 0, R(20)))])
    d.pupil_size([(1, 1.6)])
    d.lids_to([(1, 0.35)])
    d.lids = []
    mouth_open(d, [(1, (1.2, 1.3)), (f_un, (1.2, 1.3)), (f_un + 3, (1.4, 0.7))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, 0), (f_un, R(-10))])
    for nm, c in fam.items():
        C.key_idx(c.head, "rotation_euler", 0, [(1, 0), (10, 0), (16, R(-14))])
    stare_at_du(fam, 8)
    hw = head_world(d)
    cam((0.7, -4.8, 1.6), (1.2, 0.8, 2.4), 30, [(1, (0.7, -4.8, 1.6)), (n, (0.9, -4.2, 1.5))])
    tgt_moves([(1, (1.2, 0.8, 2.0)), (12, (1.3, 0.8, 2.75))])


def f08_juergen(n):
    """'Ich liebe euch alle. Sogar Onkel Jürgen.' – then the camera swings to Jürgen, who bursts into tears."""
    E.dining_room()
    fam = family(skip=("du",))
    j = fam["juergen"]
    x = E.SEATS["du"]
    d = du((x, SY - 0.22, 0.44))
    d.arm(0, [(1, (R(-120), 0, R(-50)))])
    d.arm(1, [(1, (R(-120), 0, R(50)))])
    glass_fork(d.arms[1], (x + 0.68, SY - 0.48, 1.35))
    d.pupil_size([(1, 1.6)])
    d.lids_to([(1, 0.45)])
    d.lids = []
    mouth_open(d, [(1, (1.3, 1.5))])
    d.wobble(1, n, amp=0.05, period=10, axis=1)
    f_so = word_f("narrator", 16.84)   # 'Sogar Onkel Jürgen'
    f_we = word_f("narrator", 18.46)   # 'Onkel Jürgen weint.'
    stare_at_du(fam, 1)
    # Jürgen: frozen, then the chin trembles and he cries into his napkin
    C.key_idx(j.head, "rotation_euler", 2, [(f_so, R(24)), (f_we - 6, R(10)), (f_we, R(0))])
    j.look([(f_so, (-14, 0)), (f_we - 4, (0, -8))])
    j.lids_to([(1, 0.3), (f_we - 6, 0.3), (f_we, 0.7)])
    j.lids = []
    for i, b in enumerate(j.brows):
        C.key_idx(b, "rotation_euler", 1, [(f_we - 4, 0), (f_we, R(18) if i == 0 else R(-18))])
    mouth_open(j, [(1, (1, 1)), (f_we - 4, (1, 1)), (f_we, (1.3, 0.5)), (f_we + 4, (1.2, 0.8))])
    j.wobble(f_we, n, amp=0.05, period=4, axis=0)
    shake_body(j, f_we, n, amp=2.5, period=4, axis=0)
    tears(j, f_we + 1, n, n=10, seed=9)
    nap = C.box((-3.0 + 0.0, SY - 0.75, 1.75), (0.45, 0.04, 0.45), C.clay("napkin", (0.97, 0.97, 0.97), bump=0.2), bevel=0.03)
    C._parent_keep(nap, j.arms[1])
    j.arm(1, [(1, (0, 0, 0)), (f_we, (0, 0, 0)), (f_we + 6, (R(-125), 0, R(-38)))])
    j.arm(0, [(1, (0, 0, 0)), (f_we, (0, 0, 0)), (f_we + 6, (R(-80), 0, R(20)))])
    # camera: on du, whip-pan to Jürgen at 'weint'
    cam((1.0, -5.0, 2.2), (1.5, 0.8, 2.6), 34, [(1, (1.4, -5.2, 2.0)), (f_so, (1.0, -5.0, 2.2)),
                                               (f_we - 8, (0.6, -5.0, 2.2)), (f_we - 2, (-2.4, -4.0, 2.2)),
                                               (n, (-2.6, -3.6, 2.2))])
    jw = head_world(j)
    tgt_moves([(1, (1.5, 0.8, 2.7)), (f_so, (1.2, 0.8, 2.6)), (f_we - 8, (0.6, 0.8, 2.5)),
               (f_we - 2, (jw.x, jw.y, jw.z - 0.3)), (n, (jw.x, jw.y, jw.z - 0.3))])


def f09_torte(n):
    """The cake slides off the table in slow motion and splats on the rug."""
    h = E.dining_room()
    fam = family()
    ck = h["cake"]
    ty = h["table_y"]
    z0 = ck.location.copy()
    fs = 4
    f_edge = int(n * 0.45)
    f_hit = int(n * 0.8)
    edge_y = ty - 0.55 - ck.location[1] + 0.0
    C.keys(ck, "location", [(1, z0), (fs, z0), (f_edge, z0 + Vector((0, edge_y - 0.05, 0))),
                            (f_edge + 4, z0 + Vector((0, edge_y - 0.35, -0.05))),
                            (f_hit, z0 + Vector((0, edge_y - 0.9, -E.TABLE_Z + 0.02)))])
    C.key_idx(ck, "rotation_euler", 0, [(1, 0), (f_edge, 0), (f_edge + 6, R(-35)), (f_hit, R(-10)), (f_hit + 2, 0)])
    C.keys(ck, "scale", [(f_hit, (1, 1, 1)), (f_hit + 2, (1.5, 1.5, 0.3)), (n, (1.6, 1.6, 0.22))])
    for fl in h["flames"]:
        C.keys(fl, "scale", [(1, (1, 1, 1.6)), (f_edge, (1, 1, 1.6)), (f_edge + 6, (0, 0, 0))])
    # cream splashes on impact
    rnd = random.Random(2)
    cream = C.clay("splat", (0.98, 0.9, 0.92), bump=0.1)
    base = z0 + Vector((0, edge_y - 0.9, -E.TABLE_Z + 0.05))
    for i in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        o = C.sphere(tuple(base), rnd.uniform(0.035, 0.07), (1, 1, 0.6), cream, name="splash")
        end = base + Vector((math.cos(a) * rnd.uniform(0.6, 1.4), math.sin(a) * rnd.uniform(0.4, 1.0), 0.0))
        C.keys(o, "scale", [(1, (0, 0, 0)), (f_hit, (0, 0, 0)), (f_hit + 1, (1, 1, 1))])
        C.keys(o, "location", [(f_hit, base), (f_hit + 3, (base + end) / 2 + Vector((0, 0, rnd.uniform(0.3, 0.6)))),
                               (f_hit + 7, end), (n, end)])
    # everyone gasps
    for nm, c in fam.items():
        c.pupil_size([(1, 1.0), (f_edge, 1.0), (f_edge + 4, 0.6)])
        c.lids_to([(1, 0.25), (f_edge, 0.25), (f_edge + 3, 0.0)])
        c.lids = []
        mouth_open(c, [(1, (1, 1)), (f_edge, (1, 1)), (f_edge + 4, (0.7, 1.9))])
        C.key_idx(c.head, "rotation_euler", 0, [(1, 0), (f_edge, 0), (f_edge + 6, R(14))])
        c.look([(1, (0, 0)), (f_edge, (0, -20))])
    # low camera at the table edge, follows the fall
    cam((1.6, -3.6, 0.9), (0.0, ty - 0.3, 1.0), 30, [(1, (1.6, -3.6, 1.0)), (n, (1.4, -3.8, 0.8))])
    tgt_moves([(1, (0.0, ty - 0.2, 1.05)), (f_edge, (0.0, ty - 0.5, 0.95)), (f_hit, (0.0, ty - 1.3, 0.3)),
               (n, (0.0, ty - 1.3, 0.3))])


def f10_aufraeumen(n):
    gisela_close(n, "G3", "angry")


def f11_tuer(n):
    """The door opens: Opa Heinz with his rollator and a bunch of balloons."""
    E.dining_room()
    fam = family()
    hinge = E.door()
    f_tu = word_f("narrator", 21.58)
    f_op = word_f("narrator", 22.36)
    f_mit = word_f("narrator", 23.3)
    C.key_idx(hinge, "rotation_euler", 2, [(1, 0), (f_tu - 4, 0), (f_tu + 3, R(-100)), (f_tu + 8, R(-92))])
    dx = E.DOOR_X
    o = opa((dx, E.WALL_Y + 1.0, 0.0))
    rol = C.rollator((0, 0, 0))
    rol.location = (dx, E.WALL_Y + 0.3, 0)
    C._parent_keep(rol, o.root)
    # balloon bunch tied to the rollator, floating above
    rnd = random.Random(6)
    bals = []
    for i in range(7):
        p = (dx + rnd.uniform(-0.55, 0.55), E.WALL_Y + 0.3 + rnd.uniform(-0.35, 0.35), 2.6 + rnd.uniform(0, 0.9))
        b = E.balloon(p, E.BALLOON_COLS[i % 6], 1.0, string=0)
        C.capsule(p, (dx, E.WALL_Y + 0.25, 1.0), 0.006, C.clay("string2", (0.95, 0.95, 0.95), bump=0), b)
        C._parent_keep(b, o.root)
        bals.append(b)
        ph = rnd.uniform(0, 6)
        C.key_idx(b, "rotation_euler", 1, [(f, R(4) * math.sin(f / 7 + ph)) for f in range(1, n + 1, 6)])
    walk(o, [(1, (dx, E.WALL_Y + 1.0, 0)), (f_op - 6, (dx, E.WALL_Y + 1.0, 0)), (f_mit + 10, (dx, E.WALL_Y - 1.4, 0))],
         bob=0.05)
    o.arm(0, [(1, (R(-50), 0, 0))])
    o.arm(1, [(1, (R(-50), 0, 0))])
    o.mouth.scale = (1.3, 1, 1.2)
    o.mouth.keyframe_insert("scale", frame=1)
    o.look([(1, (15, 0))])
    for nm, c in fam.items():
        C.key_idx(c.head, "rotation_euler", 2, [(1, 0), (f_tu, 0), (f_tu + 6, R(35 if nm != "du" else 25))])
        c.look([(1, (0, 0)), (f_tu, (0, 0)), (f_tu + 4, (-30, 5))])
        c.pupil_size([(1, 1.0), (f_tu, 1.0), (f_tu + 4, 1.3)])
    cam((0.4, -6.8, 2.6), (2.6, 1.6, 2.0), 28, [(1, (0.2, -7.0, 2.7)), (n, (1.2, -6.2, 2.4))])


def opa_close(n, seg, offer=False):
    E.dining_room()
    fam = family()
    dx = E.DOOR_X - 0.6
    o = opa((dx, SY - 1.5, 0.0), rot_z=R(15))
    rol = C.rollator((0, 0, 0))
    rol.location = (dx, SY - 2.2, 0)
    rol.rotation_euler[2] = R(15)
    C._parent_keep(rol, o.root)
    speak(o, seg)
    rnd = random.Random(6)
    for i in range(7):  # tied to the right side of the rollator, floating behind his shoulder (not over his face)
        p = (dx + 1.0 + rnd.uniform(-0.3, 0.45), SY - 1.2 + rnd.uniform(-0.35, 0.35), 2.9 + rnd.uniform(0, 0.9))
        b = E.balloon(p, E.BALLOON_COLS[i % 6], 1.0, string=0)
        C.capsule(p, (dx + 0.45, SY - 2.0, 1.0), 0.006, C.clay("string2", (0.95, 0.95, 0.95), bump=0), b)
        ph = rnd.uniform(0, 6)
        C.key_idx(b, "rotation_euler", 1, [(f, R(4) * math.sin(f / 7 + ph)) for f in range(1, n + 1, 6)])
    o.arm(0, [(1, (R(-50), 0, 0))])
    hw = head_world(o)
    if offer:  # holds one balloon out towards the camera
        bal = E.balloon((hw.x - 0.65, hw.y - 1.1, hw.z - 0.5), E.BALLOON_COLS[2], 0.9, string=0.5)
        C._parent_keep(bal, o.arms[1])
        o.arm(1, [(1, (R(-40), 0, 0)), (10, (R(-95), 0, R(-25))), (n, (R(-100), 0, R(-25)))])
    else:
        o.arm(1, [(1, (R(-50), 0, 0))])
    c, tgt = cam((hw.x - 1.0, hw.y - 3.6, hw.z - 0.1), (hw.x, hw.y, hw.z - 0.4), 34,
                 [(1, (hw.x - 1.0, hw.y - 3.6, hw.z - 0.1)), (n, (hw.x - 0.8, hw.y - 3.1, hw.z - 0.1))])
    return o, fam


def f12_helium(n):
    o, fam = opa_close(n, "O1", offer=True)
    o.look([(1, (15, 0))])
    if o.lids:
        C.key_idx(o.lids[1], "rotation_euler", 0, [(1, o._lid_open), (40, o._lid_open), (43, R(88)), (50, R(88)),
                                                    (53, o._lid_open)])
        o.lids = [o.lids[0]]


def f13_wassoll(n):
    gisela_close(n, "G4", "helium")


def f14_party(n):
    """One hour later: everyone holds balloons, laughs and sings, confetti, Opa dances with the rollator."""
    h = E.dining_room(cake=False)
    fam = family()
    rnd = random.Random(12)
    for i, (nm, c) in enumerate(fam.items()):
        hw = head_world(c)
        b = E.balloon((hw.x + 0.45, hw.y - 0.35, hw.z + 0.45), E.BALLOON_COLS[(i * 2) % 6], 0.95, string=1.0)
        C._parent_keep(b, c.arms[1])
        c.arm(1, [(f, (R(-150), 0, R(-15) if (f // 12) % 2 else R(-5))) for f in range(1, n + 1, 12)])
        c.arm(0, [(f, (R(-60), 0, R(20) if (f // 10) % 2 else R(40))) for f in range(1, n + 1, 10)])
        laugh_mouth(c, 1 + i, n, period=6 + i % 3)
        c.lids_to([(1, 0.75)])
        c.lids = []
        c.wobble(1 + i * 2, n, amp=0.1, period=12, axis=1)
        C.key_idx(c.root, "location", 2, [(f, 0.02 + 0.08 * abs(math.sin((f + i * 4) / 5))) for f in range(1, n + 1, 3)])
    o = opa((E.DOOR_X - 0.5, SY - 1.3, 0.0), rot_z=R(10))
    rol = C.rollator((0, 0, 0))
    rol.location = (E.DOOR_X - 0.5, SY - 2.0, 0)
    C._parent_keep(rol, o.root)
    C.key_idx(o.body, "rotation_euler", 2, [(f, R(12) if (f // 12) % 2 else R(-12)) for f in range(1, n + 1, 12)])
    o.arm(1, [(f, (R(-160), 0, R(-10) if (f // 10) % 2 else R(15))) for f in range(1, n + 1, 10)])
    o.arm(0, [(1, (R(-50), 0, 0))])
    laugh_mouth(o, 3, n, period=8)
    for i in range(5):
        p = (E.DOOR_X - 0.5 + rnd.uniform(-0.5, 0.5), SY - 2.0 + rnd.uniform(-0.3, 0.3), 2.9 + rnd.uniform(0, 0.7))
        b = E.balloon(p, E.BALLOON_COLS[i % 6], 1.0, string=0)
        C.capsule(p, (E.DOOR_X - 0.5, SY - 2.05, 1.0), 0.006, C.clay("string2", (0.95, 0.95, 0.95), bump=0), b)
    # balloons drifting up everywhere + confetti
    for i in range(14):
        p0 = Vector((rnd.uniform(-5, 5), rnd.uniform(-1.5, 1.8), rnd.uniform(0.2, 2.0)))
        b = E.balloon(tuple(p0), E.BALLOON_COLS[i % 6], rnd.uniform(0.7, 1.0), string=0.5)
        C.keys(b, "location", [(1, p0), (n, p0 + Vector((rnd.uniform(-0.5, 0.5), 0, rnd.uniform(1.5, 3.0))))])
    C.confetti((0.0, -0.5, 4.0), n=110, f0=1, f1=n, spread=4.0)
    cam((-1.5, -7.6, 2.4), (0.3, 0.8, 2.0), 28, [(1, (-1.8, -7.8, 2.3)), (n, (1.6, -6.8, 2.6))])


def f15_regelt(n):
    o, fam = opa_close(n, "O2")
    o.look([(1, (15, 0))])
    for c in fam.values():
        c.lids_to([(1, 0.7)])
        c.lids = []
        laugh_mouth(c, 1, n, period=8)
    if o.lids:  # wink + thumbs up on 'regelt'
        C.key_idx(o.lids[1], "rotation_euler", 0, [(1, o._lid_open), (14, o._lid_open), (17, R(88)), (26, R(88)),
                                                    (29, o._lid_open)])
        o.lids = [o.lids[0]]
    o.arm(1, [(1, (R(-50), 0, 0)), (10, (R(-50), 0, 0)), (16, (R(-150), 0, R(-35))), (n, (R(-150), 0, R(-35)))])
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (14, 0), (20, R(-8))])


# ------------------------------------------------------------ main ---
def setup_gpu():
    """Switch Cycles to the GPU (OPTIX, CUDA, HIP, ONEAPI, METAL; or $GPU_BACKEND). Falls back to CPU."""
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
    print("[gpu] WARNING: no GPU backend found, rendering on CPU", flush=True)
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
