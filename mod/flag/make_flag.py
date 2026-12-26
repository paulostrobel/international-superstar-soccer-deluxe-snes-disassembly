#!/usr/bin/env python3
"""Draw the crowd flag and write flag_data.asm.

Usage: python3 make_flag.py vram.bin [preview.png]
vram.bin is a 64 KB video memory dump taken in the pre-match stadium scene once the
upper stand is on screen. The crowd behind the wavy edges is copied from it.
"""
import math, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

W, H = 176, 88                      # flag size, before the wave
ROW, COL, TH, TW = 40, 20, 16, 24   # tilemap area it lives in: 6x4 blocks of 32x32
X, Y = 8, 17                        # flag position inside that area
# tile entries: crowd palette, high priority so the small waving flags pass behind it
BLACK, GREY, SHADE, WHITE = 1, 15, 9, 12   # colours of the crowd's own palette (1)
TILES = [(598, 170), (551, 28)]     # tile numbers no stadium uses in this scene
# free ROM space (same in every build tested) for the packed data: address, size
SPACE = [(0x86CB9E, 1634), (0xA4E666, 1434), (0x8AFD8B, 629), (0xAAFDC7, 569), (0x88F8D9, 551), (0x9BFCC0, 300)]
TEMP, TEMP_TILES, BLOCKS = 0xD200, 80, 0xDC00

def flag():
    S = 6; im = Image.new("L", (W*S, H*S), 0); d = ImageDraw.Draw(im)
    b = 5*S; d.rectangle([b, b, W*S-b, H*S-b], outline=255, width=2*S)
    ox, oy, k = (W-134)/2, (H-52)/2, .7
    def p(*v): return [(ox+c*k if i % 2 == 0 else oy+c*.82)*S for i, c in enumerate(v)]
    r = 15*S; right = (False, True, True, False)
    d.rounded_rectangle(p(0, 0, 57, 63), r, fill=255, corners=right)
    d.rounded_rectangle(p(17, 15, 40, 48), 6*S, fill=0, corners=right)
    d.rounded_rectangle(p(66, 0, 125, 63), r, fill=255)
    d.rounded_rectangle(p(83, 15, 108, 48), 6*S, fill=0)
    d.polygon(p(130, 0, 150, 0, 191, 63, 171, 63), fill=255)
    d.polygon(p(171, 0, 191, 0, 150, 63, 130, 63), fill=255)
    m = np.array(im.resize((W, H), Image.BOX)) > 127
    out = np.zeros((H+12, W), int)          # 0 = the crowd shows
    for x in range(W):
        ph = x/W*2*math.pi*2.2; dy = round(5+4*math.sin(ph)); sh = math.cos(ph+.6)
        for y in range(H):
            q = sh+.35*math.sin(y/9+x/17)
            out[y+dy, x] = (SHADE if q < -.55 else WHITE) if m[y, x] else (GREY if q > .45 else BLACK)
    a = out > 0
    edge = a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))
    edge[:, [0, -1]] = a[:, [0, -1]]
    out[edge] = BLACK
    return out

def flip(t, e):
    if e & 0x4000: t = t[:, ::-1]
    return t[::-1] if e & 0x8000 else t

def decode(b):
    t = np.zeros((8, 8), int); b = np.frombuffer(b, np.uint8)
    for p in range(4): t |= np.unpackbits(b[p//2*16+p % 2:][:16:2][:, None], axis=1).astype(int) << p
    return t

def encode(t):
    o = bytearray(32)
    for y in range(8):
        for p in range(4): o[p//2*16+p % 2+y*2] = int("".join(str(c >> p & 1) for c in t[y]), 2)
    return bytes(o)

def pack(d):
    """Smallest encoding for Unpack in crowd_flag.asm."""
    n = len(d); best = [None]*n+[(0, None)]; link = [(0, 0)]*n
    for i in range(n):
        for L in range(130, 3, -1):         # longest earlier match
            if L <= n-i and (j := d.rfind(d[i:i+L], 0, i+L-1)) >= 0: link[i] = (L, i-j); break
    for i in range(n-1, -1, -1):
        c = [(best[i+k][0]+1+k, ("lit", k)) for k in range(1, min(128, n-i)+1)]
        c += [(best[i+k][0]+3, ("copy", k, link[i][1])) for k in range(4, link[i][0]+1)]
        best[i] = min(c, key=lambda z: z[0])
    o = bytearray(); i = 0
    while i < n:
        op = best[i][1]
        if op[0] == "lit": o.append(op[1]-1); o += d[i:i+op[1]]
        else: o.append(0x80+op[1]-3); o += struct.pack("<H", op[2]-1)
        i += op[1]
    return bytes(o)

def main():
    v = Path(sys.argv[1]).read_bytes(); w = np.frombuffer(v, "<u2")
    cell = lambda y, x: int(w[2048*(y >= 32)+1024*(x >= 32)+(y % 32)*32+x % 32])
    m = [[cell(ROW+y, COL+x) for x in range(TW)] for y in range(TH)]
    base = np.block([[flip(decode(v[0x4000+(e & 1023)*32:][:32]), e) for e in r] for r in m])
    keep = set(); pix = base.copy(); f = flag(); part = pix[Y:Y+f.shape[0], X:X+W]; part[f > 0] = f[f > 0]
    slots = [n+i for n, c in TILES for i in range(c)]; seen = {}; art = []
    # number the tiles block by block, so that the block data packs well
    order = [(by*4+y, bx*4+x) for by in range(4) for bx in range(6) for y in range(4) for x in range(4)]
    for y, x in order:
        s = np.s_[y*8:y*8+8, x*8:x*8+8]
        if (pix[s] == base[s]).all(): keep.add((y, x)); continue
        for e in (0, 0x4000, 0x8000, 0xC000):
            if (k := flip(pix[s], e).tobytes()) in seen: break
        else:
            e = 0; k = pix[s].tobytes(); seen[k] = slots[len(art)]; art.append(encode(pix[s]))
        m[y][x] = 0x2400 | e | seen[k]
    words, last = [], 0         # differences; $7FFF = the crowd's own tile stays
    for y, x in order:
        if (y, x) in keep: words.append(0x7FFF); continue
        words.append(m[y][x]-last & 0xFFFF); last = m[y][x]; assert words[-1] != 0x7FFF
    blocks = struct.pack("<384H", *words)
    # split into runs that fit the temporary buffer, the tile ranges and the free space
    out, table, i, space = [], [], 0, [list(s) for s in SPACE]
    def place(data, dest, size, vram):
        for s in space:
            if s[1] >= len(data):
                out.append((s[0], data)); table.append((s[0], dest, size, vram))
                s[0] += len(data); s[1] -= len(data); return True
        return False
    while i < len(art):
        end = next(e for e in (170, len(slots)) if i < e)
        for c in range(min(TEMP_TILES, end-i, len(art)-i), 0, -1):
            if place(pack(b"".join(art[i:i+c])), TEMP, c*32, 0x2000+slots[i]*16): break
        else: sys.exit("out of room")
        i += c
    if not place(pack(blocks), BLOCKS, len(blocks), 0): sys.exit("out of room")
    t = ["; Made by make_flag.py. Do not edit.", "Chunks:             ; source, RAM address in bank $7F, size, video address"]
    t += [f"    dl ${a:06X} : dw $0000,${d:04X},${s:04X},${q:04X}".replace("dw $0000,", "db $00 : dw ") for a, d, s, q in table]
    t += ["    dw $0000", 'print hex(LoadFlag)," ",hex(FlagBlock)," ",pc']
    for a, d in out:
        t.append(f"org ${a:06X}")
        t += ["    db "+",".join(f"${b:02X}" for b in d[j:j+32]) for j in range(0, len(d), 32)]
    (Path(__file__).parent/"flag_data.asm").write_text("\n".join(t)+"\n")
    print(len(art), "tiles,", sum(len(d) for _, d in out), "bytes packed:", [(hex(a), len(d)) for a, d in out])

if __name__ == "__main__": main()
