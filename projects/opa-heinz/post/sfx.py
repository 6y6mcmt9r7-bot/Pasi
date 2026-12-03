"""Code-made sound effects (48 kHz mono float WAVs). Usage: python3 sfx.py <out_dir>"""
import os
import sys
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, r=0.1, shape=1.0):
    x = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        x[:na] = np.linspace(0, 1, na)
    if nr:
        x[-nr:] *= np.linspace(1, 0, nr) ** shape
    return x


def lp(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def bp(x, lo, hi):
    return lp(x, hi) - lp(x, lo)


def norm(x, peak=0.8):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


def save(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def sniff():
    out = []
    for d, g in ((0.18, 0.7), (0.32, 1.0)):
        n = rng.standard_normal(int(d * SR))
        n = bp(n, 1500, 6000)
        e = np.sin(np.linspace(0, np.pi, len(n))) ** 1.5
        out.append(n * e * g)
        out.append(np.zeros(int(0.05 * SR)))
    return norm(np.concatenate(out), 0.7)


def pop():
    x = t(0.12)
    f = 900 * np.exp(-x * 30) + 300
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 40)
    return norm(s, 0.6)


def ding():
    x = t(0.9)
    s = sum(np.sin(2 * np.pi * f * x) * g for f, g in ((1318, 1), (2637, 0.3), (3951, 0.1)))
    return norm(s * np.exp(-x * 5) * env(len(x), 0.002, 0.05), 0.5)


def whoosh(d=0.9):
    n = rng.standard_normal(int(d * SR))
    lo = lp(n, 700)
    hi = lp(n, 3000) - lo
    e = np.exp(-((np.linspace(-1, 1, len(n)) - 0.1) ** 2) * 6)
    return norm((lo * 0.7 + hi * 0.5) * e, 0.8)


def car_pass():
    d = 1.4
    x = t(d)
    f = 110 * (1 + 0.35 * np.tanh((0.55 - x) * 6))  # doppler drop
    eng = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4
    eng = lp(eng, 900)
    e = np.exp(-((x - 0.55) ** 2) * 9)
    return norm(eng * e + whoosh(d) * 0.6, 0.85)


def knock():
    x = t(0.12)
    s = np.sin(2 * np.pi * 180 * x) * np.exp(-x * 60) + lp(rng.standard_normal(len(x)), 2500) * np.exp(-x * 90) * 0.6
    return norm(s, 0.8)


def squeak():
    x = t(0.25)
    f = 1800 + 600 * np.sin(2 * np.pi * 9 * x)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(x), 0.02, 0.08)
    return norm(s, 0.35)


def alarm():
    out = []
    for _ in range(3):
        x = t(0.16)
        out.append(np.sign(np.sin(2 * np.pi * 1000 * x)) * 0.5 * env(len(x), 0.002, 0.01))
        out.append(np.zeros(int(0.08 * SR)))
    return norm(lp(np.concatenate(out), 5000), 0.5)


def bloop():
    x = t(0.18)
    f = 500 + 900 * x / 0.18
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(x), 0.005, 0.08)
    return norm(s, 0.5)


def riser(d=2.2):
    x = t(d)
    f = 60 + 40 * x / d
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    hb = np.zeros(len(x))
    for bt in np.arange(0.1, d, 0.55):  # heartbeat
        i = int(bt * SR)
        k = t(0.12)
        thump = np.sin(2 * np.pi * 55 * k) * np.exp(-k * 25)
        hb[i:i + len(k)] += thump[: len(hb) - i]
        j = i + int(0.18 * SR)
        if j < len(hb):
            hb[j:j + len(k)] += 0.7 * thump[: len(hb) - j]
    return norm(s * (x / d) * 0.4 + hb, 0.8)


def horn():
    x = t(0.7)
    f = 420 + 60 * np.minimum(x / 0.05, 1)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + np.sin(2 * np.pi * np.cumsum(f * 2) / SR) * 0.3
    s = lp(s, 2500) * env(len(x), 0.02, 0.15)
    return norm(s, 0.6)


def cheer(d=2.0):
    n = rng.standard_normal(int(d * SR))
    crowd = bp(n, 400, 3000) * (1 + 0.3 * np.sin(2 * np.pi * 3 * t(d)))
    return norm(crowd * env(len(n), 0.15, 0.8), 0.45)


def strike():
    x = t(1.0)
    crash = lp(rng.standard_normal(len(x)), 4000) * np.exp(-x * 6)
    clacks = np.zeros(len(x))
    for k in range(9):
        i = int(rng.uniform(0, 0.35) * SR)
        y = t(0.05)
        c = np.sin(2 * np.pi * rng.uniform(900, 1600) * y) * np.exp(-y * 80)
        clacks[i:i + len(y)] += c
    return norm(crash * 0.5 + clacks, 0.85)


def roll(d=1.5):
    n = lp(rng.standard_normal(int(d * SR)), 300)
    return norm(n * env(len(n), 0.2, 0.2), 0.5)


def engine(d=4.0):
    x = t(d)
    s = np.sin(2 * np.pi * 42 * x) + 0.5 * np.sin(2 * np.pi * 84 * x)
    s += lp(rng.standard_normal(len(x)), 250) * 2
    return norm(s, 0.3)


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, fn in [("sniff", sniff), ("pop", pop), ("ding", ding), ("whoosh", whoosh), ("car_pass", car_pass),
                     ("knock", knock), ("squeak", squeak), ("alarm", alarm), ("bloop", bloop), ("riser", riser),
                     ("horn", horn), ("cheer", cheer), ("strike", strike), ("roll", roll), ("engine", engine)]:
        save(os.path.join(out, name + ".wav"), fn())
        print("wrote", name)
