"""The eight animal snakes of ILMEK: original characters, drawn from signed distances.
Faces are designed upright (u to the right, v down towards the chin). In a sprite the chin points right (+x),
which is the direction of travel, so a snake moving down the screen shows its face upright."""
import numpy as np
SS = 4
hexc = lambda h: np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)
INK = hexc("2b1b22"); WHITE = hexc("ffffff"); BLUSH = hexc("ff8f9f")

class Art:
    def __init__(self, n):
        self.n = n; g = (np.arange(n * SS) + .5) / (n * SS) * 64 - 32
        self.X, self.Y = np.meshgrid(g, g); self.u = -self.Y; self.v = self.X; self.px = 64 / (n * SS); self.im = np.zeros((n * SS, n * SS, 4))
    def edge(self, d, soft=0): return np.clip(.5 - d / max(self.px, soft), 0, 1)
    def put(self, m, rgb):
        m = np.clip(m, 0, 1)[..., None]; rgb = np.broadcast_to(rgb, self.im.shape[:2] + (3,)); im = self.im
        a = im[..., 3:]; out = m + a * (1 - m)
        im[..., :3] = np.where(out > 0, (rgb * m + im[..., :3] * a * (1 - m)) / np.maximum(out, 1e-6), 0); im[..., 3:] = out
    def done(self):
        n, im = self.n, self.im; a = im[..., 3:]
        p = (im[..., :3] * a).reshape(n, SS, n, SS, 3).mean((1, 3)); q = a.reshape(n, SS, n, SS, 1).mean((1, 3))
        return np.concatenate([p / np.maximum(q, 1e-6), q * 255], 2).round().clip(0, 255).astype(np.uint8)
    # ---- shapes
    def ell(self, cu, cv, ru, rv, rot=0):
        x, y = self.u - cu, self.v - cv; c, s = np.cos(rot), np.sin(rot); x, y = x * c + y * s, y * c - x * s
        return (np.hypot(x / ru, y / rv) - 1) * min(ru, rv)
    def cap(self, a, b, r1, r2):
        dx, dy = b[0] - a[0], b[1] - a[1]; h = np.clip(((self.u - a[0]) * dx + (self.v - a[1]) * dy) / (dx * dx + dy * dy), 0, 1)
        return np.hypot(self.u - a[0] - h * dx, self.v - a[1] - h * dy) - (r1 + (r2 - r1) * h)
    def poly(self, pts, r=0):
        """Convex polygon, any winding, corners rounded by r."""
        c = np.mean(pts, 0); d = 0; s = max(.35, r * .8)        # smooth maximum of the edges rounds the corners
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            nx, ny = y1 - y0, x0 - x1; L = np.hypot(nx, ny); nx /= L; ny /= L
            if (c[0] - x0) * nx + (c[1] - y0) * ny > 0: nx, ny = -nx, -ny
            d = d + np.exp(np.clip(((self.u - x0) * nx + (self.v - y0) * ny) / s, -60, 60))
        return s * np.log(d)
    # ---- painting
    def part(self, d, col, out=1.5, gloss=.0):
        """A soft, rounded, lit volume with its own dark outline."""
        col = hexc(col) if isinstance(col, str) else col
        if out: self.put(self.edge(d - out), col * .42)
        t = np.clip(-d / 9, 0, 1); k = .82 + .26 * np.sqrt(t * (2 - t)) - .05 * self.v / 20
        self.put(self.edge(d), np.clip(col * k[..., None], 0, 255) * (1 - .10 * t[..., None]) + 255 * .10 * t[..., None])
        if gloss: self.put(gloss * self.edge(self.ell(-8, -6, 7.5, 3.6, -.45), 3) * self.edge(d + 2), WHITE)
    def flat(self, d, col, a=1, soft=0, clip=None):
        m = a * self.edge(d, soft)
        self.put(m if clip is None else m * self.edge(clip), hexc(col) if isinstance(col, str) else col)
    def eye(self, cu, cv, r, iris, blink, white=True):
        if blink:                                         # a happy closed eye
            self.flat(np.maximum(np.abs(np.hypot(self.u - cu, (self.v - cv - r * .45)) - r * .85) - 1.15, self.v - cv - r * .35), INK); return
        self.flat(self.ell(cu, cv, r + 1.2, r * 1.08 + 1.2), INK)
        if white: self.flat(self.ell(cu, cv, r, r * 1.08), "fffdf8")
        q = r * (.89 if white else 1); cv2 = cv + (r * .12 if white else 0); d = self.ell(cu, cv2, q, q * 1.06)
        glow = np.clip((self.v - cv2) / q * .75 + .25, 0, 1)[..., None]
        self.put(self.edge(d), hexc(iris) * (.35 + .75 * glow)); self.flat(self.ell(cu, cv2, q * .62, q * .68), "17101a")
        self.flat(self.ell(cu - r * .28, cv2 - r * .36, r * .30, r * .30), WHITE); self.flat(self.ell(cu + r * .30, cv2 + r * .36, r * .15, r * .15), WHITE, .9)
    def eyes(self, du, cv, r, iris, blink, white=True):
        for q in (-1, 1): self.eye(q * du, cv, r, iris, blink, white)
    def blush(self, du, cv, clip, a=.55):
        for q in (-1, 1): self.flat(self.ell(q * du, cv, 4.2, 2.7), BLUSH, a, 2.5, clip)
    def smile(self, cv, w=4, two=False, col=INK):
        for c in ((-w * .5, w * .5) if two else (0,)):
            r = w * .5 if two else w; self.flat(np.maximum(np.abs(np.hypot(self.u - c, self.v - cv) - r) - .75, cv - self.v), col)

# ---------------------------------------------------------------- faces
def cat(g, b):
    for q in (-1, 1):
        g.part(g.poly([(q * 20, 0), (q * 19.5, -26), (q * 3, -14)], 2.5), "f58a2c"); g.flat(g.poly([(q * 17.5, -5), (q * 17.5, -20), (q * 8, -13)], 1.5), "ffb9a8")
    h = g.ell(0, 5, 23, 19.5); g.part(h, "ff9b38", gloss=.35)
    for u, w, l in ((0, 1.9, -4), (-6, 1.6, -7), (6, 1.6, -7)): g.flat(g.cap((u, -17), (u * .8, l), w, .5), "c85a17", clip=h)
    for q in (-1, 1): g.flat(g.cap((q * 24, 7), (q * 17.5, 8), 1.6, .4), "c85a17", clip=h)
    for q in (-1, 1): g.flat(g.ell(q * 4.6, 15.5, 6.4, 5.4), "fff3df", clip=h)
    g.eyes(9.6, 3.5, 6.6, "4fb548", b); g.blush(17, 13, h)
    g.flat(g.poly([(-2.8, 11), (2.8, 11), (0, 14.2)], .9), "e8566f"); g.smile(15.2, 5.6, True)
    for q in (-1, 1):
        for k in (-1, 1): g.flat(g.cap((q * 11, 15 + k), (q * 23, 14.5 + k * 3), .5, .3), WHITE, .9)
def panda(g, b):
    for q in (-1, 1): g.part(g.ell(q * 17, -12, 8, 8), "3a3440"); g.flat(g.ell(q * 16.5, -11, 4, 4), "5d5565", 1, 2)
    h = g.ell(0, 5, 23.5, 20); g.part(h, "fbf8f4", gloss=.3)
    for q in (-1, 1): g.flat(g.ell(q * 10, 5, 7.6, 9.6, -q * .5), "3a3440", clip=h)
    g.eyes(9.3, 4, 5.8, "8a5a3a", b) if not b else [g.flat(np.maximum(np.abs(np.hypot(g.u - q * 9.3, g.v - 6.5) - 4.8) - 1.1, g.v - 6), WHITE) for q in (-1, 1)]
    g.blush(17.5, 14.5, h, .75); g.flat(g.ell(0, 13.2, 3.3, 2.3), INK); g.flat(g.ell(-1, 12.5, 1, .6), WHITE, .8); g.smile(16, 5, True)
def frog(g, b):
    for q in (-1, 1): g.part(g.ell(q * 12.5, -9, 10.2, 10.2), "58bf3c")
    h = g.ell(0, 7, 24.5, 17.5); g.part(h, "68cf47", gloss=.0)
    for q in (-1, 1): g.flat(g.ell(q * 12.5, -9, 9.8, 9.8), "68cf47")
    g.flat(g.ell(0, 20, 17, 9), "e4f7a8", .85, 3, h)
    g.eyes(12.5, -9, 7.6, "f0a51e", b)
    for q in (-1, 1): g.flat(g.ell(q * 2.6, 6, .9, 1.1), "2f7a22"); 
    g.blush(18, 10.5, h, .8)
    m = np.maximum(np.abs(np.hypot(g.u, (g.v - 1.5) * 1.18) - 14) - .9, 9.5 - g.v); g.flat(m, "24511c")
    g.flat(np.maximum(g.ell(0, 15.8, 4, 4.4), 15.6 - g.v), "f0647a", clip=h)
def bunny(g, b):
    for q in (-1, 1): g.part(g.cap((q * 8, -6), (q * 12, -23), 5.4, 6), "f7f3ff"); g.flat(g.cap((q * 8.6, -8), (q * 12, -22.5), 2.4, 3), "ffb3c6")
    h = g.ell(0, 9, 21.5, 18); g.part(h, "fdfbff", gloss=.0)
    for u, r in ((-3.5, 3.4), (3.5, 3.4), (0, 4)): g.part(g.ell(u, -8 - (u == 0) * 1.5, r, r), "bfe3fb", .0)
    g.eyes(9, 7.5, 6.4, "4a9be8", b); g.blush(15.5, 16, h, .9)
    g.flat(g.ell(0, 14.3, 2.2, 1.6), "f0647a"); g.flat(np.maximum(np.abs(g.u) - 2.6, np.abs(g.v - 20.2) - 2.4) - .5, INK); g.flat(np.maximum(np.abs(np.abs(g.u) - 1.35) - 1, np.abs(g.v - 20) - 2), WHITE); g.smile(16, 5, True)
def dragon(g, b):
    for q in (-1, 1):
        for a, l in ((.2, 11), (.75, 10), (1.25, 8)): g.part(g.poly([(q * 17, 12 - a * 14), (q * 17, 3 - a * 14), (q * (17.5 + l), 3 - a * 12)], 1.2), "ffb02e")
        g.part(g.cap((q * 9, -10), (q * 14.5, -25), 4.6, 1.5), "ffd257")
        for k in (.3, .6): g.flat(g.cap((q * (5 + 5.5 * k), -10 - 15 * k), (q * (13.5 + 5.5 * k), -8.5 - 15 * k), .55, .55), "c98a1c", clip=g.cap((q * 9, -10), (q * 14.5, -25), 4.6, 1.5))
    h = np.minimum(g.ell(0, 1, 21, 16.5), g.ell(0, 14.5, 15, 11)); g.part(h, "e8413c", gloss=.35)
    for v, w in ((-11, 3.6), (-5, 3), (.2, 2.2)): g.flat(g.poly([(-w, v), (0, v - w * 1.2), (w, v), (0, v + w * 1.2)], .5), "ffb02e", clip=h)
    g.flat(g.ell(0, 19, 12.5, 8), "ffc98a", 1, 2.5, h); g.eyes(10.2, 1, 6.6, "ffb400", b); g.blush(16, 9.5, h, .5)
    for q in (-1, 1): g.flat(g.ell(q * 4, 13.6, 1.4, 1.8, q * .4), "8e1f2b"); g.flat(g.poly([(q * 5.6, 18.4), (q * 9, 17.5), (q * 7.4, 22.6)], .4), WHITE)
    g.flat(np.maximum(np.abs(np.hypot(g.u, (g.v - 10) * 1.3) - 11) - .75, 17 - g.v), "7a1626")
def bee(g, b):
    for q in (-1, 1): g.part(g.ell(q * 20, -6, 11, 7.4, q * .75), "cfeaff", 1.2); g.flat(g.ell(q * 20, -7, 6, 3.4, q * .75), WHITE, .7, 3)
    for q in (-1, 1): g.flat(g.cap((q * 5, -9), (q * 9, -22), 1.5, 1.3), "3b2a2e"); g.part(g.ell(q * 9.8, -24, 4.2, 4.2), "ff6f61")
    h = g.ell(0, 6, 22, 19); g.part(h, "ffcf2e", gloss=.45)
    g.flat(np.maximum(np.abs(g.v + 7.5 - g.u ** 2 * .012) - 2.7, -9), "3b2a2e", clip=h)
    g.eyes(9.3, 5.5, 6.7, "7a4a2a", b); g.blush(16.5, 15, h, .95); g.smile(14.5, 4.2); g.flat(np.maximum(g.ell(0, 14.8, 3.6, 3.6), 14.8 - g.v), "e8566f")
def shark(g, b):
    for q in (-1, 1): g.part(g.poly([(q * 17, 13), (q * 18, 0), (q * 30, -4)], 2), "3f86d6")
    h = np.minimum(g.ell(0, 3, 22, 18), g.ell(0, 13, 16, 13)); g.part(h, "4f9df0", gloss=.4)
    g.part(g.poly([(-4.5, -4), (4.5, -4), (0, -30)], 2), "3f86d6")
    g.flat(g.ell(0, 21, 17, 11), "f2f8ff", 1, 1.2, h); g.eyes(11, 2.5, 6.4, "2456a8", b); g.blush(17, 10.5, h, .6)
    for q in (-1, 1): g.flat(g.ell(q * 2.6, 8.4, .9, .8), "1f4f94")
    m = np.maximum(g.ell(0, 14.6, 10, 7.6), 14.6 - g.v); g.flat(m - .9, "1d2f55"); g.flat(m, "c93a55")
    saw = 14.6 + 3.4 * (1 - np.abs(((g.u + 40) % 4) - 2) / 2); g.flat(np.maximum(m, g.v - saw), WHITE)
def axolotl(g, b):
    for q in (-1, 1):
        for v0, v1, l in ((-7, -19, 23), (0, -6, 26.5), (7, 6, 26)):
            g.part(g.cap((q * 15, v0 + 3), (q * l, v1), 3.6, 2.2), "f0527f"); 
            for k in (.45, .7, .95): g.flat(g.ell(q * (15 + (l - 15) * k), v0 + 3 + (v1 - v0 - 3) * k - 3, 1.7, 1.7), "ff86a6")
    h = g.ell(0, 6, 23, 17.5); g.part(h, "ffb0c8", gloss=.5)
    for u, v, r in ((-6, -7, 1.5), (5, -8, 1.1), (0, -4.5, 1.1), (9, -5, 1.4), (-11, -4, 1)): g.flat(g.ell(u, v, r, r), "ee7fa3", .8, 0, h)
    g.eyes(12.5, 5, 6, "7b3fa0", b); g.blush(16, 14, h, .9); g.smile(12.5, 5.4); g.flat(np.maximum(g.ell(0, 13.4, 3.4, 4), 13.8 - g.v), "e8566f")

# key, display name, face, body (base, deco kind, deco colour), pattern of plain/deco segments, tail kind, yarn colour, map colour
CAST = [
 ("cat", "Mırmır Kedi", cat, "ff9b38", "stripe", "c85a17", "aab", "taper", "f08a24"),
 ("panda", "Ponpon Panda", panda, "fbf8f4", "solid", "3a3440", "aaabb", "pom", "3f3a45"),
 ("frog", "Vırak Kurbağa", frog, "68cf47", "spots", "c9f07a", "ab", "taper", "4fae35"),
 ("bunny", "Pamuk Tavşan", bunny, "fdfbff", "solid", "bfe3fb", "aabb", "pom", "63b6ee"),
 ("dragon", "Alev Ejderha", dragon, "e8413c", "spine", "ffb02e", "b", "arrow", "d8322f"),
 ("bee", "Vızvız Arı", bee, "ffcf2e", "solid", "3b2a2e", "aabb", "sting", "f2bd1d"),
 ("shark", "Dişli Köpekbalığı", shark, "4f9df0", "back", "3f86d6", "aaab", "fin", "2f6fc4"),
 ("axolotl", "Pembiş Aksolotl", axolotl, "ffb0c8", "spots", "ee7fa3", "aab", "leaf", "ea5f8d"),
]
def face(i, n, blink=False): g = Art(n); CAST[i][2](g, blink); return g.done()

def segment(col, deco=None, dcol=None):
    """Body bead. The next bead covers its front, so the light and the markings sit towards the back (left)."""
    g = Art(64); X, Y = g.X, g.Y; c = hexc(dcol if deco == "solid" else col)
    d = ((np.abs(X / 30.5) ** 2.4 + np.abs(Y / 27.5) ** 2.4) ** (1 / 2.4) - 1) * 27.5
    g.put(g.edge(d), c * .58); k = 1.07 - .30 * np.abs(Y / 27) ** 2.4 - .16 * np.clip((-X - 14) / 14, 0, 1) ** 1.5; inner = g.edge(d + 1.9)
    base = np.broadcast_to(c, X.shape + (3,)).copy()
    def mix(m, rgb): m = m[..., None]; base[:] = base * (1 - m) + hexc(rgb) * m
    if deco == "stripe": mix(g.edge(np.abs(X + 15) - 1.2 - 5.5 * np.abs(Y / 27) ** .8), dcol)
    if deco == "spots":
        for a, b, r in ((-15, -12, 5.4), (-17, 11, 4.4)): mix(g.edge(np.hypot(X - a, Y - b) - r), dcol)
    if deco == "back": mix(g.edge(np.hypot((X + 12) / 1.7, Y) - 9), dcol)
    if deco == "spine": mix(g.edge(np.abs(X + 14) * .75 + np.abs(Y) - 9.5), "9c1f2a"); mix(g.edge(np.abs(X + 14) * .75 + np.abs(Y) - 7.3), dcol)
    g.put(inner, np.clip(base * k[..., None], 0, 255))
    g.put(.42 * g.edge(np.hypot((X + 14) / 1.1, (Y + 11) / .55) - 6.5, 4) * inner, WHITE)
    return g.done()

def tail(i):
    """Joins the body on the right and points left."""
    _, _, _, col, _, dcol, _, kind, _ = CAST[i]; g = Art(64); P = lambda x, y: (-y, x)      # sprite x,y -> face u,v
    if kind == "pom":
        for x, y, r in ((6, -9, 11), (6, 9, 11), (-4, 0, 13), (12, 0, 14)): g.part(g.ell(*P(x, y), r, r), "3a3440" if i == 1 else "ffffff")
        for x, y, r in ((6, -9, 10), (6, 9, 10), (8, 0, 14)): g.flat(g.ell(*P(x, y), r, r), "3a3440" if i == 1 else "fbf9ff")
        return g.done()
    if kind == "fin":
        for q in (-1, 1): g.part(g.poly([P(2, 0), P(-8, q * 3), P(-28, q * 25), P(-10, q * 18)], 2), dcol)
    if kind == "arrow": g.part(g.poly([P(-30, 0), P(-10, -15), P(-10, 15)], 2.5), "ffb02e")
    if kind == "leaf": g.part(g.ell(*P(-6, 0), 15, 24), "f0527f"); g.flat(g.ell(*P(-6, 0), 10, 19), "ff86a6", .8, 3)
    if kind == "sting": g.part(g.poly([P(-29, 0), P(0, -9), P(0, 9)], 1.5), "3b2a2e")
    g.part(g.cap(P(20, 0), P(-22 if kind == "taper" else -10, 0), 20, 5), dcol if kind == "sting" else col)
    if i == 0: g.flat(g.cap(P(-12, 0), P(-22, 0), 8.2, 5), dcol)
    return g.done()

if __name__ == "__main__":                                # contact sheet for looking at the cast
    import sys
    from PIL import Image
    W = Image.new("RGBA", (4 * 300, 2 * 330), (230, 211, 171, 255))
    for i, c in enumerate(CAST):
        x, y = i % 4 * 300, i // 4 * 330; seg = [segment(c[3]), segment(c[3], c[4], c[5])]; pat = c[6]
        def paste(a, cx, cy, w, rot=0): s = Image.fromarray(a).resize((w, w), Image.LANCZOS).rotate(rot, Image.BICUBIC); W.alpha_composite(s, (int(cx - w / 2), int(cy - w / 2)))
        paste(tail(i), x + 45, y + 280, 62)
        for k in range(12): paste(seg["ab".index(pat[(12 - k) % len(pat)])], x + 60 + k * 15, y + 280, 54)
        paste(face(i, 96), x + 240, y + 280, 84); paste(face(i, 160), x + 110, y + 110, 190, -90); paste(face(i, 96, True), x + 245, y + 70, 80, -90); paste(face(i, 96), x + 245, y + 160, 48, -90)
    W.convert("RGB").save(sys.argv[1])
