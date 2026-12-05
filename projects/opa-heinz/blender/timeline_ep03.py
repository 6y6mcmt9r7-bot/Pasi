"""Edit timeline for EP03 'Wenn du auf Lachgas bist und Familienfeier hast'. Same layout rules as timeline_ep02.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json).
Source 'gisela' line G2 gets a fan tremolo and G4 a helium pitch in post (see post_ep03.FX).
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.00, 3.15, 0.10),    # Oma wird 80. Die ganze Familie sitzt am Kaffeetisch.
    ("N2", "narrator", 3.15, 7.15, 0.10),    # Du hast vorher einen Ballon geleert. Nur einen. Glaubst du.
    ("G1", "gisela", 0.05, 2.50, 0.10),      # Und? Was machst du jetzt beruflich?
    ("N3", "narrator", 7.15, 10.28, 0.10),   # Du lachst. Elf Sekunden lang. Niemand lacht mit.
    ("N4", "narrator", 10.28, 12.50, 0.10),  # Alle Stimmen klingen wie durch einen Ventilator.
    ("G2", "gisela", 2.75, 4.40, 0.10),      # Ist der Junge krank?
    ("N5", "narrator", 12.50, 15.30, 0.10),  # Du stehst auf und hältst eine Rede. Ungefragt.
    ("N6", "narrator", 15.30, 19.50, 0.10),  # Ich liebe euch alle. Sogar Onkel Jürgen. Onkel Jürgen weint.
    ("N7", "narrator", 19.50, 20.90, 0.10),  # Die Torte rutscht vom Tisch.
    ("G3", "gisela", 4.60, 6.50, 0.10),      # Wer räumt das jetzt auf?!
    ("N8", "narrator", 20.90, 24.40, 0.10),  # Dann geht die Tür auf. Opa Heinz. Mit Luftballons.
    ("O1", "opa", 0.10, 2.60, 0.15),         # Helium. Für alle.
    ("G4", "gisela", 6.65, 8.40, 0.15),      # Was soll das denn?! (helium voice)
    ("N9", "narrator", 24.40, 30.88, 0.15),  # Eine Stunde später ... hat die Familie Spaß.
    ("O2", "opa", 3.60, 4.96, 0.00),         # Heinz regelt.
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("f01_kaffeetisch", ["N1"]),
    ("f02_ballon", ["N2"]),
    ("f03_beruflich", ["G1"]),
    ("f04_lachen", ["N3"]),
    ("f05_ventilator", ["N4"]),
    ("f06_krank", ["G2"]),
    ("f07_rede", ["N5"]),
    ("f08_juergen", ["N6"]),
    ("f09_torte", ["N7"]),
    ("f10_aufraeumen", ["G3"]),
    ("f11_tuer", ["N8"]),
    ("f12_helium", ["O1"]),
    ("f13_wassoll", ["G4"]),
    ("f14_party", ["N9"]),
    ("f15_regelt", ["O2", "END"]),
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
