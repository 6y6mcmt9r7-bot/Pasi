"""EP10 'Wenn du auf 3 Promille bist und zum TÜV musst' – shot builder (Blender, clay look, 24 fps).

EP01 style. Usage: python shots_ep10.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du (3 Promille: droopy lids, red nose and cheeks, swaying,
hiccups), Opa Heinz (drinks Eierlikör with du in his garage, later rolls out from under the car on a creeper,
'Mechaniker seit 1971'), the TÜV-Prüfer (blue work jacket, cap, glasses, clipboard, a giant stamp).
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
import sets_ep10 as E  # noqa: E402
import timeline_ep10 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, mouth_open, plain_lids, setup_render)
from shots_ep05 import glint  # noqa: E402
from shots_ep06 import at_origin  # noqa: E402
from shots_ep07 import bounce  # noqa: E402
from sets_ep07 import big_stamp  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep10-tuev", "audio")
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


def wn(t):
    return word_f("narrator", t)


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
BLUE = (0.16, 0.32, 0.68)


def pruefer(loc=(0, 0, 0), clipboard=True, **k):
    """TÜV-Prüfer: blue work jacket, grey trousers, cap, glasses, grey moustache, white name badge, clipboard."""
    k.setdefault("lids", 0.3)
    p = Char("pruefer", loc, skin=(0.93, 0.74, 0.62), top=BLUE, pants=(0.35, 0.36, 0.4), shoes=(0.1, 0.1, 0.1),
             hair='neat', hair_col=(0.55, 0.5, 0.45), glasses=True, cap=True, mustache=(0.55, 0.5, 0.45),
             pupils=0.09, iris=(0.35, 0.45, 0.35), seed=101, **k)
    for nm in ("capm",):
        m = C.bpy.data.materials.get(nm)
    for ob in p.head.children_recursive:
        if ob.name.startswith(("cap", "brim")) and ob.data.materials:
            ob.data.materials[0] = C.clay("pruefcap", BLUE, bump=0.05)

    def build():
        C.box((0.3, -0.62, p.bz + 0.85), (0.22, 0.02, 0.1), C.clay("badge", (0.98, 0.98, 0.98), bump=0), p.body, 0.01)
        C.box((0.3, -0.635, p.bz + 0.85), (0.16, 0.01, 0.025), C.clay("badgeline", BLUE, bump=0), p.body, 0)
    at_origin(p, build)
    p.board = None
    if clipboard:
        hp = hand_world(p, 0, 1)
        b = C.empty(tuple(hp), "clipboard")
        C.box(tuple(hp + Vector((0.05, -0.12, 0.12))), (0.36, 0.03, 0.48), C.clay("board", (0.6, 0.42, 0.25), bump=0.05),
              b, 0.01)
        C.box(tuple(hp + Vector((0.05, -0.14, 0.1))), (0.3, 0.01, 0.38), C.clay("paper", (0.99, 0.99, 0.97), bump=0),
              b, 0.0)
        C.box(tuple(hp + Vector((0.05, -0.15, 0.33))), (0.14, 0.03, 0.05), C.clay("clip", (0.75, 0.75, 0.78), bump=0),
              b, 0.01)
        attach(b, p.arms[0], 1)
        p.arm(0, [(1, (R(-55), 0, R(15)))])
        p.board = b
    return p


def red_face(c, nose=True, cheeks=True, f_on=None):
    """Drunk colour: a red nose and big red cheeks (pop in at f_on if given)."""
    objs = []

    def build():
        fy, hz = -0.62, c.bz + 1.62
        if nose:
            objs.append(C.sphere((0, fy - 0.045, hz - 0.08), 0.158, (1, 0.9, 0.85),
                                 C.clay("rednose", (0.95, 0.22, 0.22), sss=0.3, bump=0.02), c.head, name="rednose"))
        if cheeks:
            for sx in (-0.42, 0.42):
                objs.append(C.sphere((sx, fy + 0.15, hz - 0.2), 0.13, (1, 0.3, 0.62),
                                     C.clay("redcheek", (1.0, 0.3, 0.35), bump=0), c.head, name="redcheek"))
    at_origin(c, build)
    if f_on:
        for o in objs:
            C.keys(o, "scale", [(1, (0, 0, 0)), (f_on, (0, 0, 0)), (f_on + 3, tuple(v * 1.2 for v in o.scale)),
                                (f_on + 5, tuple(o.scale))])
    return objs


def drunk(c, f0=1, n=100, lids=0.55, sway=5.0, period=28, hics=()):
    """3 Promille: droopy lids, red nose + cheeks, crooked grin, slow body sway, hiccup hops at the given frames."""
    c.lids_to([(f0, lids)])
    c.lids = []
    red_face(c)
    mouth_open(c, [(f0, (1.5, 0.55))])
    for i, f in enumerate(range(f0, n + period, period // 2)):
        C.key_idx(c.body, "rotation_euler", 1, [(f, R(sway) if i % 2 else R(-sway))])
        C.key_idx(c.head, "rotation_euler", 1, [(f, R(-sway * 1.2) if i % 2 else R(sway * 1.2))])
    for f in hics:
        hiccup(c, f)


def hiccup(c, f):
    C.key_idx(c.body, "location", 2, [(f - 1, 0.0), (f + 1, 0.12), (f + 4, 0.0)])
    mouth_open(c, [(f - 1, (1.5, 0.55)), (f + 1, (0.7, 1.3)), (f + 5, (1.5, 0.55))])


def glass_in(c, side, f=1, full=True, name="stamperl"):
    hp = hand_world(c, side, f)
    g = E.shot_glass(tuple(hp + Vector((0.0, -0.12, 0.0))), 2.0, full=full, name=name)
    attach(g, c.arms[side], f)
    liq = [o for o in g.children if o.name.startswith(name + "_liq")]
    return g, (liq[0] if liq else None)


def drink(c, side, liq, f, hold=10):
    """Raise the glass to the mouth, tip the head back, the liquid disappears, glass down again."""
    sx = 1 if side == 0 else -1
    c.arm(side, [(f - 4, (R(-80), 0, R(sx * 10))), (f, (R(-150), 0, R(sx * 38))), (f + hold, (R(-150), 0, R(sx * 38))),
                 (f + hold + 5, (R(-80), 0, R(sx * 10)))])
    C.key_idx(c.head, "rotation_euler", 0, [(f - 2, 0), (f + 2, R(-22)), (f + hold, R(-22)), (f + hold + 4, 0)])
    mouth_open(c, [(f - 1, (1.0, 0.9)), (f + hold + 3, (1.0, 0.9)), (f + hold + 6, (1.7, 0.6))])
    if liq is not None:
        C.keys(liq, "scale", [(1, (1, 1, 1)), (f + 1, (1, 1, 1)), (f + hold - 2, (1, 1, 0))])


def wrench_in(c, side, f=1):
    hp = hand_world(c, side, f)
    w = E.wrench(tuple(hp + Vector((0.0, -0.08, 0.25))), 1.2)
    attach(w, c.arms[side], f)
    return w


def stamp_in(c, side, f=1):
    """Giant stamp hanging block-down from the hand as posed at frame f (call after keying the arm)."""
    hp = hand_world(c, side, f)
    st = big_stamp(tuple(hp + Vector((0.0, -0.08, -1.12))), 2.2)
    attach(st, c.arms[side], f)
    return st


def breath(p, f0, f1, every=3, seed=2, d=(1.6, -0.6, 0.25)):
    """Boozy breath: pale yellow-green puffs streaming from the mouth p in direction d."""
    rnd = random.Random(seed)
    m = C.clay("breath", (0.93, 0.95, 0.78), rough=0.9, bump=0)
    for st in range(f0, f1, every):
        g = C.sphere(tuple(p), 0.12 * rnd.uniform(0.8, 1.2), (1, 1, 0.8), m, None, seg=14, name="puff")
        end = Vector(p) + Vector(d) * rnd.uniform(0.8, 1.2) + Vector((0, rnd.uniform(-0.2, 0.2), rnd.uniform(-0.15, 0.3)))
        C.keys(g, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 4, (1, 1, 0.8)), (st + 18, (1.8, 1.8, 1.4)),
                            (st + 26, (0, 0, 0))])
        C.keys(g, "location", [(st, tuple(p)), (st + 26, tuple(end))])


def needle(h, pairs):
    C.keys(h["needle"], "rotation_euler", [(f, (0, -a, 0)) for f, a in pairs])   # +a = left/green


def lamp_blink(h, f0, f1, every=4):
    inp = h["lamp_mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for i, f in enumerate(range(f0, f1 + every, every)):
        inp.default_value = 30.0 if i % 2 == 0 else 2.0
        inp.keyframe_insert("default_value", frame=f)


# ------------------------------------------------------------ positions ---
DU_G = (-0.85, 0.15, 0.0)     # garage, left of the standing table
OPA_G = (0.95, 0.15, 0.0)
CAR_T = (0.0, 1.2, 0.0)       # TÜV bay, rear towards the camera (tail pipe ~ (-0.55, -1.1))


def garage_pair(n, f_clink=None, f_drink=None):
    E.garage()
    d = du(DU_G, rot_z=R(28))
    o = opa(OPA_G, rot_z=R(-28))
    return d, o


# ------------------------------------------------------------ shots ---
def s01_prost(n):
    """Opa's garage, morning: du and Opa at the standing table, Eierlikör. Clink – and down in one."""
    d, o = garage_pair(n)
    f_op = wn(0.649)
    f_ei = wn(2.01)
    f_dr = wn(2.464)
    gd, ld = glass_in(d, 1, 1, name="gdu")
    go, lo = glass_in(o, 0, 1, name="gopa")
    d.arm(1, [(1, (R(-75), 0, R(-8))), (f_ei - 6, (R(-75), 0, R(-8))), (f_ei, (R(-95), 0, R(-35))),
              (f_ei + 4, (R(-80), 0, R(-10)))])
    o.arm(0, [(1, (R(-75), 0, R(8))), (f_ei - 6, (R(-75), 0, R(8))), (f_ei, (R(-95), 0, R(35))),
              (f_ei + 4, (R(-80), 0, R(10)))])
    glint((0.05, -0.75, 2.0), f_ei)
    drink(d, 1, ld, f_dr + 2, hold=10)
    drink(o, 0, lo, f_dr, hold=8)
    honk(o, f_op, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op, (R(-44), 0, R(4))), (f_op + 10, (R(-50), 0, 0))])
    mouth_open(o, [(1, (1.5, 0.7))])
    mouth_open(d, [(1, (1.5, 0.6))])
    red_face(d, nose=False)
    d.lids_to([(1, 0.25), (f_dr + 14, 0.25), (f_dr + 18, 0.5)])
    d.lids = []
    hiccup(d, n - 8)
    wink(o, f_dr + 16, hold=8)
    cam((0.05, -5.8, 2.35), (0.05, 0.4, 1.75), 30, [(1, (0.05, -6.1, 2.35)), (n, (0.05, -5.3, 2.3))])


def s02_promille(n):
    """'Drei Promille.' – du close-up: eyelids sink, nose turns red, swaying, a hiccup."""
    E.garage()
    d = du(DU_G, rot_z=R(28))
    d.lids_to([(1, 0.3), (6, 0.6)])
    d.lids = []
    red_face(d, f_on=3)
    mouth_open(d, [(1, (1.5, 0.6))])
    for i, f in enumerate(range(1, n + 20, 12)):
        C.key_idx(d.body, "rotation_euler", 1, [(f, R(6) if i % 2 else R(-6))])
    hiccup(d, 12)
    hw = head_world(d)
    c, _ = cam((hw.x + 0.9, hw.y - 4.2, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.6), 32,
               [(1, (hw.x + 0.95, hw.y - 4.4, hw.z + 0.1)), (n, (hw.x + 0.8, hw.y - 3.8, hw.z + 0.05))])
    C.key_idx(c, "rotation_euler", 1, [(1, R(-4)), (n, R(5))])


def s03_tuev(n):
    """The TÜV hall: 'PRÜFSTELLE', the Prüfer waiting in the empty bay, clipboard, tapping his foot."""
    E.tuev_halle(car=False)
    p = pruefer((0.6, 1.4, 0.0), rot_z=R(-10))
    p.arm(1, [(1, (R(-20), 0, 0))])
    for i, f in enumerate(range(1, n + 6, 6)):
        C.key_idx(p.body, "location", 2, [(f, 0.03 if i % 2 else 0.0)])
    cam((0.0, -9.0, 3.2), (0.0, 1.5, 2.6), 26, [(1, (0.0, -9.6, 3.3)), (n, (0.0, -8.6, 3.1))])


def s04_schieben(n):
    """'Fahren geht nicht. Also schiebst du.' – du pushes Opa's orange car into the bay, swaying, red-faced."""
    h = E.tuev_halle(cart=False)
    car = h["car"]["root"]
    y0, y1 = -3.4, CAR_T[1]
    C.keys(car, "location", [(1, (0, y0, 0)), (n, (0, y1, 0))])
    C.set_linear(car)
    d = du((0.0, y0 - 2.9, 0.0))
    drunk(d, n=n, sway=4, hics=(n - 10,))
    C.keys(d.root, "location", [(1, (0.0, y0 - 2.75, 0)), (n, (0.0, y1 - 2.75, 0))])
    C.set_linear(d.root)
    C.keys(d.body, "rotation_euler", [(1, (R(14), 0, 0))])
    for i, f in enumerate(range(1, n + 8, 6)):
        C.key_idx(d.body, "location", 2, [(f, 0.06 if i % 2 else 0.0)])
    d.arm(0, [(1, (R(-95), 0, R(8)))])
    d.arm(1, [(1, (R(-95), 0, R(-8)))])
    mouth_open(d, [(1, (0.8, 1.0))])
    p = pruefer((2.6, 1.6, 0.0), rot_z=R(40))
    p.look([(1, (-20, 0))])
    cam((-6.2, -6.4, 2.6), (0.0, -1.6, 1.3), 26, [(1, (-6.4, -6.8, 2.6)), (n, (-5.4, -5.6, 2.5))])
    tgt_moves([(1, (0.0, -2.6, 1.3)), (n, (0.0, -0.6, 1.3))])


def s05_normal(n):
    """'Du musst normal wirken. Easy.' – du beside the car, stiff as a board but swaying; thumbs up on 'Easy'."""
    E.tuev_halle(cart=False)
    d = du((-0.95, -1.5, 0.0), rot_z=R(15))
    drunk(d, n=n, sway=6, hics=(wn(8.062) + 2,))
    f_no = wn(7.681)
    f_ea = wn(8.648)
    d.arm(0, [(1, (R(-10), 0, R(3)))])
    d.arm(1, [(1, (R(-10), 0, R(-3))), (f_ea - 2, (R(-10), 0, R(-3))), (f_ea + 2, (R(-150), 0, R(-30)))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, 0), (f_no, R(-8))])
    p = pruefer((0.95, -1.2, 0.0), rot_z=R(-30))
    p.look([(1, (0, 0)), (f_no, (-30, 0))])
    p.lids_to([(1, 0.3), (f_ea + 4, 0.55)])
    p.lids = []
    cam((0.0, -7.4, 2.3), (0.0, -1.0, 1.7), 26, [(1, (0.0, -7.7, 2.3)), (n, (0.0, -7.0, 2.25))])


def s06_abgas(n):
    """Prüfer close-up, clipboard up: 'So. Abgasuntersuchung.'"""
    E.tuev_halle(cart=True)
    p = pruefer((1.1, -1.3, 0.0), rot_z=R(-20))
    speak(p, "P1")
    p.arm(0, [(1, (R(-55), 0, R(15))), (10, (R(-85), 0, R(20)))])
    p.lids_to([(1, 0.35)])
    p.lids = []
    hw = head_world(p)
    cam((hw.x - 1.1, hw.y - 3.5, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.5), 34,
        [(1, (hw.x - 1.2, hw.y - 3.7, hw.z + 0.1)), (n, (hw.x - 1.0, hw.y - 3.2, hw.z + 0.1))])


def s07_messgeraet(n):
    """'Er hält das Messgerät an den Auspuff.' – low shot at the tail: the probe goes in, the gauge in the frame."""
    h = E.tuev_halle()
    ex = h["car"]["exhaust"]
    p = pruefer((ex.x + 0.95, ex.y - 0.55, 0.0), rot_z=R(-110), clipboard=False)
    p.arm(0, [(1, (R(-30), 0, R(10))), (wn(10.627), (R(-45), 0, R(10)))])
    p.arm(1, [(1, (R(-30), 0, R(-10))), (wn(10.627), (R(-45), 0, R(-10)))])
    C.key_idx(p.head, "rotation_euler", 0, [(1, 0), (8, R(18))])
    needle(h["cart"], [(1, R(60))])
    cam((ex.x + 0.6, ex.y - 5.2, 1.8), (ex.x - 0.2, ex.y - 0.3, 1.1), 26,
        [(1, (ex.x + 0.6, ex.y - 5.5, 1.85)), (n, (ex.x + 0.55, ex.y - 4.8, 1.75))])


def s08_daneben(n):
    """'Du stehst direkt daneben.' – du sways right up to the tail pipe, leans in, grinning. The gauge waits."""
    h = E.tuev_halle()
    ex = h["car"]["exhaust"]
    d = du((ex.x + 0.75, ex.y - 0.75, 0.0), rot_z=R(35))
    drunk(d, n=n, sway=6)
    C.keys(d.root, "location", [(1, (ex.x + 1.3, ex.y - 1.2, 0)), (n - 10, (ex.x + 0.6, ex.y - 0.75, 0))])
    walk(d, [(1, (ex.x + 1.3, ex.y - 1.2, 0)), (n - 10, (ex.x + 0.6, ex.y - 0.75, 0))], bob=0.05, step=8)
    C.keys(d.body, "rotation_euler", [(n - 14, (0, 0, 0)), (n - 6, (R(20), 0, 0))])
    needle(h["cart"], [(1, R(60))])
    p = pruefer((ex.x + 2.3, ex.y - 0.2, 0.0), rot_z=R(70))
    p.look([(1, (-30, -10))])
    c, _ = cam((ex.x + 1.1, ex.y - 5.8, 1.7), (ex.x + 0.5, ex.y, 1.3), 26,
               [(1, (ex.x + 1.1, ex.y - 6.1, 1.7)), (n, (ex.x + 1.1, ex.y - 5.2, 1.6))])


def s09_nadel(n):
    """Suspense: 'Und atmest aus.' – du breathes out a long boozy cloud over the probe; the needle crawls through
    green and yellow, trembles – and slams into the red. The alarm lamp starts flashing."""
    h = E.tuev_halle()
    ex = h["car"]["exhaust"]
    cart = h["cart"]
    d = du((ex.x + 0.6, ex.y - 0.75, 0.0), rot_z=R(35))
    drunk(d, n=n, sway=3)
    C.keys(d.body, "rotation_euler", [(1, (R(20), 0, 0))])
    f_at = wn(13.016)
    mouth_open(d, [(1, (1.5, 0.55)), (f_at, (0.9, 1.5)), (n, (0.9, 1.6))])
    mp = head_world(d, -0.25, f_at) + Vector((-0.25, -0.55, 0))
    breath(mp, f_at + 1, n - 4, every=3, d=(-1.3, 0.35, 0.1))
    f_red = n - 14
    pairs = [(1, R(60)), (f_at + 2, R(60))]
    a = R(60)
    for k, f in enumerate(range(f_at + 4, f_red, 3)):
        a -= R(6.5)
        pairs.append((f, a + (R(2.5) if k % 2 else R(-2.5))))
    pairs += [(f_red, R(-40)), (f_red + 3, R(-72)), (f_red + 6, R(-62)), (f_red + 9, R(-68)), (n, R(-66))]
    needle(cart, pairs)
    lamp_blink(cart, f_red, n + 4, every=3)
    g = cart["root"]
    gp = g.matrix_world @ Vector((0, -0.12, 1.75))
    c, _ = cam((gp.x + 0.6, gp.y - 2.4, gp.z + 0.05), (gp.x + 0.05, gp.y, gp.z + 0.05), 40,
               [(1, (gp.x + 0.8, gp.y - 2.9, gp.z + 0.1)), (f_red, (gp.x + 0.6, gp.y - 2.2, gp.z + 0.05)),
                (n, (gp.x + 0.5, gp.y - 1.8, gp.z + 0.05))])
    C.key_idx(c, "rotation_euler", 1, [(1, R(0)), (f_red, R(-5)), (n, R(-8))])
    C.shake(c, f_red, n, amp=0.02, seed=3)


def s10_betrunken(n):
    """Prüfer, aghast: 'Drei Promille?!' – glasses jump. 'Ihr Auto ist betrunken!' – points at the car."""
    h = E.tuev_halle()
    lamp_blink(h["cart"], 1, n + 4, every=4)
    needle(h["cart"], [(1, R(-66))])
    p = pruefer((1.4, -1.6, 0.0), rot_z=R(-25))
    speak(p, "P2")
    f_pr = word_f("pruefer", 2.757)
    f_au = word_f("pruefer", 4.06)
    p.lids_to([(1, 0.0)])
    p.lids = []
    p.pupil_size([(1, 1.0), (f_pr, 0.55)])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_pr, b.location[2] + 0.14)])
    C.key_idx(p.body, "location", 2, [(f_pr - 1, 0.0), (f_pr + 2, 0.12), (f_pr + 5, 0.0)])
    p.arm(1, [(1, (R(-20), 0, 0)), (f_au - 3, (R(-20), 0, 0)), (f_au, (R(-95), 0, R(40)))])
    p.look([(1, (0, 0)), (f_au, (25, 0))])
    hw = head_world(p)
    c, _ = cam((hw.x - 1.6, hw.y - 4.2, hw.z - 0.1), (hw.x - 0.4, hw.y, hw.z - 0.6), 30,
               [(1, (hw.x - 1.6, hw.y - 4.4, hw.z - 0.1)), (n, (hw.x - 1.4, hw.y - 3.8, hw.z - 0.1))])
    C.shake(c, f_pr, f_pr + 10, amp=0.03, seed=2)


def s11_stempel(n):
    """'Durchgefallen!' – the Prüfer heaves a giant stamp high over his clipboard… and it hangs there. du cowers."""
    E.tuev_halle()
    p = pruefer((1.2, -1.0, 0.0), rot_z=R(-25))
    speak(p, "P3", 1.2)
    p.arm(1, [(1, (R(-60), 0, R(-10))), (4, (R(-155), 0, R(20)))])
    for f in range(8, n + 4, 4):
        p.arm(1, [(f, (R(-155 + (3 if (f // 4) % 2 else 0)), 0, R(20)))])
    st = stamp_in(p, 1, 6)
    p.lids_to([(1, 0.1)])
    p.lids = []
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.06)])
    d = du((-0.9, -2.0, 0.0), rot_z=R(30))
    drunk(d, n=n, sway=2)
    mouth_open(d, [(1, (0.9, 1.4))])
    d.sweat(2)
    shake_body(d, 4, n, amp=2, period=2)
    c, _ = cam((-0.1, -5.6, 1.1), (0.7, -1.0, 2.6), 26, [(1, (-0.1, -5.8, 1.1)), (n, (0.0, -5.0, 1.15))])


def s12_chat(n):
    """du types with drunk thumbs (chat comes in post), sweating, swaying."""
    E.tuev_halle()
    d = du((-1.3, -2.0, 0.0), rot_z=R(30))
    drunk(d, n=n, sway=4)
    d.sweat(2)
    d.arm(0, [(1, (R(-80), 0, R(25)))])
    d.arm(1, [(1, (R(-78), 0, R(-25)))])
    hp = hand_world(d, 0, 1)
    ph = C.phone(tuple(hp + Vector((0.15, -0.15, 0.1))))
    attach(ph, d.arms[0], 1)
    for f in range(1, n + 4, 2):
        d.arm(1, [(f, (R(-78 + (8 if f % 4 else 0)), 0, R(-25)))])
    hw = head_world(d)
    cam((hw.x - 1.1, hw.y - 2.9, hw.z + 0.3), (hw.x, hw.y, hw.z - 0.75), 32,
        [(1, (hw.x - 1.2, hw.y - 3.1, hw.z + 0.3)), (n, (hw.x - 1.0, hw.y - 2.7, hw.z + 0.25))])


LYING = (R(-90), 0, R(90))   # on his back, head towards -x, face up


def s13_regelt(n):
    """Under the car, by phone light: Opa lies on his creeper (wrench on his chest) and reads the chat. On it."""
    C.world_color((0.12, 0.12, 0.15), 0.2)
    S.plane((0, 0, 0), (12, 12), C.clay("hallfloor", (0.55, 0.57, 0.6), rough=0.35, bump=0.05))
    for sx in (-1.6, 1.6):
        C.cyl((sx, 1.3, 0.42), 0.42, 0.34, C.clay("tire", (0.07, 0.07, 0.07), bump=0.05), rot=(0, R(90), 0))
    E.creeper((0.0, 0.0, 0.0), name="rb13").rotation_euler[2] = R(90)
    o = opa((1.3, 0.0, 0.55), rollator=False, rot_z=0.0)
    o.root.rotation_euler = LYING
    o.arm(1, [(1, (R(-80), 0, R(-20)))])
    hp = hand_world(o, 1, 1)
    ph = C.phone(tuple(hp + Vector((0.0, 0.0, -0.1))))
    attach(ph, o.arms[1], 1)
    S.point_light(tuple(hp + Vector((0, -0.3, -0.3))), 50, (0.7, 0.85, 1.0), 0.15)
    S.area_light((0, -5, 1.2), (0, 0, 0.6), 160, (1.0, 0.8, 0.6), 2)
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (10, b.location[2] - 0.06)])
    mouth_open(o, [(1, (1, 1)), (10, (1.5, 0.5))])
    hw = head_world(o)
    c, _ = cam((hw.x + 0.9, hw.y, hw.z + 3.2), (hw.x + 0.3, hw.y, hw.z), 30,
               [(1, (hw.x + 0.95, hw.y, hw.z + 3.4)), (n, (hw.x + 0.8, hw.y, hw.z + 2.9))])


def s14_rollbrett(n):
    """'Plötzlich rollt was unterm Auto raus.' – Opa shoots out from under the car on his creeper, spinning. 'Opa
    Heinz.' – wrench up, glint. 'Auf dem Rollbrett.' – he snaps upright on the board. The Prüfer freezes mid-stamp."""
    h = E.tuev_halle(car_rot=R(90), cart=False)
    f_ro = wn(16.928)
    f_op = wn(18.297)
    f_rb = wn(19.641)
    y_in, y_out = 1.2, -1.4
    rb = E.creeper((0, 0, 0), name="rb14")
    C.keys(rb, "location", [(1, (0.0, y_in, 0)), (f_ro, (0.0, y_in, 0)), (f_ro + 12, (-0.2, y_out, 0))])
    C.keys(rb, "rotation_euler", [(1, (0, 0, R(90))), (f_ro, (0, 0, R(90))), (f_ro + 12, (0, 0, R(90 + 360)))])
    o = opa((0, 0, 0), rollator=False)
    o.root.parent = rb
    o.root.location = (0.0, 0.85, 0.55)
    o.root.rotation_euler = (R(-90), 0, R(180))   # relative to the board: head along the board, face up
    w = wrench_in(o, 0, 1)
    o.arm(0, [(1, (R(-20), 0, 0)), (f_op - 2, (R(-20), 0, 0)), (f_op + 2, (R(-170), 0, R(10)))])
    glint(hand_world(o, 0, f_op + 4) + Vector((0, -0.3, 0.2)), f_op + 4)
    # snap upright on the board
    C.keys(o.root, "rotation_euler", [(f_rb - 3, (R(-90), 0, R(180))), (f_rb + 2, (R(8), 0, R(30))),
                                      (f_rb + 5, (0, 0, 0))])
    C.keys(o.root, "location", [(f_rb - 3, (0.0, 0.85, 0.55)), (f_rb + 2, (0.0, 0.0, 0.2)), (f_rb + 5, (0.0, 0.0, 0.17))])
    C.keys(rb, "rotation_euler", [(f_rb - 3, (0, 0, R(450))), (f_rb + 2, (0, 0, R(360)))])
    mouth_open(o, [(1, (1.5, 0.7))])
    wink(o, f_rb + 10, hold=8)
    p = pruefer((2.3, -1.3, 0.0), rot_z=R(-60), clipboard=False)
    p.arm(1, [(1, (R(-155), 0, R(20)))])
    st = stamp_in(p, 1, 1)
    p.lids_to([(1, 0.1), (f_ro + 4, 0.0)])
    p.lids = []
    p.look([(1, (0, 0)), (f_ro + 6, (40, 10))])
    mouth_open(p, [(1, (1.2, 0.5)), (f_ro + 6, (0.9, 1.6))])
    d = du((-2.4, -1.6, 0.0), rot_z=R(40))
    drunk(d, n=n, sway=4)
    d.look([(1, (0, 0)), (f_ro + 6, (-40, 10))])
    cam((0.0, -6.8, 2.3), (0.0, -0.6, 1.2), 26, [(1, (0.0, -7.0, 2.4)), (n, (0.0, -6.2, 2.2))])
    tgt_moves([(1, (0.0, -0.4, 1.0)), (f_ro + 12, (0.0, -1.0, 1.0)), (n, (0.0, -1.2, 1.4))])


def s15_wer(n):
    """Prüfer, stamp still up, eyes narrowed: 'Und wer sind Sie?'"""
    E.tuev_halle(car_rot=R(90), cart=False)
    p = pruefer((2.3, -1.3, 0.0), rot_z=R(-60), clipboard=False)
    speak(p, "P4")
    p.lids_to([(1, 0.55)])
    p.lids = []
    p.look([(1, (-15, -8))])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    hw = head_world(p)
    cam((hw.x - 1.7, hw.y - 3.0, hw.z + 0.2), (hw.x, hw.y, hw.z - 0.35), 32,
        [(1, (hw.x - 1.8, hw.y - 3.2, hw.z + 0.2)), (n, (hw.x - 1.5, hw.y - 2.7, hw.z + 0.15))])


def s16_mechaniker(n):
    """Hero shot, low angle: 'Ich bin der Mechaniker.' – wrench on the shoulder. 'Seit 1971.' – honk, wink."""
    E.tuev_halle(car_rot=R(90), cart=False)
    o = opa((-0.2, -1.4, 0.0), rot_z=R(15))
    speak(o, "O1")
    speak(o, "O2")
    f_me = word_f("opa", 0.768)
    f_19 = word_f("opa", 2.041)
    w = wrench_in(o, 0, 1)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_me - 4, (R(-50), 0, 0)), (f_me + 2, (R(-150), 0, R(25)))])
    glint(hand_world(o, 0, f_me + 4) + Vector((0.1, -0.3, 0.35)), f_me + 4)
    at_origin(o, lambda: C.sphere((0.4, -0.5, o.bz + 1.42), 0.09, (1, 0.3, 0.6), C.clay("oil", (0.12, 0.1, 0.1), bump=0),
                                  o.head, name="oilspot"))
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (f_me, R(-10))])
    o.lids_to([(1, 0.35), (f_19 + 4, 0.1)])
    o.lids = []
    wink(o, f_19 + 14, hold=8)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_19 - 2, (R(-50), 0, 0)), (f_19 + 3, (R(-44), 0, R(4))), (f_19 + 10, (R(-50), 0, 0))])
    honk(o, f_19 + 3, 1)
    hw = head_world(o)
    cam((hw.x + 1.1, hw.y - 3.7, hw.z - 0.9), (hw.x + 0.3, hw.y, hw.z - 0.4), 28,
        [(1, (hw.x + 1.1, hw.y - 3.9, hw.z - 0.9)), (n, (hw.x + 0.9, hw.y - 3.2, hw.z - 0.7))])


def s17_eierlikoer(n):
    """Opa produces a little glass of Eierlikör and holds it out to the Prüfer (his shoulder in the foreground)."""
    E.tuev_halle(car_rot=R(90), cart=False)
    o = opa((-0.2, -0.6, 0.0), rot_z=R(10))
    speak(o, "O3", 1.1)
    g, _ = glass_in(o, 0, 1, name="gopa")
    C.keys(g, "scale", [(1, (0, 0, 0)), (3, (1.3, 1.3, 1.3)), (6, (1, 1, 1))])
    o.arm(0, [(1, (R(-50), 0, 0)), (4, (R(-95), 0, R(20)))])
    E.bottle(tuple(hand_world(o, 1, 1) + Vector((0, -0.1, 0.0))), 0.8)
    o.lids_to([(1, 0.2)])
    o.lids = []
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (6, R(-10))])
    cam((0.5, -5.0, 2.3), (-0.2, -0.6, 1.9), 34, [(1, (0.5, -5.2, 2.3)), (n, (0.45, -4.6, 2.25))])


def s18_nagut(n):
    """'Na gut.' – the Prüfer sighs, shoulders drop, takes the glass. 'Einen.' – down in one; his nose glows red."""
    E.tuev_halle(car_rot=R(90), cart=False)
    p = pruefer((1.0, -1.2, 0.0), rot_z=R(-25), clipboard=False)
    speak(p, "P5")
    f_ei = word_f("pruefer", 9.762)
    p.lids_to([(1, 0.35), (6, 0.6)])
    p.lids = []
    C.key_idx(p.body, "location", 2, [(1, 0.0), (6, -0.06)])
    g, liq = glass_in(p, 1, 1, name="gpr")
    C.keys(g, "scale", [(1, (0, 0, 0)), (12, (0, 0, 0)), (15, (1.2, 1.2, 1.2)), (17, (1, 1, 1))])
    p.arm(1, [(1, (R(-20), 0, 0)), (12, (R(-80), 0, R(-10)))])
    drink(p, 1, liq, f_ei + 2, hold=8)
    red_face(p, f_on=f_ei + 12)
    hw = head_world(p)
    cam((hw.x - 1.0, hw.y - 3.6, hw.z + 0.0), (hw.x, hw.y, hw.z - 0.55), 32,
        [(1, (hw.x - 1.1, hw.y - 3.8, hw.z + 0.0)), (n, (hw.x - 0.9, hw.y - 3.3, hw.z + 0.0))])


def s19_plakette(n):
    """'Zwei Stunden später. Das Auto hat Plakette.' – all three red-faced behind the car; the sticker pops onto the
    rear plate with a glint, the camera punches in, confetti."""
    h = E.tuev_halle(cart=False)
    pk = h["car"]["plakette"]
    f_pl = wn(22.257)
    C.keys(pk, "scale", [(1, (0, 0, 0)), (f_pl - 1, (0, 0, 0)), (f_pl + 2, (2.4, 2.4, 2.4)), (f_pl + 5, (1.6, 1.6, 1.6))])
    pw = pk.matrix_world.translation
    glint(pw + Vector((0.05, -0.2, 0.1)), f_pl + 2)
    o = opa((1.45, -1.6, 0.0), rot_z=R(-15))
    p = pruefer((-1.45, -1.5, 0.0), rot_z=R(15), clipboard=False)
    d = du((-2.5, -0.3, 0.0), rot_z=R(25))
    for c in (p, d):
        drunk(c, n=n, sway=5, lids=0.5)
    red_face(o, nose=False)
    for c in (o, p, d):
        mouth_open(c, [(1, (1.6, 1.0))])
    for c, side in ((p, 1), (d, 1)):
        c.arm(side, [(1, (R(-20), 0, 0)), (f_pl + 2, (R(-165), 0, R(-15)))])
    o.arm(0, [(1, (R(-50), 0, 0)), (f_pl + 2, (R(-165), 0, R(15)))])
    honk(o, f_pl + 4, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_pl + 4, (R(-44), 0, R(4))), (f_pl + 14, (R(-50), 0, 0))])
    for c in (o, p, d):
        bounce(c, f_pl, n + 4, 5, 0.08)
    C.confetti((0.0, -1.2, 3.6), n=70, f0=f_pl + 2, f1=n + 10, seed=5, spread=2.5)
    cam((0.0, -6.6, 1.9), (0.0, -0.6, 1.1), 22,
        [(1, (0.0, -6.8, 1.9)), (f_pl - 1, (0.0, -6.5, 1.85)), (f_pl + 3, (-0.05, -3.4, 1.2)), (n, (-0.05, -3.2, 1.2))])
    tgt_moves([(1, (0.0, -0.6, 1.2)), (f_pl - 1, (0.0, -0.6, 1.2)), (f_pl + 3, (pw.x, pw.y, pw.z + 0.15)),
               (n, (pw.x, pw.y, pw.z + 0.15))])


def s20_morgen(n):
    """Callback – Opa's garage, next morning: Opa, du and the Prüfer (red nose) at the standing table. Clink, down in
    one. Opa turns to the camera: wink, honk."""
    E.garage()
    d = du((-1.45, 0.2, 0.0), rot_z=R(30))
    o = opa((1.45, 0.0, 0.0), rot_z=R(-30))
    p = pruefer((0.0, 1.35, 0.0), clipboard=False)
    red_face(p)
    red_face(d, nose=False)
    f_end = seg_f("END")
    f_cl = wn(23.59)
    f_dr = wn(24.471)
    gd, ld = glass_in(d, 1, 1, name="gdu")
    go, lo = glass_in(o, 0, 1, name="gopa")
    gp, lp = glass_in(p, 1, 1, name="gpr")
    d.arm(1, [(1, (R(-75), 0, R(-8))), (f_cl - 6, (R(-75), 0, R(-8))), (f_cl, (R(-100), 0, R(-35))), (f_cl + 4, (R(-80), 0, R(-10)))])
    o.arm(0, [(1, (R(-75), 0, R(8))), (f_cl - 6, (R(-75), 0, R(8))), (f_cl, (R(-100), 0, R(35))), (f_cl + 4, (R(-80), 0, R(10)))])
    p.arm(1, [(1, (R(-75), 0, R(-8))), (f_cl - 6, (R(-75), 0, R(-8))), (f_cl, (R(-110), 0, R(10))), (f_cl + 4, (R(-80), 0, R(-8)))])
    glint((0.0, -0.4, 2.1), f_cl)
    drink(d, 1, ld, f_dr + 2, hold=10)
    drink(o, 0, lo, f_dr, hold=8)
    drink(p, 1, lp, f_dr + 4, hold=10)
    for c in (d, p):
        c.lids_to([(1, 0.45)])
        c.lids = []
    for c in (d, o, p):
        mouth_open(c, [(1, (1.6, 0.8))])
    hiccup(p, f_dr + 24)
    hiccup(d, f_dr + 34)
    C.keys(o.root, "rotation_euler", [(f_end - 8, (0, 0, R(-30))), (f_end - 2, (0, 0, R(0)))])
    wink(o, f_end + 2, hold=12)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_end + 6, (R(-44), 0, R(4))), (f_end + 18, (R(-50), 0, 0))])
    honk(o, f_end + 8, 2)
    cam((0.0, -6.4, 2.4), (0.0, 0.4, 1.8), 28, [(1, (0.0, -6.8, 2.45)), (f_end - 10, (0.2, -5.6, 2.35)),
                                                (n, (0.6, -4.6, 2.3))])
    tgt_moves([(1, (0.0, 0.4, 1.8)), (f_end - 10, (0.2, 0.3, 1.85)), (n, (0.9, -0.1, 2.0))])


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
        if ob.name.startswith(("puff", "redcheek", "oilspot", "stamperl", "gdu", "gopa", "gpr", "glint")) \
                and "hull" in ob.modifiers:
            ob.modifiers.remove(ob.modifiers["hull"])
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
