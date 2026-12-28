#!/bin/bash
progdir="$(cd "$(dirname "$0")" || exit; pwd)/ilmek"
export PYSDL2_DLL_PATH="/usr/lib"
vol=""
if [ -x /mnt/mod/ctrl/volumeCtrl.dge ]; then /mnt/mod/ctrl/volumeCtrl.dge & vol=$!; fi
cd "$progdir" && python3 -B main.py > "$progdir/log.txt" 2>&1
[ -n "$vol" ] && kill "$vol" 2>/dev/null
exit 0
