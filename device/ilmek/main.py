#!/usr/bin/env python3
"""ILMEK for Anbernic stock OS. Standard library + the SDL2 already on the device."""
import ctypes, json, math, os, struct, sys, time, zlib
import sdl as S
from sim import Sim, R, U
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "data")
SAVE = os.environ.get("ILMEK_SAVE", os.path.join(HERE, "save.json"))
INK, PAPER, RED, WINE = (42, 20, 16), (240, 217, 168), (184, 50, 42), (122, 28, 31)
M = json.load(open(os.path.join(DATA, "meta.json"), encoding="utf-8"))
UPPER = {"i": "İ", "ı": "I"}; LANGS = ("tr", "en")


def saved():
    """The record, the last snake and the language. A damaged file (cards do fail) must never keep the game from opening."""
    try:
        with open(SAVE, "rb") as f: s = json.loads(f.read(4096))
        d = {k: s[k] for k in ("skin", "best") if type(s.get(k)) is int and 0 <= s[k] < 10 ** 7}
        if s.get("lang") in LANGS: d["lang"] = s["lang"]
        return d
    except (OSError, ValueError, AttributeError, RecursionError): return {}


class Audio:
    """Mixes music + effects with SDL's own C mixer into a short queue."""
    CH = 2940                                             # bytes per tick: 44100 Hz / 30 * 2
    def __init__(self):
        self.dev = 0; self.voices = []; self.pos = 0; self.on = True
        self.snd = {f[:-4]: open(os.path.join(DATA, f), "rb").read() for f in os.listdir(DATA) if f.endswith(".pcm")}
        want = S.Spec(44100, S.S16, 1, 0, 1024, 0, 0, None, None)
        self.dev = S.OpenAudio(None, 0, ctypes.byref(want), None, 0)
        if self.dev: S.PauseAudio(self.dev, 0)
        else: print("ses acilamadi:", S.GetError())
    def play(self, n, vol=1.0):
        if self.on and len(self.voices) < 8: self.voices.append([self.snd[n], 0, int(vol * 128)])
    def pump(self):
        if not self.dev: return
        n = self.CH; m = self.snd["music"]
        for _ in range(4):
            if S.Queued(self.dev) >= n * 3: break
            buf = ctypes.create_string_buffer(n)
            if self.on:
                c = m[self.pos:self.pos + n]; self.pos += n
                if len(c) < n: self.pos = n - len(c); c += m[:self.pos]
                S.Mix(buf, c, S.S16, n, 57)
                for v in self.voices:
                    c = v[0][v[1]:v[1] + n]; v[1] += n
                    if c: S.Mix(buf, c, S.S16, len(c), v[2])
                self.voices = [v for v in self.voices if v[1] < len(v[0])]
            S.Queue(self.dev, buf.raw, n)


class Pad:
    """Reads the pad straight from evdev, as the stock apps do. Keyboard events cover desktop testing."""
    KEYS = {304: "a", 305: "b", 306: "y", 307: "x", 308: "e", 309: "f", 314: "g", 315: "h", 310: "m", 311: "p", 312: "q"}      # e f g h = L1 R1 L2 R2
    STICKS = ((2, 3), (4, 5))                             # left and right, x and y, -4096..4096: read from the RG40XXH on 2026-12-28
    BOOST = "abxyefgh"                                    # every button under a thumb or finger speeds up
    SDLK = {82: "u", 81: "d", 80: "l", 79: "r", 44: "a", 40: "a", 41: "b", 19: "p", 16: "m", 20: "q"}
    SIZE = struct.calcsize("llHHi")
    def __init__(self, path):
        self.held = {}; self.other = {}; self.news = False; self.hits = []; self.fd = -1; self.ev = ctypes.create_string_buffer(128)
        try: self.fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        except OSError as e: print("girdi yok:", path, e)
        self.axes = dict.fromkeys(sum(self.STICKS, ()), 0.); self.flick = 0
    def tilt(self, n=0):
        """Stick n (0 left: steers, 1 right: boosts) as (x, y) in -1..1; nothing inside the dead zone."""
        a, b = self.STICKS[n]; q = self.axes[a], self.axes[b]; return q if math.hypot(*q) > .35 else (0, 0)
    def set(self, k, v):
        if v and not self.held.get(k): self.hits.append(k)
        self.held[k] = bool(v)
    def feed(self, data):
        for i in range(0, len(data) - self.SIZE + 1, self.SIZE):
            _, _, t, c, v = struct.unpack_from("llHHi", data, i)
            if t == 3 and c == 16: self.set("l", v < 0); self.set("r", v > 0)
            elif t == 3 and c == 17: self.set("u", v < 0); self.set("d", v > 0)
            elif t == 1 and c in self.KEYS:
                if v != 2: self.set(self.KEYS[c], v)
            elif t in (1, 3):                             # sticks steer; every range, and any unknown key, is noted in the log
                if t == 3 and c in self.axes: self.axes[c] = max(-1., min(1., v / 4096))
                q = self.other.setdefault((t, c), [v, v])
                if v < q[0] or v > q[1] or q == [v, v]: q[:] = [min(q[0], v), max(q[1], v)]; self.news = True
    def poll(self):
        self.hits = []
        if self.fd >= 0:
            try:
                for _ in range(16):                       # a restless stick sends many packets; never let them queue up
                    b = os.read(self.fd, self.SIZE * 64); self.feed(b)
                    if len(b) < self.SIZE * 64: break
            except BlockingIOError: pass
            except OSError as e: print("girdi koptu:", e); os.close(self.fd); self.fd = -1
        while S.PollEvent(self.ev):
            t = struct.unpack_from("I", self.ev, 0)[0]
            if t == 0x100: self.hits.append("quit")
            elif t in (0x300, 0x301) and self.fd < 0 and not self.ev.raw[13]:
                k = self.SDLK.get(struct.unpack_from("i", self.ev, 16)[0])
                if k: self.set(k, t == 0x300)
        x = self.tilt()[0]; f = 1 if x > .6 else -1 if x < -.6 else 0 if abs(x) < .35 else self.flick      # a push sideways moves the menu once
        if f and f != self.flick: self.hits.append("r" if f > 0 else "l")
        self.flick = f; return self.hits
    def boost(self): return 1 if any(self.held.get(k) for k in self.BOOST) or self.tilt(1) != (0, 0) else 0      # pushing the right stick any way
    def want(self):
        h = self.held; x = bool(h.get("r")) - bool(h.get("l")); y = bool(h.get("d")) - bool(h.get("u"))
        if x == y == 0: x, y = self.tilt()                # the d-pad wins; the stick gives every angle
        return -1 if x == y == 0 else round(math.atan2(y, x) * 512 / math.pi) & 1023


class Game:
    def __init__(self, seed=None, pad="/dev/input/event1"):
        self.seed = seed
        self.store = saved(); self.lang = self.store.get("lang", "tr")
        S.SetHint(b"SDL_RENDER_SCALE_QUALITY", b"1")
        if S.Init(0x20 | 0x10): sys.exit("SDL_Init: %s" % S.GetError())
        dummy = os.environ.get("SDL_VIDEODRIVER") == "dummy" or sys.platform == "darwin"
        win = S.CreateWindow(b"ILMEK", 0x1FFF0000, 0x1FFF0000, 640, 480, 4 if dummy else 0x1001 | 4)
        self.r = S.CreateRenderer(win, -1, 2 | 4) or S.CreateRenderer(win, -1, 1)
        if not self.r: sys.exit("Renderer: %s" % S.GetError())
        w, h = ctypes.c_int(), ctypes.c_int(); S.GetWindowSize(win, ctypes.byref(w), ctypes.byref(h))
        self.W, self.H = w.value or 640, h.value or 480; print("ILMEK", R["version"], "ekran", self.W, self.H)
        S.ShowCursor(0); S.DrawBlend(self.r, 1); self.calls = 0; self.texts = {}
        self.src = [[S.Rect(c * 64, r * 64, 64, 64) for c in range(8)] for r in range(8)]; self.dst = S.Rect()
        self.tex = {n: self.load(n) for n in ("atlas", "ground", "border", "wood", "faces", "portraits")}
        self.audio = Audio(); self.pad = Pad(pad)
        self.sel = self.store.get("skin", 0) % len(M["skins"]); self.fx = []; self.cam = [0, 0]; self.lb = []
        self.frame = 0; self.toast = None; self.over = None; self.quit = False; self.rank = 99; self.eatn = 0; self.reign = 0; self.turn = None; self.view = (0, 0); self.home(); self.mode = "lang"

    # ---- drawing helpers
    def load(self, n):
        b = open(os.path.join(DATA, n + ".z"), "rb").read()
        w = int.from_bytes(b[:2], "little"); h = int.from_bytes(b[2:4], "little"); return self.mk(w, h, zlib.decompress(b[4:]))
    def mk(self, w, h, px):
        t = S.CreateTexture(self.r, S.RGBA32, 0, w, h); S.UpdateTexture(t, None, px, w * 4); S.BlendMode(t, 1); return t
    def spr(self, c, r, x, y, w, ang=None, alpha=255):
        d = self.dst; d.w = d.h = w = int(w); d.x = int(x) - w // 2; d.y = int(y) - w // 2; self.calls += 1
        if alpha != 255: S.AlphaMod(self.tex["atlas"], alpha)
        if ang is None: S.Copy(self.r, self.tex["atlas"], self.src[r][c], d)
        else: S.CopyEx(self.r, self.tex["atlas"], self.src[r][c], d, ang * 57.29578, None, 0)
        if alpha != 255: S.AlphaMod(self.tex["atlas"], 255)
    def face(self, n, i, x, y, w, ang, shut=False):
        """Animal face; the chin points along the angle. faces: 96 px, second row blinks. portraits: 160 px, four a row."""
        d = self.dst; d.w = d.h = w = int(w); d.x = int(x) - w // 2; d.y = int(y) - w // 2; self.calls += 1
        q = S.Rect(i % 4 * 160, i // 4 * 160, 160, 160) if n == "portraits" else S.Rect(i * 96, 96 if shut else 0, 96, 96)
        S.CopyEx(self.r, self.tex[n], q, d, ang * 57.29578, None, 0)
    def rect(self, x, y, w, h, c, a=255):
        d = self.dst; d.x, d.y, d.w, d.h = int(x), int(y), int(w), int(h); S.Color(self.r, *c, a); S.FillRect(self.r, d); self.calls += 1
    def say(self, s): return s if self.lang == "tr" else M["en"].get(s, s)      # Turkish in the code, English from shared/en.json
    def text(self, s, x, y, k=2, col=INK, al=0, stitch=False, alpha=255):
        s = "".join(UPPER.get(c, c.upper()) for c in str(s)) if self.lang == "tr" else str(s).upper(); key = (s, k, col, stitch); t = self.texts.get(key)
        if t is None:
            if len(self.texts) > 160:
                for q in self.texts.values(): S.DestroyTexture(q[0])
                self.texts.clear()
            z = max(1, round(k * 2)); on = bytes(col) + b"\xff"; off = bytes(4); rows = []      # drawn at 2x, so half sizes stay crisp
            for j in range(12):
                for q in range(z):
                    line = b""
                    for ch in s:
                        g = M["font"].get(ch, M["font"][" "])[j]
                        for c in range(6):
                            lit = c < 5 and g >> (4 - c) & 1
                            if stitch and lit: line += b"".join(on if (abs(i - q) < z * .2 or abs(i + q - z + 1) < z * .2) and .1 * z < i < .9 * z and .1 * z < q < .9 * z else off for i in range(z))
                            else: line += (on if lit else off) * z
                    rows.append(line)
            w = len(rows[0]) // 4 if s else 1; t = self.texts[key] = (self.mk(max(1, w), len(rows), b"".join(rows) or bytes(4 * len(rows))), w, len(rows))
        w = t[1] / 2; d = self.dst; d.w = int(w); d.h = t[2] // 2; d.y = int(y - 3 * k)
        d.x = int(x - ((w - k) / 2 if al == 1 else w - k if al == 2 else 0)); S.AlphaMod(t[0], alpha); S.Copy(self.r, t[0], None, d); self.calls += 1
    def panel(self, x, y, w, h):
        self.rect(x - 3, y - 3, w + 6, h + 6, INK); self.rect(x, y, w, h, PAPER)
        for i in range(8, w - 14, 13): self.rect(x + i, y + 5, 8, 2, RED); self.rect(x + i, y + h - 7, 8, 2, RED)
        for i in range(8, h - 14, 13): self.rect(x + 5, y + i, 2, 8, RED); self.rect(x + w - 7, y + i, 2, 8, RED)
    def tile(self, n, x0, y0, x1, y1, ox, oy):
        d = S.Rect(0, 0, 256, 256)
        for y in range(y0 // 256 * 256, y1, 256):
            for x in range(x0 // 256 * 256, x1, 256): d.x = x - ox; d.y = y - oy; S.Copy(self.r, self.tex[n], None, d); self.calls += 1

    # ---- scene
    def new_seed(self): return self.seed if self.seed is not None else int(time.time() * 1000) % 1000000 + 1
    def home(self): self.mode = "title"; self.sim = Sim(self.new_seed(), 0, True); self.fx = []
    def start(self):
        self.sim = Sim(self.new_seed(), self.sel); self.mode = "play"; self.fx = []; self.rank = 99
        self.was = self.reign = 0; self.toast = [110, self.say("Halka kur, içindekini topla")]; self.audio.play("ok"); self.store["skin"] = self.sel; self.save()
    def save(self):
        try:
            with open(SAVE + ".tmp", "w") as f: json.dump(self.store, f)
            os.replace(SAVE + ".tmp", SAVE)
        except OSError as e: print("kayit:", e)

    def world(self):
        sim = self.sim; W, H = self.W, self.H; f = sim.snakes[0]
        if self.sim.demo:
            if not f.alive: f = (sim.ranking() or [f])[0]
            self.cam[0] += (f.x / U - self.cam[0]) * .05; self.cam[1] += (f.y / U - self.cam[1]) * .05
        else: self.cam = [f.x / U, f.y / U]
        m = 110; ox = max(-m, min(R["w"] + m - W, int(self.cam[0] - W / 2))); oy = max(-m, min(R["h"] + m - H, int(self.cam[1] - H / 2)))
        out = ox < 0 or oy < 0 or ox + W > R["w"] or oy + H > R["h"]
        if out: self.tile("wood", ox, oy, ox + W, oy + H, ox, oy); S.Clip(self.r, S.Rect(-ox, -oy, R["w"], R["h"]))
        self.tile("ground", max(0, ox), max(0, oy), min(R["w"], ox + W), min(R["h"], oy + H), ox, oy)
        if out: S.Clip(self.r, None); self.border(ox, oy)
        F = R["foodCell"]
        for j in range(max(0, (oy - 20) // F), (oy + H + 20) // F + 1):
            for i in range(max(0, (ox - 20) // F), (ox + W + 20) // F + 1):
                for x, y, v, c in sim.grid.get(j * 64 + i, ()):
                    x = x // U - ox; y = y // U - oy
                    if v == 4: self.spr(6, c % 4, x, y, 24)
                    else: self.spr(5, c, x, y, 26 if v > 4 else 21 if v > 1 else 17)
        self.view = (ox, oy); shown = [s for s in sim.snakes if s.alive]
        for s in shown:
            b = s.box; m = s.r * 4
            if b[0] // U < ox + W + m and b[1] // U < oy + H + m and b[2] // U > ox - m and b[3] // U > oy - m: self.snake(s, ox, oy)
        for e in self.fx:
            p = e["t"] / e["d"]; k = e["k"]
            if k == "pull":
                s = sim.snakes[e["id"]]; x = e["x"] + (s.x / U - e["x"]) * p * p - ox; y = e["y"] + (s.y / U - e["y"]) * p * p - oy
                if e["v"] == 4: self.spr(6, e["c"] % 4, x, y, 18 * (1 - p / 2), p * 6)
                else: self.spr(5, e["c"], x, y, 18 * (1 - p / 2), p * 6)
            elif k == "loop":
                for i, q in enumerate(e["P"]):
                    if (i + e["t"]) % 2 == 0: self.spr(6, 6, q[0] - ox, q[1] - oy, 16, p * 2, int(255 * (1 - p)))
            elif k == "die":
                for i in range(8):
                    a = i * math.pi / 4 + e["c"]; q = 10 + p * 60
                    self.spr(6, 6, e["x"] - ox + math.cos(a) * q, e["y"] - oy + math.sin(a) * q, 14, a + p * 3, int(255 * (1 - p)))
            elif k == "puff": self.spr(6, 6, e["x"] - ox, e["y"] - oy, 15 * (1 - p * .6), p * 2, int(190 * (1 - p)))
            else: self.text(e["s"], e["x"] - ox, e["y"] - oy - p * 36, 3, WINE, 1, alpha=int(255 * min(1, 2 - 2 * p)))
        for s in shown:
            if s.id or sim.demo:
                x = s.x // U - ox; y = s.y // U - oy
                if 0 < x < W and 0 < y < H: king = bool(self.lb) and self.lb[0] is s; self.text(self.say("Kral ") + self.say(s.name) if king else self.say(s.name), x, y - (s.r * .8 + self.crown(s) if king else s.r * 1.9) - 14, 1, WINE if king else INK, 1)

    def snake(self, s, ox, oy):
        X = [v // U - ox for v in s.nx]; Y = [v // U - oy for v in s.ny]; w = s.r * 64 / 27; m = -w; W, H = self.W + w, self.H + w; shut = (self.frame + s.id * 37) % 110 < 5
        pat = M["skins"][s.skin]["pattern"]; np = len(pat); k = s.skin; e = len(X) - 1; spr = self.spr; atan2 = math.atan2
        ghost = not self.sim.demo and self.sim.tick - s.tick0 < R["shield"]      # see-through: cannot hit or be hit yet
        if ghost:
            for n in ("atlas", "faces"): S.AlphaMod(self.tex[n], int(140 + 38 * math.sin(self.frame * .5)))
        for i in range(e, 0, -2):
            if m < X[i] < W and m < Y[i] < H: spr(6, 4, X[i] + 3, Y[i] + 6, w * 1.08)
        a = atan2(s.ny[e - 1] - s.ny[e], s.nx[e - 1] - s.nx[e]); q = s.r * 1.3
        spr(4, k, X[e] - math.cos(a) * q, Y[e] - math.sin(a) * q, w * .95, a)
        for i in range(e, 0, -1):
            x = X[i]; y = Y[i]
            if m < x < W and m < y < H:
                spr(pat[i % np], k, x, y, w * (.72 + .07 * (e - i)) if i > e - 4 else w, atan2(s.ny[i - 1] - s.ny[i], s.nx[i - 1] - s.nx[i]))
        spr(6, 4, X[0] + 4, Y[0] + 8, w * 1.4); self.face("portraits" if s.r > 28 and not shut else "faces", k, X[0], Y[0], s.r * 3.8, s.h * math.pi / 512, shut)      # big heads need the sharper picture
        if ghost:
            for n in ("atlas", "faces"): S.AlphaMod(self.tex[n], 255)
        if self.lb and self.lb[0] is s: c = self.crown(s); spr(6, 5, X[0], Y[0] - s.r * .95 - c / 2, c)
    def crown(self, s): return min(s.r * 2.7, 72)         # stops growing before it hides what is ahead

    def border(self, ox, oy):
        W, H, w, h = self.W, self.H, R["w"], R["h"]; src = S.Rect(0, 0, 128, 96); d = S.Rect(); pivot = S.Rect(0, 93, 0, 0)
        def seg(x, y, dx, dy, ang, n):
            for i in range(0, n, 128):
                src.w = min(128, n - i); d.w = src.w; d.h = 96; px = x + dx * i - ox; py = y + dy * i - oy
                if -130 < px < W + 130 and -130 < py < H + 130:
                    d.x = px; d.y = py - 93; S.CopyEx(self.r, self.tex["border"], src, d, ang, pivot, 0); self.calls += 1
        if ox < 10: seg(0, h, 0, -1, -90, h)
        if ox + W > w - 10: seg(w, 0, 0, 1, 90, h)
        if oy < 10: seg(0, 0, 1, 0, 0, w)
        if oy + H > h - 10: seg(w, h, -1, 0, 180, w)

    def king_arrow(self, p):
        """The king is the longest snake: a crown and an arrow around your head point to him while he is out of sight."""
        k = self.lb[0] if self.lb else p
        if not p.alive or k is p or not k.alive: return
        kx = k.x / U - self.view[0]; ky = k.y / U - self.view[1]
        if 20 < kx < self.W - 20 and 20 < ky < self.H - 20: self.turn = None; return
        x = p.x // U - self.view[0]; y = p.y // U - self.view[1]; to = math.atan2(ky - y, kx - x)      # whole pixels, like the head, so the badge does not shake
        if self.turn is None: self.turn = to
        self.turn += math.atan2(math.sin(to - self.turn), math.cos(to - self.turn)) * .2; a = self.turn; d = p.r + 100; c = math.cos(a); q = math.sin(a)
        self.spr(7, 1, x + c * (d - 40), y + q * (d - 40), 52); self.spr(6, 5, x + c * (d - 40), y + q * (d - 40) - 1, 38); self.spr(7, 0, x + c * d, y + q * d, 42, a)

    def hud(self):
        p = self.sim.snakes[0]; W, H = self.W, self.H; self.king_arrow(p)
        self.rect(10, 10, 132, 50, PAPER, 224); self.text("%d cm" % p.mass, 20, 18, 3, WINE); self.text("%s%d%s%d" % (self.say("İlmek "), p.loops, self.say("  Söküm "), p.kills), 20, 46, 1)
        L = self.lb[:5]; me = self.lb.index(p) if p in self.lb else 0
        if me > 4: L = L + [p]
        self.rect(W - 150, 10, 140, len(L) * 17 + 8, PAPER, 224)
        self.spr(6, 5, W - 166, 24, 28)
        for i, s in enumerate(L):
            c = RED if s is p else INK; y = 17 + i * 17
            self.text("%d %s" % (i + 1 if i < 5 else me + 1, self.say(s.name)), W - 142, y, 1.5, c); self.text(s.mass, W - 16, y, 1.5, c, 2)
        x = W - 94; y = H - 73; self.rect(x - 2, y - 2, 88, 67, INK, 190); self.rect(x, y, 84, 63, (217, 189, 139))
        for s in self.sim.snakes:
            if s.alive:
                z = 5 if s is p else 3; self.rect(x + s.x / U / R["w"] * 84 - z / 2, y + s.y / U / R["h"] * 63 - z / 2, z, z, tuple(M["skins"][s.skin]["rgb"]))
        if self.lb and self.lb[0].alive: self.spr(6, 5, x + self.lb[0].x / U / R["w"] * 84, y + self.lb[0].y / U / R["h"] * 63 - 7, 20)
        self.spr(6, 7, 54, H - 66, 64 if p.boost else 74, None, 255 if p.mass > R["minBoost"] else 90); self.text("A", 54, H - 24, 1.5, INK, 1)      # sinks while held, fades without yarn
        if self.toast:
            w = len(self.toast[1]) * 12 + 24; a = min(255, self.toast[0] * 17)
            self.rect(W / 2 - w / 2, H - 58, w, 32, INK, a); self.text(self.toast[1], W / 2, H - 49, 2, PAPER, 1, alpha=a)

    def lang_menu(self):
        """The way in: two big buttons, each in its own language, with the last choice already picked."""
        c = self.W // 2; y = (self.H - 480) // 2
        self.panel(c - 130, y + 16, 260, 88); self.text("İLMEK", c, y + 42, 7, RED, 1, True); self.panel(c - 290, y + 122, 580, 340)
        self.text("DİL / LANGUAGE", c, y + 150, 3, RED, 1); self.face("portraits", self.sel, c, y + 242 + math.sin(self.frame * .1) * 3, 128, math.pi / 2)
        for v, s, x in (("tr", "TÜRKÇE", c - 248), ("en", "ENGLISH", c + 8)):
            on = v == self.lang; self.rect(x, y + 316, 240, 76, (255, 210, 87) if on else INK); self.rect(x + 5, y + 321, 230, 66, RED if on else (217, 189, 139))
            self.text(s, x + 120, y + 344, 4, (255, 240, 196) if on else INK, 1)
        self.text(self.say("Yön: Seç   A: Tamam   Menu: Çık"), c, y + 424, 1.5, INK, 1); self.version(c, y)
    def version(self, c, y): self.text("v" + R["version"], c + 274, y + 440, 1.5, WINE, 2)      # from shared/rules.json

    def title(self):
        c = self.W // 2; y = (self.H - 480) // 2; f = self.frame; k = self.sel; s = M["skins"][k]; pat = s["pattern"]
        self.panel(c - 130, y + 16, 260, 88); self.text("İLMEK", c, y + 42, 7, RED, 1, True); self.panel(c - 290, y + 122, 580, 340)
        hx = c - 28; hy = y + 228 + math.sin(f * .1) * 3
        def pt(t):                                        # the chosen snake hangs over its own back, looking at you
            if t < 16: return hx, hy - t
            if t < 82: a = (t - 16) / 42; return hx - 42 + 42 * math.cos(a), hy - 16 - 42 * math.sin(a)
            x = t - 82; return hx - 42 - x, hy - 58 + 26 * (1 - math.cos(x / 62)) + math.sin(x * .05 - f * .13) * 4 * min(1, x / 40)
        for i in range(9, 0, -1):
            p = pt(i * 24); q = pt(i * 24 - 6); a = math.atan2(q[1] - p[1], q[0] - p[0])
            if i == 9: self.spr(4, k, p[0] - math.cos(a) * 34, p[1] - math.sin(a) * 34, 64, a)
            self.spr(pat[i % len(pat)], k, p[0], p[1], 78 - (i - 6) * 7 if i > 6 else 78, a)
        self.face("portraits", k, hx, hy + 4, 136, math.pi / 2)
        for i, n in enumerate(self.say(s["name"]).split(" ")): self.text(n, c + 168, y + 150 + i * 32, 2 if i else 3, INK if i else RED, 1)
        if self.store.get("best"): self.text("%s%d cm" % (self.say("Rekor "), self.store["best"]), c + 168, y + 208, 1.5, INK, 1)
        self.rect(c + 80, y + 238, 176, 44, WINE); self.rect(c + 80, y + 234, 176, 44, RED if f % 60 < 42 else (208, 72, 60)); self.text(self.say("A: Başla"), c + 168, y + 246, 3, (255, 240, 196), 1)
        for i in range(len(M["skins"])):
            x = c - 264 + 66 * i + 33; on = i == k
            if on: self.rect(x - 35, y + 312, 70, 82, RED); self.rect(x - 32, y + 315, 64, 76, (255, 210, 87))
            self.face("faces", i, x, y + 354 + (math.sin(f * .2) * 3 if on else 0), 66 if on else 54, math.pi / 2, (f + i * 23) % 130 < 5)
        self.text(self.say("Yön: Seç   A: Başla   B: Dil   Menu: Çık"), c, y + 424, 1.5, INK, 1); self.version(c, y)

    def gameover(self):
        o = self.over; c = self.W // 2; y = (self.H - 480) // 2; self.panel(c - 170, y + 96, 340, 290)
        self.text(self.say("Yeni rekor!" if o["rec"] else "Söküldün"), c, y + 126, 4, RED, 1)
        for i, (a, b) in enumerate((("Boy", "%d cm" % o["best"]), ("En iyi sıra", "%d%s" % (o["rank"], "." if self.lang == "tr" else "")), ("Söküm", o["kills"]), ("İlmek", o["loops"]), ("Rekor", "%d cm" % self.store["best"]))):
            self.text(self.say(a), c - 136, y + 184 + i * 27); self.text(b, c + 136, y + 184 + i * 27, 2, WINE, 2)
        self.text(self.say("A: Tekrar  B: Yılan seç"), c, y + 344, 2, RED, 1); self.face("portraits", self.sel, c, y + 64, 118, math.pi / 2)

    # ---- flow
    def press(self, k):
        m = self.mode
        if k == "quit" or (k == "q" and m != "play"): self.quit = True
        elif k == "q": self.mode = "pause"                # MENU in a round asks first, so a slip does not end it
        elif k == "m": self.audio.on = not self.audio.on
        elif m == "title":
            if k in "lr": self.sel = (self.sel + (1 if k == "r" else -1)) % len(M["skins"]); self.audio.play("move")
            elif k in "ap": self.start()
            elif k == "b": self.mode = "lang"
        elif m == "lang":
            if k in "lrud":
                v = LANGS[k in "rd"]
                if v != self.lang: self.lang = v; self.audio.play("move")
            elif k in "ap": self.store["lang"] = self.lang; self.save(); self.mode = "title"; self.audio.play("ok")
        elif m == "play":
            if k == "p": self.mode = "pause"
        elif m == "pause":
            if k == "b": self.home()
            elif k in "pa": self.mode = "play"
        elif m == "over" and self.over["t"] > 20:
            if k in "ap": self.start()
            elif k == "b": self.home()

    def tick(self):
        self.frame += 1
        if self.mode == "pause": return
        sim = self.sim; p = sim.snakes[0]; play = self.mode == "play"
        sim.step(self.pad.want() if play else -1, self.pad.boost() if play else 0)
        if play:
            if p.boost and not self.was: self.audio.play("boost", .8)
            self.was = p.boost
        if self.frame % 2 == 0:
            for s in sim.snakes:
                if s.alive and s.boost and abs(s.x / U - self.cam[0]) < 400 and abs(s.y / U - self.cam[1]) < 300:
                    q = s.r if self.frame % 4 else -s.r; b = s.h * math.pi / 512; self.fx.append({"k": "puff", "x": s.nx[2] / U - math.sin(b) * q, "y": s.ny[2] / U + math.cos(b) * q, "t": 0, "d": 14})
        if self.frame % 10 == 0 or not self.lb or sim.tick == 1: self.lb = sim.ranking()
        if play and p.alive and sim.tick > 30: self.rank = min(self.rank, self.lb.index(p) + 1)
        a = self.audio
        if play and p.alive:
            k = self.lb[0]
            if k is p:
                if not self.reign and sim.tick > 150: self.reign = 1; a.play("record", .7); self.toast = [80, self.say("Artık kral sensin!")]
            else:
                if k.mass > p.mass + 15: self.reign = 0
                if sim.tick == 200 and not self.toast: self.toast = [110, self.say("Ok, kralı gösteriyor")]
        for e in sim.ev:
            me = e[1] == 0 and not sim.demo
            if e[0] in ("eat", "pull"):
                f = e[2]; self.fx.append({"k": "pull", "id": e[1], "x": f[0] / U, "y": f[1] / U, "v": f[2], "c": f[3], "t": 0, "d": 4 if e[0] == "eat" else 11})
                if me and e[0] == "eat":
                    if f[2] == 4: a.play("button")
                    else: a.play("eat%d" % (self.eatn % 3), .8); self.eatn += 1
            elif e[0] == "loop":
                self.fx.append({"k": "loop", "P": [(x / U, y / U) for x, y in zip(e[4], e[5])], "t": 0, "d": 18})
                if me: self.fx.append({"k": "num", "s": "+%d" % e[3], "x": p.x / U, "y": p.y / U - p.r * 2.6 - 14, "t": 0, "d": 32}); a.play("loop")
            elif e[0] == "die":
                self.fx.append({"k": "die", "x": e[3] / U, "y": e[4] / U, "c": e[1], "t": 0, "d": 16})
                if me:
                    rec = p.best > self.store.get("best", 0)
                    if rec: self.store["best"] = p.best; self.save()
                    a.play("record" if rec else "die"); self.over = {"best": p.best, "kills": p.kills, "loops": p.loops, "rank": self.rank, "rec": rec, "t": 0}; self.mode = "over"
                elif e[2] == 0 and not sim.demo: a.play("cut"); self.toast = [90, self.say("Kralı söktün, ipleri topla!")] if e[5] else [60, self.say(sim.snakes[e[1]].name) + self.say(" söküldü")]
                elif play and abs(e[3] / U - self.cam[0]) < 400 and abs(e[4] / U - self.cam[1]) < 300: a.play("cut", .3)
        for e in self.fx: e["t"] += 1
        self.fx = [e for e in self.fx if e["t"] < e["d"]][-120:]
        if self.toast:
            self.toast[0] -= 1
            if self.toast[0] <= 0: self.toast = None
        if self.over: self.over["t"] += 1

    def draw(self):
        self.calls = 0; S.Color(self.r, 75, 48, 32, 255); S.Clear(self.r); self.world(); m = self.mode; c = self.W // 2; y = (self.H - 480) // 2
        if m in ("play", "pause"): self.hud()
        if m == "title": self.title()
        elif m == "lang": self.lang_menu()
        elif m == "over" and self.over["t"] > 14: self.gameover()
        elif m == "pause": 
            self.panel(c - 170, y + 110, 340, 260); self.text(self.say("Mola"), c, y + 136, 4, RED, 1)
            for i, (a, b) in enumerate((("Sol çubuk, yön tuşu", "Yön"), ("Sağ çubuk, A B X Y", "Hızlan"), ("Start", "Devam"), ("B", "Yılan seç"), ("Select", "Ses aç/kapat"), ("Menu", "Oyundan çık"))):
                self.text(self.say(a), c - 146, y + 192 + i * 27, 1.5, WINE); self.text(self.say(b), c + 146, y + 192 + i * 27, 1.5, INK, 2)

    def shot(self, path):
        """Development only: save the frame through Pillow."""
        from PIL import Image
        b = ctypes.create_string_buffer(self.W * self.H * 4); S.ReadPixels(self.r, None, S.RGBA32, b, self.W * 4)
        Image.frombuffer("RGBA", (self.W, self.H), b.raw, "raw", "RGBA", 0, 1).convert("RGB").save(path)

    def run(self):
        step = 1000 / R["hz"]; nxt = S.Ticks(); n = late = 0; ts = td = worst = 0.; peak = 0
        while not self.quit:
            for k in self.pad.poll(): self.press(k)
            t0 = time.perf_counter(); self.tick(); t1 = time.perf_counter(); now = S.Ticks()
            if now - nxt < step: self.draw(); S.Present(self.r)          # behind schedule: skip the picture, keep the rules on time
            else: late += 1
            self.audio.pump(); t2 = time.perf_counter()
            ts += t1 - t0; td += t2 - t1; worst = max(worst, t2 - t0); peak = max(peak, self.calls); n += 1; nxt += step
            if n == 300:
                print("kural %.1f ms, cizim %.1f ms, en kotu %.1f ms, atlanan %d/300, cizim cagrisi %d" % (ts / n * 1000, td / n * 1000, worst * 1000, late, peak), flush=True)
                if self.pad.news: print("diger girdiler (tur, kod): en az, en cok", self.pad.other, flush=True); self.pad.news = False
                n = late = 0; ts = td = worst = 0.; peak = 0
            now = S.Ticks()
            if now < nxt: S.Delay(int(nxt - now))
            elif now - nxt > 200: nxt = now
        S.Quit()


if __name__ == "__main__": Game().run()
