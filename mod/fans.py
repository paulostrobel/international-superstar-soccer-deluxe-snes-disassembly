"""The home side's supporters in its own colours: the scene before every match and the celebrations.

The game has fan colours for its 36 national teams only. This replaces the two routines that load them
with ones that read a complete set of colours per club. Needs the 4 MB ROM of the club version."""
from clubs_look import W, K, R, G, B, Y, N, DG, SK, GR
from women_look import ORDER
AT = 0xC18000                                       # in the empty second half of the ROM
SHIRTS, FLAGS = 0xA4BFF5, 0xA4BFC7                  # the game's two routines
MIRROR = 0x7E2C00                                   # palettes waiting to be shown
OL, BLOND, BROWN, DARK = "F0B010", "E0B060", "6A3818", "301818"
# club slot: colours of the supporters, the first one most common
CLUBS = {
    0: (B, W), 1: (DG, W, G), 2: (K, W, W), 3: (G, W), 4: (R, W, N), 5: (K, W, W), 6: (SK, K, W), 7: (G, W), 8: (R, K, W), 9: (N, W),
    10: (K, W, W), 11: (R, K), 12: (GR, G, W), 13: (R, W), 14: (W, K), 15: (R, W, K), 16: (R, K), 17: (G, W), 18: (Y, K, W), 19: (B, R, W),
    20: (R, K, OL), 21: (K, W, W), 22: (K, W, W), 23: (Y, G), 24: (G, W), 25: (K, W, W), 26: (B, R, W), 27: (R, W), 28: (Y, K), 29: (R, K, W),
    30: (R, W), 31: (Y, K, W), 32: (K, W, W), 33: (R, W, K), 34: (K, W, W), 35: (Y, G), 36: (R, W), 37: (B, W), 38: (SK, W, B), 39: (G, K, W),
    40: (Y, G, B), 41: (W, B, G)}
WOMEN = {"Ferroviaria": (GR, W), "Mixto": (K, W, W)}   # the others share the men's club
SKIN = (("FFC594", "F6A452", "C56A39"), ("C87848", "904820", "482810"))     # two kinds of fan in every crowd
HAIR = (BROWN, DARK)

def rgb(h): return [int(h[i:i+2], 16) for i in (0, 2, 4)]
def word(c): return sum(min(31, max(0, round(v*31/255))) << 5*i for i, v in enumerate(c)).to_bytes(2, "little")
def mix(a, b, t): return [x+(y-x)*t for x, y in zip(a, b)]
def shades(h):
    """Light, middle and dark of a shirt."""
    if h == W: return [rgb(x) for x in ("F6F6F6", "BDB4BD", "837383")]
    if h == K: return [rgb(x) for x in ("5A5A5A", "323232", "141414")]
    c = rgb(h); return [mix(c, (255, 255, 255), .12), mix(c, (0, 0, 0), .2), mix(c, (0, 0, 0), .5)]
def flag(h, accent):
    a, b = {W: ("FFFFFF", "73627B"), K: ("686868", "080808")}.get(h, (None, None))
    a, b = (rgb(a), rgb(b)) if a else (mix(rgb(h), (255, 255, 255), .2), mix(rgb(h), (0, 0, 0), .55))
    return [rgb("41A45A"), rgb(accent)]+[mix(a, b, i/12) for i in range(13)]+[rgb("FFA431")]

def colours(c):
    """(palette entry, colour) of one club: the shirts part and the flags part."""
    a, b = c[0], c[1]; third = c[2] if len(c) > 2 else a
    shirts = []
    for at, h in zip((0x54, 0x5A, 0x64, 0x6A), (b, a, a, third)): shirts += [(at+i, s) for i, s in enumerate(shades(h))]
    for i in (0, 1): shirts += [(0x59+i*16, rgb(HAIR[i]))]+[(0x51+i*16+k, rgb(s)) for k, s in enumerate(SKIN[i])]
    far = shades(a); dark = shades(b)[2] if b == K else far[2]
    if a == W: far, dark = shades(W), shades(b)[1]
    flags = [(0x1A, far[1] if a == W else far[0]), (0x1B, dark)]
    for i, (h, o) in enumerate(((a, b), (b, a))): flags += [(0xC0+i*16+k, s) for k, s in enumerate(flag(h, o))]
    return shirts, flags

def add(rom, M):
    if len(rom) == 0x200000: rom += bytes(0x200000)
    rows = [CLUBS[k] for k in range(42)]+[CLUBS[40]]+[WOMEN.get(c, CLUBS[m]) for c, m in ORDER]
    at = AT; le = lambda v, n: v.to_bytes(n, "little")
    for part, hook, old in ((0, SHIRTS, "8bada00dc948009003"), (1, FLAGS, "8bada00dc94800b01f")):
        lists = [colours(c)[part] for c in rows]; n = len(lists[0]); size = 26+n*8+1
        table = at+size; data = table+2*len(rows)
        code = bytes.fromhex("AFA00D7E C97A00 9003 A95000 AA BF")+le(table, 3)+b"\xAA"      # slot (unknown teams: Serie A), then its row
        for k, (entry, _) in enumerate(lists[0]): code += b"\xBF"+le(data+k*2, 3)+b"\x8F"+le(MIRROR+entry*2, 3)
        code += b"\x6B"; code = code.ljust(size, b"\0")
        d = code+b"".join(le(k*n*2, 2) for k in range(len(rows)))+b"".join(word(c) for l in lists for _, c in l)
        o = M.pc(at)
        if any(rom[o:o+len(d)]): raise SystemExit("fans: no free space")
        rom[o:o+len(d)] = d; h = M.pc(hook)
        if rom[h:h+9] != bytes.fromhex(old): raise SystemExit("fans: unexpected ROM contents")
        rom[h:h+4] = b"\x5C"+le(at, 3); at += len(d)
    if at > 0xC20000: raise SystemExit("fans: data too large")
