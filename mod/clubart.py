"""Club titles, labels, badges and kits for the menus of the Futebol Brasileiro 96 hack."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent/"boards"))
import konami as Z
from clubs_look import CLUBS, GROUPS, TRIM
from women_look import BADGES as MORE
EXTRA_TITLES = {}                       # titles of clubs that have only a women's team -> pointer, set by art()
FONT = 0xAAC6F4
TITLES, TITLE_PTR = 0xAFDB80, 0x82F59A
LABEL_LIST, BADGE_PTR, BADGE_PAL, BADGE_BANK = 0x828F23, 0x81E730, 0x81E7D8, 0x860000
BADGE_LISTS = (0x80FB65, 0x82FB65)
LABEL_MATCH = 0x81E6C1                  # second list of the labels, used when a match loads
KIT_GROUP = 0x82842E                    # one colour-group byte per club
MERGE = {12: (3, 1), 20: (0, 2), 40: (2, 1), 41: (2, 1)}       # badge colours given up: club -> (colour, drawn as)
LETTERS = "ABCDEFGHIJLMNOPRSTUVXZ."

# ---- pixels
def tile(px): # 8x8 list of rows -> 4 planes
    return bytes(sum(((px[y][x] >> p & 1) << (7-x)) for x in range(8)) for q in (0, 2) for y in range(8) for p in (q, q+1))
def untile(d): return [[sum((d[y*2+(p & 1)+(p >> 1)*16] >> (7-x) & 1) << p for p in range(4)) for x in range(8)] for y in range(8)]
def tile2(px): return bytes(sum(((px[y][x] >> p & 1) << (7-x)) for x in range(8)) for y in range(8) for p in (0, 1))

SMALL = {k: v.split() for k, v in {
"A": "010 101 111 101 101", "B": "110 101 110 101 110", "C": "111 100 100 100 111", "D": "110 101 101 101 110", "E": "111 100 110 100 111",
"F": "111 100 110 100 100", "G": "111 100 101 101 111", "H": "101 101 111 101 101", "I": "111 010 010 010 111", "J": "001 001 001 101 111",
"L": "100 100 100 100 111", "M": "101 111 111 101 101", "N": "111 101 101 101 101", "O": "111 101 101 101 111", "P": "111 101 111 100 100",
"R": "110 101 110 101 101", "S": "111 100 111 001 111", "T": "111 010 010 010 010", "U": "101 101 101 101 111", "V": "101 101 101 101 010",
"X": "101 101 010 101 101", "Z": "111 001 010 100 111", ".": "000 000 000 000 010", " ": "000 000 000 000 000"}.items()}

def label(text):
    """64 x 8 dots of small white letters with a dark edge, as four 2-colour-plane tiles"""
    w = len(text)*4-1; x0 = (32-w)//2; px = [[0]*32 for _ in range(8)]
    ink = {(x0+i*4+x, 1+y) for i, c in enumerate(text) for y in range(5) for x in range(3) if SMALL[c][y][x] == "1"}
    for x, y in ink:
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if 0 <= x+a < 32: px[y+b][x+a] = 3
    for x, y in ink: px[y][x] = 1
    return b"".join(tile2([r[i*8:i*8+8] for r in px]) for i in range(4))

# ---- badges: 24 x 16 dots, colours 12-15
SHIELD = [(4, 19)]*8+[(5, 18), (5, 18), (6, 17), (7, 16), (8, 15), (10, 13)]
ROUND = [(9, 14), (7, 16), (6, 17), (5, 18), (5, 18), (4, 19), (4, 19), (4, 19), (4, 19), (5, 18), (5, 18), (6, 17), (7, 16), (9, 14)]
CUP = [(5, 18)]*3+[(6, 17)]*3+[(7, 16)]*2+[(8, 15), (9, 14), (11, 12), (11, 12), (9, 14), (8, 15)]
def badge(shape, text, style, _):
    span = {"shield": SHIELD, "round": ROUND, "cup": CUP}[shape]; px = [[12]*24 for _ in range(16)]
    for y, (a, b) in enumerate(span, 1):
        for x in range(a, b+1):
            up = span[y-2] if y > 1 else (99, 0); dn = span[y] if y < len(span) else (99, 0)
            edge = x in (a, b) or not up[0] <= x <= up[1] or not dn[0] <= x <= dn[1]
            c = 13
            if not edge:
                if style == "ring": c = 14 
                elif style == "bars": c = 13 if (x-a) % 4 < 2 else 14
                elif style == "stripes": c = 13 if (x+y) % 6 < 3 else 14
                elif style == "sash": c = 14 if 0 <= x+y-13 < 5 else 13
                elif style == "band": c = 14 if y < 4 or y > 9 else 13
                elif style == "top": c = 14 if y < 4 else 13
                elif style == "half": c = 13 if x < 12 else 14
            elif style in ("top", "plain") and shape == "cup": c = 14
            px[y][x] = c
    if text:
        w = len(text)*4-1; x0 = 12-(w+1)//2; y0 = {"cup": 2, "round": 5}.get(shape, 5)
        if style == "bars" or style == "half":                       # plain strip behind the letters
            for y in range(y0-1, y0+6):
                for x in range(max(5, x0-1), min(19, x0+w+1)): px[y][x] = 13 if style == "bars" and _[1] != _[3] and _[3] == "FFFFFF" else 12
        for i, ch in enumerate(text):
            for y in range(5):
                for x in range(3):
                    if SMALL[ch][y][x] == "1": px[y0+y][x0+i*4+x] = 15
    return px

def three_colours(px, cols, merge):
    """Free colour 12: during a match the game paints it with the shirt-number colour."""
    if merge: cols = [cols[merge[1]] if i == merge[0] else c for i, c in enumerate(cols)]
    used = {c for r in px for c in r if c >= 12}; keep = []
    for i in (1, 2, 3, 0):
        if 12+i in used and cols[i] not in keep: keep.append(cols[i])
    if len(keep) > 3: raise SystemExit(f"clubs: a badge needs {len(keep)} colours, 3 fit")
    keep += [0]*(3-len(keep))
    return [[13+keep.index(cols[c-12]) if c >= 12 else c for c in r] for r in px], [0x4210]+keep

def c15(h): return sum(int(h[i:i+2], 16)*31//255 << (5*(i//2)) for i in (0, 2, 4))

# ---- titles
def pick_pairs(names, room):
    def cost(n, P):
        b = [0]*(len(n)+1)
        for i in range(len(n)-1, -1, -1):
            b[i] = b[i+1]+(0 if n[i] == " " else 2)
            if n[i:i+2] in P: b[i] = min(b[i], b[i+2]+1)
        return b[0]
    total = lambda P: sum(cost(n, P) for n in names)
    C = sorted({n[i:i+2] for n in names for i in range(len(n)-1) if " " not in n[i:i+2]}); P = []
    for _ in range(room): P.append(min((c for c in C if c not in P), key=lambda c: total(P+[c])))
    better = True
    while better:
        better = False
        for a in list(P):
            for c in C:
                if c not in P and total([x for x in P if x != a]+[c]) < total(P): P = [x for x in P if x != a]+[c]; better = True; break
            if better: break
    return P
def layout(name, cell, pair, gap=7):
    """[(big, x, y, tile)] in the 72-dot title bar, with as few sprites as possible"""
    n = len(name); best = [0]*(n+1); step = [1]*n
    for i in range(n-1, -1, -1):
        best[i] = best[i+1]+(0 if name[i] == " " else 2)
        if name[i:i+2] in pair and best[i+2]+1 < best[i]: best[i] = best[i+2]+1; step[i] = 2
    w = sum(4 if c == " " else gap for c in name)+1; x = 8+(72-w)//2 if w <= 72 else 80-w; o = []; i = 0
    while i < n:
        if step[i] == 2: o.append((1, x+4, 8, pair[name[i:i+2]])); x += 2*gap
        elif name[i] == " ": x += 4
        else: t = cell[name[i]]; o += [(0, x, 4, t), (0, x, 12, t+16)]; x += gap
        i += step[i]
    return o

def smallest(d): return min(Z.pack(d), Z.pack(d, 1), key=len)

def art(rom, M):
    pc = M.pc                                    # packed files must stay in banks 80-BF: the loader uses bank bit 6 as a flag
    def put(a, d, room, what):
        if len(d) > room: raise SystemExit(f"clubs: {what} needs {len(d)} bytes, {room} fit")
        rom[pc(a):pc(a)+len(d)] = d
    def ptr24(a, v): rom[pc(a):pc(a)+3] = v.to_bytes(3, "little")
    def w16(a): return int.from_bytes(rom[pc(a):pc(a)+2], "little")
    # letters: 22 single cells, then as many two-letter blocks as fit
    old = Z.unpack(rom, FONT)[0]; names = [CLUBS[t][0] for t in range(42)]+[m[0] for m in MORE.values()]
    T = lambda i: untile(old[(i-0x80)*32:(i-0x80)*32+32])
    glyph = {}
    for c in LETTERS:
        i = 0x80+"ABCDEFGHIJKLMNOP".index(c) if c != "." and c <= "P" else 0xA0+"QRSTUVWXYZ.".index(c)
        glyph[c] = T(i)+T(i+16)
    cells = [0x80+i for i in range(16)]+[0xA0+i for i in range(16)]
    cell = {c: cells[i] for i, c in enumerate(LETTERS)}
    spots = [0xA0+i for i in range((len(LETTERS)-15)//2*2, 16, 2)]+list(range(0xC0, 0xD0, 2))+list(range(0xE0, 0xEC, 2))
    pair = dict(zip(pick_pairs(names, len(spots)), spots))
    new = bytearray(old)
    def draw(t, px): new[(t-0x80)*32:(t-0x80)*32+32] = tile(px)
    for c, t in cell.items(): draw(t, glyph[c][:8]); draw(t+16, glyph[c][8:])
    for p, t in pair.items():
        px = [[0]*16 for _ in range(16)]
        for k, c in enumerate(p):
            for y in range(16):
                for x in range(8):
                    if glyph[c][y][x]: px[y][k*7+x] = glyph[c][y][x]
        for q in range(4): draw(t+(q & 1)+(q >> 1)*16, [r[(q & 1)*8:(q & 1)*8+8] for r in px[(q >> 1)*8:(q >> 1)*8+8]])
    put(FONT, smallest(bytes(new)), Z.unpack(rom, FONT)[1], "letters")
    sets = [layout(n, cell, pair) for n in names]; tot = sum(map(len, sets))
    if tot > 411: raise SystemExit(f"clubs: titles need {tot} sprites, 411 fit")
    y = 0x4F02
    for t, s in enumerate(sets):
        if t < 42: rom[pc(TITLE_PTR)+t*2:pc(TITLE_PTR)+t*2+2] = y.to_bytes(2, "little")
        else: EXTRA_TITLES[names[t]] = y
        y += 2*len(s)
    al = [s for q in sets for s in q]
    d = bytes([len(sets)])+tot.to_bytes(2, "little")+bytes(map(len, sets))+bytes(s[1] & 255 for s in al)+bytes(s[2] for s in al)+bytes(s[3] for s in al)+bytes(0x1A if s[0] else 0x0A for s in al)
    put(TITLES, Z.pack(d), Z.unpack(rom, TITLES)[1], "titles")
    # labels
    first, last = (int.from_bytes(rom[pc(LABEL_LIST+t*6+3):pc(LABEL_LIST+t*6+6)], "little") for t in (0, 41))
    end = last+Z.unpack(rom, last)[1]; y = first
    for t in range(42):
        x = smallest(label(CLUBS[t][1])); o = pc(LABEL_MATCH)+t*2
        assert rom[o:o+2] == rom[pc(LABEL_LIST+t*6+3):pc(LABEL_LIST+t*6+5)]
        put(y, x, end-y, "labels"); ptr24(LABEL_LIST+t*6+3, y); rom[o:o+2] = (y & 0xFFFF).to_bytes(2, "little"); y += len(x)
    # badges stay in their own bank: repack all of them together
    halves = [w16(BADGE_PTR+t*4+k*2) for t in range(42) for k in (0, 1)]; lo = min(halves); hi = max(halves)
    hi += Z.unpack(rom, BADGE_BANK | hi)[1]; data = []
    for t in range(42):
        b = CLUBS[t][2]; o = pc(0x890000 | w16(BADGE_PAL+t*2))+2
        if b: px = badge(*b); cols = [c15(h) for h in b[3]]
        else:
            raw = b"".join(Z.unpack(rom, BADGE_BANK | halves[t*2+k])[0] for k in (0, 1)); T6 = [untile(raw[i*32:i*32+32]) for i in range(6)]
            px = [sum((T6[(y >> 3)*3+i][y & 7] for i in range(3)), []) for y in range(16)]; cols = [w16(0x890000 | w16(BADGE_PAL+t*2)+2+i*2) for i in range(4)]
        px, cols = three_colours(px, cols, MERGE.get(t))
        for i, c in enumerate(cols): rom[o+i*2:o+i*2+2] = c.to_bytes(2, "little")
        for k in (0, 1): data.append(smallest(b"".join(tile([r[i*8:i*8+8] for r in px[k*8:k*8+8]]) for i in range(3))))
    if sum(map(len, data)) > hi-lo: raise SystemExit(f"clubs: badges need {sum(map(len, data))} bytes, {hi-lo} fit")
    y = lo
    for i, x in enumerate(data):
        rom[pc(BADGE_BANK | y):pc(BADGE_BANK | y)+len(x)] = x; rom[pc(BADGE_PTR)+i*2:pc(BADGE_PTR)+i*2+2] = y.to_bytes(2, "little")
        for a in BADGE_LISTS:                    # a second list, used when a whole menu page loads
            o = pc(a)+i*6; assert int.from_bytes(rom[o:o+2], "little") == halves[i]; rom[o:o+2] = y.to_bytes(2, "little")
        y += len(x)
    kits(rom, M)
    return dict(sprites=tot, badges=(sum(map(len, data)), hi-lo))

TRIMS = {"green": (0xD902, "008040"), "white": (0xD91A, "E8E8E8"), "red": (0xD932, "D01828"), "black": (0xD94A, "202020"), "blue": (0xD962, "2040C0"), "yellow": (0xD97A, "F0C020")}
def kits(rom, M):
    pc = M.pc; w16 = lambda a: int.from_bytes(rom[pc(a):pc(a)+2], "little")
    def put(a, first, cols):
        o = pc(0x890000 | a)+2+first*2
        for i, c in enumerate(cols): rom[o+i*2:o+i*2+2] = c.to_bytes(2, "little")
    for a, h in TRIMS.values(): put(a, 0, [c15(h)]*11)
    for t, c in TRIM.items(): rom[pc(0x82F9B3)+t*2:pc(0x82F9B3)+t*2+2] = TRIMS[c][0].to_bytes(2, "little")
    for i in range(7): rom[pc(0x87C54F)+i*2:pc(0x87C54F)+i*2+2] = (0xC55D).to_bytes(2, "little")   # every page: TIMES DO BRASIL
    if sorted(t for g in GROUPS.values() for t in g) != list(range(42)): raise SystemExit("clubs: every club needs one kit colour group")
    for i, g in enumerate(GROUPS.values()):
        for t in g: rom[pc(KIT_GROUP)+t] = i
    for t in range(42):
        home, away, gk = CLUBS[t][3:]; photo = w16(0x82FA5F+t*2)
        rom[pc(0x82837C)+t*2:pc(0x82837C)+t*2+2] = (0x8366).to_bytes(2, "little")
        rom[pc(0x8283D2)+t*2:pc(0x8283D2)+t*2+2] = b"\0\0"
        for j, (k, match, ph) in enumerate(((home, w16(0x82827A+t*2), photo), (away, w16(0x8282D0+t*2), photo+0x540))):
            shirt, shorts, socks = map(M.shades, k[:3])
            if len(k) > 4: shirt[1] = M.shades(k[4])[0]
            rom[pc(M.NUMBER_TABLE)+t*2+j] = M.NUMBERS[k[3]]
            put(match, 7, shirt[::-1]+shorts+[socks[0], socks[2]]); put(ph, 0, shirt+shorts+[socks[0], socks[2]])
        l, m, d = M.shades(gk); dd = d >> 1 & 0x3DEF
        put(w16(0x828326+t*2), 5, [dd, d, m, l]); put(photo+0xA80, 0, [l, m, d, dd])
