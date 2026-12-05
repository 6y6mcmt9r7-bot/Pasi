"""Edit timeline for EP02 'Elternabend auf Pilzen'. Same layout rules as timeline.py (EP01).

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words.
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.00, 3.94, 0.10),
    ("N2", "narrator", 3.94, 7.64, 0.10),
    ("N3", "narrator", 7.64, 11.39, 0.10),
    ("L1", "lehrerin", 0.00, 2.44, 0.10),
    ("N4", "narrator", 11.39, 14.68, 0.10),
    ("L2", "lehrerin", 2.44, 4.84, 0.05),
    ("N5", "narrator", 14.68, 15.96, 0.10),
    ("L3", "lehrerin", 4.84, 6.38, 0.10),
    ("N6", "narrator", 15.96, 20.20, 0.10),
    ("N7", "narrator", 20.20, 23.60, 0.10),
    ("L4", "lehrerin", 6.38, 7.70, 0.10),
    ("O1", "opa", 0.00, 1.50, 0.15),
    ("L5", "lehrerin", 7.70, 8.80, 0.20),
    ("O2", "opa", 1.50, 2.80, 0.20),
    ("N8", "narrator", 23.60, 28.56, 0.00),
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("e01_schule", ["N1"]),
    ("e02_kueche", ["N2"]),
    ("e03_stuhl", ["N3"]),
    ("e04_kasse", ["L1"]),
    ("e05_tafel", ["N4"]),
    ("e06_sprecher", ["L2"]),
    ("e07_strecken", ["N5"]),
    ("e08_glueckwunsch", ["L3"]),
    ("e09_whatsapp", ["N6"]),
    ("e10_tuer", ["N7"]),
    ("e11_wer", ["L4"]),
    ("e12_caterer", ["O1"]),
    ("e13_wasdrin", ["L5"]),
    ("e14_liebe", ["O2"]),
    ("e15_pilzgarten", ["N8", "END"]),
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
