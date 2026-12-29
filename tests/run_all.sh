#!/bin/bash
# Validation chain: any failing link stops the run.
set -euo pipefail
cd "$(dirname "$0")/.."; T=$(mktemp -d "${TMPDIR:-/tmp}/ilmek.XXXXXX"); trap 'rm -rf "$T"' EXIT
echo "1/5 Uretim";  python3 tools/build.py; python3 tools/cover.py
# 2 and 3 share nothing, so they run together; the device link is timed and runs alone.
python3 tests/rules.py > "$T/rules" 2>&1 & r=$!
node tests/parity.js > "$T/js" & j=$!
python3 tests/parity.py > "$T/py" & y=$!
node tests/newcomer.js > "$T/new" 2>&1 & n=$!
node tests/web.js > "$T/web" 2>&1 & w=$!
node tests/site.js
python3 tests/sounds.py
echo "2/5 Kurallar ve denge"; st=0; wait $r || st=1; wait $n || st=1; wait $w || st=1; cat "$T/rules" "$T/new" "$T/web"; [ $st = 0 ]
echo "3/5 JS = Python"; wait $j; wait $y; cmp "$T/js" "$T/py"; echo "  ok   $(wc -l < "$T/js" | tr -d ' ') ozet birebir ayni"
echo "4/5 Cihaz surumu (SDL2, ekransiz)"; python3 tests/device.py
echo "5/5 Paket"
bash -n device/Ilmek.sh; ! grep -q $'\r' device/Ilmek.sh
python3 - <<'P'
import ast, pathlib, sys
std = {"ctypes", "json", "math", "os", "struct", "sys", "time", "zlib", "sdl", "sim"}
for f in pathlib.Path("device/ilmek").glob("*.py"):
    t = ast.parse(f.read_text(encoding="utf-8"), feature_version=(3, 8))
    for n in ast.walk(t):
        names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) else []
        for m in names: assert m.split(".")[0] in std or m == "PIL", (f, m)
print("  ok   ek paket gerekmiyor, Python 3.8+ sozdizimi")
P
rm -rf device/ilmek/__pycache__ dist/Ilmek-Anbernic.zip; (cd device && zip -qr ../dist/Ilmek-Anbernic.zip Ilmek.sh ilmek Imgs -x '*/log.txt' '*/save.json' '*.DS_Store' '*/.claude/*')
echo "  ok   dist/Ilmek-Anbernic.zip $(du -h dist/Ilmek-Anbernic.zip | cut -f1)"; echo "ZINCIR TAMAM"
