"""EP08 'Wenn du auf Gras bist und ein Bewerbungsgespräch hast' – shot builder (Blender, clay look, 24 fps).

EP01 style. Usage: python shots_ep08.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du (stoned: heavy red eyes, slow grin, smoke puffs, munchies),
Opa Heinz (rollator with bike horn; this episode: a blue suit, a watering can and his very suspicious 'Tomaten'),
die Chefin (HR, magenta blazer, bun, glasses).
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
import sets_ep08 as E  # noqa: E402
import timeline_ep08 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, mouth_open, plain_lids, setup_render)
from shots_ep05 import head_pt, glint  # noqa: E402
from shots_ep06 import at_origin  # noqa: E402
from shots_ep07 import opa_tie, in_hand, bounce  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep08-bewerbung", "audio")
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
DU_SEAT = (-0.95, 0.6, 0.1)
CH_SEAT = (1.75, 0.6, 0.1)


def chefin(loc=CH_SEAT, seated=True, **k):
    k.setdefault("lids", 0.25)
    k.setdefault("rot_z", R(-70))
    c = Char("chefin", loc, skin=(0.93, 0.74, 0.62), top=(0.85, 0.15, 0.45), pants=(0.15, 0.15, 0.22),
             shoes=(0.12, 0.1, 0.1), hair='bun', hair_col=(0.95, 0.75, 0.35), glasses=True, pupils=0.085,
             iris=(0.25, 0.55, 0.35), outfit='cardigan', seed=81, seated=seated, **k)

    def build():
        C.box((0.3, -0.47, c.bz + 0.74), (0.28, 0.03, 0.13), C.clay("badge9", (0.97, 0.97, 0.97), bump=0), c.body, 0.02)
        S.sign_text("HR", (0.3, -0.49, c.bz + 0.72), 0.08, (0.85, 0.15, 0.45), parent=c.body)
    at_origin(c, build)
    return c


def red_eyes(c, lids=0.5, seed=5):
    """Stoned: pink-red eye whites (own material), red veins, heavy lids."""
    rm = C.clay(c.name + "_redwhite", (1.0, 0.5, 0.5), rough=0.12, bump=0)
    for ep in c.eyes:
        for ch in ep.children:
            if ch.name.startswith("eyeball"):
                ch.data.materials[0] = rm
    rnd = random.Random(seed)
    vein = C.clay("vein", (0.6, 0.02, 0.06), bump=0)

    def build():
        fy, hz, er = -0.62, c.bz + 1.62, 0.2
        for sx in (-0.24, 0.24):
            cc = Vector((sx, fy + 0.15, hz + 0.08))
            for k in range(5):
                side = -1 if k % 2 else 1
                a0 = Vector((side * rnd.uniform(0.75, 0.95), -rnd.uniform(0.3, 0.55), rnd.uniform(-0.45, 0.0))).normalized()
                a1 = (a0 + Vector((-side * 0.35, -0.25, rnd.uniform(-0.15, 0.15)))).normalized()
                v = C.capsule(tuple(cc + a0 * er * 1.01), tuple(cc + a1 * er * 1.01), 0.01, vein, ep_for(c, sx), "vein")
    at_origin(c, build)
    if lids is not None:
        c.lids_to([(1, lids)])
        c.lids = []


def ep_for(c, sx):
    return c.eyes[0] if sx < 0 else c.eyes[1]


def stoned_face(c, f0=1, lids=0.55):
    red_eyes(c, lids)
    mouth_open(c, [(f0, (1.5, 0.55))])
    c.pupil_size([(f0, 1.15)])


def smoke(p, f0, f1, every=7, seed=1, s=0.25, rise=1.4):
    """Soft grey-green puffs drifting up from point p."""
    rnd = random.Random(seed)
    m = C.clay("smoke", (0.86, 0.9, 0.84), rough=0.9, bump=0)
    for i, st in enumerate(range(f0, f1, every)):
        g = C.sphere(tuple(p), s * rnd.uniform(0.7, 1.2), (1, 1, 0.8), m, None, seg=16, name="puff")
        end = Vector(p) + Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.2, 0.2), rise * rnd.uniform(0.8, 1.2)))
        C.keys(g, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 6, (1, 1, 0.8)), (st + 26, (1.9, 1.9, 1.5)),
                            (st + 34, (0, 0, 0))])
        C.keys(g, "location", [(st, tuple(p)), (st + 34, tuple(end))])


def suit(o):
    """Opa in a blue suit (his cardigan turns navy) with the golden tie, a leaf stuck on his cap."""
    for nm in ("opa_top", "opa_topd"):
        m = C.bpy.data.materials.get(nm)
        if m:
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.18, 0.45, 1)
    opa_tie(o)


def leaves_on(o, n=3, seed=2):
    """A few Gummibaum leaves stuck on Opa's cap and shoulders."""
    rnd = random.Random(seed)
    lm = C.clay("gleaf", (0.1, 0.42, 0.18), gloss=True)

    def build():
        spots = [(0.25, -0.1, o.bz + 2.35, o.head), (-0.55, -0.1, o.bz + 1.05, o.body), (0.5, -0.2, o.bz + 1.0, o.body)]
        for (x, y, z, par) in spots[:n]:
            lf = C.sphere((x, y, z), 0.17, (1.0, 0.45, 0.08), lm, par, seg=16, name="stuckleaf")
            lf.rotation_euler = (R(rnd.uniform(-40, 40)), R(rnd.uniform(-30, 30)), R(rnd.uniform(0, 180)))
    at_origin(o, build)


def can_in_hand(o, side=1, f=1, pour=False):
    can = E.watering_can((0, 0, 0), 1.0)
    in_hand(o, side, can, f, off=(0, -0.05, -0.05))
    if pour:
        can.rotation_euler = (0, R(25), 0)
    return can


def water_drops(p, f0, f1, every=2, seed=3):
    rnd = random.Random(seed)
    m = C.clay("water8", (0.5, 0.8, 1.0), gloss=True)
    for i, st in enumerate(range(f0, f1, every)):
        d = C.sphere(tuple(p), 0.03, (1, 1, 1.6), m, None, seg=8, name="drop")
        end = Vector(p) + Vector((rnd.uniform(0.1, 0.35), rnd.uniform(-0.1, 0.1), -1.1))
        C.keys(d, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 1, (1, 1, 1)), (st + 8, (1, 1, 1)), (st + 9, (0, 0, 0))])
        C.keys(d, "location", [(st, tuple(p)), (st + 9, tuple(end))])


def giggle(c, f0, f1, period=4):
    """Laughing fit: head thrown back, mouth flapping wide, body shaking."""
    for i, f in enumerate(range(f0, f1 + period, period)):
        mouth_open(c, [(f, (1.8, 2.4) if i % 2 else (1.7, 1.2))])
        C.key_idx(c.head, "rotation_euler", 0, [(f, R(-16) if i % 2 else R(-8))])
        C.key_idx(c.body, "location", 2, [(f, 0.05 if i % 2 else 0.0)])


def thought_bubble(p, f0, f1):
    """Thought bubble with three loading dots that light up one after another."""
    g = C.empty(tuple(p), "bubble")
    wm = C.clay("bubblewhite", (0.98, 0.98, 0.98), bump=0)
    C.sphere(tuple(p), 0.55, (1.3, 0.35, 0.85), wm, g, seg=24)
    for k, (dx, dz, r) in enumerate(((-0.5, -0.65, 0.12), (-0.68, -0.85, 0.07))):
        C.sphere((p[0] + dx, p[1], p[2] + dz), r, (1, 1, 1), wm, g, seg=12)
    dots = []
    for k in range(3):
        d = C.sphere((p[0] - 0.3 + 0.3 * k, p[1] - 0.2, p[2]), 0.08, (1, 1, 1),
                     C.clay("dot%d" % k, (0.2, 0.2, 0.25), bump=0), g, seg=12, name="dot")
        dots.append(d)
    C.keys(g, "scale", [(1, (0, 0, 0)), (f0, (0, 0, 0)), (f0 + 4, (1.1, 1.1, 1.1)), (f0 + 7, (1, 1, 1))])
    for i, f in enumerate(range(f0, f1, 4)):
        for k, d in enumerate(dots):
            C.keys(d, "scale", [(f, (1.5, 1.5, 1.5) if i % 3 == k else (1, 1, 1))])
    return g


def race_clock(cc, n, turns=3):
    C.cyl(cc, 0.7, 0.08, C.clay("bigclockrim", (0.95, 0.75, 0.2), gloss=True), rot=(R(90), 0, 0), bevel=0.03)
    C.cyl((cc[0], cc[1] - 0.05, cc[2]), 0.6, 0.02, C.clay("clockface", (0.97, 0.97, 0.95), bump=0), rot=(R(90), 0, 0))
    hp = C.empty((cc[0], cc[1] - 0.08, cc[2]), "hand")
    C.box((cc[0], cc[1] - 0.08, cc[2] + 0.25), (0.05, 0.02, 0.5), C.clay("dark", (0.03, 0.025, 0.025)), hp, 0)
    C.keys(hp, "rotation_euler", [(1, (0, 0, 0)), (n, (0, R(360 * turns), 0))])
    C.set_linear(hp)


def seat_du(**k):
    d = du(DU_SEAT, seated=True, rot_z=R(70), **k)
    return d


def garden_opa(loc, rot=0.0, pour_from=None, n=100):
    o = opa(loc, rot_z=rot)
    return o


# ------------------------------------------------------------ shots ---
def s01_garten(n):
    """Kleingarten at golden hour: Opa waters his 'Tomaten', du (red eyes, relaxed) waves, a puff of smoke."""
    E.kleingarten()
    d = du((-0.9, -0.3, 0.0), rot_z=R(15))
    stoned_face(d, lids=0.45)
    mouth_open(d, [(1, (1.6, 0.8))])
    d.arm(0, [(f, (R(-150), 0, R(30 + (15 if (f // 6) % 2 else 0)))) for f in range(1, n + 8, 6)])
    smoke(head_world(d) + Vector((0.75, -0.1, 0.5)), 4, n, every=10, s=0.16)
    o = opa((0.8, 0.2, 0.0), rot_z=R(25))
    f_op = word_f("narrator", 1.032)
    honk(o, f_op, 2)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_op, (R(-44), 0, R(4))), (f_op + 12, (R(-50), 0, 0))])
    o.arm(1, [(1, (R(-80), 0, R(-55)))])
    can = can_in_hand(o, 1, 1)
    can.rotation_euler = (0, R(30), R(-10))
    hp = hand_world(o, 1, 1)
    water_drops(hp + Vector((0.55, -0.15, -0.3)), 2, n + 4)
    mouth_open(o, [(1, (1.5, 0.7))])
    wink(o, n - 14, hold=8)
    cam((0.2, -6.4, 2.2), (0.3, 0.6, 1.6), 28, [(1, (0.2, -6.8, 2.2)), (n, (0.2, -6.0, 2.15))])


def s02_buero(n):
    """Office two-shot: du sits down across from the Chefin, she types, eyes on the laptop."""
    E.buero()
    d = seat_du()
    stoned_face(d)
    c = chefin()
    c.arm(1, [(f, (R(-70 + (6 if (f // 3) % 2 else 0)), 0, R(-15))) for f in range(1, n + 4, 3)])
    c.arm(0, [(f, (R(-70 + (6 if (f // 3 + 1) % 2 else 0)), 0, R(15))) for f in range(1, n + 4, 3)])
    c.look([(1, (25, -15))])
    cam((0.4, -6.4, 2.3), (0.4, 0.5, 1.7), 26, [(1, (0.4, -6.7, 2.3)), (n, (0.4, -6.1, 2.25))])


def s03_gras(n):
    """Close-up of du: the lids drop to half, eyes red, a slow grin; smoke drifts past."""
    E.buero()
    d = seat_du()
    f_gr = word_f("narrator", 6.084)
    red_eyes(d, lids=None)
    d.lids_to([(1, 0.2), (f_gr - 2, 0.2), (f_gr + 6, 0.6)])
    d.lids = []
    mouth_open(d, [(1, (1, 1)), (f_gr, (1, 1)), (f_gr + 8, (1.6, 0.55))])
    C.key_idx(d.head, "rotation_euler", 1, [(1, 0), (f_gr, 0), (f_gr + 12, R(10))])
    hw = head_world(d)
    smoke(hw + Vector((0.9, -0.1, 0.2)), 1, n + 10, every=7, s=0.14, seed=4, rise=1.0)
    cam((hw.x + 1.9, hw.y - 3.4, hw.z + 0.2), (hw.x, hw.y, hw.z - 0.45), 34,
        [(1, (hw.x + 2.0, hw.y - 3.6, hw.z + 0.2)), (n, (hw.x + 1.8, hw.y - 3.1, hw.z + 0.2))])


def s04_normal(n):
    """'Du musst normal wirken. Easy.' – du sits stiffly, nods in slow motion; the thumbs up takes forever."""
    E.buero()
    d = seat_du()
    stoned_face(d)
    c = chefin()
    c.lids_to([(1, 0.45)])
    c.lids = []
    c.look([(1, (-20, 0))])
    f_no = word_f("narrator", 6.941)
    f_ea = word_f("narrator", 8.036)
    C.keys(d.body, "rotation_euler", [(1, (0, 0, 0)), (f_no - 2, (0, 0, 0)), (f_no + 2, (R(-7), 0, 0))])
    for i, f in enumerate(range(f_no, n + 12, 12)):
        C.key_idx(d.head, "rotation_euler", 0, [(f, R(-8) if i % 2 else R(6))])
    d.arm(1, [(1, (R(-40), 0, R(-10))), (f_ea - 4, (R(-40), 0, R(-10))), (n, (R(-150), 0, R(-30)))])
    for b in c.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_ea + 6, b.location[2] + 0.08)])
    cam((0.4, -6.2, 2.3), (0.4, 0.5, 1.7), 26, [(1, (0.4, -6.4, 2.3)), (n, (0.4, -5.9, 2.25))])


def s05_staerken(n):
    """Chefin close-up, pen tapping: 'Was sind Ihre Stärken?'"""
    E.buero()
    c = chefin()
    speak(c, "C1")
    c.arm(1, [(1, (R(-75), 0, R(-25)))])
    hp = hand_world(c, 1, 1)
    pen = C.capsule(tuple(hp + Vector((0, -0.1, 0.0))), tuple(hp + Vector((0.0, -0.1, 0.35))), 0.025,
                    C.clay("pen", (0.15, 0.3, 0.85), gloss=True), None, "pen")
    attach(pen, c.arms[1], 1)
    for i, f in enumerate(range(1, n + 4, 4)):
        c.arm(1, [(f, (R(-75 + (8 if i % 2 else 0)), 0, R(-25)))])
    c.lids_to([(1, 0.3)])
    c.lids = []
    for i, b in enumerate(c.brows):
        C.key_idx(b, "location", 2, [(1, b.location[2] + (0.06 if i else 0.0))])
    hw = head_world(c)
    cam((hw.x - 1.8, hw.y - 2.9, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.4), 34,
        [(1, (hw.x - 1.9, hw.y - 3.1, hw.z + 0.1)), (n, (hw.x - 1.6, hw.y - 2.7, hw.z + 0.1))])


def s06_denken(n):
    """'Du denkst nach. Vier Minuten lang.' – du frozen, staring, a thought bubble loading ... the clock races."""
    E.buero()
    d = seat_du()
    stoned_face(d, lids=0.45)
    mouth_open(d, [(1, (0.9, 1.3))])
    d.look([(1, (-10, 15))])
    hw = head_world(d)
    thought_bubble(hw + Vector((0.6, -0.3, 1.3)), 4, n + 10)
    race_clock((-0.6, 2.6, 4.0), n, turns=4)
    c = chefin()
    c.lids_to([(1, 0.5)])
    c.lids = []
    c.arm(1, [(1, (R(-95), 0, R(-30)))])
    cam((hw.x + 1.6, hw.y - 4.0, hw.z + 0.5), (hw.x + 0.4, hw.y, hw.z + 0.2), 30,
        [(1, (hw.x + 1.7, hw.y - 4.2, hw.z + 0.5)), (n, (hw.x + 1.5, hw.y - 3.8, hw.z + 0.5))])


def s07_kekse(n):
    """'Dann isst du ihre Kekse.' – cookie after cookie vanishes into du. 'Und ihre Zimmerpflanze.' – the desk plant
    leaves go too. The Chefin's jaw drops."""
    h = E.buero()
    d = seat_du()
    stoned_face(d, lids=0.4)
    c = chefin()
    f_ke = word_f("narrator", 12.082)
    f_zi = word_f("narrator", 13.17)
    cookies = h["cookies"]
    t0 = word_f("narrator", 11.176)
    step = max(2, (f_zi - 4 - t0) // len(cookies))
    for i, ck in enumerate(cookies):
        f = t0 + i * step
        C.keys(ck, "scale", [(1, (1, 1, 1)), (f, (1, 1, 1)), (f + 2, (0, 0, 0))])
        d.arm(1, [(f - 2, (R(-70), 0, R(10))), (f, (R(-125), 0, R(-20)))])
        mouth_open(d, [(f + 1, (1.4, 1.5)), (f + 2, (1.2, 0.5))])
    for i, lf in enumerate(h["pleaves"]):
        f = f_zi + 2 + i * 2
        C.keys(lf, "scale", [(1, (1, 1, 1)), (f, (1, 1, 1)), (f + 2, (0, 0, 0))])
    d.arm(0, [(1, (R(-40), 0, 0)), (f_zi - 2, (R(-40), 0, 0)), (f_zi + 2, (R(-110), 0, R(25)))])
    for i, f in enumerate(range(f_zi + 2, n + 4, 3)):
        mouth_open(d, [(f, (1.4, 1.4) if i % 2 else (1.3, 0.5))])
    c.lids_to([(1, 0.3), (f_ke, 0.0)])
    c.lids = []
    mouth_open(c, [(1, (0.8, 0.4)), (f_ke, (0.9, 1.0)), (f_zi + 4, (1.0, 2.0))])
    C.keys(c.body, "rotation_euler", [(1, (0, 0, 0)), (f_zi, (0, 0, 0)), (f_zi + 6, (R(-12), 0, 0))])
    if c.glasses:
        g0 = c.glasses.location.copy()
        C.keys(c.glasses, "location", [(1, g0), (f_zi + 2, g0), (f_zi + 8, g0 + Vector((0, 0, -0.12)))])
    cam((0.4, -5.6, 2.2), (0.4, 0.5, 1.65), 28, [(1, (0.4, -5.8, 2.2)), (n, (0.4, -5.3, 2.15))])


def s08_fuenf(n):
    """Chefin, a crumb on her blazer, icy: 'Wo sehen Sie sich in fünf Jahren?'"""
    E.buero()
    c = chefin()
    speak(c, "C2")
    c.lids_to([(1, 0.5)])
    c.lids = []
    c.look([(1, (20, -5))])
    for b in c.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    c.arm(0, [(1, (R(-60), 0, R(20)))])
    c.arm(1, [(1, (R(-60), 0, R(-20)))])
    hw = head_world(c)
    cam((hw.x - 2.0, hw.y - 3.0, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.45), 34,
        [(1, (hw.x - 2.1, hw.y - 3.2, hw.z + 0.1)), (n, (hw.x - 1.7, hw.y - 2.6, hw.z + 0.1))])


def s09_lachen(n):
    """du bursts out laughing and can't stop – head back, tears flying, chair tipping. Chefin deadpan."""
    E.buero()
    d = seat_du()
    red_eyes(d, lids=0.6)
    f_la = word_f("narrator", 14.798)
    giggle(d, f_la - 3, n + 6, period=3)
    C.keys(d.body, "rotation_euler", [(1, (0, 0, 0)), (f_la, (0, 0, 0)), (f_la + 10, (R(-10), R(6), 0)),
                                      (n, (R(-14), R(-6), 0))])
    m = C.clay("tear", (0.5, 0.8, 1.0), gloss=True)
    for i, st in enumerate(range(f_la, n, 5)):
        side = 1 if i % 2 else -1
        p = head_world(d, 0.1, st) + Vector((side * 0.3, -0.5, 0.0))
        tr = C.sphere(tuple(p), 0.05, (1, 1, 1.5), m, None, seg=8, name="tear")
        C.keys(tr, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 1, (1, 1, 1)), (st + 10, (1, 1, 1)),
                             (st + 11, (0, 0, 0))])
        C.keys(tr, "location", [(st, tuple(p)), (st + 10, tuple(p + Vector((side * 0.7, -0.2, -0.5))))])
    d.arm(0, [(1, (R(-40), 0, 0)), (f_la, (R(-40), 0, 0)), (f_la + 4, (R(-100), 0, R(40)))])
    for i, f in enumerate(range(f_la + 4, n + 6, 4)):
        d.arm(1, [(f, (R(-95 + (25 if i % 2 else 0)), 0, R(-20)))])
    c = chefin()
    c.lids_to([(1, 0.55)])
    c.lids = []
    c.look([(1, (-20, 0))])
    cam((-0.4, -4.4, 2.3), (-0.95, 0.5, 2.0), 30, [(1, (-0.4, -4.6, 2.3)), (n, (-0.6, -3.9, 2.25))])


def s10_chat(n):
    """du, still giggling, types on the phone under the desk edge (chat comes in post)."""
    E.buero()
    d = seat_du()
    stoned_face(d, lids=0.5)
    mouth_open(d, [(1, (1.7, 0.8))])
    d.arm(0, [(1, (R(-110), 0, R(25)))])
    d.arm(1, [(1, (R(-105), 0, R(-25)))])
    hp = hand_world(d, 0, 1)
    ph = C.phone(tuple(hp + Vector((0.15, -0.15, 0.1))))
    attach(ph, d.arms[0], 1)
    for f in range(1, n + 4, 2):
        d.arm(1, [(f, (R(-105 + (6 if (f // 2) % 2 else 0)), 0, R(-25)))])
    hw = head_world(d)
    smoke(hw + Vector((-0.8, -0.1, 0.3)), 1, n + 10, every=8, s=0.14, seed=6, rise=1.0)
    cam((hw.x + 1.4, hw.y - 2.6, hw.z + 0.5), (hw.x + 0.1, hw.y, hw.z - 0.5), 32,
        [(1, (hw.x + 1.5, hw.y - 2.8, hw.z + 0.5)), (n, (hw.x + 1.3, hw.y - 2.4, hw.z + 0.45))])


def s11_regelt(n):
    """Inside the Gummibaum: Opa (suit, shades) among the leaves reads the chat, lowers his shades. On it."""
    h = E.buero()
    gx, gy = -2.6, 1.6
    o = opa((gx, gy - 0.25, 0.0), rollator=False)
    suit(o)
    from shots_ep06 import rave_look
    def build():
        import sets_ep06 as E6
        E6.sunglasses(o.head, head_world(o), name="opa_shades")
    at_origin(o, build)
    o.arm(1, [(1, (R(-110), 0, R(-25)))])
    hp = hand_world(o, 1, 1)
    ph = C.phone(tuple(hp + Vector((-0.1, -0.12, 0.12))))
    attach(ph, o.arms[1], 1)
    shades = [ob for ob in C.bpy.data.objects if ob.name.startswith("opa_shades")]
    for sh in shades:
        C.keys(sh, "location", [(1, sh.location.copy()), (6, sh.location.copy()), (11, sh.location + Vector((0, 0, -0.12)))])
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (10, b.location[2] - 0.06)])
    mouth_open(o, [(1, (1, 1)), (10, (1.5, 0.5))])
    # extra leaves in front of him to frame the face
    lm = C.clay("gleaf", (0.1, 0.42, 0.18), gloss=True)
    hw = head_world(o)
    rnd = random.Random(7)
    for k in range(9):
        a = k / 9 * 2 * math.pi
        p = hw + Vector((math.cos(a) * 0.95, -0.75, math.sin(a) * 0.85 - 0.2))
        lf = C.sphere(tuple(p), 0.33, (1.0, 0.45, 0.08), lm, None, seg=20, name="frameleaf")
        lf.rotation_euler = (R(80 + rnd.uniform(-20, 20)), R(rnd.uniform(-30, 30)), a)
    cam((hw.x + 0.3, hw.y - 3.0, hw.z - 0.2), (hw.x, hw.y, hw.z - 0.3), 34,
        [(1, (hw.x + 0.3, hw.y - 3.1, hw.z - 0.2)), (n, (hw.x + 0.25, hw.y - 2.7, hw.z - 0.2))])


def s12_gummibaum(n):
    """The Gummibaum shakes – Opa Heinz steps out in a blue suit, leaves on his cap, rollator first.
    du and the Chefin turn."""
    h = E.buero()
    d = seat_du()
    stoned_face(d)
    c = chefin()
    f_pl = word_f("narrator", 19.132)
    f_ra = word_f("narrator", 19.57)
    f_op = word_f("narrator", 20.927)
    f_an = word_f("narrator", 22.066)
    g = h["gummibaum"]
    for i, f in enumerate(range(f_ra, f_ra + 22, 2)):
        C.key_idx(g, "rotation_euler", 1, [(f, R(4) if i % 2 else R(-4))])
    C.key_idx(g, "rotation_euler", 1, [(1, 0), (f_ra - 1, 0), (f_ra + 24, 0)])
    gx, gy = -2.6, 1.6
    o = opa((gx, gy - 0.3, 0.0), rot_z=R(20))
    suit(o)
    leaves_on(o)
    walk(o, [(1, (gx, gy - 0.3, 0)), (f_ra + 16, (gx, gy - 0.3, 0)), (f_op + 4, (gx + 0.5, gy - 2.2, 0))],
         bob=0.04, step=10)
    C.keys(o.root, "scale", [(1, (0, 0, 0)), (f_ra + 15, (0, 0, 0)), (f_ra + 16, (1, 1, 1))])
    honk(o, f_op + 2, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op + 2, (R(-44), 0, R(4))), (f_op + 12, (R(-50), 0, 0))])
    glint(head_world(o, -1.0, f_an) + Vector((0.3, -0.6, 0.0)), f_an, o.body)
    mouth_open(o, [(1, (1.5, 0.6))])
    o.lids_to([(1, 0.25)])
    o.lids = []
    wink(o, f_an + 6, hold=8)
    d.look([(1, (0, 0)), (f_ra + 2, (-40, 5))])
    c.look([(1, (-20, 0)), (f_ra + 2, (-40, 5))])
    C.key_idx(c.root, "rotation_euler", 2, [(1, R(-70)), (f_ra + 2, R(-70)), (f_ra + 8, R(-25))])
    C.key_idx(d.root, "rotation_euler", 2, [(1, R(70)), (f_ra + 2, R(70)), (f_ra + 8, R(30))])
    c.lids_to([(1, 0.3), (f_ra + 2, 0.0)])
    c.lids = []
    mouth_open(c, [(1, (0.8, 0.4)), (f_op, (0.9, 1.6))])
    cam((-0.5, -7.0, 2.6), (-0.8, 0.6, 1.7), 24, [(1, (-0.5, -7.2, 2.6)), (n, (-0.8, -6.4, 2.5))])
    tgt_moves([(1, (-0.8, 0.6, 1.7)), (f_op, (-1.2, 0.0, 1.8)), (n, (-1.3, -0.2, 1.9))])


def s13_wer(n):
    """Chefin, eyes narrowed: 'Und wer sind Sie?'"""
    E.buero()
    c = chefin()
    speak(c, "C3")
    c.lids_to([(1, 0.55)])
    c.lids = []
    c.look([(1, (-25, -5))])
    for b in c.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    hw = head_world(c)
    cam((hw.x - 2.0, hw.y - 3.0, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.45), 34,
        [(1, (hw.x - 2.1, hw.y - 3.2, hw.z + 0.1)), (n, (hw.x - 1.8, hw.y - 2.7, hw.z + 0.1))])


def s14_referenz(n):
    """Hero shot, low angle: 'Ich bin seine Referenz.' – Opa flips up a 'REFERENZ' letter with a gold seal.
    'Seit 1971.' – shades off, wink."""
    E.buero()
    o = opa((-1.3, -1.2, 0.0), rot_z=R(30))
    suit(o)
    leaves_on(o, 1)

    def build():
        import sets_ep06 as E6
        E6.sunglasses(o.head, head_world(o), name="opa_shades")
    at_origin(o, build)
    speak(o, "O1")
    speak(o, "O2")
    f_re = word_f("opa", 1.117)
    f_19 = word_f("opa", 2.362)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_re - 6, (R(-50), 0, 0)), (f_re, (R(-105), 0, R(-12)))])
    hp = hand_world(o, 1, f_re + 2)
    card = C.empty(tuple(hp), "card")
    C.box(tuple(hp + Vector((0, -0.12, 0.38))), (0.55, 0.03, 0.72), C.clay("letter", (0.99, 0.98, 0.94), bump=0), card,
          0.02)
    S.sign_text("REFERENZ", (hp.x, hp.y - 0.15, hp.z + 0.6), 0.09, (0.15, 0.25, 0.6), parent=card)
    for k in range(4):
        C.box(tuple(hp + Vector((0, -0.145, 0.45 - k * 0.09))), (0.4, 0.005, 0.025),
              C.clay("ink", (0.4, 0.4, 0.45), bump=0), card, 0)
    C.sphere(tuple(hp + Vector((0.14, -0.16, 0.1))), 0.09, (1, 0.4, 1), C.clay("seal", (0.95, 0.72, 0.2), gloss=True),
             card)
    attach(card, o.arms[1], f_re + 2)
    C.keys(card, "scale", [(1, (0, 0, 0)), (f_re - 1, (0, 0, 0)), (f_re + 2, (1.25, 1.25, 1.25)), (f_re + 5, (1, 1, 1))])
    glint(hp + Vector((0.25, -0.3, 0.2)), f_re + 4)
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (f_re, R(-10))])
    shades = [ob for ob in C.bpy.data.objects if ob.name.startswith("opa_shades")]
    for sh in shades:
        p0 = sh.location.copy()
        C.keys(sh, "location", [(1, p0), (f_19 - 4, p0), (f_19 + 4, p0 + Vector((0, -0.25, 0.9)))])
        C.keys(sh, "scale", [(1, sh.scale.copy()), (f_19 + 4, sh.scale.copy()), (f_19 + 6, (0, 0, 0))])
    o.lids_to([(1, 0.35), (f_19 + 4, 0.1)])
    o.lids = []
    wink(o, f_19 + 16, hold=8)
    hw = head_world(o)
    cam((hw.x + 1.1, hw.y - 3.6, hw.z - 0.9), (hw.x + 0.35, hw.y, hw.z - 0.4), 28,
        [(1, (hw.x + 1.1, hw.y - 3.8, hw.z - 0.9)), (n, (hw.x + 0.9, hw.y - 3.1, hw.z - 0.7))])


def s15_kann(n):
    """Chefin, sceptical, leaning in: 'Und was kann er?'"""
    E.buero()
    c = chefin()
    speak(c, "C4")
    C.keys(c.body, "rotation_euler", [(1, (0, 0, 0)), (n, (R(10), 0, 0))])
    for i, b in enumerate(c.brows):
        C.key_idx(b, "location", 2, [(1, b.location[2] + (0.13 if i else -0.03))])
    c.lids_to([(1, 0.4)])
    c.lids = []
    hw = head_world(c)
    cam((hw.x - 2.0, hw.y - 3.0, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.5), 34,
        [(1, (hw.x - 2.0, hw.y - 3.0, hw.z + 0.1)), (n, (hw.x - 1.6, hw.y - 2.4, hw.z + 0.05))])


def s16_tomaten(n):
    """Opa at the desk: 'Gärtnern.' – lifts his watering can. 'Tomaten.' – puts a potted 'TOMATE' on the desk. Wink."""
    E.buero()
    o = opa((-0.85, -0.55, 0.0), rot_z=R(15), rollator=False)
    suit(o)
    leaves_on(o, 1)
    speak(o, "O3", 1.1)
    speak(o, "O4", 1.1)
    f_ga = word_f("opa", 4.666)
    f_to = word_f("opa", 5.717)
    o.arm(0, [(1, (R(-60), 0, R(10))), (max(2, f_ga - 4), (R(-60), 0, R(10))), (f_ga + 2, (R(-150), 0, R(25)))])
    hp0 = hand_world(o, 0, f_ga + 3)
    can = E.watering_can(tuple(hp0 + Vector((0, -0.05, -0.05))), 1.0)
    attach(can, o.arms[0], f_ga + 3)
    C.keys(can, "scale", [(1, (0, 0, 0)), (f_ga, (0, 0, 0)), (f_ga + 3, (1.2, 1.2, 1.2)), (f_ga + 6, (1, 1, 1))])
    pot = E.hemp_plant((0.65, -0.05, 1.04), 0.7, seed=9, name="tomate_pot", pot=(0.9, 0.4, 0.2))
    C.box((0.65, -0.27, 1.22), (0.36, 0.02, 0.12), C.clay("potlabel", (0.98, 0.96, 0.88), bump=0), pot, 0.01)
    S.sign_text("TOMATE", (0.65, -0.29, 1.19), 0.06, (0.85, 0.15, 0.15), parent=pot)
    C.keys(pot, "scale", [(1, (0, 0, 0)), (f_to - 1, (0, 0, 0)), (f_to + 2, (1.25, 1.25, 1.25)), (f_to + 5, (1, 1, 1))])
    o.arm(1, [(1, (R(-50), 0, 0)), (f_to - 3, (R(-50), 0, 0)), (f_to, (R(-85), 0, R(-35))), (f_to + 8, (R(-60), 0, 0))])
    glint(Vector((0.65, -0.4, 2.3)), f_to + 4)
    o.lids_to([(1, 0.3)])
    o.lids = []
    wink(o, f_to + 10, hold=10)
    c, tgt = cam((0.0, -5.0, 2.3), (-0.1, 0.0, 1.9), 30, [(1, (0.0, -5.2, 2.3)), (n, (0.0, -4.6, 2.25))])


def s17_gluck(n):
    """du and Opa cheer, the Chefin (bun, magenta blazer) shakes Opa's hand. Confetti."""
    E.buero()
    d = du((-1.3, -0.8, 0.0), rot_z=R(15))
    stoned_face(d, lids=0.35)
    mouth_open(d, [(1, (2.0, 1.2))])
    d.arm(0, [(1, (R(-165), 0, R(20)))])
    d.arm(1, [(1, (R(-165), 0, R(-20)))])
    bounce(d, 1, n, 6, 0.15)
    o = opa((0.0, -1.1, 0.0), rot_z=R(0))
    suit(o)
    leaves_on(o, 1)
    o.arm(0, [(1, (R(-150), 0, R(30)))])
    mouth_open(o, [(1, (1.5, 0.7))])
    c = chefin((1.4, -0.7, 0.0), seated=False, rot_z=R(-20))
    c.arm(1, [(1, (R(-150), 0, R(-30)))])
    mouth_open(c, [(1, (1.6, 1.0))])
    c.lids_to([(1, 0.1)])
    c.lids = []
    C.confetti((0.0, -0.8, 4.5), n=90, f0=1, f1=n, seed=8, spread=3.0)
    cam((0.1, -6.6, 2.3), (0.1, -0.6, 1.9), 25, [(1, (0.1, -6.8, 2.3)), (n, (0.1, -6.2, 2.3))])


def s18_garten(n):
    """Back in the Kleingarten: the Chefin waters the 'Tomaten' with Opa's can, Opa (suit, rollator) and du (red eyes)
    next to her under the fairy lights. Opa winks, thumbs up, honks."""
    E.kleingarten()
    c = chefin((0.9, 0.2, 0.0), seated=False, rot_z=R(25))
    mouth_open(c, [(1, (1.6, 0.9))])
    c.lids_to([(1, 0.35)])
    c.lids = []
    c.arm(1, [(1, (R(-80), 0, R(-55)))])
    can = can_in_hand(c, 1, 1)
    can.rotation_euler = (0, R(30), R(-10))
    water_drops(hand_world(c, 1, 1) + Vector((0.55, -0.15, -0.3)), 2, n + 4)
    d = du((-1.5, -0.4, 0.0), rot_z=R(15))
    stoned_face(d, lids=0.45)
    mouth_open(d, [(1, (1.6, 0.8))])
    smoke(head_world(d) + Vector((-0.75, -0.1, 0.5)), 8, n, every=14, s=0.16)
    o = opa((-0.3, -0.5, 0.0), rot_z=R(5))
    suit(o)
    f_end = seg_f("END")
    o.arm(0, [(1, (R(-50), 0, 0)), (f_end - 10, (R(-50), 0, 0)), (f_end - 4, (R(-150), 0, R(30)))])
    wink(o, f_end - 2, hold=12)
    honk(o, f_end + 6, 2)
    for f in range(10, f_end - 30, 30):
        honk(o, f, 1)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_end + 4, (R(-44), 0, R(4))), (f_end + 16, (R(-50), 0, 0))])
    mouth_open(o, [(1, (1.5, 0.7))])
    cam((-0.2, -7.0, 2.3), (-0.1, 0.6, 1.7), 25, [(1, (-0.2, -7.6, 2.3)), (f_end - 10, (0.0, -6.4, 2.2)),
                                                (n, (0.0, -6.0, 2.2))])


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
    for ob in C.bpy.data.objects:   # no toon outline on tiny veins / water drops / tears
        if ob.name.startswith(("vein", "drop", "tear")) and "hull" in ob.modifiers:
            ob.modifiers.remove(ob.modifiers["hull"])
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
