"""Edit timeline for EP05 'Wenn du auf Ketamin bist und vor Gericht musst'. Same layout rules as timeline_ep04.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json,
made by post/align_words.py from the takes' pauses).
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.00, 3.35, 0.15),    # Montag. Du musst vor Gericht. Wegen Falschparken.
    ("O1", "opa", 0.00, 3.30, 0.15),         # Ich mach deinen Anwalt. Ich hab jede Gerichtsshow geguckt.
    ("N2", "narrator", 3.60, 6.40, 0.70),    # Auf dem Klo nimmst du Ketamin. Mit dem Haustürschlüssel.
    ("N3", "narrator", 6.55, 8.95, 0.25),    # Der Gerichtssaal ist plötzlich drei Kilometer lang.
    ("R1", "richterin", 0.00, 2.05, 0.15),   # Der Angeklagte möge sich erheben.
    ("N4", "narrator", 9.08, 11.30, 0.50),   # Du stehst auf. Es dauert vier Minuten.
    ("N5", "narrator", 11.45, 14.10, 0.25),  # Du bist jetzt ein Stuhl. Ein Schöffe setzt sich auf dich.
    ("R2", "richterin", 2.40, 5.35, 0.12),   # Herr Verteidiger, ist Ihr Mandant ein Möbelstück?
    ("O2", "opa", 3.45, 4.25, 0.10),         # Einspruch!
    ("R3", "richterin", 5.60, 6.48, 0.10),   # Wogegen?
    ("O3", "opa", 4.48, 5.62, 0.20),         # Gegen alles!
    ("N6", "narrator", 14.20, 18.00, 0.20),  # Opa Heinz hupt. Opa Heinz klaut den Hammer. Opa Heinz wird verhaftet.
    ("N7", "narrator", 18.08, 20.08, 0.30),  # Du wirst freigesprochen. Als Stuhl.
    ("N8", "narrator", 20.20, 22.55, 0.20),  # Opa baut die Zelle ab. Mit dem Inbusschlüssel.
    ("O4", "opa", 5.90, 7.04, 0.00),         # Heinz regelt.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("f01_gericht", ["N1"]),
    ("f02_anwalt", ["O1"]),
    ("f03_klo", ["N2"]),
    ("f04_saal", ["N3"]),
    ("f05_erheben", ["R1"]),
    ("f06_aufstehen", ["N4"]),
    ("f07_stuhl", ["N5"]),
    ("f08_moebel", ["R2"]),
    ("f09_einspruch", ["O2"]),
    ("f10_wogegen", ["R3"]),
    ("f11_alles", ["O3"]),
    ("f12_verhaftet", ["N6"]),
    ("f13_frei", ["N7"]),
    ("f14_zelle", ["N8", "O4", "END"]),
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
