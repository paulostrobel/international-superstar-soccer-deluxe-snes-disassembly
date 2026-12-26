"""Put DOX on every advertising board: all eight stadiums and the penalty shoot-out.

The stadium maps and tiles are read from the ROM, repainted (paint.py), packed again and
put back in the room the old advertisements used. No code is changed except one list
address. Needs numpy and Pillow.
"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import paint
from konami import pack, pc, unpack

MAPS, TILES, STREAM = 0x81EF61, 0x81EF41, 0x81EF51  # per stadium: map lists, tile lists, tiles kept in WRAM
COLUMNS = 0x81EE71
PRE_MATCH = 0x81AC2F                                # tiles loaded before the shoot-out ($4000 up)
TOSS_BLOCKS = 0x81A985                              # the two boards under the big screen (coin toss), 8 blocks
PEN_BLOCKS, PEN_TILES, PEN_MAP, PEN_COMMON = 0x81E97F, 0x81E98F, 0x82A20F, 0x828B57
PEN_HOOK, PEN_LIST = 0xA4A95C, 0x82FFCA             # operand of "LDX #DATA_828B57"; free room for the new list
GENERIC = {0xA68000, 0xA1FF43, 0xA08000, 0x9F8A33}   # also used outside the stadiums: leave alone
ALT = 0x400000                                      # list flag: write every other byte
GREYS = 0x899BDE, {5: 0x358B, 8: 0x5E94, 10: 0x7B7B}   # stadium 2, palette 1: the yellows only its old boards used become greys
TOSS_COLOURS = 0x89A306                             # palette 4 of the coin-toss scene, 34 bytes per stadium; only its boards use it
CROWD = {927, 960, 992}                             # tiles the coin-toss and crowd scenes share with the stadium
COLOURS = json.loads((Path(__file__).parent/"colours.json").read_text())
# free room in every build tested (address, size)
SPARE = [(0x83FA10, 740), (0x9CFE46, 440), (0x85FE52, 428), (0x81FE52, 428), (0x87FEA0, 350), (0x8FFEBB, 320),
         (0x97FEE9, 276), (0xAEFEF9, 260), (0x89FF11, 236), (0x91FF1E, 222), (0xA0FF29, 212), (0x9EFF2C, 210)]

class Rom:
    def __init__(s, rom): s.rom = rom; s.new = {}; s.where = defaultdict(list); s.old = {}; s.touched = set()
    def word(s, a): return s.rom[pc(a)] | s.rom[pc(a)+1] << 8
    def list(s, a):
        """[(destination, asset, flag)] and remember where each asset is pointed at."""
        o = pc(a); wide = s.rom[o]; o += 2; out = []
        while s.rom[o] != 0xFF or (wide and s.rom[o+1] != 0xFF):
            d = int.from_bytes(s.rom[o:o+2+wide], "little"); o += 2+wide
            p = int.from_bytes(s.rom[o:o+3], "little")
            if o not in s.where[p & ~ALT]: s.where[p & ~ALT].append(o)
            o += 3; out.append((d, p & ~ALT, p & ALT))
        return out
    def table(s, t, n): return s.list(0x820000 | s.word(t+2*n))
    def data(s, a):
        if a in s.new: return s.new[a]
        d, n, f = unpack(s.rom, a); s.old[a] = (n, f); return d
    def put(s, a, d): s.data(a); s.new[a] = bytes(d)
    def write(s, o, d):
        s.rom[o:o+len(d)] = d; s.touched.update(range(o, o+len(d)))

def decode(b):
    b = np.frombuffer(bytes(b), np.uint8).reshape(-1, 2, 8, 2); t = np.zeros((len(b), 8, 8), np.uint8)
    for p in range(4): t |= np.unpackbits(b[:, p//2, :, p % 2][..., None], axis=2) << p
    return t
def encode(t):
    o = np.zeros((2, 8, 2), np.uint8)
    for p in range(4): o[p//2, :, p % 2] = np.packbits(t >> p & 1, axis=1)[:, 0]
    return o.tobytes()
def flip(t, e):
    if e & 0x4000: t = t[..., ::-1]
    return t[..., ::-1, :] if e & 0x8000 else t

class Scene:
    """A map made of 32x32 blocks, with its tiles."""
    def __init__(s, r, maps, tiles, cols):
        s.r = r; w = s.w = bytearray(0x10000); v = bytearray(0x10000); s.src = {}; s.maps = maps
        for d, a, alt in maps:
            q = r.data(a); d &= 0xFFFF
            if alt: w[d:d+2*len(q):2] = q
            else: w[d:d+len(q)] = q
        for d, a in tiles:
            q = r.data(a); v[2*d:2*d+len(q)] = q
            for i in range(len(q)//32): s.src[(d-0x2000)//16+i] = (a, i)
        s.tiles = decode(v[0x4000:0xC000]); s.cols = cols
        s.rows = len(r.data(next(a for d, a, _ in maps if d == 0x7FD000)))//64//cols
        s.layer = [s.cells(0xD000, 0x8000), s.cells(0xE000, 0xA000)]
    def at(s, base, by, bx): return base+(by//8*s.cols+bx//8)*64+by % 8*8+bx % 8
    def block(s, base, i): return np.frombuffer(bytes(s.w[base+i*32:base+i*32+32]), "<u2").reshape(4, 4)
    def cells(s, base, blocks):
        m = np.zeros((s.rows*32, s.cols*32), int); 
        for by in range(s.rows*8):
            for bx in range(s.cols*8): m[by*4:by*4+4, bx*4:bx*4+4] = s.block(blocks, s.w[s.at(base, by, bx)])
        return m
    def pixels(s, l):
        """Colour numbers (palette*16 + index)."""
        m = s.layer[l]; q = s.tiles[m & 1023]; h = (m & 0x4000 > 0)[..., None, None]; f = (m & 0x8000 > 0)[..., None, None]
        q = np.where(h, q[..., ::-1], q); q = np.where(f, q[..., ::-1, :], q)+((m >> 10 & 7)*16)[..., None, None]
        return q.transpose(0, 2, 1, 3).reshape(m.shape[0]*8, m.shape[1]*8)

def repaint(pixels, level, shades, colour):
    """-> {cell: 8x8 tile}. level: -1 keep, -2 clear, 0..3 = black..white."""
    H, W = level.shape; out = {}
    for y, x in zip(*np.where((level != -1).reshape(H//8, 8, W//8, 8).any((1, 3)))):
        z = np.s_[y*8:y*8+8, x*8:x*8+8]; l, p = level[z], pixels[z]
        t = np.array([0 if c % 16 == 0 else colour[c] for c in p.ravel().tolist()], np.uint8).reshape(8, 8)
        out[y, x] = np.where(l >= 0, np.array(shades, np.uint8)[np.maximum(l, 0)], np.where(l == -2, 0, t)).astype(np.uint8)
    return out

def dedupe(cells, limit, shades):
    """Share equal and mirrored tiles; when there are too many, also share the most alike ones."""
    lv = np.full(16, 99.); lv[list(shades)] = np.arange(len(shades)); lv[0] = 9
    worst = 0; uniq, where = [], {}; index = {}; count = defaultdict(int)
    for k in sorted(cells):
        for e in (0, 0x4000, 0x8000, 0xC000):
            if (i := index.get(flip(cells[k], e).tobytes())) is not None: break
        else: e = 0; i = index[cells[k].tobytes()] = len(uniq); uniq.append(cells[k])
        where[k] = (i, e); count[i] += 1
    n = len(uniq); same = {i: (i, 0) for i in range(n)}; left = n
    if n > limit:
        V = np.stack([lv[t] for t in uniq]); pairs = []
        for e in (0, 0x4000, 0x8000, 0xC000):
            D = np.minimum(np.abs(V[:, None]-flip(V, e)[None]), 6).sum((2, 3))
            pairs += [(D[i, j]*min(count[i], count[j])**.25, i, j, e) for i in range(n) for j in range(n) if i != j and count[i] <= count[j]]
        pairs.sort(); fixed = set()
        for d, i, j, e in pairs:
            if left <= limit: break
            if same[i][0] != i or same[j][0] != j or i in fixed: continue
            same[i] = (j, e); fixed.add(j); left -= 1; worst = d
    keep = sorted({same[i][0] for i in range(n)}); no = {i: k for k, i in enumerate(keep)}
    return [uniq[i] for i in keep], {k: (no[same[i][0]], e ^ same[i][1]) for k, (i, e) in where.items()}, worst

def stadium(r, n):
    tiles = [(d, a) for d, a, _ in r.table(TILES, n)]+[(0x2C00, a) for _, a, _ in r.table(STREAM, n)]
    s = Scene(r, r.table(MAPS, n), tiles, r.word(COLUMNS+2*n)//64); s.n = n; s.loads = tiles
    a, b = s.pixels(0), s.pixels(1); top = np.zeros_like(a); top[:-16, :-16] = np.where(a % 16, a, 0)[16:, 16:]
    lv, end = paint.paint(n, top, b); level = np.full_like(lv, -1); level[16:, 16:] = lv[:-16, :-16]    # layer 1 sits 16 pixels up and left
    s.end = {(y//8+2, x//8+2) for y, x in zip(*np.where(end))}
    s.pal = 1; s.shades = (1, 5, 8, 10)                 # these are black to white in every stadium's palette 1
    s.new = repaint(a, level, s.shades, COLOURS[n])
    left = s.layer[0].copy()
    for k in s.new: left[k] = -1
    s.used = {t & 1023 for t in np.unique(left[left >= 0]).tolist()} | {t & 1023 for t in np.unique(s.layer[1]).tolist()}
    s.was = {t & 1023 for l in s.layer for t in np.unique(l).tolist()}
    lv = np.full((32, 256), -1)
    for x in (8, 136): paint.face(lv, (x, 8), (1, 0), (0, 1), 112, 24, (56,), 16, np.full(lv.shape, True))
    s.toss = {(y, x): np.array((7, 7, 1, 1), np.uint8)[lv[y*8:y*8+8, x*8:x*8+8]] for y, x in zip(*np.where(lv[::8, ::8] >= 0))}
    return s

def assign_tiles(r, scenes, others):
    """Choose which old advertisement tiles each stadium writes its new ones over."""
    users = defaultdict(list); shown = {}
    for s in scenes+others:
        for t, p in s.src.items(): shown[s.n, p] = t
        for d, a in s.loads:
            for i in range(len(r.data(a))//32): users[a, i].append((s, (d-0x2000)//16+i))
    fixed = GENERIC | {a for _, a, _ in r.list(PEN_COMMON)}; free = set()
    for p, u in users.items():
        if p[0] not in fixed and all(s.src[t] != p or t not in s.used and not (s.n < 8 and t >= 512 and t in CROWD) for s, t in u) and any(s.src[t] == p and t in s.was for s, t in u): free.add(p)
    for s in scenes: s.free = sorted((p for p in free if (s.n, p) in shown and shown[s.n, p] in s.was), key=lambda p: (len({q.n % 100 for q, _ in users[p]}), shown[s.n, p]))
    taken = set(); art = {}
    for s in sorted(scenes, key=lambda s: len(s.free)):         # tightest first
        # The GOOL caption is drawn over tiles C0-FF, so boards behind the goals must not use those.
        slots = [p for p in s.free if p not in taken]; safe = [p for p in slots if shown[s.n, p] not in range(0xC0, 0x100)]
        # The coin-toss scene loads its own tiles over most others, but not over those.
        under = [p for p in slots if p not in safe]
        toss, s.toss_where, _ = dedupe(s.toss, len(under), (7, 1)); board = under[:len(toss)]
        behind, touch = ({k: t for k, t in s.new.items() if (k in s.end) == e} for e in (True, False)); best = None
        need = [len(dedupe(c, 999, s.shades)[0]) for c in (behind, touch)]; room = len(slots)-len(toss)
        # too few tiles for both groups: share them out so that the worst merged tile is as close as possible
        for k in range(min(need[0], len(safe)), 19, -1):
            a, b = dedupe(behind, k, s.shades), dedupe(touch, room-k, s.shades); worst = max(a[2], b[2])
            if best is None or worst < best[0]: best = worst, a, b
            if best[0] == 0 or b[2] == 0: break
        worst, (ends, where, _), (more, s.where, _) = best
        rest = [p for p in slots if p not in board and p not in safe[:len(ends)]]
        rest.sort(key=lambda p: p in safe); slots = safe[:len(ends)]+rest[:len(more)]+board
        uniq = ends+more+toss; s.toss_where = {k: (i+len(ends+more), e) for k, (i, e) in s.toss_where.items()}
        s.where = {k: (i+len(ends), e) for k, (i, e) in s.where.items()} | where
        if worst: print(f"    needs {sum(need)}, has {room}: similar tiles merged, worst difference {worst:.0f}")
        assert len(slots) == len(uniq); taken |= set(slots)
        s.slot = [shown[s.n, p] for p in slots]
        s.blank = [not t.any() for t in uniq]
        for p, t in zip(slots, uniq): art[p] = encode(t)
        print(f"  stadium {s.n}: {len(uniq)} tiles, {len(s.free)} free")
    for p in free: art.setdefault(p, bytes(32))
    done = defaultdict(dict)
    for (a, i), t in art.items(): done[a][i] = t
    for a, l in done.items():
        d = bytearray(r.data(a))
        for i, t in l.items(): d[i*32:i*32+32] = t
        r.put(a, d)

def store_map(r, s):
    """Blocks and map of layer 1."""
    lists = {(d, alt): a for d, a, alt in s.maps}; lo, hi, mp = lists[0x7F8000, ALT], lists[0x7F8001, ALT], lists[0x7FD000, 0]
    L, H, M = bytearray(r.data(lo)), bytearray(r.data(hi)), bytearray(r.data(mp)); count = len(L)//16
    pos = sorted({(y//4, x//4) for y, x in s.where}); at = lambda b: s.at(0, *b); change = set(map(at, pos))
    used = {M[i] for i in range(len(M)) if i not in change}; before = set(M)
    room = [i for i in range(85, count) if i not in used]                 # below 85: also used by the goals and the pre-match scene
    room.sort(key=lambda i: (i not in before, i)); seen = {}; s.changed = change
    for b in pos:
        e = s.layer[0][b[0]*4:b[0]*4+4, b[1]*4:b[1]*4+4].copy()
        for y in range(4):
            for x in range(4):
                if (w := s.where.get((b[0]*4+y, b[1]*4+x))): e[y, x] = (0 if s.blank[w[0]] else s.slot[w[0]] | s.pal << 10 | w[1])
        k = tuple(e.ravel().tolist())
        if k not in seen:
            same = [i for i in used if i < count and tuple(L[i*16+q] | H[i*16+q] << 8 for q in range(16)) == k]
            i = seen[k] = same[0] if same else room[sum(v in room for v in seen.values())]
            for q, v in enumerate(k): L[i*16+q], H[i*16+q] = v & 255, v >> 8
        M[at(b)] = seen[k]
    for i in room:
        if i in before and i not in seen.values(): L[i*16:i*16+16] = H[i*16:i*16+16] = bytes(16)
    r.put(lo, L); r.put(hi, H); r.put(mp, M)
    print(f"  stadium {s.n}: {len(seen)} new blocks, room for {len(room)}")

def toss(r, s):
    """Blocks of the coin-toss scene: every stadium gets the same two boards (layout of stadium 0)."""
    lo, hi = (bytearray(r.data(a)) for d, a, _ in sorted(r.table(TOSS_BLOCKS, 0)))
    for (y, x), (i, e) in s.toss_where.items():
        k = x//4*16+y*4+x % 4; v = s.slot[i] | 4 << 10 | e; lo[k], hi[k] = v & 255, v >> 8
    return [(bytes(q), a, o) for q, (o, a) in zip((lo, hi), toss_pointers(r, s.n))]

def toss_pointers(r, n):
    """[(place of the pointer, asset)] for the low and high bytes."""
    o = pc(0x820000 | r.word(TOSS_BLOCKS+2*n))+2; out = []
    for i in range(2): out.append((o+3, int.from_bytes(r.rom[o+3:o+6], "little") & ~ALT)); o += 6
    return out

def penalties(r):
    """The shoot-out has its own map; every stadium only changes the boards, so all of them can share one version."""
    base = r.list(PEN_MAP); common = r.list(PEN_COMMON); scenes = []; packs = []
    shade = lambda c: 0 if c % 16 == 0 else 3 if c % 16 >= 5 else 1 if c % 16 == 1 else 2
    for n in range(8):
        tiles = [(d, a) for l in (r.table(PRE_MATCH, n), common, r.table(PEN_TILES, n)) for d, a, _ in l]
        s = Scene(r, base+r.table(PEN_BLOCKS, n), tiles, 5); s.n = 100+n; s.loads = tiles; s.new = [None, None]
        for l, off, boards in ((1, 0, [(x, 112, 56) for x in range(200, 1080, 128)]), (0, 16, [(244, 125, 60), (372, 125, 60), (752, 125, 64), (880, 125, 64)])):
            a = s.pixels(l); lv = np.full(a.shape, -1)
            for x, w, c in boards: paint.face(lv, (x+off, 552+off), (1, 0), (0, 1), w, 24, (c,), 14.4, a % 16 > 0 if l == 0 else np.broadcast_to(np.arange(a.shape[1])//256 % 4 > 0, a.shape))
            s.new[l] = repaint(a, lv, (3, 3, 2, 1), [shade(c) for c in range(128)])
        keep = set()
        for l in (0, 1):
            m = s.layer[l].copy()
            for k in s.new[l]: m[k] = -1
            keep |= {t & 1023 for t in np.unique(m[m >= 0]).tolist()}
        s.used = keep; s.was = {t & 1023 for l in s.layer for t in np.unique(l).tolist()}; scenes.append(s)
    cells = [{(l, *k): t for l in (0, 1) for k, t in s.new[l].items()} for s in scenes]
    uniq, where, _ = dedupe({(n, *k): t for n, c in enumerate(cells) for k, t in c.items()}, 999, (3, 2, 1))
    first = next(t for t in range(0xC0, 0x3C0) if all(not s.used & set(range(t, t+len(uniq))) and all(t+i in s.src or t+i < 0x100 for i in range(len(uniq))) for s in scenes))
    print(f"  penalties: {len(uniq)} tiles at {first:X}")
    for n, s in enumerate(scenes):
        out = {}
        for d, a, alt in r.table(PEN_BLOCKS, n): out[d] = (a, bytearray(r.data(a)))
        for l, mp, bl in ((0, 0xD000, 0x8000), (1, 0xE000, 0xA000)):
            for k in s.new[l]:
                i, e = where[n, l, *k]; v = 0 if not uniq[i].any() else first+i | e
                b = 0x7F0000+bl+s.w[s.at(mp, k[0]//4, k[1]//4)]*32+(k[0] % 4*4+k[1] % 4)*2
                for z in (0, 1):
                    d = next(d for d in out if d & 1 == z and d <= b+z < d+2*len(out[d][1])); out[d][1][(b+z-d)//2] = v >> 8*z & 255
        packs.append(out)
    return scenes, b"".join(map(encode, uniq)), first, packs

def apply(rom):
    """Repaint everything in a ROM (bytearray). Returns the offsets written."""
    r = Rom(rom)
    if rom[pc(PEN_HOOK)-1:pc(PEN_HOOK)+2] != b"\xA2"+(PEN_COMMON & 0xFFFF).to_bytes(2, "little"): raise SystemExit("ad_boards: unexpected code")
    pens, art, first, packs = penalties(r)
    for n in range(8): r.write(pc(TOSS_COLOURS+34*n+14), b"\x21\x04")      # near black
    for i, c in GREYS[1].items(): r.write(pc(GREYS[0])+2*i, c.to_bytes(2, "little"))
    scenes = [stadium(r, n) for n in range(8)]
    assign_tiles(r, scenes, pens)
    for s in scenes: store_map(r, s)
    boards = [t for s in scenes for t in toss(r, s)]
    # what to store: (packed data, where it is pointed at, old address or None)
    store = [(pack(d, r.old[a][1]), r.where[a], a) for a, d in r.new.items() if d != unpack(rom, a)[0]]
    room = [[a, a+r.old[a][0]] for _, _, a in store]+[[a, a+n] for a, n in SPARE]
    for a, n in SPARE:
        if set(rom[pc(a):pc(a)+n]) != {0xFF}: raise SystemExit(f"ad_boards: no free space at ${a:06X}")
    shared = defaultdict(list)
    for p in packs:
        for d, (a, new) in p.items():
            if bytes(new) != r.data(a): shared[bytes(new)] += r.where[a]; room.append([a, a+r.old[a][0]])
    store += [(pack(d), sorted(set(w)), None) for d, w in shared.items()]
    for d, _, o in boards: store.append((pack(d), [o], None))       # the old ones stay: the shoot-out loads them too
    items = [b"\0\0"]+[d.to_bytes(2, "little")+a.to_bytes(3, "little") for d, a, _ in r.list(PEN_COMMON)]+[(0x2000+first*16).to_bytes(2, "little")]
    pen = b"".join(items); store.append((pack(art, 1), [pc(PEN_LIST)+len(pen)], None)); pen += bytes(3)+b"\xFF"
    if set(rom[pc(PEN_LIST):pc(PEN_LIST)+len(pen)]) != {0xFF}: raise SystemExit("ad_boards: no room for the penalty list")
    r.write(pc(PEN_LIST), pen); r.write(pc(PEN_HOOK), (PEN_LIST & 0xFFFF).to_bytes(2, "little"))
    merged = []
    for a, b in sorted(map(list, {tuple(x) for x in room})):
        if merged and merged[-1][1] >= a and merged[-1][0] >> 16 == a >> 16: merged[-1][1] = max(b, merged[-1][1])
        else: merged.append([a, b])
    for a, b in merged:                                         # blank the old data
        if rom[pc(a):pc(a)+b-a] != b"\xFF"*(b-a): r.write(pc(a), b"\xFF"*(b-a))
    size = sum(b-a for a, b in merged)
    for d, where, old in sorted(store, key=lambda x: -len(x[0])):
        fit = [m for m in merged if m[1]-m[0] >= len(d)]
        if not fit: raise SystemExit(f"ad_boards: out of room for {len(d)} bytes")
        m = min(fit, key=lambda m: (old is None or m[0] >> 16 != old >> 16, m[1]-m[0])); a = m[0]; m[0] += len(d)
        r.write(pc(a), d)
        for w in where: r.write(w, (a & 0xFFFF).to_bytes(2, "little")+bytes([a >> 16 | rom[w+2] & 0x40]))
    print(f"  {sum(len(d) for d, _, _ in store)} bytes stored, {size} available")
    return r.touched

if __name__ == "__main__":
    b = bytearray(Path(sys.argv[1]).read_bytes()); apply(b); Path(sys.argv[2]).write_bytes(b)
