"""Edit timeline for EP06 'Wenn du auf LSD bist und zum Zahnarzt musst'. Same layout rules as timeline_ep05.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py from the takes' pauses).
"""
FPS = 24

SEGMENTS = [   # v2: EP01 style (Opa from the first line, 'normal wirken', chat, Opa punchline, rave callback)
    ("N1", "narrator", 0.00, 2.72, 0.10),    # Du warst die ganze Nacht mit Opa Heinz auf einem Rave.
    ("N2", "narrator", 2.84, 4.55, 0.10),    # Und heute hast du einen Zahnarzttermin.
    ("N3", "narrator", 4.80, 6.30, 0.10),    # Du bist noch voll auf LSD.
    ("N4", "narrator", 6.40, 7.80, 0.15),    # Du musst normal wirken.
    ("N5", "narrator", 7.95, 8.55, 0.20),    # Easy.
    ("N6", "narrator", 8.70, 10.12, 0.10),   # Du gibst dem Zahnarzt die Hand.
    ("N7", "narrator", 10.33, 11.00, 0.25),  # Allen acht.
    ("Z1", "zahnarzt", 0.00, 2.40, 0.15),    # Einmal ganz weit aufmachen!
    ("N8", "narrator", 11.17, 12.16, 0.05),  # Du machst den Mund auf.
    ("N9", "narrator", 12.27, 13.58, 0.20),  # Ein Regenbogen kommt raus.
    ("Z2", "zahnarzt", 2.76, 4.70, 0.20),    # Das ist kein Karies.
    ("N10", "narrator", 13.72, 15.10, 0.05), # Du schreibst Opa Heinz.
    ("N11", "narrator", 15.22, 16.00, 0.20), # Heinz regelt.
    ("N12", "narrator", 16.12, 17.38, 0.05), # Plötzlich geht die Tür auf.
    ("N13", "narrator", 17.53, 18.28, 0.05), # Opa Heinz.
    ("N14", "narrator", 18.43, 19.04, 0.20), # Im Kittel.
    ("Z3", "zahnarzt", 5.06, 6.42, 0.15),    # Und wer sind Sie?
    ("O1", "opa", 0.00, 1.57, 0.10),         # Ich bin der Oberarzt.
    ("O2", "opa", 1.74, 3.93, 0.20),         # Seit 1971.
    ("Z4", "zahnarzt", 6.77, 8.42, 0.15),    # Haben Sie überhaupt Zähne?
    ("O3", "opa", 4.23, 4.58, 0.10),         # Hier.
    ("O4", "opa", 4.79, 5.56, 0.30),         # Zwei Paar.
    ("N15", "narrator", 19.17, 20.64, 0.15), # Glückwunsch. Keine Löcher.
    ("N16", "narrator", 20.72, 23.80, 0.00), # Und dein Zahnarzt geht jetzt jeden Dienstag mit Opa Heinz raven.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("s01_rave", ["N1"]),
    ("s02_morgen", ["N2"]),
    ("s03_lsd", ["N3"]),
    ("s04_normal", ["N4", "N5"]),
    ("s05_hand", ["N6"]),
    ("s06_acht", ["N7"]),
    ("s07_auf", ["Z1"]),
    ("s08_regenbogen", ["N8", "N9"]),
    ("s09_karies", ["Z2"]),
    ("s10_chat", ["N10"]),
    ("s11_regelt", ["N11"]),
    ("s12_tuer", ["N12", "N13", "N14"]),
    ("s13_wer", ["Z3"]),
    ("s14_oberarzt", ["O1", "O2"]),
    ("s15_zaehne", ["Z4"]),
    ("s16_zweipaar", ["O3", "O4"]),
    ("s17_gluck", ["N15"]),
    ("s18_rave", ["N16", "END"]),
]


def layout():
    t = 0.0
    out = {}
    for sid, src, a, b, gap in SEGMENTS:
        d = b - a
        out[sid] = dict(src=src, src_start=a, src_end=b, start=t, end=t + d)
        t += d + gap
    return out, t


def shot_ranges():
    segs, total = layout()
    res = []
    for i, (shot, ids) in enumerate(SHOTS):
        start = segs[ids[0]]["start"]
        end = segs[SHOTS[i + 1][1][0]]["start"] if i + 1 < len(SHOTS) else total
        frames = int(round((end - start) * FPS)) + 1
        res.append(dict(shot=shot, segs=ids, start=start, end=end, frames=frames))
    return res, total


if __name__ == "__main__":
    r, total = shot_ranges()
    for x in r:
        print(f"{x['shot']:20s} {x['start']:6.2f}-{x['end']:6.2f}  {x['frames']:3d} fr")
    print("total", round(total, 2), "s", sum(x['frames'] for x in r), "frames")
