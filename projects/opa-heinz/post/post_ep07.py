"""EP07 post (MDMA bei der Steuerprüfung, EP01 style): audio mix + overlays + encode.

Overlays: word captions, Normal-o-Meter, title, Opa name card, MDMA look (warm pink glow, richer colours – no warping)
from the MDMA line until the wardrobe opens, 'EASY' / '12 MIN' tags, chat, stamps (-80.000 €, SEIT 1971, SPESEN,
ALLES ABGESETZT), end card with the poll. Hype layer: virtual camera push/punch, beat pulse, flash cuts.
Music: the groovy loop (Freesound CC0 718137) during the MDMA part, the electro loop from EP05 (Freesound CC0 625531)
at the disco and from Opa's entrance to the end.

Usage: python post_ep07.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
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
import timeline_ep07 as T  # noqa: E402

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
HIGHLIGHT = {"OPA", "HEINZ", "SENIORENDISCO", "STEUERPRÜFUNG", "MDMA", "NORMAL", "EASY", "UMARMST", "ZWÖLF",
             "MINUTEN", "BELEGE", "SCHUHKARTON", "LIEB", "ACHTZIGTAUSEND", "EURO", "REGELT", "KLEIDERSCHRANK",
             "KRAWATTE", "FINANZAMT", "1971", "SPESEN", "GLÜCKWUNSCH", "ABGESETZT", "FREITAG", "PRÜFER"}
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


def wp(w):
    return word_t("pruefer", w)


def shot_t(shot, frame):
    return SH[shot]["start"] + (frame - 1) / FPS


def shot_f(shot, t):
    """Frame number inside a shot for a timeline time (same rounding as shots_ep07.word_f)."""
    return int(round((t - SH[shot]["start"]) * FPS)) + 1


# key moments (must match shots_ep07)
T_OPA1 = wn(1.405)
T_ST = wn(4.023)
T_MDMA = wn(6.077)
T_NORMAL = wn(7.104)
T_EASY = wn(8.166)
T_UMARM = wn(9.126)
T_HUG = shot_t("s05_umarmen", shot_f("s05_umarmen", T_UMARM) + 7)
T_ZWOELF = wn(10.268)
T_BELEGE = wp(1.427)
T_KARTON = wn(12.292)
T_LIEB = wn(13.827)
T_80 = wp(3.538)
T_AUF = wn(18.172)                              # wardrobe doors fly open 2 frames later
T_SCHRANK = shot_t("s12_schrank", shot_f("s12_schrank", T_AUF) + 2)
T_OPADOOR = wn(18.632)
T_KRAW = wn(19.719)
T_FIN = wo(1.068)
T_1971 = wo(2.423)
T_P4 = wp(7.99)
T_SPESEN = shot_t("s16_spesen", max(shot_f("s16_spesen", wo(4.598)), 1) + 4)   # the stamp hits
T_BALL = wo(5.702)
T_GLUCK = wn(20.408)
T_ABGES = wn(21.471)
T_DISCO2 = SH["s18_disco"]["start"]
T_REG = T_LIEB      # flash on the big heart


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
    voices = {k: load_audio(os.path.join(ep, f"audio/{k}.mp3")) for k in ("narrator", "opa", "pruefer")}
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
    f_op = shot_f("s12_schrank", T_OPADOOR)
    f_end = shot_f("s18_disco", SEGS["END"]["start"])
    s02 = SH["s02_klingel"]["start"]
    cues = [
        ("cheer", 0.0, -16), ("honk", T_OPA1, -6), ("honk", T_OPA1 + 5 / FPS, -8), ("honk", T_OPA1 + 10 / FPS, -7),
        ("doorbell", s02 - 0.05, -4), ("creak", fr("s02_klingel", 4), -10),
        ("magic", T_MDMA - 0.05, -6), ("heartbeat", T_MDMA + 0.1, -12),
        ("pop", T_NORMAL + 2 / FPS, -10), ("ding", T_EASY + 2 / FPS, -8),
        ("whoosh", T_UMARM, -10), ("kiss", T_HUG, -6), ("bloop", T_HUG + 0.1, -10), ("cheer", T_HUG + 0.2, -20),
        ("tick", SH["s06_zwoelf"]["start"], -8),
        ("ding", T_BELEGE, -14),
        ("whoosh", T_KARTON - 0.15, -10), ("pop", T_KARTON + 4 / FPS, -8), ("paper", T_KARTON + 4 / FPS, -6),
        ("kiss", T_LIEB, -5), ("magic", T_LIEB + 0.05, -10), ("bloop", T_LIEB + 0.15, -10),
        ("boom", T_80, -9), ("heartbeat", T_80 + 0.1, -10),
        ("bloop", fr("s10_chat", 3), -12), ("bloop", fr("s10_chat", 11), -12), ("bloop", fr("s10_chat", 19), -12),
        ("bloop", SEGS["N11"]["start"] + 0.05, -10), ("ding", SEGS["N11"]["start"] + 0.4, -12),
        ("snore", SH["s11_regelt"]["start"], -18),
        ("creak", T_SCHRANK - 0.25, -6), ("slam", T_SCHRANK - 1 / FPS, -4), ("boom", T_SCHRANK - 0.03, -8),
        ("whoosh", T_SCHRANK - 0.1, -10),
        ("honk", fr("s12_schrank", f_op + 2), -4), ("honk", fr("s12_schrank", f_op + 7), -6),
        ("ding", T_KRAW + 1 / FPS, -8),
        ("ding", T_FIN + 2 / FPS, -8), ("whoosh", T_1971 - 0.1, -10), ("cheer", T_1971 + 0.3, -18),
        ("pop", T_P4, -12),
        ("stamp", T_SPESEN - 0.02, -1), ("boom", T_SPESEN - 0.02, -10), ("paper", T_SPESEN + 0.03, -10),
        ("kaching", T_SPESEN + 0.25, -6),
        ("magic", T_BALL, -8), ("ding", T_BALL + 0.1, -12),
        ("ding", T_GLUCK, -8), ("cheer", T_GLUCK + 0.1, -14), ("kaching", T_ABGES, -10),
        ("cheer", T_DISCO2, -16),
        ("honk", fr("s18_disco", f_end + 4), -3), ("honk", fr("s18_disco", f_end + 9), -4),
        ("pop", SEGS["END"]["start"] + 0.05, -10), ("pop", SEGS["END"]["start"] + 0.35, -13),
        ("pop", SEGS["END"]["start"] + 0.55, -13), ("pop", SEGS["END"]["start"] + 0.75, -13),
    ]
    for k in range(5):   # hearts popping during the hug
        cues.append(("bloop", T_HUG + 0.3 + k * 0.17, -16))
    for f in range(8, f_end - 30, 24):   # Opa honks along at the disco (shots_ep07.s18_disco)
        cues.append(("honk", fr("s18_disco", f), -12))
    for name, t0, g in cues:
        at(fx, t0, sfx[name], g)
    # music: electro at the disco (start), groovy loop from the MDMA line to the wardrobe, electro again to the end
    mus = np.zeros_like(voice)
    song = load_audio(MUSIC_E)
    erms = np.sqrt(np.mean(song[int(E_DROP * SR):int((E_DROP + 10) * SR)] ** 2))

    def electro(t0, t1, fin, fout):
        d0 = int(E_DROP * SR)
        n_e = int((t1 - t0) * SR)
        run = song[d0:d0 + n_e]
        if len(run) < n_e:
            run = np.concatenate([run, song[int(10 * SR):int(10 * SR) + n_e - len(run)]])
        at(mus, t0, fade(run / max(1e-6, erms) * 0.1, fin, fout), -6)
    electro(0.0, SH["s02_klingel"]["start"] + 0.05, 0.004, 0.08)
    bar = sfx["psych"][:int(4 * P_BEAT * SR)]
    n_p = int((T_SCHRANK - T_MDMA + 0.05) * SR)
    prun = np.tile(bar, n_p // len(bar) + 1)[:n_p]
    at(mus, T_MDMA, fade(prun, 0.5, 0.04), -9)
    electro(T_SCHRANK, TOTAL, 0.004, 1.0)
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
    pts = [(S["s02_klingel"]["start"] + 0.3, 40), (T_MDMA, 40), (T_MDMA + 0.3, 25), (T_NORMAL, 25), (T_EASY, 25),
           (T_EASY + 0.3, 60), (T_UMARM, 60), (T_HUG, 30), (T_ZWOELF + 0.5, 12), (T_LIEB, 12), (T_LIEB + 0.3, 4),
           (T_80, 4), (T_80 + 0.3, 0), (T_SCHRANK, 0), (T_SCHRANK + 0.3, 20), (T_FIN, 20), (T_1971 + 0.3, 70),
           (T_GLUCK, 70), (T_GLUCK + 0.3, 100)]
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
    if t >= SH["s02_klingel"]["end"] - 0.1:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    for i, (txt, col) in enumerate([("WENN DU AUF MDMA BIST", WHITE), ("UND ZUR STEUERPRÜFUNG", YELLOW), ("MUSST", YELLOW)]):
        stroke_text(d, (W // 2, 330 + i * 96), txt, fit_size(txt, int(88 * s), W * 0.92), col, stroke=8)


def draw_namecard(img, t):
    """Opa's card during the opening disco."""
    t0 = T_OPA1 + 0.05
    t1 = SH["s01_disco"]["end"] - 0.05
    if not (t0 <= t < t1):
        return
    age, rem = t - t0, t1 - t
    x = int(-900 * (1 - min(1, age / 0.18)) ** 2) + (int(-900 * (1 - rem / 0.18) ** 2) if rem < 0.18 else 0)
    card = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((60, 20, 900, 200), 30, fill=YELLOW, outline=BLACK, width=8)
    d.text((110, 112), "OPA HEINZ", font=_font(120), fill=NAVY, anchor="lm")
    d.rounded_rectangle((90, 190, 1000, 290), 24, fill=NAVY, outline=BLACK, width=6)
    sub = "87 JAHRE - TANZT SEIT 1971"
    d.text((545, 242), sub, font=_font(fit_size(sub, 58, 860)), fill=WHITE, anchor="mm")
    img.alpha_composite(card, (x, 1290))


# --------------------------------------------------------------- MDMA look ---
def lsd_amount(t):
    if T_MDMA - 0.1 <= t < T_SCHRANK:
        return min(1.0, (t - T_MDMA + 0.1) / 0.8)
    return 0.0


def lsd(img, t):
    """MDMA, gently: richer colours, a warm pink glow that breathes, pink edges. Faces stay readable (EP01 rule)."""
    k = lsd_amount(t)
    if k <= 0:
        return img
    out = np.asarray(img.convert("RGB")).astype(np.float32)
    g = out.mean(-1, keepdims=True)
    out = g + (out - g) * (1 + 0.3 * k)
    glow = (0.08 + 0.03 * math.sin(t * 3.0)) * k
    out = out * (1 - glow) + np.array([255, 120, 190], np.float32) * glow
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _VIG = np.clip((d - 0.75) / 0.5, 0, 1)[..., None]
    v = _VIG * 0.45 * k
    out = out * (1 - v) + np.array([255, 70, 160], np.float32) * v
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


_VIG = None


# ------------------------------------------------------------- hype layer ---
def beat_env(t):
    if t < SH["s02_klingel"]["start"]:
        return math.exp(-(t % E_BEAT) / 0.09)
    if T_SCHRANK <= t < TOTAL:
        return math.exp(-((t - T_SCHRANK) % E_BEAT) / 0.09)
    if T_MDMA <= t < T_SCHRANK:
        return 0.4 * math.exp(-((t - T_MDMA) % P_BEAT) / 0.12)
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
        party = t < SH["s02_klingel"]["start"] or t >= T_DISCO2
        if party:
            rnd = np.random.default_rng(int(t * FPS) + 3)
            amp = 6 + 10 * be
            dx, dy = rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)
    kk = lsd_amount(t)
    if kk:   # breathing
        z += (0.02 + 0.015 * math.sin(t * 2.4)) * kk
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
    tag(img, t, T_ZWOELF + 0.1, SH["s06_zwoelf"]["end"], "12 MIN", "UMARMUNG", y=640)
    tag(img, t, T_EASY + 0.15, SH["s04_normal"]["end"], "EASY", "100% NORMAL", y=640, x=W // 2 - 160, rot=5)


def draw_chat(img, t):
    s10, s11 = SH["s10_chat"], SH["s11_regelt"]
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
    msgs = [(shot_t("s10_chat", 3), "me", "OPA NOTFALL"),
            (shot_t("s10_chat", 11), "me", "STEUERPRÜFUNG"),
            (shot_t("s10_chat", 19), "me", "FEHLEN 80.000 EURO"),
            (SEGS["N11"]["start"] + 0.05, "him", "\u25b6 \u0131ll\u0131\u0131l\u0131  0:19"),
            (SEGS["N11"]["start"] + 0.4, "him", "HEINZ REGELT")]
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
    stamp(img, t, T_80 + 0.5, SH["s09_fehlen"]["end"], "-80.000 EURO", RED, y=430, rot=-7)
    stamp(img, t, T_1971 + 0.3, SH["s14_finanzamt"]["end"], "SEIT 1971", RED, y=430, rot=7)
    stamp(img, t, T_SPESEN, SH["s16_spesen"]["end"], "SPESEN", (40, 90, 220), y=420, rot=-8, size=130)
    stamp(img, t, T_ABGES + 0.2, SH["s17_gluck"]["end"], "ABGESETZT", GREEN, y=430, rot=-8, size=110)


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
    opts = ["AUF LACHGAS IM FITNESSSTUDIO", "AUF PILZEN IM BAUMARKT", "AUF GRAS BEIM BEWERBUNGSGESPRÄCH"]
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
    p = os.path.join(PROJ, "renders/ep07", shot, f"{f:04d}.png")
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
    if t < SEGS["END"]["start"] and not (SH["s10_chat"]["start"] <= t < SH["s11_regelt"]["end"]):
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep07_steuer.mp4")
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
