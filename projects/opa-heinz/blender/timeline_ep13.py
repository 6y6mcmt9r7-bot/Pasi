"""Edit timeline for EP13 'Wenn du auf Ecstasy bist und ins Flugzeug musst'. Same layout rules as timeline_ep12.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py). The long gap after N10 ('Du streichelst den Notausgang.') holds the suspense beat (du's
hand on the red emergency lever), 'Nicht! Den! Hebel!' is three punches.
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.03, 1.96, 0.15),     # Du hast mit Opa Heinz Ecstasy genommen.
    ("N2", "narrator", 2.17, 3.58, 0.15),     # Du liebst einfach alles.
    ("N3", "narrator", 3.72, 5.27, 0.10),     # Und heute fliegst du nach Mallorca.
    ("N4", "narrator", 5.45, 6.79, 0.15),     # Du musst normal wirken.
    ("N5", "narrator", 7.00, 7.47, 0.25),     # Easy.
    ("S1", "stewardess", 0.03, 1.44, 0.15),   # Willkommen an Bord!
    ("N6", "narrator", 7.73, 8.61, 0.10),     # Du umarmst sie.
    ("N7", "narrator", 8.86, 10.09, 0.20),    # Neun Sekunden lang.
    ("S2", "stewardess", 1.94, 3.20, 0.20),   # Bitte hinsetzen.
    ("N8", "narrator", 10.33, 12.18, 0.20),   # Du massierst deinem Sitznachbarn den Nacken.
    ("N9", "narrator", 12.38, 14.12, 0.20),   # Opa ist seit einer Stunde auf Klo.
    ("S3", "stewardess", 3.48, 5.07, 0.20),   # Und bitte nichts anfassen.
    ("N10", "narrator", 14.35, 16.00, 0.80),  # Du streichelst den Notausgang.   (hand on the lever)
    ("S4", "stewardess", 5.25, 5.87, 0.10),   # Nicht!
    ("S5", "stewardess", 6.17, 6.68, 0.10),   # Den!
    ("S6", "stewardess", 6.92, 7.58, 0.30),   # Hebel!
    ("N11", "narrator", 16.23, 17.64, 0.05),  # Du schreibst Opa Heinz.
    ("N12", "narrator", 17.81, 18.57, 0.20),  # Heinz regelt.
    ("N13", "narrator", 18.77, 20.26, 0.15),  # Plötzlich knackt der Lautsprecher.
    ("O1", "opa", 0.03, 1.36, 0.25),          # Hier spricht Ihr Kapitän.
    ("N14", "narrator", 20.46, 21.32, 0.05),  # Opa Heinz.
    ("N15", "narrator", 21.49, 22.20, 0.20),  # Im Cockpit.
    ("S7", "stewardess", 7.81, 9.60, 0.15),   # Sie sind doch über achtzig!
    ("O2", "opa", 1.80, 2.86, 0.15),          # Ich bin der Pilot.
    ("O3", "opa", 3.16, 5.19, 0.25),          # Seit 1971.
    ("S8", "stewardess", 9.82, 11.09, 0.30),  # Und wer fliegt gerade?
    ("O4", "opa", 5.56, 6.61, 0.35),          # Der Autopilot.
    ("N16", "narrator", 22.40, 23.60, 0.15),  # Zwei Stunden später.
    ("S10", "stewardess", 12.19, 13.90, 0.20),  # Alles ist so schön.
    ("N17", "narrator", 23.77, 26.80, 0.15),  # Und die Stewardess kuschelt jetzt auf jedem Flug mit Opa Heinz.
    ("O5", "opa", 6.91, 7.81, 0.10),          # Bitte anschnallen.
    ("O6", "opa", 8.11, 9.00, 0.00),          # Und kuscheln!
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("s01_pille", ["N1"]),
    ("s02_liebe", ["N2"]),
    ("s03_flugzeug", ["N3"]),
    ("s04_normal", ["N4", "N5"]),
    ("s05_willkommen", ["S1"]),
    ("s06_umarmen", ["N6", "N7"]),
    ("s07_hinsetzen", ["S2"]),
    ("s08_nacken", ["N8"]),
    ("s09_klo", ["N9"]),
    ("s10_anfassen", ["S3"]),
    ("s11_notausgang", ["N10"]),
    ("s12_hebel", ["S4", "S5", "S6"]),
    ("s13_chat", ["N11"]),
    ("s14_regelt", ["N12"]),
    ("s15_lautsprecher", ["N13", "O1"]),
    ("s16_cockpit", ["N14", "N15"]),
    ("s17_achtzig", ["S7"]),
    ("s18_pilot", ["O2", "O3"]),
    ("s19_werfliegt", ["S8"]),
    ("s20_autopilot", ["O4"]),
    ("s21_kuscheln", ["N16", "S10"]),
    ("s22_jedemflug", ["N17", "O5", "O6", "END"]),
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
