"""Women's Série A1 2026: 18 more teams on three more menu pages of the Futebol Brasileiro 96 hack (code in women/women.asm)."""
import csv, json
from pathlib import Path
import clubart, clubs, looks as player_looks
import konami as Z
from women_look import BADGES, KITS, ORDER, TITLE
H = Path(__file__).parent
FIRST, SPECIAL, TEAMS = 43, 42, 61                      # slot 42 (id $54) belongs to the game itself
TABLES_AT = 0x998978                                    # name, player, difference and label words, then the menu cells
ROOM = [(0xA2CECD, 1505), (0x9AEC08, 991), (0x9FDC66, 929)]   # unused space for the longer tables
NAMES_AT, PLAYER_ROOM = 0xA2B4C5, [(0xA7891B, 13), (0xA79247, 5)]
PALETTES_AT, BADGES_AT, LABEL_RAM, BADGE_RAM = 0x89FFAE, 0x86F6B9, 0x4000, 0x4080
BADGE_LIST, LAST_TEN, LAST_BADGES = 0x80FB62, 32, [0x4200+i*192 for i in range(8)]+[0x3E80, 0x3F40]
# every table with one entry per team: address -> bytes per team
TABLES = {0x878138: 2, 0x8BEF48: 2, 0x82F59A: 2, 0x81E6C1: 2, 0x81E730: 4, 0x81E7D8: 2, 0x82827A: 2, 0x8282D0: 2, 0x828326: 2, 0x82837C: 2, 0x8283D2: 2,
          0x82842E: 1, 0x828459: 2, 0x82F829: 2, 0x82F89D: 2, 0x82F95F: 2, 0x82F9B3: 2, 0x82FA5F: 2, 0x82F61C: 2, 0x82F8F1: 1, 0x82F91B: 1, 0x82FA07: 1, 0x82FA35: 1, 0x82FAB3: 1}
FORM, TITLES, LABEL, BADGE, BADGE_PAL, HOME, AWAY, PHOTO, GROUP, NUMBER, BADGE_POS = 0x8BEF48, 0x82F59A, 0x81E6C1, 0x81E730, 0x81E7D8, 0x82827A, 0x8282D0, 0x82FA5F, 0x82842E, 0x828459, 0x82F829
LIMITS = (0x85A5F3, 0x85A605, 0x85BEBE, 0x85BF1E, 0x85BFB7, 0x85D63F, 0x85D7D6, 0x85D814, 0x85DC64, 0x85E922, 0x85E96F, 0x85EAAD, 0x86E485, 0xA4D2B1)
AWAY_STEPS = (0x8BCFCC, 0x8BD024)
FIXTURES_AT = 0x8CDF6A                                  # 17 rounds of 9 matches for the women's cup; women.asm reaches it from the men's fixtures

def add(rom, M, own=None):
    pc = M.pc; w16 = lambda a: int.from_bytes(rom[pc(a):pc(a)+2], "little"); le = lambda v: (v & 0xFFFF).to_bytes(2, "little")
    def free(a, d):
        if set(rom[pc(a):pc(a)+len(d)]) - {255}: raise SystemExit("women: no free space at $%06X" % a)
        rom[pc(a):pc(a)+len(d)] = d
    # longer copies of the tables; each new team starts as a copy of the men's club it belongs to
    new, room = {}, [list(r) for r in ROOM]
    for a, n in sorted(TABLES.items(), key=lambda x: -x[1]):
        t = bytes(rom[pc(a):pc(a)+n*(SPECIAL+1)])+b"".join(bytes(rom[pc(a)+m*n:pc(a)+m*n+n]) for _, m in ORDER)
        need = len(t)*2 if a == HOME else len(t)
        if a == AWAY: free(new[HOME]+len(t), t); new[a] = new[HOME]+len(t); continue
        r = next(r for r in room if r[1] >= need); free(r[0], t); new[a] = r[0]; r[0] += need; r[1] -= need
    for a in AWAY_STEPS:                                # a match reads the away kits as "home kits + one table length", so they stay together
        if rom[pc(a):pc(a)+3] != b"\x69\x56\x00": raise SystemExit("women: unexpected program at $%06X" % a)
        rom[pc(a)+1] = TEAMS*2
    for a in TABLES:                                    # LDA.l table,x (and table+1,x) in the program
        hits = 0
        for d in (0, 1):
            old = b"\xBF"+(a+d).to_bytes(3, "little"); i = rom.find(old)
            while i >= 0: rom[i:i+4] = b"\xBF"+(new[a]+d).to_bytes(3, "little"); hits += 1; i = rom.find(old, i+1)
        if not hits: raise SystemExit("women: table $%06X is not used" % a)
    def entry(a, k, v, d=0): o = pc(new[a])+(FIRST+k)*TABLES[a]+d; rom[o:o+len(v)] = v
    for a, d in json.loads((H/"women"/"women.json").read_text()).items():
        o, d = pc(int(a, 16)), bytes.fromhex(d)
        rom[o:o+len(d)] = d
    for a in LIMITS:
        if rom[pc(a):pc(a)+3] != b"\xC9\x56\x00": raise SystemExit("women: unexpected program at $%06X" % a)
        rom[pc(a)+1] = TEAMS*2
    records = players(rom, M, entry, free, w16, le)
    looks(rom, M, entry, free, w16, le, new)
    if own: player_looks.women(rom, M, *own, new, records)

def players(rom, M, entry, free, w16, le):
    pc = M.pc; cs = M.charset(); rows = list(csv.DictReader(open(H/"women.csv", newline=""))); lineups = json.loads((H/"women_formations.json").read_text())
    men = json.loads((H/"club_formations.json").read_text()); slot = {}
    for r in csv.DictReader(open(H/"clubs.csv", newline="")): slot[r["club"]] = int(r["menu_slot"])-1
    team = {}
    for r in rows: team.setdefault(int(r["order"])-1, []).append(r)
    at = [a+i*140 for a, n in PLAYER_ROOM for i in range(n)]; names = b""; words = [[], [], []]
    for k in range(18):
        t = sorted(team[k], key=lambda r: int(r["slot"])); d = b""
        if t[0]["club"] != ORDER[k][0] or [int(r["slot"]) for r in t] != list(range(1, 21)) or sorted(int(r["number"]) for r in t) != list(range(1, 21)):
            raise SystemExit(f"women: {t[0]['club']} needs 20 players numbered 1-20, in menu order")
        for r in t:
            n = r["name"]; v = {s: int(r[s]) for s in M.STATS}
            if not 1 <= len(n) <= 8 or set(n)-set(cs): raise SystemExit(f"women: {n}: name needs 1-8 plain letters")
            names += bytes(cs[c] for c in (" "*((8-len(n))//2)+n).ljust(8)); b = bytearray(7); b[5] = int(r["number"])-1
            v.update(type=clubs.TYPE[r["pos"]], hair=int(r["hair"]), skin=int(r["skin"]))
            for s, y in v.items(): i, hi = M.POS[s]; b[i] |= y << 4 if hi else y
            d += bytes(b)
        free(at[k], d); words[0].append(NAMES_AT+k*160); words[1].append(at[k]); words[2].append(at[k]-0x8000-(FIRST+k)*140)
        like = next(c for c, f in men.items() if f == lineups[ORDER[k][0]]); entry(FORM, k, rom[pc(FORM)+slot[like]*2:pc(FORM)+slot[like]*2+2])
    free(NAMES_AT, names)
    labels = [LABEL_RAM+list(BADGES).index(c)*64 if c in BADGES else m*64 for c, m in ORDER]
    cells = bytes(rom[pc(0x81DA3F):pc(0x81DA3F)+42])+bytes((FIRST+k)*2 for k in range(18))
    free(TABLES_AT, b"".join(b"".join(map(le, w)) for w in (*words, labels))+cells+b"\xFF"+bytes(strengths(team, M.STATS))+bytes(m*2 for _, m in ORDER))
    free(FIXTURES_AT, fixtures())
    return at

def strengths(team, stats):
    """Hidden strength (60-170, the men's scale) of each club in matches the computer only calculates: mean rating of its first eleven."""
    m = [sum(int(r[s]) for r in team[k] if int(r["slot"]) <= 11 for s in stats) for k in range(18)]
    return [60+(v-min(m))*110//(max(m)-min(m)) for v in m]

def fixtures():
    """Everybody meets everybody once: 17 rounds, first and second team by turns."""
    d = b""
    for r in range(17):
        ring = [(r+i) % 17 for i in range(17)]; pairs = [(17, ring[0])]+[(ring[i], ring[17-i]) for i in range(1, 9)]
        for i, (a, b) in enumerate(pairs):
            if (i or r) % 2: a, b = b, a
            d += bytes(((FIRST+a)*2, (FIRST+b)*2))
    return d

def looks(rom, M, entry, free, w16, le, new):
    pc = M.pc; own = {c: k for k, (c, _) in enumerate(ORDER) if c in BADGES}
    # two clubs without a men's team in the game: title, label, badge
    last = 0x828F23+41*6; end = w16(last+3); y = (rom[pc(last+5)] << 16 | end); y += Z.unpack(rom, y)[1]; more = b""
    b = BADGES_AT; pal = PALETTES_AT
    for n, (c, k) in enumerate(own.items()):
        title, lab, badge = BADGES[c]; d = clubart.smallest(clubart.label(lab)); rom[pc(y):pc(y)+len(d)] = d
        entry(LABEL, k, le(y)); more += (0x7F0000+LABEL_RAM+n*64).to_bytes(3, "little")+y.to_bytes(3, "little"); y += len(d)
        px, cols = clubart.three_colours(clubart.badge(*badge), [clubart.c15(h) for h in badge[3]], None)
        cols = b"\x07\x00"+b"".join(map(le, cols)); known = (w16(BADGE_PAL+t*2) for t in range(SPECIAL))
        same = next((a for a in known if rom[pc(0x890000 | a):pc(0x890000 | a)+10] == cols), None)   # there is little room for palettes
        if same is None: free(pal, cols); same = pal; pal += 10
        entry(BADGE_PAL, k, le(same)); entry(BADGE_POS, k, le(BADGE_RAM+n*192))
        for h in (0, 1):
            d = clubart.smallest(b"".join(clubart.tile([r[i*8:i*8+8] for r in px[h*8:h*8+8]]) for i in range(3)))
            free(b, d); entry(BADGE, k, le(b), h*2); more += (0x7F0000+BADGE_RAM+n*192+h*96).to_bytes(3, "little")+b.to_bytes(3, "little"); b += len(d)
        entry(TITLES, k, le(clubart.EXTRA_TITLES[title]))
    # group tables and match previews overwrite the badges of the last ten men's slots in work RAM: unpack a second copy out of their way
    src = pc(BADGE_LIST)+LAST_TEN*12; copy = {}
    for m in range(LAST_TEN, SPECIAL):
        copy[m] = LAST_BADGES[m-LAST_TEN]
        for h in (0, 1): more += (0x7F0000+copy[m]+h*96).to_bytes(3, "little")+bytes(rom[src+3:src+6]); src += 6
        rom[pc(new[BADGE_POS])+m*2:pc(new[BADGE_POS])+m*2+2] = le(copy[m])
    for k, (c, m) in enumerate(ORDER):
        if c not in BADGES and m in copy: entry(BADGE_POS, k, le(copy[m]))
    o = pc(0x828F23)+42*6                               # the list goes on where the hack left its old, unused badge list
    if rom[o:o+4] != b"\xFF\xFF\x01\x00" and rom[o:o+3] != b"\xFF\xFF\xFF": raise SystemExit("women: unexpected label list")
    rom[o:o+len(more)+3] = more+b"\xFF\xFF\xFF"
    for c, (home, group, number) in KITS.items():       # home kit of its own
        k = own[c]; shirt, shorts, socks = map(M.shades, home); put = lambda p, first, cs: p.__setitem__(slice(2+first*2, 2+first*2+len(cs)*2), b"".join(map(le, cs)))
        for a, first, col, size in ((HOME, 7, shirt[::-1]+shorts+[socks[0], socks[2]], 34), (PHOTO, 0, shirt+shorts+[socks[0], socks[2]], 32)):
            o = pc(new[a])+(FIRST+k)*2; src = int.from_bytes(rom[o:o+2], "little")
            p = bytearray(rom[pc(0x890000 | src):pc(0x890000 | src)+size]); put(p, first, col); free(0x890000 | pal & 0xFFFF, bytes(p)); entry(a, k, le(pal)); pal += size
        entry(GROUP, k, bytes([group])); entry(NUMBER, k, bytes([M.NUMBERS[number]]))
    # heading of the three new pages
    s = pc(0x87C56D); text = TITLE[0].ljust(8)+TITLE[1].ljust(8)
    rom[s:s+16] = bytes(0xD1 if c == " " else 0xB2+ord(c)-65 for c in text)
    t = bytes(rom[pc(0x87C54F):pc(0x87C54F)+14])+le(0xC56D)*3; free(0x98F0E0, t)
    i = rom.find(b"\xBF\x4F\xC5\x87"); rom[i:i+4] = b"\xBF\xE0\xF0\x98"
