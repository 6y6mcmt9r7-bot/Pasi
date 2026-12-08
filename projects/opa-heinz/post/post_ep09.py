"""EP09 post (Koks auf der Hochzeit, EP01 style): audio mix + overlays + encode.

Overlays: word captions, Normal-o-Meter, title, Opa name card, Koks look (crisp, cold, high contrast, a nervous
jitter of the frame – no warping) from the 'Koks' line until Opa bursts out of the cake, 'EASY' / '40 MIN' tags,
chat, stamps (17 EINWÄNDE, SEIT 1971, POLONAISE!, BESTE HOCHZEIT), end card with the poll. Hype layer: virtual
camera push/punch, beat pulse, flash cuts. Music: the electro loop from EP05 (Freesound CC0 625531) at the JGA, low
under the coke part and full from the cake burst to the end; organ and bells in the chapel.

Usage: python post_ep09.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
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
import timeline_ep09 as T  # noqa: E402

W, H, FPS = 1080, 1920, T.FPS
SR = 48000
FONT = os.path.join(PROJ, "assets/fonts/LuckiestGuy-Regular.ttf")
SYM = "C:/Windows/Fonts/seguisym.ttf"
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
HIGHLIGHT = {"OPA", "HEINZ", "JUNGGESELLENABSCHIED", "HOCHZEIT", "KOKS", "NORMAL", "EASY", "TRAUZEUGE", "REDE",
             "VIERZIG", "MINUTEN", "EINWÄNDE", "SIEBZEHN", "REGELT", "HOCHZEITSTORTE", "FLIEGE", "DJ", "1971",
             "POLONAISE", "ALLE", "GLÜCKWUNSCH", "BESTE", "SAMSTAG", "PFARRER"}
MUSIC_P = None
P_BEAT = 60 / 83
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


def wp(w):
    return word_t("pfarrer", w)


def shot_t(shot, frame):
    return SH[shot]["start"] + (frame - 1) / FPS


def shot_f(shot, t):
    """Frame number inside a shot for a timeline time (same rounding as shots_ep09.word_f)."""
    return int(round((t - SH[shot]["start"]) * FPS)) + 1


# key moments (must match shots_ep09)
T_OPA1 = wn(1.293)
T_HOCH = wn(3.888)
T_KOKS = wn(5.528)
T_NORMAL = wn(6.475)
T_EASY = wn(7.446)
T_TRAU = wn(8.665)
T_REDE = wn(9.922)
T_VIER = wn(10.275)
T_EINW = wp(1.014)
T_STEH = wn(11.768)
T_SIEB = wn(12.886)
T_SKANDAL = wp(4.62)
T_WACK = wn(16.441)
T_TORTE = wn(16.986)
T_BURST = shot_t("s11_torte", shot_f("s11_torte", T_TORTE) + 6)   # the cake bursts, Opa pops out
T_OPADOOR = wn(17.842)
T_FLIEGE = wn(18.922)
T_DJ = wo(1.208)
T_1971 = wo(2.145)
T_POLO = wo(4.449)
T_ALLE = wo(5.88)
T_GLUCK = wn(19.511)
T_BESTE = wn(20.163)
T_SAMSTAG = SH["s17_samstag"]["start"]
T_OPAOUT = T_BURST       # (names used by the shared hype code below)
T_SCHRANK = T_BURST
T_DISCO2 = T_SAMSTAG
T_MDMA = T_KOKS
T_GRAS = T_KOKS
T_GARTEN2 = T_SAMSTAG
T_REG = T_BURST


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
    voices = {k: load_audio(os.path.join(ep, f"audio/{k}.mp3")) for k in ("narrator", "opa", "pfarrer")}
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
    f_op = shot_f("s11_torte", T_OPADOOR)
    f_end = shot_f("s17_samstag", SEGS["END"]["start"])
    s02 = SH["s02_kirche"]["start"]
    cues = [
        ("cheer", 0.0, -16), ("partyhorn", 0.3, -12), ("honk", T_OPA1, -6), ("honk", T_OPA1 + 5 / FPS, -8),
        ("honk", T_OPA1 + 10 / FPS, -7),
        ("bells", s02 - 0.05, -8), ("murmur", s02, -20),
        ("sniff", T_KOKS - 0.15, -3), ("heartbeat", T_KOKS + 0.15, -10),
        ("pop", T_NORMAL + 2 / FPS, -10), ("ding", T_EASY + 2 / FPS, -8),
        ("pop", T_TRAU, -12), ("tick", T_VIER, -8), ("snore", T_VIER + 0.5, -14),
        ("whoosh", T_STEH - 0.05, -10), ("gasp", T_STEH + 0.15, -6), ("unroll", T_SIEB + 0.15, -6),
        ("boom", T_SKANDAL, -10),
        ("bloop", fr("s09_chat", 3), -12), ("bloop", fr("s09_chat", 11), -12), ("bloop", fr("s09_chat", 19), -12),
        ("bloop", SEGS["N12"]["start"] + 0.05, -10), ("ding", SEGS["N12"]["start"] + 0.4, -12),
        ("heartbeat", T_WACK, -8),
        ("splat", T_BURST - 0.02, -2), ("boom", T_BURST - 0.03, -6), ("partyhorn", T_BURST + 0.05, -8),
        ("gasp", T_BURST + 0.15, -8), ("whoosh", T_BURST - 0.1, -10),
        ("honk", fr("s11_torte", f_op + 2), -4), ("honk", fr("s11_torte", f_op + 7), -6),
        ("ding", T_FLIEGE + 1 / FPS, -8),
        ("ding", T_DJ + 2 / FPS, -8), ("whoosh", T_1971 - 0.1, -10), ("cheer", T_1971 + 0.3, -18),
        ("pop", SEGS["P4"]["start"], -12),
        ("ding", T_POLO + 1 / FPS, -10), ("partyhorn", T_ALLE, -6), ("cheer", T_ALLE + 0.1, -10),
        ("honk", T_ALLE, -6), ("honk", T_ALLE + 5 / FPS, -7), ("honk", T_ALLE + 10 / FPS, -7),
        ("ding", T_GLUCK, -8), ("cheer", T_GLUCK + 0.1, -12), ("partyhorn", T_BESTE, -10),
        ("cheer", T_SAMSTAG, -16),
        ("honk", fr("s17_samstag", f_end + 8), -3), ("honk", fr("s17_samstag", f_end + 13), -4),
        ("pop", SEGS["END"]["start"] + 0.05, -10), ("pop", SEGS["END"]["start"] + 0.35, -13),
        ("pop", SEGS["END"]["start"] + 0.55, -13), ("pop", SEGS["END"]["start"] + 0.75, -13),
    ]
    for f in range(8, f_end - 30, 24):   # Opa honks along at the club (shots_ep09.s17_samstag)
        cues.append(("honk", fr("s17_samstag", f), -12))
    for name, t0, g in cues:
        at(fx, t0, sfx[name], g)
    # music: electro at the JGA, organ in the chapel, electro low under the coke part, full from the cake burst
    mus = np.zeros_like(voice)
    song = load_audio(MUSIC_E)
    erms = np.sqrt(np.mean(song[int(E_DROP * SR):int((E_DROP + 10) * SR)] ** 2))

    def electro(t0, t1, fin, fout, gain=-6, offset=0.0):
        d0 = int((E_DROP + offset) * SR)
        n_e = int((t1 - t0) * SR)
        run = song[d0:d0 + n_e]
        if len(run) < n_e:
            run = np.concatenate([run, song[int(10 * SR):int(10 * SR) + n_e - len(run)]])
        at(mus, t0, fade(run / max(1e-6, erms) * 0.1, fin, fout), gain)
    electro(0.0, SH["s02_kirche"]["start"] + 0.05, 0.004, 0.08)
    at(mus, SH["s02_kirche"]["start"], fade(sfx["organ"], 0.05, 1.0)[:int((T_KOKS - SH["s02_kirche"]["start"] + 0.6) * SR)],
       -10)
    electro(T_KOKS, T_BURST, 0.3, 0.02, gain=-15, offset=8.0)
    electro(T_BURST, TOTAL, 0.004, 1.0)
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
    pts = [(S["s02_kirche"]["start"] + 0.3, 40), (T_KOKS, 40), (T_KOKS + 0.3, 25), (T_NORMAL, 25), (T_EASY, 25),
           (T_EASY + 0.3, 60), (T_REDE, 60), (T_VIER + 0.5, 20), (T_STEH, 20), (T_SIEB + 0.3, 3), (T_BURST, 0),
           (T_BURST + 0.3, 20), (T_DJ, 20), (T_1971 + 0.3, 70), (T_GLUCK, 70), (T_GLUCK + 0.3, 100)]
    if t < pts[0][0] or t >= T_DISCO2:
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
    if t >= SH["s02_kirche"]["end"] - 0.1:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    for i, (txt, col) in enumerate([("WENN DU AUF KOKS BIST", WHITE), ("UND AUF EINE HOCHZEIT", YELLOW), ("MUSST", YELLOW)]):
        stroke_text(d, (W // 2, 330 + i * 96), txt, fit_size(txt, int(88 * s), W * 0.92), col, stroke=8)


def draw_namecard(img, t):
    """Opa's card in the opening JGA shot."""
    t0 = T_OPA1 + 0.05
    t1 = SH["s01_jga"]["end"] - 0.05
    if not (t0 <= t < t1):
        return
    age, rem = t - t0, t1 - t
    x = int(-900 * (1 - min(1, age / 0.18)) ** 2) + (int(-900 * (1 - rem / 0.18) ** 2) if rem < 0.18 else 0)
    card = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((60, 20, 900, 200), 30, fill=YELLOW, outline=BLACK, width=8)
    d.text((110, 112), "OPA HEINZ", font=_font(120), fill=NAVY, anchor="lm")
    d.rounded_rectangle((90, 190, 1000, 290), 24, fill=NAVY, outline=BLACK, width=6)
    sub = "87 JAHRE - FEIERT SEIT 1971"
    d.text((545, 242), sub, font=_font(fit_size(sub, 58, 860)), fill=WHITE, anchor="mm")
    img.alpha_composite(card, (x, 1290))


# --------------------------------------------------------------- Koks look ---
def lsd_amount(t):
    if T_KOKS - 0.1 <= t < T_BURST:
        return min(1.0, (t - T_KOKS + 0.1) / 0.4)
    return 0.0


def lsd(img, t):
    """Koks, gently: crisp contrast, richer colours, a cold white-blue sheen. Faces stay readable."""
    k = lsd_amount(t)
    if k <= 0:
        return img
    out = np.asarray(img.convert("RGB")).astype(np.float32)
    g = out.mean(-1, keepdims=True)
    out = g + (out - g) * (1 + 0.25 * k)
    out = 128 + (out - 128) * (1 + 0.12 * k)
    glow = 0.05 * k
    out = out * (1 - glow) + np.array([215, 235, 255], np.float32) * glow
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _VIG = np.clip((d - 0.8) / 0.5, 0, 1)[..., None]
    v = _VIG * 0.35 * k
    out = out * (1 - v) + np.array([230, 245, 255], np.float32) * v
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


_VIG = None


# ------------------------------------------------------------- hype layer ---
def beat_env(t):
    if t < SH["s02_kirche"]["start"]:
        return math.exp(-(t % E_BEAT) / 0.09)
    if T_KOKS <= t < T_BURST:
        return 0.5 * math.exp(-((t - T_KOKS) % E_BEAT) / 0.08)
    if T_BURST <= t < TOTAL:
        return math.exp(-((t - T_BURST) % E_BEAT) / 0.09)
    return 0.0


def hype_cuts():
    return [s["start"] for s in SHOTS[1:] if T_SCHRANK - 0.05 <= s["start"] < SEGS["END"]["start"]] + [T_SCHRANK]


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
        party = t < SH["s02_kirche"]["start"] or t >= T_SAMSTAG
        if party:
            rnd = np.random.default_rng(int(t * FPS) + 3)
            amp = 6 + 10 * be
            dx, dy = rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)
    kk = lsd_amount(t)
    if kk:   # nervous jitter
        rj = np.random.default_rng(int(t * FPS) + 11)
        z += 0.025 * kk
        dx += rj.uniform(-5, 5) * kk
        dy += rj.uniform(-5, 5) * kk
    if z < 1.001 and not dx:
        return img
    cw, ch = W / z, H / z
    x0 = min(max(0, (W - cw) / 2 + dx), W - cw)
    y0 = min(max(0, (H - ch) / 2 + dy), H - ch)
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)


def draw_flash(img, t):
    for c in hype_cuts() + [T_REG]:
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
    tag(img, t, T_VIER + 0.1, SH["s05_rede"]["end"], "40 MIN", "REDE", y=640)
    tag(img, t, T_EASY + 0.15, SH["s04_normal"]["end"], "EASY", "100% NORMAL", y=640, x=W // 2 - 160, rot=5)


def draw_chat(img, t):
    s10, s11 = SH["s09_chat"], SH["s10_regelt"]
    if not (s10["start"] <= t < s11["end"]):
        return
    d = ImageDraw.Draw(img)
    x0, y0, w, h = 160, 330, 760, 700
    d.rounded_rectangle((x0 - 10, y0 - 10, x0 + w + 10, y0 + h + 10), 60, fill=(20, 20, 20))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 52, fill=(245, 245, 245))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + 120), 52, fill=(46, 125, 50))
    d.rectangle((x0, y0 + 60, x0 + w, y0 + 120), fill=(46, 125, 50))
    d.ellipse((x0 + 30, y0 + 25, x0 + 100, y0 + 95), fill=(255, 230, 180))
    d.text((x0 + 65, y0 + 62), "H", font=_font(48), fill=(60, 40, 20), anchor="mm")
    d.text((x0 + 125, y0 + 62), "Opa Heinz", font=_font(52), fill=WHITE, anchor="lm")
    f = _font(42)
    msgs = [(shot_t("s09_chat", 3), "me", "OPA NOTFALL"),
            (shot_t("s09_chat", 11), "me", "HOCHZEIT"),
            (shot_t("s09_chat", 19), "me", "17 EINWÄNDE"),
            (SEGS["N12"]["start"] + 0.05, "him", "\u25b6 \u0131ll\u0131\u0131l\u0131  0:19"),
            (SEGS["N12"]["start"] + 0.4, "him", "HEINZ REGELT")]
    y = y0 + 160
    for t0, who, txt in msgs:
        if t < t0:
            break
        font = f if "\u25b6" not in txt else _font(42, SYM)
        tw = font.getlength(txt)
        k = ease_pop(t - t0, 0.1, 1.15)
        bw, bh = int((tw + 60) * k), int(80 * k)
        if who == "me":
            bx = x0 + w - 30 - bw
            d.rounded_rectangle((bx, y, bx + bw, y + bh), 34, fill=(37, 99, 235))
            d.text((bx + bw // 2, y + bh // 2 + 3), txt, font=font, fill=WHITE, anchor="mm")
        else:
            bx = x0 + 30
            d.rounded_rectangle((bx, y, bx + bw, y + bh), 34, fill=(225, 225, 225))
            d.text((bx + bw // 2, y + bh // 2 + 3), txt, font=font, fill=(20, 20, 20), anchor="mm")
        y += bh + 26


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
    stamp(img, t, T_SIEB + 0.5, SH["s07_aufstehen"]["end"], "17 EINWÄNDE", RED, y=430, rot=-7, size=100)
    stamp(img, t, T_1971 + 0.3, SH["s13_dj"]["end"], "SEIT 1971", RED, y=430, rot=7)
    stamp(img, t, T_ALLE + 0.05, SH["s15_polonaise"]["end"], "POLONAISE!", (40, 90, 220), y=420, rot=-8, size=110)
    stamp(img, t, T_BESTE + 0.3, SH["s16_gluck"]["end"], "BESTE HOCHZEIT", GREEN, y=430, rot=-8, size=96)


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
    opts = ["AUF LACHGAS IM FITNESSSTUDIO", "AUF PILZEN IM BAUMARKT", "AUF 3 PROMILLE BEIM TÜV"]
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
    p = os.path.join(PROJ, "renders/ep09", shot, f"{f:04d}.png")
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
    draw_chat(img, t)
    draw_stamps(img, t)
    draw_end(img, t)
    if t < SEGS["END"]["start"] and not (SH["s09_chat"]["start"] <= t < SH["s10_regelt"]["end"]):
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep09_hochzeit.mp4")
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
