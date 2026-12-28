#!/usr/bin/env python3
"""Game-list cover, 240x180, composed from the game's own sprites: three of the animals looking at you."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw
P = Path(__file__).resolve().parent.parent; at = Image.open(P / "build/atlas.png"); M = json.load(open(P / "device/ilmek/data/meta.json")); faces = Image.open(P / "build/portraits.png")
K = 4; im = Image.new("RGBA", (240 * K, 180 * K)); g = Image.open(P / "build/ground.png").convert("RGBA").resize((640, 640))
for x in range(-160, 960, 640):
    for y in range(-200, 720, 640): im.paste(g, (x, y))
def put(s, x, y, w, a=0):
    s = s.resize((int(w),) * 2, Image.LANCZOS).rotate(-math.degrees(a), Image.BICUBIC); L = Image.new("RGBA", im.size); L.paste(s, (int(x - w / 2), int(y - w / 2))); im.alpha_composite(L)
spr = lambda c, r, x, y, w, a=0: put(at.crop((c * 64, r * 64, c * 64 + 64, r * 64 + 64)), x, y, w, a)
def snake(k, x, y, size, lean, turn=0):
    """Comes down from behind the name and ends in an upright face; lean bends the body sideways."""
    pat = M["skins"][k]["pattern"]; w = size * .62; path = lambda t: (x + lean * math.sin(t / 420 * math.pi) , y - t)
    for i in range(16, 0, -1):
        t = i * w * .27; a, b = path(t), path(t - 4); q = math.atan2(b[1] - a[1], b[0] - a[0])
        spr(6, 4, a[0] + 10, a[1] + 14, w * 1.12)
        spr(pat[i % len(pat)], k, *a, w, q)
    spr(6, 4, x + 8, y + 26, size * 1.02); put(faces.crop((k % 4 * 160, k // 4 * 160, k % 4 * 160 + 160, k // 4 * 160 + 160)), x, y, size, math.pi / 2 + turn)
for c, r, x, y, w in ((5, 5, 62, 330, 62), (5, 3, 905, 340, 62), (6, 2, 330, 660, 60), (5, 2, 640, 668, 58)): spr(c, r, x, y, w)
snake(6, 172, 520, 330, 46, .10); snake(4, 790, 520, 330, -46, -.10); snake(0, 480, 510, 410, 30)
def finish(w, path):
    """Shrinks to w x 3w/4 and stitches the name on afterwards, so its pixels stay square at every size."""
    o = im.resize((w, w * 3 // 4), Image.LANCZOS); d = ImageDraw.Draw(o); q = (w - 240) // 2
    d.rectangle((q + 44, 5, q + 195, 54), fill=(42, 20, 16)); d.rectangle((q + 46, 7, q + 193, 52), fill=(240, 217, 168))
    for i, ch in enumerate("İLMEK"):
        for j, b in enumerate(M["font"][ch]):
            for c in range(5):
                if b >> (4 - c) & 1: x = q + 62 + (i * 6 + c) * 4; y = 7 + j * 4; d.rectangle((x, y, x + 2, y + 2), fill=(184, 50, 42))
    path.parent.mkdir(parents=True, exist_ok=True); o.convert("RGB").save(path)
finish(240, P / "device/Imgs/Ilmek.png"); finish(280, P / "device-ports/Imgs/Ilmek.png")      # APPS and PORTS lists
o = im.convert("RGB").resize((1200, 900), Image.LANCZOS).crop((0, 250, 1200, 880)); t = Image.open(P / "device/Imgs/Ilmek.png").crop((44, 5, 196, 55)).resize((456, 150), Image.NEAREST); o.paste(t, (372, 16))
(P / "docs").mkdir(exist_ok=True); o.save(P / "docs/share.jpg", quality=88)                 # link preview
faces.crop((0, 0, 160, 160)).rotate(-90).save(P / "docs/icon.png")                          # the cat, upright
