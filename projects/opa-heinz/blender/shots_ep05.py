"""EP05 'Wenn du auf Ketamin bist und vor Gericht musst' – shot builder (Blender, clay look, 24 fps).

Usage: python shots_ep05.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du, Opa Heinz (rollator with bike horn, white curly
court-show wig on top of his flat cap), Richterin (black robe, white bib, grey bun, glasses), Schöffe, two police
officers. Helpers shared with EP04 come from shots_ep04.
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
import sets_ep04 as E4  # noqa: E402
import sets_ep05 as E  # noqa: E402
import timeline_ep05 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, jitter_head, mouth_open, plain_lids, sleep_eyes, zees, setup_render)

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep05-gericht", "audio")
SEGS, _ = T.layout()
RANGES = {r["shot"]: r for r in T.shot_ranges()[0]}
SHOT = None
BY = 5.0          # judge bench y (sets_ep05.courtroom)
JUDGE = (0.0, 5.75, 0.45)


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
def head_pt(c, v, f=1):
    """World point of a head-local offset v (x right, y back, z up) from the skull centre, at frame f."""
    sc = C.bpy.context.scene
    sc.frame_set(f)
    C.bpy.context.view_layer.update()
    p = c.head.matrix_world @ Vector((v[0], v[1], c.hz - c.bz - 1.05 + v[2]))
    sc.frame_set(1)
    return p


def wig(o):
    """Opa's white curly court wig, sitting on top of the flat cap (he has seen too many court shows)."""
    m = C.clay("wigwhite", (0.97, 0.97, 0.95), bump=0.35, rough=0.9)
    for z in (0.42, 0.14, -0.14, -0.42):
        for deg in range(0, 360, 26):
            if abs(((deg - 180) + 180) % 360 - 180) < 62:   # leave the face free (face looks to -y)
                continue
            a = R(deg)
            p = head_pt(o, (0.74 * math.sin(a), 0.74 * math.cos(a) * 0.95, z))
            C._parent_keep(C.sphere(tuple(p), 0.17, (1, 1, 1.15), m, None, seg=16, name="curl"), o.head)
    for i in range(9):
        a = R(i * 40)
        p = head_pt(o, (0.42 * math.sin(a), 0.42 * math.cos(a) + 0.05, 0.8))
        C._parent_keep(C.sphere(tuple(p), 0.21, (1, 1, 0.9), m, None, seg=16, name="curl"), o.head)
    C._parent_keep(C.sphere(tuple(head_pt(o, (0, 0.05, 0.92))), 0.26, (1, 1, 0.8), m, None, seg=16, name="curl"),
                   o.head)


def heinz(loc=(0, 0, 0), rollator=True, **k):
    o = opa(loc, rollator=rollator, **k)
    wig(o)
    return o


def richterin(loc=JUDGE, **k):
    k.setdefault("lids", 0.2)
    k.setdefault("rot_z", 0.0)
    r = Char("richterin", loc, skin=(0.93, 0.74, 0.62), top=(0.05, 0.05, 0.06), pants=(0.08, 0.08, 0.09),
             shoes=(0.08, 0.08, 0.09), hair='bun', hair_col=(0.62, 0.62, 0.64), glasses=True, tie=True, pupils=0.09,
             iris=(0.35, 0.25, 0.15), seed=31, **k)
    white = C.clay("beffchen", (0.98, 0.98, 0.97), bump=0)
    for ob in r.body.children:
        if ob.name.startswith(("tie", "knot")):
            ob.data.materials[0] = white
            ob.scale = (1.8, 1.0, 0.55) if ob.name.startswith("tie") else (1.6, 1.0, 1.0)
        if ob.name.startswith("button"):
            ob.hide_render = True
    return r


def gavel_in_hand(c, side, f, s=1.3):
    hp = hand_world(c, side, f)
    g = E.gavel(tuple(hp + Vector((0.0, -0.05, 0.0))), s)
    g.rotation_euler = (R(90), 0, 0)
    attach(g, c.arms[side], f)
    return g


def schoeffe(loc=(0, 0, 0), seated=False, name="schoeffe", **k):
    return Char(name, loc, skin=(0.9, 0.68, 0.55), top=(0.62, 0.56, 0.45), pants=(0.4, 0.36, 0.3),
                shoes=(0.25, 0.15, 0.1), hair='old', hair_col=(0.75, 0.75, 0.75), glasses=True, tie=True,
                belly=1.35, pupils=0.09, seed=41, seated=seated, mustache=(0.6, 0.6, 0.6), **k)


def polizist(loc, name, mustache=False, **k):
    p = Char(name, loc, skin=(0.92, 0.7, 0.56) if not mustache else (0.78, 0.55, 0.4), top=(0.12, 0.2, 0.42),
             pants=(0.1, 0.12, 0.25), shoes=(0.08, 0.08, 0.09), hair='neat', hair_col=(0.25, 0.16, 0.08),
             tie=True, pupils=0.1, seed=51 if mustache else 52, mustache=(0.2, 0.12, 0.06) if mustache else None, **k)
    for ob in p.body.children:
        if ob.name.startswith(("tie", "knot")):
            ob.data.materials[0] = C.clay("coptie", (0.05, 0.07, 0.15), bump=0)
    E.police_cap(p.head, head_world(p))
    C.bpy.context.view_layer.update()
    M = p.body.matrix_world
    rz = p.root.rotation_euler[2]
    C.box(tuple(M @ Vector((0.0, -0.48, p.bz + 0.5))), (0.5, 0.03, 0.17), C.clay("copbadge", (0.98, 0.98, 0.98), bump=0),
          p.body, 0.02, rot=(0, 0, rz))
    S.sign_text("POLIZEI", tuple(M @ Vector((0.0, -0.5, p.bz + 0.47))), 0.1, (0.1, 0.2, 0.5), parent=p.body,
                rot=(R(90), 0, rz))
    return p


def dazed(c, f0=1, strength=1.0):
    """Ketamine face: heavy lids, eyes drifting apart, slack mouth, head slowly lolling."""
    c.lids_to([(f0, 0.5 * strength)])
    c.lids = []
    c.pupil_size([(f0, 1.5)])
    if len(c.pupils) > 1:
        C.keys(c.pupils[0], "rotation_euler", [(f0, (R(-6), 0, R(18) * strength))])
        C.keys(c.pupils[1], "rotation_euler", [(f0, (R(8), 0, R(-14) * strength))])
    mouth_open(c, [(f0, (0.9, 1.5))])


def loll(c, f0, f1, amp=7.0, period=40, base_x=0.0):
    """Slow head roll (K-hole)."""
    f, i = f0, 0
    while f <= f1:
        C.key_idx(c.head, "rotation_euler", 1, [(f, R(amp) * (1 if i % 2 else -1))])
        C.key_idx(c.head, "rotation_euler", 0, [(f, base_x + R(amp * 0.4) * (1 if (i // 2) % 2 else -1))])
        f += period // 2
        i += 1


def point_at(obj, origin, target, f):
    """Key obj (group empty with its long axis +x) at origin, pointing to target."""
    d = Vector(target) - Vector(origin)
    obj.location = origin
    obj.rotation_euler = d.to_track_quat('X', 'Z').to_euler()
    obj.keyframe_insert("location", frame=f)
    obj.keyframe_insert("rotation_euler", frame=f)


def glint(loc, f, parent=None):
    star = C.sphere(tuple(loc), 0.12, (1, 1, 1), C.emit("glint", (1.0, 0.95, 0.8), 40), name="glint")
    if parent:
        C._parent_keep(star, parent)
    C.keys(star, "scale", [(1, (0, 0, 0)), (f, (0, 0, 0)), (f + 3, (1.6, 0.25, 1.6)), (f + 5, (0.3, 1.8, 0.3)),
                           (f + 8, (0, 0, 0))])
    return star


def defence(n, opa_seated=False, du_seated=True, du_dazed=True, opa_kw=None):
    """du + Opa behind the defence table, facing the bench (+y)."""
    d = du((-2.3, 0.0, 0.0), rot_z=R(180), seated=du_seated)
    if du_dazed:
        dazed(d)
        loll(d, 1, n + 20)
    o = heinz((-1.05, -0.05, 0.0), rot_z=R(180), rollator=False, seated=opa_seated, **(opa_kw or {}))
    return d, o


# ------------------------------------------------------------ shots ---
def f01_gericht(n):
    """Court house; crane down from 'AMTSGERICHT' to du (nervous, holds the parking ticket) and Opa (honks)."""
    E.court_exterior()
    o = heinz((1.0, -1.4, 0.0), rot_z=R(-12))
    E.briefcase((0, 0, 0), parent=None, name="opacase")
    bc = C.bpy.data.objects["opacase"]
    bc.parent = o.rol
    bc.location = (0, -0.12, 0.68)
    d = du((-0.75, -1.1, 0.0), rot_z=R(12))
    f_ge = word_f("narrator", 1.715)
    f_fa = word_f("narrator", 2.7)
    honk(o, f_ge + 2, 2)
    o.arm(1, [(f_ge, (R(-50), 0, 0)), (f_ge + 3, (R(-44), 0, R(4))), (f_ge + 12, (R(-50), 0, 0))])
    o.look([(1, (-20, 0)), (f_ge, (0, 0))])
    mouth_open(o, [(1, (1, 1)), (f_ge + 2, (1.3, 1.2)), (f_fa, (1, 1))])
    # du holds up the ticket at 'Falschparken'
    d.arm(0, [(1, (R(-12), 0, R(10))), (f_fa - 4, (R(-12), 0, R(10))), (f_fa + 2, (R(-160), 0, R(12)))])
    hp = hand_world(d, 0, f_fa + 2)
    grp = C.empty(tuple(hp), "ticket")
    C.box(tuple(hp + Vector((0, -0.12, 0.3))), (0.42, 0.02, 0.52), C.clay("ticketpaper", (0.98, 0.93, 0.55), bump=0),
          grp, 0.01)
    S.sign_text("KNÖLLCHEN", tuple(hp + Vector((0, -0.14, 0.44))), 0.07, (0.6, 0.05, 0.05), parent=grp)
    S.sign_text("15 €", tuple(hp + Vector((0, -0.14, 0.24))), 0.13, (0.05, 0.05, 0.05), parent=grp)
    attach(grp, d.arms[0], f_fa + 2)
    C.keys(grp, "scale", [(1, (0, 0, 0)), (f_fa - 1, (0, 0, 0)), (f_fa + 2, (1.7, 1.7, 1.7))])
    d.sweat(2)
    d.lids_to([(1, 0.1)])
    d.lids = []
    d.pupil_size([(1, 0.7)])
    d.look([(1, (0, 0)), (f_ge, (-25, 5))])
    mouth_open(d, [(1, (0.8, 0.6))])
    cam((0.3, -15.0, 8.5), (0.0, 5.0, 6.8), 34,
        [(1, (0.3, -15.0, 8.0)), (f_ge - 8, (0.3, -14.0, 7.2)), (f_ge + 6, (-0.2, -7.9, 2.5)), (n, (-0.25, -7.4, 2.45))])
    tgt_moves([(1, (0.0, 5.0, 6.8)), (f_ge - 8, (0.0, 5.0, 6.6)), (f_ge + 6, (-0.3, -1.2, 1.85)), (n, (-0.35, -1.2, 1.95))])


def f02_anwalt(n):
    """Opa close: 'Ich mach deinen Anwalt' – the wig pops onto his cap. 'Gerichtsshow' – thought bubble TV."""
    E.court_exterior()
    o = opa((1.0, -1.4, 0.0), rot_z=R(-12))
    speak(o, "O1")
    f_an = word_f("opa", 0.916)
    f_ge = word_f("opa", 2.159)
    # the wig appears at 'Anwalt' (built on a separate empty that pops from 0 to 1)
    wig(o)
    curls = [ch for ch in o.head.children if ch.name.startswith("curl")]
    hw = head_world(o, 0.4)
    wg = C.empty(tuple(hw), "wiggrp")
    for cu in curls:
        attach(cu, wg, 1)
    C._parent_keep(wg, o.head)
    C.keys(wg, "scale", [(1, (0, 0, 0)), (f_an - 2, (0, 0, 0)), (f_an + 2, (1.2, 1.2, 1.2)), (f_an + 5, (1, 1, 1))])
    C.keys(wg, "location", [(f_an - 2, wg.location + Vector((0, 0, 1.2))), (f_an + 2, wg.location.copy())])
    o.arm(0, [(1, (R(-50), 0, 0)), (f_an - 4, (R(-50), 0, 0)), (f_an + 1, (R(-160), 0, R(10))), (f_an + 9, (R(-50), 0, 0))])
    o.look([(1, (0, 0)), (f_ge, (0, 0)), (f_ge + 4, (-15, 22))])
    o.lids_to([(1, 0.3), (f_ge, 0.3), (f_ge + 4, 0.5)])
    o.lids = []
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_an, b.location[2] + 0.06)])
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (f_ge, 0), (f_ge + 8, R(-9))])
    # thought bubble: a TV with a gavel on screen
    bc = head_world(o) + Vector((-0.95, -0.2, 0.95))
    bub = C.empty(tuple(bc), "bubble")
    wm = C.clay("bubble", (0.98, 0.98, 0.98), bump=0)
    C.sphere(tuple(bc), 0.66, (1.25, 0.35, 0.95), wm, bub)
    for dx, dz, r in ((0.62, -0.78, 0.13), (0.86, -0.98, 0.08)):
        C.sphere(tuple(bc + Vector((dx, 0, dz))), r, (1, 0.5, 1), wm, bub)
    C.box(tuple(bc + Vector((0, -0.26, -0.02))), (0.95, 0.12, 0.7), C.clay("tvbody", (0.2, 0.2, 0.22), bump=0), bub, 0.06)
    C.box(tuple(bc + Vector((0, -0.33, 0.0))), (0.78, 0.02, 0.54), C.emit("tvscreen", (0.55, 0.75, 1.0), 1.5), bub, 0.02)
    gv = E.gavel(tuple(bc + Vector((-0.12, -0.36, -0.12))), 0.9, bub)
    gv.rotation_euler = (R(90), R(-40), 0)
    S.sign_text("GERICHT 24/7", tuple(bc + Vector((0, -0.36, 0.17))), 0.07, (0.95, 0.95, 0.95), parent=bub)
    C.keys(bub, "scale", [(1, (0, 0, 0)), (f_ge - 2, (0, 0, 0)), (f_ge + 3, (1.12, 1.12, 1.12)), (f_ge + 6, (1, 1, 1))])
    hw = head_world(o)
    cam((hw.x - 0.7, hw.y - 4.8, hw.z + 0.1), (hw.x - 0.45, hw.y, hw.z + 0.3), 36,
        [(1, (hw.x - 0.7, hw.y - 4.8, hw.z + 0.05)), (n, (hw.x - 0.7, hw.y - 4.3, hw.z + 0.15))])


def f03_klo(n):
    """Toilet stall: du takes out the house key with a little heap of powder, sniffs it off the tip. Gone."""
    E.toilet_stall()
    d = du((0.0, -0.4, 0.0))
    f_kl = word_f("narrator", 4.039)
    f_ke = word_f("narrator", 4.692)
    f_mi = word_f("narrator", 5.351)
    f_hs = word_f("narrator", 5.701)
    f_sn = f_mi + 2                                    # the sniff
    UP = (R(-128), 0, R(34))                           # left hand up at the nose
    LOW = (R(-70), 0, R(40))                           # left hand in front of the chest
    d.arm(0, [(1, (R(-10), 0, R(5))), (f_kl - 2, (R(-10), 0, R(5))), (f_kl + 4, LOW), (f_ke + 2, LOW),
              (f_sn - 4, UP), (f_sn + 4, UP), (f_hs + 2, LOW), (n, (R(-60), 0, R(35)))])
    # the key, animated in world space: shown in front of the chest, then the tip goes to the left nostril
    key, pw = E.house_key((0, 0, 0), 1.5)
    nose = head_pt(d, (0.05, -0.74, -0.12), f_sn)
    for f in (f_kl + 4, f_ke + 2, f_sn - 4, f_sn + 4, f_hs + 2, n):
        hp = hand_world(d, 0, f)
        at_nose = f_sn - 4 <= f <= f_sn + 4
        tgt = nose if at_nose else hp + Vector((0.6, -0.5, 0.25))
        org = hp + Vector((-0.02, -0.12, 0.05))
        if at_nose:
            org = nose + (hp - nose).normalized() * 0.47
        point_at(key, org, tgt, f)
    C.keys(key, "scale", [(1, (0, 0, 0)), (f_kl + 1, (0, 0, 0)), (f_kl + 4, (1, 1, 1))])
    C.keys(pw, "scale", [(1, (1.3, 1.0, 0.55)), (f_sn, (1.3, 1.0, 0.55)), (f_sn + 3, (0, 0, 0))])
    # face: looks at the key, sniff (head jerk back), then the K sets in: lids sink, eyes drift, head lolls
    d.look([(1, (0, 0)), (f_kl, (0, 0)), (f_kl + 4, (-20, -25)), (f_sn - 4, (-10, -15)), (f_sn + 2, (0, 5))])
    d.lids_to([(1, 0.25), (f_sn, 0.2), (f_sn + 2, 0.0), (f_hs + 4, 0.15), (n - 10, 0.55)])
    d.lids = []
    d.pupil_size([(1, 1.0), (f_sn + 2, 1.0), (n - 10, 1.6)])
    mouth_open(d, [(1, (1, 1)), (f_sn - 2, (0.8, 0.5)), (f_sn + 3, (1.2, 0.6)), (f_hs + 6, (0.9, 1.0)), (n, (0.9, 1.6))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, 0), (f_sn - 3, R(4)), (f_sn, R(-16)), (f_sn + 6, R(-4)),
                                            (f_hs + 4, 0)])
    if len(d.pupils) > 1:
        C.keys(d.pupils[0], "rotation_euler", [(f_hs + 8, (0, 0, 0)), (n, (R(-6), 0, R(20)))])
        C.keys(d.pupils[1], "rotation_euler", [(f_hs + 8, (0, 0, 0)), (n, (R(8), 0, R(-16)))])
    C.key_idx(d.head, "rotation_euler", 1, [(f_hs + 6, 0), (n, R(14))])
    C.key_idx(d.body, "rotation_euler", 1, [(f_hs + 6, 0), (n, R(-4))])
    hw = head_world(d)
    cam((0.35, -4.3, 2.3), (0.05, -0.4, 1.95), 40, [(1, (0.35, -4.4, 2.3)), (f_sn, (0.3, -3.5, 2.35)),
                                                     (n, (0.3, -3.2, 2.35))], fstop=4.0)
    tgt_moves([(1, (0.0, -0.4, 1.7)), (f_ke, (0.0, -0.4, 1.9)), (f_sn, (hw.x, hw.y, hw.z - 0.15)),
               (n, (hw.x, hw.y, hw.z - 0.1))])


def f04_saal(n):
    """Over du's shoulder: the court room stretches away, the judge recedes to a dot (dolly-zoom)."""
    h = E.courtroom()
    d, o = defence(n, du_seated=False)
    r = richterin()
    r.look([(1, (0, -5))])
    room = h["room"]
    f_dr = word_f("narrator", 7.99)
    f_la = word_f("narrator", 8.662)
    C.keys(room, "scale", [(1, (1, 1, 1)), (5, (1, 1, 1)), (f_la + 4, (1, 5.5, 1)), (n, (1, 6.2, 1))])
    C.keys(r.root, "location", [(1, JUDGE), (5, JUDGE), (f_la + 4, (0, JUDGE[1] * 5.5 - 0.3, JUDGE[2])),
                                (n, (0, JUDGE[1] * 6.2 - 0.4, JUDGE[2]))])
    c, tgt = cam((-1.7, -3.6, 4.0), (0.0, 5.0, 2.4), 46,
                 [(1, (-1.7, -3.6, 4.0)), (n, (-1.65, -3.0, 3.9))])
    C.keys(c.data, "lens", [(1, 46), (5, 46), (f_la + 4, 24), (n, 22)])
    tgt_moves([(1, (0.0, 5.0, 2.4)), (f_la + 4, (0.0, 25.0, 2.6)), (n, (0.0, 30.0, 2.6))])


def f05_erheben(n):
    """Judge bangs the gavel: 'Der Angeklagte möge sich erheben.'"""
    E.courtroom()
    r = richterin()
    speak(r, "R1")
    BANG_UP, BANG_DN = (R(-150), 0, R(-10)), (R(-80), 0, R(-10))
    r.arm(1, [(1, (R(-80), 0, R(-10))), (3, BANG_UP), (6, BANG_DN), (9, BANG_UP), (12, BANG_DN), (n, BANG_DN)])
    r.arm(0, [(1, (R(-60), 0, R(20)))])
    gavel_in_hand(r, 1, 1)
    C.box((0.9, BY - 0.38, 1.79), (0.3, 0.3, 0.06), C.clay("block", E.WOOD, bump=0.05), None, 0.02)
    r.look([(1, (0, -8))])
    for b in r.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    hw = head_world(r)
    cam((0.5, 1.4, 2.4), (hw.x + 0.2, hw.y, hw.z - 0.4), 34, [(1, (0.5, 1.4, 2.4)), (n, (0.45, 2.0, 2.5))])


def f06_aufstehen(n):
    """du rises behind the table. Very, very slowly (rises from below like a lift). Opa checks his watch."""
    E.courtroom()
    d = du((-2.3, 0.0, -0.95), rot_z=R(180))
    dazed(d)
    loll(d, 1, n + 20, amp=5, period=36)
    C.keys(d.root, "location", [(1, (-2.3, 0.0, -0.95)), (n, (-2.3, 0.0, -0.05))])
    C.set_linear(d.root)
    o = heinz((-0.35, 0.1, 0.0), rot_z=R(160), rollator=False)
    f_vi = word_f("narrator", 10.627)
    o.arm(1, [(1, (R(-40), 0, 0)), (f_vi - 6, (R(-40), 0, 0)), (f_vi, (R(-95), 0, R(-55)))])
    o.look([(1, (-30, 0)), (f_vi, (10, -25))])
    o.lids_to([(1, 0.4), (f_vi + 6, 0.65)])
    o.lids = []
    mouth_open(o, [(1, (1, 1)), (f_vi + 8, (1, 1)), (f_vi + 14, (1.3, 2.4)), (n, (1.2, 2.0))])
    # time lapse: the spectators behind fall asleep, the clock spins
    for i, x in enumerate((-4.2, -2.6, 2.6, 4.0)):
        s = Char("zuschauer%d" % i, (x, -2.2, -0.3), top=((0.6, 0.3, 0.3), (0.3, 0.5, 0.4), (0.5, 0.5, 0.6),
                 (0.7, 0.6, 0.3))[i], hair=('neat', 'old', 'bun', 'neat')[i], seed=60 + i, seated=True, lids=0.2)
        sleep_eyes(s, 20 + i * 8)
        C.key_idx(s.head, "rotation_euler", 1, [(20 + i * 8, 0), (28 + i * 8, R(18 if i % 2 else -18))])
    clk = C.empty((0, -4.45, 4.6), "clock2")
    C.cyl((0, -4.45, 4.6), 0.45, 0.08, C.clay("clockface", (0.97, 0.97, 0.95), bump=0), clk, rot=(R(90), 0, 0))
    C.torus((0, -4.5, 4.6), 0.45, 0.05, C.clay("clockrim", (0.1, 0.1, 0.1)), clk, rot=(R(90), 0, 0))
    hand = C.empty((0, -4.52, 4.6), "clockhandpiv", clk)
    C.capsule((0, -4.52, 4.6), (0, -4.52, 4.95), 0.03, C.clay("clockhand", (0.05, 0.05, 0.05)), hand, "h")
    C.keys(hand, "rotation_euler", [(1, (0, 0, 0)), (n, (0, R(360 * 4), 0))])
    C.set_linear(hand)
    C.box((0, -4.6, 3.5), (13, 0.2, 7), C.clay("courtwall", (0.92, 0.88, 0.8), bump=0.03), None, 0, "frontwall")
    C.box((-3.5, -4.48, 1.6), (1.6, 0.1, 3.2), C.clay("door5", E.WOOD, bump=0.06), None, 0.03, "courtdoor")
    cam((-2.1, 4.1, 2.3), (-2.0, -0.5, 1.7), 32, [(1, (-2.1, 4.1, 2.2)), (n, (-2.0, 3.6, 2.35))])
    tgt_moves([(1, (-2.0, 0.0, 1.2)), (n, (-1.9, 0.0, 1.95))])


def _frontwall():
    C.box((0, -4.6, 3.5), (13, 0.2, 7), C.clay("courtwall", (0.92, 0.88, 0.8), bump=0.03), None, 0, "frontwall")
    C.box((-3.5, -4.48, 1.6), (1.6, 0.1, 3.2), C.clay("door5", E.WOOD, bump=0.06), None, 0.03, "courtdoor")


def kneeling_du(loc=(0.0, 1.9, 0.0)):
    """du on all fours = a chair: seated rig rotated 90° about x (thighs down, shins on the floor, head to -y)."""
    d = du((loc[0], loc[1], 0.78), seated=True)
    d.root.rotation_euler[0] = R(90)
    d.arm(0, [(1, (R(-92), 0, R(4)))])
    d.arm(1, [(1, (R(-92), 0, R(-4)))])
    C.key_idx(d.head, "rotation_euler", 0, [(1, R(-82))])
    dazed(d)
    return d


def f07_stuhl(n):
    """du is now a chair (on all fours in the aisle). The Schöffe walks over and sits down on him."""
    E.courtroom()
    _frontwall()
    d = kneeling_du()
    f_sc = word_f("narrator", 12.876)
    f_au = word_f("narrator", 13.651)
    # Schöffe walks in from the right, then (swap) sits on du's back
    s1 = schoeffe((4.5, 1.2, 0.0), rot_z=R(90))
    walk(s1, [(1, (4.5, 1.2, 0)), (f_sc - 8, (4.5, 1.2, 0)), (f_au - 2, (0.9, 1.25, 0))], bob=0.05, step=8)
    s2 = schoeffe((0.0, 1.0, 0.85), seated=True, name="schoeffe_s", rot_z=R(15))
    for o, (a, b) in ((s1, (1, 0)), (s2, (0, 1))):
        C.keys(o.root, "scale", [(1, (a, a, a)), (f_au, (a, a, a)), (f_au + 1, (b, b, b))])
    C.keys(s2.root, "location", [(f_au, (0.0, 1.0, 1.05)), (f_au + 3, (0.0, 1.0, 0.8)), (f_au + 6, (0.0, 1.0, 0.85))])
    s2.look([(1, (-10, 0))])
    s2.lids_to([(1, 0.35)])
    s2.lids = []
    s1.lids_to([(1, 0.35)])
    s1.lids = []
    # du squashes a little when the Schöffe lands
    C.keys(d.body, "scale", [(f_au, (1, 1, 1)), (f_au + 3, (1.05, 1.05, 0.9)), (f_au + 8, (1, 1, 1))])
    loll(d, 1, n + 20, amp=4, period=40, base_x=R(-82))
    r = richterin()
    r.look([(1, (0, -20))])
    o = heinz((-2.6, 0.2, 0.0), rot_z=R(-140), rollator=False)
    o.look([(1, (20, -20))])
    cam((0.25, -3.4, 1.05), (0.05, 0.6, 1.25), 28, [(1, (0.25, -3.4, 1.05)), (n, (0.2, -2.9, 1.0))])


def f08_moebel(n):
    """Judge leans over the bench, glasses down: 'Herr Verteidiger, ist Ihr Mandant ein Möbelstück?'"""
    E.courtroom()
    r = richterin()
    speak(r, "R2")
    f_mo = word_f("richterin", 4.729)
    C.keys(r.body, "rotation_euler", [(1, (0, 0, 0)), (f_mo - 10, (R(14), 0, 0)), (n, (R(16), 0, 0))])
    r.arm(0, [(1, (R(-60), 0, R(20))), (f_mo - 6, (R(-110), 0, R(25)))])
    r.look([(1, (0, -25)), (f_mo, (0, -32))])
    if r.glasses:
        C.keys(r.glasses, "location", [(1, r.glasses.location.copy()), (f_mo - 6, r.glasses.location + Vector((0, 0, -0.1)))])
    for i, b in enumerate(r.brows):
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_mo, b.location[2] + (0.12 if i else -0.03))])
    hw = head_world(r)
    cam((0.4, 2.2, 1.3), (hw.x, hw.y, hw.z - 0.25), 30, [(1, (0.4, 2.2, 1.3)), (n, (0.35, 2.7, 1.45))])


def f09_einspruch(n):
    """Opa jumps up: 'EINSPRUCH!' – low angle, finger in the air, the wig bounces."""
    E.courtroom()
    o = heinz((-1.05, 0.0, 0.0), rot_z=R(180), rollator=False)
    speak(o, "O2", amp=1.3)
    C.key_idx(o.root, "location", 2, [(1, -0.25), (3, 0.35), (7, 0.0)])
    o.arm(1, [(1, (R(-40), 0, 0)), (4, (R(-175), 0, R(-8)))])
    o.lids_to([(1, 0.0)])
    o.lids = []
    o.pupil_size([(1, 0.8)])
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.1)])
    hw = head_world(o)
    c, tgt = cam((-1.6, 3.2, 0.9), (hw.x, hw.y, hw.z - 0.2), 26, [(1, (-1.6, 3.4, 0.9)), (n, (-1.4, 2.6, 1.0))])
    C.shake(c, 3, 10, amp=0.05, seed=2)


def f10_wogegen(n):
    """Judge, deadpan: 'Wogegen?' – one eyebrow."""
    E.courtroom()
    r = richterin()
    speak(r, "R3")
    r.lids_to([(1, 0.45)])
    r.lids = []
    r.look([(1, (0, -20))])
    for i, b in enumerate(r.brows):
        C.key_idx(b, "location", 2, [(1, b.location[2] + (0.13 if i else -0.02))])
    r.arm(1, [(1, (R(-80), 0, R(-10)))])
    gavel_in_hand(r, 1, 1)
    hw = head_world(r)
    cam((0.2, 2.7, 2.6), (hw.x, hw.y, hw.z - 0.15), 40, [(1, (0.2, 2.7, 2.6)), (n, (0.2, 3.1, 2.65))])


def f11_alles(n):
    """'GEGEN ALLES!' – Opa throws both arms up, files fly."""
    E.courtroom()
    o = heinz((-1.05, 0.0, 0.0), rot_z=R(180), rollator=False)
    speak(o, "O3", amp=1.3)
    o.arm(0, [(1, (R(-60), 0, R(10))), (5, (R(-170), 0, R(35)))])
    o.arm(1, [(1, (R(-175), 0, R(-8))), (5, (R(-170), 0, R(-35)))])
    o.lids_to([(1, 0.0)])
    o.lids = []
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.1)])
    rnd = random.Random(4)
    for i in range(10):
        p0 = Vector((-1.4 + rnd.uniform(-0.6, 0.6), 0.9, 1.05))
        sh = C.box(tuple(p0), (0.42, 0.55, 0.01), C.clay("paper5", (0.97, 0.97, 0.95), bump=0), None, 0.0, "paper")
        p1 = p0 + Vector((rnd.uniform(-2.5, 2.5), rnd.uniform(0.5, 3.0), rnd.uniform(1.5, 3.0)))
        C.keys(sh, "location", [(4, p0), (4 + 10 + i % 4, p1), (n + 10, p1 + Vector((0, 0, -1.5)))])
        C.keys(sh, "rotation_euler", [(4, (0, 0, 0)), (n, (R(rnd.uniform(200, 500)), R(rnd.uniform(-90, 90)), R(rnd.uniform(0, 300))))])
    hw = head_world(o)
    c, tgt = cam((-0.9, 3.6, 1.9), (hw.x, hw.y, hw.z - 0.3), 30, [(1, (-0.9, 3.3, 1.9)), (n, (-0.9, 3.9, 2.0))])
    C.shake(c, 4, n, amp=0.04, seed=5)


def f12_verhaftet(n):
    """Opa honks, snatches the gavel, bangs it. Two officers carry him out horizontally – he keeps honking."""
    E.courtroom()
    f_hu = word_f("narrator", 14.861)
    f_ha = word_f("narrator", 16.234)
    f_ve = word_f("narrator", 16.913)
    r = richterin()
    r.arm(1, [(1, (R(-80), 0, R(-10)))])
    r.look([(1, (25, -15))])
    o = heinz((0.0, 2.6, 0.0), rot_z=R(-20))
    honk(o, f_hu, 3)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_hu, (R(-44), 0, R(4))), (f_hu + 12, (R(-50), 0, 0))])
    # the gavel flies from the bench into Opa's raised hand
    o.arm(0, [(1, (R(-50), 0, 0)), (f_ha - 6, (R(-50), 0, 0)), (f_ha, (R(-170), 0, R(10))), (f_ha + 4, (R(-110), 0, R(10))),
              (f_ha + 7, (R(-170), 0, R(10))), (f_ha + 10, (R(-110), 0, R(10)))])
    hp = hand_world(o, 0, f_ha)
    gv = E.gavel((0, 0, 0), 1.3)
    gv.rotation_euler = (R(90), 0, 0)
    C.keys(gv, "location", [(1, (0.6, BY - 0.3, 1.85)), (f_ha - 7, (0.6, BY - 0.3, 1.85)),
                            (f_ha - 3, (0.4, 3.6, 3.2)), (f_ha, tuple(hp + Vector((0, -0.05, 0))))])
    C.keys(gv, "rotation_euler", [(f_ha - 7, (R(90), 0, 0)), (f_ha, (R(90 + 720), 0, 0))])
    # world animation until it lands, then it follows the hand (Child Of with the inverse taken at landing)
    sc = C.bpy.context.scene
    hand_follow = C.empty(tuple(hp), "gavelfollow")
    attach(hand_follow, o.arms[0], f_ha)
    sc.frame_set(f_ha)
    C.bpy.context.view_layer.update()
    con = gv.constraints.new('CHILD_OF')
    con.target = hand_follow
    con.inverse_matrix = hand_follow.matrix_world.inverted()
    sc.frame_set(1)
    con.influence = 0.0
    con.keyframe_insert("influence", frame=f_ha - 1)
    con.influence = 1.0
    con.keyframe_insert("influence", frame=f_ha)
    # two officers rush in from the left, lift Opa onto their shoulders, carry him out to the right
    p1 = polizist((-7.0, 2.2, 0.0), "cop1", rot_z=R(-90))
    p2 = polizist((-7.6, 3.1, 0.0), "cop2", mustache=True, rot_z=R(-90))
    t0, t1 = f_ve - 14, f_ve - 2
    walk(p1, [(1, (-7.0, 2.2, 0)), (t0, (-7.0, 2.2, 0)), (t1, (-0.4, 2.2, 0)), (t1 + 6, (-0.4, 2.2, 0)),
              (n, (5.5, 2.2, 0))], bob=0.08, step=6)
    walk(p2, [(1, (-7.6, 3.1, 0)), (t0, (-7.6, 3.1, 0)), (t1, (0.5, 3.1, 0)), (t1 + 6, (0.5, 3.1, 0)),
              (n, (6.4, 3.1, 0))], bob=0.08, step=6)
    for p in (p1, p2):
        p.arm(0, [(1, (R(-30), 0, 0)), (t1, (R(-30), 0, 0)), (t1 + 4, (R(-175), 0, R(5)))])
        p.arm(1, [(1, (R(-30), 0, 0)), (t1, (R(-30), 0, 0)), (t1 + 4, (R(-175), 0, R(-5)))])
        p.lids_to([(1, 0.25)])
        p.lids = []
        mouth_open(p, [(1, (0.8, 0.4))])
    # Opa goes horizontal and rides out on their hands, still honking with the gavel in the air
    C.keys(o.root, "rotation_euler", [(t1 + 2, (0, 0, R(-20))), (t1 + 6, (R(-90), 0, R(90)))])
    C.keys(o.root, "location", [(t1 + 2, (0.0, 2.6, 0.0)), (t1 + 6, (0.6, 2.65, 2.75)), (n, (6.5, 2.65, 2.75))])
    # the rollator stays on the floor and follows by itself
    sc.frame_set(1)
    C.bpy.context.view_layer.update()
    mw = o.rol.matrix_world.copy()
    o.rol.parent = None
    o.rol.matrix_world = mw
    rl = mw.translation.copy()
    C.keys(o.rol, "location", [(1, rl), (t1 + 8, rl), (n, rl + Vector((5.5, 0, 0)))])
    for f in range(t1 + 8, n, 7):
        honk(o, f, 1)
    o.look([(1, (0, 0))])
    mouth_open(o, [(1, (1, 1)), (t1 + 6, (1.4, 1.6))])
    cam((1.2, -3.4, 3.0), (-0.2, 2.8, 1.8), 24, [(1, (1.2, -3.4, 3.0)), (n, (1.9, -3.2, 2.9))])
    tgt_moves([(1, (-0.2, 2.8, 1.8)), (t1, (0.0, 2.8, 2.3)), (n, (2.2, 2.8, 2.7))])


def f13_frei(n):
    """du (still a chair, Schöffe on top) is acquitted. The judge has no gavel any more – she bangs her shoe."""
    E.courtroom()
    _frontwall()
    d = kneeling_du((0.0, 1.9, 0.0))
    loll(d, 1, n + 20, amp=4, period=40, base_x=R(-82))
    s2 = schoeffe((0.0, 1.0, 0.85), seated=True, name="schoeffe_s", rot_z=R(15))
    s2.lids_to([(1, 0.8)])
    s2.lids = []
    zees(s2, 6, n, every=16)
    r = richterin()
    BANG_UP, BANG_DN = (R(-150), 0, R(-10)), (R(-80), 0, R(-10))
    f_fr = word_f("narrator", 18.567)
    r.arm(1, [(1, BANG_DN), (f_fr - 4, BANG_UP), (f_fr, BANG_DN), (f_fr + 5, BANG_UP), (f_fr + 9, BANG_DN)])
    hp = hand_world(r, 1, 1)
    shoe = C.sphere(tuple(hp + Vector((0, -0.1, 0.12))), 0.17, (0.75, 1.6, 0.6), C.clay("judgeshoe", (0.1, 0.06, 0.05),
                    gloss=True), name="judgeshoe")
    attach(shoe, r.arms[1], 1)
    r.look([(1, (0, -18))])
    cam((0.15, -3.0, 1.0), (0.0, 1.0, 1.3), 28, [(1, (0.15, -3.0, 1.0)), (n, (0.1, -2.5, 0.95))])
    tgt_moves([(1, (0.0, 1.0, 1.25)), (n, (0.0, 1.5, 1.45))])


def f14_zelle(n):
    """Cell: Opa unscrews the bars with his Allen key, one by one they fall. He steps out: wink, thumbs up, honk."""
    h = E.cell()
    o = heinz((0.0, 0.6, 0.0), rot_z=R(0))
    f_ze = word_f("narrator", 20.904)
    f_in = word_f("narrator", 21.886)
    f_r = word_f("opa", 6.462)
    # Allen key in the left hand, glints at 'Inbusschlüssel'
    o.arm(0, [(1, (R(-50), 0, 0)), (6, (R(-95), 0, R(-25)))] +
          [(f, (R(-95 + 18 * ((f // 3) % 2)), 0, R(-25))) for f in range(8, f_in - 4, 3)] +
          [(f_in, (R(-165), 0, R(-5)))])
    hp = hand_world(o, 0, f_in)
    key = E4.hexkey(tuple(hp + Vector((0.0, -0.05, 0.12))), s=1.3)
    key.rotation_euler[1] = R(180)
    attach(key, o.arms[0], f_in)
    glint(hp + Vector((0.15, -0.1, 0.75)), f_in + 3, o.arms[0])
    # bars fall forward one after another (middle ones first), rails drop
    order = [5, 4, 6, 3, 7, 2, 8, 1, 9, 0, 10]
    for k, i in enumerate(order):
        b = h["bars"][i]
        st = 6 + k * 3
        x = b.location.x
        b.location = (x, -0.6, 0.0)
        for v in b.data.vertices:          # pivot at the base
            v.co.z += 2.8
        b.keyframe_insert("location", frame=1)
        C.keys(b, "rotation_euler", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 7, (R(88), 0, R((i - 5) * 4)))])
    for j, rl in enumerate(h["rails"]):
        z0 = rl.location.z
        C.keys(rl, "location", [(1, (0, -0.6, z0)), (8 + 3 * 11, (0, -0.6, z0)), (8 + 3 * 11 + 6, (0, -1.0 - j * 0.3, 0.06))])
        C.keys(rl, "rotation_euler", [(8 + 3 * 11, (0, 0, 0)), (8 + 3 * 11 + 6, (0, R(4 - j * 3), R(6 * (j - 1))))])
    # Opa rolls out through the gap and up to the camera
    walk(o, [(1, (0.0, 0.6, 0)), (f_in + 6, (0.0, 0.6, 0)), (f_r - 16, (0.15, -2.4, 0))], bob=0.03, step=12)
    speak(o, "O4")
    wink(o, f_r + 2, hold=10)
    o.arm(0, [(f_r - 4, (R(-50), 0, 0)), (f_r + 4, (R(-150), 0, R(30))), (n, (R(-150), 0, R(30)))])
    honk(o, f_r + 18, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_r + 14, (R(-50), 0, 0)), (f_r + 18, (R(-44), 0, R(4))), (f_r + 28, (R(-50), 0, 0))])
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (f_r, 0), (f_r + 6, R(-8))])
    o.look([(1, (0, -5))])
    o.lids_to([(1, 0.3)])
    c, tgt = cam((0.2, -7.2, 2.4), (0.0, 0.5, 1.9), 30,
                 [(1, (0.2, -7.4, 2.4)), (f_in + 6, (0.2, -6.6, 2.4)), (f_r - 10, (-0.2, -6.8, 2.5)), (n, (-0.2, -6.4, 2.5))])
    hw_end = Vector((0.15, -2.4, 2.65))
    tgt_moves([(1, (0.0, 0.5, 1.9)), (f_in + 6, (0.0, 0.3, 2.2)), (f_r - 10, tuple(hw_end - Vector((0.3, 0, 0.35)))),
               (n, tuple(hw_end - Vector((0.3, 0, 0.35))))])
    C.keys(c.data, "lens", [(1, 30), (f_in + 6, 30), (f_r - 10, 40)])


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
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
