"""Real SFX for EP01: download licensed recordings (Freesound CC0, Mixkit Sound Effects Free License),
trim and normalise them into ep01-fuehrerschein/audio/sfx/<name>.wav (48 kHz mono) for post.py.
Downloads live in audio/assets/raw/ (git-ignored, re-fetched on demand). Credits: CREDITS.md."""
import os
import subprocess
import sys
import time

import numpy as np

SR = 48000
EP = sys.argv[1] if len(sys.argv) > 1 else "ep01-fuehrerschein"
RAW = os.path.join(EP, "audio/assets/raw")
OUT = os.path.join(EP, "audio/sfx")

MK = "https://assets.mixkit.co/active_storage/sfx/{id}/{id}.wav"
# name: (source, id, user-id for freesound preview, raw file, trim start, trim end, fade in, fade out)
SOURCES = {
    "sniff":    ("fs", 60384, None, "fs-60384_sniff.mp3", 0.70, 1.55, 0.02, 0.06),
    "sniff2":   ("fs", 60384, None, "fs-60384_sniff.mp3", 2.07, 2.45, 0.005, 0.05),
    "knock":    ("fs", 109199, None, "fs-109199_knock.mp3", 1.97, 3.11, 0.003, 0.05),
    "squeak":   ("fs", 235471, None, "fs-235471_squeak.mp3", 0.975, 1.28, 0.005, 0.03),
    "roll":     ("fs", 128969, None, "fs-128969_roll.mp3", 0.30, 1.15, 0.05, 0.12),
    "strike":   ("fs", 441856, None, "fs-441856_strike.mp3", 0.76, 3.6, 0.003, 0.4),
    "engine":   ("fs", 237374, None, "fs-237374_engine.mp3", 10.0, 40.0, 0.2, 0.2),
    "road":     ("fs", 535076, None, "fs-535076_highway.mp3", 20.0, 50.0, 0.2, 0.2),
    "heartbeat": ("fs", 22416, None, "fs-22416_heartbeat.mp3", 0.0, 2.6, 0.0, 0.5),
    "pop":      ("mk", 2358, None, "mk-2358_pop.wav", 0.0, None, 0.0, 0.03),
    "ding":     ("mk", 586, None, "mk-586_ding.wav", 0.0, None, 0.0, 0.1),
    "car_pass": ("mk", 1538, None, "mk-1538_car_pass.wav", 0.4, 3.0, 0.05, 0.3),
    "riser":    ("mk", 790, None, "mk-790_riser.wav", 0.0, None, 0.0, 0.02),
    "alarm":    ("mk", 946, None, "mk-946_alarm.wav", 0.0, None, 0.0, 0.1),
    "bloop":    ("mk", 2357, None, "mk-2357_bloop.wav", 0.0, None, 0.0, 0.03),
    "whoosh":   ("mk", 1490, None, "mk-1490_whoosh.wav", 0.0, None, 0.0, 0.1),
    "horn":     ("mk", 722, None, "mk-722_horn.wav", 0.0, None, 0.0, 0.2),
    "cheer":    ("mk", 531, None, "mk-531_cheer.wav", 0.15, None, 0.05, 0.4),
}


SOURCES_EP02 = {
    "sizzle":    ("fs", 353124, None, "fs-353124_sizzle.mp3", 2.0, 6.0, 0.2, 0.4),
    "breath":    ("fs", 163383, None, "fs-163383_breath.mp3", 0.0, None, 0.05, 0.2),
    "creak":     ("fs", 219499, None, "fs-219499_creak.mp3", 0.0, None, 0.0, 0.08),
    "drip":      ("fs", 221091, None, "fs-221091_drip.mp3", 0.0, None, 0.0, 0.02),
    "partyhorn": ("fs", 170583, None, "fs-170583_partyhorn.mp3", 0.0, None, 0.0, 0.1),
    "magic":     ("mk", 2350, None, "mk-2350_magic.wav", 0.0, None, 0.0, 0.2),
}
# EP02 also reuses these EP01 sounds (same recordings, same trims)
SHARED = ["pop", "ding", "bloop", "whoosh", "riser", "heartbeat", "cheer", "horn", "sniff2"]

SOURCES_EP03 = {
    "deflate":   ("fs", 82129, None, "fs-82129_deflate.mp3", 0.3, 2.6, 0.08, 0.25),
    "inhale":    ("fs", 252225, None, "fs-252225_inhale.mp3", 0.0, None, 0.02, 0.1),
    "laugh":     ("fs", 401214, None, "fs-401214_laugh.mp3", 0.8, 4.3, 0.05, 0.4),
    "sob":       ("fs", 643669, None, "fs-643669_sob.mp3", 0.3, 5.7, 0.05, 0.4),
    "splat":     ("fs", 719131, None, "fs-719131_splat.mp3", 0.0, None, 0.0, 0.05),
    "clink":     ("fs", 824251, None, "fs-824251_clink.mp3", 0.0, None, 0.0, 0.05),
    "blower":    ("fs", 332172, None, "fs-332172_blower.mp3", 0.0, 0.85, 0.0, 0.1),
    "creak":     SOURCES_EP02["creak"],
    "partyhorn": SOURCES_EP02["partyhorn"],
}
SHARED_EP03 = ["pop", "ding", "whoosh", "riser", "cheer", "horn", "bloop"]


def fetch(src, sid, fn):
    path = os.path.join(RAW, fn)
    if os.path.exists(path):
        return path
    for other in ("ep01-fuehrerschein", "ep02-elternabend"):
        shared = os.path.join(os.path.dirname(os.path.abspath(EP)), other, "audio/assets/raw", fn)
        if os.path.exists(shared):
            return shared
    os.makedirs(RAW, exist_ok=True)
    if src == "mk":
        url = MK.format(id=sid)
    else:  # resolve the preview url from the sound page
        page = subprocess.run(["curl", "-s", "-L", "-m", "30", f"https://freesound.org/s/{sid}/"],
                              capture_output=True, text=True).stdout
        import re
        url = re.search(r"https://cdn\.freesound\.org/previews/\d+/%d_\d+-hq\.mp3" % sid, page).group(0)
    subprocess.run(["curl", "-s", "-L", "-m", "120", "-o", path, url], check=True)
    time.sleep(1)
    return path


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def main():
    import wave
    os.makedirs(OUT, exist_ok=True)
    table = SOURCES
    if "ep02" in EP:
        table = dict(SOURCES_EP02)
        table.update({k: SOURCES[k] for k in SHARED})
    elif "ep03" in EP:
        table = dict(SOURCES_EP03)
        table.update({k: SOURCES[k] for k in SHARED_EP03})
    for name, (src, sid, _, fn, a, b, fi, fo) in table.items():
        x = load(fetch(src, sid, fn))
        x = x[int(a * SR): int(b * SR) if b else None]
        x = x - np.mean(x)
        if fi:
            n = int(fi * SR); x[:n] *= np.linspace(0, 1, n)
        if fo:
            n = int(fo * SR); x[-n:] *= np.linspace(1, 0, n)
        x = x / max(1e-6, np.max(np.abs(x))) * 0.89  # peak -1 dBFS; levels are set in post.py
        with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((x * 32767).astype(np.int16).tobytes())
        print(f"{name:9s} {len(x) / SR:5.2f}s  <- {fn}")


if __name__ == "__main__":
    main()
