"""Edit timeline for EP07 'Wenn du auf MDMA bist und zur Steuerprüfung musst'. Same layout rules as timeline_ep06.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py from the takes' pauses).
"""
FPS = 24

SEGMENTS = [   # EP01 style (Opa from the first line, 'normal wirken', chat, Opa punchline, disco callback)
    ("N1", "narrator", 0.00, 2.82, 0.10),    # Du warst die ganze Nacht mit Opa Heinz in der Seniorendisco.
    ("N2", "narrator", 3.09, 4.61, 0.10),    # Und heute kommt die Steuerprüfung.
    ("N3", "narrator", 4.87, 6.34, 0.10),    # Du bist noch voll auf MDMA.
    ("N4", "narrator", 6.58, 7.86, 0.15),    # Du musst normal wirken.
    ("N5", "narrator", 8.17, 8.67, 0.20),    # Easy.
    ("N6", "narrator", 8.96, 10.02, 0.10),   # Du umarmst den Prüfer.
    ("N7", "narrator", 10.27, 11.29, 0.25),  # Zwölf Minuten lang.
    ("P1", "pruefer", 0.00, 1.84, 0.15),     # Ich bräuchte dann Ihre Belege.
    ("N8", "narrator", 11.55, 12.71, 0.05),  # Du gibst ihm einen Schuhkarton.
    ("N9", "narrator", 12.91, 14.23, 0.20),  # Und sagst, dass du ihn lieb hast.
    ("P2", "pruefer", 2.54, 5.11, 0.20),     # Hier fehlen achtzigtausend Euro.
    ("N10", "narrator", 14.50, 15.69, 0.05), # Du schreibst Opa Heinz.
    ("N11", "narrator", 15.92, 16.59, 0.20), # Heinz regelt.
    ("N12", "narrator", 16.80, 18.35, 0.05), # Plötzlich geht dein Kleiderschrank auf.
    ("N13", "narrator", 18.63, 19.33, 0.05), # Opa Heinz.
    ("N14", "narrator", 19.50, 20.16, 0.20), # Mit Krawatte.
    ("P3", "pruefer", 5.69, 6.99, 0.15),     # Und wer sind Sie?
    ("O1", "opa", 0.00, 1.83, 0.10),         # Ich bin das Finanzamt.
    ("O2", "opa", 2.06, 4.24, 0.20),         # Seit 1971.
    ("P4", "pruefer", 7.51, 8.89, 0.15),     # Und die achtzigtausend Euro?
    ("O3", "opa", 4.60, 5.31, 0.10),         # Spesen.
    ("O4", "opa", 5.70, 6.92, 0.30),         # Seniorendisco.
    ("N15", "narrator", 20.41, 22.06, 0.15), # Glückwunsch. Alles abgesetzt.
    ("N16", "narrator", 22.26, 25.60, 0.00), # Und dein Prüfer geht jetzt jeden Freitag mit Opa Heinz in die Seniorendisco.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("s01_disco", ["N1"]),
    ("s02_klingel", ["N2"]),
    ("s03_mdma", ["N3"]),
    ("s04_normal", ["N4", "N5"]),
    ("s05_umarmen", ["N6"]),
    ("s06_zwoelf", ["N7"]),
    ("s07_belege", ["P1"]),
    ("s08_karton", ["N8", "N9"]),
    ("s09_fehlen", ["P2"]),
    ("s10_chat", ["N10"]),
    ("s11_regelt", ["N11"]),
    ("s12_schrank", ["N12", "N13", "N14"]),
    ("s13_wer", ["P3"]),
    ("s14_finanzamt", ["O1", "O2"]),
    ("s15_euro", ["P4"]),
    ("s16_spesen", ["O3", "O4"]),
    ("s17_gluck", ["N15"]),
    ("s18_disco", ["N16", "END"]),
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
