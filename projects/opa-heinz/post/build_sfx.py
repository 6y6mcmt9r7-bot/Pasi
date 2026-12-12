"""Real SFX for EP01: download licensed recordings (Freesound CC0, Mixkit Sound Effects Free License),
trim and normalise them into ep01-fuehrerschein/audio/sfx/<name>.wav (48 kHz mono) for post.py.
Downloads live in audio/assets/raw/ (git-ignored, re-fetched on demand). Credits: CREDITS.md."""
import os
import subprocess
import sys
import time

import numpy as np

SR = 48000
EP = sys.argv[1] if len(sys.argv) > 1 else "ep01-fuehrerschein"
RAW = os.path.join(EP, "audio/assets/raw")
OUT = os.path.join(EP, "audio/sfx")

MK = "https://assets.mixkit.co/active_storage/sfx/{id}/{id}.wav"
# name: (source, id, user-id for freesound preview, raw file, trim start, trim end, fade in, fade out)
SOURCES = {
    "sniff":    ("fs", 60384, None, "fs-60384_sniff.mp3", 0.70, 1.55, 0.02, 0.06),
    "sniff2":   ("fs", 60384, None, "fs-60384_sniff.mp3", 2.07, 2.45, 0.005, 0.05),
    "knock":    ("fs", 109199, None, "fs-109199_knock.mp3", 1.97, 3.11, 0.003, 0.05),
    "squeak":   ("fs", 235471, None, "fs-235471_squeak.mp3", 0.975, 1.28, 0.005, 0.03),
    "roll":     ("fs", 128969, None, "fs-128969_roll.mp3", 0.30, 1.15, 0.05, 0.12),
    "strike":   ("fs", 441856, None, "fs-441856_strike.mp3", 0.76, 3.6, 0.003, 0.4),
    "engine":   ("fs", 237374, None, "fs-237374_engine.mp3", 10.0, 40.0, 0.2, 0.2),
    "road":     ("fs", 535076, None, "fs-535076_highway.mp3", 20.0, 50.0, 0.2, 0.2),
    "heartbeat": ("fs", 22416, None, "fs-22416_heartbeat.mp3", 0.0, 2.6, 0.0, 0.5),
    "pop":      ("mk", 2358, None, "mk-2358_pop.wav", 0.0, None, 0.0, 0.03),
    "ding":     ("mk", 586, None, "mk-586_ding.wav", 0.0, None, 0.0, 0.1),
    "car_pass": ("mk", 1538, None, "mk-1538_car_pass.wav", 0.4, 3.0, 0.05, 0.3),
    "riser":    ("mk", 790, None, "mk-790_riser.wav", 0.0, None, 0.0, 0.02),
    "alarm":    ("mk", 946, None, "mk-946_alarm.wav", 0.0, None, 0.0, 0.1),
    "bloop":    ("mk", 2357, None, "mk-2357_bloop.wav", 0.0, None, 0.0, 0.03),
    "whoosh":   ("mk", 1490, None, "mk-1490_whoosh.wav", 0.0, None, 0.0, 0.1),
    "horn":     ("mk", 722, None, "mk-722_horn.wav", 0.0, None, 0.0, 0.2),
    "cheer":    ("mk", 531, None, "mk-531_cheer.wav", 0.15, None, 0.05, 0.4),
}


SOURCES_EP02 = {
    "sizzle":    ("fs", 353124, None, "fs-353124_sizzle.mp3", 2.0, 6.0, 0.2, 0.4),
    "breath":    ("fs", 163383, None, "fs-163383_breath.mp3", 0.0, None, 0.05, 0.2),
    "creak":     ("fs", 219499, None, "fs-219499_creak.mp3", 0.0, None, 0.0, 0.08),
    "drip":      ("fs", 221091, None, "fs-221091_drip.mp3", 0.0, None, 0.0, 0.02),
    "partyhorn": ("fs", 170583, None, "fs-170583_partyhorn.mp3", 0.0, None, 0.0, 0.1),
    "magic":     ("mk", 2350, None, "mk-2350_magic.wav", 0.0, None, 0.0, 0.2),
}
# EP02 also reuses these EP01 sounds (same recordings, same trims)
SHARED = ["pop", "ding", "bloop", "whoosh", "riser", "heartbeat", "cheer", "horn", "sniff2"]

SOURCES_EP03 = {
    "deflate":   ("fs", 82129, None, "fs-82129_deflate.mp3", 0.3, 2.6, 0.08, 0.25),
    "inhale":    ("fs", 252225, None, "fs-252225_inhale.mp3", 0.0, None, 0.02, 0.1),
    "laugh":     ("fs", 401214, None, "fs-401214_laugh.mp3", 0.8, 4.3, 0.05, 0.4),
    "sob":       ("fs", 643669, None, "fs-643669_sob.mp3", 0.3, 5.7, 0.05, 0.4),
    "splat":     ("fs", 719131, None, "fs-719131_splat.mp3", 0.0, None, 0.0, 0.05),
    "clink":     ("fs", 824251, None, "fs-824251_clink.mp3", 0.0, None, 0.0, 0.05),
    "blower":    ("fs", 332172, None, "fs-332172_blower.mp3", 0.0, 0.85, 0.0, 0.1),
    "creak":     SOURCES_EP02["creak"],
    "partyhorn": SOURCES_EP02["partyhorn"],
}
SHARED_EP03 = ["pop", "ding", "whoosh", "riser", "cheer", "horn", "bloop"]

SOURCES_EP04 = {
    "honk":     ("fs", 378902, None, "fs-378902_horn.mp3", 0.55, 1.45, 0.0, 0.08),
    "honk3":    ("fs", 700138, None, "fs-700138_horn3.mp3", 0.0, 1.05, 0.0, 0.08),
    "cash":     ("fs", 209578, None, "fs-209578_cash.mp3", 0.0, 1.2, 0.0, 0.15),
    "snore":    ("fs", 432997, None, "fs-432997_snore.mp3", 6.6, 9.0, 0.1, 0.3),
    "drill":    ("fs", 383447, None, "fs-383447_drill.mp3", 4.0, 4.9, 0.02, 0.1),
    "tick":     ("fs", 242008, None, "fs-242008_tick.mp3", 0.0, 5.0, 0.0, 0.2),
    "run":      ("fs", 365617, None, "fs-365617_run.mp3", 0.2, 3.0, 0.05, 0.2),
    "boxdrop":  ("fs", 465451, None, "fs-465451_boxdrop.mp3", 10.4, 11.2, 0.0, 0.1),
    "slurp":    ("fs", 28010, None, "fs-28010_slurp.mp3", 0.15, 0.9, 0.01, 0.08),
    "bag":      ("fs", 762402, None, "fs-762402_bag.mp3", 0.5, 1.8, 0.02, 0.1),
    "storeamb": ("fs", 452506, None, "fs-452506_storeamb.mp3", 30.0, 52.0, 0.5, 0.5),
    "coins":    ("fs", 469182, None, "fs-469182_coins.mp3", 1.1, 2.4, 0.0, 0.15),
    "paper":    ("fs", 320913, None, "fs-320913_paper.mp3", 0.0, 0.45, 0.0, 0.05),
    "heartbeat": SOURCES["heartbeat"],
    "magic":    SOURCES_EP02["magic"],
}
SHARED_EP04 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]

SOURCES_EP05 = {
    "gavel":    ("fs", 158699, None, "fs-158699_gavel.mp3", 5.22, 5.9, 0.0, 0.1),
    "gavel_b":  ("fs", 158699, None, "fs-158699_gavel.mp3", 8.84, 9.5, 0.0, 0.1),
    "gavel2":   ("fs", 798872, None, "fs-798872_gavel2.mp3", 4.03, 4.7, 0.0, 0.1),
    "flush":    ("fs", 39898, None, "fs-39898_flush.mp3", 0.0, None, 0.0, 0.15),
    "gasp":     ("fs", 264376, None, "fs-264376_gasp.mp3", 0.3, 2.2, 0.02, 0.3),
    "cuffs":    ("fs", 666604, None, "fs-666604_cuffs.mp3", 5.35, 6.3, 0.0, 0.1),
    "siren":    ("fs", 567939, None, "fs-567939_siren.mp3", 0.0, 1.6, 0.0, 0.2),
    "clang":    ("fs", 680841, None, "fs-680841_pipe.mp3", 0.45, 1.6, 0.0, 0.2),
    "clang2":   ("fs", 682736, None, "fs-682736_pipe2.mp3", 0.15, 1.1, 0.0, 0.2),
    "boom":     ("fs", 255111, None, "fs-255111_boom.mp3", 0.1, 3.0, 0.0, 0.6),
    "courtboo": ("fs", 675169, None, "fs-675169_courtboo.mp3", 0.3, 6.0, 0.05, 0.6),
    "pad":      ("fs", 702184, None, "fs-702184_pad.mp3", 2.0, 30.0, 0.5, 1.0),
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "tick":     SOURCES_EP04["tick"],
    "paper":    SOURCES_EP04["paper"],
    "run":      SOURCES_EP04["run"],
    "snore":    SOURCES_EP04["snore"],
    "creak":    SOURCES_EP02["creak"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP05 = ["pop", "ding", "whoosh", "riser", "bloop", "sniff", "sniff2"]

SOURCES_EP06 = {
    "chatter":  ("fs", 830449, None, "fs-830449_teeth.mp3", 10.0, 12.6, 0.02, 0.1),
    "drill":    ("fs", 728347, None, "fs-728347_drill.mp3", 1.6, 5.8, 0.15, 0.3),
    "whale":    ("fs", 171945, None, "fs-171945_whale2.mp3", 9.0, 13.5, 0.1, 0.6),
    "splash":   ("fs", 869973, None, "fs-869973_splash.mp3", 9.5, 11.5, 0.0, 0.4),
    "bite":     ("fs", 830093, None, "fs-830093_bite.mp3", 1.1, 1.55, 0.0, 0.05),
    "bite_b":   ("fs", 830093, None, "fs-830093_bite.mp3", 8.6, 9.1, 0.0, 0.05),
    "ouch":     ("fs", 628183, None, "fs-628183_ouch.mp3", 0.0, None, 0.0, 0.05),
    "ouch2":    ("fs", 877615, None, "fs-877615_ouch2.mp3", 0.2, 1.0, 0.0, 0.1),
    "slam":     ("fs", 724124, None, "fs-724124_slam.mp3", 0.0, None, 0.0, 0.2),
    "tools":    ("fs", 238650, None, "fs-238650_tools.mp3", 2.7, 4.0, 0.0, 0.3),
    "bubbles":  ("fs", 882270, None, "fs-882270_bubbles.mp3", 0.0, None, 0.05, 0.4),
    "candy":    ("fs", 734545, None, "fs-734545_candy.mp3", 4.5, 5.8, 0.02, 0.3),
    "psych":    ("fs", 718137, None, "fs-718137_psych.mp3", 0.0, None, 0.0, 0.0),
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "snore":    SOURCES_EP04["snore"],
    "slurp":    SOURCES_EP04["slurp"],
    "boom":     SOURCES_EP05["boom"],
    "clang":    SOURCES_EP05["clang"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP06 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]

SOURCES_EP07 = {
    "doorbell": ("fs", 786690, None, "fs-786690_doorbell.mp3", 0.12, 1.8, 0.0, 0.1),
    "paper":    ("fs", 382654, None, "fs-382654_paper.mp3", 0.0, 2.5, 0.0, 0.3),
    "stamp":    ("fs", 514486, None, "fs-514486_stamp.mp3", 0.0, 0.5, 0.0, 0.05),
    "creak":    ("fs", 778462, None, "fs-778462_creak.mp3", 0.0, None, 0.0, 0.1),
    "tick":     ("fs", 275802, None, "fs-275802_tick.mp3", 0.0, 2.0, 0.0, 0.05),
    "kaching":  ("fs", 542568, None, "fs-542568_kaching.mp3", 4.2, 5.4, 0.0, 0.15),
    "kiss":     ("fs", 557342, None, "fs-557342_kiss.mp3", 1.42, 1.92, 0.0, 0.05),
    "psych":    SOURCES_EP06["psych"],
    "slam":     SOURCES_EP06["slam"],
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "snore":    SOURCES_EP04["snore"],
    "boom":     SOURCES_EP05["boom"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP07 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]

SOURCES_EP08 = {
    "crunch":   ("fs", 362024, None, "fs-362024_crunch.mp3", 0.0, 1.6, 0.0, 0.15),
    "rustle":   ("fs", 538152, None, "fs-538152_rustle.mp3", 0.0, None, 0.0, 0.15),
    "laugh":    ("fs", 462251, None, "fs-462251_laugh.mp3", 0.0, 4.0, 0.0, 0.4),
    "typing":   ("fs", 489424, None, "fs-489424_typing.mp3", 0.0, 3.7, 0.02, 0.2),
    "water":    ("fs", 739415, None, "fs-739415_water.mp3", 3.3, 6.8, 0.1, 0.4),
    "birds":    ("fs", 475836, None, "fs-475836_birds.mp3", 0.2, 7.3, 0.3, 0.6),
    "reggae":   ("fs", 252040, None, "fs-252040_reggae.mp3", 0.0, None, 0.0, 0.0),
    "tick":     SOURCES_EP07["tick"],
    "slam":     SOURCES_EP06["slam"],
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "boom":     SOURCES_EP05["boom"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP08 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]

SOURCES_EP09 = {
    "organ":    ("fs", 257884, None, "fs-257884_organ.mp3", 0.0, 6.0, 0.3, 0.8),
    "bells":    ("fs", 34191, None, "fs-34191_bells.mp3", 0.0, 5.0, 0.05, 1.0),
    "sniff":    ("fs", 403773, None, "fs-403773_sniff.mp3", 0.45, 1.78, 0.0, 0.05),
    "gasp":     ("fs", 264376, None, "fs-264376_gasp.mp3", 0.0, 2.5, 0.0, 0.4),
    "murmur":   ("fs", 654533, None, "fs-654533_murmur.mp3", 1.0, 8.0, 0.3, 0.5),
    "splat":    ("fs", 719131, None, "fs-719131_splat.mp3", 0.0, None, 0.0, 0.05),
    "partyhorn": ("fs", 379617, None, "fs-379617_partyhorn.mp3", 0.45, 2.0, 0.0, 0.1),
    "unroll":   ("fs", 710764, None, "fs-710764_unroll.mp3", 0.0, 1.8, 0.0, 0.1),
    "tick":     SOURCES_EP07["tick"],
    "snore":    SOURCES_EP04["snore"],
    "slam":     SOURCES_EP06["slam"],
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "boom":     SOURCES_EP05["boom"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP09 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]


SOURCES_EP10 = {
    "clink":    ("fs", 850373, None, "fs-850373_clink.mp3", 1.1, 1.9, 0.0, 0.1),
    "hiccup":   ("fs", 338196, None, "fs-338196_hiccup.mp3", 0.3, 0.9, 0.0, 0.05),
    "drone":    ("fs", 845551, None, "fs-845551_drone.mp3", 0.0, 26.4, 0.5, 1.0),
    "beep":     ("fs", 882941, None, "fs-882941_beep.mp3", 0.0, 2.5, 0.0, 0.05),
    "creeper":  ("fs", 653110, None, "fs-653110_bumproll.mp3", 2.1, 4.1, 0.03, 0.4),
    "carroll":  ("fs", 727643, None, "fs-727643_roll.mp3", 0.0, 3.2, 0.2, 0.4),
    "accordion": ("fs", 813189, None, "fs-813189_happyacc.mp3", 0.0, 16.38, 0.0, 0.0),
    "accloop":  ("fs", 654167, None, "fs-654167_accordion.mp3", 0.0, 40.0, 0.0, 0.0),
    "gasp":     SOURCES_EP09["gasp"],
    "partyhorn": SOURCES_EP09["partyhorn"],
    "tick":     SOURCES_EP07["tick"],
    "slam":     SOURCES_EP06["slam"],
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "boom":     SOURCES_EP05["boom"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP10 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]


SOURCES_EP11 = {
    "saloon":   ("fs", 428149, None, "fs-428149_saloon.mp3", 0.0, 22.1, 0.0, 0.0),
    "rag":      ("fs", 520931, None, "fs-520931_rag.mp3", 0.0, 34.5, 0.0, 0.0),
    "ratchet":  ("fs", 459463, None, "fs-459463_ratchet.mp3", 0.0, 3.0, 0.0, 0.2),
    "pump":     ("fs", 378359, None, "fs-378359_pump.mp3", 6.3, 9.0, 0.02, 0.1),
    "skid":     ("fs", 76805, None, "fs-76805_skid.mp3", 2.6, 4.2, 0.01, 0.3),
    "whistle":  ("fs", 538422, None, "fs-538422_whistle.mp3", 0.0, None, 0.0, 0.05),
    "smallcheer": ("fs", 264377, None, "fs-264377_smallcheer.mp3", 0.0, 6.0, 0.1, 0.8),
    "kart":     ("fs", 189622, None, "fs-189622_kart.mp3", 20.0, 24.0, 0.2, 0.4),
    "drone":    SOURCES_EP10["drone"],
    "beep":     SOURCES_EP10["beep"],
    "gasp":     SOURCES_EP09["gasp"],
    "tick":     SOURCES_EP07["tick"],
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "boom":     SOURCES_EP05["boom"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP11 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]


SOURCES_EP12 = {
    "clipper":  ("fs", 546372, None, "fs-546372_clipper.mp3", 1.0, 7.0, 0.05, 0.2),
    "scissors": ("fs", 390241, None, "fs-390241_scissors.mp3", 0.0, 1.37, 0.0, 0.05),
    "dryer":    ("fs", 262455, None, "fs-262455_dryer.mp3", 5.0, 15.0, 0.3, 0.5),
    "groove":   ("fs", 513957, None, "fs-513957_groove.mp3", 0.0, None, 0.0, 0.0),
    "psych":    SOURCES_EP06["psych"],
    "drone":    SOURCES_EP10["drone"],
    "gasp":     SOURCES_EP09["gasp"],
    "tick":     SOURCES_EP07["tick"],
    "smallcheer": SOURCES_EP11["smallcheer"],
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "snore":    SOURCES_EP04["snore"],
    "boom":     SOURCES_EP05["boom"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP12 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]


SOURCES_EP13 = {
    "cabin":    ("fs", 456092, None, "fs-456092_cabin.mp3", 10.0, 40.0, 0.3, 0.5),
    "chime":    ("fs", 457922, None, "fs-457922_chime.mp3", 0.0, None, 0.0, 0.1),
    "intercom": ("fs", 264995, None, "fs-264995_intercom.mp3", 0.0, 1.77, 0.0, 0.05),
    "flush":    ("fs", 420446, None, "fs-420446_flush.mp3", 0.6, 5.5, 0.05, 0.4),
    "kiss":     ("fs", 722770, None, "fs-722770_kiss.mp3", 0.0, None, 0.0, 0.05),
    "tropic":   ("fs", 573973, None, "fs-573973_tropic.mp3", 0.0, None, 0.0, 0.0),
    "edm":      ("fs", 593792, None, "fs-593792_edm.mp3", 0.0, None, 0.0, 0.0),
    "drone":    SOURCES_EP10["drone"],
    "gasp":     SOURCES_EP09["gasp"],
    "tick":     SOURCES_EP07["tick"],
    "smallcheer": SOURCES_EP11["smallcheer"],
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "boom":     SOURCES_EP05["boom"],
    "slam":     SOURCES_EP06["slam"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP13 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]


SOURCES_EP14 = {
    "poolamb":  ("fs", 242959, None, "fs-242959_poolamb.mp3", 2.0, 60.0, 0.3, 0.5),
    "splash":   ("fs", 547521, None, "fs-547521_splash.mp3", 0.0, None, 0.0, 0.1),
    "bigsplash": ("fs", 260131, None, "fs-260131_cannonball.mp3", 0.95, 5.0, 0.01, 1.2),
    "whistle":  ("fs", 538422, None, "fs-538422_whistle.mp3", 0.0, None, 0.0, 0.05),
    "boing":    ("fs", 277291, None, "fs-277291_boing.mp3", 0.0, 1.3, 0.0, 0.4),
    "bossa":    ("fs", 883494, None, "fs-883494_bossa.mp3", 0.0, None, 0.0, 0.0),
    "beach":    ("fs", 607304, None, "fs-607304_beach.mp3", 0.0, None, 0.0, 0.0),
    "sniff":    SOURCES["sniff"],
    "kiss":     SOURCES_EP13["kiss"],
    "drone":    SOURCES_EP10["drone"],
    "gasp":     SOURCES_EP09["gasp"],
    "tick":     SOURCES_EP07["tick"],
    "smallcheer": SOURCES_EP11["smallcheer"],
    "honk":     SOURCES_EP04["honk"],
    "honk3":    SOURCES_EP04["honk3"],
    "boom":     SOURCES_EP05["boom"],
    "magic":    SOURCES_EP02["magic"],
    "heartbeat": SOURCES["heartbeat"],
}
SHARED_EP14 = ["pop", "ding", "whoosh", "riser", "bloop", "cheer"]


def fetch(src, sid, fn):
    path = os.path.join(RAW, fn)
    if os.path.exists(path):
        return path
    for other in ("ep01-fuehrerschein", "ep02-elternabend", "ep03-familienfeier", "ep04-ikea", "ep05-gericht",
                  "ep06-zahnarzt", "ep07-steuer", "ep08-bewerbung", "ep09-hochzeit", "ep10-tuev", "ep11-altersheim", "ep12-friseur", "ep13-flugzeug"):
        shared = os.path.join(os.path.dirname(os.path.abspath(EP)), other, "audio/assets/raw", fn)
        if os.path.exists(shared):
            return shared
    os.makedirs(RAW, exist_ok=True)
    if src == "mk":
        url = MK.format(id=sid)
    else:  # resolve the preview url from the sound page
        page = subprocess.run(["curl", "-s", "-L", "-m", "30", f"https://freesound.org/s/{sid}/"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        import re
        url = re.search(r"https://cdn\.freesound\.org/previews/\d+/%d_\d+-hq\.mp3" % sid, page).group(0)
    subprocess.run(["curl", "-s", "-L", "-m", "120", "-o", path, url], check=True)
    time.sleep(1)
    return path


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def main():
    import wave
    os.makedirs(OUT, exist_ok=True)
    table = SOURCES
    if "ep02" in EP:
        table = dict(SOURCES_EP02)
        table.update({k: SOURCES[k] for k in SHARED})
    elif "ep03" in EP:
        table = dict(SOURCES_EP03)
        table.update({k: SOURCES[k] for k in SHARED_EP03})
    elif "ep04" in EP:
        table = dict(SOURCES_EP04)
        table.update({k: SOURCES[k] for k in SHARED_EP04})
    elif "ep05" in EP:
        table = dict(SOURCES_EP05)
        table.update({k: SOURCES[k] for k in SHARED_EP05})
    elif "ep14" in EP:
        table = dict(SOURCES_EP14)
        table.update({k: SOURCES[k] for k in SHARED_EP14})
    elif "ep13" in EP:
        table = dict(SOURCES_EP13)
        table.update({k: SOURCES[k] for k in SHARED_EP13})
    elif "ep12" in EP:
        table = dict(SOURCES_EP12)
        table.update({k: SOURCES[k] for k in SHARED_EP12})
    elif "ep11" in EP:
        table = dict(SOURCES_EP11)
        table.update({k: SOURCES[k] for k in SHARED_EP11})
    elif "ep10" in EP:
        table = dict(SOURCES_EP10)
        table.update({k: SOURCES[k] for k in SHARED_EP10})
    elif "ep09" in EP:
        table = dict(SOURCES_EP09)
        table.update({k: SOURCES[k] for k in SHARED_EP09})
    elif "ep08" in EP:
        table = dict(SOURCES_EP08)
        table.update({k: SOURCES[k] for k in SHARED_EP08})
    elif "ep07" in EP:
        table = dict(SOURCES_EP07)
        table.update({k: SOURCES[k] for k in SHARED_EP07})
    elif "ep06" in EP:
        table = dict(SOURCES_EP06)
        table.update({k: SOURCES[k] for k in SHARED_EP06})
    for name, (src, sid, _, fn, a, b, fi, fo) in table.items():
        x = load(fetch(src, sid, fn))
        x = x[int(a * SR): int(b * SR) if b else None]
        x = x - np.mean(x)
        if fi:
            n = int(fi * SR); x[:n] *= np.linspace(0, 1, n)
        if fo:
            n = int(fo * SR); x[-n:] *= np.linspace(1, 0, n)
        x = x / max(1e-6, np.max(np.abs(x))) * 0.89  # peak -1 dBFS; levels are set in post.py
        with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((x * 32767).astype(np.int16).tobytes())
        print(f"{name:9s} {len(x) / SR:5.2f}s  <- {fn}")


if __name__ == "__main__":
    main()
