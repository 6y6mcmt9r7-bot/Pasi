"""EP12 'Wenn du auf LSD bist und zum Friseur musst' – shot builder (Blender, clay look, 24 fps).

EP01 style. Usage: python shots_ep12.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du (on LSD: huge pupils, dreamy grin, rainbow sparkles; in the
barber chair under a purple cape; his curls start to dance, the clipper shaves a bald stripe, Opa gives him a rainbow
mohawk), Opa Heinz (takes the 'Briefmarke' with du; sleeps under the hood dryer with curlers; 'Ich bin der
Friseurmeister. Seit 1971.'), the Friseur (black shirt, pink quiff, flamboyant).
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
import sets_ep12 as E  # noqa: E402
import timeline_ep12 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, mouth_open, plain_lids, setup_render, zees)
from shots_ep05 import glint  # noqa: E402
from shots_ep06 import at_origin, sparkles  # noqa: E402
from shots_ep07 import bounce  # noqa: E402
from sets_ep04 import horn  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep12-friseur", "audio")
SEGS, _ = T.layout()
RANGES = {r["shot"]: r for r in T.shot_ranges()[0]}
SHOT = None
CHAIR = (0.0, 0.6)
DRYER = (-2.5, 0.9)


def F(t):
    return int(round(t * FPS)) + 1


def seg_f(seg_id):
    return F(SEGS[seg_id]["start"] - SHOT["start"])


def word_f(src, word_start):
    for sid, s in SEGS.items():
        if s["src"] == src and s["src_start"] - 0.05 <= word_start < s["src_end"]:
            return F(s["start"] + word_start - s["src_start"] - SHOT["start"])
    raise KeyError(word_start)


def wn(t):
    return word_f("narrator", t)


def wf(t):
    return word_f("friseur", t)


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
def friseur(loc=(1.1, 0.5, 0.0), rot_z=R(-35), **k):
    """Friseur: black shirt + trousers, white sneakers, big pink quiff, pink apron, gold earring."""
    k.setdefault("lids", 0.2)
    f = Char("fris", loc, skin=(0.93, 0.72, 0.6), top=(0.1, 0.1, 0.12), pants=(0.12, 0.12, 0.14),
             shoes=(0.98, 0.98, 0.98), hair='neat', hair_col=(1.0, 0.4, 0.72), pupils=0.09, iris=(0.3, 0.45, 0.8),
             seed=131, rot_z=rot_z, **k)

    def build():
        C.box((0, -0.6, f.bz + 0.55), (0.7, 0.03, 0.75), C.clay("apron", (1.0, 0.45, 0.75), bump=0.05), f.body, 0.04)
        C.box((0, -0.62, f.bz + 0.62), (0.3, 0.02, 0.18), C.clay("apronpocket", (0.95, 0.3, 0.6), bump=0), f.body, 0.02)
        hz = f.hz
        C.sphere((0.67, -0.02, hz - 0.22), 0.06, (1, 1, 1), C.clay("earring", (0.95, 0.8, 0.3), gloss=True), f.head,
                 name="earring")
        # bigger quiff on top
        C.sphere((0.05, -0.3, hz + 0.68), 0.34, (1.3, 0.9, 0.7), C.clay("fris_hair", (1.0, 0.4, 0.72), rough=0.4,
                                                                         bump=0.02), f.head, name="quiff")
    at_origin(f, build)
    return f


def in_hand(c, side, obj_fn, f=1, off=(0, -0.12, 0.1)):
    hp = hand_world(c, side, f)
    obj = obj_fn(tuple(hp + Vector(off)))
    attach(obj, c.arms[side], f)
    return obj


def lsd_face(c, f0=1, size=1.8):
    c.lids_to([(f0, 0.0)])
    c.lids = []
    c.pupil_size([(f0, size)])
    mouth_open(c, [(f0, (1.5, 0.8))])


def cape(c):
    """Purple barber cape over a seated character (built at world coords, parented to the body)."""
    hw = head_world(c)
    m = C.clay("cape", (0.55, 0.3, 0.92), bump=0.05)
    objs = [C.sphere(tuple(hw + Vector((0, 0.0, -1.25))), 0.66, (1.05, 0.95, 1.05), m, None, name="cape"),
            C.torus(tuple(hw + Vector((0, 0.0, -0.72))), 0.3, 0.07, C.clay("capecollar", (0.98, 0.98, 0.98), bump=0),
                    None, name="capecollar")]
    for o in objs:
        C._parent_keep(o, c.body)
    return objs


def curls(c):
    C.bpy.context.view_layer.update()
    inv = c.head.matrix_world.inverted()
    out = []
    for ob in c.head.children_recursive:
        if ob.name.startswith("curl"):
            out.append((ob, inv @ ob.matrix_world.translation))
    return out


def hair_dance(c, f0, f1, amp=0.07, seed=5):
    rnd = random.Random(seed)
    for ob, p in curls(c):
        base = ob.location.copy()
        ph = rnd.uniform(0, 6.28)
        per = rnd.choice((6, 8, 10))
        for f in range(f0, f1 + 4, 2):
            a = amp * min(1.0, (f - f0) / 12.0 + 0.2)
            ob.location = base + Vector((math.sin(ph + f * 6.28 / per) * a, 0, math.cos(ph + f * 6.28 / per) * a))
            ob.keyframe_insert("location", frame=f)
        ob.location = base


def stripe(c, f, half=0.33):
    """Shave a bald stripe front-to-back through the middle at frame f; brown clumps fall."""
    hm = C.clay("clump", (0.11, 0.055, 0.03), rough=0.4, bump=0.02)
    rnd = random.Random(9)
    for ob, p in curls(c):
        if half <= abs(p.x) < half + 0.14:   # neighbours shrink so the stripe reads
            if f <= 1:
                ob.scale = (0.7, 0.7, 0.7)
                ob.keyframe_insert("scale", frame=1)
            else:
                C.keys(ob, "scale", [(1, (1, 1, 1)), (f - 1, (1, 1, 1)), (f + 1, (0.7, 0.7, 0.7))])
        if abs(p.x) < half:
            if f <= 1:
                ob.scale = (0, 0, 0)
                ob.keyframe_insert("scale", frame=1)
            else:
                C.keys(ob, "scale", [(1, (1, 1, 1)), (f - 1, (1, 1, 1)), (f + 1, (0, 0, 0))])
                wp = ob.matrix_world.translation.copy()
                cl = C.sphere(tuple(wp), 0.18, (1, 1, 1), hm, None, seg=16, name="clump")
                C.keys(cl, "scale", [(1, (0, 0, 0)), (f - 1, (0, 0, 0)), (f, (1, 1, 1))])
                dx = rnd.uniform(-0.6, 0.6)
                C.keys(cl, "location", [(f, tuple(wp)), (f + 8, tuple(wp + Vector((dx * 0.5, -0.3, 0.2)))),
                                        (f + 22, tuple(wp + Vector((dx, -0.6, -2.6))))])


def rainbow_mohawk(c, height=1.0):
    for ob, p in curls(c):
        ob.scale = (0, 0, 0)
        ob.keyframe_insert("scale", frame=1)
    return E.mohawk(c, head_world(c), height)


def sit_du(n, lsd=True, cape_on=True):
    d = du((CHAIR[0], CHAIR[1], 0.1), seated=True)
    if lsd:
        lsd_face(d)
    if cape_on:
        cape(d)
    return d


def dryer_opa(h, sleeping=True, hood_down=True):
    """Opa seated in the hood-dryer chair, curlers on; the hood is set to sit over his head."""
    x, y = DRYER
    o = opa((x, y, 0.1), rollator=False, seated=True)
    hw = head_world(o)
    E.curlers(o, hw)
    piv = h["dryer"]["hood"]
    piv.location.z += (hw.z + 0.3) - 2.12
    if sleeping:
        o.lids_to([(1, 1.0)])
        o.lids = []
        mouth_open(o, [(1, (1.0, 1.3))])
    hz = Vector((x + 0.5, y - 0.15, 0.85))
    o.horn, o.bulb = horn(None, tuple(hz))
    return o


def tears(c, f0, f1, every=5):
    hw = head_world(c)
    m = C.clay("tear", (0.5, 0.8, 1.0), gloss=True)
    for i, st in enumerate(range(f0, f1, every)):
        sx = -0.28 if i % 2 else 0.28
        p0 = hw + Vector((sx, -0.62, -0.05))
        t = C.sphere(tuple(p0), 0.06, (0.8, 0.8, 1.3), m, None, seg=12, name="tear")
        C.keys(t, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 2, (1, 1, 1))])
        C.keys(t, "location", [(st, tuple(p0)), (st + 14, tuple(p0 + Vector((sx * 0.6, -0.2, -1.4))))])


# ------------------------------------------------------------ shots ---
def s01_lsd(n):
    """Opa's room: du and Opa each put a colourful 'Briefmarke' on the tongue – and the pupils balloon, sparkles."""
    E.zimmer_lsd()
    d = du((-0.85, 0.15, 0.0), rot_z=R(28))
    o = opa((0.95, 0.15, 0.0), rot_z=R(-28))
    f_ls = wn(1.329)
    f_m = max(8, f_ls - 10)
    d.arm(1, [(1, (R(-20), 0, 0)), (f_m - 6, (R(-55), 0, R(-35))), (f_m, (R(-118), 0, R(-48))),
              (f_m + 8, (R(-118), 0, R(-48))), (f_m + 14, (R(-25), 0, 0))])
    o.arm(0, [(1, (R(-50), 0, 0)), (f_m - 4, (R(-55), 0, R(35))), (f_m + 2, (R(-118), 0, R(48))),
              (f_m + 10, (R(-118), 0, R(48))), (f_m + 16, (R(-50), 0, 0))])
    for c, side, fm, col in ((d, 1, f_m, (1.0, 0.3, 0.7)), (o, 0, f_m + 2, (0.3, 0.75, 1.0))):
        st = in_hand(c, side, lambda p, col=col: E.stamp(p, col), fm, off=(0, -0.12, 0.12))
        C.keys(st, "scale", [(1, (1, 1, 1)), (fm + 3, (1, 1, 1)), (fm + 5, (0, 0, 0))])
        mouth_open(c, [(1, (1.0, 1.0)), (fm - 2, (1.2, 1.8)), (fm + 4, (1.2, 1.8)), (fm + 7, (1.2, 0.6))])
        c.lids_to([(1, 0.25), (f_ls - 1, 0.25), (f_ls + 1, 0.0)])
        c.lids = []
        c.pupil_size([(1, 1.0), (f_ls - 1, 1.0), (f_ls + 3, 1.9)])
        mouth_open(c, [(f_ls + 2, (1.6, 0.8))])
        sparkles(head_world(c), f_ls, n + 20, n=10, r=0.9, seed=3 + side)
    for e in list(E.bpy.data.objects):
        if e.name.startswith(("stampA", "stampB")):
            for ch in [e] + list(e.children_recursive):
                ch.hide_render = True
    cam((0.05, -5.8, 2.35), (0.05, 0.4, 1.75), 30, [(1, (0.05, -6.1, 2.35)), (n, (0.05, -5.0, 2.3))])


def s02_waende(n):
    """'Die Wände atmen.' – the wallpaper flowers swell and shrink, the wall breathes; du and Opa stare, pupils huge."""
    E.zimmer_lsd()
    d = du((-0.6, 0.15, 0.0), rot_z=R(15))
    o = opa((0.75, 0.15, 0.0), rot_z=R(-15))
    for c in (d, o):
        lsd_face(c, size=1.9)
        c.look([(1, (0, 10)), (n, (0, 14))])
        C.key_idx(c.head, "rotation_euler", 0, [(1, R(-4)), (n, R(-10))])
    for ob in E.bpy.data.objects:
        if ob.name.startswith("wpflower"):
            for i, f in enumerate(range(1, n + 8, 8)):
                s = 2.2 if i % 2 else 1.0
                C.keys(ob, "scale", [(f, (s, s, s))])
    back = E.bpy.data.objects["roomback"]
    for i, f in enumerate(range(1, n + 8, 8)):
        C.keys(back, "scale", [(f, (1.0, 1.0, 1.03) if i % 2 else (1, 1, 1))])
        C.key_idx(back, "location", 1, [(f, 3.4 - (0.2 if i % 2 else 0.0))])
    sparkles(head_world(d), 1, n + 20, n=10, r=0.9, seed=5)
    sparkles(head_world(o), 1, n + 20, n=10, r=0.9, seed=6)
    cam((0.1, -4.4, 2.6), (0.1, 0.4, 2.1), 30, [(1, (0.1, -4.6, 2.6)), (n, (0.1, -4.0, 2.55))])


def s03_salon(n):
    """'Und heute hast du einen Friseurtermin.' – the salon: du walks in (pupils huge, sparkles), Opa with his
    rollator behind him; the Friseur waves from the chair."""
    E.salon()
    d = du((0, 0, 0))
    lsd_face(d)
    walk(d, [(1, (2.6, -0.8, 0)), (n, (0.9, -0.6, 0))], bob=0.05, step=8)
    o = opa((0, 0, 0))
    walk(o, [(1, (4.2, -0.5, 0)), (n, (2.5, -0.4, 0))], bob=0.04, step=10)
    lsd_face(o, size=1.6)
    f = friseur((-0.9, 0.3, 0.0), rot_z=R(25))
    f.arm(0, [(1, (R(-150), 0, R(20)))])
    for i, fr in enumerate(range(1, n + 4, 6)):
        f.arm(0, [(fr, (R(-150), 0, R(5 if i % 2 else 35)))])
    mouth_open(f, [(1, (1.6, 1.0))])
    sparkles(head_world(d, f=n // 2), 1, n + 20, n=8, r=0.9, seed=7)
    cam((0.6, -8.4, 3.0), (0.4, 1.0, 1.9), 26, [(1, (0.6, -8.8, 3.1)), (n, (0.5, -8.0, 3.0))])


def s04_normal(n):
    """'Du musst normal wirken. Easy.' – du in the barber chair under the cape, ramrod straight, frozen grin, thumbs
    up. Left: Opa under the hood dryer."""
    h = E.salon()
    d = sit_du(n)
    f_ea = wn(7.095)
    d.arm(1, [(1, (R(-10), 0, R(-3))), (f_ea - 2, (R(-10), 0, R(-3))), (f_ea + 2, (R(-150), 0, R(-30)))])
    mouth_open(d, [(1, (1.9, 0.42))])
    dryer_opa(h, sleeping=False)
    f = friseur((1.3, 0.8, 0.0), rot_z=R(-30))
    in_hand(f, 0, E.comb_scissors, 1)
    f.arm(0, [(1, (R(-80), 0, R(20)))])
    sparkles(head_world(d), 1, n + 20, n=8, r=0.9, seed=8)
    cam((-0.5, -6.2, 2.4), (-0.6, 0.8, 1.7), 26, [(1, (-0.5, -6.5, 2.4)), (n, (-0.5, -5.8, 2.35))])


def s05_hallo(n):
    """Friseur close-up, comb + scissors fanned: 'Hallo Schatz! Was machen wir heute?' – snips the air."""
    E.salon()
    f = friseur((1.0, 0.2, 0.0), rot_z=R(-25))
    speak(f, "F1")
    speak(f, "F1b")
    f.arm(0, [(1, (R(-60), 0, R(10))), (6, (R(-125), 0, R(30)))])
    in_hand(f, 0, E.comb_scissors, 6)
    f.arm(1, [(1, (R(-20), 0, 0)), (8, (R(-100), 0, R(-35))), (20, (R(-70), 0, R(-15))), (32, (R(-100), 0, R(-35)))])
    C.key_idx(f.head, "rotation_euler", 1, [(1, R(-6)), (20, R(8)), (40, R(-6))])
    f.lids_to([(1, 0.25), (24, 0.25), (26, 0.9), (28, 0.25)])
    f.lids = []
    hw = head_world(f)
    cam((hw.x - 1.2, hw.y - 3.8, hw.z - 0.1), (hw.x - 0.1, hw.y, hw.z - 0.7), 30,
        [(1, (hw.x - 1.3, hw.y - 4.0, hw.z - 0.1)), (n, (hw.x - 1.1, hw.y - 3.5, hw.z - 0.1))])


def s06_regenbogen(n):
    """'Du bestellst einmal Regenbogen.' – du close-up, beaming; a big rainbow arc pops up behind his head."""
    E.salon()
    d = sit_du(n)
    f_rb = wn(8.74)
    mouth_open(d, [(1, (1.5, 0.8)), (f_rb - 2, (1.5, 0.8)), (f_rb + 2, (1.8, 1.4))])
    d.arm(0, [(1, (R(-10), 0, 0)), (f_rb - 2, (R(-10), 0, 0)), (f_rb + 3, (R(-150), 0, R(-35)))])
    d.arm(1, [(1, (R(-10), 0, 0)), (f_rb - 2, (R(-10), 0, 0)), (f_rb + 3, (R(-150), 0, R(35)))])
    hw = head_world(d)
    arc = C.empty(tuple(hw + Vector((0, 0.9, -0.4))), "rainbowarc")
    for i, col in enumerate(E.RAINBOW):
        C.torus(tuple(hw + Vector((0, 0.9, -0.4))), 1.55 - i * 0.13, 0.065, C.emit("rb%d" % i, col, 2.5), arc,
                rot=(R(90), 0, 0), half=True, name="rbarc")
    C.keys(arc, "scale", [(1, (0, 0, 0)), (f_rb - 1, (0, 0, 0)), (f_rb + 4, (1.15, 1.15, 1.15)), (f_rb + 7, (1, 1, 1))])
    sparkles(hw, 1, n + 20, n=14, r=1.0, seed=9)
    cam((0.0, -3.9, hw.z + 0.1), (0.0, hw.y, hw.z - 0.35), 32,
        [(1, (0.0, -4.1, hw.z + 0.1)), (n, (0.0, -3.6, hw.z + 0.05))])


def s07_haube(n):
    """'Opa schläft unter der Trockenhaube.' – Opa snoring under the pink hood, curlers peeking out, Zzz."""
    h = E.salon()
    o = dryer_opa(h)
    for i, f in enumerate(range(1, n + 6, 12)):
        C.key_idx(o.head, "rotation_euler", 0, [(f, R(8) if i % 2 else R(2))])
    zees(o, 2, n + 10, every=14)
    hw = head_world(o)
    cam((hw.x + 1.4, hw.y - 3.8, hw.z - 0.2), (hw.x + 0.1, hw.y, hw.z - 0.4), 30,
        [(1, (hw.x + 1.5, hw.y - 4.0, hw.z - 0.2)), (n, (hw.x + 1.3, hw.y - 3.5, hw.z - 0.25))])


def s08_still(n):
    """'Ganz still sitzen bleiben, ja?' – behind the chair the Friseur switches on the clipper, sweetly."""
    E.salon()
    d = sit_du(n)
    f = friseur((1.05, 1.0, 0.0), rot_z=R(-30))
    speak(f, "F2")
    f.arm(1, [(1, (R(-20), 0, 0)), (8, (R(-115), 0, R(-25)))])
    cl = in_hand(f, 1, E.clipper, 8, off=(0, -0.1, 0.15))
    C.keys(cl, "scale", [(1, (0, 0, 0)), (6, (0, 0, 0)), (9, (1, 1, 1))])
    for i, fr in enumerate(range(10, n + 4, 2)):
        C.key_idx(cl, "rotation_euler", 1, [(fr, R(2) if i % 2 else R(-2))])
    f.lids_to([(1, 0.35)])
    f.lids = []
    sparkles(head_world(d), 1, n + 20, n=8, r=0.9, seed=10)
    cam((0.6, -4.6, 2.5), (0.55, 0.8, 1.95), 30, [(1, (0.6, -4.8, 2.5)), (n, (0.6, -4.3, 2.45))])


def s09_tanzen(n):
    """'Deine Haare fangen an zu tanzen.' – du close-up: every curl wobbles and bobs, pupils follow them up."""
    E.salon()
    d = sit_du(n)
    hair_dance(d, 1, n, amp=0.09)
    d.look([(1, (0, 0)), (10, (0, 25)), (n, (8, 30))])
    mouth_open(d, [(1, (1.4, 0.9)), (n, (1.7, 1.2))])
    sparkles(head_world(d), 1, n + 20, n=12, r=1.0, seed=11)
    hw = head_world(d)
    cam((0.2, -3.0, hw.z + 0.4), (0.0, hw.y, hw.z - 0.05), 34,
        [(1, (0.25, -3.2, hw.z + 0.4)), (n, (0.15, -2.7, hw.z + 0.35))])


def s10_naeher(n):
    """Suspense: 'Die Maschine kommt näher.' – the buzzing clipper creeps towards du's dancing hair, trembling; du's
    eyes slide over to it. Slow push-in."""
    E.salon()
    d = sit_du(n)
    hair_dance(d, 1, n, amp=0.09)
    hw = head_world(d)
    f = friseur((2.1, 0.9, 0.0), rot_z=R(-70))
    f.arm(1, [(1, (R(-100), 0, R(-25)))])
    p0 = hw + Vector((1.5, -0.4, 0.35))
    p1 = hw + Vector((0.62, -0.25, 0.45))
    cl = E.clipper(tuple(p0))
    cl.rotation_euler = (0, R(-40), 0)
    pairs = []
    for i, fr in enumerate(range(1, n + 6, 2)):
        k = min(1.0, (fr - 1) / max(1, n - 4)) ** 1.4
        jit = Vector((0, 0, 0.012 if i % 2 else -0.012))
        pairs.append((fr, tuple(p0.lerp(p1, k) + jit)))
    C.keys(cl, "location", pairs)
    d.look([(1, (0, 10)), (14, (-30, 5)), (n, (-35, 0))])
    mouth_open(d, [(1, (1.5, 0.8)), (n, (1.3, 1.4))])
    d.sweat(2)
    c, _ = cam((hw.x + 0.6, hw.y - 4.0, hw.z + 0.3), (hw.x + 0.45, hw.y, hw.z - 0.25), 34,
               [(1, (hw.x + 0.7, hw.y - 4.2, hw.z + 0.3)), (n, (hw.x + 0.5, hw.y - 3.1, hw.z + 0.2))])
    C.shake(c, n // 2, n, amp=0.01, seed=3)


def s11_halt(n):
    """'Halt still!' – du's head swings like a metronome with the dancing hair; the Friseur chases it with the
    clipper."""
    E.salon()
    d = sit_du(n)
    hair_dance(d, 1, n, amp=0.1)
    for i, fr in enumerate(range(1, n + 6, 4)):
        C.key_idx(d.head, "rotation_euler", 1, [(fr, R(16) if i % 2 else R(-16))])
    f = friseur((1.25, 0.55, 0.0), rot_z=R(-80))
    speak(f, "F3", 1.2)
    f.arm(1, [(1, (R(-100), 0, R(-10)))])
    cl = in_hand(f, 1, E.clipper, 1, off=(0, -0.05, 0.12))
    f.arm(0, [(1, (R(-120), 0, R(25)))])
    f.lids_to([(1, 0.0)])
    f.lids = []
    for i, fr in enumerate(range(1, n + 6, 4)):
        f.arm(1, [(fr, (R(-100 + (12 if i % 2 else -12)), 0, R(-10)))])
    cam((0.6, -5.0, 2.6), (0.6, 0.7, 2.0), 30, [(1, (0.6, -5.2, 2.6)), (n, (0.6, -4.8, 2.6))])


def s12_ups(n):
    """'Ups.' – ZZZT: a bald stripe right through the middle of du's curls, clumps fly; the Friseur freezes, then
    a nervous giggle."""
    E.salon()
    d = sit_du(n)
    f_up = 3
    stripe(d, f_up)
    d.lids_to([(1, 0.0)])
    d.lids = []
    f = friseur((1.2, 0.6, 0.0), rot_z=R(-75))
    speak(f, "F4")
    f.arm(1, [(1, (R(-100), 0, R(-10))), (6, (R(-115), 0, R(-25)))])
    in_hand(f, 1, E.clipper, 1, off=(0, -0.05, 0.12))
    f.lids_to([(1, 0.0)])
    f.lids = []
    f.pupil_size([(1, 1.0), (4, 0.5)])
    for b in f.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (4, b.location[2] + 0.12)])
    hw = head_world(d)
    c, _ = cam((0.3, -3.0, hw.z + 1.4), (0.2, hw.y + 0.1, hw.z + 0.1), 30,
               [(1, (0.3, -3.2, hw.z + 1.5)), (n, (0.3, -2.8, hw.z + 1.35))])
    C.shake(c, f_up, f_up + 8, amp=0.03, seed=2)


def s13_wollte(n):
    """Friseur close-up, sweating, crooked grin: 'Das wollte ich so.'"""
    E.salon()
    f = friseur((1.0, 0.2, 0.0), rot_z=R(-25))
    speak(f, "F5")
    f.sweat(3)
    f.arm(1, [(1, (R(-85), 0, R(-15)))])
    in_hand(f, 1, E.clipper, 1, off=(0, -0.05, 0.12))
    f.look([(1, (-25, 0)), (12, (20, 0)), (n, (-10, 0))])
    for b in f.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.08)])
    hw = head_world(f)
    cam((hw.x - 1.0, hw.y - 3.4, hw.z - 0.1), (hw.x - 0.05, hw.y, hw.z - 0.55), 32,
        [(1, (hw.x - 1.1, hw.y - 3.6, hw.z - 0.1)), (n, (hw.x - 0.9, hw.y - 3.1, hw.z - 0.1))])


def s14_chat(n):
    """du (bald stripe) types under the cape at lightning speed (chat comes in post)."""
    E.salon()
    d = sit_du(n)
    stripe(d, 1)
    d.arm(0, [(1, (R(-80), 0, R(25)))])
    d.arm(1, [(1, (R(-78), 0, R(-25)))])
    ph = in_hand(d, 0, C.phone, 1, off=(0.15, -0.15, 0.1))
    for f in range(1, n + 4, 1):
        d.arm(1, [(f, (R(-78 + (8 if f % 2 else 0)), 0, R(-25)))])
    hw = head_world(d)
    cam((hw.x - 1.1, hw.y - 2.9, hw.z + 0.5), (hw.x, hw.y, hw.z - 0.6), 32,
        [(1, (hw.x - 1.2, hw.y - 3.1, hw.z + 0.5)), (n, (hw.x - 1.0, hw.y - 2.7, hw.z + 0.45))])


def s15_regelt(n):
    """'Heinz regelt.' – under the hood Opa's eyes snap open; his phone glows in his hand, brows go down."""
    h = E.salon()
    o = dryer_opa(h, sleeping=False)
    o.lids_to([(1, 1.0), (6, 1.0), (8, 0.15)])
    o.lids = []
    o.pupil_size([(1, 1.0), (8, 1.7)])
    o.arm(0, [(1, (R(-85), 0, R(30)))])
    in_hand(o, 0, C.phone, 1, off=(0.1, -0.12, 0.12))
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (10, b.location[2] - 0.06)])
    mouth_open(o, [(1, (1, 1)), (10, (1.5, 0.5))])
    hw = head_world(o)
    cam((hw.x + 1.2, hw.y - 3.2, hw.z - 0.1), (hw.x + 0.1, hw.y, hw.z - 0.4), 32,
        [(1, (hw.x + 1.3, hw.y - 3.4, hw.z - 0.1)), (n, (hw.x + 1.1, hw.y - 2.9, hw.z - 0.15))])


def s16_haube(n):
    """'Plötzlich geht die Trockenhaube hoch.' – the hood swings up with a puff of steam. 'Opa Heinz.' – honk.
    'Mit Lockenwicklern.' – curlers glint, fist up."""
    h = E.salon()
    o = dryer_opa(h, sleeping=False)
    f_ho = wn(18.312)
    f_op = wn(18.694)
    f_lo = wn(19.875)
    piv = h["dryer"]["hood"]
    C.keys(piv, "rotation_euler", [(1, (0, 0, 0)), (f_ho - 6, (0, 0, 0)), (f_ho, (R(-80), 0, 0)),
                                   (f_ho + 3, (R(-72), 0, 0)), (f_ho + 6, (R(-78), 0, 0))])
    hw = head_world(o)
    C.confetti(tuple(hw + Vector((0, 0, 0.5))), n=30, f0=f_ho - 2, f1=f_ho + 18, seed=4, spread=1.2)
    o.lids_to([(1, 0.15)])
    o.lids = []
    o.pupil_size([(1, 1.6)])
    honk(o, f_op, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op, (R(-44), 0, R(4))), (f_op + 12, (R(-50), 0, 0))])
    o.arm(0, [(1, (R(-40), 0, R(10))), (f_lo - 2, (R(-40), 0, R(10))), (f_lo + 2, (R(-165), 0, R(15)))])
    mouth_open(o, [(1, (1.5, 0.7))])
    glint(hw + Vector((0.4, -0.5, 0.55)), f_lo + 2)
    cam((-1.9, -3.9, 2.5), (DRYER[0], DRYER[1], 2.1), 30, [(1, (-1.9, -4.1, 2.6)), (n, (-2.0, -3.5, 2.45))])


def s17_wer(n):
    """Friseur, clipper still buzzing, eyes narrowed: 'Und wer sind Sie?'"""
    E.salon()
    f = friseur((1.0, 0.2, 0.0), rot_z=R(-25))
    speak(f, "F6")
    f.arm(1, [(1, (R(-85), 0, R(-15)))])
    in_hand(f, 1, E.clipper, 1, off=(0, -0.05, 0.12))
    f.lids_to([(1, 0.55)])
    f.lids = []
    f.look([(1, (-25, -5))])
    for b in f.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    hw = head_world(f)
    cam((hw.x - 1.3, hw.y - 3.3, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.4), 32,
        [(1, (hw.x - 1.4, hw.y - 3.5, hw.z + 0.1)), (n, (hw.x - 1.1, hw.y - 3.0, hw.z + 0.05))])


def s18_meister(n):
    """Hero shot, low angle: Opa in curlers, rollator + horn, takes the clipper: 'Ich bin der Friseurmeister.' –
    'Seit 1971.' – honk, wink, glint."""
    E.salon()
    o = opa((-1.2, -1.0, 0.0), rot_z=R(15))
    E.curlers(o, head_world(o))
    lsd_face(o, size=1.5)
    speak(o, "O1")
    speak(o, "O2")
    f_fr = word_f("opa", 0.862)
    f_19 = word_f("opa", 2.434)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_fr - 4, (R(-50), 0, 0)), (f_fr + 2, (R(-150), 0, R(25)))])
    cl = in_hand(o, 0, E.clipper, f_fr + 2, off=(0, -0.05, 0.15))
    C.keys(cl, "scale", [(1, (0, 0, 0)), (f_fr - 1, (0, 0, 0)), (f_fr + 2, (1.6, 1.6, 1.6)), (f_fr + 5, (1.4, 1.4, 1.4))])
    o.lids_to([(1, 0.2)])
    o.lids = []
    wink(o, f_19 + 14, hold=8)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_19 - 2, (R(-50), 0, 0)), (f_19 + 3, (R(-44), 0, R(4))), (f_19 + 10, (R(-50), 0, 0))])
    honk(o, f_19 + 3, 1)
    glint(head_world(o, 0.4, f_19) + Vector((0.3, -0.7, 0.0)), f_19 + 2)
    hw = head_world(o)
    cam((hw.x + 1.1, hw.y - 3.9, hw.z - 0.9), (hw.x + 0.3, hw.y, hw.z - 0.3), 28,
        [(1, (hw.x + 1.1, hw.y - 4.1, hw.z - 0.9)), (n, (hw.x + 0.9, hw.y - 3.4, hw.z - 0.7))])


def s19_irokese(n):
    """'Drei Minuten später.' – du in the chair with a tall rainbow mohawk, confetti; 'Ein Irokese.' – the Friseur,
    hands at his cheeks; 'Das ist Kunst.' – tears of joy. Opa next to him with the clipper, proud."""
    E.salon()
    d = sit_du(n)
    rainbow_mohawk(d, 1.1)
    mouth_open(d, [(1, (1.8, 1.2))])
    C.key_idx(d.head, "rotation_euler", 2, [(1, R(-28))])
    f = friseur((1.35, 0.3, 0.0), rot_z=R(-35))
    speak(f, "F7")
    speak(f, "F8")
    f_ku = wf(11.526)
    f.arm(0, [(1, (R(-140), 0, R(60)))])
    f.arm(1, [(1, (R(-140), 0, R(-60)))])
    f.lids_to([(1, 0.1), (f_ku, 0.6)])
    f.lids = []
    tears(f, f_ku, n + 6, every=4)
    o = opa((-1.4, 0.2, 0.0), rot_z=R(25))
    E.curlers(o, head_world(o))
    o.arm(0, [(1, (R(-150), 0, R(25)))])
    in_hand(o, 0, lambda p: E.clipper(p), 1, off=(0, -0.05, 0.15))
    mouth_open(o, [(1, (1.6, 0.8))])
    C.confetti((0.0, -0.4, 4.2), n=80, f0=2, f1=n + 10, seed=7, spread=2.6)
    cam((0.0, -5.9, 2.7), (0.0, 0.6, 2.1), 28, [(1, (0.0, -6.2, 2.7)), (n, (0.0, -5.4, 2.65))])


def s20_regenbogen(n):
    """Callback: the Friseur now has a rainbow mohawk too; du, Friseur and Opa (curlers) line up and pose. 'Waschen,
    schneiden, hupen!' – Opa honks three times, wink."""
    E.salon()
    d = du((0.0, -0.3, 0.0))
    lsd_face(d)
    rainbow_mohawk(d, 1.1)
    C.key_idx(d.head, "rotation_euler", 2, [(1, R(-22))])
    f = friseur((1.6, -0.1, 0.0), rot_z=R(-15))
    for ob in f.head.children_recursive:
        if ob.name.startswith(("quiff", "hairdome", "fringe", "side")):
            ob.hide_render = True
    E.mohawk(f, head_world(f), 1.2, name="frismohawk")
    o = opa((-1.7, -0.1, 0.0), rot_z=R(15))
    E.curlers(o, head_world(o))
    lsd_face(o, size=1.5)
    f_o3 = seg_f("O3")
    f_end = seg_f("END")
    speak(o, "O3", 1.2)
    for c, ph in ((d, 0), (f, 4)):
        c.arm(0, [(1, (R(-155), 0, R(-32)))])
        c.arm(1, [(1, (R(-155), 0, R(32)))])
        mouth_open(c, [(1, (1.7, 1.2))])
        bounce(c, 1 + ph, f_o3, 8, 0.06)
    honk(o, word_f("opa", 5.94), 3)
    o.arm(1, [(1, (R(-50), 0, 0)), (word_f("opa", 5.94), (R(-44), 0, R(4))), (f_end + 4, (R(-50), 0, 0))])
    o.arm(0, [(1, (R(-50), 0, 0)), (f_o3, (R(-50), 0, 0)), (f_o3 + 4, (R(-160), 0, R(-22)))])
    mouth_open(o, [(1, (1.6, 0.8))])
    wink(o, f_end + 4, hold=12)
    honk(o, f_end + 10, 2)
    C.confetti((0.0, -0.8, 4.2), n=90, f0=f_o3, f1=n + 10, seed=8, spread=2.8)
    cam((0.0, -8.0, 2.4), (-0.1, 0.0, 2.0), 26, [(1, (0.0, -8.4, 2.45)), (f_end, (-0.5, -6.4, 2.35)),
                                                (n, (-1.1, -4.6, 2.35))])
    tgt_moves([(1, (-0.1, 0.0, 2.0)), (f_end, (-0.8, -0.1, 2.1)), (n, (-1.5, -0.1, 2.3))])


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
    for ob in C.bpy.data.objects:   # no toon outline on the tiny/soft bits
        if ob.name.startswith(("glint", "wpflower", "spark", "clip", "mirrorbulb", "tear", "rbarc")) \
                and "hull" in ob.modifiers:
            ob.modifiers.remove(ob.modifiers["hull"])
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
