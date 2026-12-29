"""Runs the real device front end off-screen: fake evdev packets in, screenshots and timings out."""
import os, struct, sys, tempfile, time
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, "../build/shots"); os.makedirs(OUT, exist_ok=True)
tmp = tempfile.mkdtemp(); os.environ["ILMEK_SAVE"] = os.path.join(tmp, "save.json"); fifo = os.path.join(tmp, "event1"); os.mkfifo(fifo)
sys.path.insert(0, os.path.join(H, "../device/ilmek"))
import main as G
from sim import U
g = G.Game(seed=11, pad=fifo); w = os.open(fifo, os.O_WRONLY)
def ev(t, c, v): os.write(w, struct.pack("llHHi", 0, 0, t, c, v) + struct.pack("llHHi", 0, 0, 0, 0, 0)); [g.press(k) for k in g.pad.poll()]
def go(n):
    for _ in range(n): g.tick(); g.draw(); G.S.Present(g.r); g.audio.pump()
def shot(n): g.draw(); g.shot(os.path.join(OUT, n + ".png"))
def ok(c, m): print(("  ok   " if c else "  HATA ") + m); assert c, m
def tap(c): ev(1, c, 1); ev(1, c, 0)
def hat(c, v): ev(3, c, v); ev(3, c, 0)
go(40); ok(g.mode == "lang" and g.lang == "tr", "oyun dil menusuyle acilir"); shot("0-dil-tr"); hat(16, 1); ok(g.lang == "en" and g.mode == "lang", "sag tus Ingilizceye gecer"); shot("0-dil-en")
hat(16, -1); ok(g.lang == "tr", "sol tus Turkceye doner"); tap(304); ok(g.mode == "title" and G.saved()["lang"] == "tr", "A dili secer ve kaydeder")
tap(305); ok(g.mode == "lang", "yilan ekraninda B dil menusune doner"); tap(304)
ev(3, 16, 1); ev(3, 16, 0); ok(g.sel == 1, "d-pad deseni degistirir"); shot("1-baslik")
ev(1, 304, 1); ev(1, 304, 0); ok(g.mode == "play", "A oyunu baslatir")
p = g.sim.snakes[0]; ev(3, 17, -1); go(30); ok(p.h == 768, "d-pad yukari yilani yukari cevirir"); ev(3, 17, 0)
m = p.mass; ev(1, 304, 1); go(6); ok(p.boost == 1, "A basiliyken hizlanir"); ev(1, 309, 1); ev(1, 304, 0); go(2); ok(p.boost == 1, "iki tustan biri birakilinca hizlanma surer"); ev(1, 309, 0); go(2); ok(p.boost == 0, "tuslar birakilinca hizlanma biter")
p.mass = 60
for c in (304, 305, 306, 307, 308, 309, 314, 315):
    ev(1, c, 1); go(2); assert p.boost == 1 and g.mode == "play" and g.audio.on, c
    ev(1, c, 0); go(2); assert p.boost == 0, c
ok(True, "A B X Y L1 R1 L2 R2 hepsi hizlandirir")
ev(1, 310, 1); ev(1, 310, 0); ok(not g.audio.on, "SELECT sesi kapatir"); ev(1, 310, 1); ev(1, 310, 0)
def push(a, b, x, y): ev(3, a, int(x * 4096)); ev(3, b, int(y * 4096))
p.x = 1600 * U; p.y = 1200 * U; p.px[:] = [p.x] * len(p.px); p.py[:] = [p.y] * len(p.py); bad = 0
for a, b in g.pad.STICKS[:1]:
    for deg in range(0, 360, 15):
        push(a, b, G.math.cos(G.math.radians(deg)), G.math.sin(G.math.radians(deg))); w0 = round(deg * 1024 / 360) & 1023; bad += abs((g.pad.want() - w0 + 512 & 1023) - 512) > 2
    push(a, b, 0, 0)
ok(bad == 0, "sol cubuk her aciya cevirir (24 yon)")
for x, y in ((0, -1), (0, 1), (1, 0), (-1, 0)):
    push(4, 5, x, y); go(2); assert p.boost == 1 and g.pad.want() == -1, (x, y)
    push(4, 5, 0, 0); go(2); assert p.boost == 0, (x, y)
push(2, 3, 0, -1); push(4, 5, 0, -1); go(2); ok(p.boost == 1 and g.pad.want() == 768, "sag cubuk itilince hizlanir, sol cubuk ayni anda cevirir"); push(2, 3, 0, 0); push(4, 5, 0, 0); go(2); ok(p.boost == 0, "sag cubuk birakilinca hizlanma durur")
push(2, 3, .2, -.2); ok(g.pad.want() == -1, "cubuk ortadayken yilan yonunu korur")
push(2, 3, .7, .7); go(30); ok(abs(p.h - 128) <= 2, "cubuk oyunda yilani capraz cevirir"); ev(3, 17, -1); ok(g.pad.want() == 768, "D-pad cubuktan once gelir"); ev(3, 17, 0); push(2, 3, 0, 0)
for i in range(250): os.write(w, struct.pack("llHHi", 0, 0, 3, 5, i % 40))
ev(1, 304, 1); ok(g.pad.boost() == 1, "titreyen cubuk tuslari geciktirmez"); ev(1, 304, 0); push(4, 5, 0, 0)
g.mode = "title"; s0 = g.sel; push(2, 3, 1, 0); push(2, 3, .9, 0); ok(g.sel == (s0 + 1) % 8, "cubuk menude bir adim gider"); push(2, 3, 0, 0); push(2, 3, -1, 0); push(2, 3, 0, 0); ok(g.sel == s0, "cubuk menude geri gelir"); g.mode = "play"
ev(1, 312, 1); ev(1, 312, 0); ok(g.mode == "pause" and not g.quit, "oyunda MENU once durdurur"); ev(1, 311, 1); ev(1, 311, 0)
ev(1, 311, 1); ev(1, 311, 0); t = g.sim.tick; go(5); ok(g.mode == "pause" and g.sim.tick == t, "START durdurur"); shot("2-mola"); ev(1, 311, 1); ev(1, 311, 0)
for s in g.sim.snakes[1:]: s.alive = False; s.dead = 10 ** 9
G.R["respawn"] = 10 ** 9                                   # quiet field for the staged loop
p.mass = 300; p.x = 1200 * U; p.y = 900 * U; p.px[:] = [p.x - i * 1408 for i in range(230, -1, -1)]; p.py[:] = [p.y] * 231; p.h = 0; g.sim.body(p)
for i in range(6): g.sim.add_food((1182 + i * 7) * U, (958 + i % 3 * 7) * U, 1 + 3 * (i == 2), i)
n0 = p.loops
for i in range(90):
    p.want = (p.h + 11) & 1023; g.tick()
    if p.loops > n0: break
go(3); ok(p.loops == n0 + 1, "halka kapaninca ilmek sayilir"); shot("3-ilmek")
p.x = 60 * U; p.h = p.want = 512; go(1); shot("4-kenar"); go(60); ok(g.mode == "over", "kenar oyunu bitirir"); shot("5-sonuc")
ok(g.store["best"] > 0 and os.path.exists(os.environ["ILMEK_SAVE"]), "rekor kaydedilir")
ev(1, 304, 1); ev(1, 304, 0); ok(g.mode == "play", "A tekrar baslatir")
G.R["respawn"] = 90; go(12)                                  # the king: arrow while he is far, crown over whoever leads
k = g.sim.snakes[3]; p = g.sim.snakes[0]; k.mass = 500; go(12); ok(g.lb[0] is k, "en uzun yilan kral olur"); seen = []; spr = g.spr
def spy(c, r, *a): seen.append((c, r)); spr(c, r, *a)
g.spr = spy; k.x = p.x + 1200 * U * (1 if p.x < 1600 * U else -1); g.draw(); ok((7, 0) in seen, "uzaktaki krali ok gosterir")
at = []; g.spr = lambda c, r, x, y, *a: (at.append((x, y)) if (c, r) == (7, 0) else None, spr(c, r, x, y, *a))
for _ in range(40): g.draw()
at.clear(); q = (p.x, p.y)
for i in range(60): p.x += 1408; k.x += 1408; p.nx[0] = p.x; g.draw()
ok(max(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(at, at[1:])) < .6, "kral oku giderken titremez"); k.x -= 60 * 1408; p.x, p.y = q; g.spr = spy; g.draw(); shot("6-kral")
seen.clear(); k.x = p.x + 150 * U; k.y = p.y + 40 * U; g.draw(); ok((7, 0) not in seen, "kral ekrandayken ok kaybolur"); shot("7-tac")
g.lb = [p] + [s for s in g.lb if s is not p]; seen.clear(); g.draw(); ok((7, 0) not in seen, "kral sensen ok yok"); g.spr = spr
g.home(); ts = td = 0; peak = 0; N = 900
for s in g.sim.snakes: s.mass += 300
for _ in range(N):
    a = time.perf_counter(); g.tick(); b = time.perf_counter(); g.draw(); G.S.Present(g.r); c = time.perf_counter(); ts += b - a; td += c - b; peak = max(peak, g.calls)
print("  olcum: kural %.2f ms, cizim %.2f ms (bu Mac, yazilim cizici), en cok %d cizim cagrisi" % (ts / N * 1000, td / N * 1000, peak))
ok(ts / N < .002, "kural adimi 2 ms altinda (cihazda ~10 kat yavaslikta bile 33 ms butcesine sigar)"); ok(peak < 700, "cizim cagrisi 700 altinda")
# English: walk through every screen and collect what is drawn
said = []; text = g.text; EN = G.M["en"]; g.text = lambda s, *a, **k: (said.append(str(s)), text(s, *a, **k))
tap(305); hat(17, 1); tap(304); go(2); shot("8-title-en"); g.store["best"] = 37; go(2); tap(304); go(30); shot("9-play-en"); g.lb[0].mass += 500; go(2); tap(311); go(1); shot("10-pause-en"); tap(311)
for s in g.sim.snakes[1:]: g.toast = [60, g.say(s.name) + g.say(" söküldü")]; go(1)
for r in (True, False): g.mode = "over"; g.over = {"best": 88, "kills": 2, "loops": 3, "rank": 1, "rec": r, "t": 30}; go(1); shot("11-over-en")
left = [s for s in said if EN.get(s, s) != s or s.upper() != s and set(s) & set("çğıöşüÇĞİÖŞÜ")]; ok("v" + G.R["version"] in said, "surum numarasi ekranda (v%s)" % G.R["version"]); ok(len(set(said)) > 60 and not left, "Ingilizcede Turkce metin kalmaz %s" % sorted(set(left)))
ok(G.Game(seed=1, pad="/dev/null").lang == "en", "secilen dil sonraki aciliste hazir gelir"); g.text = text; g.home()
glyph = lambda t: [c for c in t if c not in G.M["font"]]
bad = [t for a, b in EN.items() for t in ("".join(G.UPPER.get(c, c.upper()) for c in a), b.upper()) if glyph(t)]; ok(not bad, "iki dilin butun harfleri yazi tipinde var %s" % bad)
ev(1, 312, 1); ok(g.quit, "MENU cikar")
for junk in (b"", b"null", b"[]", b"{", b"\xff\x00\xfe" * 50, b'{"skin": -1, "best": "x"}', b'{"best": [1], "skin": 1e99}', b"[" * 4000, b'{"best": true}', b'{"lang": "xx"}', b'{"lang": ["tr"]}'):
    open(os.environ["ILMEK_SAVE"], "wb").write(junk); assert G.saved() == {}, junk[:20]
open(os.environ["ILMEK_SAVE"], "w").write('{"skin": 3, "best": 37, "lang": "en"}'); ok(G.saved() == {"skin": 3, "best": 37, "lang": "en"}, "bozuk kayit oyunu durdurmaz, saglam kayit okunur")
