"""Edit timeline for EP01. Times in seconds; sources are the three ElevenLabs takes.

Each segment: (id, source, src_start, src_end, gap_after). Output start times are
computed by laying segments end to end.
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.00, 2.80, 0.05),
    ("N2", "narrator", 2.80, 4.66, 0.05),
    ("N3", "narrator", 4.66, 6.33, 0.05),
    ("N4", "narrator", 6.33, 9.07, 0.05),
    ("N5", "narrator", 9.07, 10.99, 0.05),
    ("N6", "narrator", 10.99, 13.69, 0.05),
    ("N7", "narrator", 13.69, 15.93, 0.05),
    ("P1", "pruefer", 0.00, 1.80, 0.10),
    ("N8", "narrator", 15.93, 16.97, 0.10),
    ("P2", "pruefer", 1.85, 3.92, 0.45),
    ("N9a", "narrator", 16.97, 18.34, 0.05),
    ("N9b", "narrator", 18.34, 19.46, 0.10),
    ("N10", "narrator", 19.46, 24.09, 0.10),
    ("P3", "pruefer", 3.95, 5.50, 0.10),
    ("O1", "opa", 0.00, 1.62, 0.10),
    ("P4", "pruefer", 5.50, 6.48, 0.10),
    ("O2", "opa", 1.70, 4.00, 0.15),
    ("N11", "narrator", 24.09, 25.86, 0.05),
    ("N12", "narrator", 25.86, 29.00, 0.00),
    ("END", None, 0.0, 4.0, 0.0),  # poll / follow card over the bowling shot
]

# shot id -> list of segment ids it covers (consecutive)
SHOTS = [
    ("s01_couch", ["N1"]),
    ("s02_car_outside", ["N2"]),
    ("s03_du_normal", ["N3"]),
    ("s04_mirrors", ["N4"]),
    ("s05_glasses", ["N5"]),
    ("s06_autobahn50", ["N6"]),
    ("s07_pruefer_stare", ["N7", "P1"]),
    ("s08_du_sitzheizung", ["N8"]),
    ("s09_pruefer_keine", ["P2"]),
    ("s10_du_phone", ["N9a"]),
    ("s11_heinz_regelt", ["N9b"]),
    ("s12_rollator", ["N10"]),
    ("s13_pruefer_wer", ["P3"]),
    ("s14_opa_fahrlehrer", ["O1"]),
    ("s15_pruefer_seitwann", ["P4"]),
    ("s16_opa_1971", ["O2"]),
    ("s17_bestanden", ["N11"]),
    ("s18_kegeln", ["N12", "END"]),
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
        print(f"{x['shot']:24s} {x['start']:6.2f}-{x['end']:6.2f}  {x['frames']:3d} fr")
    print("total", round(total, 2), "s", sum(x['frames'] for x in r), "frames")
