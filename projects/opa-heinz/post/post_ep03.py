"""EP03 post (Familienfeier auf Lachgas): audio mix + overlays (captions, Normal-o-Meter, laugh timer, '1 STUNDE
SPÄTER', stamp, end card with poll) + encode.

Usage: python post_ep03.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
ep_dir holds audio/{narrator,gisela,opa}.mp3, audio/words.json, audio/sfx/*.wav;
renders are read from <project>/renders/ep03/<shot>/NNNN.png.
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
import timeline_ep03 as T  # noqa: E402

W, H, FPS = 1080, 1920, T.FPS
SR = 48000
FONT = os.path.join(PROJ, "assets/fonts/LuckiestGuy-Regular.ttf")
YELLOW = (255, 212, 0)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

SEGS, TOTAL = T.layout()
SHOTS, _ = T.shot_ranges()
SH = {s["shot"]: s for s in SHOTS}
# per-segment voice effects: fan tremolo ('Alle Stimmen klingen wie durch einen Ventilator') and helium pitch
FX = {"G2": "fan", "G4": "helium"}

HIGHLIGHT = {"OMA", "OPA", "HEINZ", "80", "BALLON", "EINEN", "LACHST", "ELF", "NIEMAND", "VENTILATOR", "KRANK",
             "REDE", "UNGEFRAGT", "LIEBE", "JÜRGEN", "WEINT", "TORTE", "AUF", "LUFTBALLONS", "HELIUM", "SPASS",
             "REGELT", "1994", "BERUFLICH", "TISCH"}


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
    voices = {k: load_audio(os.path.join(ep, f"audio/{k}.mp3")) for k in ("narrator", "gisela", "opa")}
    # helium: pitch up ~ +7 semitones, same duration (word timings stay valid)
    voices["gisela_helium"] = load_audio(os.path.join(ep, "audio/gisela.mp3"),
                                         f"asetrate={SR}*1.5,aresample={SR},atempo=0.6667")
    sfx = {f[:-4]: load_wav(os.path.join(ep, "audio/sfx", f)) for f in os.listdir(os.path.join(ep, "audio/sfx"))
           if f.endswith(".wav")}
    voice = np.zeros(int((TOTAL + 0.5) * SR), np.float32)
    fx = np.zeros_like(voice)
    words = load_words(ep)
    for sid, s in SEGS.items():
        if s["src"] is None:
            continue
        key = s["src"] + ("_helium" if FX.get(sid) == "helium" else "")
        src = voices[key]
        ws = words[s["src"]]
        prev_end = max([w[2] for w in ws if w[2] <= s["src_start"] + 0.02] or [0.0])
        next_start = min([w[1] for w in ws if w[1] >= s["src_end"] - 0.02] or [len(src) / SR])
        a_t = max(prev_end + 0.01, s["src_start"] - 0.03)
        b_t = min(next_start - 0.015, s["src_end"] + 0.08)
        a, b = int(a_t * SR), int(b_t * SR)
        clip = fade(src[a:b], 0.006, 0.025)
        if FX.get(sid) == "fan":  # chopped like talking into a fan (~13 Hz)
            tt = np.arange(len(clip)) / SR
            clip = clip * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 13 * tt)) * 0.9)
        if FX.get(sid) == "helium":
            clip = clip * 1.1
        at(voice, s["start"] - (s["src_start"] - a_t), clip)

    f02 = SH["f02_ballon"]["start"]
    laugh_t = word_t("narrator", 7.4)
    cues = [
        ("pop", 0.02, -10), ("pop", 0.3, -13),
        ("inhale", f02 + 0.2, -8), ("deflate", f02 + 0.25, -10), ("inhale", f02 + 0.95, -10),
        ("riser", word_t("narrator", 6.46) - 1.4, -16), ("bloop", word_t("narrator", 6.46) + 0.4, -10),
        ("laugh", laugh_t - 0.05, -6),
        ("whoosh", SH["f05_ventilator"]["start"] - 0.15, -14),
        ("clink", SH["f07_rede"]["start"] + 0.55, -6), ("clink", SH["f07_rede"]["start"] + 1.4, -8),
        ("whoosh", word_t("narrator", 18.46) - 0.35, -12),
        ("sob", word_t("narrator", 18.46) + 0.1, -9),
        ("whoosh", SH["f09_torte"]["start"] + 0.5, -16),
        ("splat", shot_t("f09_torte", int(SH["f09_torte"]["frames"] * 0.8)), -3),
        ("creak", word_t("narrator", 21.58) - 0.15, -6),
        ("ding", SEGS["O1"]["end"] - 0.6, -14),
        ("blower", SEGS["N9"]["start"] + 0.1, -10), ("partyhorn", SEGS["N9"]["start"] + 0.9, -10),
        ("cheer", SEGS["N9"]["start"] + 0.3, -16), ("blower", SEGS["N9"]["start"] + 3.6, -12),
        ("horn", SEGS["O2"]["end"] - 0.3, -14),
        ("pop", SEGS["END"]["start"] + 0.05, -10), ("pop", SEGS["END"]["start"] + 0.35, -13),
        ("pop", SEGS["END"]["start"] + 0.55, -13), ("pop", SEGS["END"]["start"] + 0.75, -13),
    ]
    for name, t0, g in cues:
        at(fx, t0, sfx[name], g)
    # duck effects under speech a little
    env = np.abs(voice)
    k = int(0.05 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    duck = 1 - 0.35 * np.clip(env / 0.05, 0, 1)
    out = voice + fx * duck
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


def meter_value(t):
    S = SH
    pts = [(S["f01_kaffeetisch"]["start"] + 1.0, 100), (S["f02_ballon"]["start"] + 1.4, 100),
           (S["f02_ballon"]["start"] + 1.8, 80), (S["f04_lachen"]["start"] + 0.3, 80),
           (S["f04_lachen"]["start"] + 0.7, 62), (S["f05_ventilator"]["start"] + 0.3, 62),
           (S["f05_ventilator"]["start"] + 0.7, 45), (S["f06_krank"]["start"] + 1.2, 45),
           (S["f06_krank"]["start"] + 1.5, 34), (S["f07_rede"]["start"] + 0.6, 34),
           (S["f07_rede"]["start"] + 1.0, 21), (word_t("narrator", 18.46), 21),
           (word_t("narrator", 18.46) + 0.4, 11), (S["f09_torte"]["start"] + 1.0, 11),
           (S["f09_torte"]["start"] + 1.3, 2), (S["f12_helium"]["start"] + 0.8, 2),
           (S["f12_helium"]["start"] + 1.2, 30), (S["f14_party"]["start"] + 1.5, 30),
           (S["f14_party"]["start"] + 2.0, 85), (S["f15_regelt"]["start"] + 0.5, 85),
           (S["f15_regelt"]["start"] + 0.9, 100)]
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
    if t >= SH["f01_kaffeetisch"]["end"]:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    lines = [("WENN DU AUF LACHGAS BIST", WHITE), ("UND FAMILIENFEIER", YELLOW), ("HAST", YELLOW)]
    for i, (txt, col) in enumerate(lines):
        size = fit_size(txt, int(84 * s), W * 0.92)
        stroke_text(d, (W // 2, 330 + i * 92), txt, size, col, stroke=8)


def draw_trip(img, t):
    """Lachgas: RGB split + a wobbly 'wah-wah' row warp, from the first balloon breath until Opa's helium."""
    t0 = SH["f02_ballon"]["start"] + 1.3
    t1 = SH["f12_helium"]["start"]
    if not (t0 <= t < t1):
        return img
    k = min(1.0, (t - t0) / 0.8)
    fan = SH["f05_ventilator"]["start"] <= t < SH["f06_krank"]["end"]
    a = np.asarray(img).astype(np.int16)
    out = a.copy()
    off = int(round((4 + 3 * math.sin(t * 2.6)) * k * (1.8 if fan else 1.0)))
    if off:
        out[:, off:, 0] = a[:, :-off, 0]
        out[:, :-off, 2] = a[:, off:, 2]
    # wah-wah: rows shift sideways in a slow sine (stronger while 'durch einen Ventilator')
    amp = (14 if fan else 6) * k
    if amp >= 1:
        ys = np.arange(a.shape[0])
        shifts = (amp * np.sin(ys / 90.0 + t * (9 if fan else 3))).astype(int)
        warped = out.copy()
        for sh in np.unique(shifts):
            rows = shifts == sh
            warped[rows] = np.roll(out[rows], sh, axis=1)
        out = warped
    ys = np.linspace(0, 1, a.shape[0])[:, None]
    ph = t * 0.7
    tint = np.stack([np.sin(2 * np.pi * (ys + ph)), np.sin(2 * np.pi * (ys + ph + 1 / 3)),
                     np.sin(2 * np.pi * (ys + ph + 2 / 3))], -1) * 10 * k
    out[..., :3] = np.clip(out[..., :3] + tint, 0, 255)
    return Image.fromarray(out.astype(np.uint8), img.mode)


def draw_laugh_timer(img, t):
    """'Elf Sekunden lang': a stopwatch races to 11 SEK while du laughs."""
    s = SH["f04_lachen"]
    if not (s["start"] + 0.2 <= t < s["end"]):
        return
    age = t - s["start"] - 0.2
    secs = min(11, int(age / 1.9 * 11) + 1)
    d = ImageDraw.Draw(img)
    k = ease_pop(age, 0.12, 1.2)
    x, y = W // 2, 420
    d.rounded_rectangle((x - 250, y - 75, x + 250, y + 75), 36, fill=BLACK)
    d.rounded_rectangle((x - 240, y - 65, x + 240, y + 65), 30, fill=(255, 255, 255))
    stroke_text(d, (x, y + 4), f"⏱ {secs} SEK." if False else f"{secs} SEK.", int(96 * k),
                (230, 40, 60) if secs >= 11 else (25, 30, 60), stroke=0)


def draw_later(img, t):
    t0 = SEGS["N9"]["start"]
    if not (t0 <= t < t0 + 1.6):
        return
    d = ImageDraw.Draw(img)
    k = ease_pop(t - t0, 0.12, 1.3)
    d.rounded_rectangle((W // 2 - 400, 330, W // 2 + 400, 470), 30, fill=(25, 30, 60))
    stroke_text(d, (W // 2, 402), "1 STUNDE SPÄTER", int(80 * k), YELLOW, stroke=6)


def draw_stamp(img, t):
    t0 = SEGS["O2"]["start"] + 0.4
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
    d.rounded_rectangle((x0, y0, x0 + w, y0 + 550), 34, fill=(25, 30, 60))
    stroke_text(d, (W // 2, y0 + 70), "WAS KOMMT ALS NÄCHSTES?", 62, YELLOW, 6)
    opts = ["AUF KETAMIN VOR GERICHT", "AUF SPEED BEI IKEA", "AUF LSD BEIM ZAHNARZT"]
    for i, o in enumerate(opts):
        ti = 0.3 + i * 0.2
        if age < ti:
            break
        y = y0 + 170 + i * 110
        d.ellipse((x0 + 40, y - 34, x0 + 108, y + 34), fill=(255, 212, 0))
        d.text((x0 + 74, y + 3), str(i + 1), font=_font(50), fill=(25, 30, 60), anchor="mm")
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
    p = os.path.join(PROJ, "renders/ep03", shot, f"{f:04d}.png")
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
    img = draw_trip(base_image(t).convert("RGBA"), t)
    draw_title(img, t)
    draw_meter(img, t)
    draw_laugh_timer(img, t)
    draw_later(img, t)
    draw_stamp(img, t)
    draw_end(img, t)
    if t < SEGS["END"]["start"]:
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep03_familienfeier.mp4")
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
