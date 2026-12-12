"""Edit timeline for EP14 'Wenn du auf Ketamin bist und ins Schwimmbad musst'. Same layout rules as timeline_ep13.

Each segment: (id, source, src_start, src_end, gap_after); cuts sit in the pauses between words (words.json, made by
post/align_words.py, checked against ElevenLabs Scribe). Gaps hold the visual beats: du tipping over like a plank after
N6, the suspense on the ten-metre board after N10/N11, the cannonball fall after 'Arschbombe!'.
"""
FPS = 24

SEGMENTS = [
    ("N1", "narrator", 0.03, 2.05, 0.15),      # Du hast mit Opa Heinz Ketamin genommen.
    ("N2", "narrator", 2.26, 4.22, 0.20),      # Alles ist ganz weit weg.
    ("N3", "narrator", 4.72, 6.30, 0.15),      # Und heute ist Seniorenschwimmen.
    ("N4", "narrator", 6.56, 7.64, 0.15),      # Du musst normal wirken.
    ("N5", "narrator", 7.85, 8.28, 0.25),      # Easy.
    ("N6", "narrator", 8.49, 9.96, 0.60),      # Deine Beine sehen das anders.   (tips over, splash)
    ("B1a", "bademeister", 0.03, 0.38, 0.10),  # Ey!
    ("B1b", "bademeister", 0.66, 1.88, 0.20),  # Nicht vom Rand springen!
    ("N7", "narrator", 10.12, 11.41, 0.30),    # Du bist jetzt ein Seestern.
    ("G1", "trainerin", 0.03, 1.87, 0.20),     # Und jetzt alle die Arme hoch!
    ("N8", "narrator", 11.64, 12.20, 0.15),    # Und Opa?
    ("N9", "narrator", 12.42, 13.50, 0.20),    # Opa klärt die Trainerin.
    ("O1", "opa", 0.03, 1.43, 0.15),           # Hallo schöne Frau.
    ("O2", "opa", 1.86, 3.06, 0.20),           # Schwimmst du öfter hier?
    ("G2", "trainerin", 2.35, 5.03, 0.20),     # Heinz du bist ja ganz langsam.
    ("O3", "opa", 3.62, 5.05, 0.10),           # Ich bin nicht langsam.
    ("O4", "opa", 5.59, 6.48, 0.40),           # Ich genieße.
    ("N10", "narrator", 13.72, 15.38, 0.35),   # Plötzlich stehst du auf dem Zehner.
    ("N11", "narrator", 15.40, 16.58, 0.60),   # Wie bist du hier hochgekommen?   (toes over the edge)
    ("B2a", "bademeister", 2.22, 2.89, 0.05),  # Runter da!
    ("B2b", "bademeister", 3.07, 3.70, 0.30),  # Sofort!
    ("N12a", "narrator", 16.75, 17.28, 0.05),  # Du schreibst
    ("N12b", "narrator", 17.41, 18.10, 0.05),  # Opa Heinz.
    ("N13", "narrator", 18.23, 18.99, 0.20),   # Heinz regelt.
    ("N14", "narrator", 19.20, 20.77, 0.15),   # Plötzlich fährt was die Leiter hoch.
    ("N15", "narrator", 20.92, 21.70, 0.05),   # Opa Heinz.
    ("N16", "narrator", 21.85, 22.99, 0.20),   # Mit Schwimmflügeln.
    ("B3a", "bademeister", 4.19, 4.33, 0.02),  # Und
    ("B3b", "bademeister", 4.49, 5.46, 0.20),  # wer sind Sie?
    ("O5", "opa", 6.98, 8.27, 0.15),           # Ich bin der Turmspringer.
    ("O6", "opa", 8.58, 10.70, 0.30),          # Seit 1971.
    ("O7", "opa", 11.00, 11.98, 0.90),         # Arschbombe!   (the fall)
    ("B4", "bademeister", 5.99, 6.94, 0.25),   # Zehn Punkte.
    ("G3", "trainerin", 5.22, 6.53, 0.30),     # Was für ein Mann!
    ("N17", "narrator", 23.16, 24.19, 0.15),   # Zehn Minuten später.
    ("G4", "trainerin", 7.16, 8.25, 0.15),     # Hach Heinz.
    ("N18", "narrator", 24.41, 26.59, 0.20),   # Und plötzlich ist alles ganz nah.
    ("O8", "opa", 12.27, 13.60, 0.05),         # Seestern-Gymnastik!
    ("O9", "opa", 13.74, 14.72, 0.00),         # Jeden Dienstag!
    ("END", None, 0.0, 4.0, 0.0),
]

SHOTS = [
    ("s01_ketamin", ["N1"]),
    ("s02_weitweg", ["N2"]),
    ("s03_senioren", ["N3"]),
    ("s04_normal", ["N4", "N5"]),
    ("s05_umkippen", ["N6"]),
    ("s06_rand", ["B1a", "B1b"]),
    ("s07_seestern", ["N7"]),
    ("s08_armehoch", ["G1"]),
    ("s09_undopa", ["N8", "N9"]),
    ("s10_schoenefrau", ["O1", "O2"]),
    ("s11_langsam", ["G2"]),
    ("s12_geniesse", ["O3", "O4"]),
    ("s13_zehner", ["N10"]),
    ("s14_hochgekommen", ["N11"]),
    ("s15_runter", ["B2a", "B2b"]),
    ("s16_chat", ["N12a", "N12b"]),
    ("s17_regelt", ["N13"]),
    ("s18_leiter", ["N14"]),
    ("s19_opa", ["N15", "N16"]),
    ("s20_werbistdu", ["B3a", "B3b"]),
    ("s21_turmspringer", ["O5", "O6"]),
    ("s22_arschbombe", ["O7"]),
    ("s23_zehnpunkte", ["B4"]),
    ("s24_wasfuermann", ["G3"]),
    ("s25_nah", ["N17", "G4", "N18"]),
    ("s26_dienstag", ["O8", "O9", "END"]),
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
