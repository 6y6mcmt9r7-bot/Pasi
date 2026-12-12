"""EP14 post (Ketamin im Schwimmbad, EP01 style, extra silly): audio mix + overlays + encode.

Overlays: word captions, Normal-o-Meter, title, Opa name card, Ketamin look (cool violet glow breathing slowly at the
frame edges, a soft double image drifting in and out, richer colours, slow sway – no warping) from the sniff to the
end, 'EASY' / 'SEESTERN-MODUS' / '87 JAHRE' tags, suspense vignette on the ten-metre board, red pulses + 'RUNTER DA!'
stamp, chat, stamps (SEIT 1971, ARSCHBOMBE!, SEESTERN-GYMNASTIK!), '10 MINUTEN SPAETER', end card with the poll.
'Alles ist ganz weit weg' gets an echo. Mix in the EP10 balance: indoor pool ambience throughout, a lazy bossa loop
for the slow ketamine flirt, tension drone + ticking + heartbeat on the board, a beach-party track from the moment
Opa rides up the ladder.

Usage: python post_ep14.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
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
import timeline_ep14 as T  # noqa: E402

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
HIGHLIGHT = {"OPA", "HEINZ", "KETAMIN", "WEIT", "WEG", "SENIORENSCHWIMMEN", "NORMAL", "EASY", "BEINE", "ANDERS",
             "RAND", "SPRINGEN", "SEESTERN", "ARME", "HOCH", "TRAINERIN", "SCHÖNE", "FRAU", "LANGSAM", "GENIESSE",
             "GENIEßE", "ZEHNER", "HOCHGEKOMMEN", "RUNTER", "SOFORT", "REGELT", "LEITER", "SCHWIMMFLÜGELN",
             "TURMSPRINGER", "1971", "ARSCHBOMBE", "ZEHN", "PUNKTE", "MANN", "NAH", "SEESTERN-GYMNASTIK", "DIENSTAG"}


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


def wt(w):
    return word_t("trainerin", w)


def wb(w):
    return word_t("bademeister", w)


def shot_t(shot, frame):
    return SH[shot]["start"] + (frame - 1) / FPS


def shot_f(shot, t):
    """Frame number inside a shot for a timeline time (same rounding as shots_ep09.word_f)."""
    return int(round((t - SH[shot]["start"]) * FPS)) + 1


# key moments (must match shots_ep14)
T_OPA1 = wn(0.52)
T_K = wn(1.08)
T_WEIT = wn(3.60)
T_SEN = wn(5.56)
T_NORMAL = wn(7.0)
T_EASY = wn(8.04)
T_BEINE = wn(8.80)
T_SPLASH1 = SEGS["N6"]["end"] + 3 / FPS
T_EY = wb(0.08)
T_SEE = wn(10.80)
T_ARME = wt(1.12)
T_HOCH = wt(1.44)
T_UNDOPA = wn(11.84)
T_KLAERT = wn(12.72)
T_FRAU = wo(0.96)
T_HIER = wo(2.8)
T_LANGSAMG = wt(4.08)
T_GENIESSE = wo(5.88)
T_ZEHNER = wn(14.80)
T_HOCHGEK = wn(15.97)
T_RUNTER = wb(2.373)
T_SOFORT = wb(3.12)
T_REG = SEGS["N13"]["start"]
T_LEITER = wn(20.16)
T_OPA2 = SH["s18_leiter"]["start"]
T_OPA3 = wn(20.96)
T_FLUEGEL = wn(22.12)
T_WER = wb(4.64)
T_TURM = wo(7.52)
T_1971 = wo(8.96)
T_BOMBE = wo(11.2)
T_LAND = SEGS["O7"]["end"] + 12 / FPS
T_ZEHN = wb(6.08)
T_MANN = wt(5.456)
T_LATER = wn(23.24)
T_HACH = wt(7.27)
T_NAH = wn(26.32)
T_GYM = wo(12.4)
T_DIENSTAG = wo(14.12)
T_JEDEM = SH["s26_dienstag"]["start"]
T_SUS0 = SH["s13_zehner"]["start"]
T_UPS = T_RUNTER         # (names used by the shared code below)
T_SCHRANK = T_OPA2
T_DISCO2 = T_JEDEM
T_LSD = T_K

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
    voices = {k: load_audio(os.path.join(ep, f"audio/{k}.mp3")) for k in ("narrator", "opa", "trainerin", "bademeister")}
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
        if sid == "N2":   # 'Alles ist ganz weit weg' – drifting echo
            e = np.zeros(len(clip) + int(1.2 * SR), np.float32)
            e[:len(clip)] += clip
            for k, (dl, g) in enumerate(((0.28, 0.42), (0.56, 0.26), (0.84, 0.14))):
                i0 = int(dl * SR)
                e[i0:i0 + len(clip)] += clip * g
            clip = fade(e, 0.0, 0.4)
        vg = {"O1": 3.5, "O2": 3.5, "O3": 4.0, "O4": 4.0, "G2": 2.5, "G4": 4.5, "N18": 2.5, "G3": 3.0, "B4": 3.5, "N17": 2.0}.get(sid, 0.0)
        at(voice, s["start"] - (s["src_start"] - a_t), clip, vg)

    fr = shot_t
    f_end = shot_f("s26_dienstag", SEGS["END"]["start"])
    S_ = lambda k: SH[k]["start"]  # noqa: E731
    cues = [
        ("pop", T_OPA1 - 0.1, -17), ("sniff", T_K - 0.2, -11), ("sniff", T_K + 4 / FPS - 0.1, -12),
        ("magic", T_K + 0.35, -17),
        ("whoosh", T_WEIT - 0.5, -15), ("riser", T_WEIT - 0.9, -20),
        ("whistle", T_SEN + 0.3, -22), ("smallcheer", S_("s03_senioren") + 0.1, -26),
        ("pop", T_NORMAL + 2 / FPS, -15), ("ding", T_EASY + 12 / FPS, -13),
        ("boing", T_BEINE + 0.05, -17), ("whoosh", T_SPLASH1 - 0.35, -16), ("splash", T_SPLASH1 - 0.03, -11),
        ("whistle", T_EY - 0.32, -13), ("whistle", SEGS["B1b"]["end"] + 0.03, -16),
        ("magic", T_SEE - 0.1, -17), ("splash", S_("s07_seestern") + 0.1, -24),
        ("pop", T_HOCH, -15), ("smallcheer", T_HOCH + 0.2, -24),
        ("bloop", T_UNDOPA, -15), ("ding", T_KLAERT, -15),
        ("kiss", T_FRAU + 0.25, -16), ("kiss", T_HIER + 0.3, -17), ("magic", T_LANGSAMG - 0.4, -21),
        ("kiss", T_GENIESSE + 0.3, -14), ("magic", T_GENIESSE + 0.1, -19),
        ("tick", T_SUS0, -14), ("heartbeat", T_SUS0 + 0.2, -14), ("heartbeat", T_SUS0 + 1.1, -13),
        ("heartbeat", T_HOCHGEK - 0.3, -12), ("heartbeat", T_HOCHGEK + 0.6, -12), ("riser", T_RUNTER - 2.4, -17),
        ("whistle", T_RUNTER - 0.3, -13), ("boom", T_SOFORT, -18), ("whistle", SEGS["B2a"]["end"] + 0.03, -15),
        ("gasp", T_SOFORT + 0.45, -18),
        ("bloop", fr("s16_chat", 2), -15), ("bloop", fr("s16_chat", 9), -15), ("bloop", fr("s16_chat", 16), -15),
        ("bloop", T_REG + 0.05, -13), ("ding", T_REG + 0.4, -15),
        ("riser", T_OPA2 - 0.6, -15), ("honk", fr("s18_leiter", 12), -10), ("honk", fr("s18_leiter", 26), -10),
        ("honk", fr("s18_leiter", 31), -11),
        ("whoosh", T_OPA3 - 0.15, -12), ("honk", T_OPA3 + 3 / FPS, -9), ("honk", T_OPA3 + 8 / FPS, -11),
        ("smallcheer", T_OPA3 + 0.3, -22), ("ding", T_FLUEGEL + 0.25, -14),
        ("gasp", S_("s20_werbistdu") + 0.02, -17),
        ("ding", T_TURM + 2 / FPS, -13), ("whoosh", T_1971 - 0.1, -14), ("honk", T_1971 + 4 / FPS, -10),
        ("cheer", T_1971 + 0.4, -22),
        ("whoosh", T_BOMBE + 0.1, -11), ("riser", T_BOMBE - 0.3, -17), ("bigsplash", T_LAND - 0.03, -9),
        ("boom", T_LAND, -19), ("cheer", T_LAND + 0.6, -20),
        ("ding", T_ZEHN + 0.3, -13),
        ("kiss", T_MANN - 0.3, -14), ("magic", T_MANN + 0.2, -18),
        ("whoosh", T_LATER - 0.05, -14), ("kiss", T_HACH + 0.05, -15), ("magic", T_NAH - 0.3, -17),
        ("splash", S_("s26_dienstag") + 0.05, -20), ("smallcheer", T_JEDEM + 0.2, -21),
        ("whistle", T_GYM - 0.35, -14),
        ("honk", T_DIENSTAG + 4 / FPS, -8), ("honk", T_DIENSTAG + 9 / FPS, -9),
        ("cheer", T_DIENSTAG + 0.3, -19),
        ("honk", fr("s26_dienstag", f_end + 10), -7), ("honk", fr("s26_dienstag", f_end + 15), -8),
        ("pop", SEGS["END"]["start"] + 0.05, -14), ("pop", SEGS["END"]["start"] + 0.35, -17),
        ("pop", SEGS["END"]["start"] + 0.55, -17), ("pop", SEGS["END"]["start"] + 0.75, -17),
    ]
    # indoor pool ambience under everything
    run = sfx["poolamb"]
    n_c = int(TOTAL * SR)
    while len(run) < n_c:
        run = np.concatenate([run, sfx["poolamb"]])
    at(fx, 0.0, fade(run[:n_c], 0.3, 1.0), -25)
    for name, t0, g in cues:
        at(fx, t0, sfx[name], g)
    # music beds (EP10 levels): saloon piano until the measurement, drone through it, ragtime from the lift on
    mus = np.zeros_like(voice)

    def bed(name, t0, t1, gain, fin=0.05, fout=0.3, offset=0.0):
        x = sfx[name]
        rms = np.sqrt(np.mean(x[int(offset * SR):int((offset + 8) * SR)] ** 2))
        n_e = int((t1 - t0) * SR)
        run = x[int(offset * SR):]
        while len(run) < n_e:
            run = np.concatenate([run, x])
        at(mus, t0, fade(run[:n_e] / max(1e-6, rms) * 0.1, fin, fout), gain)
    bed("bossa", 0.0, T_SUS0 + 0.05, -16, 0.01, 0.4)
    bed("drone", S_("s12_geniesse") + 1.5, T_RUNTER, -20, 0.8, 0.02)
    bed("drone", T_SOFORT + 0.6, T_OPA2, -23, 0.4, 0.1, offset=12.0)
    bed("beach", T_OPA2 - 0.05, TOTAL, -16, 0.05, 1.0, offset=0.0)
    env = np.abs(voice)
    k = int(0.05 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    duck = 1 - 0.3 * np.clip(env / 0.05, 0, 1)
    mduck = 1 - 0.72 * np.clip(env / 0.04, 0, 1)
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
    pts = [(S["s03_senioren"]["start"] + 0.2, 30), (T_NORMAL, 30), (T_EASY, 30), (T_EASY + 0.3, 55),
           (T_SPLASH1, 55), (T_SPLASH1 + 0.3, 15), (T_SEE, 15), (T_SEE + 0.3, 10), (T_SUS0, 10), (T_ZEHNER, 5),
           (T_SOFORT, 1), (T_OPA3, 1), (T_OPA3 + 0.3, 20), (T_TURM, 20), (T_1971 + 0.3, 70), (T_LAND, 70),
           (T_LAND + 0.3, 85), (T_NAH, 85), (T_NAH + 0.3, 100)]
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
    if t >= SH["s02_weitweg"]["end"] - 0.1:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    for i, (txt, col) in enumerate([("WENN DU AUF KETAMIN BIST", WHITE), ("UND INS SCHWIMMBAD", YELLOW), ("MUSST", YELLOW)]):
        stroke_text(d, (W // 2, 330 + i * 96), txt, fit_size(txt, int(88 * s), W * 0.92), col, stroke=8)


def draw_namecard(img, t):
    """Opa's card in the opening JGA shot."""
    t0 = T_OPA1 + 0.05
    t1 = SH["s01_ketamin"]["end"] - 0.05
    if not (t0 <= t < t1):
        return
    age, rem = t - t0, t1 - t
    x = int(-900 * (1 - min(1, age / 0.18)) ** 2) + (int(-900 * (1 - rem / 0.18) ** 2) if rem < 0.18 else 0)
    card = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((60, 20, 900, 200), 30, fill=YELLOW, outline=BLACK, width=8)
    d.text((110, 112), "OPA HEINZ", font=_font(120), fill=NAVY, anchor="lm")
    d.rounded_rectangle((90, 190, 1000, 290), 24, fill=NAVY, outline=BLACK, width=6)
    sub = "87 JAHRE - FLIRTET SEIT 1971"
    d.text((545, 242), sub, font=_font(fit_size(sub, 58, 860)), fill=WHITE, anchor="mm")
    img.alpha_composite(card, (x, 1330))


# -------------------------------------------------------------- LSD look ---
def lsd_amount(t):
    if T_LSD - 0.05 <= t < SEGS["END"]["start"] + 0.3:
        return min(1.0, (t - T_LSD + 0.05) / 0.4)
    return 0.0


def _hue(h):
    h = h % 1.0
    i = int(h * 6)
    f = h * 6 - i
    q, p = 1 - f, f
    return [(1, p, 0), (q, 1, 0), (0, 1, p), (0, q, 1), (p, 0, 1), (1, 0, q)][i % 6]


def lsd(img, t):
    """Ketamin, gently: richer cool colours, a violet glow at the frame edges breathing slowly, and a soft double
    image that drifts in and out (dissociation) – colour/blend only, no warping."""
    k = lsd_amount(t)
    if k <= 0:
        return img
    out = np.asarray(img.convert("RGB")).astype(np.float32)
    g = out.mean(-1, keepdims=True)
    out = g + (out - g) * (1 + 0.28 * k)
    out = 128 + (out - 128) * (1 + 0.05 * k)
    ghost = 0.16 * k * (0.5 + 0.5 * math.sin(t * 1.1))
    if ghost > 0.01:
        dx = int(18 * math.sin(t * 0.7)) + 10
        sh = np.roll(out, dx, axis=1)
        out = out * (1 - ghost) + sh * ghost
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _VIG = np.clip((d - 0.78) / 0.5, 0, 1)[..., None]
    br = 0.5 + 0.5 * math.sin(t * 1.6)
    v = _VIG * (0.22 + 0.12 * br) * k
    edge = np.array([150, 90, 255], np.float32) * (0.8 + 0.2 * br) + 20
    out = out * (1 - v) + edge * v
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

_VIG = None


# ------------------------------------------------------------- hype layer ---
def beat_env(t):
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
        party = False
        if party:
            rnd = np.random.default_rng(int(t * FPS) + 3)
            amp = 6 + 10 * be
            dx, dy = rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)
    kk = lsd_amount(t)
    if kk:   # slow dreamy sway
        z += 0.03 * kk
        dx += 14 * kk * math.sin(t * 1.3)
        dy += 9 * kk * math.sin(t * 0.9 + 1.0)
    if T_SUS0 <= t < T_UPS:   # suspense: slow creeping push-in
        z += 0.07 * (t - T_SUS0) / (T_UPS - T_SUS0)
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
    tag(img, t, T_EASY + 0.15, SH["s04_normal"]["end"], "EASY", "100% ENTSPANNT", y=640, x=W // 2 - 160, rot=5)
    tag(img, t, T_SEE + 0.1, SH["s07_seestern"]["end"], "SEESTERN", "MODUS: AN", y=600, x=W // 2 + 160, rot=-5)
    tag(img, t, T_GENIESSE + 0.2, SH["s12_geniesse"]["end"], "87 JAHRE", "FLIRT-ERFAHRUNG", y=640, x=W // 2 - 150,
        rot=5)

def draw_suspense(img, t):
    """Darkening vignette while du strokes the emergency lever; red pulses when the stewardess screams."""
    t0, t1 = T_SUS0, T_UPS
    a = 0
    if t0 <= t < t1:
        a = int(110 * (t - t0) / (t1 - t0))
    elif T_UPS <= t < SH["s15_runter"]["end"]:
        a = 110
    if a:
        global _SVIG
        if _SVIG is None:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
            _SVIG = np.clip((d - 0.55) / 0.6, 0, 1)
        red = T_UPS <= t < SH["s15_runter"]["end"] and int((t - T_UPS) * 8) % 2 == 0
        col = (200, 0, 20) if red else (0, 0, 0)
        alpha = (_SVIG * (a + (40 if red else 0))).clip(0, 255).astype(np.uint8)
        ov = Image.new("RGBA", (W, H), col + (0,))
        ov.putalpha(Image.fromarray(alpha, "L"))
        img.alpha_composite(ov)
    if T_SOFORT <= t < SH["s15_runter"]["end"]:
        stamp(img, t, T_SOFORT + 0.05, SH["s15_runter"]["end"], "RUNTER DA!", RED, y=1350, rot=-6, size=110)

_SVIG = None


def draw_later(img, t):
    if not (T_LATER - 0.05 <= t < SH["s25_nah"]["start"] + 1.3):
        return
    d = ImageDraw.Draw(img)
    k = ease_pop(t - T_LATER, 0.14, 1.3)
    stroke_text(d, (W // 2, 420), "10 MINUTEN SPÄTER", int(96 * k), YELLOW, stroke=9)

def draw_chat(img, t):
    s10, s11 = SH["s16_chat"], SH["s17_regelt"]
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
    msgs = [(shot_t("s16_chat", 2), "me", "OPA NOTFALL"),
            (shot_t("s16_chat", 9), "me", "ZEHN METER"),
            (shot_t("s16_chat", 16), "me", "ICH BIN EIN SEESTERN"),
            (T_REG + 0.05, "him", "\u25b6 \u0131ll\u0131\u0131l\u0131  0:19"),
            (T_REG + 0.4, "him", "HEINZ REGELT")]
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
    stamp(img, t, T_1971 + 0.3, SH["s21_turmspringer"]["end"], "SEIT 1971", RED, y=430, rot=7)
    stamp(img, t, T_BOMBE + 0.05, SH["s22_arschbombe"]["end"], "ARSCHBOMBE!", (40, 90, 220), y=470, rot=-8, size=110)
    stamp(img, t, T_GYM + 0.1, SEGS["END"]["start"], "SEESTERN-GYMNASTIK!", (230, 60, 150), y=430, rot=-7, size=96)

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
    opts = ["AUF LACHGAS IM FITNESSSTUDIO", "AUF PILZEN IM BAUMARKT", "AUF SPEED BEIM BLUTSPENDEN"]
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
    p = os.path.join(PROJ, "renders/ep14", shot, f"{f:04d}.png")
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
    draw_suspense(img, t)
    draw_flash(img, t)
    draw_title(img, t)
    draw_later(img, t)
    draw_meter(img, t)
    draw_namecard(img, t)
    draw_tags(img, t)
    draw_chat(img, t)
    draw_stamps(img, t)
    draw_end(img, t)
    if t < SEGS["END"]["start"] and not (SH["s16_chat"]["start"] <= t < SH["s17_regelt"]["end"]):
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep14_schwimmbad.mp4")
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
