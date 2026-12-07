"""EP06 post (LSD beim Zahnarzt): audio mix + overlays + encode.

Overlays: word captions, Normal-o-Meter, title, Opa name card, LSD look (hue cycling, colour split, wave warp,
breathing) from the tab until Opa walks in, '8 ARME' tag, bite counter 1X..8X, GEKÜNDIGT / 0 LÖCHER /
HEINZ REGELT stamps, end card with the poll. Hype layer: virtual camera push/punch, beat pulse, flash cuts.
Music: a groovy psychedelic loop during the trip (Freesound CC0 718137), the electro loop from EP05 from Opa's
entrance to the end (Freesound CC0 625531).

Usage: python post_ep06.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PROJ, "blender"))
import timeline_ep06 as T  # noqa: E402

W, H, FPS = 1080, 1920, T.FPS
SR = 48000
FONT = os.path.join(PROJ, "assets/fonts/LuckiestGuy-Regular.ttf")
YELLOW = (255, 212, 0)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
NAVY = (25, 30, 60)
RED = (230, 40, 60)
GREEN = (40, 190, 90)
MINT = (60, 190, 170)

SEGS, TOTAL = T.layout()
SHOTS, _ = T.shot_ranges()
SH = {s["shot"]: s for s in SHOTS}
HIGHLIGHT = {"ZAHNARZT", "KONTROLLE", "LSD", "PAPIER", "WAL", "ACHT", "ARME", "AUFMACHEN", "REGENBOGEN", "BOHRER",
             "SINGT", "MITSINGEN", "OPA", "HEINZ", "GEBISS", "BEISST", "BEIẞT", "ACHTMAL", "KÜNDIGT", "BONBON",
             "GLAS", "REGELT", "ZÄHNE", "BOHR", "AQUARIUM"}
MUSIC_P = "audio/sfx/psych.wav"
P_BEAT = 60 / 88
MUSIC_E = os.path.join(PROJ, "ep05-gericht/audio/assets/raw/fs-625531.mp3")
E_DROP, E_BEAT = 32.405, 0.4839


def _font(size, path=FONT):
    return ImageFont.truetype(path, size)


# ------------------------------------------------------------------ words ---
def load_words(ep):
    with open(os.path.join(ep, "audio/words.json"), encoding="utf-8") as f:
        return json.load(f)


def caption_words(ep):
    words = load_words(ep)
    out = []
    for sid, s in SEGS.items():
        if s["src"] is None:
            continue
        for w, a, b in words[s["src"]]:
            if a >= s["src_start"] - 0.02 and a < s["src_end"]:
                out.append([w, s["start"] + (a - s["src_start"]), s["start"] + (min(b, s["src_end"]) - s["src_start"])])
    for i in range(len(out) - 1):
        out[i][2] = max(out[i][2], min(out[i + 1][1], out[i][2] + 0.6))
    return out


def word_t(src, word_start):
    for sid, s in SEGS.items():
        if s["src"] == src and s["src_start"] - 0.05 <= word_start < s["src_end"]:
            return s["start"] + word_start - s["src_start"]
    raise KeyError(word_start)


def wn(w):
    return word_t("narrator", w)


def wo(w):
    return word_t("opa", w)


def wz(w):
    return word_t("zahnarzt", w)


def shot_t(shot, frame):
    return SH[shot]["start"] + (frame - 1) / FPS


def shot_f(shot, t):
    """Frame number inside a shot for a timeline time (same rounding as shots_ep06.word_f)."""
    return int(round((t - SH[shot]["start"]) * FPS)) + 1


# key moments (must match shots_ep06)
T_TAB = wn(4.933)                              # tab on the tongue
T_TRIP = wn(6.169) + 0.5                       # the trip kicks in
T_WAL = wn(8.234)
T_ACHT = wn(9.698)
T_REG = wn(11.939)
T_BOHR = wn(13.445)
T_SING = wn(14.558)
T_OPA = SH["f11_opa"]["start"]                 # Opa walks in: trip look + trip music end
T_GEB = wn(16.974)
T_HIER = wo(3.263)
T_KUE = wn(20.796)
T_BON = wn(22.041)
T_GLAS = wn(23.737)
T_REGELT = wo(5.063)


def bite_times():
    s = SH["f13_biss"]
    n = s["frames"]
    f_be = shot_f("f13_biss", wn(18.093))
    return [shot_t("f13_biss", int(f_be - 4 + k * (n - 6 - f_be + 4) / 7)) for k in range(8)]


BITES = bite_times()


# ------------------------------------------------------------------ audio ---
def load_audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def load_wav(path):
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767


def at(buf, t, x, gain_db=0.0):
    i = int(t * SR)
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), len(buf) - i)
    if n > 0:
        buf[i:i + n] += x[:n] * (10 ** (gain_db / 20))


def fade(x, a=0.01, b=0.03):
    x = x.copy()
    na, nb = int(a * SR), int(b * SR)
    if na:
        x[:na] *= np.linspace(0, 1, na)
    if nb:
        x[-nb:] *= np.linspace(1, 0, nb)
    return x


def mix(ep):
    voices = {k: load_audio(os.path.join(ep, f"audio/{k}.mp3")) for k in ("narrator", "opa", "zahnarzt")}
    sfx = {f[:-4]: load_wav(os.path.join(ep, "audio/sfx", f)) for f in os.listdir(os.path.join(ep, "audio/sfx"))
           if f.endswith(".wav")}
    voice = np.zeros(int((TOTAL + 0.5) * SR), np.float32)
    fx = np.zeros_like(voice)
    words = load_words(ep)
    for sid, s in SEGS.items():
        if s["src"] is None:
            continue
        src = voices[s["src"]]
        ws = words[s["src"]]
        prev_end = max([w[2] for w in ws if w[2] <= s["src_start"] + 0.02] or [0.0])
        next_start = min([w[1] for w in ws if w[1] >= s["src_end"] - 0.02] or [len(src) / SR])
        a_t = max(prev_end + 0.01, s["src_start"] - 0.03)
        b_t = min(next_start - 0.015, s["src_end"] + 0.08)
        clip = fade(src[int(a_t * SR):int(b_t * SR)], 0.006, 0.025)
        at(voice, s["start"] - (s["src_start"] - a_t), clip)

    fr = shot_t
    f02 = SH["f02_gebiss"]
    t_teeth = fr("f02_gebiss", shot_f("f02_gebiss", wo(2.095)) + 3)
    f_wa = shot_f("f04_wal", T_WAL)
    f_ku = shot_f("f14_kuendigt", T_KUE)
    f_hi = shot_f("f12_bohrmal", T_HIER)
    f_r = shot_f("f15_glas", T_REGELT)
    cues = [
        ("pop", 0.02, -10),
        ("honk3", wn(1.844) + 2 / FPS, -6),
        ("pop", t_teeth - 2 / FPS, -8), ("chatter", t_teeth, -8), ("ding", wo(2.659) + 0.05, -12),
        ("snore", SH["f03_lsd"]["start"] + 0.2, -16),
        ("pop", wn(4.384) + 2 / FPS, -10), ("slurp", T_TAB - 0.15, -8), ("bloop", wn(6.169) + 9 / FPS, -8),
        ("heartbeat", T_TRIP - 0.4, -12), ("riser", SH["f04_wal"]["start"] - 1.6, -16),
        ("bubbles", SH["f04_wal"]["start"], -14),
        ("boom", T_WAL - 0.05, -6), ("whale", T_WAL + 0.05, -4), ("splash", fr("f04_wal", f_wa + 14), -6),
        ("ding", SH["f05_naechste"]["start"] + 0.05, -10),
        ("magic", T_ACHT - 6 / FPS, -8), ("whoosh", T_ACHT - 0.1, -10),
        ("tools", SH["f07_auf"]["start"] + 0.2, -14),
        ("magic", T_REG - 0.05, -4), ("riser", T_REG - 0.4, -12), ("cheer", T_REG + 0.5, -20),
        ("drill", T_BOHR - 0.1, -8),
        ("bloop", SEGS["Z3"]["start"] + 0.2, -16),
        ("boom", T_OPA - 0.03, -5), ("whoosh", T_OPA - 0.12, -8), ("honk", wn(15.822), -5),
        ("honk", wn(15.822) + 5 / FPS, -7),
        ("chatter", T_GEB, -8), ("ding", T_GEB + 2 / FPS, -10),
        ("pop", fr("f12_bohrmal", f_hi + 1), -6), ("tools", fr("f12_bohrmal", f_hi + 1), -8),
        ("chatter", fr("f12_bohrmal", f_hi + 6), -8),
        ("chatter", SH["f13_biss"]["start"], -10),
        ("tools", fr("f14_kuendigt", f_ku + 1), -4), ("whoosh", fr("f14_kuendigt", f_ku), -8),
        ("clang", fr("f14_kuendigt", f_ku + 22), -10), ("slam", fr("f14_kuendigt", f_ku + 24), -4),
        ("candy", T_BON - 0.1, -6), ("ding", T_BON + 0.05, -10),
        ("candy", T_GLAS - 0.05, -4), ("ding", T_GLAS + 1 / FPS, -10),
        ("honk", fr("f15_glas", f_r + 18), -3), ("honk", fr("f15_glas", f_r + 23), -4),
        ("pop", SEGS["END"]["start"] + 0.05, -10), ("pop", SEGS["END"]["start"] + 0.35, -13),
        ("pop", SEGS["END"]["start"] + 0.55, -13), ("pop", SEGS["END"]["start"] + 0.75, -13),
    ]
    for k, tb in enumerate(BITES):
        cues.append(("bite" if k % 2 == 0 else "bite_b", tb - 0.04, -8))
        cues.append(("ouch2" if k % 3 == 0 else "ouch", tb + 0.08, -10 - (k % 2) * 2))
    for name, t0, g in cues:
        at(fx, t0, sfx[name], g)
    # music P: psychedelic loop (one bar at 88 bpm) during the trip, hard stop under the boom at Opa's entrance
    mus = np.zeros_like(voice)
    bar = sfx["psych"][:int(4 * P_BEAT * SR)]
    n_p = int((T_OPA - T_TRIP + 0.05) * SR)
    prun = np.tile(bar, n_p // len(bar) + 1)[:n_p]
    at(mus, T_TRIP, fade(prun, 0.6, 0.04), -9)
    # music E: electro loop from Opa's entrance to the end
    song = load_audio(MUSIC_E)
    d0 = int(E_DROP * SR)
    n_e = int((TOTAL - T_OPA) * SR)
    run = song[d0:d0 + n_e]
    if len(run) < n_e:
        run = np.concatenate([run, song[int(10 * SR):int(10 * SR) + n_e - len(run)]])
    erms = np.sqrt(np.mean(song[d0:d0 + 10 * SR] ** 2))
    at(mus, T_OPA, fade(run / max(1e-6, erms) * 0.1, 0.004, 1.0), -6)
    env = np.abs(voice)
    k = int(0.05 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    duck = 1 - 0.35 * np.clip(env / 0.05, 0, 1)
    mduck = 1 - 0.6 * np.clip(env / 0.04, 0, 1)
    out = voice + fx * duck + mus * mduck
    out /= max(1e-6, np.max(np.abs(out))) / 0.95
    path = os.path.join(ep, "build/mix.wav")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())
    return path


# --------------------------------------------------------------- drawing ---
def stroke_text(d, xy, text, size, fill=WHITE, stroke=8, anchor="mm", font=None):
    d.text(xy, text, font=font or _font(size), fill=fill, stroke_width=stroke, stroke_fill=BLACK, anchor=anchor)


def fit_size(text, size, maxw, font_path=FONT):
    while size > 30 and _font(size, font_path).getlength(text) > maxw:
        size -= 2
    return size


def ease_pop(age, dur=0.12, over=1.25):
    if age >= dur:
        return 1.0
    return over - (over - 1) * (age / dur)


def draw_caption(img, words, t):
    cur = None
    for w, a, b in words:
        if a <= t < b:
            cur = (w, a)
    if not cur:
        return
    w, a = cur
    txt = w.upper().strip()
    col = YELLOW if txt.strip(".,!?") in HIGHLIGHT else WHITE
    s = ease_pop(t - a)
    d = ImageDraw.Draw(img)
    stroke_text(d, (W // 2, int(H * 0.60)), txt, fit_size(txt, int(104 * s), W * 0.9), col, stroke=int(9 * s))


def meter_value(t):
    S = SH
    pts = [(S["f01_praxis"]["start"] + 1.0, 100), (T_TAB, 100), (T_TAB + 0.3, 80), (T_TRIP, 80), (T_TRIP + 0.5, 55),
           (T_WAL, 55), (T_WAL + 0.3, 35), (T_ACHT, 35), (T_ACHT + 0.3, 20), (T_REG, 20), (T_REG + 0.3, 8),
           (T_SING, 8), (T_SING + 0.3, 2), (T_OPA, 2), (T_OPA + 0.3, 30), (BITES[0], 30), (BITES[-1], 50),
           (T_BON, 50), (T_BON + 0.3, 70), (T_REGELT - 0.3, 80), (T_REGELT, 100)]
    if t < pts[0][0] or t >= SEGS["END"]["start"]:
        return None
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t < t1:
            return v0 + (v1 - v0) * (t - t0) / max(1e-6, t1 - t0)
    return pts[-1][1]


def draw_meter(img, t):
    v = meter_value(t)
    if v is None:
        return
    d = ImageDraw.Draw(img)
    x0, y0, w, h = 140, 150, 800, 64
    col = (235, 40, 40) if v < 25 else (255, 190, 0) if v < 60 else (40, 210, 80)
    blink = v < 8 and int(t * 6) % 2 == 0
    d.rounded_rectangle((x0 - 8, y0 - 8, x0 + w + 8, y0 + h + 8), 22, fill=BLACK)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 16, fill=(60, 60, 60))
    if v > 0.5:
        d.rounded_rectangle((x0, y0, x0 + max(32, int(w * v / 100)), y0 + h), 16, fill=WHITE if blink else col)
    stroke_text(d, (W // 2, y0 - 42), "NORMAL-O-METER", 48, WHITE, stroke=6)
    stroke_text(d, (W // 2, y0 + h // 2 + 3), f"{int(round(v))}%", 50, WHITE, stroke=6)


def draw_title(img, t):
    if t >= SH["f01_praxis"]["end"] - 0.1:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    for i, (txt, col) in enumerate([("WENN DU AUF LSD BIST", WHITE), ("UND ZUM ZAHNARZT", YELLOW), ("MUSST", YELLOW)]):
        stroke_text(d, (W // 2, 330 + i * 96), txt, fit_size(txt, int(88 * s), W * 0.92), col, stroke=8)


def draw_namecard(img, t):
    """Opa's card during f02."""
    t0 = SH["f02_gebiss"]["start"] + 0.25
    t1 = SH["f02_gebiss"]["end"] - 0.1
    if not (t0 <= t < t1):
        return
    age, rem = t - t0, t1 - t
    x = int(-900 * (1 - min(1, age / 0.18)) ** 2) + (int(-900 * (1 - rem / 0.18) ** 2) if rem < 0.18 else 0)
    card = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((60, 20, 900, 200), 30, fill=YELLOW, outline=BLACK, width=8)
    d.text((110, 112), "OPA HEINZ", font=_font(120), fill=NAVY, anchor="lm")
    d.rounded_rectangle((90, 190, 1000, 290), 24, fill=NAVY, outline=BLACK, width=6)
    sub = "87 JAHRE - 0 EIGENE ZÄHNE"
    d.text((545, 242), sub, font=_font(fit_size(sub, 58, 860)), fill=WHITE, anchor="mm")
    img.alpha_composite(card, (x, 1290))


# ---------------------------------------------------------------- LSD look ---
_GRID = None


def lsd_amount(t):
    if T_TRIP - 0.6 <= t < T_OPA:
        return min(1.0, (t - T_TRIP + 0.6) / 1.4)
    return 0.0


def hue_matrix(a):
    """RGB hue rotation by angle a (radians), luminance preserving (YIQ rotation)."""
    c, s = math.cos(a), math.sin(a)
    to = np.array([[0.299, 0.587, 0.114], [0.596, -0.274, -0.322], [0.211, -0.523, 0.312]])
    rot = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    return np.linalg.inv(to) @ rot @ to


def lsd(img, t):
    """Hue cycling + saturation, RGB split, gentle 2D wave warp."""
    global _GRID
    k = lsd_amount(t)
    if k <= 0:
        return img
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    # wave warp: rows shift sideways, columns shift vertically
    out = np.empty_like(a)
    sh = (np.sin(np.arange(H) / 110.0 + t * 3.1) * 16 * k).astype(int)
    for i in range(0, H, 8):
        out[i:i + 8] = np.roll(a[i:i + 8], sh[i], axis=1)
    sv = (np.sin(np.arange(W) / 130.0 + t * 2.3) * 12 * k).astype(int)
    for j in range(0, W, 8):
        out[:, j:j + 8] = np.roll(out[:, j:j + 8], sv[j], axis=0)
    # RGB split
    d = int(round(7 * k))
    if d:
        out[..., 0] = np.roll(out[..., 0], d, axis=1)
        out[..., 2] = np.roll(out[..., 2], -d, axis=1)
    # saturation boost + hue cycle (a slow swing, not a full spin, so faces stay readable)
    g = out.mean(-1, keepdims=True)
    out = g + (out - g) * (1 + 0.8 * k)
    ang = (math.sin(t * 1.3) * 0.9 + t * 0.6) * k
    out = out @ hue_matrix(ang).T.astype(np.float32)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


# ------------------------------------------------------------- hype layer ---
def beat_env(t):
    if T_OPA <= t < TOTAL:
        return math.exp(-((t - T_OPA) % E_BEAT) / 0.09)
    if T_TRIP <= t < T_OPA:
        return 0.5 * math.exp(-((t - T_TRIP) % P_BEAT) / 0.12)
    return 0.0


def hype_cuts():
    return [s["start"] for s in SHOTS[1:] if T_OPA - 0.05 <= s["start"] < SEGS["END"]["start"]]


def camera(img, t, words):
    shot = next(s for s in SHOTS if s["start"] <= t < s["end"] or s is SHOTS[-1])
    p = min(1.0, max(0.0, (t - shot["start"]) / max(0.1, shot["end"] - shot["start"])))
    z = 1.0 + 0.05 * p
    for w, a, b in words:
        if a <= t < a + 0.3 and w.upper().strip(".,!?") in HIGHLIGHT:
            z += 0.07 * math.exp(-(t - a) / 0.07)
    be = beat_env(t)
    dx = dy = 0.0
    if be:
        z += 0.02 + 0.04 * be
        biting = SH["f13_biss"]["start"] <= t < SH["f14_kuendigt"]["start"] + 1.2
        if biting:
            rnd = np.random.default_rng(int(t * FPS) + 3)
            amp = 8 + 16 * be
            dx, dy = rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)
    for tb in BITES:   # extra punch on every bite
        if tb <= t < tb + 0.2:
            z += 0.06 * math.exp(-(t - tb) / 0.06)
    kk = lsd_amount(t)
    if kk:   # breathing
        z += (0.035 + 0.03 * math.sin(t * 2.4)) * kk
        dx += math.sin(t * 1.1) * 24 * kk
        dy += math.cos(t * 0.8) * 18 * kk
    if z < 1.001 and not dx:
        return img
    cw, ch = W / z, H / z
    x0 = min(max(0, (W - cw) / 2 + dx), W - cw)
    y0 = min(max(0, (H - ch) / 2 + dy), H - ch)
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)


def draw_flash(img, t):
    for c in hype_cuts() + [T_WAL - 0.02, T_REG]:
        if c <= t < c + 0.13:
            a = int(230 * (1 - (t - c) / 0.13))
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, a)))
            return


# ----------------------------------------------------------- gag overlays ---
def tag(img, t, t0, t1, big, small, y=640, x=W // 2 + 140, rot=-6):
    if not (t0 <= t < t1):
        return
    k = ease_pop(t - t0, 0.14, 1.4)
    tg = Image.new("RGBA", (520, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(tg)
    d.rounded_rectangle((10, 10, 510, 190), 26, fill=YELLOW, outline=BLACK, width=8)
    d.text((260, 80), big, font=_font(fit_size(big, 110, 460)), fill=NAVY, anchor="mm")
    d.text((260, 158), small, font=_font(fit_size(small, 40, 460)), fill=NAVY, anchor="mm")
    d.polygon([(230, 188), (290, 188), (260, 290)], fill=BLACK)
    d.polygon([(240, 186), (280, 186), (260, 268)], fill=YELLOW)
    tg = tg.rotate(rot, expand=True, resample=Image.BICUBIC)
    tg = tg.resize((int(tg.width * k), int(tg.height * k)), Image.LANCZOS)
    img.alpha_composite(tg, (x - tg.width // 2, y - tg.height // 2))


def draw_tags(img, t):
    tag(img, t, T_ACHT + 0.35, SH["f06_arme"]["end"], "8 ARME", "1 ZAHNARZT", y=640)
    tag(img, t, T_WAL + 0.3, SH["f04_wal"]["end"], "1 WAL", "ZIERFISCH", y=640, x=W // 2 - 120, rot=5)


def draw_bites(img, t):
    k = None
    for i, tb in enumerate(BITES):
        if t >= tb:
            k = i
    if k is None or t >= SH["f13_biss"]["end"]:
        return
    s = ease_pop(t - BITES[k], 0.12, 1.7)
    d = ImageDraw.Draw(img)
    stroke_text(d, (W // 2 + 230, 470), f"{k + 1}X", int(170 * s), RED, stroke=int(12 * s))
    stroke_text(d, (W // 2 + 230, 590), "GEBISSEN", int(58 * s), WHITE, stroke=6)


def stamp(img, t, t0, t1, text, col, y=420, rot=-9, size=112):
    if not (t0 <= t < t1):
        return
    k = ease_pop(t - t0, 0.12, 1.6)
    w = int(_font(size).getlength(text)) + 120
    st = Image.new("RGBA", (w, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    d.rounded_rectangle((8, 8, w - 8, 212), 30, outline=col, width=16)
    d.text((w // 2, 118), text, font=_font(size), fill=col, anchor="mm")
    st = st.rotate(rot, expand=True, resample=Image.BICUBIC)
    sc = min(k, (W * 0.95) / st.width * k)
    st = st.resize((int(st.width * sc), int(st.height * sc)), Image.LANCZOS)
    img.alpha_composite(st, (W // 2 - st.width // 2, y - st.height // 2))


def draw_stamps(img, t):
    stamp(img, t, T_KUE + 0.1, T_BON - 0.15, "GEKÜNDIGT!", RED, y=430, rot=8)
    stamp(img, t, T_BON + 0.15, SH["f14_kuendigt"]["end"], "0 LÖCHER", GREEN, y=430, rot=-7)
    stamp(img, t, T_REGELT + 0.35, SEGS["END"]["start"], "HEINZ REGELT.", RED, y=420)


def draw_end(img, t):
    t0 = SEGS["END"]["start"]
    if t < t0:
        return
    age = t - t0
    img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(min(1, age / 0.2) * 90))))
    d = ImageDraw.Draw(img)
    k = ease_pop(age, 0.15, 1.2)
    head = "FOLGEN, DAMIT DU'S NICHT VERPASST"
    stroke_text(d, (W // 2, 300), head, fit_size(head, int(56 * k), W * 0.9), WHITE, 6)
    x0, y0, w = 110, 1130, 860
    d.rounded_rectangle((x0 - 10, y0 - 10, x0 + w + 10, y0 + 560), 40, fill=YELLOW)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + 550), 34, fill=NAVY)
    stroke_text(d, (W // 2, y0 + 70), "WAS KOMMT ALS NÄCHSTES?", 62, YELLOW, 6)
    opts = ["AUF MDMA BEI DER STEUERPRÜFUNG", "AUF LACHGAS IM FITNESSSTUDIO", "AUF PILZEN IM BAUMARKT"]
    for i, o in enumerate(opts):
        if age < 0.3 + i * 0.2:
            break
        y = y0 + 170 + i * 110
        d.ellipse((x0 + 40, y - 34, x0 + 108, y + 34), fill=YELLOW)
        d.text((x0 + 74, y + 3), str(i + 1), font=_font(50), fill=NAVY, anchor="mm")
        d.text((x0 + 135, y + 3), o, font=_font(fit_size(o, 50, w - 170)), fill=WHITE, anchor="lm")
    if age > 0.9:
        d.text((W // 2, y0 + 500), "KOMMENTIER 1, 2 ODER 3", font=_font(52), fill=(90, 230, 120), anchor="mm")


# ----------------------------------------------------------------- video ---
def frame_for(t):
    for s in SHOTS:
        if s["start"] <= t < s["end"] or s is SHOTS[-1]:
            return s["shot"], max(1, min(s["frames"], int((t - s["start"]) * FPS) + 1))


_cache = {}


def base_image(t):
    shot, f = frame_for(t)
    p = os.path.join(PROJ, "renders/ep06", shot, f"{f:04d}.png")
    if p not in _cache:
        _cache.clear()
        if os.path.exists(p):
            im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
        else:
            im = Image.new("RGB", (W, H), (90, 90, 100))
            ImageDraw.Draw(im).text((W // 2, H // 3), shot, font=_font(60), fill=WHITE, anchor="mm")
        _cache[p] = im
    return _cache[p]


def compose(t, words):
    img = lsd(camera(base_image(t), t, words), t).convert("RGBA")
    draw_flash(img, t)
    draw_title(img, t)
    draw_meter(img, t)
    draw_namecard(img, t)
    draw_tags(img, t)
    draw_bites(img, t)
    draw_stamps(img, t)
    draw_end(img, t)
    if t < SEGS["END"]["start"]:
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep06_zahnarzt.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(TOTAL * FPS)):
        p.stdin.write(compose(i / FPS, words).tobytes())
    p.stdin.close()
    p.wait()
    return out


if __name__ == "__main__":
    ep = os.path.abspath(sys.argv[1])
    if "--preview" in sys.argv:
        words = caption_words(ep)
        os.makedirs(os.path.join(ep, "build"), exist_ok=True)
        for ts in sys.argv[sys.argv.index("--preview") + 1].split(","):
            compose(float(ts), words).save(os.path.join(ep, f"build/preview_{ts}.png"))
        sys.exit(0)
    audio = mix(ep)
    print("mix:", audio)
    if "--audio-only" not in sys.argv:
        print("video:", encode(ep, audio))
