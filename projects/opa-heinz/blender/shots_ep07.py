"""EP07 'Wenn du auf MDMA bist und zur Steuerprüfung musst' – shot builder (Blender, clay look, 24 fps).

EP01 style. Usage: python shots_ep07.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du (on MDMA: huge pupils, frozen grin, grinding jaw, hearts),
Opa Heinz (rollator with bike horn; this episode: a far too long golden tie, an 'FINANZAMT' card, a giant stamp),
der Prüfer (grey suit, glasses, briefcase).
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
import sets_ep07 as E  # noqa: E402
import timeline_ep07 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, mouth_open, plain_lids, setup_render)
from shots_ep05 import head_pt, glint  # noqa: E402
from shots_ep06 import at_origin, rave_look, stick_in_hand, dance  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep07-steuer", "audio")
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
TABLE_DU = (-1.3, 0.2, 0.1)
TABLE_PR = (1.3, 0.2, 0.1)


def pruefer(loc=(0, 0, 0), sticker=False, **k):
    k.setdefault("lids", 0.3)
    p = Char("pruefer", loc, skin=(0.93, 0.76, 0.66), top=(0.5, 0.53, 0.6), pants=(0.38, 0.4, 0.45),
             shoes=(0.08, 0.08, 0.09), hair='neat', hair_col=(0.55, 0.55, 0.56), glasses=True, tie=True, pupils=0.09,
             iris=(0.35, 0.4, 0.5), seed=73, **k)
    for ob in p.body.children:
        if ob.name.startswith(("tie", "knot")):
            ob.data.materials[0] = C.clay("prtie", (0.55, 0.12, 0.25), bump=0)

    def build():
        C.box((0.3, -0.47, p.bz + 0.74), (0.34, 0.03, 0.13), C.clay("badge8", (0.97, 0.97, 0.97), bump=0), p.body, 0.02)
        S.sign_text("PRÜFER", (0.3, -0.49, p.bz + 0.72), 0.07, (0.15, 0.2, 0.5), parent=p.body)
        if sticker:
            E.heart((-0.28, -0.5, p.bz + 0.55), 0.6, parent=p.body, name="sticker", glow=0)
    at_origin(p, build)
    return p


def opa_tie(o):
    """Opa's far too long golden tie with pink dots, down to his knees."""
    def build():
        ty = -0.41 * 1.1
        gold = C.clay("opatie", (1.0, 0.75, 0.15), gloss=True)
        t = C.box((0, ty - 0.08, o.bz + 0.35), (0.22, 0.05, 1.05), gold, o.body, 0.04, "opatie")
        t.rotation_euler[0] = R(-6)
        C.sphere((0, ty - 0.1, o.bz + 0.92), 0.09, (1.3, 0.7, 1), gold, o.body, name="opaknot")
        for i, zz in enumerate((0.75, 0.5, 0.25, 0.0)):
            C.sphere(((-0.05 if i % 2 else 0.05), ty - 0.13 + zz * 0.1, o.bz + zz), 0.035, (1, 0.4, 1),
                     C.clay("tiedot", (1.0, 0.3, 0.6), bump=0), o.body, name="tiedot")
    at_origin(o, build)


def mdma_face(c, f0=1, pupils=2.0):
    """MDMA face: lids wide, huge pupils, frozen mega grin, brows up."""
    c.lids_to([(f0, 0.0)])
    c.lids = []
    c.pupil_size([(f0, pupils)])
    mouth_open(c, [(f0, (2.0, 0.5))])
    for b in c.brows:
        C.key_idx(b, "location", 2, [(f0, b.location[2] + 0.06)])


def grind(c, f0, f1, amp=0.03, period=3):
    """Grinding jaw: the grin shifts left/right."""
    x0 = c.mouth.location[0]
    for i, f in enumerate(range(f0, f1 + period, period)):
        C.key_idx(c.mouth, "location", 0, [(f, x0 + (amp if i % 2 else -amp))])


def hearts_ring(center, f0, f1, n=8, r=1.0, seed=3, s=0.45):
    """Hearts circling a point (the MDMA aura)."""
    rnd = random.Random(seed)
    cols = [(1.0, 0.3, 0.6), (1.0, 0.15, 0.35), (1.0, 0.55, 0.8)]
    for i in range(n):
        piv = C.empty(tuple(center), "heartpiv")
        a0 = i * 360 / n
        rr = r * rnd.uniform(0.85, 1.15)
        E.heart(tuple(Vector(center) + Vector((rr, 0, rnd.uniform(-0.3, 0.4)))), s * rnd.uniform(0.8, 1.2),
                cols[i % 3], piv)
        C.keys(piv, "rotation_euler", [(f0, (0, 0, R(a0))), (f1, (0, 0, R(a0 + 160)))])
        C.set_linear(piv)
        C.keys(piv, "scale", [(1, (0, 0, 0)), (f0, (0, 0, 0)), (f0 + 4, (1.15, 1.15, 1.15)), (f0 + 7, (1, 1, 1))])


def hearts_up(p, f0, f1, every=5, seed=1, s=0.5, spread=0.7):
    """Hearts popping up and floating away from point p."""
    rnd = random.Random(seed)
    cols = [(1.0, 0.3, 0.6), (1.0, 0.15, 0.35), (1.0, 0.55, 0.8)]
    for i, st in enumerate(range(f0, f1, every)):
        g = E.heart(tuple(p), s * rnd.uniform(0.7, 1.2), cols[i % 3])
        end = Vector(p) + Vector((rnd.uniform(-spread, spread), rnd.uniform(-0.3, 0.1), rnd.uniform(1.0, 1.6)))
        C.keys(g, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 3, (1.25, 1.25, 1.25)), (st + 6, (1, 1, 1)),
                            (st + 22, (1, 1, 1)), (st + 28, (0, 0, 0))])
        C.keys(g, "location", [(st, tuple(p)), (st + 28, tuple(end))])
        C.keys(g, "rotation_euler", [(st, (0, R(-15), 0)), (st + 14, (0, R(15), 0)), (st + 28, (0, R(-10), 0))])


def hug(c, f, tight=45):
    c.arm(0, [(f, (R(-85), 0, R(tight)))])
    c.arm(1, [(f, (R(-85), 0, R(-tight)))])


def in_hand(c, side, obj, f=1, off=(0, -0.05, -0.15)):
    hp = hand_world(c, side, f)
    obj.location = obj.location + (hp + Vector(off) - obj.location)
    attach(obj, c.arms[side], f)
    return obj


def zees_at(p, f0, f1, every=14):
    for i, st in enumerate(range(f0, f1, every)):
        z = S.sign_text("Z", tuple(p), 0.35 + 0.08 * (i % 3), (0.25, 0.35, 0.9), extrude=0.03)
        C.keys(z, "scale", [(1, (0, 0, 0)), (st, (0, 0, 0)), (st + 4, (1, 1, 1)), (st + 26, (1, 1, 1)),
                            (st + 30, (0, 0, 0))])
        C.keys(z, "location", [(st, tuple(p)), (st + 30, tuple(Vector(p) + Vector((0.5 + 0.2 * (i % 2), -0.2, 1.2))))])


def table_du(**k):
    d = du(TABLE_DU, seated=True, rot_z=R(70), **k)
    rave_look(d, 1)
    return d


def table_pr(**k):
    p = pruefer(TABLE_PR, seated=True, rot_z=R(-70), **k)
    E.paper_stack((0.75, 0.15, 0.99), 5)
    E.briefcase((0.9, 0.55, 1.2), 0.9)
    return p


def disco_opa(loc, rot=0.0):
    o = opa(loc, rot_z=rot)
    rave_look(o, 3, shades=True)
    opa_tie(o)
    stick_in_hand(o, 0, 0, 1)
    return o


def bounce(c, f0, f1, every=5, h=0.1):
    for i, f in enumerate(range(f0, f1 + every, every)):
        C.key_idx(c.body, "location", 2, [(f, h if i % 2 else 0.0)])


# ------------------------------------------------------------ shots ---
def s01_disco(n):
    """Seniorendisco: du (MDMA grin) and Opa (shades, tie, rollator) dance under the disco ball."""
    h = E.disco()
    d = du((-0.85, 0.2, 0.0), rot_z=R(10))
    rave_look(d, 1)
    mdma_face(d, pupils=1.6)
    mouth_open(d, [(1, (1.7, 1.3))])
    stick_in_hand(d, 1, 2, 1)
    dance(d, 1, n, period=10, arms=(0, 1))
    hearts_up(head_world(d) + Vector((0, -0.3, 0.5)), 10, n, every=9, s=0.4)
    o = disco_opa((0.85, 0.0, 0.0), R(-10))
    f_op = word_f("narrator", 1.405)
    for f in range(1, n + 10, 5):
        o.arm(0, [(f, (R(-170 + (20 if (f // 5) % 2 else 0)), 0, R(12)))])
    honk(o, f_op, 3)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op, (R(-44), 0, R(4))), (f_op + 14, (R(-50), 0, 0))])
    bounce(o, 1, n, 5, 0.08)
    mouth_open(o, [(1, (1.5, 0.7))])
    for i, g in enumerate(h["lasers"]):
        C.keys(g, "rotation_euler", [(1, (0, 0, R(-40 + i * 16))), (n, (0, 0, R(-40 + i * 16 + (35 if i % 2 else -35))))])
    C.keys(h["ball"], "rotation_euler", [(1, (0, 0, 0)), (n, (0, 0, R(120)))])
    cam((0.0, -5.6, 2.0), (0.0, 0.4, 1.8), 30, [(1, (0.0, -6.2, 1.9)), (n, (0.0, -5.2, 2.0))])


def _hallway():
    C.box((2.6, 4.2, 3.0), (4, 0.2, 6), C.clay("hallwall", (0.55, 0.8, 0.6), bump=0.03), bevel=0)
    S.point_light((2.6, 3.4, 3.5), 120, (1.0, 0.95, 0.85), 0.4)


def s02_klingel(n):
    """The front door opens: the Prüfer stands there, briefcase in hand. du (glow necklace still on) turns to him.
    In the background Opa's rollator is parked at the wardrobe – Z's come out of it."""
    h = E.wohnung()
    f_st = word_f("narrator", 4.023)
    C.keys(h["fdoor"], "rotation_euler", [(1, (0, 0, 0)), (3, (0, 0, 0)), (8, (0, 0, R(-100))), (11, (0, 0, R(-92)))])
    p = pruefer((2.6, 1.7, 0.0))
    bc = in_hand(p, 0, E.briefcase((0, 0, 0), 1.0), 1, off=(0, -0.05, -0.3))
    C.keys(p.root, "scale", [(1, (0, 0, 0)), (5, (0, 0, 0)), (6, (1, 1, 1))])
    walk(p, [(1, (2.6, 2.3, 0)), (6, (2.6, 2.3, 0)), (20, (2.6, 1.4, 0))], bob=0.05, step=8)
    p.arm(1, [(1, (R(-10), 0, 0))])
    p.lids_to([(1, 0.35)])
    p.lids = []
    mouth_open(p, [(1, (0.8, 0.4))])
    d = du((-1.6, -0.6, 0.0), rot_z=R(130))
    rave_look(d, 1)
    mdma_face(d, pupils=1.6)
    rol = C.rollator((-1.2, 0.9, 0.0))
    rol.rotation_euler[2] = R(20)
    zees_at((-2.2, 1.0, 3.0), 1, n, every=12)
    cam((1.3, -3.6, 2.1), (2.5, 2.6, 1.8), 28, [(1, (1.3, -3.9, 2.1)), (n, (1.5, -3.1, 2.05))])


def s03_mdma(n):
    """Close-up of du at the table: pupils go huge, mega grin, hearts start circling his head."""
    E.wohnung()
    d = table_du()
    f_md = word_f("narrator", 6.077)
    d.lids_to([(1, 0.25), (f_md - 3, 0.25), (f_md, 0.0)])
    d.lids = []
    d.pupil_size([(1, 1.0), (f_md - 3, 1.0), (f_md + 2, 2.1)])
    mouth_open(d, [(1, (1, 1)), (f_md, (1, 1)), (f_md + 3, (2.1, 0.5))])
    grind(d, f_md + 3, n + 4)
    hw = head_world(d)
    hearts_ring(hw, f_md, n + 30, n=8, r=1.0, s=0.35)
    cam((hw.x + 1.9, hw.y - 3.4, hw.z + 0.2), (hw.x, hw.y, hw.z - 0.45), 34,
        [(1, (hw.x + 2.0, hw.y - 3.6, hw.z + 0.2)), (n, (hw.x + 1.8, hw.y - 3.1, hw.z + 0.2))])


def s04_normal(n):
    """'Du musst normal wirken. Easy.' – du sits bolt upright with the frozen grin, jaw grinding.
    The Prüfer stares. Thumbs up on 'Easy'."""
    E.wohnung()
    d = table_du()
    mdma_face(d)
    grind(d, 1, n + 4)
    p = table_pr()
    p.lids_to([(1, 0.45)])
    p.lids = []
    p.look([(1, (-20, 0))])
    f_no = word_f("narrator", 7.104)
    f_ea = word_f("narrator", 8.166)
    C.keys(d.body, "rotation_euler", [(1, (0, 0, 0)), (f_no - 2, (0, 0, 0)), (f_no + 2, (R(-7), 0, 0))])
    d.arm(0, [(1, (R(-40), 0, R(10))), (f_no - 2, (R(-40), 0, R(10))), (f_no + 2, (R(-70), 0, R(15)))])
    d.arm(1, [(1, (R(-40), 0, R(-10))), (f_no + 2, (R(-70), 0, R(-15))), (f_ea - 3, (R(-70), 0, R(-15))),
              (f_ea + 2, (R(-150), 0, R(-30)))])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_ea + 2, b.location[2] + 0.08)])
    cam((0.0, -6.0, 2.4), (0.0, 0.3, 1.6), 30, [(1, (0.0, -6.2, 2.4)), (n, (0.0, -5.6, 2.35))])


def s05_umarmen(n):
    """du jumps up and hugs the Prüfer. Hearts burst."""
    E.wohnung()
    E.paper_stack((0.75, 0.15, 0.99), 5)
    p = pruefer((0.6, -0.9, 0.0), rot_z=R(-55))
    p.lids_to([(1, 0.0)])
    p.lids = []
    p.pupil_size([(1, 0.6)])
    mouth_open(p, [(1, (0.7, 0.5))])
    d = du((-1.6, -0.9, 0.0), rot_z=R(55))
    rave_look(d, 1)
    mdma_face(d)
    f_um = word_f("narrator", 9.126)
    walk(d, [(1, (-1.6, -0.9, 0)), (f_um + 6, (-0.2, -0.95, 0))], bob=0.08, step=6)
    d.arm(0, [(1, (R(-120), 0, R(20)))])
    d.arm(1, [(1, (R(-120), 0, R(-20)))])
    hug(d, f_um + 7)
    p.arm(0, [(1, (R(-5), 0, 0))])
    p.arm(1, [(1, (R(-5), 0, 0))])
    hearts_up(Vector((0.15, -1.0, 2.6)), f_um + 7, n + 10, every=3, s=0.5, spread=0.9)
    cam((0.0, -6.0, 2.3), (-0.2, -0.8, 1.7), 28, [(1, (-0.3, -6.2, 2.3)), (n, (0.0, -5.4, 2.3))])


def s06_zwoelf(n):
    """'Zwölf Minuten lang.' – still hugging, rocking. Prüfer resigned. A clock hand races behind them."""
    E.wohnung()
    p = pruefer((0.6, -0.9, 0.0), rot_z=R(-55))
    p.lids_to([(1, 0.55)])
    p.lids = []
    mouth_open(p, [(1, (0.7, 0.4))])
    d = du((-0.2, -0.95, 0.0), rot_z=R(55))
    rave_look(d, 1)
    mdma_face(d)
    mouth_open(d, [(1, (2.0, 0.4))])
    hug(d, 1)
    for i, f in enumerate(range(1, n + 8, 8)):
        C.key_idx(d.body, "rotation_euler", 1, [(f, R(7) if i % 2 else R(-7))])
        C.key_idx(p.body, "rotation_euler", 1, [(f, R(5) if i % 2 else R(-5))])
    # big clock behind them with a racing hand
    cc = (1.5, 2.3, 3.7)
    C.cyl(cc, 0.7, 0.08, C.clay("bigclockrim", (0.95, 0.3, 0.4), gloss=True), rot=(R(90), 0, 0), bevel=0.03)
    C.cyl((cc[0], cc[1] - 0.05, cc[2]), 0.6, 0.02, C.clay("clockface", (0.97, 0.97, 0.95), bump=0), rot=(R(90), 0, 0))
    hp = C.empty((cc[0], cc[1] - 0.08, cc[2]), "hand")
    C.box((cc[0], cc[1] - 0.08, cc[2] + 0.25), (0.05, 0.02, 0.5), C.clay("dark", (0.03, 0.025, 0.025)), hp, 0)
    C.keys(hp, "rotation_euler", [(1, (0, 0, 0)), (n, (0, R(360 * 3), 0))])
    C.set_linear(hp)
    hearts_up(Vector((0.15, -1.0, 2.6)), 1, n + 10, every=4, s=0.45, spread=0.9, seed=4)
    c, tgt = cam((0.1, -5.4, 2.3), (0.4, -0.4, 2.5), 26, [(1, (0.1, -5.4, 2.3)), (n, (0.15, -5.0, 2.3))])


def s07_belege(n):
    """Prüfer at the table (heart sticker on his jacket), pushes his glasses up: 'Ich bräuchte dann Ihre Belege.'"""
    E.wohnung()
    p = table_pr(sticker=True)
    speak(p, "P1")
    f_be = word_f("pruefer", 1.427)
    p.arm(0, [(1, (R(-150), 0, R(35))), (8, (R(-150), 0, R(35))), (14, (R(-40), 0, R(10)))])
    if p.glasses:
        g0 = p.glasses.location.copy()
        C.keys(p.glasses, "location", [(1, g0 + Vector((0, 0, -0.06))), (6, g0 + Vector((0, 0, -0.06))), (9, g0)])
    p.arm(1, [(1, (R(-30), 0, 0)), (f_be - 4, (R(-30), 0, 0)), (f_be + 2, (R(-80), 0, R(-25)))])
    p.lids_to([(1, 0.4)])
    p.lids = []
    hw = head_world(p)
    cam((hw.x - 1.8, hw.y - 2.8, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.4), 34,
        [(1, (hw.x - 1.9, hw.y - 3.0, hw.z + 0.1)), (n, (hw.x - 1.6, hw.y - 2.6, hw.z + 0.1))])


def s08_karton(n):
    """du slides a shoebox across the table – the lid pops, receipts explode. 'Und sagst, dass du ihn lieb hast' –
    du leans in, hands under chin, a big heart. The Prüfer leans back."""
    E.wohnung()
    d = table_du()
    mdma_face(d)
    grind(d, 1, n + 4)
    p = table_pr(sticker=True)
    p.look([(1, (-20, 0))])
    f_sk = word_f("narrator", 12.292)
    f_li = word_f("narrator", 13.827)
    g, lid = E.shoebox((-0.55, 0.0, 0.99), 1.0)
    C.keys(g, "location", [(1, g.location.copy()), (f_sk - 6, g.location.copy()),
                           (f_sk + 2, g.location + Vector((0.95, 0.05, 0)))])
    C.keys(lid, "rotation_euler", [(1, (0, 0, 0)), (f_sk + 3, (0, 0, 0)), (f_sk + 7, (R(-100), 0, R(20)))])
    E.receipts_burst((0.4, 0.05, 1.3), f_sk + 4, n=24)
    d.arm(1, [(1, (R(-40), 0, 0)), (f_sk - 6, (R(-75), 0, R(-10))), (f_sk + 2, (R(-95), 0, R(-15))),
              (f_sk + 8, (R(-50), 0, 0)), (f_li - 4, (R(-50), 0, 0)), (f_li, (R(-130), 0, R(-55)))])
    d.arm(0, [(1, (R(-40), 0, 0)), (f_li - 4, (R(-40), 0, 0)), (f_li, (R(-130), 0, R(55)))])
    C.keys(d.body, "rotation_euler", [(1, (0, 0, 0)), (f_li - 3, (0, 0, 0)), (f_li + 3, (R(12), 0, 0))])
    E.heart(tuple(head_world(d, f=f_li) + Vector((0.9, -0.2, 0.8))), 1.6, name="bigheart")
    bh = C.bpy.data.objects["bigheart"]
    C.keys(bh, "scale", [(1, (0, 0, 0)), (f_li, (0, 0, 0)), (f_li + 4, (1.3, 1.3, 1.3)), (f_li + 7, (1, 1, 1)),
                         (f_li + 12, (1.1, 1.1, 1.1)), (f_li + 17, (1, 1, 1)), (f_li + 22, (1.1, 1.1, 1.1))])
    C.keys(p.body, "rotation_euler", [(1, (0, 0, 0)), (f_li, (0, 0, 0)), (f_li + 5, (R(-14), 0, 0))])
    p.lids_to([(1, 0.4), (f_sk + 4, 0.0)])
    p.lids = []
    mouth_open(p, [(1, (0.8, 0.4)), (f_sk + 4, (0.9, 1.3)), (f_li + 4, (0.6, 0.5))])
    cam((0.0, -6.2, 2.5), (0.0, 0.3, 1.6), 30, [(1, (0.0, -6.4, 2.5)), (n, (0.0, -5.6, 2.45))])


def s09_fehlen(n):
    """Prüfer with a long receipt strip, glasses sliding down: 'Hier fehlen achtzigtausend Euro.'"""
    E.wohnung()
    p = table_pr(sticker=True)
    speak(p, "P2")
    f_ac = word_f("pruefer", 3.538)
    p.arm(0, [(1, (R(-100), 0, R(20)))])
    p.arm(1, [(1, (R(-100), 0, R(-20)))])
    hp0, hp1 = hand_world(p, 0, 1), hand_world(p, 1, 1)
    strip = C.box(tuple((hp0 + hp1) / 2 + Vector((0, -0.1, -0.5))), (0.2, 0.01, 1.1),
                  C.clay("receipt", (0.98, 0.98, 0.95), bump=0), None, 0.0, "strip")
    for i in range(9):
        C.box(tuple((hp0 + hp1) / 2 + Vector((0, -0.11, -0.1 - i * 0.1))), (0.14, 0.005, 0.02),
              C.clay("ink", (0.25, 0.25, 0.3), bump=0), strip, 0.0, "ink")
    attach(strip, p.arms[0], 1)
    p.lids_to([(1, 0.35), (f_ac, 0.0)])
    p.lids = []
    p.pupil_size([(1, 1.0), (f_ac, 0.55)])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (f_ac, b.location[2] + 0.12)])
    if p.glasses:
        g0 = p.glasses.location.copy()
        C.keys(p.glasses, "location", [(1, g0), (f_ac, g0), (f_ac + 6, g0 + Vector((0, 0, -0.13)))])
    p.sweat(2)
    hw = head_world(p)
    cam((hw.x - 1.9, hw.y - 3.6, hw.z - 0.1), (hw.x - 0.3, hw.y, hw.z - 0.6), 28,
        [(1, (hw.x - 2.0, hw.y - 3.8, hw.z - 0.1)), (f_ac, (hw.x - 1.9, hw.y - 3.5, hw.z - 0.1)),
         (f_ac + 4, (hw.x - 1.7, hw.y - 3.0, hw.z - 0.05)), (n, (hw.x - 1.6, hw.y - 2.8, hw.z - 0.05))])


def s10_chat(n):
    """du types on the phone under the table edge (chat comes in post), grinning, hearts."""
    E.wohnung()
    d = table_du()
    mdma_face(d)
    grind(d, 1, n + 4)
    d.arm(0, [(1, (R(-110), 0, R(25)))])
    d.arm(1, [(1, (R(-105), 0, R(-25)))])
    hp = hand_world(d, 0, 1)
    ph = C.phone(tuple(hp + Vector((0.15, -0.15, 0.1))))
    attach(ph, d.arms[0], 1)
    for f in range(1, n + 4, 2):
        d.arm(1, [(f, (R(-105 + (6 if (f // 2) % 2 else 0)), 0, R(-25)))])
    hw = head_world(d)
    hearts_ring(hw, 1, n + 30, n=7, r=1.0, s=0.3, seed=6)
    cam((hw.x + 1.4, hw.y - 2.6, hw.z + 0.5), (hw.x + 0.1, hw.y, hw.z - 0.5), 32,
        [(1, (hw.x + 1.5, hw.y - 2.8, hw.z + 0.5)), (n, (hw.x + 1.3, hw.y - 2.4, hw.z + 0.45))])


def s11_regelt(n):
    """Inside the dark wardrobe: Opa (tie, shades) reads the chat by phone light, lowers his shades. On it."""
    h = E.wohnung()
    WX, WY = h["wardrobe"]
    for nm in ("wdoorL", "wdoorR"):
        for ch in h[nm].children_recursive:
            ch.hide_render = True
    o = opa((WX, WY - 0.35, 0.0), rollator=False)
    rave_look(o, 3, shades=True)
    opa_tie(o)
    o.arm(1, [(1, (R(-110), 0, R(-25)))])
    hp = hand_world(o, 1, 1)
    ph = C.phone(tuple(hp + Vector((-0.1, -0.12, 0.12))))
    attach(ph, o.arms[1], 1)
    S.point_light(tuple(hp + Vector((0, -0.5, 0.4))), 40, (0.7, 0.85, 1.0), 0.15)
    shades = [ob for ob in C.bpy.data.objects if ob.name.startswith("opa_shades")]
    for sh in shades:
        C.keys(sh, "location", [(1, sh.location.copy()), (6, sh.location.copy()), (11, sh.location + Vector((0, 0, -0.12)))])
    for b in o.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2]), (10, b.location[2] - 0.06)])
    mouth_open(o, [(1, (1, 1)), (10, (1.5, 0.5))])
    hw = head_world(o)
    cam((hw.x + 0.4, hw.y - 3.0, hw.z - 0.2), (hw.x, hw.y, hw.z - 0.35), 34,
        [(1, (hw.x + 0.4, hw.y - 3.1, hw.z - 0.2)), (n, (hw.x + 0.3, hw.y - 2.6, hw.z - 0.2))])


def s12_schrank(n):
    """The wardrobe doors fly open: Opa Heinz – golden tie to his knees, shades, rollator – rolls out.
    du and the Prüfer at the table turn."""
    h = E.wohnung()
    WX, WY = h["wardrobe"]
    d = table_du()
    mdma_face(d)
    p = table_pr(sticker=True)
    f_pl = word_f("narrator", 16.802)
    f_au = word_f("narrator", 18.172)
    f_op = word_f("narrator", 18.632)
    f_kr = word_f("narrator", 19.719)
    for nm, sg in (("wdoorL", -1), ("wdoorR", 1)):
        C.keys(h[nm], "rotation_euler", [(1, (0, 0, 0)), (f_au - 2, (0, 0, 0)), (f_au + 2, (0, 0, R(sg * 110))),
                                         (f_au + 6, (0, 0, R(sg * 98)))])
    o = disco_opa((WX, WY - 0.2, 0.0), 0.0)
    walk(o, [(1, (WX, WY - 0.2, 0)), (f_au + 3, (WX, WY - 0.2, 0)), (f_op + 4, (WX - 0.1, WY - 2.4, 0))],
         bob=0.04, step=10)
    C.keys(o.root, "rotation_euler", [(f_op, (0, 0, 0)), (f_op + 6, (0, 0, R(-10)))])
    honk(o, f_op + 2, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op + 2, (R(-44), 0, R(4))), (f_op + 12, (R(-50), 0, 0))])
    glint(head_world(o, -1.0, f_kr) + Vector((0, -0.6, 0.0)), f_kr, o.body)
    mouth_open(o, [(1, (1.5, 0.6))])
    d.look([(1, (0, 0)), (f_au + 2, (-40, 5))])
    p.look([(1, (-20, 0)), (f_au + 2, (-40, 5))])
    C.key_idx(p.root, "rotation_euler", 2, [(1, R(-70)), (f_au + 2, R(-70)), (f_au + 8, R(-25))])
    C.key_idx(d.root, "rotation_euler", 2, [(1, R(70)), (f_au + 2, R(70)), (f_au + 8, R(25))])
    p.lids_to([(1, 0.4), (f_au + 2, 0.0)])
    p.lids = []
    mouth_open(p, [(1, (0.8, 0.4)), (f_au + 4, (0.9, 1.4))])
    cam((-0.6, -7.2, 2.6), (-1.0, 0.6, 1.7), 24, [(1, (-0.6, -7.2, 2.6)), (n, (-0.9, -6.4, 2.5))])
    tgt_moves([(1, (-1.0, 0.6, 1.7)), (f_op, (-1.3, 0.0, 1.8)), (n, (-1.4, -0.2, 1.9))])


def s13_wer(n):
    """Prüfer, eyes narrowed: 'Und wer sind Sie?'"""
    E.wohnung()
    p = pruefer((0.9, -0.4, 0.0), sticker=True, rot_z=R(-40))
    speak(p, "P3")
    p.lids_to([(1, 0.55)])
    p.lids = []
    p.look([(1, (20, -5))])
    for b in p.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    p.arm(1, [(1, (R(-20), 0, 0))])
    hw = head_world(p)
    cam((hw.x - 2.0, hw.y - 3.0, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.45), 34,
        [(1, (hw.x - 2.1, hw.y - 3.2, hw.z + 0.1)), (n, (hw.x - 1.8, hw.y - 2.7, hw.z + 0.1))])


def s14_finanzamt(n):
    """Hero shot, low angle: 'Ich bin das Finanzamt.' – Opa flips up a 'FINANZAMT' card. 'Seit 1971.' – shades off,
    wink."""
    E.wohnung()
    o = disco_opa((-1.3, -1.2, 0.0), R(30))
    speak(o, "O1")
    speak(o, "O2")
    f_fi = word_f("opa", 1.068)
    f_19 = word_f("opa", 2.423)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_fi - 6, (R(-50), 0, 0)), (f_fi, (R(-105), 0, R(-12)))])
    hp = hand_world(o, 1, f_fi + 2)
    card = C.empty(tuple(hp), "card")
    C.box(tuple(hp + Vector((0, -0.12, 0.3))), (0.62, 0.03, 0.42), C.clay("cardbg", (0.97, 0.97, 0.97), bump=0), card,
          0.03)
    C.box(tuple(hp + Vector((0, -0.14, 0.46))), (0.6, 0.02, 0.09), C.clay("cardband", (0.15, 0.3, 0.75), bump=0), card, 0)
    S.sign_text("FINANZAMT", (hp.x, hp.y - 0.16, hp.z + 0.27), 0.1, (0.85, 0.12, 0.15), parent=card)
    S.sign_text("HEINZ", (hp.x, hp.y - 0.16, hp.z + 0.15), 0.075, (0.1, 0.1, 0.1), parent=card)
    C.sphere(tuple(hp + Vector((0.2, -0.15, 0.38))), 0.05, (1, 0.5, 1), C.clay("cardseal", (0.95, 0.75, 0.2)), card)
    attach(card, o.arms[1], f_fi + 2)
    C.keys(card, "scale", [(1, (0, 0, 0)), (f_fi - 1, (0, 0, 0)), (f_fi + 2, (1.25, 1.25, 1.25)), (f_fi + 5, (1, 1, 1))])
    glint(hp + Vector((0.25, -0.3, 0.5)), f_fi + 4)
    C.key_idx(o.head, "rotation_euler", 0, [(1, 0), (f_fi, R(-10))])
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


def s15_euro(n):
    """Prüfer, sceptical, leaning in, waving the receipt strip: 'Und die achtzigtausend Euro?'"""
    E.wohnung()
    p = pruefer((0.9, -0.4, 0.0), sticker=True, rot_z=R(-40))
    speak(p, "P4")
    C.keys(p.body, "rotation_euler", [(1, (0, 0, 0)), (n, (R(12), 0, 0))])
    for i, b in enumerate(p.brows):
        C.key_idx(b, "location", 2, [(1, b.location[2] + (0.13 if i else -0.03))])
    p.lids_to([(1, 0.4)])
    p.lids = []
    p.arm(1, [(1, (R(-100), 0, R(-15)))])
    hp = hand_world(p, 1, 1)
    strip = C.box(tuple(hp + Vector((0, -0.1, -0.4))), (0.2, 0.01, 0.9), C.clay("receipt", (0.98, 0.98, 0.95), bump=0),
                  None, 0.0, "strip")
    attach(strip, p.arms[1], 1)
    for i, f in enumerate(range(1, n + 6, 6)):
        p.arm(1, [(f, (R(-100 + (12 if i % 2 else 0)), 0, R(-15)))])
    hw = head_world(p)
    cam((hw.x - 2.0, hw.y - 3.0, hw.z + 0.1), (hw.x, hw.y, hw.z - 0.5), 34,
        [(1, (hw.x - 2.0, hw.y - 3.0, hw.z + 0.1)), (n, (hw.x - 1.6, hw.y - 2.4, hw.z + 0.05))])


def s16_spesen(n):
    """Opa behind the table slams the giant stamp on the papers: 'Spesen.' – papers jump. Then holds up a little
    disco ball: 'Seniorendisco.'"""
    E.wohnung()
    E.paper_stack((0.25, 0.1, 0.99), 6)
    o = opa((0.0, 1.15, 0.0), rollator=False)
    rave_look(o, 3)
    opa_tie(o)
    speak(o, "O3", 1.1)
    speak(o, "O4", 1.1)
    f_sp = word_f("opa", 4.598)
    f_se = word_f("opa", 5.702)
    f_sp = max(f_sp, 1) + 4
    o.arm(1, [(1, (R(-125), 0, R(-15))), (f_sp - 2, (R(-130), 0, R(-15))), (f_sp, (R(-62), 0, R(-20))),
              (f_sp + 6, (R(-62), 0, R(-20)))])
    hp = hand_world(o, 1, 1)
    st = E.big_stamp(tuple(hp + Vector((0, -0.05, -0.75))), 1.6)
    attach(st, o.arms[1], 1)
    pp = C.bpy.data.objects["papers"]
    C.keys(pp, "location", [(1, pp.location.copy()), (f_sp + 1, pp.location.copy()),
                            (f_sp + 3, pp.location + Vector((0, 0, 0.12))), (f_sp + 6, pp.location.copy())])
    E.receipts_burst((0.2, 0.0, 1.1), f_sp + 1, n=14, seed=5, spread=1.2, up=1.4)
    o.arm(0, [(1, (R(-40), 0, R(10))), (f_se - 5, (R(-40), 0, R(10))), (f_se, (R(-170), 0, R(15)))])
    hp0 = hand_world(o, 0, f_se + 1)
    ball = E.mini_discoball(tuple(hp0 + Vector((0, -0.05, 0.45))), 1.6)
    attach(ball, o.arms[0], f_se + 1)
    C.keys(ball, "scale", [(1, (0, 0, 0)), (f_se - 1, (0, 0, 0)), (f_se + 2, (1.3, 1.3, 1.3)), (f_se + 5, (1, 1, 1))])
    C.keys(ball, "rotation_euler", [(f_se, (0, 0, 0)), (n + 5, (0, 0, R(200)))])
    glint(hp0 + Vector((0.1, -0.4, 0.4)), f_se + 4)
    mouth_open(o, [(1, (1.4, 0.6))])
    o.lids_to([(1, 0.3)])
    o.lids = []
    c, tgt = cam((0.5, -5.2, 2.5), (0.1, 0.6, 2.3), 27, [(1, (0.5, -5.4, 2.5)), (n, (0.4, -4.8, 2.45))])
    C.shake(c, f_sp + 1, f_sp + 6, amp=0.06, seed=3)


def s17_gluck(n):
    """du and Opa cheer, the Prüfer (heart sticker) smiles and gives a thumbs up. Receipts rain."""
    E.wohnung()
    d = du((-1.2, -0.7, 0.0), rot_z=R(15))
    rave_look(d, 1)
    mdma_face(d, pupils=1.6)
    mouth_open(d, [(1, (2.0, 1.2))])
    d.arm(0, [(1, (R(-165), 0, R(20)))])
    d.arm(1, [(1, (R(-165), 0, R(-20)))])
    bounce(d, 1, n, 6, 0.15)
    o = opa((0.1, -1.1, 0.0), rot_z=R(0))
    rave_look(o, 3, shades=True)
    opa_tie(o)
    o.arm(0, [(1, (R(-150), 0, R(30)))])
    mouth_open(o, [(1, (1.5, 0.7))])
    p = pruefer((1.4, -0.6, 0.0), sticker=True, rot_z=R(-20))
    p.arm(1, [(1, (R(-150), 0, R(-30)))])
    mouth_open(p, [(1, (1.6, 1.0))])
    p.lids_to([(1, 0.1)])
    p.lids = []
    C.confetti((0.0, -0.8, 4.5), n=90, f0=1, f1=n, seed=8, spread=3.0)
    hearts_up(Vector((-1.2, -0.9, 3.0)), 4, n + 10, every=5, s=0.4)
    cam((0.1, -6.6, 2.3), (0.1, -0.6, 1.9), 25, [(1, (0.1, -6.8, 2.3)), (n, (0.1, -6.2, 2.3))])


def s18_disco(n):
    """Back at the Seniorendisco: the Prüfer (suit, shades, glow necklace, briefcase) dances with Opa and du.
    Opa winks, thumbs up, honks."""
    h = E.disco()
    p = pruefer((0.0, 0.6, 0.0), sticker=True)
    rave_look(p, 4, shades=True)
    mouth_open(p, [(1, (1.6, 1.3))])
    dance(p, 1, n, period=10, arms=(0, 1), phase=1)
    d = du((-1.45, -0.2, 0.0), rot_z=R(15))
    rave_look(d, 1)
    mdma_face(d, pupils=1.6)
    mouth_open(d, [(1, (1.7, 1.3))])
    stick_in_hand(d, 1, 2, 1)
    dance(d, 1, n, period=10)
    hearts_up(head_world(d) + Vector((0.6, -0.3, 0.6)), 6, n, every=10, s=0.4, seed=9)
    o = disco_opa((1.5, -0.3, 0.0), R(-15))
    bounce(o, 1, n, 5, 0.08)
    f_end = seg_f("END")
    o.arm(0, [(f, (R(-170 + (20 if (f // 5) % 2 else 0)), 0, R(12))) for f in range(1, f_end - 20, 5)] +
          [(f_end - 8, (R(-150), 0, R(30)))])
    wink(o, f_end - 6, hold=12)
    honk(o, f_end + 4, 2)
    for f in range(8, f_end - 30, 24):
        honk(o, f, 1)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_end + 2, (R(-44), 0, R(4))), (f_end + 14, (R(-50), 0, 0))])
    mouth_open(o, [(1, (1.5, 0.7))])
    for i, g in enumerate(h["lasers"]):
        C.keys(g, "rotation_euler", [(1, (0, 0, R(-40 + i * 16))), (n, (0, 0, R(-40 + i * 16 + (60 if i % 2 else -60))))])
    C.keys(h["ball"], "rotation_euler", [(1, (0, 0, 0)), (n, (0, 0, R(300)))])
    cam((0.0, -7.4, 2.2), (0.0, 0.3, 1.8), 28, [(1, (0.0, -8.0, 2.2)), (f_end - 10, (0.0, -6.6, 2.1)),
                                                (n, (0.0, -6.2, 2.1))])
    tgt_moves([(1, (0.0, 0.3, 1.8)), (f_end - 10, (0.1, 0.0, 1.9)), (n, (0.15, 0.0, 1.95))])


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
