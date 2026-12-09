"""EP11 'Wenn du auf Speed bist und ins Altersheim musst' – shot builder (Blender, clay look, 24 fps).

EP01 style. Usage: python shots_ep11.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du (on speed: wide eyes, huge pupils, clenched grin, sweat,
vibrating, bouncing legs), Opa Heinz (takes it with du in his room; later races down the Treppenlift with racing
goggles, 'Ich wohne hier. Seit 1971.'), the Heimleiterin (light-blue tunic, glasses, bun), three seated seniors.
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
import sets_ep11 as E  # noqa: E402
import timeline_ep11 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, mouth_open, plain_lids, setup_render)
from shots_ep05 import glint  # noqa: E402
from shots_ep06 import at_origin  # noqa: E402
from shots_ep07 import bounce  # noqa: E402
from sets_ep04 import horn  # noqa: E402
from sets_ep07 import heart  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep11-altersheim", "audio")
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


def wh(t):
    return word_f("heimleiterin", t)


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
TUNIC = (0.45, 0.72, 0.92)


def heimleiterin(loc=(2.6, 0.2, 0.0), **k):
    """Heimleiterin: light-blue tunic, white trousers, glasses, auburn bun, name badge."""
    k.setdefault("lids", 0.3)
    k.setdefault("rot_z", R(-70))
    h = Char("heim", loc, skin=(0.95, 0.78, 0.68), top=TUNIC, pants=(0.96, 0.96, 0.97), shoes=(0.98, 0.98, 0.98),
             hair='bun', hair_col=(0.55, 0.3, 0.2), glasses=True, pupils=0.09, iris=(0.35, 0.5, 0.3),
             outfit='cardigan', seed=111, **k)

    def build():
        C.box((0.3, -0.62, h.bz + 0.85), (0.22, 0.02, 0.1), C.clay("badge", (0.98, 0.98, 0.98), bump=0), h.body, 0.01)
        C.box((0.3, -0.635, h.bz + 0.85), (0.16, 0.01, 0.025), C.clay("badgered", (0.85, 0.2, 0.25), bump=0), h.body, 0)
    at_origin(h, build)
    return h


SENIORS = [
    dict(name="oma1", hair='bun', hair_col=(0.93, 0.93, 0.93), top=(0.95, 0.55, 0.7), glasses=True, seed=121),
    dict(name="herr1", hair='old', hair_col=(0.9, 0.9, 0.9), top=(0.55, 0.42, 0.3), glasses=False, seed=122,
         mustache=(0.9, 0.9, 0.9)),
    dict(name="oma2", hair='bun', hair_col=(0.85, 0.82, 0.95), top=(0.55, 0.75, 0.55), glasses=True, seed=123),
]
SENIOR_CHAIRS = [E.CHAIRS[0], E.CHAIRS[1], E.CHAIRS[3]]
DU_CHAIR = E.CHAIRS[2]


def seniors(seated=True):
    out = []
    for spec, (x, y) in zip(SENIORS, SENIOR_CHAIRS):
        spec = dict(spec)
        name = spec.pop("name")
        out.append(Char(name, (x, y, 0.1 if seated else 0.0), skin=(0.92, 0.74, 0.62), pants=(0.4, 0.38, 0.42),
                        shoes=(0.3, 0.22, 0.18), outfit='cardigan', pupils=0.085, lids=0.4, seated=seated,
                        belly=1.05, **spec))
    return out


def speed_face(c, f0=1, n=100, jitter=True):
    """Speed: lids wide, huge pupils, brows up, clenched grin, sweat, vibrating body."""
    c.lids_to([(f0, 0.0)])
    c.lids = []
    c.pupil_size([(f0, 1.9)])
    mouth_open(c, [(f0, (1.9, 0.42))])
    for b in c.brows:
        C.key_idx(b, "location", 2, [(f0, b.location[2] + 0.08)])
    c.sweat(2)
    if jitter:
        shake_body(c, f0, n, amp=2, period=2)


def speed_pop(c, f, n):
    """Eyes snap open at frame f (pupils balloon, grin locks)."""
    c.lids_to([(1, 0.25), (f - 1, 0.25), (f + 1, 0.0)])
    c.lids = []
    c.pupil_size([(1, 1.0), (f - 1, 1.0), (f + 2, 2.0)])
    mouth_open(c, [(1, (1.4, 0.7)), (f - 1, (1.4, 0.7)), (f + 2, (1.9, 0.42))])
    for b in c.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f - 1, b.location[2]), (f + 2, b.location[2] + 0.1)])
    shake_body(c, f, n + 4, amp=2, period=2)


def leg_bounce(c, f0, f1, period=2, h=0.05):
    for i, f in enumerate(range(f0, f1 + period, period)):
        C.key_idx(c.body, "location", 2, [(f, h if i % 2 else 0.0)])


def goggles_on(c, f_on=None):
    objs = []
    at_origin(c, lambda: objs.extend(E.goggles(c.head, head_world(c), name=c.name + "_goggles")))
    if f_on:
        for o in objs:
            C.keys(o, "scale", [(1, (0, 0, 0)), (f_on - 1, (0, 0, 0)), (f_on + 2, (1.2, 1.2, 1.2)), (f_on + 4, (1, 1, 1))])
    return objs


def with_rollator(c):
    rol = C.rollator((0, 0, 0))
    rol.parent = c.root
    rol.location = (0, -0.7, 0)
    c.arm(0, [(1, (R(-50), 0, 0))])
    c.arm(1, [(1, (R(-50), 0, 0))])
    return rol


def needle(h, pairs):
    C.keys(h["needle"], "rotation_euler", [(f, (0, -a, 0)) for f, a in pairs])   # +a = left/green


def lamp_blink(h, f0, f1, every=4):
    inp = h["lamp_mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for i, f in enumerate(range(f0, f1 + every, every)):
        inp.default_value = 30.0 if i % 2 == 0 else 2.0
        inp.keyframe_insert("default_value", frame=f)


def sit_du(n, speed=True, rot=0.0):
    x, y = DU_CHAIR
    d = du((x, y, 0.1), seated=True, rot_z=rot)
    if speed:
        speed_face(d, n=n)
    return d


# ------------------------------------------------------------ shots ---
def s01_speed(n):
    """Opa's room: du and Opa at the little table with the bag. A fingertip each – and the eyes snap open."""
    E.zimmer()
    d = du((-0.85, 0.15, 0.0), rot_z=R(28))
    o = opa((0.95, 0.15, 0.0), rot_z=R(-28))
    f_op = wn(0.645)
    f_sp = wn(1.138)
    d.arm(1, [(1, (R(-20), 0, 0)), (4, (R(-55), 0, R(-35))), (10, (R(-55), 0, R(-35))), (16, (R(-150), 0, R(-38))),
              (22, (R(-150), 0, R(-38))), (27, (R(-30), 0, 0))])
    o.arm(0, [(1, (R(-50), 0, 0)), (6, (R(-55), 0, R(35))), (12, (R(-55), 0, R(35))), (18, (R(-150), 0, R(38))),
              (24, (R(-150), 0, R(38))), (29, (R(-50), 0, 0))])
    speed_pop(d, f_sp, n)
    speed_pop(o, f_sp + 2, n)
    honk(o, f_op, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op, (R(-44), 0, R(4))), (f_op + 10, (R(-50), 0, 0))])
    cam((0.05, -5.8, 2.35), (0.05, 0.4, 1.75), 30, [(1, (0.05, -6.1, 2.35)), (n, (0.05, -5.0, 2.3))])


def s02_puls(n):
    """'Zweihundert Puls.' – du close-up: a heart hammers out of his chest, the whole body vibrates."""
    E.zimmer()
    d = du((-0.85, 0.15, 0.0), rot_z=R(28))
    speed_face(d, n=n)
    hp = head_world(d) + Vector((0.15, -0.75, -1.25))
    hrt = heart(tuple(hp), 1.5, (1.0, 0.15, 0.25), glow=2.0)
    for i, f in enumerate(range(1, n + 6, 3)):
        C.keys(hrt, "scale", [(f, (1.35, 1.35, 1.35) if i % 2 else (0.9, 0.9, 0.9))])
    hw = head_world(d)
    c, _ = cam((hw.x + 0.9, hw.y - 4.4, hw.z - 0.2), (hw.x, hw.y, hw.z - 0.75), 32,
               [(1, (hw.x + 0.95, hw.y - 4.6, hw.z - 0.2)), (n, (hw.x + 0.8, hw.y - 4.0, hw.z - 0.25))])
    C.shake(c, 1, n, amp=0.015, seed=4)


def s03_saal(n):
    """The common room: 'SENIORENNACHMITTAG', seniors dozing in a row, the Heimleiterin. du among them, vibrating."""
    E.saal()
    sen = seniors()
    d = sit_du(n)
    leg_bounce(d, 1, n)
    h = heimleiterin()
    for i, c in enumerate(sen):
        c.lids_to([(1, 0.55)])
        c.lids = []
        C.key_idx(c.head, "rotation_euler", 1, [(1, R(6 if i % 2 else -6))])
    cam((0.3, -8.6, 3.2), (0.0, 1.2, 1.8), 26, [(1, (0.3, -9.0, 3.3)), (n, (0.2, -8.2, 3.1))])


def s04_normal(n):
    """'Du musst normal wirken. Easy.' – du sits ramrod straight, legs drumming, grin; thumbs up. Seniors stare."""
    E.saal(stairs=False)
    sen = seniors()
    d = sit_du(n)
    leg_bounce(d, 1, n)
    f_no = wn(5.838)
    f_ea = wn(6.726)
    d.arm(0, [(1, (R(-10), 0, R(3)))])
    d.arm(1, [(1, (R(-10), 0, R(-3))), (f_ea - 2, (R(-10), 0, R(-3))), (f_ea + 2, (R(-150), 0, R(-30)))])
    for c in (sen[1], sen[2]):
        c.look([(1, (0, 0)), (f_no, (30 if c is sen[1] else -30, 0))])
        c.lids_to([(1, 0.4), (f_no, 0.1)])
        c.lids = []
    cam((0.0, -5.8, 2.2), (0.0, 1.0, 1.45), 28, [(1, (0.0, -6.1, 2.2)), (n, (0.0, -5.4, 2.15))])


def s05_gym(n):
    """Heimleiterin, beaming, very slowly lifts both arms: 'Wir machen jetzt Sitzgymnastik. Ganz langsam.'"""
    E.saal(stairs=False)
    h = heimleiterin((2.2, 0.0, 0.0), rot_z=R(-40))
    speak(h, "H1")
    h.arm(0, [(1, (R(-20), 0, R(8))), (n, (R(-150), 0, R(20)))])
    h.arm(1, [(1, (R(-20), 0, R(-8))), (n, (R(-150), 0, R(-20)))])
    h.lids_to([(1, 0.45)])
    h.lids = []
    hw = head_world(h)
    cam((hw.x - 1.4, hw.y - 4.0, hw.z - 0.1), (hw.x - 0.1, hw.y, hw.z - 0.7), 30,
        [(1, (hw.x - 1.5, hw.y - 4.2, hw.z - 0.1)), (n, (hw.x - 1.3, hw.y - 3.7, hw.z - 0.1))])


def s06_hampel(n):
    """'Du machst dreihundert Hampelmänner.' – du jumps like a jackhammer in front of the row; the seniors lift
    their arms in slow motion."""
    E.saal(stairs=False)
    sen = seniors()
    d = du((0.0, -0.4, 0.0))
    speed_face(d, n=n, jitter=False)
    for i, f in enumerate(range(1, n + 4, 2)):
        up = i % 2
        d.arm(0, [(f, (R(-10), 0, R(-150 if up else -15)))])
        d.arm(1, [(f, (R(-10), 0, R(150 if up else 15)))])
        C.key_idx(d.body, "location", 2, [(f, 0.18 if up else 0.0)])
    for c in sen:
        c.arm(0, [(1, (R(-20), 0, 0)), (n, (R(-80), 0, 0))])
        c.arm(1, [(1, (R(-20), 0, 0)), (n, (R(-80), 0, 0))])
    cam((0.0, -6.8, 2.4), (0.0, 0.4, 1.6), 26, [(1, (0.0, -7.1, 2.4)), (n, (0.0, -6.3, 2.35))])


def s07_blutdruck(n):
    """'Zeit fürs Blutdruckmessen.' – the Heimleiterin steps up to du's chair, pump bulb raised."""
    E.saal(stairs=False)
    d = sit_du(n)
    leg_bounce(d, 1, n)
    h = heimleiterin((1.9, 0.3, 0.0), rot_z=R(-60))
    speak(h, "H2")
    walk(h, [(1, (2.4, 0.1, 0)), (16, (1.6, 0.5, 0))], bob=0.04, step=8)
    hp = hand_world(h, 1, 18)
    b = E.bulb(tuple(hp + Vector((0, -0.1, 0.15))))
    h.arm(1, [(1, (R(-20), 0, 0)), (18, (R(-110), 0, R(-15)))])
    attach(b, h.arms[1], 18)
    cam((0.9, -5.6, 2.3), (0.9, 0.8, 1.7), 28, [(1, (0.9, -5.9, 2.3)), (n, (0.9, -5.2, 2.25))])


def s08_pumpt(n):
    """'Sie pumpt.' – the cuff on du's arm, the bulb squeezed hard; du grins, vibrating."""
    E.saal(stairs=False)
    d = sit_du(n)
    d.arm(1, [(1, (R(-25), 0, R(-25)))])
    hp = hand_world(d, 1, 1)
    sh = (hp + head_world(d) - Vector((0, 0, 1.0))) * 0.5
    cuff = E.bp_cuff(tuple(hand_world(d, 1, 1) * 0.35 + sh * 0.65 + Vector((0, 0, 0.1))))
    attach(cuff, d.arms[1], 1)
    h = heimleiterin((1.6, 0.5, 0.0), rot_z=R(-60))
    h.arm(1, [(1, (R(-110), 0, R(-15)))])
    hb = hand_world(h, 1, 1)
    b = E.bulb(tuple(hb + Vector((0, -0.1, 0.15))))
    attach(b, h.arms[1], 1)
    for i, f in enumerate(range(1, n + 6, 4)):
        C.keys(b, "scale", [(f, (1.0, 1.0, 1.0)), (f + 2, (1.3, 1.3, 0.7))])
    mouth_open(h, [(1, (1.2, 0.5))])
    cam((1.5, -3.6, 2.1), (0.6, 1.0, 1.5), 30, [(1, (1.6, -3.8, 2.1)), (n, (1.4, -3.3, 2.05))])


def s09_nadel(n):
    """Suspense: 'Die Nadel dreht durch.' – close on the gauge: the needle creeps into the red, trembles… then spins
    round and round, faster and faster. The alarm lamp flashes."""
    h = E.saal(stairs=False)
    cart = h["cart"]
    f_na = wn(10.15)
    f_red = f_na + 16
    pairs = [(1, R(60)), (f_na - 2, R(60))]
    a = R(60)
    for k, f in enumerate(range(f_na, f_red, 2)):
        a -= R(14)
        pairs.append((f, a + (R(3) if k % 2 else R(-3))))
    spin = a
    step = R(40)
    for f in range(f_red, n + 6, 2):
        spin -= step
        step = min(R(150), step * 1.18)
        pairs.append((f, spin))
    needle(cart, pairs)
    C.set_linear(cart["needle"])
    lamp_blink(cart, f_red, n + 4, every=3)
    g = cart["root"]
    gp = g.matrix_world @ Vector((0, -0.12, 1.75))
    c, _ = cam((gp.x + 0.5, gp.y - 2.6, gp.z + 0.05), (gp.x + 0.05, gp.y, gp.z + 0.05), 40,
               [(1, (gp.x + 0.7, gp.y - 3.0, gp.z + 0.1)), (f_red, (gp.x + 0.5, gp.y - 2.2, gp.z + 0.05)),
                (n, (gp.x + 0.45, gp.y - 1.9, gp.z + 0.05))])
    C.key_idx(c, "rotation_euler", 1, [(1, R(0)), (f_red, R(-5)), (n, R(-9))])
    C.shake(c, f_red, n, amp=0.02, seed=3)


def s10_280(n):
    """Heimleiterin, glasses jumping: 'Zweihundertachtzig?!'"""
    h0 = E.saal(stairs=False)
    lamp_blink(h0["cart"], 1, n + 4, every=4)
    h = heimleiterin((1.6, 0.0, 0.0), rot_z=R(-45))
    speak(h, "H3")
    h.lids_to([(1, 0.0)])
    h.lids = []
    h.pupil_size([(1, 1.0), (4, 0.55)])
    for b in h.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (4, b.location[2] + 0.14)])
    C.key_idx(h.body, "location", 2, [(2, 0.0), (5, 0.14), (8, 0.0)])
    h.arm(0, [(1, (R(-20), 0, 0)), (5, (R(-120), 0, R(30)))])
    h.arm(1, [(1, (R(-20), 0, 0)), (5, (R(-120), 0, R(-30)))])
    hw = head_world(h)
    c, _ = cam((hw.x - 1.3, hw.y - 3.6, hw.z), (hw.x, hw.y, hw.z - 0.55), 32,
               [(1, (hw.x - 1.3, hw.y - 3.8, hw.z)), (n, (hw.x - 1.1, hw.y - 3.2, hw.z))])
    C.shake(c, 3, 14, amp=0.03, seed=2)


def s11_notruf(n):
    """'Ich rufe den Notarzt!' – she lunges to the wall; her finger creeps towards the big red NOTRUF button…
    and hangs there, trembling."""
    h0 = E.saal(stairs=False)
    btn = h0["notruf"]
    h = heimleiterin((3.0, 2.3, 0.0), rot_z=R(160))
    speak(h, "H4")
    walk(h, [(1, (2.2, 1.2, 0)), (12, (3.0, 2.3, 0))], bob=0.05, step=6)
    h.arm(1, [(1, (R(-20), 0, 0)), (12, (R(-75), 0, R(-10))), (n - 14, (R(-88), 0, R(-14)))])
    for f in range(n - 14, n + 6, 2):
        h.arm(1, [(f, (R(-88 + (1.5 if f % 4 else -1.5)), 0, R(-14)))])
    h.look([(1, (0, 0)), (10, (-15, 0))])
    for i, f in enumerate(range(1, n + 6, 6)):
        C.keys(btn, "scale", [(f, (1.08, 1.08, 1.08) if i % 2 else (1, 1, 1))])
    c, _ = cam((6.0, 1.6, 2.0), (3.1, 3.0, 1.75), 30, [(1, (6.2, 1.3, 2.05)), (n, (5.6, 1.9, 1.9))])


def s12_chat(n):
    """du types at lightning speed (chat comes in post), vibrating, sweating."""
    E.saal(stairs=False)
    d = sit_du(n)
    leg_bounce(d, 1, n)
    d.arm(0, [(1, (R(-80), 0, R(25)))])
    d.arm(1, [(1, (R(-78), 0, R(-25)))])
    hp = hand_world(d, 0, 1)
    ph = C.phone(tuple(hp + Vector((0.15, -0.15, 0.1))))
    attach(ph, d.arms[0], 1)
    for f in range(1, n + 4, 1):
        d.arm(1, [(f, (R(-78 + (8 if f % 2 else 0)), 0, R(-25)))])
    hw = head_world(d)
    cam((hw.x - 1.1, hw.y - 2.9, hw.z + 0.3), (hw.x, hw.y, hw.z - 0.75), 32,
        [(1, (hw.x - 1.2, hw.y - 3.1, hw.z + 0.3)), (n, (hw.x - 1.0, hw.y - 2.7, hw.z + 0.25))])


def opa_on_lift(lift, f_goggles=None, phone=False):
    ch, top, bottom = lift
    o = opa((bottom[0], bottom[1] + 0.15, bottom[2] + 0.1), rollator=False, seated=True)
    C._parent_keep(o.root, ch)
    hz = Vector((bottom[0] + 0.47, bottom[1] - 0.1, bottom[2] + 0.85))
    o.horn, o.bulb = horn(ch, tuple(hz))
    goggles_on(o, f_goggles)
    return o


def s13_regelt(n):
    """Top of the stairs: Opa sits on the Treppenlift, reads the chat by phone light, snaps his racing goggles on."""
    h = E.saal(chairs=False, cart=False)
    ch, top, bottom = h["lift"]
    o = opa_on_lift(h["lift"], f_goggles=14)
    C.keys(ch, "location", [(1, top)])
    o.arm(0, [(1, (R(-85), 0, R(30)))])
    hp = hand_world(o, 0, 1)
    ph = C.phone(tuple(hp + Vector((0.1, -0.12, 0.12))))
    attach(ph, o.arms[0], 1)
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (10, b.location[2] - 0.06)])
    mouth_open(o, [(1, (1, 1)), (10, (1.5, 0.5))])
    hw = head_world(o)
    cam((hw.x + 1.2, hw.y - 3.2, hw.z - 0.1), (hw.x + 0.1, hw.y, hw.z - 0.45), 32,
        [(1, (hw.x + 1.3, hw.y - 3.4, hw.z - 0.1)), (n, (hw.x + 1.1, hw.y - 2.9, hw.z - 0.15))])


def s14_treppenlift(n):
    """'Plötzlich rast der Treppenlift runter.' – Opa (goggles) shoots down the rail, sparks flying. 'Opa Heinz.' –
    honk. 'Mit Vollgas.' – he skids to a stop at the bottom, fist up. Everyone turns."""
    h = E.saal(chairs=False, cart=False)
    ch, top, bottom = h["lift"]
    f_ra = wn(14.047)
    f_op = wn(15.527)
    f_vo = wn(16.883)
    d_top = Vector((top[0] - bottom[0], top[1] - bottom[1], top[2] - bottom[2]))
    o = opa_on_lift(h["lift"])
    C.keys(ch, "location", [(1, top), (f_ra, top), (f_ra + 14, (bottom[0] + 0.08, bottom[1], bottom[2])),
                            (f_ra + 17, bottom)])
    o.arm(0, [(1, (R(-60), 0, R(20))), (f_vo - 2, (R(-60), 0, R(20))), (f_vo + 2, (R(-165), 0, R(15)))])
    honk(o, f_op, 3)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op, (R(-44), 0, R(4))), (f_op + 14, (R(-50), 0, 0))])
    mouth_open(o, [(1, (1.5, 0.7))])
    o.lids_to([(1, 0.2)])
    o.lids = []
    # sparks along the rail while it races
    for k in range(4):
        p = Vector(bottom) + d_top * (0.85 - k * 0.22) + Vector((0.3, -0.1, 0.35))
        C.confetti(tuple(p), n=10, f0=f_ra + k * 3, f1=f_ra + k * 3 + 10, seed=20 + k, spread=0.5)
    cam((-0.6, -4.4, 2.6), (-3.4, 2.2, 2.6), 24, [(1, (-0.6, -4.6, 2.7)), (n, (-0.4, -4.0, 2.4))])
    tgt_moves([(1, (-4.6, 2.2, 3.6)), (f_ra + 14, (-2.2, 2.0, 1.6)), (n, (-1.6, 1.6, 1.6))])


def s15_wer(n):
    """Heimleiterin, eyes narrowed: 'Und wer sind Sie?'"""
    E.saal(stairs=False)
    h = heimleiterin((1.6, 0.0, 0.0), rot_z=R(-45))
    speak(h, "H5")
    h.lids_to([(1, 0.55)])
    h.lids = []
    h.look([(1, (-20, -5))])
    for b in h.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    hw = head_world(h)
    cam((hw.x - 1.4, hw.y - 3.3, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.4), 32,
        [(1, (hw.x - 1.5, hw.y - 3.5, hw.z + 0.1)), (n, (hw.x - 1.2, hw.y - 3.0, hw.z + 0.05))])


def s16_wohne(n):
    """Hero shot, low angle: 'Ich wohne hier.' – goggles up on the cap. 'Seit 1971.' – honk, wink."""
    E.saal(chairs=False, cart=False)
    o = opa((-1.4, -1.2, 0.0), rot_z=R(15))
    goggles_on(o)
    speak(o, "O1")
    speak(o, "O2")
    f_hi = word_f("opa", 0.755)
    f_19 = word_f("opa", 1.794)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_hi - 4, (R(-50), 0, 0)), (f_hi + 2, (R(-95), 0, R(35))), (f_hi + 14, (R(-50), 0, 0))])
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (f_hi, R(-10))])
    o.lids_to([(1, 0.35), (f_19 + 4, 0.1)])
    o.lids = []
    wink(o, f_19 + 14, hold=8)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_19 - 2, (R(-50), 0, 0)), (f_19 + 3, (R(-44), 0, R(4))), (f_19 + 10, (R(-50), 0, 0))])
    honk(o, f_19 + 3, 1)
    glint(head_world(o, 0.4, f_19) + Vector((0.3, -0.7, 0.0)), f_19 + 2)
    hw = head_world(o)
    cam((hw.x + 1.1, hw.y - 3.7, hw.z - 0.9), (hw.x + 0.3, hw.y, hw.z - 0.4), 28,
        [(1, (hw.x + 1.1, hw.y - 3.9, hw.z - 0.9)), (n, (hw.x + 0.9, hw.y - 3.2, hw.z - 0.7))])


def s17_rennen(n):
    """'Rollator-Rennen!' – Opa pumps his fist, the seniors throw their arms up behind him."""
    E.saal(stairs=False, cart=False)
    o = opa((0.0, -1.0, 0.0))
    goggles_on(o)
    speak(o, "O3", 1.2)
    o.arm(0, [(1, (R(-50), 0, 0)), (5, (R(-170), 0, R(10)))])
    for f in range(9, n + 4, 4):
        o.arm(0, [(f, (R(-170 + (15 if (f // 4) % 2 else 0)), 0, R(10)))])
    honk(o, 6, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (6, (R(-44), 0, R(4))), (16, (R(-50), 0, 0))])
    sen = seniors()
    d = sit_du(n)
    for i, c in enumerate(sen + [d]):
        c.arm(0, [(1, (R(-20), 0, 0)), (8 + i, (R(-165), 0, R(10)))])
        c.arm(1, [(1, (R(-20), 0, 0)), (8 + i, (R(-165), 0, R(-10)))])
        mouth_open(c, [(1, (1.2, 0.6)), (8 + i, (1.6, 1.3))])
        bounce(c, 8 + i, n + 4, 5, 0.06)
    cam((0.0, -6.6, 2.4), (0.0, 0.2, 1.8), 28, [(1, (0.0, -6.9, 2.4)), (n, (0.0, -6.0, 2.3))])


def s18_nagut(n):
    """'Na gut.' – the Heimleiterin sighs, shoulders sink. 'Eine Runde.' – goggles snap on, she grabs a rollator."""
    E.saal(stairs=False, cart=False)
    h = heimleiterin((1.0, -0.6, 0.0), rot_z=R(-20))
    speak(h, "H6")
    f_ei = wh(11.513)
    h.lids_to([(1, 0.35), (6, 0.6), (f_ei, 0.6), (f_ei + 3, 0.1)])
    h.lids = []
    C.key_idx(h.body, "location", 2, [(1, 0.0), (6, -0.06), (f_ei, -0.06), (f_ei + 3, 0.04)])
    goggles_on(h, f_ei + 2)
    rol = with_rollator(h)
    C.keys(rol, "scale", [(1, (0, 0, 0)), (f_ei - 1, (0, 0, 0)), (f_ei + 2, (1.1, 1.1, 1.1)), (f_ei + 5, (1, 1, 1))])
    h.arm(0, [(1, (R(-15), 0, 0)), (f_ei, (R(-15), 0, 0)), (f_ei + 3, (R(-50), 0, 0))])
    h.arm(1, [(1, (R(-15), 0, 0)), (f_ei, (R(-15), 0, 0)), (f_ei + 3, (R(-50), 0, 0))])
    mouth_open(h, [(1, (1.1, 0.5)), (f_ei + 4, (1.7, 0.6))])
    hw = head_world(h)
    cam((hw.x - 1.0, hw.y - 4.6, hw.z - 0.3), (hw.x, hw.y, hw.z - 0.9), 30,
        [(1, (hw.x - 1.1, hw.y - 4.8, hw.z - 0.3)), (n, (hw.x - 0.9, hw.y - 4.2, hw.z - 0.3))])


def race(racers, f0, f1, y0=3.0, y1=-1.2, lead=None):
    """Rollator race towards the camera: each racer (char, x, speed factor) runs from y0 to y1 with a bob."""
    for c, x, k in racers:
        yy = y0 + (y1 - y0) * k
        C.keys(c.root, "location", [(f0, (x, y0, 0)), (f1, (x, yy, 0))])
        C.set_linear(c.root)
        for i, f in enumerate(range(f0, f1 + 4, 3)):
            C.key_idx(c.body, "location", 2, [(f, 0.08 if i % 2 else 0.0)])
            C.key_idx(c.body, "rotation_euler", 0, [(f, R(10))])


def s19_ziel(n):
    """'Drei Runden später.' – the rollator race thunders towards the camera; 'Die Heimleiterin hat gewonnen.' – she
    breaks through the finish first, arms up, confetti."""
    E.saal(chairs=False, cart=False, zielband=True)
    o = opa((0, 0, 0))
    goggles_on(o)
    h = heimleiterin((0, 0, 0), rot_z=0.0)
    goggles_on(h)
    with_rollator(h)
    d = du((0, 0, 0))
    speed_face(d, n=n, jitter=False)
    with_rollator(d)
    f_ge = wn(19.741)
    race([(h, 0.0, 1.0), (o, -1.6, 0.82), (d, 1.6, 0.74)], 1, f_ge)
    h.arm(0, [(f_ge, (R(-50), 0, 0)), (f_ge + 3, (R(-165), 0, R(10)))])
    h.arm(1, [(f_ge, (R(-50), 0, 0)), (f_ge + 3, (R(-165), 0, R(-10)))])
    mouth_open(h, [(1, (1.5, 0.6)), (f_ge, (1.7, 1.3))])
    mouth_open(o, [(1, (1.6, 1.0))])
    honk(o, 10, 3)
    C.confetti((0.0, -1.6, 3.6), n=80, f0=f_ge, f1=n + 10, seed=7, spread=2.6)
    cam((0.0, -8.2, 2.0), (0.0, 0.0, 1.7), 26, [(1, (0.0, -8.4, 2.0)), (n, (0.0, -7.8, 1.95))])


def s20_mittwoch(n):
    """Callback: every Wednesday – the race again, the Heimleiterin in front, Opa right behind; the seniors cheer
    from the side. Opa stops, turns to the camera: wink, honk."""
    E.saal(chairs=False, cart=False, zielband=True)
    o = opa((0, 0, 0))
    goggles_on(o)
    h = heimleiterin((0, 0, 0), rot_z=0.0)
    goggles_on(h)
    with_rollator(h)
    d = du((0, 0, 0))
    speed_face(d, n=n, jitter=False)
    with_rollator(d)
    f_end = seg_f("END")
    race([(h, -0.4, 1.0), (o, 1.0, 0.9), (d, 2.4, 0.8)], 1, f_end - 20, y0=3.2, y1=-0.6)
    C.keys(o.root, "rotation_euler", [(f_end - 10, (0, 0, 0)), (f_end - 4, (0, 0, R(-10)))])
    mouth_open(h, [(1, (1.7, 1.1))])
    mouth_open(o, [(1, (1.6, 0.8))])
    for f in range(8, f_end - 30, 24):
        honk(o, f, 1)
    wink(o, f_end + 2, hold=12)
    honk(o, f_end + 8, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_end + 6, (R(-44), 0, R(4))), (f_end + 18, (R(-50), 0, 0))])
    o.arm(0, [(1, (R(-50), 0, 0)), (f_end - 2, (R(-150), 0, R(30)))])
    sen = []
    for spec, (x, y) in zip(SENIORS, [(-4.4, 0.4), (-3.4, -0.6), (4.4, 0.2)]):
        spec = dict(spec)
        name = spec.pop("name")
        c = Char(name, (x, y, 0.0), skin=(0.92, 0.74, 0.62), pants=(0.4, 0.38, 0.42), shoes=(0.3, 0.22, 0.18),
                 outfit='cardigan', pupils=0.085, lids=0.2, rot_z=R(40 if x > 0 else -40), **spec)
        c.arm(0, [(1, (R(-165), 0, R(10)))])
        c.arm(1, [(1, (R(-165), 0, R(-10)))])
        mouth_open(c, [(1, (1.6, 1.3))])
        bounce(c, 1, n + 4, 6, 0.06)
    cam((0.4, -8.4, 2.2), (0.4, 0.4, 1.8), 26, [(1, (0.4, -8.8, 2.25)), (f_end - 10, (0.8, -6.6, 2.2)),
                                                (n, (1.0, -5.0, 2.2))])
    tgt_moves([(1, (0.4, 0.6, 1.8)), (f_end - 10, (0.9, -0.2, 1.9)), (n, (1.0, -0.6, 2.05))])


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
        if ob.name.startswith(("glint", "powderheap", "wpflower")) and "hull" in ob.modifiers:
            ob.modifiers.remove(ob.modifiers["hull"])
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
