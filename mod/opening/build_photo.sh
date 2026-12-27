#!/bin/sh
# Rebuild photo_screen.bin. Needs Python and asar (or set ASAR=/path/to/asar).
set -e
cd "$(dirname "$0")"
rm -f photo_tmp.sfc
"${ASAR:-asar}" --no-title-check --fix-checksum=off photo_screen.asm photo_tmp.sfc
python3 - <<'PY'
code = open("photo_tmp.sfc", "rb").read()[0x210000:]
open("photo_screen.bin", "wb").write(code)
print(len(code), "bytes of code")
PY
rm photo_tmp.sfc
