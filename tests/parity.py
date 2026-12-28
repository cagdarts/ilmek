import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../device/ilmek"))
from sim import Sim
for seed in (1, 7, 42, 2026):
    s = Sim(seed, seed % 8); k = seed
    for t in range(5400):
        if t % 17 == 0: k = (k * 1103515245 + 12345) % 2147483648
        s.step((k >> 8) % 8 * 128, 1 if (k >> 12) % 5 == 0 else 0)
        if not s.snakes[0].alive and t % 200 == 0: s.spawn(s.snakes[0])
        if t % 60 == 59: print(seed, t, s.digest(), s.nfood)
