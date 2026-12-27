#!/bin/sh
# Rebuild the picture data and team_screen.bin. Needs Python with numpy and Pillow, and asar (or set ASAR=/path/to/asar).
set -e
cd "$(dirname "$0")"
python3 make_team.py
rm -f team_tmp.sfc
"${ASAR:-asar}" --no-title-check --fix-checksum=off team_screen.asm team_tmp.sfc
python3 - <<'PY'
code = open("team_tmp.sfc", "rb").read()[0x200000:]
open("team_screen.bin", "wb").write(code)
print(len(code), "bytes of code")
PY
rm team_tmp.sfc
