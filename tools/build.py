#!/usr/bin/env python3
"""Draws every picture and synthesizes every sound of ILMEK, then packs both versions.
Everything is generated here from scratch. Needs numpy + Pillow on the development machine only.
Outputs: build/ (png, wav), device/ilmek/data/, dist/ilmek.html"""
import base64, hashlib, json, math, shutil, wave, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from codex_sounds import SOUNDS
from characters import CAST, face, segment, tail

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "build"; D = ROOT / "device/ilmek/data"
for p in (B, D, ROOT / "dist"): p.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(5)
hexc = lambda h: np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)

SKINS = [(c[1], c[8]) for c in CAST]                      # name, map and yarn colour; the animals live in characters.py
C = 64; SS = 4

def canvas(n=C): return np.zeros((n * SS, n * SS, 4))
def coords(n=C):
    g = (np.arange(n * SS) + .5) / SS - n / 2
    return np.meshgrid(g, g)
def put(img, mask, rgb):
    """Composite rgb (constant or per-pixel) where mask 0..1."""
    m = np.clip(mask, 0, 1)[..., None]; rgb = np.broadcast_to(rgb, img.shape[:2] + (3,))
    a = img[..., 3:]; out = m + a * (1 - m)
    img[..., :3] = np.where(out > 0, (rgb * m + img[..., :3] * a * (1 - m)) / np.maximum(out, 1e-6), 0); img[..., 3:] = out
def edge(d): return np.clip(.5 - d * SS, 0, 1)          # signed distance in px -> coverage
def down(img, n=C):
    h = img.shape[0] // SS; a = img[..., 3:]
    p = (img[..., :3] * a).reshape(h, SS, h, SS, 3).mean((1, 3)); q = a.reshape(h, SS, h, SS, 1).mean((1, 3))
    return np.concatenate([p / np.maximum(q, 1e-6), q * 255], 2).round().clip(0, 255).astype(np.uint8)
def shade(c, k): return np.clip(np.asarray(c) * k[..., None], 0, 255)

# Yarn food and ground, art direction by Codex.
def button(im, X, Y, cx, cy, r, col, holes=2, hole="2a1d18"):
    d = np.hypot(X - cx, Y - cy); c = hexc(col)
    put(im, edge(d - r - 1.3), hexc("2a1d18"))
    k = 1.02 - .25 * ((X - cx) + (Y - cy)) / (2 * r)
    put(im, edge(d - r), shade(c, k)); put(im, edge(np.abs(d - r * .74) - r * .06), c * .72)
    pts = [(0, -.3), (0, .3)] if holes == 2 else [(-.27, -.27), (.27, -.27), (-.27, .27), (.27, .27)]
    if holes == 2: put(im, edge(np.maximum(np.abs(X - cx) - r * .12, np.abs(Y - cy) - r * .3)), hexc("b8322a"))
    for a, b in pts: put(im, edge(np.hypot(X - cx - a * r, Y - cy - b * r) - r * .19), hexc(hole))

def ball(col):
    im=canvas(); X,Y=coords(); c=hexc(col)
    d=np.hypot(X/1.02,Y/.97)
    # Chunky loose end remains visible at 17 px, dark silhouette around the ball.
    tip=np.maximum(np.abs(Y-18+.15*(X-15))-2.3,np.abs(X-19)-10)
    put(im,edge(tip),c*.38)
    put(im,edge(d-27),hexc('352820'))
    put(im,edge(d-24.5),shade(c,1.02-.10*Y/25-.05*X/25))
    across=X*.88+Y*.48
    along=-X*.48+Y*.88
    wrap=np.abs(across+1+.017*along**2)
    put(im,edge(wrap-7.8)*edge(d-24.4),c*.57)
    put(im,edge(wrap-5.4)*edge(d-24.4),np.minimum(c*1.23+13,255))
    highlight=np.hypot((X+10)/1.4,Y+12)
    put(im,edge(highlight-4.8)*edge(d-23),c*.40+np.array([255,247,213])*.60)
    return down(im)

def button_sprite(col):
    im = canvas(); X, Y = coords(); button(im, X, Y, 0, 0, 26, col, 4); return down(im)
def shadow():
    X, Y = coords(); im = canvas(); im[..., :3] = hexc("2a1410"); im[..., 3] = .42 * np.clip((30 - np.hypot(X, Y)) / 9, 0, 1); return down(im)
def poly(X, Y, P):
    """Signed distance to a closed polygon: even-odd fill plus distance to its outline."""
    hit = np.zeros(X.shape, bool); D = np.full(X.shape, 99.)
    for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
        with np.errstate(divide="ignore", invalid="ignore"): hit ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / ((y1 - y0) or 1e-9) + x0)
        h = np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1); D = np.minimum(D, np.hypot(X - x0 - h * (x1 - x0), Y - y0 - h * (y1 - y0)))
    return np.where(hit, -D, D)
def crown():
    im = canvas(); X, Y = coords(); d = poly(X, Y, ((-20, 17), (-25, -9), (-11, 1), (0, -18), (11, 1), (25, -9), (20, 17))) - 2; tips = ((-25, -12), (0, -21), (25, -12))
    dots = np.min([np.hypot(X - a, Y - b) for a, b in tips], 0) - 4.6; ink = hexc("2e1206")
    put(im, edge(np.minimum(d, dots) - 4), ink); put(im, edge(d), shade(hexc("ffbe0f"), 1.12 - .28 * (Y + 20) / 40))
    put(im, .55 * edge(np.maximum(d + 2.5, np.abs(X + 15 + Y * .12) - 2.2)), np.array([255., 255, 235])); put(im, edge(np.maximum(d, np.abs(Y - 14) - 4.6)), hexc("d8322a"))
    for (a, b), q in zip(tips, ("4aa3e8", "f0523f", "4aa3e8")): e = np.hypot(X - a, Y - b); put(im, edge(e - 4.6), hexc(q)); put(im, .8 * edge(np.hypot(X - a + 1.5, Y - b + 1.6) - 1.4), np.array([255., 255, 255]))
    for a, q in ((-11, "ffe9a0"), (0, "ffffff"), (11, "ffe9a0")): put(im, edge(np.hypot(X - a, Y - 14) - 2.7), hexc(q))
    return down(im)
def arrow():
    im = canvas(); X, Y = coords(); d = poly(X, Y, ((-16, -19), (22, 0), (-16, 19), (-7, 0))) - 3
    put(im, edge(d - 7), hexc("2e1206")); put(im, edge(d - 4.2), hexc("fff4d2")); put(im, edge(d), shade(hexc("e8352b"), 1.08 - .22 * (Y + 20) / 40)); return down(im)
def badge():
    """Dark round plate behind the crown, so the gold reads on the light rug."""
    im = canvas(); X, Y = coords(); d = np.hypot(X, Y)
    put(im, edge(d - 31), hexc("2e1206")); put(im, edge(d - 29), hexc("fff4d2")); put(im, edge(d - 25.5), shade(hexc("8e1f2b"), 1.12 - .3 * (Y + 26) / 52)); return down(im)
def spark():
    im = canvas(); X, Y = coords()
    for q in (-1, 1): put(im, edge(np.maximum(np.abs(X - q * Y) / 1.414 - 5, np.abs(X + q * Y) / 1.414 - 24)), np.array([255., 255, 255]))
    return down(im)

atlas = np.zeros((C * 8, C * 8, 4), np.uint8)
def cell(col, row, im): atlas[row*C:row*C+C, col*C:col*C+C] = im
def boost_button():
    im = canvas(); X, Y = coords(); d = np.hypot(X, Y)
    put(im, edge(np.hypot(X, Y - 2) - 29.5), hexc("7a1c1f")); put(im, edge(np.hypot(X, Y + 1) - 28), shade(hexc("f0523f"), 1.12 - .30 * (Y + 28) / 56))
    put(im, .35 * edge(np.hypot(X / 1.9, Y + 17) - 8), np.array([255., 255, 255]))
    q = poly(X, Y, ((4, -20), (-12, 3), (-1, 3), (-5, 20), (12, -5), (1, -5)))
    put(im, edge(q - 2.6), hexc("7a1c1f")); put(im, edge(q - .6), hexc("ffe27a")); return down(im)
for i, c in enumerate(CAST):
    cell(0, i, segment(c[3])); cell(1, i, segment(c[3], c[4], c[5])); cell(4, i, tail(i)); cell(5, i, ball(c[8]))
cell(6, 7, boost_button())
FC, PC = 96, 160                                          # face cell in play (row 2 is a blink), portrait cell on the title
key = B / f"faces-{hashlib.sha256((ROOT / 'tools/characters.py').read_bytes()).hexdigest()[:12]}.npz"      # redrawn only when characters.py changes
if key.exists(): P = np.load(key)["a"], np.load(key)["b"]; P = list(P[0]) + list(P[1])
else:
  with ThreadPoolExecutor(4) as pool:                        # numpy releases the interpreter lock, so threads help
    P = list(pool.map(lambda q: face(*q), [(i, FC, k) for k in (False, True) for i in range(8)] + [(i, PC) for i in range(8)]))
  for old in B.glob("faces-*.npz"): old.unlink()
  np.savez_compressed(key, a=np.array(P[:16]), b=np.array(P[16:]))
faces = np.vstack([np.hstack(P[:8]), np.hstack(P[8:16])]); portraits = np.vstack([np.hstack(P[16:20]), np.hstack(P[20:])])
for n, im in (("faces", faces), ("portraits", portraits)): Image.fromarray(im).save(B / f"{n}.png")
for j, q in enumerate(("fbf3df", "c2402f", "2f8f8a", "3a5a9a")): cell(6, j, button_sprite(q))
cell(6, 4, shadow()); cell(6, 5, crown()); cell(7, 0, arrow()); cell(7, 1, badge()); cell(6, 6, spark())
Image.fromarray(atlas).save(B / "atlas.png")

# ---- kilim ground: flat-weave tile that repeats, quiet enough to read snakes on
T = 256
def weave(n, m):
    y, x = np.mgrid[0:n, 0:m]
    return .965 + .035 * np.sin(np.pi * y) + .022 * ((x // 2 + y // 3) % 2) + rng.normal(0, .012, (n, m))
STEP = 8
def motif():
    g = np.zeros((32, 32), int); y, x = np.mgrid[0:32, 0:32]
    d = np.abs(x - 15.5) + np.abs(y - 15.5)
    g[(d >= 9) & (d < 11)] = 1; g[(d < 5)] = 2; g[(d < 2)] = 1
    for a in (-1, 1):                                    # ram's-horn hooks on the diamond
        for b in (-1, 1):
            for p in ((12, 0), (12, 1), (12, 2), (11, 3), (13, 3)):
                g[int(15.5 + b * (p[1] + .5)), int(15.5 + a * p[0])] = 1
    e = np.abs(np.minimum(x, 31 - x) + .5) + np.abs(np.minimum(y, 31 - y) + .5)
    g[e < 5] = 3; g[e < 2] = 1
    return np.kron(g, np.ones((STEP, STEP), int))
COL = np.array([hexc("e6d3ab"), hexc("d9bd8b"), hexc("dcc294"), hexc("d3ba8c")])
COL = COL[0] + (COL - COL[0]) * (2 / 3)                  # keep the motif, a third quieter
y, x = np.mgrid[0:T, 0:T]; u = np.minimum(x, T - 1 - x); v = np.minimum(y, T - 1 - y)      # mirrored, so the tile has no seam
texture = .979 + .009 * np.cos(2 * np.pi * u / 4) * np.cos(2 * np.pi * v / 4) + .004 * np.cos(2 * np.pi * (u + v) / 8)
ground = (COL[motif()] * texture[..., None]).round().clip(0, 255).astype(np.uint8)
Image.fromarray(ground).save(B / "ground.png")
# border band: 64 px deep, tiles along x; outer edge at the top with fringe
bw = np.zeros((96, 128, 4)); y, x = np.mgrid[0:96, 0:128]
band = np.where((y < 40) | (y > 88), 1, 0); z = np.abs((x // 4 * 4 + 2) % 32 - 16) / 2 + (y // 4 * 4) - 58
cols = np.where((y < 38)[..., None], hexc("7a1c1f"), hexc("b8322a")); cols = np.where(((z > 0) & (z < 10))[..., None], hexc("f0d9a8"), cols)
cols = np.where((z >= 10)[..., None] & (y < 90)[..., None], hexc("2b4a86"), cols); cols = np.where((y >= 90)[..., None], hexc("3f2718"), cols)
bw[..., :3] = cols * weave(96, 128)[..., None]; bw[..., 3] = 255
fr = y < 28; strand = np.abs((x + 1.5 * np.sin(y / 5 + x // 8)) % 8 - 4) < 2.3 - (y < 8) * .8
bw[fr & strand, :3] = (hexc("f3e6c6") * (.82 + .2 * np.sin(y * .9 + x)[..., None]))[fr & strand]; bw[fr & ~strand, 3] = 0
border = bw.clip(0, 255).astype(np.uint8); Image.fromarray(border).save(B / "border.png")
y, x = np.mgrid[0:T, 0:T]
grain = np.sin((y + 5 * np.sin(2 * np.pi * x / T) + 3 * np.sin(4 * np.pi * x / T + y // 64)) * 2 * np.pi / 16) * .05 + np.sin(y * 2 * np.pi / 5.12) * .02
wood = (hexc("4b3020") * (1 + grain - .35 * (y % 64 < 2))[..., None]).clip(0, 255).astype(np.uint8); Image.fromarray(wood).save(B / "wood.png")

# ---- 5x7 font with Turkish marks, one bitmask per row, 11 rows (3 above for marks, 1 below)
F = {"A":"0E11111F111111","B":"1E11111E11111E","C":"0E11101010110E","D":"1E11111111111E","E":"1F10101E10101F","F":"1F10101E101010","G":"0E11101711110F",
"H":"1111111F111111","I":"0E04040404040E","J":"0702020202120C","K":"11121418141211","L":"1010101010101F","M":"111B1515111111","N":"11191513111111","O":"0E11111111110E",
"P":"1E11111E101010","Q":"0E11111115120D","R":"1E11111E141211","S":"0F10100E01011E","T":"1F040404040404","U":"1111111111110E","V":"11111111110A04","W":"11111115151B11",
"X":"11110A040A1111","Y":"11110A04040404","Z":"1F01020408101F","0":"0E11131519110E","1":"040C040404040E","2":"0E11010204081F","3":"1F02040201110E","4":"02060A121F0202",
"5":"1F101E0101110E","6":"0608101E11110E","7":"1F010204080808","8":"0E11110E11110E","9":"0E11110F01020C"," ":"00000000000000",".":"00000000000C0C",",":"000000000C0408",
":":"000C0C000C0C00","-":"0000001F000000","!":"04040404040004","/":"00010204081000","<":"02040810080402",">":"08040201020408","+":"0004041F040400","?":"0E110102040004","'":"0C040800000000"}
FONT = {k: [0, 0, 0] + [int(v[i:i+2], 16) for i in range(0, 14, 2)] + [0, 0] for k, v in F.items()}
def mark(ch, base, top=(), bot=()):
    g = list(FONT[base]); g[0:len(top)] = top; g[10:10+len(bot)] = bot; FONT[ch] = g
mark("Ç", "C", bot=(4, 12)); mark("Ş", "S", bot=(4, 12)); mark("Ğ", "G", (17, 14)); mark("Ö", "O", (0, 10)); mark("Ü", "U", (0, 10)); mark("İ", "I", (0, 4))
FONT["Ü"][1] = 10; FONT["Ö"][1] = 10; FONT["İ"][1] = 4

# ---------------------------------------------------------------- sound
SR = 22050
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def pluck(m, d, bright=.5, seed=0):
    """Karplus-Strong string with fractional delay tuning."""
    f = hz(m); n = int(SR * d); N = SR / f - .5; I = int(N); fr = N - I
    r = np.random.default_rng(seed + m); buf = r.uniform(-1, 1, I + 2)
    for _ in range(int(5 - bright * 4)): buf = (buf + np.roll(buf, 1)) / 2
    y = np.zeros(n + I + 2); y[:I + 2] = buf; damp = .996 if m < 62 else .993
    for i in range(I + 2, len(y)):
        y[i] = damp * ((1 - fr) * .5 * (y[i - I] + y[i - I - 1]) + fr * .5 * (y[i - I - 1] + y[i - I - 2]))
    y = y[I + 2:]; t = np.arange(n) / SR
    return y * np.minimum(1, t / .002) * np.minimum(1, (d - t) / .03).clip(0)
def at(total, *parts):
    out = np.zeros(int(SR * total))
    for t, g, x in parts:
        i = int(t * SR); m = min(len(x), len(out) - i); out[i:i + m] += g * x[:m]
    return out
def whoosh(d=.34):
    """Soft rush of air for the boost: noise through a band that slides up and fades."""
    n = int(SR * d); r = np.random.default_rng(9).normal(0, 1, n); t = np.arange(n) / n; lo = hi = 0.; y = np.zeros(n)
    for i in range(n): a = .06 + .22 * t[i]; lo += a * (r[i] - lo); hi += a * .35 * (lo - hi); y[i] = lo - hi
    return y * np.sin(np.pi * t ** .6) ** 1.5
SFX = {                                                  # menu and button sounds; the rest is in codex_sounds.py
 "button": (.5, at(.3, (0, 1, pluck(76, .28, .9)), (.06, 1, pluck(83, .24, .9)))),
 "boost": (.22, whoosh()), "move": (.3, pluck(76, .07, .9)), "ok": (.5, at(.4, (0, 1, pluck(69, .3, .9)), (.07, 1, pluck(76, .3, .9)))),
}
snd = {}
for name, (peak, x) in SFX.items():
    k = 44; x = x.copy(); x[:k] *= np.linspace(0, 1, k); x[-220:] *= np.linspace(1, 0, 220)      # no click at either end
    x = x / np.abs(x).max() * peak; snd[name] = (x * 32767).astype("<i2").tobytes()
snd.update(SOUNDS); del snd["music"]                     # the warm piece from tools/music.py replaces it
RATE = 44100
def up(pcm):
    """Band-limited 22.05 -> 44.1 kHz, with a little silence around it so the FFT cannot wrap."""
    x = np.frombuffer(pcm, "<i2").astype(float); n = len(x); X = np.fft.rfft(x, n + 512); y = np.fft.irfft(np.append(X, np.zeros(n + 512 - len(X) + 1)), 2 * (n + 512)) * 2
    y = y[:2 * n]; y[:8] *= np.linspace(0, 1, 8); y[-16:] *= np.linspace(1, 0, 16); return y.round().clip(-32768, 32767).astype("<i2").tobytes()
snd = {k: up(v) for k, v in snd.items()}
with wave.open(str(ROOT / "shared/music.wav")) as w: assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2); snd["music"] = w.readframes(w.getnframes())
for name, pcm in snd.items():
    with wave.open(str(B / f"{name}.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(pcm)

# ---------------------------------------------------------------- pack
meta = {"skins": [{"name": n, "pattern": ["ab".index(q) for q in CAST[i][6]], "rgb": [int(v) for v in hexc(a)]} for i, (n, a) in enumerate(SKINS)], "font": FONT,
        "en": json.loads((ROOT / "shared/en.json").read_text(encoding="utf-8"))}      # the English of every text in both versions
def raw(name, im):
    if im.shape[2] == 3: im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    (D / f"{name}.z").write_bytes(im.shape[1].to_bytes(2, "little") + im.shape[0].to_bytes(2, "little") + zlib.compress(im.tobytes(), 9))
for n, im in (("atlas", atlas), ("ground", ground), ("border", border), ("wood", wood), ("faces", faces), ("portraits", portraits)): raw(n, im)
for n, p in snd.items(): (D / f"{n}.pcm").write_bytes(p)
(D / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
for f in ("rules.json", "trig.json"): shutil.copy(ROOT / "shared" / f, ROOT / "device/ilmek" / f)

src = ROOT / "web/index.html"
if src.exists():
    b64 = lambda p: base64.b64encode(Path(p).read_bytes()).decode()
    h = src.read_text(encoding="utf-8")
    data = {"rules": json.loads((ROOT/"shared/rules.json").read_text(encoding="utf-8")), "trig": json.loads((ROOT/"shared/trig.json").read_text()), "meta": meta,
            "img": {n: "data:image/png;base64," + b64(B / f"{n}.png") for n in ("atlas", "ground", "border", "wood", "faces", "portraits")}, "snd": {n: base64.b64encode(p).decode() for n, p in snd.items()}}
    h = h.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":"))).replace("/*SIM*/", (ROOT/"web/sim.js").read_text(encoding="utf-8")).replace("/*GAME*/", (ROOT/"web/game.js").read_text(encoding="utf-8"))
    (ROOT / "dist/ilmek.html").write_text(h, encoding="utf-8"); print("dist/ilmek.html", len(h) // 1024, "KB")
print("ok")
