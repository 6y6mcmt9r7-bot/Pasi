"""Edit timeline for EP06 'Wenn du auf LSD bist und zum Zahnarzt musst'. Same layout rules as timeline_ep05.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py from the takes' pauses).
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.00, 3.30, 0.15),    # Dienstag. Du musst zum Zahnarzt. Nur Kontrolle.
    ("O1", "opa", 0.00, 3.00, 0.20),         # Keine Angst, Junge. Ich hab meine Zähne auch dabei.
    ("N2", "narrator", 3.55, 6.55, 0.45),    # Im Wartezimmer nimmst du LSD. Ein kleines Papier.
    ("N3", "narrator", 6.72, 8.50, 0.30),    # Im Aquarium schwimmt jetzt ein Wal.
    ("Z1", "zahnarzt", 0.00, 1.62, 0.15),    # Der Nächste, bitte!
    ("N4", "narrator", 8.72, 10.32, 0.25),   # Der Zahnarzt hat acht Arme.
    ("Z2", "zahnarzt", 1.88, 3.86, 0.15),    # Einmal ganz weit aufmachen!
    ("N5", "narrator", 10.48, 13.04, 0.30),  # Du machst den Mund auf. Ein Regenbogen kommt raus.
    ("N6", "narrator", 13.18, 15.12, 0.10),  # Der Bohrer singt. Du singst mit.
    ("Z3", "zahnarzt", 4.22, 5.66, 0.25),    # Bitte nicht mitsingen.
    ("N7", "narrator", 15.24, 17.34, 0.15),  # Dann kommt Opa Heinz. Mit seinem Gebiss.
    ("O2", "opa", 3.22, 4.72, 0.15),         # Hier. Bohr mal bei mir.
    ("N8", "narrator", 17.46, 19.92, 0.25),  # Das Gebiss beißt den Zahnarzt. Achtmal.
    ("N9", "narrator", 20.08, 22.36, 0.20),  # Der Zahnarzt kündigt. Du kriegst ein Bonbon.
    ("N10", "narrator", 22.50, 24.06, 0.20), # Opa kriegt das ganze Glas.
    ("O3", "opa", 5.02, 6.08, 0.00),         # Heinz regelt.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("f01_praxis", ["N1"]),
    ("f02_gebiss", ["O1"]),
    ("f03_lsd", ["N2"]),
    ("f04_wal", ["N3"]),
    ("f05_naechste", ["Z1"]),
    ("f06_arme", ["N4"]),
    ("f07_auf", ["Z2"]),
    ("f08_regenbogen", ["N5"]),
    ("f09_bohrer", ["N6"]),
    ("f10_bitte", ["Z3"]),
    ("f11_opa", ["N7"]),
    ("f12_bohrmal", ["O2"]),
    ("f13_biss", ["N8"]),
    ("f14_kuendigt", ["N9"]),
    ("f15_glas", ["N10", "O3", "END"]),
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
