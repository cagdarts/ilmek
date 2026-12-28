"""Our own drawing of an RG40XX H, seen from the front, with a recorded round on its screen.
Proportions follow the real body (163 x 79 mm, 4 inch screen). The left stick leans where the snake is told to go
and the right stick is pushed while it boosts, as in the game. tools/clips.py calls show()."""
import math
from PIL import Image, ImageChops, ImageDraw, ImageFilter
SHELL = {"blue": (38, 58, 196), "black": (44, 45, 52), "gray": (196, 192, 184)}
SW, SH = 480, 360; BW, BH = 960, 466; PAD = 26; W, H = BW + 2 * PAD, BH + 2 * PAD + 10; Q = 3
SX, SY = PAD + (BW - SW) // 2, PAD + (BH - SH) // 2 - 6
at = lambda x, y: (PAD + BW * x, PAD + BH * y)
LEFT, RIGHT, DPAD, ABXY = at(.143, .625), at(.857, .625), at(.128, .29), at(.872, .29)
dark = lambda c, k: tuple(int(v * k) for v in c)

def layer(paint, blur=0):
    im = Image.new("RGBA", (W * Q, H * Q)); paint(ImageDraw.Draw(im), lambda *v: tuple(q * Q for q in v)); im = im.resize((W, H), Image.LANCZOS)
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im
def disc(d, s, c, r, fill): d.ellipse(s(c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=fill)
def ramp(top, bottom, mask):
    g = Image.new("RGBA", (1, H)); g.putdata([tuple(int(a + (b - a) * y / H) for a, b in zip(top, bottom)) + (255,) for y in range(H)])
    g = g.resize((W, H)); g.putalpha(mask); return g

def body(shell):
    c = SHELL[shell]; box = (PAD, PAD, PAD + BW, PAD + BH); R = 178
    shape = lambda inset: layer(lambda d, s: d.rounded_rectangle(s(box[0] + inset, box[1] + inset, box[2] - inset, box[3] - inset), (R - inset) * Q, fill=(255, 255, 255, 255))).getchannel("A")
    im = Image.new("RGBA", (W, H))
    im.alpha_composite(layer(lambda d, s: d.rounded_rectangle(s(box[0] + 10, box[1] + 22, box[2] - 10, box[3] + 14), R * Q, fill=(0, 0, 0, 105)), 9))
    im.alpha_composite(layer(lambda d, s: [d.rounded_rectangle(s(x, PAD - 9, x + 150, PAD + 60), 26 * Q, fill=(48, 48, 56, 255)) for x in (PAD + 78, PAD + BW - 228)]))      # shoulder buttons
    im.alpha_composite(ramp(dark(c, .62), dark(c, .5), shape(0))); im.alpha_composite(ramp(tuple(min(255, int(v * 1.18 + 14)) for v in c), dark(c, .86), shape(4)))
    rim = ImageChops.subtract(shape(5), shape(8)); rim = ImageChops.multiply(rim, Image.linear_gradient("L").transpose(Image.FLIP_TOP_BOTTOM).resize((W, H))).point(lambda v: v * 2 // 5)
    im.paste((255, 255, 255, 255), (0, 0), ImageChops.multiply(rim, im.getchannel("A")))
    key, ink = (30, 30, 36, 255), (18, 18, 22, 255); well = dark(c, .7) + (255,)
    def face(d, s):
        d.rounded_rectangle(s(SX - 21, SY - 21, SX + SW + 21, SY + SH + 21), 20 * Q, fill=well); d.rounded_rectangle(s(SX - 18, SY - 18, SX + SW + 18, SY + SH + 18), 17 * Q, fill=(10, 10, 13, 255))
        x, y = DPAD
        for k, f in ((4, well), (0, key)):
            d.rounded_rectangle(s(x - 46 - k, y - 15 - k, x + 46 + k, y + 15 + k), 6 * Q, fill=f); d.rounded_rectangle(s(x - 15 - k, y - 46 - k, x + 15 + k, y + 46 + k), 6 * Q, fill=f)
        disc(d, s, (x, y), 9, ink)
        for a, b in ((0, -31), (0, 31), (-31, 0), (31, 0)): disc(d, s, (x + a, y + b), 2.4, (74, 74, 84, 255))
        for a, b in ((0, -36), (0, 36), (-36, 0), (36, 0)): p = ABXY[0] + a, ABXY[1] + b; disc(d, s, p, 23, well); disc(d, s, p, 20, key); disc(d, s, (p[0], p[1] - 1.5), 17, (40, 40, 47, 255))
        x, y = at(.168, .895); disc(d, s, (x, y), 13, well); disc(d, s, (x, y), 10.5, key)
        for q in (.808, .862): x, y = at(q, .895); d.rounded_rectangle(s(x - 18, y - 9, x + 18, y + 9), 9 * Q, fill=well); d.rounded_rectangle(s(x - 15.5, y - 6.5, x + 15.5, y + 6.5), 6.5 * Q, fill=key)
        for n, (a, b) in {"X": (0, -36), "B": (0, 36), "Y": (-36, 0), "A": (36, 0)}.items():      # letters as strokes, so no font is needed
            x, y = ABXY[0] + a, ABXY[1] + b - 1; L = {"X": [((-5, -6), (5, 6)), ((5, -6), (-5, 6))], "Y": [((-5, -6), (0, 0)), ((5, -6), (0, 0)), ((0, 0), (0, 6))], "A": [((-5, 6), (0, -6)), ((0, -6), (5, 6)), ((-3, 2), (3, 2))],
                "B": [((-4, -6), (-4, 6)), ((-4, -6), (2, -6)), ((2, -6), (4, -3)), ((4, -3), (2, 0)), ((-4, 0), (2, 0)), ((2, 0), (4, 3)), ((4, 3), (2, 6)), ((2, 6), (-4, 6))]}[n]
            for p, q in L: d.line(s(x + p[0], y + p[1], x + q[0], y + q[1]), fill=(226, 226, 232, 255), width=2 * Q)
        for c0 in (LEFT, RIGHT):                          # the light ring around each stick
            disc(d, s, c0, 60, well)
            for i in range(120):
                h = i / 120 * 6; k = int(h); f = int(150 * (h - k)); col = [(255, 105 + f, 105), (255 - f, 255, 105), (105, 255, 105 + f), (105, 255 - f, 255), (105 + f, 105, 255), (255, 105, 255 - f)][k]
                d.pieslice(s(c0[0] - 57, c0[1] - 57, c0[0] + 57, c0[1] + 57), i * 3 - .5, i * 3 + 3.5, fill=col + (255,))
            disc(d, s, c0, 47, (14, 14, 17, 255))
    im.alpha_composite(layer(face)); return im

def cap():
    n = 100; im = Image.new("RGBA", (n * Q, n * Q)); d = ImageDraw.Draw(im); s = lambda *v: tuple(q * Q for q in v); c = (n / 2, n / 2)
    for r, f in ((39, (20, 20, 24, 255)), (36, (92, 92, 104, 255)), (33, (58, 58, 67, 255)), (24, (38, 38, 45, 255)), (22, (50, 50, 58, 255))): disc(d, s, c, r, f)
    return im.resize((n, n), Image.LANCZOS)

def show(frames, steps, path, shell="blue"):
    """frames: 640x480 pictures; steps: (heading 0..1023 or -1, boost) for each."""
    base = body(shell); knob = cap(); shade = Image.new("L", (SW, SH)); out = []; lx = ly = ry = 0.
    ImageDraw.Draw(shade).rounded_rectangle((0, 0, SW - 1, SH - 1), 5, fill=255)
    for f, (want, boost) in zip(frames, steps):
        a = want * math.pi / 512; tx, ty = (math.cos(a) * 12, math.sin(a) * 12) if want >= 0 else (0, 0)
        lx += (tx - lx) * .45; ly += (ty - ly) * .45; ry += ((-12 if boost else 0) - ry) * .6      # thumbs are not instant
        im = base.copy(); im.paste(f.resize((SW, SH), Image.LANCZOS).convert("RGBA"), (SX, SY), shade)
        for (x, y), dx, dy in ((LEFT, lx, ly), (RIGHT, 0, ry)): im.alpha_composite(knob, (round(x + dx) - 50, round(y + dy) - 50))
        out.append(im)
    out[0].save(path, save_all=True, append_images=out[1:], duration=67, loop=0, quality=68, method=4); return out
