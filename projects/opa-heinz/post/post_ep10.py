"""EP10 post (3 Promille beim TÜV, EP01 style): audio mix + overlays + encode.

Overlays: word captions, Normal-o-Meter, title, Opa name card, drunk look (warm, soft, a slow sway of the frame and a
faint double image – no warping) from 'Drei Promille' until Opa rolls out (and lighter again at the end), 'EASY' tag,
'3,0 PROMILLE' readout, suspense vignette + red alarm pulses while the needle climbs, chat, stamps (SEIT 1971,
BESTANDEN), '2 STUNDEN SPÄTER', end card with the poll. Mix (quieter than EP09: SFX ~4 dB down, music ~6 dB down and
ducked harder under the voices): a happy accordion in the garage, a pulsing tension drone + ticking + heartbeat +
riser through the exhaust test, an alarm on the red, an accordion loop from Opa's roll-out to the end.

Usage: python post_ep10.py <ep_dir> [--audio-only] [--preview SECONDS_LIST]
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
import timeline_ep10 as T  # noqa: E402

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
HIGHLIGHT = {"OPA", "HEINZ", "EIERLIKÖR", "DREI", "PROMILLE", "TÜV", "SCHIEBST", "NORMAL", "EASY",
             "ABGASUNTERSUCHUNG", "MESSGERÄT", "AUSPUFF", "DANEBEN", "ATMEST", "BETRUNKEN", "DURCHGEFALLEN", "REGELT",
             "ROLLT", "ROLLBRETT", "MECHANIKER", "1971", "PLAKETTE", "PRÜFER", "EINEN"}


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
    """Frame number inside a shot for a timeline time (same rounding as shots_ep09.word_f)."""
    return int(round((t - SH[shot]["start"]) * FPS)) + 1


# key moments (must match shots_ep10)
T_OPA1 = wn(0.649)
T_CLINK = wn(2.01)
T_DRINK = wn(2.464)
T_PROM = wn(3.385)
T_TUEV = wn(4.733)
T_SCHIEB = wn(6.323)
T_NORMAL = wn(7.681)
T_EASY = wn(8.648)
T_ABGAS = wp(0.9)
T_AUSPUFF = wn(10.627)
T_ATMEST = wn(13.016)
T_RED = shot_t("s09_nadel", SH["s09_nadel"]["frames"] - 14)   # needle slams into the red (shots_ep10.s09_nadel)
T_PROM2 = wp(2.757)
T_BETR = wp(4.633)
T_DURCH = wp(5.591)
T_ROLL = wn(16.928)
T_OPA2 = wn(18.297)
T_RB = wn(19.641)
T_MECH = wo(0.768)
T_1971 = wo(2.041)
T_EIER = wo(4.224)
T_EINEN = wp(9.762)
T_ZWEI = wn(20.269)
T_PLAK = wn(22.257)
T_MORGEN = SH["s20_morgen"]["start"]
T_OPAOUT = T_ROLL        # (names used by the shared code below)
T_SCHRANK = T_ROLL
T_DISCO2 = T_MORGEN
T_REG = T_ROLL
T_BURST = T_ROLL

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
    f_end = shot_f("s20_morgen", SEGS["END"]["start"])
    S_ = lambda k: SH[k]["start"]  # noqa: E731
    cues = [
        ("honk", T_OPA1, -10), ("honk", T_OPA1 + 5 / FPS, -12),
        ("clink", T_CLINK - 0.03, -6), ("hiccup", fr("s01_prost", SH["s01_prost"]["frames"] - 8), -9),
        ("magic", T_PROM, -18), ("hiccup", fr("s02_promille", 12), -7),
        ("carroll", S_("s04_schieben"), -12), ("carroll", S_("s04_schieben") + 1.4, -14),
        ("hiccup", fr("s04_schieben", SH["s04_schieben"]["frames"] - 10), -10),
        ("pop", T_NORMAL + 2 / FPS, -14), ("ding", T_EASY + 2 / FPS, -12), ("hiccup", T_EASY + 0.45, -10),
        ("tick", S_("s07_messgeraet"), -17), ("tick", S_("s08_daneben"), -15), ("tick", S_("s09_nadel"), -13),
        ("heartbeat", S_("s08_daneben"), -13), ("heartbeat", S_("s09_nadel"), -11),
        ("riser", T_RED - 2.5, -11), ("boom", T_RED, -9), ("beep", T_RED, -10), ("beep", T_RED + 2.5, -14),
        ("gasp", T_PROM2 - 0.1, -12),
        ("whoosh", S_("s11_stempel"), -13), ("heartbeat", S_("s11_stempel") + 0.1, -9),
        ("bloop", fr("s12_chat", 3), -15), ("bloop", fr("s12_chat", 11), -15), ("bloop", fr("s12_chat", 19), -15),
        ("bloop", SEGS["N11"]["start"] + 0.05, -13), ("ding", SEGS["N11"]["start"] + 0.4, -15),
        ("whoosh", T_ROLL - 0.1, -12), ("creeper", T_ROLL, -7), ("gasp", T_ROLL + 0.3, -14),
        ("honk", T_OPA2, -9), ("honk", T_OPA2 + 5 / FPS, -11), ("ding", T_OPA2 + 4 / FPS, -13),
        ("pop", T_RB + 2 / FPS, -11), ("honk3", T_RB + 4 / FPS, -12),
        ("ding", T_MECH + 2 / FPS, -12), ("whoosh", T_1971 - 0.1, -14), ("honk", T_1971 + 3 / FPS, -10),
        ("cheer", T_1971 + 0.3, -22),
        ("pop", T_EIER, -13), ("clink", T_EIER + 0.2, -14),
        ("hiccup", T_EINEN + 1.0, -8), ("magic", T_EINEN + 0.5, -18),
        ("ding", T_PLAK, -11), ("partyhorn", T_PLAK + 0.05, -12), ("cheer", T_PLAK + 0.1, -16),
        ("honk", T_PLAK + 4 / FPS, -11),
        ("clink", wn(23.59) - 0.03, -7), ("hiccup", fr("s20_morgen", shot_f("s20_morgen", wn(24.471)) + 24), -11),
        ("hiccup", fr("s20_morgen", shot_f("s20_morgen", wn(24.471)) + 34), -12),
        ("honk", fr("s20_morgen", f_end + 8), -7), ("honk", fr("s20_morgen", f_end + 13), -8),
        ("pop", SEGS["END"]["start"] + 0.05, -14), ("pop", SEGS["END"]["start"] + 0.35, -17),
        ("pop", SEGS["END"]["start"] + 0.55, -17), ("pop", SEGS["END"]["start"] + 0.75, -17),
    ]
    for name, t0, g in cues:
        at(fx, t0, sfx[name], g)
    # music beds (quieter than EP09, ducked harder): accordion in the garage, tension drone through the test,
    # accordion loop from the roll-out on, the happy accordion again for the callback
    mus = np.zeros_like(voice)

    def bed(name, t0, t1, gain, fin=0.05, fout=0.3, offset=0.0):
        x = sfx[name]
        rms = np.sqrt(np.mean(x[int(offset * SR):int((offset + 8) * SR)] ** 2))
        n_e = int((t1 - t0) * SR)
        run = x[int(offset * SR):]
        while len(run) < n_e:
            run = np.concatenate([run, x])
        at(mus, t0, fade(run[:n_e] / max(1e-6, rms) * 0.1, fin, fout), gain)
    bed("accordion", 0.0, S_("s03_tuev") + 0.1, -13, 0.01, 0.25)
    bed("drone", S_("s03_tuev"), T_RED, -21, 0.6, 0.05)
    bed("drone", T_RED, T_ROLL, -17, 0.02, 0.25, offset=12.0)
    bed("accloop", T_ROLL + 0.15, T_MORGEN + 0.3, -15, 0.15, 0.4)
    bed("accordion", T_MORGEN, TOTAL, -13, 0.3, 1.0, offset=2.0)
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
    pts = [(S["s03_tuev"]["start"] + 0.2, 30), (T_NORMAL, 30), (T_EASY, 30), (T_EASY + 0.3, 55), (T_ATMEST, 55),
           (T_RED, 10), (T_RED + 0.2, 2), (T_ROLL, 2), (T_ROLL + 0.3, 20), (T_MECH, 20), (T_1971 + 0.3, 70),
           (T_PLAK, 70), (T_PLAK + 0.3, 100)]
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
    if t >= SH["s02_promille"]["end"] - 0.1:
        return
    d = ImageDraw.Draw(img)
    s = ease_pop(t, 0.15)
    for i, (txt, col) in enumerate([("WENN DU AUF 3 PROMILLE BIST", WHITE), ("UND ZUM TÜV", YELLOW), ("MUSST", YELLOW)]):
        stroke_text(d, (W // 2, 330 + i * 96), txt, fit_size(txt, int(88 * s), W * 0.92), col, stroke=8)


def draw_namecard(img, t):
    """Opa's card in the opening JGA shot."""
    t0 = T_OPA1 + 0.05
    t1 = SH["s01_prost"]["end"] - 0.05
    if not (t0 <= t < t1):
        return
    age, rem = t - t0, t1 - t
    x = int(-900 * (1 - min(1, age / 0.18)) ** 2) + (int(-900 * (1 - rem / 0.18) ** 2) if rem < 0.18 else 0)
    card = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle((60, 20, 900, 200), 30, fill=YELLOW, outline=BLACK, width=8)
    d.text((110, 112), "OPA HEINZ", font=_font(120), fill=NAVY, anchor="lm")
    d.rounded_rectangle((90, 190, 1000, 290), 24, fill=NAVY, outline=BLACK, width=6)
    sub = "87 JAHRE - TRINKFEST SEIT 1971"
    d.text((545, 242), sub, font=_font(fit_size(sub, 58, 860)), fill=WHITE, anchor="mm")
    img.alpha_composite(card, (x, 1330))


# -------------------------------------------------------------- drunk look ---
def lsd_amount(t):
    if T_PROM - 0.1 <= t < T_ROLL:
        return min(1.0, (t - T_PROM + 0.1) / 0.5)
    if t >= T_PLAK:
        return 0.5 * min(1.0, (t - T_PLAK) / 0.5)
    return 0.0


def lsd(img, t):
    """3 Promille, gently: warmer, softer, rosy edges and a faint drifting double image. Faces stay readable."""
    k = lsd_amount(t)
    if k <= 0:
        return img
    im = img.convert("RGB")
    out = np.asarray(im).astype(np.float32)
    ox = int(14 * k * math.sin(t * 2.1))
    oy = int(6 * k * math.cos(t * 1.4))
    ghost = np.roll(np.roll(out, ox, axis=1), oy, axis=0)
    out = out * (1 - 0.14 * k) + ghost * 0.14 * k
    out = out * np.array([1.0 + 0.06 * k, 1.0 + 0.01 * k, 1.0 - 0.07 * k], np.float32)
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _VIG = np.clip((d - 0.75) / 0.55, 0, 1)[..., None]
    v = _VIG * 0.3 * k
    out = out * (1 - v) + np.array([255, 170, 150], np.float32) * v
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
    if kk:   # slow drunk sway of the frame
        z += 0.03 * kk
        dx += 16 * kk * math.sin(t * 1.7)
        dy += 7 * kk * math.sin(t * 1.1 + 1.0)
    if SH["s07_messgeraet"]["start"] <= t < SH["s11_stempel"]["end"]:   # suspense: slow creeping push-in
        z += 0.06 * (t - SH["s07_messgeraet"]["start"]) / (SH["s11_stempel"]["end"] - SH["s07_messgeraet"]["start"])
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
    tag(img, t, T_EASY + 0.15, SH["s05_normal"]["end"], "EASY", "100% NÜCHTERN", y=640, x=W // 2 - 160, rot=5)
    tag(img, t, T_PROM + 0.05, SH["s02_promille"]["end"], "3,0", "PROMILLE", y=930, x=W // 2 + 190, rot=-6)


def draw_suspense(img, t):
    """Darkening vignette while the needle climbs; red alarm pulses from the red zone through the outburst."""
    t0, t1 = SH["s07_messgeraet"]["start"], T_RED
    a = 0
    if t0 <= t < t1:
        a = int(110 * (t - t0) / (t1 - t0))
    elif T_RED <= t < SH["s11_stempel"]["end"]:
        a = 110
    if a:
        global _SVIG
        if _SVIG is None:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
            _SVIG = np.clip((d - 0.55) / 0.6, 0, 1)
        red = T_RED <= t < SH["s10_betrunken"]["end"] and int((t - T_RED) * 8) % 2 == 0
        col = (200, 0, 20) if red else (0, 0, 0)
        alpha = (_SVIG * (a + (40 if red else 0))).clip(0, 255).astype(np.uint8)
        ov = Image.new("RGBA", (W, H), col + (0,))
        ov.putalpha(Image.fromarray(alpha, "L"))
        img.alpha_composite(ov)
    if T_RED <= t < SH["s09_nadel"]["end"]:
        stamp(img, t, T_RED + 0.05, SH["s09_nadel"]["end"], "3,0 PROMILLE", RED, y=1350, rot=-5, size=96)


_SVIG = None


def draw_later(img, t):
    if not (T_ZWEI - 0.05 <= t < SH["s19_plakette"]["start"] + 1.4):
        return
    d = ImageDraw.Draw(img)
    k = ease_pop(t - T_ZWEI, 0.14, 1.3)
    stroke_text(d, (W // 2, 420), "2 STUNDEN SPÄTER", int(96 * k), YELLOW, stroke=9)

def draw_chat(img, t):
    s10, s11 = SH["s12_chat"], SH["s13_regelt"]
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
    msgs = [(shot_t("s12_chat", 3), "me", "OPA NOTFALL"),
            (shot_t("s12_chat", 11), "me", "TÜV"),
            (shot_t("s12_chat", 19), "me", "AUTO BETRUNKEN"),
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
    stamp(img, t, T_BETR + 0.1, SH["s10_betrunken"]["end"], "AUTO BETRUNKEN", RED, y=430, rot=-7, size=96)
    stamp(img, t, T_1971 + 0.3, SH["s16_mechaniker"]["end"], "SEIT 1971", RED, y=430, rot=7)
    stamp(img, t, T_PLAK + 0.2, SH["s19_plakette"]["end"], "BESTANDEN", GREEN, y=430, rot=-8, size=110)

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
    opts = ["AUF LACHGAS IM FITNESSSTUDIO", "AUF PILZEN IM BAUMARKT", "AUF SPEED IM ALTERSHEIM"]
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
    p = os.path.join(PROJ, "renders/ep10", shot, f"{f:04d}.png")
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
    if t < SEGS["END"]["start"] and not (SH["s12_chat"]["start"] <= t < SH["s13_regelt"]["end"]):
        draw_caption(img, words, t)
    return img.convert("RGB")


def encode(ep, audio):
    words = caption_words(ep)
    out = os.path.join(ep, "build/ep10_tuev.mp4")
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
