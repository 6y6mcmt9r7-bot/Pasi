"""Edit timeline for EP10 'Wenn du auf 3 Promille bist und zum TÜV musst'. Same layout rules as timeline_ep09.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py from the takes' pauses). Longer gaps after N9 and P3 hold the suspense beats
(the needle climbing, the stamp hovering).
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.00, 2.92, 0.15),     # Du hast mit Opa Heinz den ganzen Morgen Eierlikör getrunken.
    ("N2", "narrator", 3.13, 3.82, 0.15),     # Drei Promille.
    ("N3", "narrator", 4.02, 4.94, 0.10),     # Und heute ist TÜV.
    ("N4", "narrator", 5.09, 6.96, 0.15),     # Fahren geht nicht. Also schiebst du.
    ("N5", "narrator", 7.16, 8.44, 0.15),     # Du musst normal wirken.
    ("N6", "narrator", 8.65, 9.18, 0.25),     # Easy.
    ("P1", "pruefer", 0.03, 2.02, 0.15),      # So. Abgasuntersuchung.
    ("N7", "narrator", 9.37, 10.95, 0.10),    # Er hält das Messgerät an den Auspuff.
    ("N8", "narrator", 11.10, 12.43, 0.15),   # Du stehst direkt daneben.
    ("N9", "narrator", 12.66, 13.94, 0.80),   # Und atmest aus.   (needle climbs)
    ("P2", "pruefer", 2.34, 5.21, 0.20),      # Drei Promille?! Ihr Auto ist betrunken!
    ("P3", "pruefer", 5.59, 6.41, 0.70),      # Durchgefallen!   (stamp hovers)
    ("N10", "narrator", 14.17, 15.49, 0.05),  # Du schreibst Opa Heinz.
    ("N11", "narrator", 15.66, 16.36, 0.20),  # Heinz regelt.
    ("N12", "narrator", 16.51, 18.15, 0.05),  # Plötzlich rollt was unterm Auto raus.
    ("N13", "narrator", 18.30, 19.07, 0.05),  # Opa Heinz.
    ("N14", "narrator", 19.20, 20.12, 0.20),  # Auf dem Rollbrett.
    ("P4", "pruefer", 6.85, 7.73, 0.15),      # Und wer sind Sie?
    ("O1", "opa", 0.03, 1.36, 0.10),          # Ich bin der Mechaniker.
    ("O2", "opa", 1.67, 3.89, 0.20),          # Seit 1971.
    ("O3", "opa", 4.22, 4.97, 0.20),          # Eierlikör?
    ("P5", "pruefer", 8.28, 10.18, 0.25),     # Na gut. ... Einen.
    ("N15", "narrator", 20.27, 21.37, 0.05),  # Zwei Stunden später.
    ("N16", "narrator", 21.53, 22.71, 0.20),  # Das Auto hat Plakette.
    ("N17", "narrator", 22.87, 25.91, 0.00),  # Und der Prüfer trinkt jetzt jeden Morgen mit Opa Heinz Eierlikör.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("s01_prost", ["N1"]),
    ("s02_promille", ["N2"]),
    ("s03_tuev", ["N3"]),
    ("s04_schieben", ["N4"]),
    ("s05_normal", ["N5", "N6"]),
    ("s06_abgas", ["P1"]),
    ("s07_messgeraet", ["N7"]),
    ("s08_daneben", ["N8"]),
    ("s09_nadel", ["N9"]),
    ("s10_betrunken", ["P2"]),
    ("s11_stempel", ["P3"]),
    ("s12_chat", ["N10"]),
    ("s13_regelt", ["N11"]),
    ("s14_rollbrett", ["N12", "N13", "N14"]),
    ("s15_wer", ["P4"]),
    ("s16_mechaniker", ["O1", "O2"]),
    ("s17_eierlikoer", ["O3"]),
    ("s18_nagut", ["P5"]),
    ("s19_plakette", ["N15", "N16"]),
    ("s20_morgen", ["N17", "END"]),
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
