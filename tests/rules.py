"""Game rules and bot balance, checked on the Python simulation (parity covers the JS one)."""
import multiprocessing, os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../device/ilmek"))
from sim import Sim, U, R, COS, SIN
def ok(c, m): print(("  ok   " if c else "  HATA ") + m); assert c, m
def put(s, x, y, h, mass, sim, straight=300):
    s.mass = mass; s.h = s.want = h; s.x = x * U; s.y = y * U; s.tick0 = -999; s.alive = True; s.cool = 0
    s.px[:] = [s.x - COS[h] * i for i in range(straight, -1, -1)]; s.py[:] = [s.y - SIN[h] * i for i in range(straight, -1, -1)]; sim.body(s)
def arena(n):
    sim = Sim(3); sim.snakes = sim.snakes[:n]; sim.grid = {}; sim.nfood = 10 ** 6
    for s in sim.snakes[1:]: sim.think = lambda s: None; s.tx = s.x; s.force = 0
    return sim, sim.snakes
sim, (a, b) = arena(2); put(a, 1000, 900, 0, 60, sim); put(b, 1060, 800, 256, 70, sim); b.ty = 10 ** 9; b.tx = b.x
b.y += 200 * U; b.py[:] = [v + 200 * U for v in b.py]; sim.body(b)
for _ in range(30): sim.step(0)
ok(not a.alive and b.alive and b.kills == 1, "rakibin govdesine carpan elenir, rakip sokum kazanir")
total = sum(f[2] for L in sim.grid.values() for f in L); ok(0 < total <= 60 * R["dropPct"] // 100, "yere dusen ip %60'i gecmez")
def spill(mass, rival):
    sim, (a, b) = arena(2); put(a, 60, 900, 512, mass, sim); put(b, 1500, 1500, 0, rival, sim); b.tx = 10 ** 9; b.ty = b.y; king = None
    for _ in range(30):
        sim.step(512)
        for e in sim.ev:
            if e[0] == "die": king = e[5]
    return king, sum(f[2] for L in sim.grid.values() for f in L)
(k1, s1), (k2, s2) = spill(200, 100), spill(200, 300)
ok(k1 and not k2 and s2 <= 120 < 150 < s1 <= 180, "kral (en uzun yilan) sokulunce daha cok ip birakir (%d, digerleri %d)" % (s1, s2))
for ma, mb, ea, eb, msg in ((90, 40, True, False, "kafa kafaya: uzun olan kalir"), (50, 50, False, False, "kafa kafaya: esitse ikisi de elenir")):
    sim, (a, b) = arena(2); put(a, 1000, 900, 0, ma, sim); put(b, 1120, 900, 512, mb, sim); b.tx = 0; b.ty = b.y
    for _ in range(30): sim.step(0)
    ok((a.alive, b.alive) == (ea, eb), msg)
sim, (a,) = arena(1); put(a, 60, 900, 512, 60, sim)
for _ in range(30): sim.step(512)
ok(not a.alive, "kilimin kenari eler")
sim, (a,) = arena(1); put(a, 300, 900, 0, 60, sim); x = a.x
for _ in range(60): sim.step(0, 1)
ok(a.mass == 56 and (a.x - x) == 60 * 2 * COS[0], "hizlanma iki kat yol alir, 2 sn'de 4 cm ip harcar")
sim, (a,) = arena(1); put(a, 300, 900, 0, 12, sim)
for _ in range(60): sim.step(0, 1)
ok(a.mass == 12, "12 cm'de hizlanma calismaz")
sim, (a,) = arena(1); put(a, 1200, 900, 0, 400, sim)
for _ in range(400): sim.step((a.h + 200) & 1023)
ok(a.alive, "kendi govdesi elemez")
sim = Sim(5); p = sim.snakes[0]; q = sim.snakes[1]; put(q, p.x // U + 60, p.y // U, p.h, 60, sim); sim.think = lambda s: None
for _ in range(20): sim.step(p.h)
ok(p.alive, "yeni dogan yilan kisa sure dokunulmaz")
sim = Sim(4); sim.think = lambda s: None; (a, b), sim.snakes = sim.snakes[:2], sim.snakes[:2]; sim.grid = {}; sim.nfood = 10 ** 6; put(a, 1600, 600, 0, 100, sim); put(b, 1600, 1800, 0, 400, sim); a0, b0 = a.r, b.r
ok(b0 >= a0 * 3 // 2 and R["turnBase"] - (R["rMax"] * (100 + R["kingGrow"]) // 100 - R["rBase"]) // 2 > 10, "uzayan yilan belirgin kalinlasir (100 cm: %d, 400 cm: %d), en irisi de donebilir" % (a0, b0))
def run(n):
    jump = 0
    for _ in range(n):
        r = a.r, b.r
        for s in (a, b): s.tx = 1600 * U; s.ty = (600 if s is a else 1800) * U
        sim.step((a.h + 9) & 1023); jump = max(jump, abs(a.r - r[0]), abs(b.r - r[1]))
    return jump
j = run(100); ok(a.r == a0 and b.r == b0 * (100 + R["kingGrow"]) // 100 and j <= 1, "kral ucte birinden fazla irilesir (%d -> %d), birden degil yavasca" % (b0, b.r))
b.mass = 90; a.mass = 100; run(100); ok(b.grow == 0 and a.grow == R["kingGrow"], "tac el degistirince irilik yeni krala gecer, eskisi kuculur")
def balance(seed):
    s = Sim(seed, 0, True); ages = []; walls = kills = loops = 0; big = []
    for t in range(9000):
        s.step()
        for e in s.ev:
            if e[0] == "die": ages.append((s.tick - s.snakes[e[1]].tick0) / 30); walls += e[2] < 0; kills += e[2] >= 0
            loops += e[0] == "loop"
        if t > 900 and t % 90 == 0: L = s.ranking(); big.append((L[0].r / sorted(o.r for o in L[1:])[len(L) // 2 - 1], L[0].r / max(o.r for o in L[1:])))
    return ages, walls, kills, loops, s.ranking()[0].mass, big
with multiprocessing.get_context("fork").Pool(3) as pool: out = pool.map(balance, range(1, 7))
ages = sum((o[0] for o in out), []); walls, kills, loops = (sum(o[i] for o in out) for i in (1, 2, 3)); tops = [o[4] for o in out]; big = sum((o[5] for o in out), []); mid, second = (sorted(v[i] for v in big)[len(big) // 2] for i in (0, 1))
ages.sort(); med = ages[len(ages) // 2]
print("  denge (6 x 5 dk): ortanca bot omru %.0f sn, duvar olumu %d, eleme %d, bot ilmegi %d, liderler %s" % (med, walls, kills, loops, tops))
ok(15 < med < 90, "botlar ne hemen oluyor ne hic olmuyor"); ok(walls < kills // 10, "botlar duvara nadiren carpar"); ok(all(150 < v < 3000 for v in tops), "lider boyu makul")
ok(mid >= 1.5 and second >= 1.25, "kral boyundan belli: ortadaki yilanin %.2f, en kalin rakibin %.2f kati" % (mid, second))
