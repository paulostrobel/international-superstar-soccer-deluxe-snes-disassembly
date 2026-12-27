#!/bin/sh
# Rebuild women.json from women.asm. Needs Python and asar (or set ASAR=/path/to/asar).
set -e
cd "$(dirname "$0")"
python3 - "${ASAR:-asar}" <<'PY'
import json, os, subprocess, sys, tempfile
out = []
for fill in (0, 255):                                  # a byte that is equal in both builds was written by the code
    f = tempfile.mktemp(".sfc"); open(f, "wb").write(bytes([fill])*0x200000)
    subprocess.run([sys.argv[1], "--no-title-check", "--fix-checksum=off", "women.asm", f], check=True)
    out.append(open(f, "rb").read()); os.remove(f)
a, b = out; code = {}; i = 0
while i < len(a):
    if a[i] == b[i]:
        j = i
        while a[j] == b[j]: j += 1
        code["%06X" % (0x808000 | (i >> 15) << 16 | i & 0x7FFF)] = a[i:j].hex(); i = j
    i += 1
json.dump(code, open("women.json", "w"), indent=1); print(sum(len(v)//2 for v in code.values()), "bytes in", len(code), "blocks")
PY
