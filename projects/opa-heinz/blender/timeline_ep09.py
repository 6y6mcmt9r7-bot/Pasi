"""Edit timeline for EP09 'Wenn du auf Koks bist und auf eine Hochzeit musst'. Same layout rules as timeline_ep08.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py from the takes' pauses).
"""
FPS = 24

SEGMENTS = [   # EP01 style (Opa from the first line, 'normal wirken', chat, Opa punchline, Polonaise callback)
    ("N1", "narrator", 0.00, 2.88, 0.10),     # Du warst die ganze Nacht mit Opa Heinz auf dem Junggesellenabschied.
    ("N2", "narrator", 3.05, 4.27, 0.10),     # Und heute ist die Hochzeit.
    ("N3", "narrator", 4.56, 5.74, 0.10),     # Du bist noch voll auf Koks.
    ("N4", "narrator", 5.99, 7.18, 0.15),     # Du musst normal wirken.
    ("N5", "narrator", 7.45, 7.95, 0.20),     # Easy.
    ("N6", "narrator", 8.25, 9.12, 0.10),     # Du bist Trauzeuge.
    ("N7", "narrator", 9.30, 10.13, 0.05),    # Du hältst eine Rede.
    ("N8", "narrator", 10.28, 11.37, 0.20),   # Vierzig Minuten lang.
    ("P1", "pfarrer", 0.19, 3.34, 0.15),      # Wenn jemand Einwände hat, spreche er jetzt.
    ("N9", "narrator", 11.61, 12.27, 0.05),   # Du stehst auf.
    ("N10", "narrator", 12.45, 13.76, 0.20),  # Du hast siebzehn Einwände.
    ("P2", "pfarrer", 3.70, 5.19, 0.20),      # Das ist eine Hochzeit!
    ("N11", "narrator", 13.94, 14.95, 0.05),  # Du schreibst Opa Heinz.
    ("N12", "narrator", 15.16, 15.82, 0.20),  # Heinz regelt.
    ("N13", "narrator", 16.01, 17.61, 0.05),  # Plötzlich wackelt die Hochzeitstorte.
    ("N14", "narrator", 17.84, 18.53, 0.05),  # Opa Heinz.
    ("N15", "narrator", 18.70, 19.28, 0.20),  # Mit Fliege.
    ("P3", "pfarrer", 5.56, 6.56, 0.15),      # Und wer sind Sie?
    ("O1", "opa", 0.00, 1.52, 0.10),          # Ich bin der DJ.
    ("O2", "opa", 1.77, 4.04, 0.20),          # Seit 1971.
    ("P4", "pfarrer", 6.89, 8.17, 0.15),      # Und was machen wir jetzt?
    ("O3", "opa", 4.45, 5.56, 0.10),          # Polonaise.
    ("O4", "opa", 5.88, 6.38, 0.30),          # Alle!
    ("N16", "narrator", 19.51, 21.77, 0.15),  # Glückwunsch. Beste Hochzeit aller Zeiten.
    ("N17", "narrator", 21.93, 24.88, 0.00),  # Und der Pfarrer macht jetzt jeden Samstag mit Opa Heinz Polonaise.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("s01_jga", ["N1"]),
    ("s02_kirche", ["N2"]),
    ("s03_koks", ["N3"]),
    ("s04_normal", ["N4", "N5"]),
    ("s05_rede", ["N6", "N7", "N8"]),
    ("s06_einwaende", ["P1"]),
    ("s07_aufstehen", ["N9", "N10"]),
    ("s08_skandal", ["P2"]),
    ("s09_chat", ["N11"]),
    ("s10_regelt", ["N12"]),
    ("s11_torte", ["N13", "N14", "N15"]),
    ("s12_wer", ["P3"]),
    ("s13_dj", ["O1", "O2"]),
    ("s14_was", ["P4"]),
    ("s15_polonaise", ["O3", "O4"]),
    ("s16_gluck", ["N16"]),
    ("s17_samstag", ["N17", "END"]),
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
