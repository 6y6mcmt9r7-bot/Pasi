"""EP06 'Wenn du auf LSD bist und zum Zahnarzt musst' – shot builder (Blender, clay look, 24 fps).

Usage: python shots_ep06.py <shot> <outdir> [--still FRAME]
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


# ------------------------------------------------------------ shots ---
def f01_praxis(n):
    """Practice front; crane down from the giant tooth to du (nervous) and Opa (honks at 'Zahnarzt')."""
    tg = E.praxis_exterior()
    o = opa((0.95, -1.3, 0.0), rot_z=R(-12))
    d = du((-0.8, -1.0, 0.0), rot_z=R(12))
    f_za = word_f("narrator", 1.844)
    f_ko = word_f("narrator", 2.749)
    tooth_wiggle(tg, f_za)
    honk(o, f_za + 2, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_za, (R(-44), 0, R(4))), (f_za + 12, (R(-50), 0, 0))])
    o.look([(1, (-20, 0)), (f_za, (0, 0))])
    mouth_open(o, [(1, (1, 1)), (f_za + 2, (1.4, 1.3)), (f_ko, (1, 1))])
    d.sweat(2)
    d.lids_to([(1, 0.05)])
    d.lids = []
    d.pupil_size([(1, 0.7)])
    d.look([(1, (0, 12)), (f_za - 6, (0, 12)), (f_za, (-25, 5))])
    # 'Nur Kontrolle': du clamps a hand over his mouth
    d.arm(0, [(1, (R(-12), 0, R(10))), (f_ko - 3, (R(-12), 0, R(10))), (f_ko + 3, (R(-150), 0, R(42)))])
    mouth_open(d, [(1, (0.8, 0.6))])
    cam((0.3, -13.0, 7.0), (0.0, 3.7, 5.2), 34,
        [(1, (0.3, -13.0, 6.8)), (f_za - 10, (0.3, -12.0, 6.2)), (f_za + 8, (0.0, -7.6, 2.6)), (n, (0.0, -7.1, 2.5))])
    tgt_moves([(1, (0.0, 3.7, 5.2)), (f_za - 10, (0.0, 3.7, 5.0)), (f_za + 8, (0.05, -1.1, 1.95)),
               (n, (0.05, -1.1, 2.0))])


def f02_gebiss(n):
    """Opa close: 'Keine Angst, Junge. Ich hab meine Zähne auch dabei.' – pulls the dentures out of his
    cardigan pocket; they chatter in his hand. His own mouth is toothless."""
    E.praxis_exterior()
    o = opa((0.95, -1.3, 0.0), rot_z=R(-12))
    toothless(o)
    speak(o, "O1")
    f_ze = word_f("opa", 2.095)
    f_da = word_f("opa", 2.659)
    HOLD = (R(-118), 0, R(24))
    o.arm(0, [(1, (R(-50), 0, 0)), (f_ze - 6, (R(-50), 0, 0)), (f_ze - 2, (R(-30), 0, R(-30))), (f_ze + 3, HOLD)])
    hp = hand_world(o, 0, f_ze + 3)
    g, jaw = E.dentures(tuple(hp + Vector((0.05, -0.18, 0.12))), 1.2)
    attach(g, o.arms[0], f_ze + 3)
    C.keys(g, "scale", [(1, (0, 0, 0)), (f_ze - 1, (0, 0, 0)), (f_ze + 3, (1.3, 1.3, 1.3)), (f_ze + 6, (1, 1, 1))])
    E.chatter(jaw, f_ze + 3, n, period=4)
    glint(hp + Vector((0.2, -0.3, 0.35)), f_da, o.arms[0])
    o.look([(1, (0, 0)), (f_ze, (0, 0)), (f_ze + 3, (-20, -15)), (f_da + 4, (0, 0))])
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_ze, b.location[2] + 0.07)])
    o.lids_to([(1, 0.25)])
    o.lids = []
    hw = head_world(o)
    cam((hw.x - 0.6, hw.y - 4.6, hw.z - 0.15), (hw.x - 0.35, hw.y, hw.z - 0.35), 36,
        [(1, (hw.x - 0.6, hw.y - 4.7, hw.z - 0.15)), (n, (hw.x - 0.6, hw.y - 4.1, hw.z - 0.1))])


def f03_lsd(n):
    """Waiting room: du takes a tiny paper tab and puts it on his tongue. Opa sleeps next to him."""
    E.waiting_room()
    d = du((0.3, 1.2, 0.1), seated=True)
    o = opa((-0.6, 1.2, 0.1), seated=True, rollator=False)
    toothless(o)
    sleep_eyes(o, 1)
    C.key_idx(o.head, "rotation_euler", 1, [(1, R(-16))])
    zees(o, 6, n, every=18)
    f_ni = word_f("narrator", 4.384)
    f_ls = word_f("narrator", 4.933)
    f_pa = word_f("narrator", 6.169)
    UP = (R(-130), 0, R(30))
    d.arm(0, [(1, (R(-40), 0, R(10))), (f_ni - 4, (R(-40), 0, R(10))), (f_ni + 2, (R(-95), 0, R(25))),
              (f_ls - 2, UP), (f_ls + 6, UP), (f_ls + 12, (R(-40), 0, R(10)))])
    # tab in the hand (gone when it lands on the tongue)
    hp = hand_world(d, 0, f_ni + 2)
    tabm = C.emit("tab", (1.0, 0.3, 0.8), 1.5)
    tab1 = C.box(tuple(hp + Vector((0.02, -0.16, 0.08))), (0.13, 0.01, 0.13), tabm, None, 0.005, "tab")
    attach(tab1, d.arms[0], f_ni + 2)
    C.keys(tab1, "scale", [(1, (0, 0, 0)), (f_ni, (0, 0, 0)), (f_ni + 2, (1, 1, 1)), (f_ls + 3, (1, 1, 1)),
                           (f_ls + 4, (0, 0, 0))])
    # tongue sticks out, tab on it, then back in
    tw = head_pt(d, (0, -0.8, -0.42))
    tongue = C.empty(tuple(tw), "tonguegrp")
    C.sphere(tuple(tw + Vector((0, -0.12, 0))), 0.16, (0.95, 1.6, 0.35), C.clay("tongue", (1.0, 0.42, 0.55), sss=0.3,
             bump=0), tongue, name="tongue")
    C.box(tuple(tw + Vector((0, -0.36, 0.05))), (0.2, 0.012, 0.2), tabm, None, 0.005, "tab2")
    tab2 = C.bpy.context.object
    C._parent_keep(tab2, tongue)
    C.keys(tab2, "scale", [(1, (0, 0, 0)), (f_ls + 3, (0, 0, 0)), (f_ls + 4, (1, 1, 1))])
    C._parent_keep(tongue, d.head)
    C.keys(tongue, "scale", [(1, (0, 0, 0)), (f_ls - 6, (0, 0, 0)), (f_ls - 2, (1, 1, 1)), (f_pa + 8, (1, 1, 1)),
                             (f_pa + 11, (0, 0, 0))])
    mouth_open(d, [(1, (1, 1)), (f_ls - 6, (1, 1)), (f_ls - 2, (1.3, 1.6)), (f_pa + 8, (1.3, 1.6)),
                   (f_pa + 11, (1.0, 0.6)), (n - 8, (1.0, 0.6)), (n, (1.5, 0.9))])
    d.look([(1, (0, 0)), (f_ni, (-10, -20)), (f_ls - 2, (0, -10)), (f_pa + 10, (0, 0))])
    d.lids_to([(1, 0.25), (f_pa + 10, 0.25), (n - 10, 0.0)])
    d.lids = []
    d.pupil_size([(1, 1.0), (f_pa + 12, 1.0), (n - 6, 2.1)])
    hw = head_world(d)
    c, tgt = cam((0.0, -3.6, 1.9), (0.0, 1.2, 1.6), 30,
                 [(1, (0.0, -3.6, 1.9)), (f_ls - 4, (0.15, -2.6, 2.4)), (f_pa, (0.25, -2.2, 2.45)), (n, (0.25, -2.0, 2.45))])
    tgt_moves([(1, (-0.15, 1.2, 1.4)), (f_ls - 4, (hw.x, hw.y, hw.z - 0.35)), (f_pa, (hw.x, hw.y, hw.z - 0.4)),
               (n, (hw.x, hw.y, hw.z - 0.3))])
    C.keys(c.data, "lens", [(1, 30), (f_ls - 4, 34), (f_pa, 38)])


def f04_wal(n):
    """Aquarium: two goldfish – then a whale, squeezed into the tank. It spouts, the lid flies off."""
    h = E.waiting_room()
    AQ = Vector(h["aq"])
    d = du((0.3, 1.2, 0.1), seated=True)
    lsd_eyes(d)
    C.key_idx(d.head, "rotation_euler", 2, [(1, R(38))])
    f_wa = word_f("narrator", 8.234)
    f_aq = word_f("narrator", 6.932)
    fishes = [E.fish(tuple(AQ + Vector((-0.4, 0.0, 0.1))), (1.0, 0.5, 0.1), 1.3, name="fish1"),
              E.fish(tuple(AQ + Vector((0.3, -0.05, -0.15))), (1.0, 0.85, 0.2), 1.1, name="fish2")]
    for i, fs in enumerate(fishes):
        p = fs.location.copy()
        C.keys(fs, "location", [(1, p), (f_wa - 2, p + Vector((0.35 if i else -0.3, 0, 0.05)))])
        C.keys(fs, "scale", [(1, (1, 1, 1)), (f_wa - 2, (1, 1, 1)), (f_wa, (0, 0, 0))])
    wg, sp, eyes = E.whale(tuple(AQ + Vector((-0.05, 0.0, -0.05))), 0.62)
    C.keys(wg, "scale", [(1, (0, 0, 0)), (f_wa - 1, (0, 0, 0)), (f_wa + 2, (1.25, 1.15, 1.2)), (f_wa + 5, (0.97, 1.0, 0.95)),
                         (f_wa + 8, (1.03, 1.0, 1.02)), (n, (1.0, 1.0, 1.0))])
    C.keys(wg, "rotation_euler", [(f_wa + 8, (0, 0, 0)), (f_wa + 20, (0, R(-6), 0)), (n, (0, R(4), 0))])
    t_sp = f_wa + 14
    C.keys(sp, "scale", [(1, (0, 0, 0)), (t_sp, (0, 0, 0)), (t_sp + 3, (1.2, 1.2, 2.2)), (n, (1, 1, 2.6))])
    lid = h["lid"]
    l0 = lid.location.copy()
    C.keys(lid, "location", [(1, l0), (t_sp, l0), (t_sp + 8, l0 + Vector((0.4, -0.3, 1.6))), (n, l0 + Vector((0.6, -0.5, 2.2)))])
    C.keys(lid, "rotation_euler", [(t_sp, (0, 0, 0)), (n, (R(70), R(40), R(20)))])
    mouth_open(d, [(1, (1.3, 0.8)), (f_wa, (1.3, 0.8)), (f_wa + 3, (1.5, 2.2))])
    d.look([(1, (-30, -5))])
    cam((1.2, -1.8, 1.75), (1.85, 1.6, 1.35), 36, [(1, (1.2, -1.9, 1.75)), (f_wa, (1.4, -1.3, 1.7)), (n, (1.45, -1.0, 1.75))])
    tgt_moves([(1, (1.6, 1.6, 1.4)), (f_aq + 4, (1.85, 1.6, 1.35)), (f_wa, (1.85, 1.6, 1.4)), (n, (1.85, 1.6, 1.6))])


def f05_naechste(n):
    """Dr. Bohr steps out of the treatment door: 'Der Nächste, bitte!' (still two arms)."""
    E.waiting_room()
    z = zahnarzt((-4.4, 1.5, 0.0), rot_z=R(15))
    walk(z, [(1, (-4.4, 1.5, 0)), (14, (-3.3, 1.2, 0))], bob=0.05, step=8)
    speak(z, "Z1", 1.1)
    z.arm(1, [(1, (R(-40), 0, 0)), (14, (R(-40), 0, 0)), (18, (R(-160), 0, R(-15))), (22, (R(-150), 0, R(-25))),
              (26, (R(-160), 0, R(-15))), (n, (R(-150), 0, R(-25)))])
    z.look([(1, (-15, 0))])
    for b in z.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.06)])
    hw = Vector((-3.3, 1.2, 2.2))
    cam((-2.3, -2.6, 2.3), tuple(hw - Vector((0, 0, 0.4))), 32, [(1, (-2.3, -2.6, 2.3)), (n, (-2.5, -2.2, 2.3))])


def f06_arme(n):
    """'Der Zahnarzt hat acht Arme.' – six more arms pop out, each with a tool, waving like a Hindu statue."""
    E.waiting_room()
    z = zahnarzt((-3.3, 1.2, 0.0), arms8=True, rot_z=R(15))
    f_ac = word_f("narrator", 9.698)
    for i, piv in enumerate(z.arms[2:]):
        st = f_ac - 6 + (i // 2) * 2
        C.keys(piv, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 3, (1.2, 1.2, 1.2)), (st + 5, (1, 1, 1))])
    z.arm(0, [(1, (R(-40), 0, 0))])
    z.arm(1, [(1, (R(-40), 0, 0))])
    wave_arms(z, f_ac - 2, n + 10, period=10, amp=14)
    for i in range(2):
        base = fan_pose(i)
        z.arm(i, [(f_ac - 6, (R(-40), 0, 0)), (f_ac - 2, base)])
    z.lids_to([(1, 0.1)])
    z.lids = []
    mouth_open(z, [(1, (1.4, 0.6))])
    z.look([(1, (0, -5))])
    hw = Vector((-3.3, 1.2, 2.2))
    c, tgt = cam((-2.9, -2.8, 1.8), tuple(hw - Vector((0, 0, 0.45))), 30,
                 [(1, (-2.9, -2.6, 1.8)), (n, (-2.9, -3.1, 1.75))])


def f07_auf(n):
    """POV from the chair: Dr. Bohr leans in under the lamp, all arms with tools closing in.
    'Einmal ganz weit aufmachen!'"""
    h = E.treatment_room()
    for ch in h["dpiv"].children_recursive:
        ch.hide_render = True
    z = zahnarzt((0.0, -1.3, 0.0), arms8=True, rot_z=R(180))
    C.keys(z.body, "rotation_euler", [(1, (R(10), 0, 0)), (n, (R(16), 0, 0))])
    speak(z, "Z2", 1.1)
    wave_arms(z, 1, n + 10, period=12, amp=10, spread=0.8)
    z.lids_to([(1, 0.0)])
    z.lids = []
    z.pupil_size([(1, 1.2)])
    for b in z.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.08)])
    hw = head_world(z)
    c, tgt = cam((0.05, 1.5, 1.35), (0.0, -0.8, 2.5), 20, [(1, (0.05, 1.5, 1.35)), (n, (0.05, 1.2, 1.4))])
    tgt_moves([(1, (0.0, -0.7, 2.6)), (n, (0.0, -0.6, 2.5))])


def f08_regenbogen(n):
    """du (reclined) opens his mouth wide – a rainbow arcs out of it. Dr. Bohr leans back."""
    h = E.treatment_room()
    d = reclined_du()
    lsd_eyes(d)
    z = zahnarzt((1.15, -0.25, 0.0), arms8=True, rot_z=R(-90))
    wave_arms(z, 1, n + 10, period=14, amp=8, spread=0.7)
    f_mu = word_f("narrator", 11.097)
    f_au = word_f("narrator", 11.299)
    f_re = word_f("narrator", 11.939)
    f_ra = word_f("narrator", 12.722)
    mouth_open(d, [(1, (1.3, 0.8)), (f_mu - 2, (1.3, 0.8)), (f_au + 2, (1.7, 2.8))])
    C.keys(z.body, "rotation_euler", [(1, (R(10), 0, 0)), (f_re, (R(10), 0, 0)), (f_re + 6, (R(-14), 0, 0))])
    for b in z.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_re + 4, b.location[2] + 0.1)])
    mouth_open(z, [(1, (1, 1)), (f_re + 2, (1.1, 2.2))])
    z.lids_to([(1, 0.15), (f_re + 3, 0.0)])
    z.lids = []
    # rainbow: six emissive half rings in the y-z plane, growing out of the mouth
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


def f09_bohrer(n):
    """The drill gets a face and sings; notes fly. du sings along (mouth wide/shut in rhythm)."""
    E.treatment_room()
    d = reclined_du()
    lsd_eyes(d)
    z = zahnarzt((1.15, -0.25, 0.0), arms8=True, rot_z=R(-90), tools=False)
    wave_arms(z, 1, n + 10, period=14, amp=8, spread=0.7)
    z.arm(0, [(1, (R(-80), 0, R(20)))])
    f_bo = word_f("narrator", 13.445)
    f_si = word_f("narrator", 13.801)
    f_mi = word_f("narrator", 14.558)
    mp = head_pt(d, (0, -0.66, -0.3), 1)
    org = mp + Vector((1.0, -0.7, 0.55))
    dr = E.drill((0, 0, 0), 2.3)
    point_at(dr, tuple(org), tuple(mp + Vector((0, -0.1, 0.1))), 1)
    for f in range(2, n + 1, 2):   # buzz
        dr.location = org + Vector((random.Random(f).uniform(-0.012, 0.012), 0, random.Random(f + 9).uniform(-0.012, 0.012)))
        dr.keyframe_insert("location", frame=f)
    # drill face: eyes + singing mouth on the handpiece
    C.bpy.context.view_layer.update()
    M = dr.matrix_world
    face = C.empty(tuple(M @ Vector((0.25, 0, 0))), "drillface")
    for sy in (-1, 1):
        C.sphere(tuple(M @ Vector((0.2, sy * 0.04, 0.05))), 0.03, (1, 1, 1), C.clay("eyewhite", (0.97, 0.97, 0.96)), face)
        C.sphere(tuple(M @ Vector((0.2, sy * 0.04 - 0.01, 0.075))), 0.016, (1, 1, 1), C.clay("dark", (0.03, 0.025, 0.025)), face)
    dm = C.sphere(tuple(M @ Vector((0.3, -0.045, 0.03))), 0.035, (1.3, 0.5, 1), C.clay("mouthin", (0.18, 0.02, 0.03)), face,
                  name="drillmouth")
    C._parent_keep(face, dr)
    C.keys(face, "scale", [(1, (0, 0, 0)), (f_bo, (0, 0, 0)), (f_bo + 3, (1.2, 1.2, 1.2)), (f_bo + 5, (1, 1, 1))])
    for i, f in enumerate(range(f_si, n + 1, 4)):
        C.keys(dm, "scale", [(f, (1.3, 0.5, 1.6 if i % 2 else 0.5))])
    notes_from(org + Vector((0.1, -0.1, 0.15)), f_si, n, every=5, dirv=(0.3, -0.6, 1.0), seed=2, s=0.8)
    # du sings along
    pairs = [(1, (1.3, 0.8)), (f_mi - 2, (1.3, 0.8))]
    for i, f in enumerate(range(f_mi, n + 1, 5)):
        pairs.append((f, (1.6, 2.6) if i % 2 == 0 else (1.2, 0.9)))
    mouth_open(d, pairs)
    notes_from(mp + Vector((0, -0.25, 0.2)), f_mi + 2, n, every=6, dirv=(-0.5, -0.6, 1.0), seed=5, s=0.8)
    C.key_idx(d.head, "rotation_euler", 1, [(f_mi, 0), (f_mi + 6, R(10)), (f_mi + 12, R(-10)), (f_mi + 18, R(10)),
                                            (f_mi + 24, R(-6))])
    cam((-1.6, -2.6, 3.0), tuple(mp + Vector((0.2, -0.3, 0.1))), 30,
        [(1, (-1.4, -2.4, 3.0)), (f_mi, (-1.6, -2.6, 3.0)), (n, (-1.8, -2.9, 3.1))])
    tgt_moves([(1, tuple(org + Vector((-0.1, 0, 0)))), (f_mi - 4, tuple(org + Vector((-0.3, 0, 0)))),
               (n, tuple(mp + Vector((0.2, -0.3, 0.2))))])


def f10_bitte(n):
    """Dr. Bohr, deadpan, half lids, one eyebrow: 'Bitte nicht mitsingen.' – arms crossed in pairs."""
    E.treatment_room()
    z = zahnarzt((1.15, -0.25, 0.0), arms8=True, rot_z=R(-90))
    speak(z, "Z3")
    wave_arms(z, 1, n + 10, period=20, amp=4, spread=0.6)
    z.lids_to([(1, 0.5)])
    z.lids = []
    z.look([(1, (0, -10))])
    for i, b in enumerate(z.brows):
        C.key_idx(b, "location", 2, [(1, b.location[2] + (0.12 if i else -0.03))])
    hw = head_world(z)
    cam((hw.x - 2.6, hw.y - 0.9, hw.z + 0.05), (hw.x, hw.y, hw.z - 0.3), 34,
        [(1, (hw.x - 2.6, hw.y - 0.9, hw.z + 0.05)), (n, (hw.x - 2.2, hw.y - 0.8, hw.z + 0.05))])


def f11_opa(n):
    """Opa barges in with his rollator, holds his dentures up (glint, chatter). Room frozen."""
    E.treatment_room()
    d = reclined_du()
    lsd_eyes(d)
    z = zahnarzt((1.15, -0.25, 0.0), arms8=True, rot_z=R(-90))
    wave_arms(z, 1, n + 10, period=14, amp=8, spread=0.7)
    o = opa((-4.0, -1.3, 0.0), rot_z=R(90))
    toothless(o)
    f_op = word_f("narrator", 15.822)
    f_ge = word_f("narrator", 16.974)
    walk(o, [(1, (-4.0, -1.3, 0)), (f_op + 4, (-1.9, -1.4, 0)), (n, (-1.8, -1.4, 0))], bob=0.04, step=10)
    C.keys(o.root, "rotation_euler", [(1, (0, 0, R(90))), (f_op + 4, (0, 0, R(90))), (f_ge, (0, 0, R(40)))])
    o.arm(0, [(1, (R(-50), 0, 0)), (f_ge - 6, (R(-50), 0, 0)), (f_ge, (R(-170), 0, R(10)))])
    hp = hand_world(o, 0, f_ge)
    g, jaw = E.dentures(tuple(hp + Vector((0.0, -0.05, 0.25))), 1.4)
    attach(g, o.arms[0], f_ge)
    C.keys(g, "scale", [(1, (0, 0, 0)), (f_ge - 3, (0, 0, 0)), (f_ge, (1, 1, 1))])
    E.chatter(jaw, f_ge, n, period=4)
    glint(hp + Vector((0.2, -0.3, 0.55)), f_ge + 2, o.arms[0])
    o.look([(1, (0, 0))])
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.04)])
    d.look([(1, (-30, 0))])
    z.look([(1, (0, 0)), (f_op, (30, 0))])
    mouth_open(z, [(1, (1, 1)), (f_op + 2, (1.1, 1.8))])
    cam((0.0, -6.8, 2.7), (-0.4, -0.4, 1.7), 26, [(1, (0.0, -6.8, 2.7)), (n, (-0.2, -6.0, 2.6))])
    tgt_moves([(1, (-0.9, -1.2, 1.7)), (f_op + 4, (-0.5, -0.8, 1.8)), (n, (-0.6, -0.8, 2.0))])


def f12_bohrmal(n):
    """'Hier.' – Opa slaps the dentures on the tool tray. 'Bohr mal bei mir.' – points at them."""
    h = E.treatment_room()
    o = opa((0.45, -1.75, 0.0), rot_z=R(40), rollator=False)
    toothless(o)
    speak(o, "O2", 1.1)
    f_hi = word_f("opa", 3.263)
    f_bo = word_f("opa", 3.939)
    tray = Vector(h["tray"])
    o.arm(0, [(1, (R(-110), 0, R(15))), (f_hi - 4, (R(-130), 0, R(15))), (f_hi + 1, (R(-80), 0, R(5))),
              (f_hi + 8, (R(-50), 0, 0))])
    hp = hand_world(o, 0, 1)
    g1, j1 = E.dentures(tuple(hp + Vector((0.05, -0.05, 0.2))), 1.2)
    attach(g1, o.arms[0], 1)
    C.keys(g1, "scale", [(1, (1, 1, 1)), (f_hi + 1, (1, 1, 1)), (f_hi + 2, (0, 0, 0))])
    E.chatter(j1, 1, f_hi, period=4)
    g2, j2 = E.dentures(tuple(tray + Vector((0.0, 0.05, 0.06))), 1.2)
    g2.rotation_euler[2] = R(-150)
    C.keys(g2, "scale", [(1, (0, 0, 0)), (f_hi + 1, (0, 0, 0)), (f_hi + 2, (1.25, 1.25, 0.8)), (f_hi + 5, (1, 1, 1))])
    E.chatter(j2, f_hi + 6, n, period=4)
    p0 = g2.location.copy()
    C.keys(g2, "location", [(f_hi + 6, p0)] + [(f_hi + 6 + 4 * k, p0 + Vector((0, 0, 0.12 if k % 2 else 0))) for k in range(1, 10)])
    o.arm(1, [(1, (R(-50), 0, 0)), (f_bo - 3, (R(-50), 0, 0)), (f_bo + 2, (R(-95), 0, R(-20)))])
    o.lids_to([(1, 0.3)])
    o.lids = []
    o.look([(1, (-20, -20)), (f_bo, (0, 0))])
    mouth_open(o, [(1, (1, 1))])
    hw = head_world(o)
    cam((2.4, -4.0, 2.3), (0.9, -1.3, 1.8), 30, [(1, (2.5, -4.1, 2.3)), (n, (2.3, -3.7, 2.25))])
    tgt_moves([(1, (0.8, -1.5, 2.0)), (f_hi, (0.95, -1.2, 1.8)), (n, (0.8, -1.4, 1.95))])


def f13_biss(n):
    """The dentures hop from hand to hand and bite all eight. Dr. Bohr jumps and screams. Opa watches, smug."""
    E.treatment_room()
    d = reclined_du()
    lsd_eyes(d)
    z = zahnarzt((0.9, -0.9, 0.0), arms8=True, rot_z=R(-10), tools=False)
    wave_arms(z, 1, n + 10, period=6, amp=22, spread=0.9)
    o = opa((-1.7, -1.5, 0.0), rot_z=R(25), rollator=False)
    toothless(o)
    o.arm(0, [(1, (R(-70), 0, R(40)))])
    o.arm(1, [(1, (R(-70), 0, R(-40)))])
    o.lids_to([(1, 0.45)])
    o.lids = []
    mouth_open(o, [(1, (1.3, 0.5))])
    f_be = word_f("narrator", 18.093)
    f_ac = word_f("narrator", 19.318)
    bites = [int(f_be - 4 + k * (n - 6 - f_be + 4) / 7) for k in range(8)]
    order = [1, 0, 3, 2, 5, 4, 7, 6]
    g, jaw = E.dentures((0, 0, 0), 1.9)
    pts = []
    for k, (fb, ai) in enumerate(zip(bites, order)):
        hp = hand_world(z, ai, fb)
        pts.append((fb, hp + Vector((0, -0.18, 0.05))))
    start = pts[0][1] + Vector((-1.2, -0.8, -1.0))
    C.keys(g, "location", [(1, start), (bites[0] - 6, start)] + [(fb, p) for fb, p in pts])
    for (fa, pa), (fb2, pb) in zip(pts, pts[1:]):   # hop arcs between the hands
        mid = (pa + pb) / 2 + Vector((0, -0.2, 0.45))
        C.keys(g, "location", [((fa + fb2) // 2, mid)])
    C.keys(g, "rotation_euler", [(1, (0, 0, 0))] + [(fb, (0, 0, R(30 * (1 if k % 2 else -1)))) for k, (fb, _) in enumerate(pts)])
    for fb, ai in zip(bites, order):   # clamp + the bitten arm jerks up
        C.keys(jaw, "rotation_euler", [(fb - 3, (R(-35), 0, 0)), (fb, (0, 0, 0)), (fb + 2, (R(-10), 0, 0))])
        base = fan_pose(ai, 0.9)
        z.arm(ai, [(fb, base), (fb + 2, (base[0] + R(-35), base[1], base[2])), (fb + 5, base)])
    # Dr. Bohr hops, screams
    C.key_idx(z.root, "location", 2, [(f, 0.25 if i % 2 else 0.0) for i, f in enumerate(range(bites[0], n + 4, 4))])
    mouth_open(z, [(1, (1, 1)), (bites[0], (1.4, 2.6))])
    z.lids_to([(1, 0.0)])
    z.lids = []
    z.pupil_size([(1, 0.6)])
    for b in z.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.1)])
    shake_body(z, bites[0], n, amp=4, period=4)
    c, tgt = cam((0.0, -5.2, 2.4), (0.4, -0.9, 2.1), 26, [(1, (0.0, -5.2, 2.4)), (n, (0.1, -4.7, 2.4))])
    C.shake(c, bites[0], n, amp=0.03, seed=7)


def f14_kuendigt(n):
    """'Der Zahnarzt kündigt.' – Dr. Bohr throws all eight tools in the air and storms out.
    'Du kriegst ein Bonbon.' – Opa hands du a sweet; du sits up in the chair, beaming."""
    h = E.treatment_room()
    d = reclined_du()
    lsd_eyes(d)
    z = zahnarzt((0.9, -0.9, 0.0), arms8=True, rot_z=R(-10))
    f_ku = word_f("narrator", 20.796)
    f_bo = word_f("narrator", 22.041)
    for i in range(8):
        base = fan_pose(i, 0.9)
        z.arm(i, [(1, base), (f_ku - 3, base), (f_ku + 1, (R(-160), R(10 * (1 if i % 2 else -1)), 0))])
    rnd = random.Random(3)
    for i, t in enumerate(z.tools):   # tools fly up and away
        hp = hand_world(z, i, f_ku + 1)
        C.keys(t, "scale", [(1, (1, 1, 1)), (f_ku + 1, (1, 1, 1)), (f_ku + 2, (0, 0, 0))])
        fl = E.TOOLS[i % 4](tuple(hp), 1.1)
        p1 = hp + Vector((rnd.uniform(-2.5, 2.5), rnd.uniform(-1, 1), rnd.uniform(2.5, 4)))
        C.keys(fl, "scale", [(1, (0, 0, 0)), (f_ku + 1, (0, 0, 0)), (f_ku + 2, (1, 1, 1))])
        C.keys(fl, "location", [(f_ku + 1, hp), (f_ku + 12, p1), (f_ku + 30, p1 + Vector((0, 0, -6)))])
        C.keys(fl, "rotation_euler", [(f_ku + 1, (0, 0, 0)), (f_ku + 30, (R(rnd.uniform(300, 700)), R(rnd.uniform(-200, 200)), 0))])
    # he storms off to the left (camera side)
    walk(z, [(1, (0.9, -0.9, 0)), (f_ku + 6, (0.9, -0.9, 0)), (f_ku + 24, (-3.5, -3.5, 0))], bob=0.07, step=6)
    C.keys(z.root, "rotation_euler", [(f_ku + 4, (0, 0, R(-10))), (f_ku + 8, (0, 0, R(55)))])
    mouth_open(z, [(1, (1.2, 1.6)), (f_ku, (1.6, 0.4))])
    for b in z.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    # Opa with a sweet for du; du sits up (chair pivot comes up)
    o = opa((-1.25, -1.25, 0.0), rot_z=R(70), rollator=False)
    toothless(o)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_bo - 8, (R(-50), 0, 0)), (f_bo - 2, (R(-100), 0, R(-25)))])
    hp = hand_world(o, 1, f_bo - 2)
    bb = E.bonbon(tuple(hp + Vector((0.05, -0.12, 0.08))), s=1.3)
    attach(bb, o.arms[1], f_bo - 2)
    C.keys(bb, "scale", [(1, (0, 0, 0)), (f_bo - 4, (0, 0, 0)), (f_bo - 1, (1.4, 1.4, 1.4)), (f_bo + 3, (1, 1, 1))])
    glint(hp + Vector((0.1, -0.25, 0.25)), f_bo, o.arms[1])
    piv = h["dpiv"]
    C.keys(piv, "rotation_euler", [(1, (R(-28), 0, 0)), (f_bo - 6, (R(-28), 0, 0)), (f_bo + 2, (R(-6), 0, 0))])
    mouth_open(d, [(1, (1.3, 0.8)), (f_bo, (1.3, 0.8)), (f_bo + 3, (2.0, 1.4))])
    d.look([(1, (0, 0)), (f_bo - 2, (30, -10))])
    cam((0.0, -6.4, 2.5), (-0.1, -0.6, 1.7), 27, [(1, (0.0, -6.4, 2.5)), (f_bo - 8, (-0.2, -5.6, 2.4)), (n, (-0.4, -4.6, 2.3))])
    tgt_moves([(1, (0.2, -0.7, 1.9)), (f_bo - 8, (-0.5, -0.6, 1.8)), (n, (-0.6, -0.5, 1.9))])


def f15_glas(n):
    """Outside: Opa rolls out with the whole bonbon jar in his rollator basket, dentures back in. du follows,
    cheek full. 'Heinz regelt.' – wink, thumbs up, honk."""
    tg = E.praxis_exterior()
    o = opa((0.0, 2.9, 0.0), rot_z=R(0))
    jar = E.bonbon_jar((0, 0, 0), 0.95)
    jar.parent = o.rol
    jar.location = (0, -0.12, 0.66)
    d = du((-1.1, 3.4, 0.0), rot_z=R(8))
    lsd_eyes(d, size=1.6)
    C.sphere(tuple(head_pt(d, (0.42, -0.45, -0.25))), 0.2, (0.8, 0.7, 0.8), C.clay("du_skin_cheek", (0.8, 0.5, 0.32)),
             d.head, name="cheekbulge")
    f_gl = word_f("narrator", 23.737)
    f_r = word_f("opa", 5.063)
    walk(o, [(1, (0.0, 2.9, 0)), (f_r - 6, (0.15, -1.5, 0))], bob=0.03, step=12)
    walk(d, [(1, (-1.1, 3.4, 0)), (f_r - 2, (-1.15, -0.6, 0))], bob=0.05, step=10)
    sc = C.bpy.context.scene
    sc.frame_set(f_gl)
    C.bpy.context.view_layer.update()
    jp = jar.matrix_world.translation.copy()
    sc.frame_set(1)
    glint(jp + Vector((0.2, -0.35, 0.75)), f_gl + 1, o.rol)
    C.keys(jar, "scale", [(1, (1, 1, 1)), (f_gl - 1, (1, 1, 1)), (f_gl + 2, (1.15, 1.15, 1.15)), (f_gl + 5, (1, 1, 1))])
    speak(o, "O3")
    wink(o, f_r + 2, hold=10)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_r - 4, (R(-50), 0, 0)), (f_r + 4, (R(-150), 0, R(30))), (n, (R(-150), 0, R(30)))])
    honk(o, f_r + 18, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_r + 14, (R(-50), 0, 0)), (f_r + 18, (R(-44), 0, R(4))), (f_r + 28, (R(-50), 0, 0))])
    C.key_idx(o.head, "rotation_euler", 1, [(1, 0), (f_r, 0), (f_r + 6, R(-8))])
    mouth_open(o, [(1, (1.5, 0.7)), (f_r - 2, (1.5, 0.7))])   # big grin, all teeth back in
    o.look([(1, (0, -5))])
    o.lids_to([(1, 0.3)])
    tooth_wiggle(tg, f_r + 4, 1.2)
    c, tgt = cam((0.3, -8.0, 2.6), (0.0, 2.5, 2.2), 30,
                 [(1, (0.3, -8.2, 2.6)), (f_gl, (0.3, -7.2, 2.5)), (f_r - 8, (0.1, -6.6, 2.5)), (n, (0.1, -6.2, 2.5))])
    hw_end = Vector((0.15, -1.5, 2.65))
    tgt_moves([(1, (0.0, 2.5, 2.0)), (f_gl, (0.0, 0.5, 1.8)), (f_r - 8, tuple(hw_end - Vector((0.25, 0, 0.4)))),
               (n, tuple(hw_end - Vector((0.25, 0, 0.4))))])
    C.keys(c.data, "lens", [(1, 30), (f_gl, 30), (f_r - 8, 40)])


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
