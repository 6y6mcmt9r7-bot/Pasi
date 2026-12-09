"""Edit timeline for EP11 'Wenn du auf Speed bist und ins Altersheim musst'. Same layout rules as timeline_ep10.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py). Longer gaps after N8 and H4 hold the suspense beats (the needle spinning, the finger
hovering over the NOTRUF button).
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.00, 1.84, 0.10),     # Du hast mit Opa Heinz Speed genommen.
    ("N2", "narrator", 1.92, 2.92, 0.15),     # Zweihundert Puls.
    ("N3", "narrator", 3.06, 5.29, 0.10),     # Und heute ist Seniorennachmittag im Altersheim.
    ("N4", "narrator", 5.33, 6.55, 0.15),     # Du musst normal wirken.
    ("N5", "narrator", 6.73, 7.25, 0.25),     # Easy.
    ("H1", "heimleiterin", 0.03, 3.16, 0.15), # Wir machen jetzt Sitzgymnastik. Ganz langsam.
    ("N6", "narrator", 7.43, 8.88, 0.20),     # Du machst dreihundert Hampelmänner.
    ("H2", "heimleiterin", 3.71, 5.02, 0.15), # Zeit fürs Blutdruckmessen.
    ("N7", "narrator", 9.05, 9.73, 0.25),     # Sie pumpt.
    ("N8", "narrator", 9.92, 11.10, 0.80),    # Die Nadel dreht durch.   (the needle spins)
    ("H3", "heimleiterin", 5.26, 6.73, 0.15), # Zweihundertachtzig?!
    ("H4", "heimleiterin", 6.93, 8.25, 0.70), # Ich rufe den Notarzt!   (finger hovers)
    ("N9", "narrator", 11.28, 12.43, 0.05),   # Du schreibst Opa Heinz.
    ("N10", "narrator", 12.61, 13.42, 0.20),  # Heinz regelt.
    ("N11", "narrator", 13.60, 15.35, 0.05),  # Plötzlich rast der Treppenlift runter.
    ("N12", "narrator", 15.53, 16.37, 0.05),  # Opa Heinz.
    ("N13", "narrator", 16.50, 17.57, 0.20),  # Mit Vollgas.
    ("H5", "heimleiterin", 8.61, 9.65, 0.15), # Und wer sind Sie?
    ("O1", "opa", 0.03, 1.12, 0.10),          # Ich wohne hier.
    ("O2", "opa", 1.43, 3.61, 0.20),          # Seit 1971.
    ("O3", "opa", 3.85, 5.21, 0.20),          # Rollator-Rennen!
    ("H6", "heimleiterin", 10.57, 12.15, 0.25),  # Na gut. Eine Runde.
    ("N14", "narrator", 17.74, 18.72, 0.05),  # Drei Runden später.
    ("N15", "narrator", 18.89, 20.10, 0.20),  # Die Heimleiterin hat gewonnen.
    ("N16", "narrator", 20.24, 23.15, 0.00),  # Und jetzt fährt sie jeden Mittwoch mit Opa Heinz Rollator-Rennen.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("s01_speed", ["N1"]),
    ("s02_puls", ["N2"]),
    ("s03_saal", ["N3"]),
    ("s04_normal", ["N4", "N5"]),
    ("s05_gym", ["H1"]),
    ("s06_hampel", ["N6"]),
    ("s07_blutdruck", ["H2"]),
    ("s08_pumpt", ["N7"]),
    ("s09_nadel", ["N8"]),
    ("s10_280", ["H3"]),
    ("s11_notruf", ["H4"]),
    ("s12_chat", ["N9"]),
    ("s13_regelt", ["N10"]),
    ("s14_treppenlift", ["N11", "N12", "N13"]),
    ("s15_wer", ["H5"]),
    ("s16_wohne", ["O1", "O2"]),
    ("s17_rennen", ["O3"]),
    ("s18_nagut", ["H6"]),
    ("s19_ziel", ["N14", "N15"]),
    ("s20_mittwoch", ["N16", "END"]),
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
