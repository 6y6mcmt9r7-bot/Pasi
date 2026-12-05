"""EP02 post (Elternabend auf Pilzen): audio mix + overlays (captions, Normal-o-Meter, chat, signs, end card) + encode.

Usage: python3 post.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
ep_dir holds audio/{narrator,lehrerin,opa}.mp3, audio/words.json, audio/sfx/*.wav;
renders are read from <project>/renders/ep02/<shot>/NNNN.png.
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
import timeline_ep02 as T  # noqa: E402

W, H, FPS = 1080, 1920, T.FPS
SR = 48000
FONT = os.path.join(PROJ, "assets/fonts/LuckiestGuy-Regular.ttf")
SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
YELLOW = (255, 212, 0)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

SEGS, TOTAL = T.layout()
SHOTS, _ = T.shot_ranges()
SH = {s["shot"]: s for s in SHOTS}

HIGHLIGHT_EP01 = {"OPA", "HEINZ", "FÜHRERSCHEINPRÜFUNG", "NORMAL", "EASY", "SPIEGEL", "DREI", "BRILLE", "FÜNFZIG",
             "AUTOBAHN", "AUGEN", "SITZHEIZUNG", "REGELT", "ROLLATOR", "FAHRLEHRER", "1971", "GLÜCKWUNSCH",
             "BESTANDEN", "KEGELN", "KEINE", "PRÜFER", "DURCHGEMACHT"}


HIGHLIGHT = {"OPA", "HEINZ", "ELTERNABEND", "PILZEN", "OMELETT", "NERVEN", "KINDERSTUHL", "ATMET", "TAFEL", "TROPFT",
             "DREI", "AUGEN", "KLASSENKASSE", "ELTERNSPRECHER", "STRECKEN", "GLÜCKWUNSCH", "WHATSAPP-GRUPPE", "GEFÜHLE",
             "KUCHEN", "CATERER", "LIEBE", "PILZGARTEN", "HAUSMEISTER", "WÄNDE"}


def _font(size, path=FONT):
    return ImageFont.truetype(path, size)


# ------------------------------------------------------------------ words ---
def caption_words(ep):
    words = json.load(open(os.path.join(ep, "audio/words.json"), encoding="utf-8"))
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
def load_mp3(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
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


def word_frame(src, word_start):
    """Frame (1-based, in its shot) at which a source word is heard."""
    for sid, s in SEGS.items():
        if s["src"] == src and s["src_start"] - 0.05 <= word_start < s["src_end"]:
            t = s["start"] + word_start - s["src_start"]
            for sh in SHOTS:
                if sh["start"] <= t < sh["end"]:
                    return int(round((t - sh["start"]) * T.FPS)) + 1
    raise KeyError(word_start)


WA_TIMES = [1.2, 2.0, 2.3, 2.55, 2.75, 2.9, 3.05, 3.2]


def mix(ep):
    voices = {k: load_mp3(os.path.join(ep, f"audio/{k}.mp3")) for k in ("narrator", "lehrerin", "opa")}
    sfx = {f[:-4]: load_wav(os.path.join(ep, "audio/sfx", f)) for f in os.listdir(os.path.join(ep, "audio/sfx"))}
    voice = np.zeros(int((TOTAL + 0.5) * SR), np.float32)
    fx = np.zeros_like(voice)
    words = json.load(open(os.path.join(ep, "audio/words.json"), encoding="utf-8"))
    for sid, s in SEGS.items():
        if s["src"] is None:
            continue
        src = voices[s["src"]]
        # cut inside the silences: never reach into the previous or next word of the same take,
        # otherwise the start of the next word is heard twice (end of this segment + start of the next)
        ws = words[s["src"]]
        prev_end = max([w[2] for w in ws if w[2] <= s["src_start"] + 0.02] or [0.0])
        next_start = min([w[1] for w in ws if w[1] >= s["src_end"] - 0.02] or [len(src) / SR])
        a_t = max(prev_end + 0.01, s["src_start"] - 0.03)
        b_t = min(next_start - 0.015, s["src_end"] + 0.08)
        a, b = int(a_t * SR), int(b_t * SR)
        at(voice, s["start"] - (s["src_start"] - a_t), fade(src[a:b], 0.006, 0.025))

    S = SEGS
    cues = [
        ("pop", 0.02, -10), ("pop", 0.3, -13),
        ("sizzle", SH["e02_kueche"]["start"], -16), ("whoosh", shot_t("e02_kueche", word_frame("narrator", 5.36)) - 0.1, -16),
        ("pop", shot_t("e02_kueche", word_frame("narrator", 5.36) + 14), -12),
        ("ding", shot_t("e02_kueche", word_frame("narrator", 6.83) + 2), -14),
        ("sniff2", SH["e03_stuhl"]["start"] + 0.1, -10),
        ("breath", SH["e03_stuhl"]["start"] + 0.4, -14), ("breath", SH["e03_stuhl"]["start"] + 2.3, -11),
        ("magic", SH["e05_tafel"]["start"] + 0.2, -16),
        ("pop", shot_t("e05_tafel", word_frame("narrator", 13.72)), -8), ("riser", SEGS["L2"]["start"] - 1.2, -14),
        ("whoosh", SH["e07_strecken"]["start"] + 0.42, -12),
        ("partyhorn", SEGS["L3"]["start"] + 0.75, -10), ("cheer", SEGS["L3"]["start"] + 0.8, -20),
        ("creak", shot_t("e10_tuer", word_frame("narrator", 21.04) - 2), -6),
        ("heartbeat", SEGS["L5"]["start"] - 0.1, -12),
        ("ding", SEGS["O2"]["end"] - 0.5, -12),
        ("magic", SEGS["N8"]["start"], -12), ("horn", SEGS["N8"]["start"] + 2.3, -14),
        ("pop", S["END"]["start"] + 0.05, -10), ("pop", S["END"]["start"] + 0.35, -13),
        ("pop", S["END"]["start"] + 0.55, -13), ("pop", S["END"]["start"] + 0.75, -13),
    ]
    for i in range(10):  # board drips
        cues.append(("drip", shot_t("e05_tafel", word_frame("narrator", 11.96) - 4 + i * 2 + 4), -16 - (i % 3) * 2))
    for i, dt in enumerate(WA_TIMES):  # whatsapp joins
        cues.append(("bloop", SH["e09_whatsapp"]["start"] + dt, -14))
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
    pts = [(S["e01_schule"]["start"] + 1.0, 100), (S["e02_kueche"]["start"] + 2.3, 100),
           (S["e02_kueche"]["start"] + 2.6, 80), (S["e03_stuhl"]["start"] + 2.4, 80),
           (S["e03_stuhl"]["start"] + 2.8, 55), (S["e05_tafel"]["start"] + 0.8, 55),
           (S["e05_tafel"]["start"] + 1.1, 38), (S["e05_tafel"]["start"] + 2.6, 38),
           (S["e05_tafel"]["start"] + 2.9, 21), (S["e07_strecken"]["start"] + 0.4, 21),
           (S["e07_strecken"]["start"] + 0.7, 9), (S["e09_whatsapp"]["start"] + 2.0, 9),
           (S["e09_whatsapp"]["start"] + 2.4, 2), (S["e12_caterer"]["start"] + 0.6, 2),
           (S["e12_caterer"]["start"] + 1.0, 40), (S["e14_liebe"]["start"] + 0.9, 40),
           (S["e14_liebe"]["start"] + 1.2, 75), (S["e15_pilzgarten"]["start"] + 2.0, 75),
           (S["e15_pilzgarten"]["start"] + 2.4, 100)]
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
    if t >= SH["e01_schule"]["end"]:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    lines = [("WENN DU AUF PILZEN BIST", WHITE), ("UND ELTERNABEND", YELLOW), ("HAST", YELLOW)]
    for i, (txt, col) in enumerate(lines):
        size = fit_size(txt, int(84 * s), W * 0.92)
        stroke_text(d, (W // 2, 330 + i * 92), txt, size, col, stroke=8)


def draw_trip(img, t):
    """Pilz-Trip: RGB split + slow hue wobble from the chair shot until Opa's 'Liebe'."""
    if not (SH["e03_stuhl"]["start"] + 0.3 <= t < SH["e15_pilzgarten"]["start"]):
        return img
    k = min(1.0, (t - SH["e03_stuhl"]["start"] - 0.3) / 1.0)
    a = np.asarray(img).astype(np.int16)
    off = int(round(4 + 3 * math.sin(t * 2.1))) if k > 0 else 0
    out = a.copy()
    if off:
        out[:, off:, 0] = a[:, :-off, 0]
        out[:, :-off, 2] = a[:, off:, 2]
    # gentle rainbow tint drifting across the frame
    ys = np.linspace(0, 1, a.shape[0])[:, None]
    ph = t * 0.9
    tint = np.stack([np.sin(2 * np.pi * (ys + ph)), np.sin(2 * np.pi * (ys + ph + 1 / 3)),
                     np.sin(2 * np.pi * (ys + ph + 2 / 3))], -1) * 14 * k
    out[..., :3] = np.clip(out[..., :3] + tint, 0, 255)
    return Image.fromarray(out.astype(np.uint8), img.mode)


def draw_whatsapp(img, t):
    s9 = SH["e09_whatsapp"]
    if not (s9["start"] + 0.6 <= t < s9["end"]):
        return
    age = t - s9["start"] - 0.6
    full = img
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))  # drawn full size, pasted small below du's face
    d = ImageDraw.Draw(img)
    x0, y0, w, h = 160, 300, 760, 700
    k = ease_pop(age, 0.12, 1.1)
    d.rounded_rectangle((x0 - 10, y0 - 10, x0 + w + 10, y0 + h + 10), 60, fill=(20, 20, 20))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 52, fill=(236, 229, 221))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + 150), 52, fill=(7, 94, 84))
    d.rectangle((x0, y0 + 70, x0 + w, y0 + 150), fill=(7, 94, 84))
    d.ellipse((x0 + 30, y0 + 35, x0 + 110, y0 + 115), fill=(255, 210, 120))
    d.text((x0 + 70, y0 + 77), "🍄" if False else "W", font=_font(50), fill=(60, 40, 20), anchor="mm")
    d.text((x0 + 135, y0 + 60), "DIE WÄNDE HABEN GEFÜHLE", font=_font(fit_size("DIE WÄNDE HABEN GEFÜHLE", 44, w - 160)),
           fill=WHITE, anchor="lm")
    n_mem = 1 + sum(1 for x in WA_TIMES if t >= s9["start"] + x) * 3 + (1 if t > s9["start"] + 3.3 else 0)
    d.text((x0 + 135, y0 + 112), f"{min(27, n_mem)} Mitglieder", font=_font(32), fill=(200, 230, 220), anchor="lm")
    f = _font(38)
    names = ["MAMA VON LEON", "PAPA VON EMMA", "FRAU SCHRÖDER", "OMA VON BEN", "MAMA VON MIA", "PAPA VON FINN",
             "HAUSMEISTER", "DER BEAMER"]
    y = y0 + 190
    shown = [nm for x, nm in zip(WA_TIMES, names) if t >= s9["start"] + x]
    for nm in shown[-6:]:
        txt = f"{nm} IST BEIGETRETEN"
        tw = f.getlength(txt)
        bw = int(tw + 50)
        bx = x0 + (w - bw) // 2
        d.rounded_rectangle((bx, y, bx + bw, y + 62), 26, fill=(225, 245, 254))
        d.text((bx + bw // 2, y + 33), txt, font=f, fill=(60, 70, 80), anchor="mm")
        y += 80
    card = img.crop((x0 - 10, y0 - 10, x0 + w + 10, y0 + h + 10))
    sc = 0.74 * k
    card = card.resize((int(card.width * sc), int(card.height * sc)), Image.LANCZOS)
    full.alpha_composite(card, (W // 2 - card.width // 2, 1290))


def draw_stamp(img, t):
    t0 = SEGS["L3"]["start"] + 0.7
    if not (t0 <= t < SH["e08_glueckwunsch"]["end"]):
        return
    k = ease_pop(t - t0, 0.12, 1.6)
    st = Image.new("RGBA", (900, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    d.rounded_rectangle((8, 8, 892, 212), 30, outline=(230, 40, 60), width=16)
    d.text((450, 118), "ELTERNSPRECHER", font=_font(112), fill=(230, 40, 60), anchor="mm")
    st = st.rotate(-9, expand=True, resample=Image.BICUBIC)
    st = st.resize((int(st.width * k), int(st.height * k)), Image.LANCZOS)
    img.alpha_composite(st, (W // 2 - st.width // 2, 420 - st.height // 2))


def draw_later(img, t):
    t0 = SEGS["N8"]["start"]
    if not (t0 <= t < t0 + 1.6):
        return
    d = ImageDraw.Draw(img)
    k = ease_pop(t - t0, 0.12, 1.3)
    d.rounded_rectangle((W // 2 - 380, 330, W // 2 + 380, 470), 30, fill=(25, 30, 60))
    stroke_text(d, (W // 2, 402), "2 WOCHEN SPÄTER", int(80 * k), YELLOW, stroke=6)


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
    opts = ["OPA HEINZ BEIM BEWERBUNGSGESPRÄCH", "OPA HEINZ VOR GERICHT", "FAMILIENFEIER AUF LACHGAS"]
    for i, o in enumerate(opts):
        ti = 0.3 + i * 0.2
        if age < ti:
            break
        y = y0 + 170 + i * 110
        d.ellipse((x0 + 40, y - 34, x0 + 108, y + 34), fill=(255, 212, 0))
        d.text((x0 + 74, y + 3), str(i + 1), font=_font(50), fill=(25, 30, 60), anchor="mm")
        size = fit_size(o, 46, w - 170)
        d.text((x0 + 135, y + 3), o, font=_font(size), fill=WHITE, anchor="lm")
    if age > 0.9:
        d.text((W // 2, y0 + 500), "KOMMENTIER 1, 2 ODER 3 ↓", font=_font(52), fill=(90, 230, 120), anchor="mm")


# ----------------------------------------------------------------- video ---
def frame_for(t):
    for s in SHOTS:
        if s["start"] <= t < s["end"] or s is SHOTS[-1]:
            f = min(s["frames"], int((t - s["start"]) * T.FPS) + 1)
            return s["shot"], max(1, f)


_cache = {}


def base_image(t):
    shot, f = frame_for(t)
    p = os.path.join(PROJ, "renders/ep02", shot, f"{f:04d}.png")
    if not os.path.exists(p) and f > 1:  # rendered on twos: hold the previous frame
        p = os.path.join(PROJ, "renders/ep02", shot, f"{f - 1:04d}.png")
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
    draw_whatsapp(img, t)
    draw_stamp(img, t)
    draw_later(img, t)
    draw_end(img, t)
    if t < SEGS["END"]["start"]:
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep02_elternabend.mp4")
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
