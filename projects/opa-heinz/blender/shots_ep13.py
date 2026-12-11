"""EP13 'Wenn du auf Ecstasy bist und ins Flugzeug musst' – shot builder (Blender, clay look, 24 fps).

EP01 style, extra silly. Usage: python shots_ep13.py <shot> <outdir> [--still FRAME]
Renders <outdir>/<shot>/NNNN.png (resumable). Cast: du (on Ecstasy: huge pupils, mega grin, grinding jaw, hearts;
hugs the palm, the stewardess, massages his neighbour, strokes the emergency lever), Opa Heinz (takes the heart pill
with du at the gate; 'on the toilet' – then the cockpit door opens: pilot cap, 'Ich bin der Pilot. Seit 1971.'; his
rollator flies the plane), the Stewardess (navy uniform, red scarf + hat, blonde bun), the neighbour (grey suit).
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
import sets_ep13 as E  # noqa: E402
import timeline_ep13 as T  # noqa: E402
import char2  # noqa: E402
from char2 import Char  # noqa: E402
from mathutils import Vector  # noqa: E402
from shots_ep04 import (du, opa, honk, wink, cam, tgt_moves, drift, head_world, hand_world, attach, walk,  # noqa
                        shake_body, mouth_open, plain_lids, setup_render, zees)
from shots_ep05 import glint  # noqa: E402
from shots_ep06 import at_origin  # noqa: E402
from shots_ep07 import bounce, mdma_face, grind, hearts_ring, hearts_up, hug  # noqa: E402
from sets_ep04 import horn  # noqa: E402

R = math.radians
FPS = T.FPS
AUDIO = os.path.join(HERE, "..", "ep13-flugzeug", "audio")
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


def ws(t):
    return word_f("stewardess", t)


def wo(t):
    return word_f("opa", t)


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
DU_SEAT = (E.COLS["R3"], E.EXIT_ROW)
NB_SEAT = (E.COLS["R2"], E.EXIT_ROW)
OPA_SEAT = (E.COLS["R1"], E.EXIT_ROW)


def stewardess(loc=(0.2, -1.0, 0.0), rot_z=R(-20), **k):
    """Stewardess: navy uniform, blonde bun, red scarf, little red hat, gold wings badge."""
    k.setdefault("lids", 0.15)
    s = Char("stew", loc, skin=(0.96, 0.8, 0.7), top=(0.08, 0.12, 0.38), pants=(0.08, 0.12, 0.38),
             shoes=(0.1, 0.1, 0.12), hair='bun', hair_col=(0.98, 0.82, 0.45), pupils=0.09, iris=(0.3, 0.55, 0.85),
             outfit='cardigan', seed=141, rot_z=rot_z, **k)

    def build():
        hz = s.hz
        C.torus((0, -0.05, s.bz + 1.0), 0.33, 0.09, C.clay("scarfred", (0.9, 0.12, 0.15), bump=0.05), s.body,
                name="scarf")
        C.sphere((0.12, -0.42, s.bz + 0.95), 0.12, (1.2, 0.6, 1.0), C.clay("scarfred", (0.9, 0.12, 0.15), bump=0.05),
                 s.body, name="scarfknot")
        C.box((0.3, -0.62, s.bz + 0.82), (0.24, 0.03, 0.07), C.clay("wings", (1.0, 0.8, 0.2), gloss=True), s.body,
              0.01)
        h = C.cyl((0.05, -0.05, hz + 0.72), 0.3, 0.2, C.clay("stewhat", (0.9, 0.12, 0.15), gloss=True), s.head,
                  verts=24, name="stewhat")
        h.rotation_euler[1] = R(-10)
    at_origin(s, build)
    return s


def nachbar(loc=(NB_SEAT[0], NB_SEAT[1], 0.1), seated=True, **k):
    """The neighbour: grey suit, red tie, glasses, neat grey hair."""
    k.setdefault("lids", 0.35)
    return Char("nachbar", loc, skin=(0.9, 0.7, 0.58), top=(0.35, 0.37, 0.42), pants=(0.3, 0.32, 0.36),
                shoes=(0.12, 0.08, 0.06), hair='neat', hair_col=(0.45, 0.45, 0.47), glasses=True, tie=True,
                pupils=0.085, seed=142, seated=seated, **k)


def in_hand(c, side, obj_fn, f=1, off=(0, -0.12, 0.1)):
    hp = hand_world(c, side, f)
    obj = obj_fn(tuple(hp + Vector(off)))
    attach(obj, c.arms[side], f)
    return obj


def ecstasy(c, f0=1, n=100, pupils=1.9, chew=True, aura=True):
    mdma_face(c, f0, pupils)
    if chew:
        grind(c, f0, f0 + n + 4)
    if aura:
        hearts_ring(head_world(c) + Vector((0, 0, 0.1)), f0, f0 + n + 20, n=6, r=0.95, s=0.35)


def sit(c_fn, seat, **k):
    return c_fn((seat[0], seat[1], 0.1), seated=True, **k)


def du_seat(n, aura=True):
    d = du((DU_SEAT[0], DU_SEAT[1], 0.1), seated=True)
    ecstasy(d, n=n, aura=aura)
    return d


def pilot_opa(loc, rot_z=0.0, rollator=True):
    o = opa(loc, rot_z=rot_z, rollator=rollator)
    E.pilot_cap(o, head_world(o))
    return o


# ------------------------------------------------------------ shots ---
def s01_pille(n):
    """Gate: du and Opa each pop a pink heart pill – pupils balloon, hearts start circling."""
    E.gate()
    d = du((-1.0, 0.2, 0.0), rot_z=R(18))
    o = opa((1.1, 0.2, 0.0), rot_z=R(-18))
    f_ec = wn(1.163)
    f_m = max(8, f_ec - 8)
    d.arm(1, [(1, (R(-20), 0, 0)), (f_m - 6, (R(-55), 0, R(-35))), (f_m, (R(-118), 0, R(-48))),
              (f_m + 6, (R(-118), 0, R(-48))), (f_m + 12, (R(-25), 0, 0))])
    o.arm(0, [(1, (R(-50), 0, 0)), (f_m - 4, (R(-55), 0, R(35))), (f_m + 2, (R(-118), 0, R(48))),
              (f_m + 8, (R(-118), 0, R(48))), (f_m + 14, (R(-50), 0, 0))])
    for c, side, fm in ((d, 1, f_m), (o, 0, f_m + 2)):
        p = in_hand(c, side, E.pill, fm, off=(0, -0.12, 0.12))
        C.keys(p, "scale", [(1, (1, 1, 1)), (fm + 2, (1, 1, 1)), (fm + 4, (0, 0, 0))])
        mouth_open(c, [(1, (1.0, 1.0)), (fm - 2, (1.2, 1.8)), (fm + 3, (1.2, 1.8)), (fm + 6, (1.0, 0.6))])
        c.lids_to([(1, 0.25), (f_ec + 3, 0.25), (f_ec + 5, 0.0)])
        c.lids = []
        c.pupil_size([(1, 1.0), (f_ec + 3, 1.0), (f_ec + 7, 1.9)])
        mouth_open(c, [(f_ec + 6, (2.0, 0.5))])
        hearts_ring(head_world(c) + Vector((0, 0, 0.1)), f_ec + 5, n + 20, n=6, r=0.95, s=0.35, seed=3 + side)
    cam((0.05, -6.0, 2.35), (0.05, 0.4, 1.75), 30, [(1, (0.05, -6.3, 2.35)), (n, (0.05, -5.2, 2.3))])


def s02_liebe(n):
    """'Du liebst einfach alles.' – du and Opa hug the gate palm from both sides; hearts bubble up."""
    h = E.gate()
    px, py = h["palm"]
    d = du((px - 0.78, py - 0.1, 0.0), rot_z=R(75))
    o = opa((px + 0.78, py - 0.1, 0.0), rot_z=R(-75), rollator=False)
    for c in (d, o):
        ecstasy(c, n=n, aura=False)
        hug(c, 1, tight=55)
        c.lids_to([(1, 0.55)])
        c.lids = []
    C.key_idx(d.head, "rotation_euler", 2, [(1, R(-35))])
    C.key_idx(o.head, "rotation_euler", 2, [(1, R(35))])
    for i, f in enumerate(range(1, n + 6, 10)):
        C.key_idx(d.body, "rotation_euler", 1, [(f, R(5) if i % 2 else R(-5))])
        C.key_idx(o.body, "rotation_euler", 1, [(f, R(-5) if i % 2 else R(5))])
    hearts_up(Vector((px, py - 0.3, 2.8)), 1, n + 10, every=4, s=0.5, spread=1.0)
    cam((px - 0.1, -4.6, 2.5), (px, py, 1.9), 30, [(1, (px - 0.2, -4.8, 2.5)), (n, (px, -4.2, 2.45))])


def s03_flugzeug(n):
    """'Und heute fliegst du nach Mallorca.' – cabin, du dances down the aisle towards us, Opa with the rollator
    behind him, hearts."""
    E.cabin()
    d = du((0, 0, 0))
    ecstasy(d, n=n, aura=False)
    walk(d, [(1, (0.0, 3.0, 0)), (n, (0.0, 0.6, 0))], bob=0.08, step=6)
    for i, f in enumerate(range(1, n + 4, 6)):
        d.arm(0, [(f, (R(-160), 0, R(-25 if i % 2 else -5)))])
        d.arm(1, [(f, (R(-160), 0, R(25 if i % 2 else 5)))])
    o = opa((0, 0, 0))
    ecstasy(o, n=n, aura=False, pupils=1.6)
    walk(o, [(1, (0.1, 5.2, 0)), (n, (0.1, 2.9, 0))], bob=0.04, step=10)
    hearts_up(Vector((0, 1.6, 3.0)), 4, n + 10, every=6, s=0.45, spread=1.2)
    cam((0.0, -4.2, 2.7), (0.0, 2.2, 1.7), 26, [(1, (0.0, -4.4, 2.75)), (n, (0.0, -3.9, 2.7))])


def s04_normal(n):
    """'Du musst normal wirken. Easy.' – du at the window seat, ramrod straight, mega grin, jaw grinding, thumbs up.
    Next to him the neighbour reads the paper; Opa's seat is empty."""
    E.cabin(front=False)
    d = du_seat(n)
    f_ea = wn(6.999)
    d.arm(1, [(1, (R(-10), 0, R(-3))), (f_ea - 2, (R(-10), 0, R(-3))), (f_ea + 2, (R(-150), 0, R(-30)))])
    nb = nachbar()
    nb.arm(0, [(1, (R(-75), 0, R(30)))])
    nb.arm(1, [(1, (R(-75), 0, R(-30)))])
    hp = (hand_world(nb, 0, 1) + hand_world(nb, 1, 1)) * 0.5
    C.box(tuple(hp + Vector((0, -0.12, -0.05))), (0.8, 0.03, 0.5), C.clay("newspaper", (0.95, 0.94, 0.88), bump=0),
          bevel=0.01, name="newspaper")
    nb.look([(1, (0, -10)), (f_ea, (25, -5))])
    cam((2.15, -4.9, 2.3), (2.15, 0.1, 1.6), 30, [(1, (2.15, -5.1, 2.3)), (n, (2.2, -4.6, 2.25))])


def s05_willkommen(n):
    """Stewardess close-up, big professional smile: 'Willkommen an Bord!'"""
    E.cabin()
    s = stewardess((0.3, -1.0, 0.0), rot_z=R(-15))
    speak(s, "S1")
    s.arm(0, [(1, (R(-20), 0, 0)), (8, (R(-95), 0, R(-35)))])
    s.arm(1, [(1, (R(-20), 0, 0)), (8, (R(-95), 0, R(35)))])
    mouth_open(s, [(1, (1.7, 0.8))])
    hw = head_world(s)
    cam((hw.x - 1.1, hw.y - 3.6, hw.z - 0.1), (hw.x - 0.05, hw.y, hw.z - 0.6), 30,
        [(1, (hw.x - 1.2, hw.y - 3.8, hw.z - 0.1)), (n, (hw.x - 1.0, hw.y - 3.3, hw.z - 0.1))])


def s06_umarmen(n):
    """'Du umarmst sie.' – du springs up and hugs the stewardess (she freezes, arms pinned). 'Neun Sekunden lang.'
    – he sways her left and right, hearts everywhere (a timer runs in post)."""
    E.cabin(front=False)
    s = stewardess((-0.32, -1.0, 0.0), rot_z=R(70))
    d = du((0.38, -1.05, 0.0), rot_z=R(-70))
    ecstasy(d, n=n, aura=False)
    f_um = wn(7.926)
    walk(d, [(1, (1.4, -0.9, 0)), (f_um, (0.38, -1.05, 0))], bob=0.08, step=6)
    d.arm(0, [(1, (R(-120), 0, R(20)))])
    d.arm(1, [(1, (R(-120), 0, R(-20)))])
    hug(d, f_um + 1, tight=50)
    s.lids_to([(1, 0.0)])
    s.lids = []
    s.pupil_size([(1, 1.0), (f_um + 2, 0.5)])
    mouth_open(s, [(1, (1.6, 0.8)), (f_um + 1, (0.8, 1.3))])
    s.arm(0, [(1, (R(-10), 0, 0))])
    s.arm(1, [(1, (R(-10), 0, 0))])
    for i, f in enumerate(range(f_um + 4, n + 6, 9)):
        a = R(8) if i % 2 else R(-8)
        C.key_idx(d.root, "rotation_euler", 1, [(f, a)])
        C.key_idx(s.root, "rotation_euler", 1, [(f, a)])
    hearts_up(Vector((0.0, -1.2, 2.9)), f_um + 2, n + 10, every=3, s=0.5, spread=1.0)
    cam((0.4, -5.9, 2.4), (0.0, -1.0, 1.75), 28, [(1, (0.4, -6.1, 2.4)), (n, (0.3, -5.5, 2.35))])


def s07_hinsetzen(n):
    """Stewardess, hair messed up, strained smile, points at his seat: 'Bitte hinsetzen.'"""
    E.cabin()
    s = stewardess((0.3, -1.0, 0.0), rot_z=R(-15))
    speak(s, "S2")
    s.arm(1, [(1, (R(-20), 0, 0)), (8, (R(-90), 0, R(-70)))])
    s.lids_to([(1, 0.4)])
    s.lids = []
    for b in s.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.04)])
    C.key_idx(s.head, "rotation_euler", 1, [(1, R(-12))])
    hearts_ring(head_world(s) + Vector((0, 0, 0.3)), 1, n + 20, n=4, r=0.8, s=0.25)
    hw = head_world(s)
    cam((hw.x - 1.0, hw.y - 3.4, hw.z - 0.1), (hw.x - 0.05, hw.y, hw.z - 0.6), 30,
        [(1, (hw.x - 1.1, hw.y - 3.6, hw.z - 0.1)), (n, (hw.x - 0.9, hw.y - 3.1, hw.z - 0.1))])


def s08_nacken(n):
    """'Du massierst deinem Sitznachbarn den Nacken.' – du kneads the stunned neighbour's shoulders; he melts:
    eyes half shut, blissful, newspaper sinks."""
    E.cabin()
    d = du((DU_SEAT[0], DU_SEAT[1], 0.1), seated=True, rot_z=R(-38))
    ecstasy(d, n=n, aura=False)
    nb = nachbar()
    for i, f in enumerate(range(1, n + 6, 4)):
        d.arm(0, [(f, (R(-78 + (8 if i % 2 else 0)), 0, R(5)))])
        d.arm(1, [(f, (R(-82 + (8 if i % 2 else 0)), 0, R(-25)))])
    f_mid = n // 2
    nb.lids_to([(1, 0.0), (f_mid - 4, 0.0), (f_mid + 4, 0.7)])
    nb.lids = []
    nb.pupil_size([(1, 0.5), (f_mid, 0.5), (f_mid + 4, 1.0)])
    mouth_open(nb, [(1, (0.7, 1.2)), (f_mid - 4, (0.7, 1.2)), (f_mid + 4, (1.5, 0.7))])
    C.key_idx(nb.head, "rotation_euler", 1, [(1, 0), (f_mid, 0), (f_mid + 8, R(14))])
    nb.arm(0, [(1, (R(-75), 0, R(30))), (f_mid, (R(-75), 0, R(30))), (f_mid + 8, (R(-10), 0, 0))])
    nb.arm(1, [(1, (R(-75), 0, R(-30))), (f_mid, (R(-75), 0, R(-30))), (f_mid + 8, (R(-10), 0, 0))])
    hearts_up(head_world(nb) + Vector((0, -0.2, 0.7)), f_mid + 4, n + 10, every=5, s=0.4, spread=0.6)
    cam((2.0, -3.4, 2.25), (2.15, 0.1, 1.85), 30, [(1, (2.0, -3.6, 2.25)), (n, (2.05, -3.1, 2.2))])


def s09_klo(n):
    """'Opa ist seit einer Stunde auf Klo.' – the WC door, red 'BESETZT', Opa's rollator parked in front of it."""
    E.cabin()
    rol = C.rollator((-1.8, -3.8, 0.0))
    rol.rotation_euler[2] = R(160)
    for i, f in enumerate(range(1, n + 6, 12)):
        C.key_idx(rol, "rotation_euler", 2, [(f, R(160 + (3 if i % 2 else -3)))])
    cam((-0.7, -0.9, 2.2), (-1.9, -4.6, 1.7), 30, [(1, (-0.6, -0.6, 2.25)), (n, (-0.9, -1.4, 2.1))])


def s10_anfassen(n):
    """Stewardess, stern, finger wagging: 'Und bitte nichts anfassen.'"""
    E.cabin()
    s = stewardess((0.3, -1.0, 0.0), rot_z=R(-15))
    speak(s, "S3")
    s.arm(1, [(1, (R(-20), 0, 0)), (6, (R(-140), 0, R(-15)))])
    for i, f in enumerate(range(8, n + 4, 4)):
        s.arm(1, [(f, (R(-140), 0, R(-15 + (12 if i % 2 else -12))))])
    s.lids_to([(1, 0.45)])
    s.lids = []
    for b in s.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] - 0.05)])
    hw = head_world(s)
    cam((hw.x - 1.0, hw.y - 3.4, hw.z - 0.1), (hw.x - 0.05, hw.y, hw.z - 0.5), 30,
        [(1, (hw.x - 1.1, hw.y - 3.6, hw.z - 0.1)), (n, (hw.x - 0.9, hw.y - 3.1, hw.z - 0.1))])


def s11_notausgang(n):
    """Suspense: 'Du streichelst den Notausgang.' – du, turned to the wall, strokes the big red lever lovingly; it
    starts to tilt… hearts circle it. Slow push-in."""
    h = E.cabin()
    d = du((DU_SEAT[0] - 0.15, DU_SEAT[1], 0.1), seated=True, rot_z=R(62))
    ecstasy(d, n=n, aura=False)
    d.lids_to([(1, 0.5)])
    d.lids = []
    for i, f in enumerate(range(1, n + 6, 6)):
        d.arm(1, [(f, (R(-95 + (10 if i % 2 else 0)), 0, R(-15)))])
    d.arm(0, [(1, (R(-20), 0, 0))])
    piv = h["lever"]
    C.keys(piv, "rotation_euler", [(1, (0, 0, 0)), (n // 3, (R(-4), 0, 0)), (2 * n // 3, (R(-10), 0, 0)),
                                   (n, (R(-18), 0, 0))])
    for f in range(n // 2, n + 6, 2):
        C.key_idx(piv, "rotation_euler", 1, [(f, R(2) if f % 4 else R(-2))])
    hearts_ring(h["exit"] + Vector((-0.2, 0, 0.0)), 1, n + 20, n=5, r=0.5, s=0.25)
    ex = h["exit"]
    c, _ = cam((2.6, -4.0, 2.5), (2.75, -0.2, 1.85), 26,
               [(1, (2.55, -4.2, 2.55)), (n, (2.7, -3.1, 2.4))])
    C.shake(c, n // 2, n, amp=0.008, seed=3)


def s12_hebel(n):
    """'Nicht! Den! Hebel!' – the stewardess lunges, three punches: arms out, then pointing, then both hands on her
    head; screaming face."""
    E.cabin()
    s = stewardess((0.4, -0.9, 0.0), rot_z=R(-35))
    for sid in ("S4", "S5", "S6"):
        speak(s, sid, 1.2)
    f4, f5, f6 = seg_f("S4"), seg_f("S5"), seg_f("S6")
    s.lids_to([(1, 0.0)])
    s.lids = []
    s.pupil_size([(1, 0.5)])
    s.arm(0, [(1, (R(-20), 0, 0)), (f4 + 2, (R(-100), 0, R(-60))), (f5, (R(-100), 0, R(-60))),
              (f5 + 2, (R(-30), 0, R(10))), (f6, (R(-30), 0, R(10))), (f6 + 2, (R(-150), 0, R(45)))])
    s.arm(1, [(1, (R(-20), 0, 0)), (f4 + 2, (R(-100), 0, R(60))), (f5, (R(-100), 0, R(60))),
              (f5 + 2, (R(-110), 0, R(-5))), (f6, (R(-110), 0, R(-5))), (f6 + 2, (R(-150), 0, R(-45)))])
    C.key_idx(s.body, "location", 2, [(f4, 0.0), (f4 + 3, 0.15), (f4 + 6, 0.0), (f5, 0.0), (f5 + 3, 0.15),
                                      (f5 + 6, 0.0), (f6, 0.0), (f6 + 3, 0.2), (f6 + 7, 0.0)])
    hw = head_world(s)
    c, _ = cam((hw.x - 1.0, hw.y - 3.6, hw.z - 0.2), (hw.x - 0.05, hw.y, hw.z - 0.6), 30,
               [(1, (hw.x - 1.1, hw.y - 3.8, hw.z - 0.2)), (f5, (hw.x - 0.9, hw.y - 3.0, hw.z - 0.2)),
                (f6, (hw.x - 0.7, hw.y - 2.5, hw.z - 0.2)), (n, (hw.x - 0.7, hw.y - 2.4, hw.z - 0.2))])
    C.shake(c, f4, n, amp=0.02, seed=2)


def s13_chat(n):
    """du types at lightning speed, grinning, hearts (chat comes in post)."""
    E.cabin()
    d = du_seat(n, aura=False)
    d.arm(0, [(1, (R(-80), 0, R(25)))])
    d.arm(1, [(1, (R(-78), 0, R(-25)))])
    in_hand(d, 0, C.phone, 1, off=(0.15, -0.15, 0.1))
    for f in range(1, n + 4, 1):
        d.arm(1, [(f, (R(-78 + (8 if f % 2 else 0)), 0, R(-25)))])
    hearts_up(head_world(d) + Vector((0, -0.2, 0.6)), 1, n + 10, every=6, s=0.35, spread=0.6)
    hw = head_world(d)
    cam((hw.x - 1.2, hw.y - 3.6, hw.z + 0.4), (hw.x - 0.1, hw.y, hw.z - 0.7), 30,
        [(1, (hw.x - 1.3, hw.y - 3.8, hw.z + 0.4)), (n, (hw.x - 1.1, hw.y - 3.3, hw.z + 0.35))])


def s14_regelt(n):
    """'Heinz regelt.' – the WC sign flips from red BESETZT to green; the rollator is gone."""
    E.cabin()
    sign = C.bpy.data.objects["wcsign"]
    m = sign.data.materials[0]
    col = m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"]
    col.default_value = (1.0, 0.15, 0.1, 1)
    col.keyframe_insert("default_value", frame=1)
    col.keyframe_insert("default_value", frame=8)
    col.default_value = (0.1, 1.0, 0.2, 1)
    col.keyframe_insert("default_value", frame=10)
    cam((-1.2, -2.0, 2.2), (-2.0, -4.6, 2.0), 32, [(1, (-1.15, -1.9, 2.2)), (n, (-1.3, -2.4, 2.15))])


def s15_lautsprecher(n):
    """'Plötzlich knackt der Lautsprecher.' – everyone looks up at the ceiling speaker. 'Hier spricht Ihr
    Kapitän.' – the speaker grill throbs with the voice; du's jaw drops."""
    h = E.cabin()
    d = du_seat(n, aura=False)
    nb = nachbar()
    s = stewardess((0.3, -0.6, 0.0), rot_z=R(-20))
    for c in (d, nb, s):
        c.look([(1, (0, 0)), (8, (0, 35))])
        C.key_idx(c.head, "rotation_euler", 0, [(1, 0), (8, R(18))])
    spk = h["speaker"]
    f_o1 = seg_f("O1")
    env = _source_env("opa")
    seg = SEGS["O1"]
    a = int(seg["src_start"] * FPS)
    for i in range(int((seg["src_end"] - seg["src_start"]) * FPS)):
        v = float(env[a + i]) if a + i < len(env) else 0
        spk.scale = (1 + 0.25 * v, 1 + 0.25 * v, 1)
        spk.keyframe_insert("scale", frame=f_o1 + i)
    spk.scale = (1, 1, 1)
    spk.keyframe_insert("scale", frame=1)
    mouth_open(d, [(f_o1, (2.0, 0.5)), (f_o1 + 8, (1.2, 1.8))])
    cam((0.9, -4.6, 2.0), (0.9, 0.3, 2.85), 24, [(1, (0.9, -4.7, 2.0)), (n, (0.9, -4.3, 2.0))])


def s16_cockpit(n):
    """'Opa Heinz.' – the cockpit door swings open: Opa in a pilot cap with his rollator, honk. 'Im Cockpit.'"""
    h = E.cabin()
    hinge = h["cockpitdoor"]
    f_op = wn(20.457)
    C.keys(hinge, "rotation_euler", [(1, (0, 0, 0)), (max(2, f_op - 6), (0, 0, 0)), (f_op, (0, 0, R(105))),
                                     (f_op + 3, (0, 0, R(95))), (f_op + 6, (0, 0, R(100)))])
    o = pilot_opa((0.0, -4.0, 0.0), rot_z=R(180))
    ecstasy(o, n=n, aura=False, pupils=1.6)
    honk(o, f_op + 4, 2)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_op + 4, (R(-44), 0, R(4))), (f_op + 16, (R(-50), 0, 0))])
    walk(o, [(1, (0.0, -4.0, 0)), (f_op + 2, (0.0, -4.0, 0)), (n, (0.0, -3.1, 0))], bob=0.04, step=10)
    glint(Vector((0.3, -3.9, 3.0)), f_op + 6)
    cam((0.3, 1.6, 2.5), (0.0, -4.3, 1.8), 26, [(1, (0.3, 1.8, 2.5)), (n, (0.25, 1.1, 2.45))])


def s17_achtzig(n):
    """Stewardess, jaw dropped, pointing: 'Sie sind doch über achtzig!'"""
    E.cabin()
    s = stewardess((0.3, -0.6, 0.0), rot_z=R(-15))
    speak(s, "S7")
    s.lids_to([(1, 0.0)])
    s.lids = []
    s.pupil_size([(1, 0.55)])
    for b in s.brows:
        C.key_idx(b, "location", 2, [(1, b.location[2] + 0.12)])
    s.arm(1, [(1, (R(-20), 0, 0)), (6, (R(-95), 0, R(-10)))])
    s.arm(0, [(1, (R(-20), 0, 0)), (6, (R(-120), 0, R(60)))])
    hw = head_world(s)
    cam((hw.x - 1.0, hw.y - 3.4, hw.z - 0.1), (hw.x - 0.05, hw.y, hw.z - 0.5), 30,
        [(1, (hw.x - 1.1, hw.y - 3.6, hw.z - 0.1)), (n, (hw.x - 0.9, hw.y - 3.1, hw.z - 0.1))])


def s18_pilot(n):
    """Hero shot, low angle in the aisle: 'Ich bin der Pilot.' – salute at the cap. 'Seit 1971.' – honk, wink,
    glint."""
    E.cabin(front=False)
    o = pilot_opa((0.0, -1.6, 0.0), rot_z=R(10))
    ecstasy(o, n=n, aura=False, pupils=1.5)
    speak(o, "O2")
    speak(o, "O3")
    f_pi = wo(2.524)
    f_19 = wo(3.496)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_pi - 4, (R(-50), 0, 0)), (f_pi + 2, (R(-140), 0, R(55))),
              (f_19 - 2, (R(-140), 0, R(55))), (f_19 + 4, (R(-50), 0, 0))])
    o.lids_to([(1, 0.2)])
    o.lids = []
    wink(o, f_19 + 14, hold=8)
    o.arm(1, [(1, (R(-50), 0, 0)), (f_19 - 2, (R(-50), 0, 0)), (f_19 + 3, (R(-44), 0, R(4))), (f_19 + 10, (R(-50), 0, 0))])
    honk(o, f_19 + 3, 1)
    glint(head_world(o, 0.4, f_19) + Vector((0.3, -0.7, 0.0)), f_19 + 2)
    hearts_ring(head_world(o) + Vector((0, 0, 0.2)), f_19, n + 20, n=6, r=1.0, s=0.35)
    hw = head_world(o)
    cam((hw.x + 1.1, hw.y - 3.9, hw.z - 0.9), (hw.x + 0.3, hw.y, hw.z - 0.3), 28,
        [(1, (hw.x + 1.1, hw.y - 4.1, hw.z - 0.9)), (n, (hw.x + 0.9, hw.y - 3.4, hw.z - 0.7))])


def s19_werfliegt(n):
    """Stewardess, both hands on her head, panicking: 'Und wer fliegt gerade?'"""
    E.cabin()
    s = stewardess((0.3, -0.6, 0.0), rot_z=R(-15))
    speak(s, "S8")
    s.lids_to([(1, 0.0)])
    s.lids = []
    s.pupil_size([(1, 0.5)])
    s.arm(0, [(1, (R(-20), 0, 0)), (5, (R(-150), 0, R(55)))])
    s.arm(1, [(1, (R(-20), 0, 0)), (5, (R(-150), 0, R(-55)))])
    s.sweat(2)
    hw = head_world(s)
    c, _ = cam((hw.x - 1.0, hw.y - 3.3, hw.z - 0.1), (hw.x - 0.05, hw.y, hw.z - 0.5), 30,
               [(1, (hw.x - 1.1, hw.y - 3.5, hw.z - 0.1)), (n, (hw.x - 0.8, hw.y - 2.8, hw.z - 0.1))])
    C.shake(c, 4, n, amp=0.012, seed=5)


def s20_autopilot(n):
    """Cockpit: in the captain's seat sits… Opa's rollator, a pilot cap on its handle, the horn honking by itself,
    the yoke rocking gently. 'Der Autopilot.'"""
    h = E.cockpit()
    x, y = h["seats"][0]
    rol = C.rollator((x, y - 0.1, 0.5))
    hp = C.empty((x, y - 0.1, 1.6), "capholder")
    cz = 1.72
    C.sphere((x, y - 0.25, cz), 0.32, (1.0, 1.0, 0.45), C.clay("pilotcapwhite", (0.97, 0.97, 0.98), bump=0.02),
             name="pcap2")
    C.cyl((x, y - 0.25, cz - 0.08), 0.29, 0.12, C.clay("pilotband", (0.05, 0.06, 0.12), bump=0), verts=24, name="pband2")
    C.sphere((x, y - 0.52, cz - 0.12), 0.2, (1.0, 0.6, 0.12), C.clay("pilotbrim", (0.05, 0.05, 0.08), gloss=True),
             name="pbrim2")
    C.sphere((x, y - 0.55, cz + 0.02), 0.06, (1.3, 0.4, 0.8), C.clay("pilotbadge", (1.0, 0.8, 0.2), gloss=True),
             name="pbadge2")
    # sunglasses hanging on the handle, very cool
    for sx in (-0.12, 0.12):
        C.sphere((x + sx, y - 0.5, cz - 0.35), 0.09, (1, 0.4, 0.8), C.clay("shadesblack", (0.03, 0.03, 0.04),
                                                                            gloss=True), name="rolshades")
    hb, bulb = horn(rol, (x + 0.47, y - 0.15, 1.52))
    for st in (8, 13, 26):
        C.keys(bulb, "scale", [(st - 1, (1, 1, 1)), (st + 1, (1.25, 1.25, 0.55)), (st + 4, (1, 1, 1))])
    yk = [ob for ob in C.bpy.data.objects if ob.name.startswith("yoke") and not ob.name.startswith("yokecol")]
    for ob in yk:
        if abs(ob.matrix_world.translation.x - x) < 0.6:
            for i, f in enumerate(range(1, n + 6, 10)):
                C.key_idx(ob, "rotation_euler", 1, [(f, R(6) if i % 2 else R(-6))])
    cam((x + 0.9, -3.4, 2.2), (x + 0.2, 0.4, 1.4), 30, [(1, (x + 0.9, -3.6, 2.2)), (n, (x + 0.8, -3.0, 2.15))])


def s21_kuscheln(n):
    """'Zwei Stunden später.' – the whole row cuddles: du hugs his neighbour, the stewardess (now pupils huge too)
    hugs them both from the aisle, hearts raining. 'Alles ist so schön.'"""
    E.cabin()
    d = du((DU_SEAT[0], DU_SEAT[1], 0.1), seated=True, rot_z=R(-30))
    ecstasy(d, n=n, aura=False)
    hug(d, 1, tight=40)
    nb = nachbar(rot_z=R(25))
    ecstasy(nb, n=n, aura=False, pupils=1.6)
    hug(nb, 1, tight=40)
    s = stewardess((0.6, -0.55, 0.0), rot_z=R(-55))
    ecstasy(s, n=n, aura=False, pupils=1.7, chew=False)
    speak(s, "S10")
    hug(s, 1, tight=35)
    s.lids_to([(1, 0.45)])
    s.lids = []
    for i, c in enumerate((d, nb, s)):
        for j, f in enumerate(range(1 + i * 3, n + 6, 12)):
            C.key_idx(c.body, "rotation_euler", 1, [(f, R(4) if j % 2 else R(-4))])
    hearts_up(Vector((1.6, -0.3, 3.1)), 1, n + 10, every=3, s=0.5, spread=1.5)
    cam((1.4, -4.2, 2.3), (1.55, -0.1, 1.7), 28, [(1, (1.4, -4.4, 2.3)), (n, (1.5, -3.8, 2.25))])


def s22_jedemflug(n):
    """Callback: the stewardess, arm in arm with Opa (pilot cap, rollator) in the aisle, both glowing; behind them the
    cabin cuddles. 'Bitte anschnallen. Und kuscheln!' – honk honk, wink."""
    E.cabin(front=False)
    o = pilot_opa((-0.45, -1.4, 0.0), rot_z=R(8))
    ecstasy(o, n=n, aura=False, pupils=1.6)
    s = stewardess((0.75, -1.3, 0.0), rot_z=R(-12))
    ecstasy(s, n=n, aura=False, pupils=1.7, chew=False)
    s.arm(1, [(1, (R(-60), 0, R(-45)))])
    s.lids_to([(1, 0.35)])
    s.lids = []
    C.key_idx(s.head, "rotation_euler", 1, [(1, R(-12))])
    d = du((DU_SEAT[0], DU_SEAT[1], 0.1), seated=True, rot_z=R(-30))
    ecstasy(d, n=n, aura=False)
    hug(d, 1, tight=40)
    nb = nachbar(rot_z=R(25))
    ecstasy(nb, n=n, aura=False, pupils=1.6)
    hug(nb, 1, tight=40)
    f_o5 = seg_f("O5")
    f_o6 = seg_f("O6")
    f_end = seg_f("END")
    speak(o, "O5")
    speak(o, "O6", 1.2)
    o.arm(0, [(1, (R(-50), 0, 0)), (f_o6, (R(-50), 0, 0)), (f_o6 + 4, (R(-160), 0, R(-22)))])
    honk(o, word_f("opa", 8.405) + 6, 3)
    o.arm(1, [(1, (R(-50), 0, 0)), (word_f("opa", 8.405) + 6, (R(-44), 0, R(4))), (f_end + 20, (R(-50), 0, 0))])
    wink(o, f_end + 4, hold=12)
    honk(o, f_end + 10, 2)
    for c, ph in ((s, 0), (o, 6)):
        bounce(c, 1 + ph, f_o5, 10, 0.05)
    hearts_up(Vector((0.2, -1.2, 3.3)), 1, n + 10, every=4, s=0.5, spread=1.8)
    C.confetti((0.0, -1.8, 4.0), n=70, f0=f_o6, f1=n + 10, seed=8, spread=2.6)
    cam((0.3, -6.4, 2.4), (0.3, -0.6, 1.9), 28, [(1, (0.3, -6.8, 2.45)), (f_end, (0.0, -5.2, 2.35)),
                                                (n, (-0.3, -4.0, 2.35))])
    tgt_moves([(1, (0.3, -0.6, 1.9)), (f_end, (0.0, -1.0, 2.0)), (n, (-0.4, -1.3, 2.2))])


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
        if ob.name.startswith(("glint", "hlobe", "heart", "pill", "beltsign", "btn", "cloud", "jetwin")) \
                and "hull" in ob.modifiers:
            ob.modifiers.remove(ob.modifiers["hull"])
    os.makedirs(out, exist_ok=True)
    if still:
        sc.frame_set(min(still, n))
        sc.render.filepath = os.path.join(out, f"{shot}_still_{still}.png")
        C.bpy.ops.render.render(write_still=True)
    else:
        C.render_shot(os.path.join(out, shot), 1, n)
