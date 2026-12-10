"""Edit timeline for EP12 'Wenn du auf LSD bist und zum Friseur musst'. Same layout rules as timeline_ep11.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py). Longer gaps after N9 ('Die Maschine kommt näher.') and F4 ('Ups.') hold the suspense
beats (the clipper creeping towards du's head, the bald stripe).
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.03, 2.20, 0.15),     # Du hast mit Opa Heinz LSD genommen.
    ("N2", "narrator", 2.50, 3.66, 0.15),     # Die Wände atmen.
    ("N3", "narrator", 3.93, 5.52, 0.10),     # Und heute hast du einen Friseurtermin.
    ("N4", "narrator", 5.60, 6.87, 0.15),     # Du musst normal wirken.
    ("N5", "narrator", 7.10, 7.57, 0.25),     # Easy.
    ("F1", "friseur", 0.03, 0.89, 0.10),      # Hallo Schatz!
    ("F1b", "friseur", 1.14, 2.09, 0.20),     # Was machen wir heute?
    ("N6", "narrator", 7.77, 9.25, 0.25),     # Du bestellst einmal Regenbogen.
    ("N7", "narrator", 9.38, 10.99, 0.20),    # Opa schläft unter der Trockenhaube.
    ("F2", "friseur", 2.46, 4.09, 0.20),      # Ganz still sitzen bleiben, ja?
    ("N8", "narrator", 11.22, 12.95, 0.20),   # Deine Haare fangen an zu tanzen.
    ("N9", "narrator", 13.22, 14.50, 0.80),   # Die Maschine kommt näher.   (clipper creeps)
    ("F3", "friseur", 4.44, 5.15, 0.15),      # Halt still!
    ("F4", "friseur", 5.62, 6.86, 0.45),      # Ups. (+ nervous laugh)
    ("F5", "friseur", 6.94, 7.89, 0.20),      # Das wollte ich so.
    ("N10", "narrator", 14.73, 15.89, 0.05),  # Du schreibst Opa Heinz.
    ("N11", "narrator", 16.04, 16.84, 0.20),  # Heinz regelt.
    ("N12", "narrator", 17.03, 18.53, 0.05),  # Plötzlich geht die Trockenhaube hoch.
    ("N13", "narrator", 18.69, 19.49, 0.05),  # Opa Heinz.
    ("N14", "narrator", 19.63, 20.68, 0.20),  # Mit Lockenwicklern.
    ("F6", "friseur", 8.33, 9.53, 0.15),      # Und wer sind Sie?
    ("O1", "opa", 0.03, 1.75, 0.10),          # Ich bin der Friseurmeister.
    ("O2", "opa", 2.07, 4.24, 0.25),          # Seit 1971.
    ("N15", "narrator", 20.84, 21.96, 0.15),  # Drei Minuten später.
    ("F7", "friseur", 9.95, 11.18, 0.15),     # Ein Irokese.
    ("F8", "friseur", 11.53, 12.70, 0.25),    # Das ist Kunst.
    ("N16", "narrator", 22.14, 24.07, 0.15),  # Und jetzt trägt der Friseur auch Regenbogen.
    ("O3", "opa", 4.51, 6.44, 0.00),          # Waschen, schneiden, hupen!
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("s01_lsd", ["N1"]),
    ("s02_waende", ["N2"]),
    ("s03_salon", ["N3"]),
    ("s04_normal", ["N4", "N5"]),
    ("s05_hallo", ["F1", "F1b"]),
    ("s06_regenbogen", ["N6"]),
    ("s07_haube", ["N7"]),
    ("s08_still", ["F2"]),
    ("s09_tanzen", ["N8"]),
    ("s10_naeher", ["N9"]),
    ("s11_halt", ["F3"]),
    ("s12_ups", ["F4"]),
    ("s13_wollte", ["F5"]),
    ("s14_chat", ["N10"]),
    ("s15_regelt", ["N11"]),
    ("s16_haube", ["N12", "N13", "N14"]),
    ("s17_wer", ["F6"]),
    ("s18_meister", ["O1", "O2"]),
    ("s19_irokese", ["N15", "F7", "F8"]),
    ("s20_regenbogen", ["N16", "O3", "END"]),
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
