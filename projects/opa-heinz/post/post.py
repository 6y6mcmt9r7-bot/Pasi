"""EP01 post: audio mix + overlays (captions, Normal-o-Meter, chat, signs, end card) + encode.

Usage: python3 post.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
ep_dir holds audio/{narrator,pruefer,opa}.mp3, audio/words.json, audio/sfx/*.wav;
renders are read from <project>/renders/shots/<shot>/NNNN.png.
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
import timeline as T  # noqa: E402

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

HIGHLIGHT = {"OPA", "HEINZ", "FÜHRERSCHEINPRÜFUNG", "NORMAL", "EASY", "SPIEGEL", "DREI", "BRILLE", "FÜNFZIG",
             "AUTOBAHN", "AUGEN", "SITZHEIZUNG", "REGELT", "ROLLATOR", "FAHRLEHRER", "1971", "GLÜCKWUNSCH",
             "BESTANDEN", "KEGELN", "KEINE", "PRÜFER", "DURCHGEMACHT"}


def _font(size, path=FONT):
    return ImageFont.truetype(path, size)


# ------------------------------------------------------------------ words ---
def caption_words(ep):
    words = json.load(open(os.path.join(ep, "audio/words.json")))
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


def mix(ep):
    voices = {k: load_mp3(os.path.join(ep, f"audio/{k}.mp3")) for k in ("narrator", "pruefer", "opa")}
    sfx = {f[:-4]: load_wav(os.path.join(ep, "audio/sfx", f)) for f in os.listdir(os.path.join(ep, "audio/sfx"))}
    voice = np.zeros(int((TOTAL + 0.5) * SR), np.float32)
    fx = np.zeros_like(voice)
    words = json.load(open(os.path.join(ep, "audio/words.json")))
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
        ("pop", 0.02, -10), ("sniff", shot_t("s01_couch", 3), -3), ("sniff2", shot_t("s01_couch", 15), -4),
        ("pop", 0.3, -13),
        ("ding", S["N4"]["start"] + 0.07, -12),
        ("pop", shot_t("s05_glasses", 13), -10),
        ("car_pass", shot_t("s06_autobahn50", 1), -6), ("car_pass", shot_t("s06_autobahn50", 30), -9),
        ("pop", S["N6"]["start"] + 0.9, -12),
        ("riser", S["N7"]["start"] - 0.3, -10), ("heartbeat", shot_t("s07_pruefer_stare", 18), -7),
        ("alarm", S["P2"]["end"] - 0.05, -13),
        ("bloop", shot_t("s10_du_phone", 3), -12), ("bloop", shot_t("s10_du_phone", 9), -12),
        ("bloop", S["N9b"]["start"] + 0.05, -10), ("ding", S["N9b"]["start"] + 0.4, -14),
        ("whoosh", S["O1"]["start"] - 0.35, -14),
        ("horn", S["N11"]["start"], -12), ("cheer", S["N11"]["start"] + 0.1, -15),
        ("roll", shot_t("s18_kegeln", 22), -9), ("strike", shot_t("s18_kegeln", 40) - 0.01, -6),
        ("cheer", shot_t("s18_kegeln", 41), -17),
        ("pop", S["END"]["start"] + 0.05, -10), ("pop", S["END"]["start"] + 0.35, -13),
        ("pop", S["END"]["start"] + 0.55, -13), ("pop", S["END"]["start"] + 0.75, -13),
    ]
    for f in (13, 21, 29, 37, 45):
        cues.append(("squeak", shot_t("s04_mirrors", f), -15))
    cues.append(("knock", shot_t("s12_rollator", 35), -4))
    for name, t0, g in cues:
        at(fx, t0, sfx[name], g)
    # beds: engine inside the car, road outside
    inside = ["s04_mirrors", "s05_glasses", "s07_pruefer_stare", "s08_du_sitzheizung", "s09_pruefer_keine",
              "s10_du_phone", "s13_pruefer_wer", "s14_opa_fahrlehrer", "s15_pruefer_seitwann", "s16_opa_1971"]
    eng = sfx["engine"]
    for sh in inside:
        s = SH[sh]
        seg = np.resize(eng, int((s["end"] - s["start"]) * SR))
        at(fx, s["start"], fade(seg, 0.08, 0.08), -24)
    for sh in ("s06_autobahn50", "s12_rollator"):
        s = SH[sh]
        n = np.resize(sfx["road"], int((s["end"] - s["start"]) * SR))
        at(fx, s["start"], fade(n, 0.08, 0.08), -20)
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
    pts = [(S["s03_du_normal"]["start"], 100), (S["s04_mirrors"]["start"] + 1.6, 100),
           (S["s04_mirrors"]["start"] + 2.2, 74), (S["s05_glasses"]["start"] + 1.0, 74),
           (S["s05_glasses"]["start"] + 1.3, 52), (S["s06_autobahn50"]["start"] + 1.0, 52),
           (S["s06_autobahn50"]["start"] + 1.3, 31), (S["s07_pruefer_stare"]["start"] + 1.5, 31),
           (S["s07_pruefer_stare"]["start"] + 1.8, 20), (S["s08_du_sitzheizung"]["start"] + 0.5, 20),
           (S["s08_du_sitzheizung"]["start"] + 0.8, 12), (SEGS["P2"]["end"] - 0.3, 12),
           (SEGS["P2"]["end"], 3), (S["s14_opa_fahrlehrer"]["start"] + 1.0, 3),
           (S["s14_opa_fahrlehrer"]["start"] + 1.4, 45), (S["s15_pruefer_seitwann"]["start"] + 0.5, 45),
           (S["s15_pruefer_seitwann"]["start"] + 0.7, 30), (S["s16_opa_1971"]["start"] + 1.8, 30),
           (S["s16_opa_1971"]["start"] + 2.3, 85), (S["s17_bestanden"]["start"], 85),
           (S["s17_bestanden"]["start"] + 0.4, 100)]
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
    if v < 25:
        col = (235, 40, 40)
    elif v < 60:
        col = (255, 190, 0)
    else:
        col = (40, 210, 80)
    blink = v < 8 and int(t * 6) % 2 == 0
    d.rounded_rectangle((x0 - 8, y0 - 8, x0 + w + 8, y0 + h + 8), 22, fill=BLACK)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 16, fill=(60, 60, 60))
    if v > 0.5:
        d.rounded_rectangle((x0, y0, x0 + max(32, int(w * v / 100)), y0 + h), 16,
                            fill=(255, 255, 255) if blink else col)
    stroke_text(d, (W // 2, y0 - 42), "NORMAL-O-METER", 48, WHITE, stroke=6)
    stroke_text(d, (W // 2, y0 + h // 2 + 3), f"{int(round(v))}%", 50, WHITE, stroke=6)


def draw_title(img, t):
    if t >= SH["s01_couch"]["end"]:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    lines = [("WENN DU AUF SCHEMM BIST", WHITE), ("UND FÜHRERSCHEIN-", YELLOW), ("PRÜFUNG HAST", YELLOW)]
    for i, (txt, col) in enumerate(lines):
        size = fit_size(txt, int(84 * s), W * 0.92)
        stroke_text(d, (W // 2, 210 + i * 92), txt, size, col, stroke=8)


def draw_sniff(img, t):
    t0 = shot_t("s01_couch", 4) - 0.05
    if t0 <= t < t0 + 0.9:
        d = ImageDraw.Draw(img)
        s = ease_pop(t - t0, 0.12, 1.4)
        stroke_text(d, (W // 2 - 120, int(H * 0.47)), "*SNIFF*", int(90 * s), WHITE, stroke=8)


def draw_speed_sign(img, t):
    s = SH["s06_autobahn50"]
    t0 = SEGS["N6"]["start"] + 0.9
    if not (t0 <= t < s["end"]):
        return
    d = ImageDraw.Draw(img)
    k = ease_pop(t - t0, 0.15, 1.3)
    r = int(150 * k)
    cx, cy = W - 230, 470
    d.ellipse((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), fill=BLACK)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(220, 30, 30))
    ri = int(r * 0.78)
    d.ellipse((cx - ri, cy - ri, cx + ri, cy + ri), fill=WHITE)
    d.text((cx, cy + 6), "50", font=_font(int(150 * k)), fill=BLACK, anchor="mm")
    stroke_text(d, (cx, cy + r + 50), "AUTOBAHN", 54, YELLOW, stroke=6)


def draw_chat(img, t):
    s10, s11 = SH["s10_du_phone"], SH["s11_heinz_regelt"]
    if not (s10["start"] <= t < s11["end"]):
        return
    d = ImageDraw.Draw(img)
    x0, y0, w, h = 200, 330, 680, 620
    d.rounded_rectangle((x0 - 10, y0 - 10, x0 + w + 10, y0 + h + 10), 60, fill=(20, 20, 20))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), 52, fill=(245, 245, 245))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + 120), 52, fill=(46, 125, 50))
    d.rectangle((x0, y0 + 60, x0 + w, y0 + 120), fill=(46, 125, 50))
    d.ellipse((x0 + 30, y0 + 25, x0 + 100, y0 + 95), fill=(255, 230, 180))
    d.text((x0 + 65, y0 + 62), "H", font=_font(48), fill=(60, 40, 20), anchor="mm")
    d.text((x0 + 125, y0 + 62), "Opa Heinz", font=_font(52), fill=WHITE, anchor="lm")
    f = _font(42)
    msgs = [(shot_t("s10_du_phone", 3), "me", "OPA NOTFALL"),
            (shot_t("s10_du_phone", 9), "me", "PRÜFER SCHAUT KOMISCH"),
            (SEGS["N9b"]["start"] + 0.05, "him", "▶ ıllıılı  4:37"),
            (SEGS["N9b"]["start"] + 0.4, "him", "HEINZ REGELT")]
    y = y0 + 160
    for t0, who, txt in msgs:
        if t < t0:
            break
        font = f if "▶" not in txt else _font(42, SYM)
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


def draw_redflash(img, t):
    t0 = SEGS["P2"]["end"] - 0.05
    if t0 <= t < t0 + 0.7:
        a = int(110 * (0.5 + 0.5 * math.cos((t - t0) * 2 * math.pi * 3)))
        ov = Image.new("RGBA", (W, H), (230, 20, 20, a))
        img.alpha_composite(ov)


def draw_stamp(img, t):
    t0 = SEGS["N11"]["start"] + 0.9
    if not (t0 <= t < SH["s17_bestanden"]["end"]):
        return
    k = ease_pop(t - t0, 0.12, 1.6)
    st = Image.new("RGBA", (760, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    d.rounded_rectangle((8, 8, 752, 212), 30, outline=(30, 200, 70), width=16)
    d.text((380, 118), "BESTANDEN", font=_font(130), fill=(30, 200, 70), anchor="mm")
    st = st.rotate(-10, expand=True, resample=Image.BICUBIC)
    st = st.resize((int(st.width * k), int(st.height * k)), Image.LANCZOS)
    img.alpha_composite(st, (W // 2 - st.width // 2, 330 - st.height // 2 + 100))


def draw_end(img, t):
    t0 = SEGS["END"]["start"]
    if t < t0:
        return
    age = t - t0
    img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(min(1, age / 0.2) * 90))))
    d = ImageDraw.Draw(img)
    k = ease_pop(age, 0.15, 1.2)
    stroke_text(d, (W // 2, 300), "FOLGEN, DAMIT DU'S NICHT VERPASST", fit_size("FOLGEN, DAMIT DU'S NICHT VERPASST", int(56 * k), W * 0.9), WHITE, 6)
    x0, y0, w = 110, 1130, 860
    d.rounded_rectangle((x0 - 10, y0 - 10, x0 + w + 10, y0 + 560), 40, fill=(255, 212, 0))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + 550), 34, fill=(25, 30, 60))
    stroke_text(d, (W // 2, y0 + 70), "WAS KOMMT ALS NÄCHSTES?", 62, YELLOW, 6)
    opts = ["OPA HEINZ BEIM BEWERBUNGSGESPRÄCH", "ELTERNABEND AUF PILZEN", "OPA HEINZ VOR GERICHT"]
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
    p = os.path.join(PROJ, "renders/shots", shot, f"{f:04d}.png")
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
    img = base_image(t).convert("RGBA")
    draw_redflash(img, t)
    draw_title(img, t)
    draw_sniff(img, t)
    draw_meter(img, t)
    draw_speed_sign(img, t)
    draw_chat(img, t)
    draw_stamp(img, t)
    draw_end(img, t)
    if t < SEGS["END"]["start"]:
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep01_fuehrerschein.mp4")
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
