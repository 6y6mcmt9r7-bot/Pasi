"""EP14 'Wenn du auf Ketamin bist und ins Schwimmbad musst' – shot builder (Blender, clay look, 24 fps).

EP01 style, extra silly. Usage: python shots_ep14.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du (blue swim shorts; on Ketamin: heavy lids, eyes drifting
apart, slack mouth, slow head roll, a dot of powder on the nose; tips over into the pool like a plank, floats as a
starfish, suddenly stands on the ten-metre board), Opa Heinz (red trunks, flat cap, orange Schwimmfluegel, chest hair;
slowly flirts with the aqua-gym trainer, rides his rollator up the tower ladder, 'Ich bin der Turmspringer. Seit
1971.', cannonball), Gertrud (aqua-gym trainer: pink swimsuit, flower swim cap, pearls), two more Omis, the
Bademeister (red shirt 'BADEMEISTER', yellow shorts, whistle, moustache, shades on the forehead).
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
import sets_ep14 as E  # noqa: E402
import timeline_ep14 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, mouth_open, plain_lids, setup_render)
from shots_ep05 import glint, dazed, loll  # noqa: E402
from shots_ep06 import at_origin  # noqa: E402
from shots_ep07 import bounce, hearts_ring, hearts_up, hug  # noqa: E402
from sets_ep04 import horn  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep14-schwimmbad", "audio")
SEGS, _ = T.layout()
RANGES = {r["shot"]: r for r in T.shot_ranges()[0]}
SHOT = None
IN_Z = E.IN_Z
TW = E.TOWER
DU_SKIN = (0.80, 0.50, 0.32)
OPA_SKIN = (0.88, 0.62, 0.48)
GERT_SKIN = (0.95, 0.78, 0.68)
BM_SKIN = (0.86, 0.6, 0.45)


def F(t):
    return int(round(t * FPS)) + 1


def seg_f(seg_id):
    return F(SEGS[seg_id]["start"] - SHOT["start"])


def seg_end_f(seg_id):
    return F(SEGS[seg_id]["end"] - SHOT["start"])


def word_f(src, word_start):
    for sid, s in SEGS.items():
        if s["src"] == src and s["src_start"] - 0.05 <= word_start < s["src_end"]:
            return F(s["start"] + word_start - s["src_start"] - SHOT["start"])
    raise KeyError(word_start)


def wn(t):
    return word_f("narrator", t)


def wo(t):
    return word_f("opa", t)


def wt(t):
    return word_f("trainerin", t)


def wb(t):
    return word_f("bademeister", t)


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
HIDE = ("hem", "hood", "string", "aglet", "pocket", "placket", "button", "collar", "sleevecuff", "cuff",
        "breastpocket", "tie", "knot")


def swim(c, skin, trunks=None, suit=False, seated=False):
    """Swimwear: bare arms/legs/feet, hoodie/cardigan bits hidden; trunks (colour) or a swimsuit (torso keeps the
    top colour)."""
    bare = C.clay(c.name + "_bare", skin, sss=0.3, bump=0.02)
    for ob in c.root.children_recursive:
        if ob.type != 'MESH':
            continue
        base = ob.name.split(".")[0]
        if base in HIDE:
            ob.hide_render = ob.hide_viewport = True
            continue
        if not ob.data.materials:
            continue
        mn = ob.data.materials[0].name.split(".")[0]
        if mn in (c.name + "_pants", c.name + "_shoe", c.name + "_shoeup", "sole"):
            ob.data.materials[0] = bare
        elif mn in (c.name + "_top", c.name + "_topd"):
            if suit and base.startswith(c.name + "_torso"):
                continue
            ob.data.materials[0] = bare
    if trunks:
        def build():
            tw, td = c.torso.dimensions.x, c.torso.dimensions.y
            tm = C.clay(c.name + "_trunks", trunks, bump=0.04, rough=0.6)
            C.box((0, 0, 0.62), (tw * 1.04, td * 1.05, 0.34), tm, c.body, bevel=0.14, name="trunks")
            for sx in (-0.21, 0.21):
                if seated:
                    C.capsule((sx, 0, 0.55), (sx, -0.3, 0.53), 0.175, tm, c.body, "trunkleg")
                else:
                    C.capsule((sx, 0, 0.44), (sx, 0, 0.62), 0.177, tm, c.body, "trunkleg")
            C.box((0, -td * 0.53, 0.76), (0.1, 0.02, 0.06), C.clay("drawstring", (0.98, 0.98, 0.98), bump=0),
                  c.body, 0.01, name="drawstr")
        at_origin(c, build)


def powder(c, f_on=1):
    """A dot of white powder on the nose tip."""
    holder = []

    def build():
        holder.append(C.sphere((0.02, -0.8, c.hz - 0.06), 0.045, (1.2, 0.6, 0.8),
                               C.clay("powder", (1, 1, 1), bump=0.2), c.head, seg=12, name="powderdot"))
    at_origin(c, build)
    if f_on > 1:
        C.keys(holder[0], "scale", [(1, (0, 0, 0)), (f_on - 1, (0, 0, 0)), (f_on + 1, (1.2, 0.6, 0.8))])
    return holder[0]


def chest_hair(c, rgb=(0.95, 0.95, 0.93)):
    def build():
        rnd = random.Random(7)
        fy = -c.torso.dimensions.y / 2 - 0.005
        m = C.clay("chesthair", rgb, bump=0.1)
        for i in range(14):
            C.sphere((rnd.uniform(-0.26, 0.26), fy, c.bz + rnd.uniform(0.55, 0.9)), 0.05, (1, 0.45, 1), m, c.body,
                     seg=10, name="chesthair")
    at_origin(c, build)


def du_s(loc=(0, 0, 0), rot_z=0.0, pw=True, f_pw=1, **k):
    d = du(loc, rot_z=rot_z, **k)
    swim(d, DU_SKIN, (0.1, 0.4, 0.95), seated=k.get("seated", False))
    if pw:
        powder(d, f_pw)
    return d


def opa_s(loc=(0, 0, 0), rot_z=0.0, rollator=False, floats=True, pw=True, f_pw=1, **k):
    o = opa(loc, rot_z=rot_z, rollator=rollator, **k)
    swim(o, OPA_SKIN, (0.9, 0.12, 0.15))
    chest_hair(o)
    if floats:
        E.schwimmfluegel(o)
    if pw:
        powder(o, f_pw)
    return o


def gertrud(loc=(0, 0, 0), rot_z=0.0, **k):
    """Aqua-gym trainer: pink swimsuit with white dots, flower swim cap, pearls, red lips."""
    k.setdefault("lids", 0.1)
    g = Char("gertrud", loc, skin=GERT_SKIN, top=(0.98, 0.32, 0.58), pants=(0.98, 0.32, 0.58),
             shoes=(0.3, 0.3, 0.3), hair='bun', hair_col=(0.9, 0.9, 0.92), outfit='suit', pupils=0.09,
             iris=(0.3, 0.55, 0.9), seed=151, rot_z=rot_z, **k)
    swim(g, GERT_SKIN, suit=True)

    def build():
        E.flower_cap(g)
        fy = -g.torso.dimensions.y / 2 - 0.01
        rnd = random.Random(2)
        for i in range(9):
            C.sphere((rnd.uniform(-0.4, 0.4), fy, g.bz + rnd.uniform(0.2, 0.85)), 0.055, (1, 0.4, 1),
                     C.clay("suitdot", (1, 1, 1), bump=0), g.body, seg=10, name="suitdot")
        for i in range(14):
            a = R(200 + i * 140 / 13)
            C.sphere((0.33 * math.cos(a), 0.3 * math.sin(a) + 0.02, g.bz + 1.0 - 0.06 * math.sin(a + R(90)) ** 2),
                     0.045, (1, 1, 1), C.clay("pearl", (0.98, 0.97, 0.94), gloss=True), g.body, seg=10, name="pearl")
    at_origin(g, build)
    return g


def omi(loc, idx=1, rot_z=0.0, **k):
    suits = [(0.3, 0.5, 0.95), (0.25, 0.75, 0.55), (0.65, 0.4, 0.9)]
    caps = [(1.0, 0.85, 0.2), (0.98, 0.98, 1.0), (0.55, 0.85, 1.0)]
    skins = [(0.93, 0.74, 0.62), (0.85, 0.62, 0.5), (0.95, 0.8, 0.72)]
    k.setdefault("lids", 0.2)
    o = Char("omi%d" % idx, loc, skin=skins[idx % 3], top=suits[idx % 3], pants=suits[idx % 3], shoes=(0.3, 0.3, 0.3),
             hair='bun', hair_col=(0.85, 0.85, 0.88), outfit='suit', pupils=0.085, glasses=idx % 2 == 0,
             seed=160 + idx, rot_z=rot_z, **k)
    swim(o, skins[idx % 3], suit=True)
    at_origin(o, lambda: E.flower_cap(o, base=caps[idx % 3], seed=idx + 5))
    return o


def bademeister(loc=(0, 0, 0), rot_z=0.0, seated=False, **k):
    """Red shirt 'BADEMEISTER', yellow shorts, whistle on a cord, moustache, shades pushed up on the forehead."""
    k.setdefault("lids", 0.3)
    b = Char("bademeister", loc, skin=BM_SKIN, top=(0.9, 0.12, 0.12), pants=(0.9, 0.12, 0.12), shoes=(0.3, 0.3, 0.3),
             hair='neat', hair_col=(0.3, 0.18, 0.08), mustache=(0.3, 0.18, 0.08), outfit='tshirt', belly=1.3,
             pupils=0.085, seed=171, seated=seated, rot_z=rot_z, **k)
    swim(b, BM_SKIN, (1.0, 0.82, 0.1), suit=True, seated=seated)
    hold = {}

    def build():
        td = b.torso.dimensions.y
        fy = -td / 2
        S.sign_text("BADEMEISTER", (0, fy - 0.02, b.bz + 0.72), 0.1, (1, 1, 1), parent=b.body)
        C.torus((0, 0, b.bz + 1.0), 0.3, 0.014, C.clay("cord", (0.1, 0.1, 0.12), bump=0), b.body, name="cord")
        capsule_m = C.clay("cord", (0.1, 0.1, 0.12), bump=0)
        C.capsule((0.12, fy + 0.05, b.bz + 0.98), (0.1, fy - 0.03, b.bz + 0.62), 0.012, capsule_m, b.body, "cordd")
        wm = C.clay("whistle", (1.0, 0.85, 0.05), gloss=True)
        hold["chest"] = C.box((0.1, fy - 0.06, b.bz + 0.58), (0.16, 0.1, 0.09), wm, b.body, 0.03, "whistle")
        hold["mouth"] = C.box((0.0, -0.86, b.hz - 0.3), (0.2, 0.16, 0.1), wm, b.head, 0.03, "whistlem")
        for sx in (-0.23, 0.23):
            C.sphere((sx, -0.5, b.hz + 0.5), 0.17, (1.1, 0.4, 0.7), C.clay("shadesblack", (0.03, 0.03, 0.04),
                                                                          gloss=True), b.head, seg=16, name="shades")
        C.capsule((-0.1, -0.53, b.hz + 0.52), (0.1, -0.53, b.hz + 0.52), 0.02, C.clay("shadesblack", (0.03, 0.03, 0.04),
                                                                                      gloss=True), b.head, "shadesb")
    at_origin(b, build)
    b.whistle_chest, b.whistle_mouth = hold["chest"], hold["mouth"]
    C.keys(b.whistle_mouth, "scale", [(1, (0, 0, 0))])
    return b


def blow(b, f0, f1):
    """Whistle in the mouth from f0 to f1 (cheeks puffed)."""
    C.keys(b.whistle_mouth, "scale", [(f0 - 1, (0, 0, 0)), (f0, (1, 1, 1)), (f1, (1, 1, 1)), (f1 + 1, (0, 0, 0))])
    C.keys(b.whistle_chest, "scale", [(1, (1, 1, 1)), (f0 - 1, (1, 1, 1)), (f0, (0, 0, 0)), (f1, (0, 0, 0)),
                                      (f1 + 1, (1, 1, 1))])
    mouth_open(b, [(f0 - 1, (1, 1)), (f0, (0.5, 0.5)), (f1, (0.5, 0.5)), (f1 + 1, (1, 1))])


def angry(c, f=1, d=0.06):
    for b, sgn in zip(c.brows, (1, -1)):
        C.key_idx(b, "location", 2, [(f, b.location[2] - d)])
        C.key_idx(b, "rotation_euler", 1, [(f, R(14) * sgn)])


def brow_wiggle(c, frames, d=0.09):
    for b in c.brows:
        z0 = b.location[2]
        pairs = [(1, z0)]
        for f in frames:
            pairs += [(f, z0), (f + 3, z0 + d), (f + 6, z0), (f + 9, z0 + d), (f + 12, z0)]
        C.key_idx(b, "location", 2, sorted(set(pairs)))


def blush(c, f0, k=2.0):
    for ob in c.head.children:
        if ob.name.startswith("blush"):
            s = ob.scale.copy()
            C.keys(ob, "scale", [(1, tuple(s)), (f0, tuple(s)), (f0 + 6, (s.x * k, s.y * 1.2, s.z * k))])
            ob.data.materials[0] = C.clay("blushhot", (1.0, 0.35, 0.45), bump=0)


def k_face(c, f0=1, strength=1.0, n=100, roll=True):
    dazed(c, f0, strength)
    if roll:
        loll(c, f0, f0 + n + 20, amp=6.0 * strength, period=44)


def in_hand(c, side, obj_fn, f=1, off=(0, -0.12, 0.1)):
    hp = hand_world(c, side, f)
    obj = obj_fn(tuple(hp + Vector(off)))
    attach(obj, c.arms[side], f)
    return obj


def aqua_arms(c, f0, f1, period=14, phase=0, slow=False):
    """Aqua-gym: arms up / out in a rhythm."""
    for i, f in enumerate(range(f0 + phase, f1 + period, period // 2)):
        up = i % 2 == 0
        c.arm(0, [(f, (R(-155), 0, R(-38))) if up else (f, (R(-20), 0, R(70)))])
        c.arm(1, [(f, (R(-155), 0, R(38))) if up else (f, (R(-20), 0, R(-70)))])


def floater(c, center, ang, r_out=3.1, spin=None, z=-0.12):
    """Lay c on its back on the water like a starfish, head towards `center`, arms spread. Returns the pivot."""
    piv = C.empty((center[0], center[1], 0), "floatpiv")
    piv.rotation_euler = (0, 0, ang)
    c.root.parent = piv
    c.root.matrix_parent_inverse.identity()
    c.root.location = (0, -r_out, z)
    c.root.rotation_euler = (R(-90), 0, 0)
    c.arm(0, [(1, (R(-10), R(95), 0))])
    c.arm(1, [(1, (R(-10), R(-95), 0))])
    if spin:
        C.keys(piv, "rotation_euler", [(1, (0, 0, ang)), (spin[0], (0, 0, ang + spin[1]))])
        C.set_linear(piv)
    return piv


def lone_float(c, center, ang=0.0, spin=None, z=-0.15):
    """Single starfish around its own middle."""
    return floater(c, center, ang, r_out=1.3, spin=spin, z=z)


# ------------------------------------------------------------ shots ---
def s01_ketamin(n):
    """Front deck by the bench: Opa (Schwimmfluegel, cap) holds up the little 'K' bag, both take a sniff – lids drop,
    eyes drift apart, a powder dot on each nose."""
    E.pool()
    d = du_s((-0.85, -2.2, 0.0), rot_z=R(22), pw=True)
    o = opa_s((0.95, -2.2, 0.0), rot_z=R(-22), pw=True)
    f_k = wn(1.08)
    o.arm(0, [(1, (R(-20), 0, 0)), (6, (R(-95), 0, R(20)))])
    bag = in_hand(o, 0, E.k_bag, 6, off=(0.0, -0.15, 0.18))
    C.keys(bag, "scale", [(1, (1, 1, 1))])
    for c, sgn, dly in ((d, -1, 0), (o, 1, 4)):
        f = f_k + dly
        C.key_idx(c.head, "rotation_euler", 2, [(1, 0), (f - 8, 0), (f - 3, R(28) * sgn), (f + 3, R(28) * sgn),
                                                (f + 8, 0)])
        C.key_idx(c.head, "rotation_euler", 0, [(1, 0), (f - 3, R(14)), (f + 3, R(14)), (f + 8, 0)])
        for ob in c.head.children:
            if ob.name.startswith("powderdot"):
                C.keys(ob, "scale", [(1, (0, 0, 0)), (f, (0, 0, 0)), (f + 2, (1.2, 0.6, 0.8))])
        c.lids_to([(1, 0.2), (f + 4, 0.2), (f + 9, 0.55)])
        c.lids = []
        c.pupil_size([(1, 1.0), (f + 4, 1.0), (f + 9, 1.45)])
        pu = c.pupils
        C.keys(pu[0], "rotation_euler", [(1, (0, 0, 0)), (f + 6, (0, 0, 0)), (f + 12, (R(-6), 0, R(16)))])
        C.keys(pu[1], "rotation_euler", [(1, (0, 0, 0)), (f + 6, (0, 0, 0)), (f + 12, (R(8), 0, R(-14)))])
        mouth_open(c, [(1, (1, 1)), (f + 8, (1, 1)), (f + 13, (0.9, 1.5))])
        loll(c, f + 10, n + 30, amp=5, period=40)
    cam((0.05, -8.6, 2.35), (0.05, -2.2, 1.75), 30, [(1, (0.05, -8.9, 2.35)), (n, (0.05, -7.7, 2.3))])


def s02_weitweg(n):
    """'Alles ist ganz weit weg.' – dolly zoom: du and Opa stay the same size, the whole hall rushes away behind
    them."""
    E.pool()
    d = du_s((-0.55, -2.0, 0.0), rot_z=R(8))
    o = opa_s((0.75, -2.15, 0.0), rot_z=R(-8))
    for c in (d, o):
        k_face(c, 1, n=n)
    c, _ = cam((0.1, -13.0, 2.3), (0.1, -2.0, 1.75), 60,
               [(1, (0.1, -13.0, 2.3)), (n, (0.1, -4.9, 1.95))])
    c.data.lens = 60
    c.data.keyframe_insert("lens", frame=1)
    c.data.lens = 17
    c.data.keyframe_insert("lens", frame=n)


def s03_senioren(n):
    """'Und heute ist Seniorenschwimmen.' – wide: Gertrud leads aqua gym in the pool, three Omis follow (slowly)."""
    E.pool()
    g = gertrud((0.0, 4.2, IN_Z))
    aqua_arms(g, 1, n + 10, period=14)
    for i, (x, y, ph) in enumerate(((-2.2, 5.6, 3), (2.1, 5.8, 5), (-0.4, 7.2, 7))):
        om = omi((x, y, IN_Z), idx=i, rot_z=R(-10 * x))
        aqua_arms(om, 1, n + 10, period=14, phase=ph)
    cam((0.3, -6.0, 3.9), (0.0, 5.0, 0.8), 28, [(1, (0.3, -6.3, 4.0)), (n, (0.25, -5.4, 3.7))])


def s04_normal(n):
    """'Du musst normal wirken. Easy.' – du at the pool edge, stiff as a board, glassy eyes, slow-motion thumbs up
    on 'Easy'."""
    E.pool()
    d = du_s((0.0, -0.6, 0.0))
    k_face(d, 1, n=n, roll=False)
    f_ea = wn(8.04)
    d.arm(1, [(1, (R(-6), 0, R(-2))), (f_ea - 1, (R(-6), 0, R(-2))), (f_ea + 12, (R(-150), 0, R(-30)))])
    d.arm(0, [(1, (R(-4), 0, R(2)))])
    for i, f in enumerate(range(1, n + 20, 18)):
        C.key_idx(d.root, "rotation_euler", 0, [(f, R(3) if i % 2 else R(-2))])
    g = gertrud((-1.6, 5.0, IN_Z))
    aqua_arms(g, 1, n + 10)
    om = omi((1.8, 5.8, IN_Z), idx=0)
    aqua_arms(om, 1, n + 10, phase=5)
    cam((0.25, -5.4, 2.2), (0.0, -0.6, 1.7), 32, [(1, (0.25, -5.6, 2.2)), (n, (0.25, -5.0, 2.15))])


def s05_umkippen(n):
    """'Deine Beine sehen das anders.' – side view: du tips over backwards, stiff like a plank, into the pool. Splash."""
    E.pool()
    d = du_s((0.0, -0.5, 0.0))
    k_face(d, 1, n=n, roll=False)
    d.arm(0, [(1, (R(-4), 0, R(2)))])
    d.arm(1, [(1, (R(-4), 0, R(-2)))])
    f_b = wn(8.80)
    f_a = wn(9.68)
    f_s = seg_end_f("N6") + 4
    C.key_idx(d.root, "rotation_euler", 0, [(1, 0), (f_b, R(2)), (f_b + 6, R(-4)), (f_a, R(-14)),
                                            (f_s - 4, R(-60)), (f_s, R(-92))])
    C.key_idx(d.root, "location", 2, [(1, 0.0), (f_s, 0.0), (f_s + 5, -0.75), (f_s + 14, -0.35)])
    C.key_idx(d.root, "location", 1, [(1, -0.5), (f_s - 2, -0.5), (f_s + 5, -0.25)])
    mouth_open(d, [(f_a, (0.9, 1.5)), (f_s - 3, (1.2, 2.0))])
    E.splash((0.0, 1.0), f_s, n=34, h=2.6, spread=1.9, seed=3)
    E.splash((0.0, 1.9), f_s + 1, n=14, h=1.6, spread=1.0, seed=4)
    g = gertrud((-2.4, 6.0, IN_Z), rot_z=R(30))
    aqua_arms(g, 1, n + 10)
    cam((4.3, -1.6, 1.5), (0.0, 0.3, 0.9), 30, [(1, (4.4, -1.8, 1.55)), (n, (4.0, -1.4, 1.45))])


def s06_rand(n):
    """Bademeister on his high chair, furious, whistle raised, pointing: 'Ey! Nicht vom Rand springen!'"""
    E.pool()
    b = bademeister((E.CHAIR.x, E.CHAIR.y - 0.05, E.CHAIR.z - 0.42), rot_z=R(-28), seated=True)
    speak(b, "B1a", 1.2)
    speak(b, "B1b", 1.2)
    angry(b)
    b.lids_to([(1, 0.0)])
    b.lids = []
    b.pupil_size([(1, 0.7)])
    f_sp = wb(1.52)
    b.arm(1, [(1, (R(-20), 0, 0)), (4, (R(-100), 0, R(-35))), (f_sp, (R(-100), 0, R(-35))),
              (f_sp + 3, (R(-112), 0, R(-25))), (f_sp + 6, (R(-100), 0, R(-35)))])
    b.arm(0, [(1, (R(-20), 0, 0)), (5, (R(-140), 0, R(25)))])
    C.key_idx(b.body, "location", 2, [(1, 0.0), (3, 0.08), (6, 0.0)])
    cam((-5.7, -3.4, 2.9), (-7.0, 2.0, 3.3), 30, [(1, (-5.6, -3.6, 2.9)), (n, (-5.9, -2.8, 3.0))])


def s07_seestern(n):
    """Top-down: du floats on his back like a starfish, arms spread, blissful, slowly turning. Ripples."""
    E.pool()
    d = du_s()
    k_face(d, 1, n=n, roll=False)
    mouth_open(d, [(1, (1.5, 0.8))])
    lone_float(d, (0.0, 4.4), ang=R(-20), spin=(n + 30, R(55)))
    for f in (1, 14, 28):
        E.ripple((0.0, 4.4), f, f + 26, r1=2.0)
    cam((0.0, 3.5, 9.3), (0.0, 4.4, 0.0), 30, [(1, (0.0, 3.5, 9.4)), (n, (0.0, 3.7, 8.4))])


def s08_armehoch(n):
    """Gertrud, chirpy, in the pool: 'Und jetzt alle die Arme hoch!' – two Omis raise their arms slowly; behind
    them du drifts by as a starfish."""
    E.pool()
    g = gertrud((0.0, 4.0, IN_Z), rot_z=R(-5))
    speak(g, "G1")
    f_ar = wt(1.12)
    f_ho = wt(1.44)
    g.arm(0, [(1, (R(-20), 0, R(60))), (f_ar, (R(-60), 0, R(50))), (f_ho + 2, (R(-155), 0, R(-38)))])
    g.arm(1, [(1, (R(-20), 0, R(-60))), (f_ar, (R(-60), 0, R(-50))), (f_ho + 2, (R(-155), 0, R(38)))])
    bounce(g, f_ho, n + 6, 8, 0.06)
    for i, (x, y, dl) in enumerate(((-1.9, 5.5, 8), (1.9, 5.7, 14))):
        om = omi((x, y, IN_Z), idx=i, rot_z=R(-8 * x))
        om.arm(0, [(1, (R(-20), 0, R(40))), (f_ho + dl, (R(-20), 0, R(40))), (f_ho + dl + 14, (R(-155), 0, R(-38)))])
        om.arm(1, [(1, (R(-20), 0, R(-40))), (f_ho + dl, (R(-20), 0, R(-40))), (f_ho + dl + 14, (R(-155), 0, R(38)))])
    d = du_s()
    k_face(d, 1, n=n, roll=False)
    piv = lone_float(d, (-4.0, 8.4), ang=R(70), spin=(n + 20, R(40)))
    C.keys(piv, "location", [(1, (-4.2, 8.4, 0)), (n, (-1.6, 8.6, 0))])
    cam((0.3, -2.4, 1.7), (0.0, 4.6, 1.05), 30, [(1, (0.3, -2.6, 1.7)), (n, (0.3, -2.0, 1.65))])


def s09_undopa(n):
    """'Und Opa?' – Opa glides through the water towards Gertrud, Schwimmfluegel, cap, half-shut eyes.
    'Opa klaert die Trainerin.' – eyebrow wiggle."""
    E.pool()
    g = gertrud((-0.5, 3.9, IN_Z), rot_z=R(15))
    aqua_arms(g, 1, n + 10)
    o = opa_s((3.6, 3.8, IN_Z), rot_z=R(30))
    k_face(o, 1, strength=0.6, n=n)
    walk(o, [(1, (3.8, 3.85, IN_Z)), (n, (1.2, 3.75, IN_Z))], bob=0.0, step=40)
    f_kl = wn(12.72)
    brow_wiggle(o, [f_kl - 2])
    mouth_open(o, [(1, (0.9, 1.5)), (f_kl - 3, (0.9, 1.5)), (f_kl, (1.6, 0.6))])
    C.key_idx(o.head, "rotation_euler", 2, [(1, R(10)), (f_kl - 4, R(10)), (f_kl + 4, R(-25))])
    om = omi((-2.6, 6.0, IN_Z), idx=2)
    aqua_arms(om, 1, n + 10, phase=4)
    E.ripple((3.0, 3.8), 1, 30, r1=1.4)
    E.ripple((2.0, 3.8), 20, 50, r1=1.4)
    cam((0.9, -2.5, 1.65), (0.9, 3.8, 1.0), 30, [(1, (0.9, -2.7, 1.65)), (n, (0.8, -2.2, 1.6))])


def _flirt_pair(o_rot=R(-55), g_rot=R(50)):
    g = gertrud((-0.6, 3.8, IN_Z), rot_z=g_rot)
    o = opa_s((0.6, 3.8, IN_Z), rot_z=o_rot)
    return o, g


def s10_schoenefrau(n):
    """Two-shot in the water: Opa, very slow and smooth: 'Hallo schoene Frau.' (eyebrows) 'Schwimmst du oefter
    hier?' – Gertrud glances over, blushing."""
    E.pool()
    o, g = _flirt_pair()
    k_face(o, 1, strength=0.55, n=n)
    speak(o, "O1", 0.8)
    speak(o, "O2", 0.8)
    brow_wiggle(o, [wo(0.96), wo(2.8)])
    o.arm(1, [(1, (R(-20), 0, 0)), (wo(0.16), (R(-20), 0, 0)), (wo(0.96), (R(-80), 0, R(-50)))])
    g.lids_to([(1, 0.15)])
    g.lids = []
    g.look([(1, (0, 0)), (wo(0.96), (0, 0)), (wo(0.96) + 4, (-25, 0))])
    C.key_idx(g.head, "rotation_euler", 2, [(1, 0), (wo(0.96), 0), (wo(0.96) + 8, R(-22))])
    blush(g, wo(2.8))
    mouth_open(g, [(1, (1, 1)), (wo(2.8), (1, 1)), (wo(2.8) + 6, (1.5, 0.7))])
    g.arm(0, [(1, (R(-20), 0, R(50)))])
    g.arm(1, [(1, (R(-20), 0, R(-50)))])
    cam((0.0, -1.2, 1.45), (0.0, 3.8, 1.05), 30, [(1, (0.0, -1.5, 1.45)), (n, (0.0, -0.8, 1.4))])


def s11_langsam(n):
    """Gertrud close-up, giggling, hand at her cheek: 'Heinz du bist ja ganz langsam.'"""
    E.pool()
    g = gertrud((0.0, 3.8, IN_Z), rot_z=R(-25))
    speak(g, "G2")
    g.lids_to([(1, 0.3)])
    g.lids = []
    blush(g, 1, 2.2)
    g.arm(1, [(1, (R(-20), 0, R(-40))), (6, (R(-150), 0, R(-40)))])
    g.arm(0, [(1, (R(-20), 0, R(40)))])
    for i, f in enumerate(range(4, n + 6, 4)):
        C.key_idx(g.body, "location", 2, [(f, 0.04 if i % 2 else 0.0)])
    hearts_up(head_world(g) + Vector((0.4, -0.2, 0.7)), 8, n + 10, every=9, s=0.35, spread=0.5)
    hw = head_world(g)
    cam((hw.x - 0.9, hw.y - 3.3, hw.z - 0.05), (hw.x - 0.05, hw.y, hw.z - 0.45), 30,
        [(1, (hw.x - 1.0, hw.y - 3.5, hw.z - 0.05)), (n, (hw.x - 0.85, hw.y - 3.0, hw.z - 0.05))])


def s12_geniesse(n):
    """Opa close-up, ultra slow: 'Ich bin nicht langsam.' … 'Ich geniesse.' – eyes close in bliss, head tilts
    back; hearts drift over from Gertrud."""
    E.pool()
    o = opa_s((0.0, 3.8, IN_Z), rot_z=R(28))
    k_face(o, 1, strength=0.6, n=n, roll=False)
    speak(o, "O3", 0.8)
    speak(o, "O4", 0.8)
    f_ge = wo(5.88)
    o.lids_to([(1, 0.5), (f_ge, 0.5), (f_ge + 10, 0.85)])
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (f_ge, 0), (f_ge + 14, R(-12))])
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (f_ge, 0), (f_ge + 14, R(8))])
    mouth_open(o, [(seg_end_f("O4") + 1, (1.6, 0.55))])
    brow_wiggle(o, [wo(4.4)])
    hearts_up(head_world(o) + Vector((-0.9, -0.2, 0.5)), f_ge, n + 10, every=5, s=0.4, spread=0.8)
    hw = head_world(o)
    cam((hw.x + 0.9, hw.y - 3.3, hw.z - 0.05), (hw.x + 0.05, hw.y, hw.z - 0.45), 30,
        [(1, (hw.x + 1.0, hw.y - 3.5, hw.z - 0.05)), (n, (hw.x + 0.8, hw.y - 2.9, hw.z - 0.05))])


def du_on_board(x_off=0.0, y_off=0.45, rot_z=0.0, **k):
    return du_s((TW.x + x_off, E.TOWER_EDGE_Y + y_off, TW.z), rot_z=rot_z, **k)


def s13_zehner(n):
    """Suspense: low wide shot from the water: the ten-metre tower, du tiny at the very edge."""
    E.pool()
    d = du_on_board()
    k_face(d, 1, n=n)
    for i, (x, y) in enumerate(((-1.5, 4.5), (1.0, 5.6))):
        om = omi((x, y, IN_Z), idx=i)
        om.look([(1, (0, 30))])
        C.key_idx(om.head, "rotation_euler", 0, [(1, R(-25))])
    c, _ = cam((1.6, -1.2, 0.7), (3.3, 10.4, 6.4), 26, [(1, (1.5, -1.6, 0.75)), (n, (1.8, 0.2, 0.9))])
    C.shake(c, n // 2, n, amp=0.006, seed=4)


def s14_hochgekommen(n):
    """'Wie bist du hier hochgekommen?' – over du's shoulder: toes over the edge, the pool tiny far below; he sways."""
    E.pool()
    d = du_on_board(y_off=0.32)
    k_face(d, 1, n=n)
    d.look([(1, (0, -35))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, R(16))])
    for i, f in enumerate(range(1, n + 20, 10)):
        C.key_idx(d.root, "rotation_euler", 0, [(f, R(5) if i % 2 else R(-3))])
    for i, (x, y) in enumerate(((-1.5, 4.5), (1.0, 5.6))):
        om = omi((x, y, IN_Z), idx=i)
        C.key_idx(om.head, "rotation_euler", 0, [(1, R(-25))])
    c, _ = cam((TW.x + 2.5, E.TOWER_EDGE_Y + 1.9, TW.z + 2.1), (TW.x - 0.5, 5.0, 0.0), 24,
               [(1, (TW.x + 2.55, E.TOWER_EDGE_Y + 2.0, TW.z + 2.15)), (n, (TW.x + 2.35, E.TOWER_EDGE_Y + 1.6, TW.z + 2.0))])
    C.shake(c, 1, n, amp=0.01, seed=6)


def s15_runter(n):
    """Bademeister below, whistle, pointing up at the tower: 'Runter da! Sofort!'"""
    E.pool()
    b = bademeister((1.4, -0.9, 0.0), rot_z=R(15))
    speak(b, "B2a", 1.2)
    speak(b, "B2b", 1.2)
    angry(b)
    b.lids_to([(1, 0.0)])
    b.lids = []
    b.pupil_size([(1, 0.7)])
    b.look([(1, (0, 25))])
    C.key_idx(b.head, "rotation_euler", 0, [(1, R(-14))])
    f_so = wb(3.12)
    b.arm(1, [(1, (R(-20), 0, 0)), (4, (R(-170), 0, R(-10))), (f_so, (R(-170), 0, R(-10))), (f_so + 3, (R(-178), 0, R(-4))),
              (f_so + 6, (R(-170), 0, R(-10)))])
    b.arm(0, [(1, (R(-20), 0, 0)), (6, (R(-95), 0, R(40)))])
    blow(b, seg_end_f("B2a") + 1, seg_f("B2b") - 1)
    b.sweat(2)
    C.key_idx(b.body, "location", 2, [(f_so, 0.0), (f_so + 3, 0.12), (f_so + 7, 0.0)])
    c, _ = cam((0.9, -5.6, 1.0), (1.6, -0.9, 2.5), 30, [(1, (0.9, -5.8, 1.0)), (n, (1.0, -5.0, 1.0))])
    C.shake(c, f_so, n, amp=0.015, seed=3)


def s16_chat(n):
    """du on the board types on his phone at a glacial pace (the chat comes in post)."""
    E.pool()
    d = du_on_board()
    k_face(d, 1, n=n)
    d.arm(0, [(1, (R(-80), 0, R(25)))])
    d.arm(1, [(1, (R(-78), 0, R(-25)))])
    in_hand(d, 0, C.phone, 1, off=(0.15, -0.15, 0.1))
    for f in range(1, n + 4, 4):
        d.arm(1, [(f, (R(-78 + (6 if (f // 4) % 2 else 0)), 0, R(-25)))])
    d.look([(1, (-10, -30))])
    hw = head_world(d)
    cam((hw.x - 1.2, hw.y - 3.5, hw.z + 0.3), (hw.x - 0.1, hw.y, hw.z - 0.7), 30,
        [(1, (hw.x - 1.3, hw.y - 3.7, hw.z + 0.3)), (n, (hw.x - 1.1, hw.y - 3.2, hw.z + 0.25))])


def s17_regelt(n):
    """'Heinz regelt.' – Opa in the water turns to camera, one eyebrow up, slow nod, glint."""
    E.pool()
    o = opa_s((0.0, 3.8, IN_Z), rot_z=R(35))
    k_face(o, 1, strength=0.5, n=n, roll=False)
    C.key_idx(o.root, "rotation_euler", 2, [(1, R(35)), (10, R(0))])
    b = o.brows[1]
    C.key_idx(b, "location", 2, [(1, b.location[2]), (8, b.location[2] + 0.12)])
    o.nod(10, 22, amp=0.12, period=10)
    mouth_open(o, [(1, (1, 1)), (10, (1.6, 0.55))])
    glint(head_world(o) + Vector((0.4, -0.7, 0.2)), 14)
    hw = head_world(o)
    cam((hw.x + 0.3, hw.y - 3.2, hw.z - 0.05), (hw.x, hw.y, hw.z - 0.4), 30,
        [(1, (hw.x + 0.3, hw.y - 3.3, hw.z - 0.05)), (n, (hw.x + 0.3, hw.y - 2.8, hw.z - 0.05))])


def s18_leiter(n):
    """'Ploetzlich faehrt was die Leiter hoch.' – side view of the tower ladder: Opa rides up on his rollator like a
    lift, cap, floats, honk honk."""
    E.pool()
    o = opa_s((TW.x, E.LADDER_Y + 1.0, 0.0), rot_z=R(0), rollator=True)
    k_face(o, 1, strength=0.5, n=n, roll=False)
    z1 = TW.z
    C.key_idx(o.root, "location", 2, [(1, 0.6), (n - 6, z1 + 0.3)])
    honk(o, 12, 1)
    honk(o, 26, 2)
    for f in range(1, n + 6, 3):
        C.key_idx(o.body, "rotation_euler", 1, [(f, R(2) if (f // 3) % 2 else R(-2))])
    c, tgt = cam((TW.x - 5.6, E.LADDER_Y + 0.9, 2.0), (TW.x, E.LADDER_Y + 1.0, 2.0), 28,
                 [(1, (TW.x - 5.6, E.LADDER_Y + 0.9, 1.6)), (n, (TW.x - 5.2, E.LADDER_Y + 0.9, z1 + 0.8))])
    tgt_moves([(1, (TW.x, E.LADDER_Y + 1.0, 2.1)), (n - 6, (TW.x, E.LADDER_Y + 1.0, z1 + 1.6)),
               (n, (TW.x, E.LADDER_Y + 1.0, z1 + 1.7))])


def s19_opa(n):
    """On the platform: Opa pops up behind du with the rollator, honk ('Opa Heinz.'), then flexes both arms to show
    off his Schwimmfluegel ('Mit Schwimmfluegeln.'). du sways, glassy."""
    E.pool()
    d = du_on_board(x_off=-0.7, y_off=1.1, rot_z=R(15))
    k_face(d, 1, n=n)
    o = opa_s((TW.x + 0.35, 13.2, TW.z), rot_z=R(0), rollator=True)
    k_face(o, 1, strength=0.45, n=n, roll=False)
    f_op = wn(20.96)
    f_sw = wn(22.12)
    C.key_idx(o.root, "location", 2, [(1, TW.z - 1.6), (max(2, f_op - 4), TW.z - 1.6), (f_op + 2, TW.z)])
    walk(o, [(1, (TW.x + 0.35, 13.2, TW.z - 1.6)), (f_op + 2, (TW.x + 0.35, 13.2, TW.z)),
             (f_sw - 2, (TW.x + 0.35, 11.0, TW.z))], bob=0.04, step=8)
    C.keys(o.root, "location", [(1, (TW.x + 0.35, 13.2, TW.z - 1.6)), (max(2, f_op - 4), (TW.x + 0.35, 13.2, TW.z - 1.6)),
                                (f_op + 2, (TW.x + 0.35, 13.2, TW.z)), (f_sw - 2, (TW.x + 0.35, 11.0, TW.z))])
    honk(o, f_op + 3, 2)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_sw, (R(-50), 0, 0)), (f_sw + 5, (R(-95), 0, R(65)))])
    o.arm(1, [(1, (R(-50), 0, 0)), (f_sw, (R(-50), 0, 0)), (f_sw + 5, (R(-95), 0, R(-65)))])
    for i, f in enumerate(range(f_sw + 8, n + 8, 6)):
        k_ = 1 if i % 2 else 0
        o.arm(0, [(f, (R(-95 - 8 * k_), 0, R(65)))])
        o.arm(1, [(f, (R(-95 - 8 * k_), 0, R(-65)))])
    glint(Vector((TW.x + 0.9, 11.0, TW.z + 2.6)), f_sw + 6)
    cam((TW.x + 0.1, 4.8, TW.z + 0.9), (TW.x, 11.4, TW.z + 1.3), 30,
        [(1, (TW.x + 0.1, 4.6, TW.z + 0.9)), (n, (TW.x + 0.15, 5.4, TW.z + 0.9))])


def s20_werbistdu(n):
    """Bademeister, baffled, scratching his head, looking up: 'Und … wer sind Sie?'"""
    E.pool()
    b = bademeister((1.4, -0.9, 0.0), rot_z=R(-10))
    speak(b, "B3a")
    speak(b, "B3b")
    b.lids_to([(1, 0.0)])
    b.lids = []
    b.pupil_size([(1, 0.6)])
    b.look([(1, (0, 25))])
    C.key_idx(b.head, "rotation_euler", 0, [(1, R(-12))])
    C.key_idx(b.head, "rotation_euler", 1, [(1, 0), (8, R(10))])
    for bb in b.brows:
        C.key_idx(bb, "location", 2, [(1, bb.location[2] + 0.1)])
    b.arm(0, [(1, (R(-20), 0, 0)), (6, (R(-165), 0, R(45)))])
    for i, f in enumerate(range(8, n + 6, 4)):
        b.arm(0, [(f, (R(-165 + (8 if i % 2 else 0)), 0, R(45)))])
    hw = head_world(b)
    cam((hw.x - 0.8, hw.y - 3.4, hw.z - 0.5), (hw.x - 0.05, hw.y, hw.z - 0.3), 30,
        [(1, (hw.x - 0.9, hw.y - 3.6, hw.z - 0.5)), (n, (hw.x - 0.7, hw.y - 3.1, hw.z - 0.45))])


def s21_turmspringer(n):
    """Hero shot from below: Opa on the edge of the board, 'Ich bin der Turmspringer.' – diver's pose, arms up.
    'Seit 1971.' – back on the grip, honk, wink, glint. du sways next to him."""
    E.pool()
    o = opa_s((TW.x + 0.25, 11.0, TW.z), rot_z=R(-8), rollator=True)
    k_face(o, 1, strength=0.4, n=n, roll=False)
    speak(o, "O5")
    speak(o, "O6")
    d = du_on_board(x_off=-0.62, y_off=1.6, rot_z=R(10))
    k_face(d, 1, n=n)
    f_tu = wo(7.52)
    f_19 = wo(8.96)
    for side, sgn in ((0, 1), (1, -1)):
        o.arm(side, [(1, (R(-50), 0, 0)), (f_tu - 3, (R(-50), 0, 0)), (f_tu + 4, (R(-176), 0, R(-6) * sgn)),
                     (f_19 - 3, (R(-176), 0, R(-6) * sgn)), (f_19 + 3, (R(-50), 0, 0))])
    honk(o, f_19 + 4, 1)
    wink(o, f_19 + 16, hold=8)
    glint(head_world(o, 0.4, f_19) + Vector((0.3, -0.7, 0.0)), f_19 + 2)
    c, _ = cam((TW.x + 1.0, 6.3, TW.z + 0.7), (TW.x + 0.1, 11.0, TW.z + 1.25), 30,
               [(1, (TW.x + 1.05, 6.1, TW.z + 0.65)), (n, (TW.x + 0.8, 6.9, TW.z + 0.75))])


def s22_arschbombe(n):
    """'Arschbombe!' – Opa grabs du and jumps: cannonball pose, du limp, the rollator tumbling after them, the camera
    follows them down into a giant splash."""
    E.pool()
    o = opa_s((TW.x + 0.35, 10.6, TW.z), rot_z=R(0))
    d = du_on_board(x_off=-0.45, y_off=0.5, rot_z=R(10))
    k_face(d, 1, n=n)
    speak(o, "O7", 1.3)
    o.lids_to([(1, 0.0)])
    o.lids = []
    o.pupil_size([(1, 1.3)])
    rol = C.rollator((TW.x + 0.4, 11.4, TW.z))
    f_j = wo(11.2) + 2
    f_l = seg_end_f("O7") + 13
    land_y = 8.6
    for c, x0, y0, xo in ((o, TW.x + 0.35, 10.6, 0.25), (d, TW.x - 0.45, 10.6, -0.25)):
        pts = []
        for k in range(9):
            u = k / 8
            f = int(f_j + u * (f_l - f_j))
            z = TW.z + 0.9 * 4 * u * (1 - u) * (1 - u) - (TW.z + 1.6) * u ** 2
            pts.append((f, (x0 + xo * u, y0 + (land_y - y0) * u, z)))
        C.keys(c.root, "location", [(1, (x0, y0, TW.z)), (f_j, (x0, y0, TW.z))] + pts)
        C.key_idx(c.root, "rotation_euler", 0, [(1, 0), (f_j, 0), (f_l, R(25))])
    o.arm(0, [(1, (R(-30), 0, 0)), (f_j - 2, (R(-160), 0, R(-20))), (f_j + 4, (R(-60), 0, R(-40)))])
    o.arm(1, [(1, (R(-30), 0, 0)), (f_j - 2, (R(-160), 0, R(20))), (f_j + 4, (R(-60), 0, R(40)))])
    d.arm(0, [(f_j, (R(-30), 0, 0)), (f_j + 6, (R(-160), 0, R(-40))), (f_j + 12, (R(-120), 0, R(-70)))])
    d.arm(1, [(f_j, (R(-30), 0, 0)), (f_j + 6, (R(-150), 0, R(40))), (f_j + 12, (R(-170), 0, R(60)))])
    mouth_open(d, [(f_j, (0.9, 1.5)), (f_j + 4, (1.3, 2.2))])
    C.keys(rol, "location", [(1, (TW.x + 0.4, 11.4, TW.z)), (f_j + 3, (TW.x + 0.4, 11.4, TW.z)),
                             (f_l + 3, (TW.x + 1.2, land_y + 0.6, -1.5))])
    C.keys(rol, "rotation_euler", [(f_j + 3, (0, 0, 0)), (f_l + 3, (R(250), R(40), R(30)))])
    E.column_splash((TW.x, land_y), f_l, h=5.0, w=1.2, n=60)
    c, tgt = cam((TW.x - 7.5, 6.5, 6.0), (TW.x, 10.6, TW.z + 1.0), 26,
                 [(1, (TW.x - 7.5, 6.5, 6.4)), (f_l, (TW.x - 7.8, 6.2, 2.4)), (n, (TW.x - 8.0, 6.0, 2.3))])
    tgt_moves([(1, (TW.x, 10.6, TW.z + 1.0)), (f_j, (TW.x, 10.5, TW.z + 0.9)), (f_l, (TW.x, land_y, 0.8)),
               (n, (TW.x, land_y, 1.6))])
    C.shake(c, f_l, n, amp=0.03, seed=7)


def s23_zehnpunkte(n):
    """The wave got the Bademeister: dripping wet, water still raining down, deadpan, holds up a '10' card:
    'Zehn Punkte.'"""
    E.pool()
    b = bademeister((1.4, -0.9, 0.0), rot_z=R(5))
    speak(b, "B4", 0.8)
    b.lids_to([(1, 0.55)])
    b.lids = []
    b.pupil_size([(1, 0.8)])
    b.arm(1, [(1, (R(-20), 0, 0)), (seg_f("B4") + 2, (R(-20), 0, 0)), (seg_f("B4") + 8, (R(-150), 0, R(-20)))])
    in_hand(b, 1, E.score_card, seg_f("B4") + 8, off=(0.0, -0.12, 0.55))
    b.sweat(4, seed=9)
    rnd = random.Random(3)
    hw = head_world(b)
    for i in range(40):
        st = rnd.randint(1, 22)
        x, y = hw.x + rnd.uniform(-1.6, 1.6), hw.y + rnd.uniform(-1.0, 0.8)
        dr = C.sphere((x, y, hw.z + 2.5), 0.07, (1, 1, 1.6), E._splash_mat(), seg=8, name="drop")
        C.keys(dr, "location", [(st, (x, y, hw.z + 2.5)), (st + 10, (x, y, -0.2))])
        C.keys(dr, "scale", [(1, (0, 0, 0)), (st - 1, (0, 0, 0)), (st, (1, 1, 1)), (st + 10, (1, 1, 1)),
                             (st + 11, (0, 0, 0))])
    for ob in b.head.children:   # flattened wet hair
        if ob.name.startswith(("hairdome", "fringe")):
            C.keys(ob, "scale", [(1, tuple(ob.scale * 0.92))])
    cam((hw.x - 0.6, hw.y - 3.8, hw.z - 0.4), (hw.x - 0.05, hw.y, hw.z - 0.4), 30,
        [(1, (hw.x - 0.7, hw.y - 4.0, hw.z - 0.4)), (n, (hw.x - 0.55, hw.y - 3.5, hw.z - 0.4))])


def s24_wasfuermann(n):
    """Gertrud swoons, hands clasped, hearts circling: 'Was fuer ein Mann!'"""
    E.pool()
    g = gertrud((0.0, 3.8, IN_Z), rot_z=R(-15))
    speak(g, "G3")
    g.lids_to([(1, 0.4)])
    g.lids = []
    g.pupil_size([(1, 1.4)])
    blush(g, 1, 2.3)
    hug(g, 4, tight=55)
    for i, f in enumerate(range(1, n + 6, 12)):
        C.key_idx(g.body, "rotation_euler", 1, [(f, R(5) if i % 2 else R(-5))])
    hearts_ring(head_world(g) + Vector((0, 0, 0.2)), 2, n + 20, n=7, r=1.0, s=0.35)
    E.ripple((0.0, 3.8), 1, 40, r1=1.8)
    hw = head_world(g)
    cam((hw.x - 0.9, hw.y - 3.3, hw.z - 0.05), (hw.x - 0.05, hw.y, hw.z - 0.45), 30,
        [(1, (hw.x - 1.0, hw.y - 3.5, hw.z - 0.05)), (n, (hw.x - 0.8, hw.y - 2.9, hw.z - 0.05))])


def s25_nah(n):
    """'Zehn Minuten spaeter.' – top-down: Opa, Gertrud and du float as one big starfish flower, heads together,
    hands touching, slowly turning; 'Hach Heinz.' – the camera sinks closer: 'Und ploetzlich ist alles ganz nah.'"""
    E.pool()
    ctr = (0.0, 4.6)
    o = opa_s()
    k_face(o, 1, strength=0.5, n=n, roll=False)
    mouth_open(o, [(1, (1.6, 0.6))])
    g = gertrud()
    speak(g, "G4")
    g.lids_to([(1, 0.45)])
    g.lids = []
    blush(g, 1, 2.0)
    d = du_s()
    k_face(d, 1, n=n, roll=False)
    mouth_open(d, [(1, (1.5, 0.8))])
    for c, a in ((o, 0.0), (g, R(120)), (d, R(240))):
        floater(c, ctr, a, r_out=3.15, spin=(n + 40, R(70)))
    hearts_up(Vector((ctr[0], ctr[1], 0.3)), seg_f("G4"), n + 10, every=6, s=0.55, spread=1.6)
    for f in (1, 30, 60, 90):
        E.ripple(ctr, f, f + 34, r1=4.0)
    c, _ = cam((0.0, 3.4, 9.5), (0.0, 4.6, 0.0), 26, [(1, (0.0, 3.4, 9.6)), (seg_f("N18"), (0.0, 3.6, 8.6)),
                                                     (n, (0.0, 4.1, 5.2))])


def s26_dienstag(n):
    """Callback: Opa and Gertrud arm in arm in the pool, the Omis around them, the rollator bobbing next to Opa.
    'Seestern-Gymnastik!' – arms up, everybody. 'Jeden Dienstag!' – honk honk, wink, confetti. du floats past."""
    E.pool()
    o = opa_s((0.55, 3.9, IN_Z), rot_z=R(-8), rollator=True)
    o.rol.location = (0.15, -0.95, 0.55)
    k_face(o, 1, strength=0.35, n=n, roll=False)
    g = gertrud((-0.6, 3.9, IN_Z), rot_z=R(12))
    g.lids_to([(1, 0.3)])
    g.lids = []
    blush(g, 1, 1.8)
    speak(o, "O8", 1.2)
    speak(o, "O9", 1.2)
    f_o8 = seg_f("O8")
    f_di = wo(14.12)
    f_end = seg_f("END")
    o.arm(0, [(1, (R(-60), 0, R(30))), (f_o8 + 2, (R(-60), 0, R(30))), (f_o8 + 6, (R(-168), 0, R(-15)))])
    o.arm(1, [(1, (R(-75), 0, 0))])
    g.arm(1, [(1, (R(-60), 0, R(-45)))])
    g.arm(0, [(1, (R(-20), 0, R(40))), (f_o8 + 4, (R(-20), 0, R(40))), (f_o8 + 9, (R(-168), 0, R(-15)))])
    C.key_idx(g.head, "rotation_euler", 1, [(1, R(-10))])
    honk(o, f_di + 4, 2)
    wink(o, f_end + 4, hold=12)
    honk(o, f_end + 10, 2)
    for i, (x, y, dl) in enumerate(((-2.4, 5.6, 6), (2.4, 5.7, 10), (0.0, 7.0, 14))):
        om = omi((x, y, IN_Z), idx=i, rot_z=R(-8 * x))
        om.arm(0, [(1, (R(-20), 0, R(40))), (f_o8 + dl, (R(-20), 0, R(40))), (f_o8 + dl + 8, (R(-155), 0, R(-38)))])
        om.arm(1, [(1, (R(-20), 0, R(-40))), (f_o8 + dl, (R(-20), 0, R(-40))), (f_o8 + dl + 8, (R(-155), 0, R(38)))])
        bounce(om, f_o8 + dl + 8, n, 10, 0.05)
    for c, ph in ((g, 0), (o, 5)):
        bounce(c, f_o8 + ph, n, 10, 0.05)
    d = du_s()
    k_face(d, 1, n=n, roll=False)
    piv = lone_float(d, (4.0, 7.6), ang=R(-60), spin=(n + 20, R(-40)))
    C.keys(piv, "location", [(1, (4.6, 7.8, 0)), (n, (2.2, 8.2, 0))])
    hearts_up(Vector((0.0, 3.6, 2.4)), 1, n + 10, every=7, s=0.5, spread=1.6)
    C.confetti((0.0, 3.4, 3.8), n=70, f0=f_di, f1=n + 10, seed=8, spread=2.6)
    E.ripple((0.0, 3.9), 1, 40, r1=2.5)
    cam((0.2, -3.2, 1.9), (0.0, 4.2, 1.1), 28, [(1, (0.2, -3.5, 1.95)), (f_end, (0.1, -2.4, 1.85)),
                                               (n, (0.0, -4.6, 2.2))])
    tgt_moves([(1, (0.0, 4.2, 1.1)), (f_end, (0.0, 4.0, 1.15)), (n, (0.0, 4.4, 1.3))])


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
        if ob.name.startswith(("glint", "hlobe", "heart", "drop", "ripple", "watercol", "petal", "lanebead",
                               "powderdot", "chesthair", "suitdot", "pearl", "conf")) and "hull" in ob.modifiers:
            ob.modifiers.remove(ob.modifiers["hull"])
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
