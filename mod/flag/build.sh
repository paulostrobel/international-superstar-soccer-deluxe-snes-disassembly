#!/bin/sh
# Rebuild crowd_flag.json. Needs asar (or set ASAR=/path/to/asar).
# To change the drawing, run make_flag.py first (needs Python with Pillow and numpy).
set -e
cd "$(dirname "$0")"
rm -f tmp.sfc
"${ASAR:-asar}" --no-title-check --fix-checksum=off crowd_flag.asm tmp.sfc > tmp.txt
python3 - <<'PY'
import json, re
rom = open("tmp.sfc", "rb").read()
load, block, end = (int(x, 16) for x in open("tmp.txt").read().split()[:3])
size, at = {load: end-load}, None
for l in open("flag_data.asm"):
    if l.startswith("org"): at = int(l.split("$")[1], 16); size[at] = 0
    elif at: size[at] += l.count("$")
pc = lambda a: (a & 0x7F0000) >> 1 | a & 0x7FFF
json.dump({"load": load, "block": block, "data": {f"{a:06X}": rom[pc(a):pc(a)+n].hex() for a, n in size.items()}},
          open("crowd_flag.json", "w"), indent=1)
print(sum(size.values()), "bytes")
PY
rm tmp.sfc tmp.txt
