#!/usr/bin/env python3
"""Makes the page for cagdasagirtas.com/ilmek from dist/ilmek.html: FLAC music (same samples, smaller) and the text under the game.
Needs ffmpeg. Run tools/build.py, tools/cover.py and tools/clips.py first. Writes dist/site/."""
import base64, re, shutil, subprocess
from pathlib import Path
from PIL import Image
P = Path(__file__).resolve().parent.parent; O = P / "dist/site"; I = O / "images/ilmek"; I.mkdir(parents=True, exist_ok=True)
flac = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(P / "shared/music.wav"), "-c:a", "flac", "-compression_level", "12", "-f", "flac", "-"], stdout=subprocess.PIPE, check=True).stdout
h = (P / "dist/ilmek.html").read_text(encoding="utf-8"); head, body = (P / "web/site.html").read_text(encoding="utf-8").split("<!--SPLIT-->\n")
h, n = re.subn(r'"music":"[A-Za-z0-9+/=]+"', lambda _: '"music":"%s"' % base64.b64encode(flac).decode(), h); assert n == 1
for a, b in (("const DATA={", 'const DATA={"flac":1,'), ("<!--HEAD-->", head), ("<!--SITE-->", body), ('<html lang="tr">', '<html lang="en">'), ("<title>İLMEK</title>", "<title>İLMEK, a snake arena without ads</title>")): assert h.count(a) == 1, a; h = h.replace(a, b)
(O / "ilmek.html").write_text(h, encoding="utf-8")
for n in ("pick", "loop", "king"):
    for e in ("mp4", "jpg"): shutil.copy(P / f"docs/{n}.{e}", I)
shutil.copy(P / "docs/share.jpg", I); shutil.copy(P / "docs/icon.png", I)
print("dist/site/ilmek.html", len(h.encode()) // 1024, "KB")
