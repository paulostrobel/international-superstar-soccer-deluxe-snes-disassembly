#!/bin/sh
# Rebuild scorer_view.json. Needs asar (or set ASAR=/path/to/asar) and Python with numpy.
set -e
cd "$(dirname "$0")"
python3 make_tables.py
rm -f a.sfc b.sfc
for fill in 0 255; do                   # assemble over two different fills to see which bytes are ours
    python3 -c "open('$fill.sfc','wb').write(bytes([$fill])*0x200000)"
    "${ASAR:-asar}" --no-title-check --fix-checksum=off scorer_view.asm $fill.sfc
done
python3 - <<'PY'
import json
a, b = (open(f"{n}.sfc", "rb").read() for n in (0, 255)); out = {}; i = 0
while i < len(a):
    if a[i] != b[i]: i += 1; continue
    j = i
    while j < len(a) and a[j] == b[j]: j += 1
    out[f"{(i >> 15 | 0x80) << 16 | 0x8000 | i & 0x7FFF:06X}"] = a[i:j].hex(); i = j
json.dump(out, open("scorer_view.json", "w"), indent=1)
print({k: len(v)//2 for k, v in out.items()})
PY
rm 0.sfc 255.sfc
