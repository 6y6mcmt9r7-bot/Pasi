"""EP05 post (Ketamin vor Gericht): audio mix + overlays + encode.

Overlays: word captions, Normal-o-Meter, title, Opa name card, K-hole look (ghost trails, wobble, tint, tunnel)
from the sniff until Opa's 'Einspruch!', stopwatch while du stands up, 'STUHL' tag, VERHAFTET / FREIGESPROCHEN /
HEINZ REGELT stamps, end card with the poll. Hype layer: virtual camera push/punch, beat pulse, flash cuts.
Music: a dreamy pad under the K-hole (Freesound CC0 702184), an electro loop from 'Einspruch!' to the end
(Freesound CC0 625531).

Usage: python post_ep05.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PROJ, "blender"))
import timeline_ep05 as T  # noqa: E402

W, H, FPS = 1080, 1920, T.FPS
SR = 48000
FONT = os.path.join(PROJ, "assets/fonts/LuckiestGuy-Regular.ttf")
YELLOW = (255, 212, 0)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
NAVY = (25, 30, 60)
RED = (230, 40, 60)
GREEN = (40, 190, 90)

SEGS, TOTAL = T.layout()
SHOTS, _ = T.shot_ranges()
SH = {s["shot"]: s for s in SHOTS}
HIGHLIGHT = {"GERICHT", "FALSCHPARKEN", "ANWALT", "GERICHTSSHOW", "KETAMIN", "HAUSTÜRSCHLÜSSEL", "KILOMETER",
             "DREI", "VIER", "MINUTEN", "STUHL", "SCHÖFFE", "MÖBELSTÜCK", "EINSPRUCH", "ALLES", "HUPT", "HAMMER",
             "VERHAFTET", "FREIGESPROCHEN", "ZELLE", "INBUSSCHLÜSSEL", "HEINZ", "REGELT", "OPA", "ERHEBEN", "WOGEGEN"}
MUSIC_K = "audio/sfx/pad.wav"
MUSIC_E = "audio/assets/raw/fs-625531.mp3"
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


def wr(w):
    return word_t("richterin", w)


def shot_t(shot, frame):
    return SH[shot]["start"] + (frame - 1) / FPS


# key moments (must match shots_ep05)
T_SNIFF = wn(5.351) + 2 / FPS
T_K0 = wn(5.701) + 0.35                       # the K sets in
T_EIN = SEGS["O2"]["start"]                   # 'Einspruch!' snaps du out
T_STUHL = wn(12.241)
T_HAMMER = wn(16.234)
T_VERH = wn(17.465)
T_FREI = wn(18.567)
T_REGELT = wo(6.462)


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


def music_spans():
    return [(T_EIN, TOTAL)]


def mix(ep):
    voices = {k: load_audio(os.path.join(ep, f"audio/{k}.mp3")) for k in ("narrator", "opa", "richterin")}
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
    f12 = SH["f12_verhaftet"]
    t_cops = wn(16.913) - 14 / FPS
    cues = [
        ("pop", 0.02, -10),
        ("honk3", wn(1.715) + 2 / FPS, -6),
        ("pop", wo(0.916) - 1 / FPS, -8), ("magic", wo(0.916), -14), ("bloop", wo(2.159), -8),
        ("flush", SH["f03_klo"]["start"] + 0.05, -10),
        ("sniff", T_SNIFF - 0.12, -2), ("sniff2", T_SNIFF + 0.4, -8),
        ("boom", T_K0 - 0.1, -3), ("heartbeat", T_K0 + 0.2, -10),
        ("riser", SH["f04_saal"]["start"] - 0.2, -18), ("whoosh", SH["f04_saal"]["start"] + 0.4, -14),
        ("gavel", fr("f05_erheben", 6), -4), ("gavel_b", fr("f05_erheben", 12), -6),
        ("tick", SH["f06_aufstehen"]["start"] + 0.05, -8), ("creak", SH["f06_aufstehen"]["end"] - 0.6, -10),
        ("creak", T_STUHL + 0.05, -8), ("creak", wn(13.651) + 0.1, -2), ("gasp", wn(13.651) + 0.35, -10),
        ("boom", T_EIN - 0.04, -4), ("whoosh", T_EIN - 0.12, -6), ("gasp", T_EIN + 0.2, -12),
        ("bloop", SEGS["R3"]["start"] + 0.6, -14),
        ("paper", SEGS["O3"]["start"] + 0.15, -4), ("paper", SEGS["O3"]["start"] + 0.35, -8),
        ("gasp", SEGS["O3"]["start"] + 0.5, -8),
        ("honk", wn(14.861), -3), ("honk", wn(14.861) + 5 / FPS, -5), ("honk", wn(14.861) + 10 / FPS, -4),
        ("whoosh", T_HAMMER - 0.3, -10), ("gavel2", T_HAMMER + 4 / FPS, -4), ("gavel2", T_HAMMER + 10 / FPS, -5),
        ("run", t_cops, -6), ("cuffs", t_cops + 12 / FPS, -4), ("siren", T_VERH + 0.1, -8),
        ("courtboo", t_cops, -16),
        ("gavel2", T_FREI - 4 / FPS, -6), ("gavel2", T_FREI + 5 / FPS, -6), ("ding", T_FREI + 0.25, -10),
        ("snore", SH["f13_frei"]["start"] + 0.3, -12),
        ("magic", wn(21.886) + 3 / FPS, -10),
        ("honk", T_REGELT + 18 / FPS, -3), ("honk", T_REGELT + 23 / FPS, -4),
        ("pop", SEGS["END"]["start"] + 0.05, -10), ("pop", SEGS["END"]["start"] + 0.35, -13),
        ("pop", SEGS["END"]["start"] + 0.55, -13), ("pop", SEGS["END"]["start"] + 0.75, -13),
    ]
    # Opa honks while being carried (shots_ep05: every 7 frames from t1 + 8)
    t1 = wn(16.913) - 2 / FPS
    k = 0
    while t1 + (8 + 7 * k) / FPS < f12["end"]:
        cues.append(("honk", t1 + (8 + 7 * k) / FPS, -7 - (k % 2) * 2))
        k += 1
    # cell bars: clang as each lands (shots_ep05: bar k starts at frame 6 + 3k, lands 7 frames later)
    for k in range(11):
        cues.append(("clang" if k % 2 else "clang2", fr("f14_zelle", 6 + 3 * k + 6), -8 - (k % 3) * 2))
    cues.append(("clang", fr("f14_zelle", 8 + 33 + 6), -4))
    for name, t0, g in cues:
        at(fx, t0, sfx[name], g)
    # music K: dreamy pad from the sniff to 'Einspruch!' (cut hard, the boom covers it)
    mus = np.zeros_like(voice)
    pad = sfx["pad"]
    n_k = int((T_EIN - T_K0 + 0.05) * SR)
    padrun = np.tile(pad, n_k // len(pad) + 1)[:n_k]
    at(mus, T_K0 - 0.3, fade(padrun, 1.2, 0.04), -8)
    # music E: electro loop from 'Einspruch!' (on a downbeat) to the end
    song = load_audio(os.path.join(ep, MUSIC_E))
    d0 = int(E_DROP * SR)
    n_e = int((TOTAL - T_EIN) * SR)
    run = song[d0:d0 + n_e]
    if len(run) < n_e:
        run = np.concatenate([run, song[int(10 * SR):int(10 * SR) + n_e - len(run)]])
    erms = np.sqrt(np.mean(song[d0:d0 + 10 * SR] ** 2))
    at(mus, T_EIN, fade(run / max(1e-6, erms) * 0.1, 0.004, 1.0), -6)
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
    pts = [(S["f01_gericht"]["start"] + 1.0, 100), (T_SNIFF, 100), (T_SNIFF + 0.3, 70), (T_K0, 70), (T_K0 + 0.5, 45),
           (S["f04_saal"]["start"] + 0.5, 45), (S["f04_saal"]["end"] - 0.5, 30), (S["f06_aufstehen"]["start"], 30),
           (S["f06_aufstehen"]["end"], 18), (T_STUHL, 18), (T_STUHL + 0.3, 4), (T_EIN, 4), (T_EIN + 0.2, 1),
           (T_FREI, 1), (T_FREI + 0.3, 40), (S["f14_zelle"]["start"] + 1.0, 40), (T_REGELT - 0.3, 60),
           (T_REGELT, 100)]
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
    if t >= SH["f01_gericht"]["end"] - 0.1:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    for i, (txt, col) in enumerate([("WENN DU AUF KETAMIN BIST", WHITE), ("UND VOR GERICHT", YELLOW),
                                     ("MUSST", YELLOW)]):
        stroke_text(d, (W // 2, 330 + i * 96), txt, fit_size(txt, int(88 * s), W * 0.92), col, stroke=8)


def draw_namecard(img, t):
    """Opa's lawyer card during f02."""
    t0 = wo(0.916) + 0.1
    t1 = SH["f02_anwalt"]["end"] - 0.1
    if not (t0 <= t < t1):
        return
    age, rem = t - t0, t1 - t
    x = int(-900 * (1 - min(1, age / 0.18)) ** 2) + (int(-900 * (1 - rem / 0.18) ** 2) if rem < 0.18 else 0)
    card = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((60, 20, 900, 200), 30, fill=YELLOW, outline=BLACK, width=8)
    d.text((110, 112), "RA HEINZ", font=_font(120), fill=NAVY, anchor="lm")
    d.rounded_rectangle((90, 190, 1000, 290), 24, fill=NAVY, outline=BLACK, width=6)
    sub = "87 JAHRE - JEDE GERICHTSSHOW GEGUCKT"
    d.text((545, 242), sub, font=_font(fit_size(sub, 54, 860)), fill=WHITE, anchor="mm")
    img.alpha_composite(card, (x, 1290))


# ---------------------------------------------------------- K-hole look ---
_PREV = None
_GRID = None


def k_amount(t):
    if T_K0 <= t < T_EIN:
        return min(1.0, (t - T_K0) / 0.8)
    return 0.0


def k_hole(img, t):
    """Ghost trails (blend with the previous output), slow wave wobble, purple/teal tint, tunnel vignette."""
    global _PREV, _GRID
    k = k_amount(t)
    if k <= 0:
        _PREV = None
        return img
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    if _GRID is None:
        ys, xs = np.mgrid[0:H, 0:W]
        _GRID = (ys, xs, np.hypot((xs - W / 2) / (W / 2), (ys - H / 2) / (H / 2)))
    ys, xs, rr = _GRID
    # wobble: rows shift sideways in a slow wave
    sh = (np.sin(ys[:, 0] / 140.0 + t * 2.2) * 14 * k).astype(int)
    out = np.empty_like(a)
    for i in range(0, H, 8):
        out[i:i + 8] = np.roll(a[i:i + 8], sh[i], axis=1)
    # ghost trail
    if _PREV is not None and _PREV.shape == out.shape:
        out = out * (1 - 0.5 * k) + _PREV * (0.5 * k)
    _PREV = out.copy()
    # tint: lift purple in the shadows, teal in the highlights, less saturation
    g = out.mean(-1, keepdims=True)
    out = g + (out - g) * (1 - 0.35 * k)
    tint = np.array([1.0 + 0.10 * k, 0.92, 1.0 + 0.18 * k])
    out = out * tint
    # tunnel vignette
    vig = np.clip(1 - 0.55 * k * np.clip(rr - 0.55, 0, 1) ** 1.3, 0.2, 1)
    out = out * vig[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


# ------------------------------------------------------------- hype layer ---
def beat_env(t):
    for t0, t1 in music_spans():
        if t0 <= t < t1:
            return math.exp(-((t - t0) % E_BEAT) / 0.09)
    return 0.0


def hype_cuts():
    return [s["start"] for s in SHOTS[1:] if T_EIN - 0.05 <= s["start"] < SEGS["END"]["start"]] + [T_EIN]


def camera(img, t, words):
    shot = next(s for s in SHOTS if s["start"] <= t < s["end"] or s is SHOTS[-1])
    p = min(1.0, max(0.0, (t - shot["start"]) / max(0.1, shot["end"] - shot["start"])))
    z = 1.0 + 0.05 * p
    for w, a, b in words:
        if a <= t < a + 0.3 and w.upper().strip(".,!?") in HIGHLIGHT:
            z += (0.03 if k_amount(t) else 0.07) * math.exp(-(t - a) / 0.07)
    be = beat_env(t)
    dx = dy = 0.0
    arrest = SH["f12_verhaftet"]["start"] <= t < SH["f12_verhaftet"]["end"]
    if be:
        z += 0.02 + 0.04 * be
        if arrest or SH["f09_einspruch"]["start"] <= t < SH["f12_verhaftet"]["start"]:
            rnd = np.random.default_rng(int(t * FPS) + 3)
            amp = 8 + 16 * be
            dx, dy = rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)
    kk = k_amount(t)
    if kk:   # slow drifting float
        z += 0.04 * kk
        dx += math.sin(t * 0.9) * 30 * kk
        dy += math.cos(t * 0.7) * 22 * kk
    if z < 1.001 and not dx:
        return img
    cw, ch = W / z, H / z
    x0 = min(max(0, (W - cw) / 2 + dx), W - cw)
    y0 = min(max(0, (H - ch) / 2 + dy), H - ch)
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)


def draw_flash(img, t):
    for c in hype_cuts() + [T_K0 - 0.1]:
        if c <= t < c + 0.13:
            a = int(230 * (1 - (t - c) / 0.13))
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, a)))
            return


# ----------------------------------------------------------- gag overlays ---
def draw_stopwatch(img, t):
    s = SH["f06_aufstehen"]
    if not (s["start"] + 0.1 <= t < s["end"]):
        return
    d = ImageDraw.Draw(img)
    sec = min(240, int((t - s["start"] - 0.1) / (s["end"] - s["start"] - 0.4) * 240))
    x, y = W // 2, 420
    d.rounded_rectangle((x - 260, y - 75, x + 260, y + 75), 36, fill=BLACK)
    d.rounded_rectangle((x - 250, y - 65, x + 250, y + 65), 30, fill=WHITE)
    stroke_text(d, (x, y + 4), f"{sec // 60}:{sec % 60:02d} MIN", 90, RED if sec >= 240 else NAVY, stroke=0)


def draw_tag(img, t):
    """Price-tag style 'STUHL' label pointing down at du (f07 + f13)."""
    on = T_STUHL <= t < SH["f07_stuhl"]["end"]
    if not on:
        return
    t0 = T_STUHL if t < SH["f07_stuhl"]["end"] else SH["f13_frei"]["start"]
    k = ease_pop(t - t0, 0.14, 1.4)
    tag = Image.new("RGBA", (520, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(tag)
    d.rounded_rectangle((10, 10, 510, 190), 26, fill=YELLOW, outline=BLACK, width=8)
    d.text((260, 80), "STUHL", font=_font(110), fill=NAVY, anchor="mm")
    d.text((260, 158), "1 STK. - GEBRAUCHT", font=_font(40), fill=NAVY, anchor="mm")
    d.polygon([(230, 188), (290, 188), (260, 290)], fill=BLACK)
    d.polygon([(240, 186), (280, 186), (260, 268)], fill=YELLOW)
    tag = tag.rotate(-6, expand=True, resample=Image.BICUBIC)
    tag = tag.resize((int(tag.width * k), int(tag.height * k)), Image.LANCZOS)
    img.alpha_composite(tag, (W // 2 + 140 - tag.width // 2, 640 - tag.height // 2))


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
    stamp(img, t, T_VERH + 0.05, SH["f12_verhaftet"]["end"], "VERHAFTET!", RED, y=430, rot=8)
    stamp(img, t, T_FREI, SH["f13_frei"]["end"], "FREIGESPROCHEN", GREEN, y=430, rot=-7, size=96)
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
    opts = ["AUF LSD BEIM ZAHNARZT", "AUF MDMA BEI DER STEUERPRÜFUNG", "AUF LACHGAS IM FITNESSSTUDIO"]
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
    p = os.path.join(PROJ, "renders/ep05", shot, f"{f:04d}.png")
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
    img = k_hole(camera(base_image(t), t, words), t).convert("RGBA")
    draw_flash(img, t)
    draw_title(img, t)
    draw_meter(img, t)
    draw_namecard(img, t)
    draw_stopwatch(img, t)
    draw_tag(img, t)
    draw_stamps(img, t)
    draw_end(img, t)
    if t < SEGS["END"]["start"]:
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep05_gericht.mp4")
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
