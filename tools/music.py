#!/usr/bin/env python3
"""Music for ILMEK. Piece "a" (warm) is in the game; "b" is the unused alternative.
Run this only to change the music: it takes about 20 s and writes shared/music.wav, which tools/build.py packs.

Two original loops, produced rather than chip-like: modelled felt piano, nylon string,
marimba, sub bass, brushed kit, pad, one shared room, side-chain and soft saturation.
Everything is rendered on a circle (notes, room and tails wrap), so the loop has no seam. 44.1 kHz mono."""
import sys, wave
from pathlib import Path
import numpy as np
SR = 44100; OUT = Path(__file__).resolve().parent.parent / "shared"
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def filt(x, H):
    """Causal second-order analog response applied by FFT; padding holds the ring-out."""
    n = len(x) + 4096; w = 2j * np.pi * np.fft.rfftfreq(n, 1 / SR); return np.fft.irfft(np.fft.rfft(x, n) * H(w), n)[:len(x)]
def band(x, lo=None, hi=None):
    if lo: c = 2 * np.pi * lo; x = filt(x, lambda s: (s / c) ** 2 / (1 + 1.4142 * s / c + (s / c) ** 2))
    if hi: c2 = 2 * np.pi * hi; x = filt(x, lambda s: 1 / (1 + 1.4142 * s / c2 + (s / c2) ** 2))
    return x
def reson(x, f0, q): c = 2 * np.pi * f0; return filt(x, lambda s: (s * c / q) / (s * s + s * c / q + c * c))
def tail(x, r=.03): n = int(r * SR); x[-n:] *= np.linspace(1, 0, n) ** 2; return x

def piano(m, d, v, rng):
    """Felt piano: stretched partials, three strings beating against each other, a soft hammer."""
    f = hz(m); n = int((d + 1.6) * SR); t = np.arange(n) / SR; x = np.zeros(n); B = .00035 * 2 ** ((m - 60) / 14)
    for k in range(1, 15):
        fk = k * f * np.sqrt(1 + B * k * k)
        if fk > 7000: break
        a = k ** -1.25 * np.exp(-k * (.62 - .34 * v)) * abs(np.sin(np.pi * k * .13)) / .4
        dec = np.exp(-t * (.75 + .30 * k) * 2 ** ((m - 60) / 22)) * .75 + np.exp(-t * (4 + k)) * .25
        for c in (-.7, .1, .6): x += a / 3 * np.sin(2 * np.pi * fk * 2 ** (c / 1200) * t + rng.uniform(0, 6.28)) * dec
    x *= 1 - np.exp(-t * 420)
    x *= np.where(t < d, 1, np.exp(-(t - d) * 5))
    h = band(rng.normal(0, 1, int(.05 * SR)), 90, 900) * np.exp(-np.arange(int(.05 * SR)) / SR * 90); x[:len(h)] += h * .10 * v
    return tail(x) * v
def nylon(m, d, v, rng):
    """Plucked string: damped waveguide, picked off-centre, through a small wooden body."""
    f = hz(m); n = int((d + .9) * SR); P = SR / f - .5; N = int(P); fr = P - N
    e = band(rng.uniform(-1, 1, N), None, 1500 + 3200 * v); e -= np.roll(e, int(N * .19)); ex = np.zeros(n); ex[:N] = e
    g = .9965 ** (220 / f); y = np.zeros(n + N + 2)
    for i in range(0, n, N):                              # each period depends only on the one before it
        j = np.arange(i, min(i + N, n)) + N + 2; y[j] = ex[j - N - 2] + g * .5 * ((1 - fr) * y[j - N] + y[j - N - 1] + fr * y[j - N - 2])
    x = y[N + 2:]; body = x * .7
    for bf, q, w in ((105, 6, .5), (215, 8, .45), (400, 9, .3)):
        body += w * reson(x, bf, q)
    t = np.arange(n) / SR; body *= np.where(t < d, 1, np.exp(-(t - d) * 9)); body /= max(1e-9, np.abs(body).max())
    return tail(band(body, 70, 5200)) * v
def marimba(m, d, v, rng):
    f = hz(m); n = int(.9 * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t * 5.5) + .22 * v * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 17) + .07 * v * np.sin(2 * np.pi * f * 9.1 * t) * np.exp(-t * 45)
    k = band(rng.normal(0, 1, 900), 300, 2500) * np.exp(-np.arange(900) / 160); x[:900] += .10 * k; return tail(x * (1 - np.exp(-t * 900))) * v
def bass(m, d, v, rng):
    f = hz(m); n = int((d + .12) * SR); t = np.arange(n) / SR; g = f * (1 + .03 * np.exp(-t * 60)); p = 2 * np.pi * np.cumsum(g) / SR
    x = np.tanh(1.5 * (np.sin(p) + .28 * np.sin(2 * p) * np.exp(-t * 3) + .10 * np.sin(3 * p) * np.exp(-t * 6)))
    return tail(band(x * np.minimum(1, t / .012) * np.exp(-t * .9), 32, 900), .1) * v
def pad(ms, d, rng):
    n = int((d + 1.6) * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for m in ms:
        for c in (-9, -4, 3, 8):
            ph = (hz(m) * 2 ** (c / 1200) * t + rng.uniform()) % 1; x += 2 * ph - 1
    x = band(band(x, 180, 850), None, 1500); return x * np.minimum(1, t / 1.1) * np.clip((d + 1.5 - t) / 1.5, 0, 1) / (4 * len(ms))
def kick(): t = np.arange(int(.32 * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(47 + 75 * np.exp(-t * 38)) / SR) * np.exp(-t * 11) * np.minimum(1, t / .002)
def brush(rng, d=.2):
    t = np.arange(int(d * SR)) / SR; x = band(rng.normal(0, 1, len(t)), 700, 6500); return x * (1 - np.exp(-t * 260)) * np.exp(-t * 20) + .25 * np.sin(2 * np.pi * 185 * t) * np.exp(-t * 32)
def shaker(rng): t = np.arange(int(.09 * SR)) / SR; return band(rng.normal(0, 1, len(t)), 5200, 13000) * np.sin(np.pi * np.minimum(1, t / .09)) ** 2
def snap(rng):
    t = np.arange(int(.14 * SR)) / SR; x = band(rng.normal(0, 1, len(t)), 1300, 3800); return x * (np.exp(-t * 60) + .5 * np.where(t > .011, np.exp(-(t - .011) * 45), 0))

# ---- the two pieces. Beats are quarter notes; melodies are written for this game.
CH_A = [([62, 66, 69, 73, 76], 38), ([61, 64, 66, 69, 73], 42), ([59, 62, 66, 69, 73], 35), ([59, 62, 66, 67, 74], 43),
        ([59, 62, 66, 67, 71], 40), ([59, 62, 64, 67, 74], 45), ([62, 66, 69, 73, 76], 38), ([61, 64, 67, 69, 74], 45)]
MEL_A = [[(0, 78, 1.5), (1.5, 76, .5), (2.5, 73, 1.5)], [(1, 69, .5), (1.5, 73, 1), (3, 76, 1)], [(0, 74, 1), (1.5, 73, .5), (2, 69, 2)], [(2, 71, .5), (2.5, 74, 1.5)],
         [(0, 79, 1.5), (1.5, 78, .5), (2.5, 74, 1.5)], [(1, 71, .5), (1.5, 74, 1), (3, 71, 1)], [(0, 73, 1), (1, 69, 1), (2.5, 66, 1.5)], [(2.5, 69, .5), (3, 71, .5), (3.5, 73, .5)]]
CH_B = [([60, 64, 67, 71, 74], 41), ([59, 62, 67, 69, 74], 43), ([60, 64, 67, 71, 76], 45), ([59, 62, 64, 67, 74], 40),
        ([60, 64, 65, 69, 76], 41), ([57, 60, 64, 65, 72], 38), ([60, 62, 65, 69, 74], 43), ([59, 62, 65, 69, 74], 43)]
MEL_B = [[(0, 76, .5), (.75, 79, .5), (1.5, 76, .5), (2.5, 74, .5), (3, 72, .75)], [(.5, 74, .5), (1.25, 71, .5), (2, 74, 1)], [(0, 76, .5), (.75, 79, .5), (1.5, 81, .75), (2.75, 79, .5)], [(.5, 76, .5), (1.25, 74, .5), (2, 71, 1), (3.5, 74, .5)],
         [(0, 72, .5), (.75, 76, .5), (1.5, 77, .5), (2.5, 76, .5), (3, 72, .75)], [(.5, 69, .5), (1.25, 72, .5), (2, 76, 1)], [(0, 74, .5), (.75, 77, .5), (1.5, 76, .5), (2.5, 74, .5), (3.25, 72, .5)], [(.5, 71, .5), (1.25, 74, .5), (2.5, 67, 1)]]

def render(which):
    A = which == "a"; rng = np.random.default_rng(71 if A else 72); bpm = 90 if A else 106; q = 60 / bpm; chords, mel = (CH_A, MEL_A) if A else (CH_B, MEL_B)
    bars = 16 if A else 24; L = int(round(bars * 4 * q * SR)); bus = {k: np.zeros(L) for k in ("keys", "lead", "bass", "pad", "drum")}
    def add(b, beat, x, g):
        sw = .07 if A else .055; fr = beat * 2 % 2; beat += sw if abs(fr - 1) < .01 else 0                       # swing the off-beats
        i = int((beat * q + rng.normal(0, .004)) * SR) % L; np.add.at(bus[b], (np.arange(len(x)) + i) % L, x * g)
    kicks = []
    for b in range(bars):
        notes, root = chords[b % 8]; o = b * 4; sec = b // 8; last = b % 8 == 7
        add("pad", o, pad(notes[:4], 4 * q, rng), 1)
        if A:
            for i, m in enumerate(notes): add("keys", o + .02 * i, piano(m - (12 if i == 0 else 0), 3 * q, .42 + .05 * rng.random(), rng), .55)
            for i, p in enumerate((1, 1.5, 2.5, 3, 3.5)):
                if sec or p in (1.5, 2.5, 3.5): add("keys", o + p, nylon(notes[(i * 2 + b) % 5], .8 * q, .45 + .2 * rng.random(), rng), .34)
            for p, m, l in mel[b % 8]:
                add("lead", o + p, piano(m, l * q, .62 + .15 * rng.random(), rng), .95)
                if sec: add("lead", o + p, marimba(m - 12, l, .5, rng), .28)
            for p, m, l in ((0, root, 1.4), (1.75, root, .5), (2.5, root + 7 if b % 2 else root + 12, 1.2)): add("bass", o + p, bass(m, l * q, .8, rng), .8)
            K, S = (0, 1.75, 2.5), (1, 3)
        else:
            for i, p in enumerate((0, .5, 1.5, 2, 2.5, 3.5)): add("keys", o + p, nylon(notes[(i * 3 + b) % 5], .35 * q, .5 + .25 * rng.random(), rng), .50)
            for p in (.75, 2.25): [add("keys", o + p, piano(m, .4 * q, .4, rng), .42) for m in notes[1:4]]
            if sec != 1 or b % 8 > 3:
                for p, m, l in mel[b % 8]: add("lead", o + p, marimba(m, l, .6 + .2 * rng.random(), rng), .85)
            else:
                for p, m, l in mel[(b + 4) % 8]: add("lead", o + p, piano(m, l * q, .65, rng), .95)
            for p, m, l in ((0, root, .7), (1.5, root, .4), (2.25, root + 12, .3), (3, root + 7, .6)): add("bass", o + p, bass(m, l * q, .8, rng), .75)
            K, S = (0, 1.5, 2.5) if b % 2 else (0, 2.25), (1, 3)
        for p in K: add("drum", o + p, kick(), .42); kicks.append(o + p)
        for p in S: add("drum", o + p, brush(rng), .15 if A else .17); add("drum", o + p, snap(rng), .10 if A else .13)
        for i in range(8): add("drum", o + i * .5, shaker(rng), (.10 if i % 2 else .055) * (1 if A else 1.25))
        if last: add("drum", o + 3.5, brush(rng, .14), .08); add("drum", o + 3.75, brush(rng, .14), .11)
    duck = np.ones(L); t = np.arange(int(.32 * SR)) / SR
    for k in kicks: i = (int(k * q * SR) + np.arange(len(t))) % L; duck[i] = np.minimum(duck[i], 1 - .38 * np.exp(-t * 11))
    # one small warm room, convolved on the circle so its tail wraps too
    n = int(1.5 * SR); ir = band(rng.normal(0, 1, n), 220, 4200) * np.exp(-np.arange(n) / SR * 5); ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
    send = .9 * bus["lead"] + .7 * bus["keys"] + .5 * bus["pad"] + .22 * bus["drum"]
    room = np.fft.irfft(np.fft.rfft(send) * np.fft.rfft(ir, L), L)
    mix = bus["lead"] * .56 + (bus["keys"] * .66 + bus["pad"] * .50) * duck + bus["bass"] * .17 * duck + bus["drum"] * .80 + room * .20
    F = np.fft.rfft(mix); f = np.fft.rfftfreq(L, 1 / SR); F *= (1 + .9 * f ** 2 / (f ** 2 + 2600 ** 2)) * (f ** 2 / (f ** 2 + 45 ** 2))      # presence for a small speaker
    F *= 1 / np.sqrt(1 + (f / 11500) ** 6); mix = np.fft.irfft(F, L)
    mix /= np.percentile(np.abs(mix), 99.7); mix = np.tanh(1.15 * mix) / np.tanh(1.15); G = np.fft.rfft(mix); mid = np.sqrt((np.fft.irfft(np.where((f > 200) & (f < 5000), G, 0), L) ** 2).mean()); mix *= .050 / mid      # as loud as the piece it would replace
    with wave.open(str(OUT / "music.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
    e = lambda lo, hi: float((np.abs(np.fft.rfft(mix))[(f >= lo) & (f < hi)] ** 2).sum()); T = e(20, 20000); r = lambda x: np.sqrt((x ** 2).mean())
    bar = [r(c) for c in np.array_split(mix, bars)]
    return "%s %.1f s, rms %.3f, dikis %.4f (olagan adim %.4f), bas/orta/tiz %%%d/%%%d/%%%d, olcu seviyesi %.3f-%.3f, kanallar %s" % (which, L / SR, r(mix), abs(mix[0] - mix[-1]), np.abs(np.diff(mix)).mean(), 100 * e(20, 200) / T, 100 * e(200, 2000) / T, 100 * e(2000, 20000) / T, min(bar), max(bar), {k: round(float(r(v)), 3) for k, v in bus.items()})
if __name__ == "__main__":
    print(render(sys.argv[1] if len(sys.argv) > 1 else "a"))
