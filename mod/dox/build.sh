#!/bin/sh
# Rebuild dox_intro.bin. Needs Python with Pillow, and asar (or set ASAR=/path/to/asar).
set -e
cd "$(dirname "$0")"
python3 make_logo.py
rm -f dox_tmp.sfc
"${ASAR:-asar}" --no-title-check --fix-checksum=off dox_intro.asm dox_tmp.sfc
python3 - <<'PY'
code = open("dox_tmp.sfc", "rb").read()[0xDF663:]
open("dox_intro.bin", "wb").write(code)
print(len(code), "bytes")
PY
rm dox_tmp.sfc
