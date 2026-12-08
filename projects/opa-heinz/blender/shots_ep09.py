"""EP09 'Wenn du auf Koks bist und auf eine Hochzeit musst' – shot builder (Blender, clay look, 24 fps).

EP01 style. Usage: python shots_ep09.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du (Trauzeuge on coke: wide eyes, huge pupils, clenched grin,
sweat, powder on the nose, jitter, motor mouth), Opa Heinz (rollator with bike horn; this episode: a red bow tie,
DJ headphones and a vinyl, he bursts out of the wedding cake), the Pfarrer, Braut Jenny and Bräutigam Kevin.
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
import sets_ep09 as E  # noqa: E402
import timeline_ep09 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, mouth_open, plain_lids, setup_render)
from shots_ep05 import head_pt, glint  # noqa: E402
from shots_ep06 import at_origin, rave_look, stick_in_hand, dance  # noqa: E402
from shots_ep07 import bounce  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep09-hochzeit", "audio")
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
BRAUT = (-0.75, 1.4, 0.0)
KEVIN = (0.75, 1.4, 0.0)
PFARRER = (0.0, 2.15, 0.0)
DU_STAND = (2.0, 1.0, 0.0)


def pfarrer(loc=PFARRER, bible=True, **k):
    k.setdefault("lids", 0.3)
    p = Char("pfarrer", loc, skin=(0.92, 0.72, 0.6), top=(0.08, 0.08, 0.1), pants=(0.08, 0.08, 0.1),
             shoes=(0.05, 0.05, 0.05), hair='neat', hair_col=(0.7, 0.7, 0.72), glasses=True, tie=True, pupils=0.09,
             iris=(0.3, 0.4, 0.6), seed=91, **k)
    white = C.clay("collartab", (0.98, 0.98, 0.98), bump=0)
    for ob in p.body.children:
        if ob.name.startswith("tie"):
            ob.scale = (0, 0, 0)
        if ob.name.startswith(("knot", "collar")):
            ob.data.materials[0] = white
    if bible:
        hp = hand_world(p, 0, 1)
        b = C.empty(tuple(hp), "bibel")
        C.box(tuple(hp + Vector((0, -0.12, 0.05))), (0.32, 0.1, 0.42), C.clay("bible", (0.1, 0.08, 0.08), gloss=True), b,
              0.02)
        C.box(tuple(hp + Vector((0, -0.18, 0.1))), (0.04, 0.01, 0.18), C.clay("cross", GOLD9, gloss=True), b, 0.005)
        C.box(tuple(hp + Vector((0, -0.18, 0.14))), (0.12, 0.01, 0.04), C.clay("cross", GOLD9, gloss=True), b, 0.005)
        attach(b, p.arms[0], 1)
        p.arm(0, [(1, (R(-60), 0, R(15)))])
    return p


GOLD9 = (0.95, 0.72, 0.2)


def braut(loc=BRAUT, **k):
    k.setdefault("lids", 0.2)
    k.setdefault("rot_z", R(25))
    b = Char("braut", loc, skin=(0.94, 0.76, 0.64), top=(0.98, 0.97, 0.95), pants=(0.98, 0.97, 0.95),
             shoes=(0.98, 0.97, 0.95), hair='bun', hair_col=(0.5, 0.3, 0.15), pupils=0.09, iris=(0.3, 0.55, 0.4),
             outfit='cardigan', seed=93, **k)

    def build():
        dress = C.clay("dress", (0.99, 0.98, 0.96), bump=0.03)
        C.bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.95, radius2=0.5, depth=1.0, location=(0, 0, 0.5))
        sk = C.bpy.context.object
        sk.data.materials.append(dress)
        for poly in sk.data.polygons:
            poly.use_smooth = True
        C._parent_keep(sk, b.body)
        hw = head_world(b)
        veil = C.sphere(tuple(hw + Vector((0, 0.45, -0.35))), 0.55, (1.05, 0.45, 1.35),
                        C.clay("veilwhite", (0.99, 0.99, 1.0), rough=0.3, bump=0), b.head, seg=24, name="veil")
        C.torus(tuple(hw + Vector((0, 0.05, 0.62))), 0.32, 0.05, C.clay("tiara", (0.95, 0.85, 0.5), gloss=True),
                b.head, name="tiara")
        for k2 in range(5):
            a = R(-50 + k2 * 25)
            E.flower((0.38 + 0.12 * math.cos(a), -0.6, b.bz + 0.55 + 0.12 * math.sin(a)), 1.2, E.FLOWERS[k2], b.body)
    at_origin(b, build)
    return b


def kevin(loc=KEVIN, **k):
    k.setdefault("lids", 0.25)
    k.setdefault("rot_z", R(-25))
    g = Char("kevin", loc, skin=(0.9, 0.68, 0.55), top=(0.1, 0.1, 0.14), pants=(0.1, 0.1, 0.14),
             shoes=(0.05, 0.05, 0.05), hair='neat', hair_col=(0.9, 0.75, 0.4), tie=True, pupils=0.1,
             iris=(0.3, 0.45, 0.7), seed=95, **k)

    def build():
        E.flower((-0.32, -0.5, g.bz + 0.78), 1.1, (1.0, 0.45, 0.65), g.body)
    at_origin(g, build)
    return g


def powder_nose(c, seed=3):
    """White powder specks around the nose and in the nostril area (no toon outline: see main)."""
    rnd = random.Random(seed)
    powder = C.clay("powder", (1.0, 1.0, 1.0), rough=0.9, bump=0.3)

    def build():
        fy, hz = -0.62, c.bz + 1.62
        nose = Vector((0, fy - 0.04, hz - 0.08))
        for i in range(30):
            if i < 18:
                p = nose + Vector((rnd.uniform(-0.13, 0.13), rnd.uniform(-0.1, -0.02), rnd.uniform(-0.15, -0.1)))
            else:
                d = Vector((rnd.uniform(-0.6, 0.6), -1.0, rnd.uniform(-0.7, 0.3))).normalized()
                p = nose + Vector((d.x * 0.15, d.y * 0.135, d.z * 0.128))
            C.sphere(tuple(p), rnd.uniform(0.012, 0.024), (1, 1, 1), powder, c.head, seg=8, name="powder")
    at_origin(c, build)


def koks_face(c, f0=1, jitter=True, n=100):
    """Coke face: lids wide, huge pupils, brows up, clenched grin, sweat, powder, jittery body."""
    c.lids_to([(f0, 0.0)])
    c.lids = []
    c.pupil_size([(f0, 1.9)])
    mouth_open(c, [(f0, (1.9, 0.42))])
    for b in c.brows:
        C.key_idx(b, "location", 2, [(f0, b.location[2] + 0.08)])
    powder_nose(c)
    c.sweat(2)
    if jitter:
        shake_body(c, f0, n, amp=2, period=2)


def motor_mouth(c, f0, f1, period=2):
    for i, f in enumerate(range(f0, f1 + period, period)):
        mouth_open(c, [(f, (1.6, 1.4) if i % 2 else (1.7, 0.5))])


def bowtie_on(o):
    at_origin(o, lambda: E.bowtie(o))


def phones_on(o, f_on=None):
    objs = []

    def build():
        objs.extend(E.headphones(o.head, head_world(o)))
    at_origin(o, build)
    if f_on:
        for ob in objs:
            C.keys(ob, "scale", [(1, (0, 0, 0)), (f_on - 1, (0, 0, 0)), (f_on + 2, (1.2, 1.2, 1.2)), (f_on + 4, (1, 1, 1))])
    return objs


def polonaise(chars, f0, f1, center=(0, 0), rx=2.0, ry=1.2, speed=0.035, spacing=0.55, a0=0.0, hands=True):
    """Conga line along an ellipse: char i trails i*spacing radians behind; each faces along the path, the
    followers' hands on the shoulders in front, a bounce on every step."""
    cx, cy = center
    for i, c in enumerate(chars):
        locs, rots = [], []
        for f in range(f0, f1 + 3, 3):
            a = a0 + speed * (f - f0) - i * spacing
            x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
            dx, dy = -rx * math.sin(a), ry * math.cos(a)
            th = math.atan2(dx, -dy)
            locs.append((f, (x, y, 0.0)))
            rots.append((f, (0, 0, th)))
        prev = None
        unwrapped = []
        for f, (rx_, ry_, th) in rots:
            if prev is not None:
                while th - prev > math.pi:
                    th -= 2 * math.pi
                while th - prev < -math.pi:
                    th += 2 * math.pi
            unwrapped.append((f, (0, 0, th)))
            prev = th
        C.keys(c.root, "location", locs)
        C.keys(c.root, "rotation_euler", unwrapped)
        for k, f in enumerate(range(f0, f1 + 4, 4)):
            C.key_idx(c.body, "location", 2, [(f, 0.1 if (k + i) % 2 else 0.0)])
        if hands and i > 0:
            c.arm(0, [(f0, (R(-80), 0, R(12)))])
            c.arm(1, [(f0, (R(-80), 0, R(-12)))])


def conga(chars, f0, f1, x0, x1, y=-0.4, spacing=1.0, rot=R(65)):
    """Polonaise in a straight line across the frame (+x): leader goes x0 -> x1, the others trail by spacing,
    each turned towards the camera, hands on the shoulders in front, bouncing on every step."""
    for i, c in enumerate(chars):
        C.keys(c.root, "location", [(f0, (x0 - i * spacing, y + 0.15 * (i % 2), 0.0)),
                                    (f1, (x1 - i * spacing, y + 0.15 * (i % 2), 0.0))])
        C.set_linear(c.root)
        C.keys(c.root, "rotation_euler", [(f0, (0, 0, rot))])
        for k, f in enumerate(range(f0, f1 + 4, 4)):
            C.key_idx(c.body, "location", 2, [(f, 0.12 if (k + i) % 2 else 0.0)])
            C.key_idx(c.body, "rotation_euler", 1, [(f, R(6) if (k + i) % 2 else R(-6))])
        if i > 0:
            c.arm(0, [(f0, (R(-80), 0, R(12)))])
            c.arm(1, [(f0, (R(-80), 0, R(-12)))])


def wedding_couple(**k):
    return braut(**k), kevin(**k)


# ------------------------------------------------------------ shots ---
def s01_jga(n):
    """JGA in the club: Opa (shades, rollator) leads a polonaise, Kevin with an 'L-plate' veil, du jittering."""
    h = E.jga()
    o = opa((0, 0, 0))
    rave_look(o, 3, shades=True)
    bowtie_on(o)
    g = kevin(rot_z=0.0)
    at_origin(g, lambda: C.sphere(tuple(head_world(g) + Vector((0, 0.45, -0.3))), 0.55, (1.05, 0.45, 1.35),
                                  C.clay("veilwhite", (0.99, 0.99, 1.0), rough=0.3, bump=0), g.head, seg=24,
                                  name="jgaveil"))
    rave_look(g, 0)
    d = du()
    rave_look(d, 1)
    koks_face(d, n=n)
    C.keys(o.root, "location", [(1, (1.0, -0.1, 0.0))])
    C.keys(o.root, "rotation_euler", [(1, (0, 0, R(-12)))])
    C.keys(g.root, "location", [(1, (-0.1, 0.6, 0.0))])
    C.keys(d.root, "location", [(1, (-1.2, -0.1, 0.0))])
    C.keys(d.root, "rotation_euler", [(1, (0, 0, R(12)))])
    dance(g, 1, n, period=10)
    dance(d, 1, n, period=8, phase=1)
    bounce(o, 1, n, 5, 0.08)
    f_op = word_f("narrator", 1.293)
    honk(o, f_op, 3)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op, (R(-44), 0, R(4))), (f_op + 14, (R(-50), 0, 0))])
    o.arm(0, [(f, (R(-170 + (20 if (f // 5) % 2 else 0)), 0, R(12))) for f in range(1, n + 8, 5)])
    mouth_open(o, [(1, (1.5, 0.7))])
    mouth_open(g, [(1, (1.6, 1.2))])
    for i, lz in enumerate(h["lasers"]):
        C.keys(lz, "rotation_euler", [(1, (0, 0, R(-40 + i * 16))), (n, (0, 0, R(-40 + i * 16 + (35 if i % 2 else -35))))])
    C.keys(h["ball"], "rotation_euler", [(1, (0, 0, 0)), (n, (0, 0, R(120)))])
    cam((0.0, -6.0, 2.2), (0.0, 0.3, 1.7), 28, [(1, (0.0, -6.4, 2.2)), (n, (0.0, -5.6, 2.15))])


def s02_kirche(n):
    """The chapel: Braut and Bräutigam under the flower arch, the Pfarrer, du (Trauzeuge) beside Kevin."""
    E.kirche()
    b, g = wedding_couple()
    p = pfarrer()
    d = du(DU_STAND, rot_z=R(-20))
    koks_face(d, n=n)
    for c in (b, g):
        mouth_open(c, [(1, (1.4, 0.6))])
    cam((0.3, -6.8, 2.5), (0.3, 1.0, 1.8), 26, [(1, (0.3, -7.2, 2.5)), (n, (0.3, -6.4, 2.45))])


def s03_koks(n):
    """Close-up of du: pupils blow up, the grin locks, a sweat drop, powder on the nose. Jitter."""
    E.kirche()
    d = du(DU_STAND, rot_z=R(-20))
    f_ko = word_f("narrator", 5.528)
    d.lids_to([(1, 0.2), (f_ko - 2, 0.2), (f_ko + 1, 0.0)])
    d.lids = []
    d.pupil_size([(1, 1.0), (f_ko - 2, 1.0), (f_ko + 2, 2.0)])
    mouth_open(d, [(1, (1, 1)), (f_ko, (1, 1)), (f_ko + 2, (2.0, 0.42))])
    for b in d.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_ko, b.location[2]), (f_ko + 2, b.location[2] + 0.1)])
    powder_nose(d)
    d.sweat(2)
    shake_body(d, f_ko, n + 4, amp=3, period=2)
    hw = head_world(d)
    c, tgt = cam((hw.x - 1.2, hw.y - 3.8, hw.z + 0.2), (hw.x, hw.y, hw.z - 0.45), 34,
                 [(1, (hw.x - 1.2, hw.y - 4.0, hw.z + 0.2)), (f_ko, (hw.x - 1.2, hw.y - 3.9, hw.z + 0.2)),
                  (f_ko + 3, (hw.x - 1.0, hw.y - 3.3, hw.z + 0.15)), (n, (hw.x - 0.95, hw.y - 3.1, hw.z + 0.15))])
    C.shake(c, f_ko, n, amp=0.02, seed=5)


def s04_normal(n):
    """'Du musst normal wirken. Easy.' – du stands to attention beside Kevin, grinning, vibrating; thumbs up."""
    E.kirche()
    b, g = wedding_couple()
    p = pfarrer()
    d = du(DU_STAND, rot_z=R(-20))
    koks_face(d, n=n)
    f_no = word_f("narrator", 6.475)
    f_ea = word_f("narrator", 7.446)
    d.arm(0, [(1, (R(-20), 0, R(5))), (f_no, (R(-5), 0, R(2)))])
    d.arm(1, [(1, (R(-20), 0, R(-5))), (f_no, (R(-5), 0, R(-2))), (f_ea - 2, (R(-5), 0, R(-2))),
              (f_ea + 2, (R(-150), 0, R(-30)))])
    g.look([(1, (0, 0)), (f_no, (-35, 0))])
    mouth_open(g, [(1, (1.2, 0.6)), (f_ea, (0.9, 1.2))])
    cam((1.0, -4.6, 2.3), (1.2, 1.0, 1.8), 30, [(1, (1.0, -4.8, 2.3)), (n, (1.1, -4.2, 2.25))])


def s05_rede(n):
    """'Du bist Trauzeuge. Du hältst eine Rede. Vierzig Minuten lang.' – du at the lectern, motor mouth, arms flying;
    the couple and the Pfarrer slowly sag, Z's rise; a clock races on the wall."""
    E.kirche()
    b, g = wedding_couple()
    p = pfarrer()
    d = du((2.6, -0.1, 0.0), rot_z=R(-35))
    koks_face(d, n=n)
    f_re = word_f("narrator", 9.922)
    f_vi = word_f("narrator", 10.275)
    motor_mouth(d, f_re - 4, n + 4)
    for i, f in enumerate(range(f_re - 4, n + 6, 4)):
        d.arm(i % 2, [(f, (R(-150 + (40 if i % 4 < 2 else 0)), 0, R((-1 if i % 2 else 1) * 30)))])
    race_clock((1.5, 3.15, 4.8), n)
    for c in (b, g, p):
        c.lids_to([(1, 0.3), (f_vi, 0.3), (n, 0.85)])
        c.lids = []
        C.key_idx(c.head, "rotation_euler", 0, [(1, 0), (f_vi, 0), (n, R(18))])
    from shots_ep07 import zees_at
    zees_at(tuple(head_world(p) + Vector((0.4, -0.3, 0.6))), f_vi + 2, n + 10, every=10)
    cam((0.6, -6.6, 2.6), (0.9, 1.0, 1.9), 26, [(1, (0.6, -6.8, 2.6)), (n, (0.8, -6.0, 2.5))])


def race_clock(cc, n, turns=4):
    C.cyl(cc, 0.5, 0.08, C.clay("bigclockrim", (0.95, 0.75, 0.2), gloss=True), rot=(R(90), 0, 0), bevel=0.03)
    C.cyl((cc[0], cc[1] - 0.05, cc[2]), 0.42, 0.02, C.clay("clockface", (0.97, 0.97, 0.95), bump=0), rot=(R(90), 0, 0))
    hp = C.empty((cc[0], cc[1] - 0.08, cc[2]), "hand")
    C.box((cc[0], cc[1] - 0.08, cc[2] + 0.18), (0.04, 0.02, 0.36), C.clay("dark", (0.03, 0.025, 0.025)), hp, 0)
    C.keys(hp, "rotation_euler", [(1, (0, 0, 0)), (n, (0, R(360 * turns), 0))])
    C.set_linear(hp)


def s06_einwaende(n):
    """Pfarrer, solemn, Bible open: 'Wenn jemand Einwände hat, spreche er jetzt.'"""
    E.kirche()
    p = pfarrer()
    speak(p, "P1")
    p.lids_to([(1, 0.4)])
    p.lids = []
    p.arm(1, [(1, (R(-100), 0, R(-15)))])
    hw = head_world(p)
    cam((hw.x - 1.2, hw.y - 3.6, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.5), 34,
        [(1, (hw.x - 1.3, hw.y - 3.8, hw.z + 0.1)), (n, (hw.x - 1.0, hw.y - 3.2, hw.z + 0.1))])


def s07_aufstehen(n):
    """'Du stehst auf. Du hast siebzehn Einwände.' – du shoots a hand up, then unrolls a ridiculously long list."""
    E.kirche()
    b, g = wedding_couple()
    d = du(DU_STAND, rot_z=R(-20))
    koks_face(d, n=n)
    f_st = word_f("narrator", 11.768)
    f_si = word_f("narrator", 12.886)
    d.arm(1, [(1, (R(-20), 0, 0)), (f_st - 2, (R(-20), 0, 0)), (f_st + 2, (R(-175), 0, R(-10)))])
    d.arm(0, [(1, (R(-20), 0, 0)), (f_si - 3, (R(-20), 0, 0)), (f_si, (R(-95), 0, R(20)))])
    hp = hand_world(d, 0, f_si + 1)
    lst = C.empty(tuple(hp), "liste")
    paper = C.box(tuple(hp + Vector((0, -0.12, -0.05))), (0.42, 0.01, 0.1), C.clay("listpaper", (0.99, 0.98, 0.94), bump=0),
                  lst, 0.0, "listpaper")
    S.sign_text("17 EINWÄNDE", (hp.x, hp.y - 0.14, hp.z - 0.05), 0.055, (0.85, 0.15, 0.15), parent=lst)
    attach(lst, d.arms[0], f_si + 1)
    C.keys(lst, "scale", [(1, (0, 0, 0)), (f_si - 1, (0, 0, 0)), (f_si + 2, (1, 1, 1))])
    roll = C.empty(tuple(hp + Vector((0, -0.12, -0.1))), "roll", lst)
    C.box(tuple(hp + Vector((0, -0.12, -0.1 - 1.1))), (0.42, 0.01, 2.2), C.clay("listpaper", (0.99, 0.98, 0.94), bump=0),
          roll, 0.0, "listlong")
    for k in range(14):
        C.box(tuple(hp + Vector((0, -0.13, -0.25 - k * 0.15))), (0.3, 0.005, 0.03), C.clay("ink", (0.3, 0.3, 0.35), bump=0),
              roll, 0)
    C.keys(roll, "scale", [(1, (1, 1, 0)), (f_si + 2, (1, 1, 0)), (f_si + 14, (1, 1, 1))])
    motor_mouth(d, f_si, n + 4)
    for c in (b, g):
        c.look([(1, (0, 0)), (f_st, (-40, 0))])
        mouth_open(c, [(1, (1.2, 0.6)), (f_st + 2, (0.9, 1.5))])
    cam((1.0, -5.0, 2.2), (1.2, 1.0, 1.6), 30, [(1, (1.0, -5.2, 2.2)), (n, (1.1, -4.5, 2.15))])


def s08_skandal(n):
    """Pfarrer, outraged, Bible thumped shut: 'Das ist eine Hochzeit!'"""
    E.kirche()
    p = pfarrer()
    speak(p, "P2")
    p.lids_to([(1, 0.0)])
    p.lids = []
    p.pupil_size([(1, 0.6)])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.12)])
    p.arm(1, [(1, (R(-150), 0, R(-25))), (8, (R(-100), 0, R(-25))), (14, (R(-150), 0, R(-25)))])
    hw = head_world(p)
    c, tgt = cam((hw.x - 1.0, hw.y - 3.0, hw.z + 0.0), (hw.x, hw.y, hw.z - 0.45), 32,
                 [(1, (hw.x - 1.1, hw.y - 3.2, hw.z + 0.0)), (n, (hw.x - 0.8, hw.y - 2.6, hw.z + 0.0))])
    C.shake(c, 1, 12, amp=0.03, seed=2)


def s09_chat(n):
    """du types at lightning speed (chat comes in post), vibrating."""
    E.kirche()
    d = du(DU_STAND, rot_z=R(-20))
    koks_face(d, n=n)
    d.arm(0, [(1, (R(-80), 0, R(25)))])
    d.arm(1, [(1, (R(-78), 0, R(-25)))])
    hp = hand_world(d, 0, 1)
    ph = C.phone(tuple(hp + Vector((0.15, -0.15, 0.1))))
    attach(ph, d.arms[0], 1)
    for f in range(1, n + 4, 1):
        d.arm(1, [(f, (R(-78 + (8 if f % 2 else 0)), 0, R(-25)))])
    hw = head_world(d)
    cam((hw.x - 1.2, hw.y - 2.8, hw.z + 0.4), (hw.x, hw.y, hw.z - 0.6), 32,
        [(1, (hw.x - 1.3, hw.y - 3.0, hw.z + 0.4)), (n, (hw.x - 1.1, hw.y - 2.6, hw.z + 0.35))])


def s10_regelt(n):
    """Inside the cake, by phone light: Opa (headphones round the neck, bow tie, cream on the cap) reads it. On it."""
    C.world_color((0.15, 0.12, 0.1), 0.2)
    S.plane((0, 0, 0), (10, 10), C.clay("cakein", (0.95, 0.85, 0.7), bump=0.4))
    C.cyl((0, 0, 1.5), 1.2, 3.0, C.clay("cakesponge", (0.98, 0.85, 0.55), bump=0.6), verts=40)
    o = opa((0, -1.5, 0.0), rollator=False)
    bowtie_on(o)
    phones_on(o)
    o.arm(1, [(1, (R(-85), 0, R(-30)))])
    hp = hand_world(o, 1, 1)
    ph = C.phone(tuple(hp + Vector((-0.1, -0.12, 0.12))))
    attach(ph, o.arms[1], 1)
    S.point_light(tuple(hp + Vector((0, -0.5, 0.4))), 60, (0.7, 0.85, 1.0), 0.15)
    S.area_light((2, -5, 3), (0, -1.5, 2.0), 120, (1.0, 0.8, 0.6), 2)
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (10, b.location[2] - 0.06)])
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (6, R(8)), (11, 0), (16, R(8))])
    mouth_open(o, [(1, (1, 1)), (10, (1.5, 0.5))])
    hw = head_world(o)
    cam((hw.x + 0.4, hw.y - 3.0, hw.z - 0.2), (hw.x, hw.y, hw.z - 0.35), 34,
        [(1, (hw.x + 0.4, hw.y - 3.1, hw.z - 0.2)), (n, (hw.x + 0.3, hw.y - 2.6, hw.z - 0.2))])


def s11_torte(n):
    """The cake wobbles – the tiers fly apart, Opa Heinz pops out (bow tie, cream on the cap), rolls out with his
    rollator. Everyone turns."""
    h = E.kirche()
    t = h["torte"]
    b, g = wedding_couple()
    p = pfarrer()
    d = du(DU_STAND, rot_z=R(-20))
    koks_face(d, n=n)
    f_pl = word_f("narrator", 16.013)
    f_wa = word_f("narrator", 16.441)
    f_ho = word_f("narrator", 16.986)
    f_op = word_f("narrator", 17.842)
    f_fl = word_f("narrator", 18.922)
    f_bu = f_ho + 6     # burst
    tiers = t["tiers"]
    for i, tg in enumerate(tiers):
        for k, f in enumerate(range(f_wa, f_bu, 2)):
            C.key_idx(tg, "rotation_euler", 1, [(f, R(4 + 2 * i) if k % 2 else R(-4 - 2 * i))])
    for i, (tg, off) in enumerate(zip(tiers, ((-1.6, -0.6, -0.4), (1.2, -0.9, 0.4), (0.2, -0.6, 2.2)))):
        p0 = tg.location.copy()
        C.keys(tg, "location", [(1, p0), (f_bu, p0), (f_bu + 8, p0 + Vector(off)), (f_bu + 14, p0 + Vector(off) * 1.1)])
        C.keys(tg, "rotation_euler", [(f_bu, (0, 0, 0)), (f_bu + 14, (R(70 * (i - 1)), R(40), 0))])
        C.keys(tg, "scale", [(1, (1, 1, 1)), (f_bu + 10, (1, 1, 1)), (f_bu + 16, (0, 0, 0))])
    cx, cy, _ = t["top"]
    C.confetti((cx, cy - 0.3, 2.4), n=60, f0=f_bu, f1=f_bu + 30, seed=4, spread=1.6)
    o = opa((cx, cy + 0.1, 0.0), rot_z=R(10))
    bowtie_on(o)
    phones_on(o)
    at_origin(o, lambda: C.sphere(tuple(head_world(o) + Vector((0.1, -0.1, 0.62))), 0.18, (1.2, 1.2, 0.6),
                                  C.clay("cream", (0.99, 0.97, 0.94), bump=0.1), o.head, name="cream"))
    C.keys(o.root, "scale", [(1, (0, 0, 0)), (f_bu - 1, (0, 0, 0)), (f_bu + 2, (1.15, 1.15, 1.15)), (f_bu + 5, (1, 1, 1))])
    walk(o, [(1, (cx, cy + 0.1, 0)), (f_op - 4, (cx, cy + 0.1, 0)), (f_op + 8, (cx + 1.2, cy - 1.3, 0))], bob=0.04, step=10)
    honk(o, f_op + 2, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op + 2, (R(-44), 0, R(4))), (f_op + 12, (R(-50), 0, 0))])
    o.arm(0, [(1, (R(-50), 0, 0)), (f_bu, (R(-170), 0, R(20))), (f_op - 4, (R(-50), 0, 0))])
    glint(head_world(o, -0.85, f_fl) + Vector((0.0, -0.6, 0.0)), f_fl, o.body)
    mouth_open(o, [(1, (1.5, 0.6))])
    for c in (b, g, p):
        c.look([(1, (0, 0)), (f_bu, (40, 0))])
        mouth_open(c, [(1, (1.1, 0.6)), (f_bu + 2, (0.9, 1.6))])
    C.key_idx(b.root, "rotation_euler", 2, [(1, R(25)), (f_bu, R(25)), (f_bu + 6, R(-20))])
    cam((-0.6, -7.4, 2.7), (-1.2, 0.8, 1.8), 24, [(1, (-0.6, -7.6, 2.7)), (n, (-1.0, -6.6, 2.6))])
    tgt_moves([(1, (-1.0, 0.8, 1.8)), (f_bu, (-1.8, 0.6, 2.0)), (n, (-1.8, 0.0, 1.9))])


def s12_wer(n):
    """Pfarrer, eyes narrowed: 'Und wer sind Sie?'"""
    E.kirche()
    p = pfarrer()
    speak(p, "P3")
    p.lids_to([(1, 0.55)])
    p.lids = []
    p.look([(1, (35, -5))])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    hw = head_world(p)
    cam((hw.x - 1.2, hw.y - 3.2, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.45), 34,
        [(1, (hw.x - 1.3, hw.y - 3.4, hw.z + 0.1)), (n, (hw.x - 1.0, hw.y - 2.8, hw.z + 0.1))])


def s13_dj(n):
    """Hero shot, low angle: 'Ich bin der DJ.' – headphones on, a vinyl held up (glint). 'Seit 1971.' – wink."""
    E.kirche()
    o = opa((-1.6, -0.9, 0.0), rot_z=R(30))
    bowtie_on(o)
    speak(o, "O1")
    speak(o, "O2")
    f_dj = word_f("opa", 1.208)
    f_19 = word_f("opa", 2.145)
    phones_on(o, f_dj)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_dj - 6, (R(-50), 0, 0)), (f_dj, (R(-110), 0, R(-12)))])
    hp = hand_world(o, 1, f_dj + 2)
    v = E.vinyl(tuple(hp + Vector((0.3, -0.1, 0.15))), 1.0)
    attach(v, o.arms[1], f_dj + 2)
    C.keys(v, "scale", [(1, (0, 0, 0)), (f_dj - 1, (0, 0, 0)), (f_dj + 2, (1.25, 1.25, 1.25)), (f_dj + 5, (1, 1, 1))])
    glint(hp + Vector((0.2, -0.3, 0.5)), f_dj + 4)
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (f_dj, R(-10))])
    o.lids_to([(1, 0.35), (f_19 + 4, 0.1)])
    o.lids = []
    wink(o, f_19 + 14, hold=8)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_19 - 2, (R(-50), 0, 0)), (f_19 + 3, (R(-44), 0, R(4))), (f_19 + 10, (R(-50), 0, 0))])
    honk(o, f_19 + 3, 1)
    hw = head_world(o)
    cam((hw.x + 1.1, hw.y - 3.6, hw.z - 0.9), (hw.x + 0.35, hw.y, hw.z - 0.4), 28,
        [(1, (hw.x + 1.1, hw.y - 3.8, hw.z - 0.9)), (n, (hw.x + 0.9, hw.y - 3.1, hw.z - 0.7))])


def s14_was(n):
    """Pfarrer, desperate, hands up: 'Und was machen wir jetzt?'"""
    E.kirche()
    p = pfarrer(bible=False)
    speak(p, "P4")
    p.arm(0, [(1, (R(-120), 0, R(35)))])
    p.arm(1, [(1, (R(-120), 0, R(-35)))])
    for i, b in enumerate(p.brows):
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.1)])
    p.lids_to([(1, 0.1)])
    p.lids = []
    hw = head_world(p)
    cam((hw.x - 1.2, hw.y - 3.6, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.5), 32,
        [(1, (hw.x - 1.2, hw.y - 3.6, hw.z + 0.1)), (n, (hw.x - 1.0, hw.y - 3.0, hw.z + 0.05))])


def s15_polonaise(n):
    """'Polonaise.' – Opa raises a finger. 'Alle!' – he honks, confetti, and the line starts: du, Kevin, Jenny."""
    E.kirche()
    o = opa((-1.2, -0.6, 0.0), rot_z=R(15))
    bowtie_on(o)
    phones_on(o)
    speak(o, "O3", 1.1)
    speak(o, "O4", 1.2)
    f_po = word_f("opa", 4.449)
    f_al = word_f("opa", 5.88)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_po, (R(-160), 0, R(10)))])
    honk(o, f_al, 3)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_al, (R(-44), 0, R(4))), (f_al + 14, (R(-50), 0, 0))])
    C.confetti((-0.5, -0.4, 4.0), n=70, f0=f_al, f1=n + 10, seed=6, spread=2.5)
    d = du((1.2, 0.2, 0.0), rot_z=R(-60))
    koks_face(d, n=n)
    g = kevin((2.0, 0.6, 0.0), rot_z=R(-60))
    b = braut((2.8, 1.0, 0.0), rot_z=R(-60))
    for i, c in enumerate((d, g, b)):
        c.arm(0, [(1, (R(-20), 0, 0)), (f_al + 2 + i * 2, (R(-80), 0, R(12)))])
        c.arm(1, [(1, (R(-20), 0, 0)), (f_al + 2 + i * 2, (R(-80), 0, R(-12)))])
        bounce(c, f_al, n + 4, 4, 0.1)
        mouth_open(c, [(1, (1.2, 0.6)), (f_al + 2, (1.6, 1.2))])
    o.lids_to([(1, 0.25)])
    o.lids = []
    cam((0.2, -6.2, 2.4), (0.3, 0.2, 1.8), 26, [(1, (0.2, -6.4, 2.4)), (n, (0.3, -5.8, 2.35))])


def s16_gluck(n):
    """The whole wedding does the polonaise across the chapel: Opa first, then du, Kevin, Jenny, the Pfarrer."""
    E.kirche()
    o = opa((0, 0, 0))
    bowtie_on(o)
    phones_on(o)
    d = du()
    koks_face(d, jitter=False, n=n)
    g = kevin(rot_z=0.0)
    b = braut(rot_z=0.0)
    p = pfarrer(bible=False)
    conga([o, d, g, b, p], 1, n + 4, x0=0.2, x1=3.4, y=-0.3, spacing=1.05)
    for c in (o, g, b, p):
        mouth_open(c, [(1, (1.6, 1.0))])
    o.arm(0, [(f, (R(-170 + (20 if (f // 5) % 2 else 0)), 0, R(12))) for f in range(1, n + 8, 5)])
    C.confetti((0.0, -0.5, 4.5), n=90, f0=1, f1=n, seed=8, spread=3.0)
    cam((0.3, -7.2, 2.4), (0.3, 0.2, 1.7), 22, [(1, (0.3, -7.4, 2.4)), (n, (0.6, -7.0, 2.35))])


def s17_samstag(n):
    """Saturday in the club: Opa leads the polonaise, the Pfarrer (robe, shades, glow necklace) right behind him,
    then du, Kevin and Jenny. Opa stops, turns to camera: wink, thumbs up, honk."""
    h = E.jga()
    o = opa((0, 0, 0))
    rave_look(o, 3, shades=True)
    bowtie_on(o)
    p = pfarrer(bible=False)
    rave_look(p, 4, shades=True)
    d = du()
    rave_look(d, 1)
    koks_face(d, jitter=False, n=n)
    g = kevin(rot_z=0.0)
    b = braut(rot_z=0.0)
    f_end = seg_f("END")
    conga([o, p, d, g, b], 1, f_end - 6, x0=-1.6, x1=1.4, y=-0.2, spacing=0.95, rot=R(55))
    C.keys(o.root, "rotation_euler", [(f_end - 6, (0, 0, R(55))), (f_end, (0, 0, R(0)))])
    for c in (p, d, g, b):
        mouth_open(c, [(1, (1.6, 1.1))])
    o.arm(0, [(f, (R(-170 + (20 if (f // 5) % 2 else 0)), 0, R(12))) for f in range(1, f_end - 20, 5)] +
          [(f_end - 2, (R(-150), 0, R(30)))])
    wink(o, f_end + 2, hold=12)
    honk(o, f_end + 8, 2)
    for f in range(8, f_end - 30, 24):
        honk(o, f, 1)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_end + 6, (R(-44), 0, R(4))), (f_end + 18, (R(-50), 0, 0))])
    mouth_open(o, [(1, (1.5, 0.7))])
    for i, lz in enumerate(h["lasers"]):
        C.keys(lz, "rotation_euler", [(1, (0, 0, R(-40 + i * 16))), (n, (0, 0, R(-40 + i * 16 + (60 if i % 2 else -60))))])
    C.keys(h["ball"], "rotation_euler", [(1, (0, 0, 0)), (n, (0, 0, R(300)))])
    cam((-0.6, -7.6, 2.3), (-0.6, 0.3, 1.8), 24, [(1, (-0.8, -8.0, 2.3)), (f_end - 10, (0.4, -6.6, 2.2)),
                                                  (n, (0.6, -6.2, 2.2))])
    tgt_moves([(1, (-0.8, 0.3, 1.8)), (f_end - 10, (0.6, 0.0, 1.9)), (n, (0.8, 0.0, 1.95))])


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
    for ob in C.bpy.data.objects:   # no toon outline on the tiny powder specks / the veil
        if ob.name.startswith(("powder", "veil", "jgaveil")) and "hull" in ob.modifiers:
            ob.modifiers.remove(ob.modifiers["hull"])
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
