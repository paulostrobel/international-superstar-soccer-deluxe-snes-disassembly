"""Skin tones and hairstyles of the players, club by club (club version).

The game gives each side two complexions: colours 1-6 of the match palette, and a second set for players whose
skin bit is set. Here every club gets the two tones that suit its own squad best. clubs.csv holds one tone per
player: 1 light, 2 medium, 3 dark, 0 not known (drawn as medium), chosen by eye from public photos."""
import csv
from pathlib import Path
from women_look import ORDER
H = Path(__file__).parent
# hair and outline, then the skin from dark to light
TONES = {1: ("392000", "6A2918", "AC6A41", "CD9473", "E6BD9C", "FFE6D5"),
         2: ("392000", "411808", "733918", "A46239", "C58B5A", "E6BD94"),
         2.5: ("291000", "311000", "5A2910", "834A20", "AC6A39", "CD945A"),
         3: ("180800", "200800", "411808", "623110", "83491F", "AC7341")}
SECOND = {1: 0x8342, 2: 0x834E, 2.5: 0x835A, 3: 0x8366}         # the game's four palettes for the second tone
HAIR = {1: 0, 2: 0, 2.5: 0x8372, 3: 0x8376}                     # and its one-colour palettes for their hair
CLOSE_SKIN = {1: 0xAF26, 2: 0xAF76, 2.5: 0xAF8A, 3: 0xAF9E}     # the close-ups have their own
CLOSE_HAIR = {1: 0xAEA6, 2: 0xAE86, 2.5: 0xAEE6, 3: 0xAEE6}
HOME, AWAY, KEEPER, ALT, ALT_HAIR = 0x82827A, 0x8282D0, 0x828326, 0x82837C, 0x8283D2
CLOSE = (0x88FB00, 0x88FBA8, 0x88FC50)                          # hair, skin and shirt of 42 teams, 4 bytes each
CLOSE_NEW = (0x88FB00, 0x88FBF4, 0x88F8D9)                      # the same for 61 teams: the old place and free space
PAIRS = [(2, 3)]+[(2+i/4, 1) for i in range(5)]                 # first tone (any step), second tone (one of the four above)

def tone(t):
    """Colours of a tone, also between two of the list."""
    a = max(k for k in TONES if k <= t); b = min(k for k in TONES if k >= t); f = (t-a)/(b-a) if b > a else 0
    mix = lambda x, y: "".join("%02X" % round(int(x[i:i+2], 16)*(1-f)+int(y[i:i+2], 16)*f) for i in (0, 2, 4))
    return [mix(x, y) for x, y in zip(TONES[a], TONES[b])]
def near(t): return min(TONES, key=lambda k: abs(k-t))
def second(a): return 3 if a < 2.5 else 2                       # women.csv knows medium and dark only

def pair(tones):
    """The two tones that suit a squad best; the first eleven counts double."""
    def cost(p): return sum((2 if s < 11 else 1)*(1 if t else .3)*min((q-(t or 2))**2 for q in p) for s, t in enumerate(tones))
    return min(PAIRS, key=cost)

def styles(hair):
    """A side has room for three special hairstyles, and a substitute always takes the third."""
    out, first = [0]*20, 0
    for s, h in enumerate(hair):
        if h and s < 11 and first < 3: out[s] = h; first += 1
    if first < 3:                                    # so only one of them, and only when it is free
        s = next((s for s in range(11, 20) if hair[s]), None)
        if s: out[s] = hair[s]
    return out

def men(rom, M, picks):
    """Skin and hair of the 40 clubs and the two best-of teams; run after the kits, before the women's teams."""
    pc = M.pc; w16 = lambda a: int.from_bytes(rom[pc(a):pc(a)+2], "little")
    from clubart import c15
    def put(a, first, cols):
        o = pc(0x890000 | a)+2+first*2
        for i, h in enumerate(cols): rom[o+i*2:o+i*2+2] = c15(h).to_bytes(2, "little")
    for t, a in SECOND.items():
        if w16(0x890000 | a) != 9: raise SystemExit("looks: unexpected palette at $89%04X" % a)
        put(a, 0, TONES[t][1:])
        if HAIR[t]: put(HAIR[t], 0, TONES[t][:1])
    rows = {}
    for r in csv.DictReader(open(H/"clubs.csv", newline="")): rows[int(r["menu_slot"])-1, int(r["slot"])-1] = (int(r["skin"]), int(r["hair"]))
    rows.update({k: rows[v] for k, v in picks.items()}); close = [[], []]; first = []
    for t in range(42):
        tones = [rows[t, s][0] for s in range(20)]; p = pair(tones); hair = styles([rows[t, s][1] for s in range(20)]); first.append(p[0])
        for s, k in enumerate(tones): rom[M.rec(t, s)+6] = (abs(p[1]-(k or 2)) < abs(p[0]-(k or 2))) << 4 | hair[s]
        for a in (HOME, AWAY): put(w16(a+t*2), 1, tone(p[0]))
        c = TONES[tones[0] or 2]; put(w16(KEEPER+t*2), 1, (c[0], c[2], c[3], c[4]))
        rom[pc(ALT)+t*2:pc(ALT)+t*2+2] = SECOND[p[1]].to_bytes(2, "little"); rom[pc(ALT_HAIR)+t*2:pc(ALT_HAIR)+t*2+2] = HAIR[p[1]].to_bytes(2, "little")
        for q in p: close[0].append(CLOSE_HAIR[near(q)]); close[1].append(CLOSE_SKIN[near(q)])
    return first, close

def women(rom, M, first, close, new, records):
    """The women's teams share the match palettes, so also the first tone, of a men's club; the second is their own."""
    pc = M.pc; le = lambda v: v.to_bytes(2, "little")
    from clubart import c15
    shirts = bytes(rom[pc(CLOSE[2]):pc(CLOSE[2])+168]); slots = [40]+[m for _, m in ORDER]      # slot 42 belongs to the game itself
    for k, (_, m) in enumerate(ORDER):
        a = first[m]; b = second(a); t = 43+k
        for table, v in ((ALT, SECOND[b]), (ALT_HAIR, HAIR[b])): rom[pc(new[table])+t*2:pc(new[table])+t*2+2] = le(v)
        o = pc(new[HOME])+t*2; o = pc(0x890000 | int.from_bytes(rom[o:o+2], "little"))+4
        rom[o:o+12] = b"".join(le(c15(h)) for h in tone(a))
        if b == 2:                                                  # women.csv: 0 medium, 1 dark
            for s in range(20): rom[pc(records[k])+s*7+6] ^= 0x10
    for k in slots:
        if k == 40: pairs = [(close[0][80], close[0][81]), (close[1][80], close[1][81])]
        else: a = first[k]; pairs = [(c[near(a)], c[second(a)]) for c in (CLOSE_HAIR, CLOSE_SKIN)]
        for c, p in zip(close, pairs): c.extend(p)
    # close-ups: tables for all teams instead of 42
    data = [b"".join(map(le, close[0])), b"".join(map(le, close[1])), shirts+b"".join(shirts[k*4:k*4+4] for k in slots)]
    o = pc(CLOSE_NEW[2])
    if set(rom[o:o+len(data[2])]) != {255}: raise SystemExit("looks: no free space for the close-ups")
    for a, b, d in zip(CLOSE, CLOSE_NEW, data):
        rom[pc(b):pc(b)+len(d)] = d; hits = 0; i = pc(0x8B9000)-1
        while (i := rom.find(b"\xBC"+le(a & 0xFFFF), i+1, pc(0x8B9200))) >= 0: rom[i+1:i+3] = le(b & 0xFFFF); hits += 1
        if hits != 2: raise SystemExit("looks: unexpected close-up program")
    call = pc(0x8B9010); at = int.from_bytes(rom[call+1:call+4], "little"); o = pc(at)
    if rom[call] != 0x22 or rom[o] != 0xC9 or rom[o+3] != 0x90: raise SystemExit("looks: unexpected women's program")
    rom[o+3] = 0x80                                                 # no need to look up the men's club any more
