"""ILMEK simulation. Integer only, so web/sim.js gives bit-identical results.
Keep the two files in step: tests/parity compares their state digests."""
import json, os
from math import isqrt

_d = os.path.dirname(os.path.abspath(__file__))
_p = os.path.join(_d, "rules.json")
R = json.load(open(_p if os.path.exists(_p) else os.path.join(_d, "../../shared/rules.json"), encoding="utf-8"))
_t = os.path.join(_d, "trig.json")
COS = json.load(open(_t if os.path.exists(_t) else os.path.join(_d, "../../shared/trig.json")))
SIN = [COS[(i - 256) & 1023] for i in range(1024)]
U = R["unit"]; W = R["w"] * U; H = R["h"] * U
GAP = R["gap"]; FC = R["foodCell"] * U; OC = R["occCell"] * U


def nodes_for(m): return min(R["nodeMax"], R["nodeBase"] + isqrt(m * R["nodeK"]))
def radius_for(m): return min(R["rMax"], R["rBase"] + isqrt(m) * R["rStep"] // 100)


class Snake:
    __slots__ = ("id skin name alive mass x y h want boost px py nx ny r n box force tx ty timer "
                 "aggr grow cool tick0 kills loops best dead hunt").split()


class Sim:
    def __init__(self, seed=1, skin=0, demo=False):
        self.rng = (seed * 2654435761 + 1) & 0xffffffff or 1
        self.tick = 0; self.demo = demo
        self.grid = {}; self.nfood = 0; self.occ = {}; self.ev = []
        self.snakes = []
        for i in range(R["bots"] + 1):
            s = Snake(); s.id = i; s.skin = (skin + 1 + (i - 1) % (R["skins"] - 1)) % R["skins"] if i else skin % R["skins"]; s.aggr = i % 3
            s.name = "Sen" if i == 0 and not demo else R["names"][(i - 1) % len(R["names"])]
            s.kills = s.loops = 0
            self.snakes.append(s); self.spawn(s)
        while self.nfood < R["food"]: self.scatter()
        self.occupy()

    def rnd(self, n):
        x = self.rng
        x ^= (x << 13) & 0xffffffff; x ^= x >> 17; x ^= (x << 5) & 0xffffffff
        self.rng = x
        return x % n

    # ---- food
    def add_food(self, x, y, v, c):
        x = max(8 * U, min(W - 8 * U, x)); y = max(8 * U, min(H - 8 * U, y))
        self.grid.setdefault(y // FC * 64 + x // FC, []).append((x, y, v, c)); self.nfood += 1

    def scatter(self):
        x = self.rnd(W); y = self.rnd(H); k = self.rnd(12); c = self.rnd(8)
        self.add_food(x, y, 4 if k == 0 else 1, c)

    # ---- life
    def spawn(self, s):
        n = 4 if s.id or self.demo else R["clear"]         # the player starts in a wider clearing
        for _ in range(24):
            x = 200 * U + self.rnd(W - 400 * U); y = 200 * U + self.rnd(H - 400 * U)
            cx = x // OC; cy = y // OC
            if not any((cy + j) * 128 + cx + i in self.occ for j in range(-n, n + 1) for i in range(-n, n + 1)): break
        s.alive = True; s.dead = 0; s.x = x; s.y = y; s.h = s.want = self.rnd(8) * 128
        s.mass = R["startMass"] + (self.rnd(60) if s.id or self.demo else 0)
        s.best = s.mass; s.grow = 0; s.boost = 0; s.force = 0; s.timer = 0; s.cool = 0; s.hunt = 0
        s.tx = W // 2; s.ty = H // 2; s.tick0 = self.tick
        c = COS[s.h]; q = SIN[s.h]; k = nodes_for(s.mass) * GAP
        s.px = [x - c * i for i in range(k, -1, -1)]; s.py = [y - q * i for i in range(k, -1, -1)]
        self.body(s)

    def body(self, s):
        s.n = nodes_for(s.mass); s.r = radius_for(s.mass) * (100 + s.grow) // 100
        keep = s.n * GAP + 1
        if len(s.px) > keep + 64: del s.px[:len(s.px) - keep]; del s.py[:len(s.py) - keep]
        s.nx = s.px[-1::-GAP][:s.n]; s.ny = s.py[-1::-GAP][:s.n]
        s.box = (min(s.nx), min(s.ny), max(s.nx), max(s.ny))

    def kill(self, s, by):
        king = self.ranking()[0] is s; s.alive = False; s.dead = self.tick; s.boost = 0
        n = len(s.nx); total = s.mass * R["kingPct" if king else "dropPct"] // 100; k = min(n, max(1, total // 2)); v = max(1, total // k)
        for i in range(k):
            j = i * n // k
            self.add_food(s.nx[j] + (self.rnd(13) - 6) * U, s.ny[j] + (self.rnd(13) - 6) * U, v, s.skin)
        if by is not None: by.kills += 1
        self.ev.append(("die", s.id, -1 if by is None else by.id, s.x, s.y, king))

    # ---- bots
    def occupy(self):
        o = {}
        for s in self.snakes:
            if s.alive:
                b = 1 << s.id
                for x, y in zip(s.nx, s.ny):
                    c = y // OC * 128 + x // OC
                    o[c] = o.get(c, 0) | b
                m = (s.r - R["fatFrom"]) * U                 # a thick body also fills the cells beside its middle line
                if m > 0:
                    for x, y in zip(s.nx[::2], s.ny[::2]):
                        for c in ((y - m) // OC * 128 + (x - m) // OC, (y - m) // OC * 128 + (x + m) // OC, (y + m) // OC * 128 + (x - m) // OC, (y + m) // OC * 128 + (x + m) // OC): o[c] = o.get(c, 0) | b
                for k in (8, 16, 24, 32, 40, 48) if s.boost else (8, 16, 24):                        # where this head is about to be
                    c = (s.y + SIN[s.h] * k) // OC * 128 + (s.x + COS[s.h] * k) // OC
                    o[c] = o.get(c, 0) | b
        self.occ = o

    def blocked(self, s, h, d):
        h &= 1023
        x = s.x + (COS[h] * d >> 2); y = s.y + (SIN[h] * d >> 2)
        m = 24 * U
        if x < m or y < m or x > W - m or y > H - m: return 1
        return 1 if self.occ.get(y // OC * 128 + x // OC, 0) & ~(1 << s.id) else 0

    def think(self, s):
        look = 80 + s.r * 2; B = self.blocked
        if B(s, s.h, look) or B(s, s.h, look // 2) or B(s, s.h, look // 4) or B(s, s.h - 60, look // 2) or B(s, s.h + 60, look // 2) or B(s, s.h - 128, look * 2 // 5) or B(s, s.h + 128, look * 2 // 5):
            top = -1; pick = 0                            # steer to the heading with the longest clear run
            for a in ((0, -80, 80, -160, 160, -256, 256, -360, 360) if s.id & 1 else (0, 80, -80, 160, -160, 256, -256, 360, -360)):
                run = 0
                while run < 8 and not B(s, s.h + a, look * (run + 1) // 4): run += 1
                run -= B(s, s.h + a - 50, look // 2) + B(s, s.h + a + 50, look // 2)      # room for the shoulders
                run = run * 4 - abs(a) // 80 + (2 if a * s.force > 0 else 0)
                if run > top: top = run; pick = a
            s.force = -1 if pick < 0 else 1 if pick > 0 else 0
            s.boost = 0
            if s.force == 0: s.tx = s.x + COS[s.h] * 90; s.ty = s.y + SIN[s.h] * 90
            return
        s.force = 0; s.boost = 0
        if s.hunt > 0: s.hunt -= 1
        elif s.aggr and s.mass >= R["startMass"] and self.rnd(90) < s.aggr * 2: s.hunt = 12 + s.aggr * 8
        if s.hunt > 0:
            best = 380 * U; t = None                      # cut in front of the nearest grown rival
            for o in self.snakes:
                if o is not s and o.alive and o.mass >= R["huntMin"]:
                    d = abs(o.x - s.x) + abs(o.y - s.y)
                    if d < best: best = d; t = o
            if t is not None:
                k = 18 + min(22, best // (14 * U)); s.tx = t.x + COS[t.h] * k; s.ty = t.y + SIN[t.h] * k
                s.boost = 1 if s.mass > 40 and best > 90 * U else 0
                return
        cx = s.x // FC; cy = s.y // FC; best = None; rich = 0
        for j in range(cy - 2, cy + 3):
            for i in range(cx - 2, cx + 3):
                L = self.grid.get(j * 64 + i, ()); tot = 0
                for f in L: tot += f[2]
                for f in L:
                    dx = f[0] - s.x; dy = f[1] - s.y
                    q = min(f[2], 6) * 24 * U + min(tot, 40) * 6 * U - abs(dx) - abs(dy)
                    if COS[s.h] * dx + SIN[s.h] * dy < 0: q -= 120 * U
                    if best is None or q > best: best = q; rich = tot; s.tx = f[0]; s.ty = f[1]
        if rich >= 20 and s.mass > 40 and abs(s.tx - s.x) + abs(s.ty - s.y) > 100 * U: s.boost = 1   # race to a big spill
        if best is None:
            s.timer -= 1
            if s.timer <= 0 or abs(s.tx - s.x) + abs(s.ty - s.y) < 80 * U:
                s.timer = 60; s.tx = 150 * U + self.rnd(W - 300 * U); s.ty = 150 * U + self.rnd(H - 300 * U)

    # ---- movement
    def advance(self, s, auto):
        rate = R["turnBase"] - (s.r - R["rBase"]) // 2
        if auto:
            if s.force: d = s.force * rate
            else:
                dx = s.tx - s.x; dy = s.ty - s.y; c = COS[s.h]; q = SIN[s.h]
                cr = c * dy - q * dx; dt = c * dx + q * dy
                d = 0 if dt > 0 and abs(cr) * 8 < dt else rate if cr >= 0 else -rate
        else:
            d = ((s.want - s.h + 512) & 1023) - 512
            d = max(-rate, min(rate, d))
        s.h = (s.h + d) & 1023
        s.x += COS[s.h]; s.y += SIN[s.h]
        s.px.append(s.x); s.py.append(s.y)

    def eat(self, s):
        e = (s.r + R["eatPad"]) * U; x = s.x; y = s.y
        for j in range((y - e) // FC, (y + e) // FC + 1):
            for i in range((x - e) // FC, (x + e) // FC + 1):
                L = self.grid.get(j * 64 + i)
                if not L: continue
                keep = [f for f in L if abs(f[0] - x) >= e or abs(f[1] - y) >= e]
                if len(keep) != len(L):
                    for f in L:
                        if abs(f[0] - x) < e and abs(f[1] - y) < e:
                            s.mass += f[2]; self.nfood -= 1; self.ev.append(("eat", s.id, f))
                    self.grid[j * 64 + i] = keep

    def loop(self, s):
        """Head touches own body: the stitch closes and pulls in what it surrounds."""
        rr = s.r * U; X = s.nx; Y = s.ny; x = s.x; y = s.y
        for k in range(R["loopMin"], len(X)):
            if abs(X[k] - x) < rr and abs(Y[k] - y) < rr: break
        else: return
        PX = X[:k + 1]; PY = Y[:k + 1]
        x0 = min(PX); x1 = max(PX); y0 = min(PY); y1 = max(PY)
        if x1 - x0 < R["loopSize"] * U or y1 - y0 < R["loopSize"] * U: s.cool = 6; return
        got = 0; cnt = 0
        for j in range(y0 // FC, y1 // FC + 1):
            for i in range(x0 // FC, x1 // FC + 1):
                L = self.grid.get(j * 64 + i)
                if not L: continue
                keep = []
                for f in L:
                    if inside(PX, PY, f[0], f[1]):
                        got += f[2] * R["loopMul"]; cnt += 1; self.nfood -= 1; self.ev.append(("pull", s.id, f))
                    else: keep.append(f)
                self.grid[j * 64 + i] = keep
        s.cool = R["loopCool"]
        if cnt:
            s.mass += got; s.loops += 1
            self.ev.append(("loop", s.id, cnt, got, PX, PY))

    def step(self, want=-1, boost=0):
        self.tick += 1; self.ev = []
        t = self.tick
        if t % 2 == 0: self.occupy()
        p = self.snakes[0]
        if not self.demo:
            if want >= 0: p.want = want
            p.boost = boost
        king = None
        for s in self.snakes:
            if s.alive and (king is None or s.mass > king.mass): king = s
        for s in self.snakes:
            if not s.alive:
                if (s.id or self.demo) and t - s.dead > R["respawn"]: s.kills = 0; self.spawn(s)
                continue
            auto = s.id > 0 or self.demo
            if auto and (t + s.id) % 2 == 0: self.think(s)
            self.advance(s, auto)
            if s.boost and s.mass > R["minBoost"]:
                self.advance(s, auto)
                if t % R["boostEvery"] == 0:
                    s.mass -= 1; self.add_food(s.nx[-1], s.ny[-1], 1, s.skin)
            elif s.boost: s.boost = 0
            self.eat(s)
            if s.cool > 0: s.cool -= 1
            elif (t + s.id) % 2 == 0: self.loop(s)
            if t % R["growTicks"] == 0: s.grow = min(R["kingGrow"], s.grow + 1) if s is king else max(0, s.grow - 1)      # the king swells, a fallen king shrinks back
            self.body(s)
            if s.mass > s.best: s.best = s.mass
        dead = []
        for s in self.snakes:
            if not s.alive: continue
            x = s.x; y = s.y; e = s.r * U * 6 // 10
            if x < e or y < e or x > W - e or y > H - e: dead.append((s, None)); continue
            for o in self.snakes:
                if o is s or not o.alive or t - o.tick0 < R["shield"] or t - s.tick0 < R["shield"]: continue
                q = e + o.r * U; b = o.box
                if x < b[0] - q or y < b[1] - q or x > b[2] + q or y > b[3] + q: continue
                hit = -1; q2 = q * q
                for k, ax in enumerate(o.nx):
                    dx = ax - x
                    if -q < dx < q:
                        dy = o.ny[k] - y
                        if dx * dx + dy * dy < q2: hit = k; break
                if hit < 0 or (hit < 2 and s.mass > o.mass): continue
                dead.append((s, o)); break
        for s, o in dead: self.kill(s, o)
        for _ in range(2):
            if self.nfood < R["food"]: self.scatter()

    def ranking(self):
        return sorted((s for s in self.snakes if s.alive), key=lambda s: (-s.mass, s.id))

    def digest(self):
        h = 2166136261
        def add(v):
            nonlocal h
            h = ((h ^ (v & 0xffffffff)) * 16777619) & 0xffffffff
        add(self.tick); add(self.rng); add(self.nfood)
        for s in self.snakes:
            for v in (int(s.alive), s.x, s.y, s.h, s.mass, s.kills, s.loops, s.r, s.grow, len(s.px)): add(v)
        return h


def inside(X, Y, px, py):
    r = False; j = len(X) - 1
    for i in range(len(X)):
        yi = Y[i]; yj = Y[j]
        if (yi > py) != (yj > py):
            a = (X[j] - X[i]) * (py - yi); b = (px - X[i]) * (yj - yi)
            if (b < a) if yj > yi else (b > a): r = not r
        j = i
    return r
