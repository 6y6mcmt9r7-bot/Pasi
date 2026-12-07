"""Edit timeline for EP08 'Wenn du auf Gras bist und ein Bewerbungsgespräch hast'. Same layout rules as timeline_ep07.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py from the takes' pauses).
"""
FPS = 24

SEGMENTS = [   # EP01 style (Opa from the first line, 'normal wirken', chat, Opa punchline, Kleingarten callback)
    ("N1", "narrator", 0.00, 2.51, 0.10),     # Du warst gestern mit Opa Heinz in seinem Kleingarten.
    ("N2", "narrator", 2.77, 4.70, 0.10),     # Und heute hast du ein Bewerbungsgespräch.
    ("N3", "narrator", 5.04, 6.32, 0.10),     # Du bist noch voll auf Gras.
    ("N4", "narrator", 6.41, 7.72, 0.15),     # Du musst normal wirken.
    ("N5", "narrator", 8.04, 8.57, 0.20),     # Easy.
    ("C1", "chefin", 0.00, 1.28, 0.20),       # Was sind Ihre Stärken?
    ("N6", "narrator", 8.81, 9.62, 0.10),     # Du denkst nach.
    ("N7", "narrator", 9.89, 10.78, 0.25),    # Vier Minuten lang.
    ("N8", "narrator", 11.18, 12.37, 0.05),   # Dann isst du ihre Kekse.
    ("N9", "narrator", 12.69, 13.82, 0.20),   # Und ihre Zimmerpflanze.
    ("C2", "chefin", 1.64, 3.15, 0.20),       # Wo sehen Sie sich in fünf Jahren?
    ("N10", "narrator", 14.12, 15.07, 0.05),  # Du fängst an zu lachen.
    ("N11", "narrator", 15.31, 16.48, 0.20),  # Und hörst nicht mehr auf.
    ("N12", "narrator", 16.79, 17.89, 0.05),  # Du schreibst Opa Heinz.
    ("N13", "narrator", 18.21, 18.89, 0.20),  # Heinz regelt.
    ("N14", "narrator", 19.13, 20.61, 0.05),  # Plötzlich raschelt der Gummibaum.
    ("N15", "narrator", 20.93, 21.64, 0.05),  # Opa Heinz.
    ("N16", "narrator", 21.83, 22.48, 0.20),  # Im Anzug.
    ("C3", "chefin", 3.50, 4.48, 0.15),       # Und wer sind Sie?
    ("O1", "opa", 0.00, 1.76, 0.10),          # Ich bin seine Referenz.
    ("O2", "opa", 1.99, 4.20, 0.20),          # Seit 1971.
    ("C4", "chefin", 4.86, 5.91, 0.15),       # Und was kann er?
    ("O3", "opa", 4.67, 5.27, 0.10),          # Gärtnern.
    ("O4", "opa", 5.72, 6.58, 0.30),          # Tomaten.
    ("N17", "narrator", 22.73, 24.29, 0.15),  # Glückwunsch. Du bist eingestellt.
    ("N18", "narrator", 24.49, 27.68, 0.00),  # Und deine Chefin gießt jetzt jeden Sonntag mit Opa Heinz die Tomaten.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("s01_garten", ["N1"]),
    ("s02_buero", ["N2"]),
    ("s03_gras", ["N3"]),
    ("s04_normal", ["N4", "N5"]),
    ("s05_staerken", ["C1"]),
    ("s06_denken", ["N6", "N7"]),
    ("s07_kekse", ["N8", "N9"]),
    ("s08_fuenf", ["C2"]),
    ("s09_lachen", ["N10", "N11"]),
    ("s10_chat", ["N12"]),
    ("s11_regelt", ["N13"]),
    ("s12_gummibaum", ["N14", "N15", "N16"]),
    ("s13_wer", ["C3"]),
    ("s14_referenz", ["O1", "O2"]),
    ("s15_kann", ["C4"]),
    ("s16_tomaten", ["O3", "O4"]),
    ("s17_gluck", ["N17"]),
    ("s18_garten", ["N18", "END"]),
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
