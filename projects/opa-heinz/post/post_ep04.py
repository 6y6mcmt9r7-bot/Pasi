"""EP04 post (Speed bei IKEA): audio mix + overlays (captions, Normal-o-Meter, Opa name card, speed FX, stopwatch,
receipt counter, letterbox, hypnosis spiral, time-lapse clock, stamp, end card with poll) + encode.

Usage: python post_ep03.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
ep_dir holds audio/{narrator,bjoern,opa}.mp3, audio/words.json, audio/sfx/*.wav;
renders are read from <project>/renders/ep04/<shot>/NNNN.png.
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
import timeline_ep04 as T  # noqa: E402

W, H, FPS = 1080, 1920, T.FPS
SR = 48000
FONT = os.path.join(PROJ, "assets/fonts/LuckiestGuy-Regular.ttf")
YELLOW = (255, 212, 0)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

SEGS, TOTAL = T.layout()
SHOTS, _ = T.shot_ranges()
SH = {s["shot"]: s for s in SHOTS}
HIGHLIGHT = {"OPA", "HEINZ", "IKEA", "REGAL", "KÖTTBULLAR", "SPEED", "FINGERSPITZE", "NOCH", "VIER", "ZWEIMAL",
             "40", "KÜCHE", "BAR", "LADEN", "ANLEITUNG", "AUSSTELLUNG", "WOHNEN", "TEELICHTER", "WEISS", "LANGSAM",
             "INBUSSCHLÜSSEL", "HIN", "HER", "14", "AUSSTELLUNGSBETT", "UMSONST", "REGELT", "HEJ", "JUNGE"}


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
                ta = s["start"] + (a - s["src_start"])
                tb = s["start"] + (min(b, s["src_end"]) - s["src_start"])
                out.append([w, ta, tb])
    for i in range(len(out) - 1):  # hold each word until the next one starts (max 0.6 s gap)
        out[i][2] = max(out[i][2], min(out[i + 1][1], out[i][2] + 0.6))
    return out


# ------------------------------------------------------------------ audio ---
def load_audio(path, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path]
    if af:
        cmd += ["-af", af]
    cmd += ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def load_wav(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767
    return x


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


def shot_t(shot, frame):
    return SH[shot]["start"] + (frame - 1) / T.FPS


def word_t(src, word_start):
    """Timeline second at which a source word is heard."""
    for sid, s in SEGS.items():
        if s["src"] == src and s["src_start"] - 0.05 <= word_start < s["src_end"]:
            return s["start"] + word_start - s["src_start"]
    raise KeyError(word_start)



def mix(ep):
    voices = {k: load_audio(os.path.join(ep, f"audio/{k}.mp3")) for k in ("narrator", "bjoern", "opa")}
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
        a, b = int(a_t * SR), int(b_t * SR)
        clip = fade(src[a:b], 0.006, 0.025)
        at(voice, s["start"] - (s["src_start"] - a_t), clip)

    def fr(shot, f):
        return shot_t(shot, f)
    wn = lambda w: word_t("narrator", w)  # noqa: E731
    lick1, lick2 = wn(6.871), wn(8.365)
    f_r = word_t("opa", 10.925)
    cues = [
        ("pop", 0.02, -10), ("pop", 0.3, -13),
        ("honk3", wn(0.874) + 4 / 24, -6), ("whoosh", wn(0.874) + 0.15, -16),
        ("bloop", word_t("opa", 1.853) + 0.15, -8),
        ("bag", SH["f03_speed"]["start"] + 0.2, -10), ("bag", wn(6.313) - 0.3, -12),
        ("slurp", lick1 - 0.12, -6), ("bag", wn(7.959) - 0.3, -12), ("slurp", lick2 - 0.12, -6),
        ("riser", lick2 - 0.6, -16), ("whoosh", lick2 + 0.02, -9),
        ("heartbeat", lick2 + 0.1, -4), ("heartbeat", lick2 + 2.6, -6),
        ("run", fr("f04_rennen", 6), -6), ("whoosh", fr("f04_rennen", 9), -8),
        ("whoosh", wn(11.792) - 0.15, -6), ("run", wn(11.792) - 0.25, -8), ("ding", wn(11.792) + 0.3, -14),
        ("heartbeat", SH["f05_hej"]["start"] + 0.1, -8),
        ("boxdrop", wn(13.25) + 0.05, -8), ("boxdrop", wn(13.25) + 0.35, -10), ("boxdrop", wn(13.25) + 0.65, -10),
        ("whoosh", wn(14.58), -8), ("cash", wn(15.682) - 0.05, -4), ("coins", wn(15.682) + 0.12, -8),
        ("drill", SH["f07_aufbau"]["start"] + 0.15, -8), ("pop", SH["f07_aufbau"]["start"] + 0.3, -12),
        ("pop", SH["f07_aufbau"]["start"] + 0.55, -12), ("drill", SH["f07_aufbau"]["start"] + 1.1, -9),
        ("pop", SH["f07_aufbau"]["start"] + 1.05, -12), ("pop", SH["f07_aufbau"]["start"] + 1.3, -12),
        ("paper", wn(18.565) + 0.05, -4), ("whoosh", wn(18.565) + 0.1, -12),
        ("coins", SH["f09_teelichter"]["start"] + 0.15, -12), ("coins", SH["f09_teelichter"]["start"] + 0.9, -12),
        ("bloop", wn(22.864), -6),
        ("riser", SH["f11_opakommt"]["start"] - 0.5, -16), ("honk", wn(24.185) + 0.18, -4),
        ("magic", wn(26.13) + 0.12, -8),
        ("tick", SEGS["O2"]["start"] + 0.3, -8),
        ("snore", SH["f13_schlaf"]["start"] + 0.2, -6), ("snore", SH["f13_schlaf"]["start"] + 2.5, -8),
        ("boxdrop", wn(31.272), -12),
        ("ding", f_r + 0.1, -12), ("honk", f_r + 18 / 24, -4), ("honk", f_r + 23 / 24, -5),
        ("pop", SEGS["END"]["start"] + 0.05, -10), ("pop", SEGS["END"]["start"] + 0.35, -13),
        ("pop", SEGS["END"]["start"] + 0.55, -13), ("pop", SEGS["END"]["start"] + 0.75, -13),
    ]
    for name, t0, g in cues:
        at(fx, t0, sfx[name], g)
    # store ambience bed under the indoor shots
    t0, t1 = SH["f04_rennen"]["start"], SH["f13_schlaf"]["end"]
    amb = sfx["storeamb"]
    bed = np.tile(amb, int((t1 - t0) / (len(amb) / SR)) + 1)[: int((t1 - t0) * SR)]
    at(fx, t0, fade(bed, 0.4, 0.6), -22)
    # whoosh on every hype cut (cuts with a flash)
    for c in hype_cuts():
        at(fx, c - 0.12, sfx["whoosh"], -9)
    # music: starts on its drop at each span, tape-stop at the end of the speed run
    song = load_audio(os.path.join(ep, MUSIC_FILE))
    mus = np.zeros_like(voice)
    (a0, a1), (b0, b1) = music_spans()
    d0 = int(MUSIC_DROP * SR)
    run = song[d0:d0 + int((a1 - a0) * SR)].copy()
    ts = int(0.7 * SR)                                       # tape stop: playback rate falls 1 -> 0
    tail_src = song[d0 + len(run) - ts: d0 + len(run) + ts]
    rate = np.linspace(1, 0, ts) ** 1.3
    pos = np.cumsum(rate)
    tail = np.interp(pos, np.arange(len(tail_src)), tail_src)
    run[-ts:] = tail * np.linspace(1, 0.6, ts)
    at(mus, a0, fade(run, 0.004, 0.02))
    end = song[d0:d0 + int((b1 - b0) * SR)]
    at(mus, b0, fade(end, 0.004, 0.8), -2)
    env = np.abs(voice)
    k = int(0.05 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    duck = 1 - 0.35 * np.clip(env / 0.05, 0, 1)
    mduck = 1 - 0.6 * np.clip(env / 0.04, 0, 1)
    mus *= 10 ** (-7 / 20) / max(1e-6, np.sqrt(np.mean(song[d0:d0 + 10 * SR] ** 2)) / 0.1)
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
    f = font or _font(size)
    d.text(xy, text, font=f, fill=fill, stroke_width=stroke, stroke_fill=BLACK, anchor=anchor)


def fit_size(text, size, maxw, font_path=FONT):
    while size > 30 and _font(size, font_path).getlength(text) > maxw:
        size -= 4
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
    key = txt.strip(".,!?")
    col = YELLOW if key in HIGHLIGHT else WHITE
    s = ease_pop(t - a)
    size = fit_size(txt, int(104 * s), W * 0.9)
    d = ImageDraw.Draw(img)
    stroke_text(d, (W // 2, int(H * 0.60)), txt, size, col, stroke=int(9 * s))


def wn(w):
    return word_t("narrator", w)


def meter_value(t):
    S = SH
    pts = [(S["f01_parkplatz"]["start"] + 1.0, 100), (wn(6.871), 100), (wn(6.871) + 0.3, 75), (wn(8.365), 75),
           (wn(8.365) + 0.3, 48), (S["f04_rennen"]["start"] + 0.4, 48), (S["f04_rennen"]["start"] + 0.8, 36),
           (wn(13.25), 36), (wn(13.25) + 0.3, 28), (wn(15.682), 28), (wn(15.682) + 0.3, 18),
           (S["f07_aufbau"]["start"] + 0.5, 18), (S["f07_aufbau"]["start"] + 0.9, 11),
           (S["f08_wohnen"]["start"] + 0.6, 11), (S["f08_wohnen"]["start"] + 1.0, 6),
           (wn(22.864), 6), (wn(22.864) + 0.3, 1), (S["f12_hypnose"]["start"] + 2.0, 1),
           (S["f12_hypnose"]["end"] - 0.5, 45), (wn(31.272), 45), (wn(31.272) + 0.4, 85),
           (S["f14_regelt"]["start"] + 0.5, 85), (S["f14_regelt"]["start"] + 0.9, 100)]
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
        d.rounded_rectangle((x0, y0, x0 + max(32, int(w * v / 100)), y0 + h), 16,
                            fill=(255, 255, 255) if blink else col)
    stroke_text(d, (W // 2, y0 - 42), "NORMAL-O-METER", 48, WHITE, stroke=6)
    stroke_text(d, (W // 2, y0 + h // 2 + 3), f"{int(round(v))}%", 50, WHITE, stroke=6)


def draw_title(img, t):
    if t >= SH["f01_parkplatz"]["end"] - 0.1:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    lines = [("WENN DU AUF SPEED BIST", WHITE), ("UND ZU IKEA", YELLOW), ("MUSST", YELLOW)]
    for i, (txt, col) in enumerate(lines):
        size = fit_size(txt, int(88 * s), W * 0.92)
        stroke_text(d, (W // 2, 330 + i * 96), txt, size, col, stroke=8)


NAVY = (25, 30, 60)


def draw_namecard(img, t):
    """Opa Heinz hero card (his intro): slides in from the left, holds, slides out."""
    t0 = wn(0.874) + 0.1
    t1 = SH["f01_parkplatz"]["end"] - 0.1
    if not (t0 <= t < t1):
        return
    age, rem = t - t0, t1 - t
    x = int(-900 * (1 - min(1, age / 0.18)) ** 2) + int(-900 * max(0, 1 - rem / 0.18) ** 2 if rem < 0.18 else 0)
    card = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((60, 20, 900, 200), 30, fill=(255, 212, 0), outline=BLACK, width=8)
    d.text((110, 112), "OPA HEINZ", font=_font(120), fill=NAVY, anchor="lm")
    d.rounded_rectangle((90, 190, 1000, 290), 24, fill=NAVY, outline=BLACK, width=6)
    d.text((545, 242), "87 JAHRE - REGELT ALLES", font=_font(fit_size("87 JAHRE - REGELT ALLES", 54, 860)),
           fill=WHITE, anchor="mm")
    img.alpha_composite(card, (x, 1290))


def draw_speed(img, t):
    """Speed: pulsing zoom (heartbeat), RGB split, saturation and edge speed lines – from the 2nd lick until Opa's
    hypnosis has calmed du down."""
    t0 = wn(8.365) + 0.05
    t1 = SEGS["O2"]["start"] + 3.0
    if not (t0 <= t < t1):
        return img
    k = min(1.0, (t - t0) / 0.15) * min(1.0, (t1 - t) / 1.5)
    strong = (SH["f04_rennen"]["start"] <= t < SH["f04_rennen"]["end"]) or \
             (SH["f07_aufbau"]["start"] <= t < SH["f07_aufbau"]["end"])
    beat = beat_env(t)
    a = np.asarray(img).astype(np.int16)
    out = a.copy()
    off = int(round((5 + 4 * beat) * k))
    if off:
        out[:, off:, 0] = a[:, :-off, 0]
        out[:, :-off, 2] = a[:, off:, 2]
    g = out[..., :3].mean(-1, keepdims=True)
    out[..., :3] = np.clip(g + (out[..., :3] - g) * (1 + 0.35 * k), 0, 255)
    img = Image.fromarray(out.astype(np.uint8), "RGBA")
    rnd = np.random.default_rng(int(t * 24))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    nl = int((26 if strong else 12) * k)
    for _ in range(nl):
        ang = rnd.uniform(0, 2 * math.pi)
        r0 = rnd.uniform(0.62, 0.8) * 1150
        r1 = 1300
        cx, cy = W / 2, H / 2
        p0 = (cx + math.cos(ang) * r0, cy + math.sin(ang) * r0 * 1.0)
        p1 = (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)
        d.line((p0, p1), fill=(255, 255, 255, 170), width=int(rnd.uniform(3, 9)))
    img.alpha_composite(lay)
    return img


# ------------------------------------------------------------- hype layer ---
# music: Mixkit "Need for speed" (369). Its bass drop sits at MUSIC_DROP s, beats every MUSIC_BEAT s.
MUSIC_FILE = "audio/assets/raw/mk-369_needforspeed.mp3"
MUSIC_DROP, MUSIC_BEAT = 13.704, 0.4295


def music_spans():
    """(timeline start, timeline end) of the music runs; each starts on the track's drop."""
    a = (wn(8.365) + 0.05, SH["f11_opakommt"]["start"])   # 2nd lick -> Opa arrives (tape stop)
    b = (SEGS["O3"]["start"] + 0.35, TOTAL)                # HEINZ REGELT stamp -> end card
    return [a, b]


def beat_env(t):
    """1 on a music beat, decays fast; 0 outside the music."""
    for t0, t1 in music_spans():
        if t0 <= t < t1:
            ph = (t - t0) % MUSIC_BEAT
            return math.exp(-ph / 0.09)
    return 0.0


def cut_times():
    return [s["start"] for s in SHOTS[1:]]


HYPE_CUTS = None


def hype_cuts():
    """Cuts that get a white flash + whoosh: every cut while the music runs, plus the stamp."""
    global HYPE_CUTS
    if HYPE_CUTS is None:
        sp = music_spans()
        HYPE_CUTS = [c for c in cut_times() if any(a + 0.2 <= c < b - 0.05 for a, b in sp)]
    return HYPE_CUTS


def camera(img, t, words):
    """Virtual camera on the rendered frame: slow push-in per shot, punch-in on highlighted words,
    beat pulse + handheld shake while the speed music runs."""
    shot = next(s for s in SHOTS if s["start"] <= t < s["end"] or s is SHOTS[-1])
    p = min(1.0, max(0.0, (t - shot["start"]) / max(0.1, shot["end"] - shot["start"])))
    z = 1.0 + 0.05 * p                                      # slow push-in
    for w, a, b in words:                                   # punch on highlighted words
        if a <= t < a + 0.3 and w.upper().strip(".,!?") in HIGHLIGHT:
            z += 0.07 * math.exp(-(t - a) / 0.07)
    be = beat_env(t)
    speed = any(a <= t < b for a, b in music_spans()[:1])
    dx = dy = 0.0
    if be or speed:
        z += 0.04 + 0.05 * be
        if speed:
            rnd = np.random.default_rng(int(t * FPS) + 7)
            amp = 14 + 22 * be
            dx, dy = rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)
    if z < 1.001 and not dx:
        return img
    cw, ch = W / z, H / z
    x0 = min(max(0, (W - cw) / 2 + dx), W - cw)
    y0 = min(max(0, (H - ch) / 2 + dy), H - ch)
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)


def draw_flash(img, t):
    for c in hype_cuts() + [music_spans()[1][0]]:
        if c <= t < c + 0.13:
            a = int(230 * (1 - (t - c) / 0.13))
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, a)))
            return


def draw_stopwatch(img, t):
    s = SH["f04_rennen"]
    t0 = s["start"] + 0.15
    if not (t0 <= t < s["end"]):
        return
    d = ImageDraw.Draw(img)
    age = t - t0
    sec = min(240, int(age / 1.6 * 240))
    txt = f"{sec // 60}:{sec % 60:02d} MIN"
    x, y = W // 2, 420
    d.rounded_rectangle((x - 260, y - 75, x + 260, y + 75), 36, fill=BLACK)
    d.rounded_rectangle((x - 250, y - 65, x + 250, y + 65), 30, fill=WHITE)
    stroke_text(d, (x, y + 4), txt, 90, (230, 40, 60) if sec >= 240 else NAVY, stroke=0)
    tz = wn(11.792)
    if t >= tz:
        k = ease_pop(t - tz, 0.12, 1.6)
        st = Image.new("RGBA", (420, 220), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.text((210, 110), "2X!", font=_font(170), fill=(230, 40, 60), stroke_width=10, stroke_fill=BLACK, anchor="mm")
        st = st.rotate(12, expand=True, resample=Image.BICUBIC)
        st = st.resize((int(st.width * k), int(st.height * k)), Image.LANCZOS)
        img.alpha_composite(st, (W // 2 + 170 - st.width // 2, 560 - st.height // 2))


def draw_receipt(img, t):
    s = SH["f06_kasse"]
    if not (s["start"] + 0.1 <= t < s["end"]):
        return
    items = [(wn(13.617), "40X REGAL"), (wn(14.78), "1X KÜCHE"), (wn(15.682), "BEZAHLT: BAR")]
    shown = [(a, txt) for a, txt in items if t >= a]
    if not shown:
        return
    d = ImageDraw.Draw(img)
    x0, y0 = 610, 300
    hgt = 70 + 78 * len(shown)
    d.rectangle((x0, y0, x0 + 400, y0 + hgt), fill=(250, 250, 245), outline=BLACK, width=5)
    for i, (a, txt) in enumerate(shown):
        k = ease_pop(t - a, 0.12, 1.3)
        col = (230, 40, 60) if "BAR" in txt else NAVY
        size = fit_size(txt, int(56 * k), 370)
        d.text((x0 + 200, y0 + 70 + i * 78), txt, font=_font(size), fill=col, anchor="mm")


def draw_letterbox(img, t):
    s = SH["f11_opakommt"]
    if not (s["start"] <= t < s["end"]):
        return
    k = min(1.0, (t - s["start"]) / 0.25)
    hh = int(150 * k)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, hh), fill=BLACK)
    d.rectangle((0, H - hh, W, H), fill=BLACK)


_SPIRAL = None


def draw_spiral(img, t):
    global _SPIRAL
    t0 = SEGS["O2"]["start"] + 0.4
    t1 = SH["f12_hypnose"]["end"]
    if not (t0 <= t < t1):
        return
    if _SPIRAL is None:
        ys, xs = np.mgrid[0:H // 4, 0:W // 4]
        _SPIRAL = (np.arctan2(ys - H / 8 * 0.95, xs - W / 8), np.log(np.hypot(ys - H / 8 * 0.95, xs - W / 8) + 1))
    ang, lr = _SPIRAL
    v = (np.sin(ang * 2 + lr * 9 - t * 7) > 0).astype(np.float32)
    k = min(1.0, (t - t0) / 1.0) * min(1.0, (t1 - t) / 0.3)
    a = (v * 42 * k).astype(np.uint8)
    rgba = np.zeros((H // 4, W // 4, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2], rgba[..., 3] = 120, 60, 200, a
    img.alpha_composite(Image.fromarray(rgba, "RGBA").resize((W, H), Image.BILINEAR))


def draw_clock(img, t):
    s = SH["f13_schlaf"]
    t0, t1 = s["start"] + 0.3, wn(30.199) - 0.1
    if not (t0 <= t < t1):
        return
    p = (t - t0) / (t1 - t0)
    hrs = min(14, int(p * 14) + 1)
    d = ImageDraw.Draw(img)
    cx, cy, r = W // 2 - 170, 430, 95
    d.ellipse((cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8), fill=BLACK)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE)
    for ang, ln, wd in ((p * 14 * 2 * math.pi, 0.8, 8), (p * 14 * 2 * math.pi / 12, 0.5, 12)):
        d.line((cx, cy, cx + math.sin(ang) * r * ln, cy - math.cos(ang) * r * ln), fill=NAVY, width=wd)
    stroke_text(d, (cx + 300, cy + 4), f"{hrs} STD.", 100, YELLOW, stroke=8)


def draw_stamp(img, t):
    t0 = SEGS["O3"]["start"] + 0.35
    if not (t0 <= t < SEGS["END"]["start"]):
        return
    k = ease_pop(t - t0, 0.12, 1.6)
    st = Image.new("RGBA", (900, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    d.rounded_rectangle((8, 8, 892, 212), 30, outline=(230, 40, 60), width=16)
    d.text((450, 118), "HEINZ REGELT.", font=_font(112), fill=(230, 40, 60), anchor="mm")
    st = st.rotate(-9, expand=True, resample=Image.BICUBIC)
    st = st.resize((int(st.width * k), int(st.height * k)), Image.LANCZOS)
    img.alpha_composite(st, (W // 2 - st.width // 2, 420 - st.height // 2))


def draw_end(img, t):
    t0 = SEGS["END"]["start"]
    if t < t0:
        return
    age = t - t0
    img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(min(1, age / 0.2) * 90))))
    d = ImageDraw.Draw(img)
    k = ease_pop(age, 0.15, 1.2)
    stroke_text(d, (W // 2, 300), "FOLGEN, DAMIT DU'S NICHT VERPASST",
                fit_size("FOLGEN, DAMIT DU'S NICHT VERPASST", int(56 * k), W * 0.9), WHITE, 6)
    x0, y0, w = 110, 1130, 860
    d.rounded_rectangle((x0 - 10, y0 - 10, x0 + w + 10, y0 + 560), 40, fill=(255, 212, 0))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + 550), 34, fill=NAVY)
    stroke_text(d, (W // 2, y0 + 70), "WAS KOMMT ALS NÄCHSTES?", 62, YELLOW, 6)
    opts = ["AUF KETAMIN VOR GERICHT", "AUF LSD BEIM ZAHNARZT", "AUF MDMA BEI DER STEUERPRÜFUNG"]
    for i, o in enumerate(opts):
        ti = 0.3 + i * 0.2
        if age < ti:
            break
        y = y0 + 170 + i * 110
        d.ellipse((x0 + 40, y - 34, x0 + 108, y + 34), fill=(255, 212, 0))
        d.text((x0 + 74, y + 3), str(i + 1), font=_font(50), fill=NAVY, anchor="mm")
        size = fit_size(o, 50, w - 170)
        d.text((x0 + 135, y + 3), o, font=_font(size), fill=WHITE, anchor="lm")
    if age > 0.9:
        d.text((W // 2, y0 + 500), "KOMMENTIER 1, 2 ODER 3", font=_font(52), fill=(90, 230, 120), anchor="mm")


# ----------------------------------------------------------------- video ---
def frame_for(t):
    for s in SHOTS:
        if s["start"] <= t < s["end"] or s is SHOTS[-1]:
            f = min(s["frames"], int((t - s["start"]) * T.FPS) + 1)
            return s["shot"], max(1, f)


_cache = {}


def base_image(t):
    shot, f = frame_for(t)
    p = os.path.join(PROJ, "renders/ep04", shot, f"{f:04d}.png")
    if p not in _cache:
        _cache.clear()
        if os.path.exists(p):
            im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
        else:  # missing render: grey card with the shot name (preview builds)
            im = Image.new("RGB", (W, H), (90, 90, 100))
            ImageDraw.Draw(im).text((W // 2, H // 3), shot, font=_font(60), fill=WHITE, anchor="mm")
        _cache[p] = im
    return _cache[p]


def compose(t, words):
    img = draw_speed(camera(base_image(t), t, words).convert("RGBA"), t)
    draw_flash(img, t)
    draw_spiral(img, t)
    draw_letterbox(img, t)
    draw_title(img, t)
    draw_meter(img, t)
    draw_namecard(img, t)
    draw_stopwatch(img, t)
    draw_receipt(img, t)
    draw_clock(img, t)
    draw_stamp(img, t)
    draw_end(img, t)
    if t < SEGS["END"]["start"]:
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep04_ikea.mp4")
    nframes = int(TOTAL * FPS)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(nframes):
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
