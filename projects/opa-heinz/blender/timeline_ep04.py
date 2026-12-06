"""Edit timeline for EP04 'Wenn du auf Speed bist und zu IKEA musst'. Same layout rules as timeline_ep03.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py from the takes' pauses).
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.00, 3.85, 0.10),    # Samstag. Opa Heinz will mit dir zu IKEA. Nur ein Regal kaufen.
    ("O1", "opa", 0.00, 3.10, 0.10),         # Nur ein Regal. Und Köttbullar.
    ("N2", "narrator", 4.65, 8.80, 0.10),    # Auf dem Parkplatz nimmst du eine Fingerspitze Speed. Dann noch eine.
    ("N3", "narrator", 9.25, 12.55, 0.10),   # Du rennst in vier Minuten durch die komplette Ausstellung. Zweimal.
    ("B1", "bjoern", 0.00, 2.00, 0.10),      # Hej! Kann ich dir irgendwie helfen?
    ("N4", "narrator", 12.95, 16.20, 0.10),  # Du kaufst 40 Regale. Und eine Küche. Bar.
    ("N5", "narrator", 16.50, 19.55, 0.10),  # Du baust alles direkt im Laden auf. Ohne Anleitung.
    ("B2", "bjoern", 3.35, 6.56, 0.10),      # Das ist eine Ausstellung! Du kannst hier nicht wohnen!
    ("N6", "narrator", 19.80, 21.75, 0.00),  # Du sortierst die Teelichter nach Farbe.
    ("N6b", "narrator", 21.90, 23.30, 0.15), # Sie sind alle weiß.
    ("N7", "narrator", 23.55, 27.05, 0.10),  # Dann kommt Opa Heinz. Langsam. Mit dem Inbusschlüssel.
    ("O2", "opa", 4.55, 9.40, 0.10),         # Guck mal hier, Junge. Hin und her. Hin und her.
    ("N8", "narrator", 27.25, 31.84, 0.15),  # Du schläfst 14 Stunden. Im Ausstellungsbett. Opa kriegt das Regal umsonst.
    ("O3", "opa", 10.30, 11.68, 0.00),       # Heinz regelt.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("f01_parkplatz", ["N1"]),
    ("f02_koettbullar", ["O1"]),
    ("f03_speed", ["N2"]),
    ("f04_rennen", ["N3"]),
    ("f05_hej", ["B1"]),
    ("f06_kasse", ["N4"]),
    ("f07_aufbau", ["N5"]),
    ("f08_wohnen", ["B2"]),
    ("f09_teelichter", ["N6"]),
    ("f10_weiss", ["N6b"]),
    ("f11_opakommt", ["N7"]),
    ("f12_hypnose", ["O2"]),
    ("f13_schlaf", ["N8"]),
    ("f14_regelt", ["O3", "END"]),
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
