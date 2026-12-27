"""Draw the team picture and store it as SNES data: python3 make_team.py [preview.png]

Writes team_palettes.bin (5 x 16 colours), team_map.bin (32 x 32) and team_tiles.bin (16-colour tiles).
Needs numpy and Pillow. The stadium behind the players is not drawn here: the build takes it from your ROM.
"""
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
from players import C, GR, draw, np, Image
H = Path(__file__).parent
PALETTES = (4, 5, 0, 6, 7)                      # palettes 1-3 belong to the stadium
PLACES = (("FORMIGA", 28), ("KEROLIN", 79), ("CRISTIANE", 179), ("LORENA", 224), ("MARTA", 129))   # back to front, middle of each player
LINE, WHITE, SHADOW = (20, 14, 22), (255, 255, 255), GR[0]
FONT = {"A": "01110 10001 10001 11111 10001 10001 10001", "C": "01111 10000 10000 10000 10000 10000 01111", "E": "11111 10000 10000 11110 10000 10000 11111",
        "F": "11111 10000 10000 11110 10000 10000 10000", "G": "01111 10000 10000 10011 10001 10001 01111", "I": "1 1 1 1 1 1 1", "K": "10001 10010 10100 11000 10100 10010 10001",
        "L": "10000 10000 10000 10000 10000 10000 11111", "M": "10001 11011 10101 10101 10001 10001 10001", "N": "10001 11001 10101 10011 10001 10001 10001",
        "O": "01110 10001 10001 10001 10001 10001 01110", "R": "11110 10001 10001 11110 10100 10010 10001", "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100"}
five = lambda c: tuple(int(round(v/255*31))*255//31 for v in c)
word = lambda c: sum(int(round(v/255*31)) << 5*i for i, v in enumerate(c))

def figure(name): return draw(name, (-37, -3, 37, 180), .95, small=1)

def fifteen(count):
    """merge the closest, least used colours until 15 are left"""
    c = {k: float(v) for k, v in count.items()}
    for k in (LINE, WHITE, SHADOW): c[five(k)] = 1e7
    while len(c) > 15:
        k = list(c); a = np.array(k, float); w = np.array([c[x] for x in k])
        d = ((a[:, None]-a[None])**2).sum(2)*np.minimum(w[:, None], w[None]); np.fill_diagonal(d, 1e18)
        i, j = np.unravel_index(d.argmin(), d.shape)
        if w[i] < w[j]: i, j = j, i
        c[k[i]] += c.pop(k[j])
    return list(c)

def name_tag(s):
    rows = [np.array([[int(b) for b in l] for l in FONT[c].split()]) for c in s]
    m = np.pad(np.concatenate([np.pad(r, ((0, 0), (0, 1))) for r in rows], 1)[:, :-1], 1) > 0
    k = np.pad(m, 1); edge = np.any([k[a:a+m.shape[0], b:b+m.shape[1]] for a in range(3) for b in range(3)], 0)
    o = np.zeros(m.shape+(4,), np.uint8); o[edge] = (*five(LINE), 255); o[m] = (*five(WHITE), 255); return o

def put(b, s, x, y):
    x0, x1 = max(x, 0), min(x+s.shape[1], b.shape[1]); t = s[:, x0-x:x1-x]; m = t[..., 3] > 0; b[y:y+s.shape[0], x0:x1][m] = t[m]

def picture():
    with Pool() as p: drawn = dict(zip(C, p.map(figure, C, 1)))
    layer = np.zeros((224, 256, 4), np.uint8); pals = []; yy, xx = np.mgrid[:224, :256]
    for n, x in PLACES: layer[(((xx-x-3)/21)**2+((yy-(199 if n == "MARTA" else 193))/4.5)**2 < 1) & ((xx+yy) % 2 == 0)] = (*five(SHADOW), 255)
    for n, x in PLACES:
        index, colours = drawn[n]; f = np.dstack([np.array(colours, np.uint8)[index], (index > 0)*np.uint8(255)])
        pals.append(fifteen(Counter(map(tuple, f[index > 0][:, :3].tolist()))))
        p = np.array(pals[-1]); px = f[index > 0][:, :3].astype(int); f[index > 0, :3] = p[((px[:, None]-p)**2).sum(2).argmin(1)]
        put(layer, f, x-f.shape[1]//2, 26 if n == "MARTA" else 20)
    for n, x in PLACES: t = name_tag(n); put(layer, t, min(max(x-t.shape[1]//2, 1), 255-t.shape[1]), 207)
    return layer, pals

def encode(t): return bytes(int(sum((t[y, x] >> p & 1) << 7-x for x in range(8))) for q in (0, 2) for y in range(8) for p in (q, q+1))

def store(layer, pals):
    tiles = {bytes(32): 0}; cells = np.zeros((32, 32), int); shown = np.zeros((224, 256, 3), np.uint8)+140
    for y in range(28):
        for x in range(32):
            t = layer[y*8:y*8+8, x*8:x*8+8]; on = t[..., 3] > 0
            if not on.any(): continue
            d = [((t[on][:, None, :3].astype(int)-np.array(p))**2).sum(2) for p in pals]; k = int(np.argmin([e.min(1).sum() for e in d]))
            v = np.zeros((8, 8), int); v[on] = d[k].argmin(1)+1; s = shown[y*8:y*8+8, x*8:x*8+8]; s[on] = np.array(pals[k])[v[on]-1]
            for e in range(4):
                f = v[:, ::-1] if e & 1 else v; f = f[::-1] if e & 2 else f
                if (i := tiles.get(encode(f))) is not None: break
            else: i = tiles[encode(v)] = len(tiles); e = 0
            cells[y, x] = i | PALETTES[k] << 10 | e << 14
    return b"".join(tiles), cells, shown

if __name__ == "__main__":
    layer, pals = picture(); tiles, cells, shown = store(layer, pals)
    (H/"team_tiles.bin").write_bytes(tiles); (H/"team_map.bin").write_bytes(cells.astype("<u2").tobytes())
    (H/"team_palettes.bin").write_bytes(b"".join(b"".join(word(c).to_bytes(2, "little") for c in ([(0, 0, 0)]+pals[PALETTES.index(q)]+[(0, 0, 0)]*15)[:16]) for q in (0, 4, 5, 6, 7)))
    print(len(tiles)//32, "tiles,", int((np.abs(shown.astype(int)-layer[..., :3]).sum(2)*(layer[..., 3] > 0) > 60).sum()), "pixels changed to fit")
    if len(sys.argv) > 1: Image.fromarray(shown).resize((1024, 896), 0).save(sys.argv[1])
