#!/usr/bin/env python3
"""Records the short clips in docs/ from the real handheld build, off screen.
An autopilot plays many seeded rounds with the rules alone, the best moments are picked, then only those are drawn.
Needs ffmpeg + Pillow. Writes docs/<name>.webp (README) and docs/<name>.mp4 (web page); docs/handheld.webp shows a round on a drawn RG40XX H."""
import ctypes, json, math, os, subprocess, sys, tempfile
from pathlib import Path
P = Path(__file__).resolve().parent.parent; OUT = P / "docs"; sys.path.insert(0, str(P / "device/ilmek"))
os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", ILMEK_SAVE=os.path.join(tempfile.mkdtemp(), "save.json"))
sys.dont_write_bytecode = True
from sim import Sim, U

class Pilot:
    """Steers snake 0 with the rivals' own eyes, and now and then draws a circle to close a loop."""
    def __init__(self): self.ring = 0; self.rest = 0
    def __call__(self, sim):
        p = sim.snakes[0]
        if not p.alive: return -1, 0
        p.aggr = 2; keep = sim.rng; sim.think(p); sim.rng = keep; boost = p.boost
        if self.ring:
            self.ring -= 1
            if p.cool > 20: self.ring = 0; self.rest = 150
            return (p.h + 12) & 1023, 0
        self.rest = max(0, self.rest - 1)
        if p.mass > 85 and not self.rest and not p.force and sim.tick > 260 and not p.hunt: self.ring = 110; self.rest = 260
        if p.force: return (p.h + p.force * 200) & 1023, boost
        return round(math.atan2(p.ty - p.y, p.tx - p.x) * 512 / math.pi) & 1023, boost

def scout(seed):
    """Best loop and best king cut of one round: (score, seed, tick)."""
    sim = Sim(seed, seed % 8); pilot = Pilot(); loop = cut = (0, seed, 0); end = 0; hits = []
    for _ in range(2700):
        sim.step(*pilot(sim)); p = sim.snakes[0]
        for e in sim.ev:
            if e[0] == "loop" and e[1] == 0: hits.append(("loop", e[3], sim.tick))
            if e[0] == "die" and e[2] == 0 and e[5]: hits.append(("cut", sim.snakes[e[1]].mass, sim.tick))
        if not p.alive: end = sim.tick; break
    end = end or 2700
    for k, v, t in hits:
        if t + 90 < end and t > 330:
            if k == "loop": loop = max(loop, (v, seed, t))
            else: cut = max(cut, (v, seed, t))
    return loop, cut

def record(name, seed, t0, t1, keys=()):
    import main
    from PIL import Image
    steps = []
    g = main.Game(seed, "/dev/null"); g.sel = seed % 8; g.mode = "title"; pilot = Pilot(); frames = []; steer = [-1, 0]
    g.pad.want = lambda: steer[0]; g.pad.boost = lambda: steer[1]
    if not keys: g.start()
    b = ctypes.create_string_buffer(640 * 480 * 4); f = 0
    while f < t1:
        for at, k in keys:
            if at == f: g.press(k)
        if g.mode == "play": steer[:] = pilot(g.sim)
        g.tick(); f += 1
        if f > t0: g.draw(); main.S.ReadPixels(g.r, None, main.S.RGBA32, b, 2560); frames.append(b.raw); steps.append(tuple(steer))
    assert g.mode == "play", name
    if name == "handheld":
        import handheld
        pics = [Image.frombuffer("RGBA", (640, 480), q, "raw", "RGBA", 0, 1).convert("RGB") for q in frames[::2]]
        handheld.show(pics, steps[::2], OUT / "handheld.webp"); print(name, "seed", seed, "ticks", t0, t1, "boost", sum(q[1] for q in steps), (OUT / "handheld.webp").stat().st_size // 1024, "KB"); return
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "640x480", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT / f"{name}.mp4")], input=b"".join(frames), check=True)
    small = [Image.frombuffer("RGBA", (640, 480), q, "raw", "RGBA", 0, 1).convert("RGB").resize((480, 360), Image.LANCZOS) for q in frames[::2]]
    small[0].save(OUT / f"{name}.webp", save_all=True, append_images=small[1:], duration=67, loop=0, quality=62, method=4)
    Image.frombuffer("RGBA", (640, 480), frames[len(frames) * 3 // 5], "raw", "RGBA", 0, 1).convert("RGB").save(OUT / f"{name}.jpg", quality=86)
    print(name, "seed", seed, "ticks", t0, t1, *(f"{x.name} {x.stat().st_size // 1024} KB" for x in sorted(OUT.glob(name + ".*"))), flush=True)

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    if len(sys.argv) > 2: print(json.dumps([scout(s) for s in [*range(int(sys.argv[1]), 97, int(sys.argv[2]))] + [275] * (sys.argv[1] == "1")])); sys.exit()
    # 275 is a round further on with a good loop
    n = max(2, (os.cpu_count() or 4) - 2)                 # plain processes, one per core
    ps = [subprocess.Popen([sys.executable, __file__, str(i + 1), str(n)], stdout=subprocess.PIPE) for i in range(n)]
    L, C = zip(*(q for p in ps for q in json.loads(p.communicate()[0])))
    loop = max(L); cut = max(C); two = sorted(C)[-2]; print("loop", sorted(L)[-3:], "cut", sorted(C)[-3:], flush=True)
    jobs = [("pick", 11, 0, 200, ((22, "r"), (42, "r"), (62, "r"), (90, "a"))), ("loop", loop[1], loop[2] - 110, loop[2] + 50), ("king", cut[1], cut[2] - 110, cut[2] + 80), ("handheld", two[1], two[2] - 170, two[2] + 80)]
    for j in jobs: subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(P / 'tools')!r}); import clips; clips.record(*{j!r})"], check=True)
