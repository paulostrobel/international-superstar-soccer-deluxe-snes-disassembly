#!/usr/bin/env python3
"""Build the ISS Deluxe mod patch from squads.csv, gameplay.json and kits.json.

  python3 issd_mod.py <rom>          write issd_mod.ips
  python3 issd_mod.py <rom> -o F     also write a patched ROM

<rom> is your clean USA ROM.
"""
import csv, json, sys
from pathlib import Path
H = Path(__file__).parent
TEAMS = ("Italy Holland England Norway Spain Ireland Portugal Denmark Germany France Belgium Sweden "
         "Romania Bulgaria Russia Switzerland Greece Croatia Austria Wales Scotland NorthIreland "
         "CzechRepublic Poland Japan SouthKorea Turkey Nigeria Cameroon Morocco Brazil Argentina "
         "Columbia Mexico USA Uruguay").split()
STATS = ["speed", "accel", "power", "accuracy", "strength", "stat6", "dribble", "jump", "stamina"]
# (byte, high nibble?) inside the 7-byte player record
POS = {"speed": (0, 0), "accel": (0, 1), "power": (1, 1), "accuracy": (1, 0), "strength": (2, 1),
       "stat6": (2, 0), "dribble": (3, 1), "jump": (3, 0), "stamina": (4, 0), "type": (4, 1),
       "hair": (6, 0), "skin": (6, 1)}
ROLE = {1: "GK", 2: "DF", 3: "DF", 4: "MF", 5: "FW", 6: "FW"}
NAMES, PLAYERS = 0x87818E, 0x8A8000
CHECKSUM = 0x9A13
# palette addresses: home, away, goalkeeper, then the team photo's home, away, goalkeeper
KIT_PAL = {
    "Brazil": (0x898776, 0x898C3E, 0x898F76, 0x89CD6A, 0x89D2AA, 0x89D7EA),
    "Argentina": (0x898710, 0x898BD8, 0x898F8E, 0x89CCEA, 0x89D22A, 0x89D76A),
    "England": (0x898600, 0x898AC8, 0x898D7E, 0x89CB4A, 0x89D08A, 0x89D5CA),
    "France": (0x898402, 0x8988CA, 0x898E26, 0x89C96A, 0x89CEAA, 0x89D3EA),
    "Germany": (0x89859A, 0x898A62, 0x898E0E, 0x89CAEA, 0x89D02A, 0x89D56A),
    "Spain": (0x898468, 0x898930, 0x898DAE, 0x89C9CA, 0x89CF0A, 0x89D44A),
}
def pc(a): return ((a & 0x7F0000) >> 1) | (a & 0x7FFF)
def rec(t, s): return pc(PLAYERS) + t*140 + s*7
def read_player(rom, t, s):
    r = rom[rec(t, s):rec(t, s)+7]
    return {k: (r[b] >> 4 if hi else r[b] & 15) for k, (b, hi) in POS.items()}
def charset():
    c = {" ": 0, "!": 0x52, ".": 0x54, "-": 0x57, "/": 0x59, "'": 0x5A}
    c.update({ch: 0x5E+i for i, ch in enumerate("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")})
    return c
def bcd(sec): return int(f"{sec//60:02d}{sec%60:02d}", 16)
def w16(rom, a, v): rom[pc(a):pc(a)+2] = v.to_bytes(2, "little")

def squads(rom, bonus):
    cs, seen = charset(), {}
    for r in csv.DictReader(open(H/"squads.csv", newline="")):
        t, s = TEAMS.index(r["team"]), int(r["slot"])-1
        who = f"{r['team']} slot {s+1} ({r['name']})"
        if not 0 <= s < 20: raise SystemExit(f"{who}: slot must be 1-20")
        if not 1 <= len(r["name"]) <= 8 or set(r["name"]) - set(cs):
            raise SystemExit(f"{who}: name needs 1-8 plain letters")
        seen.setdefault(t, {})[s] = int(r["number"])
        a = pc(NAMES) + t*160 + s*8
        n = len(r["name"]); left = (8-n)//2
        rom[a:a+8] = bytes(cs[c] for c in " "*left + r["name"] + " "*(8-n-left))
        a = rec(t, s); v = {k: int(r[k]) for k in STATS+["hair", "skin"]}
        for k, x in v.items():
            if not 0 <= x <= 15 or (k in STATS and x > 9): raise SystemExit(f"{who}: bad {k} {x}")
        if s not in (0, 11):
            for k, d in bonus.items(): v[k] = max(1, min(9, v[k]+d))
        for k, x in v.items():
            b, hi = POS[k]
            rom[a+b] = (rom[a+b] & 0x0F | x << 4) if hi else (rom[a+b] & 0xF0 | x)
        rom[a+5] = int(r["number"])-1
    for t, d in seen.items():
        if sorted(d.values()) != list(range(1, 21)) or len(d) != 20:
            raise SystemExit(f"{TEAMS[t]}: needs 20 players numbered 1-20, once each")

def halves(rom, mins):
    if len(mins) != 3 or not all(1 <= m <= 9 for m in mins): raise SystemExit("half_minutes: three values, 1-9 (the clock shows one digit)")
    old, extra = [3, 5, 7], [1, 3, 3]
    for i, m in enumerate(mins):
        if m == old[i]: continue
        w16(rom, 0x81E893+i*2, m << 8 if m < 10 else int(str(m), 16) << 8)
        for k in range(21):                                    # clock-dial steps
            w16(rom, 0x81E5E8+(i*21+k)*2, bcd(round((k+1)*m*60/21) - (k == 20)))
        for k, v in enumerate((0, m, 2*m, 2*m+extra[i])):      # goal-time offsets
            w16(rom, 0x81AC83+(i*4+k)*2, int(str(v), 16) << 8)
    if mins != old:
        a, b, c = map(str, mins)
        txt = (a.ljust(6) + b.ljust(6-(len(c)-1)) + c)
        if len(txt) != 13: raise SystemExit("half_minutes: menu text does not fit")
        rom[pc(0x87DE2F):pc(0x87DE2F)+13] = bytes(charset()[x] for x in txt)

def ai_level(rom, boost):
    """Computer teams play `boost` levels above the chosen one (top level stays the cap)."""
    if boost not in range(5): raise SystemExit("ai_level_boost: 0-4")
    if not boost: return
    hook, free = pc(0x83C439), pc(0x83F9A5)
    code = bytearray(b"\xAE\x54\x1E")                          # LDX $1E54  (current level)
    for i in range(boost):
        code += bytes([0xE0, 4, 0, 0xB0, 1 + 6*(boost-1-i), 0xE8])  # CPX #4 / BCS end / INX
    code += b"\x60"                                            # RTS
    if rom[hook:hook+3] != b"\xAE\x54\x1E" or set(rom[free:free+len(code)]) != {0xFF}:
        raise SystemExit("ai_level_boost: this ROM is not the clean USA version")
    rom[hook:hook+3] = b"\x20\xA5\xF9"                         # JSR $F9A5
    rom[free:free+len(code)] = code

NUMBER_TABLE = 0x828459                                        # per team: home, away
NUMBERS = {"white": 2, "blue": 4, "orange": 6, "black": 8, "red": 10, "gold": 12, "crimson": 14, "green": 16}

def shades(hexcol):
    """light, mid and dark SNES colours for one kit colour"""
    c = [int(hexcol[i:i+2], 16) for i in (0, 2, 4)]
    return [sum(min(31, round(x*f/8.23)) << (5*i) for i, x in enumerate(c)) for f in (1, .84, .66)]

def kits(rom):
    """Write every kit colour. Returns the touched offsets, so the patch always includes them."""
    f, touched = H/"kits.json", []
    if not f.exists(): return touched
    def put(a, first, cols):
        o = pc(a) + 2 + first*2                                # skip the 2-byte length
        for i, c in enumerate(cols): rom[o+i*2:o+i*2+2] = c.to_bytes(2, "little")
        touched.extend(range(o, o+len(cols)*2))
    for team, k in json.loads(f.read_text()).items():
        if team.startswith("_"): continue
        if team not in KIT_PAL: raise SystemExit(f"kits.json: {team} is not supported yet")
        home, away, gk, p_home, p_away, p_gk = KIT_PAL[team]
        for kit, match, photo in (("home", home, p_home), ("away", away, p_away)):
            shirt, shorts, socks = map(shades, k[kit][:3])
            if len(k[kit]) > 4: shirt[1] = shades(k[kit][4])[0]  # stripe colour
            o = pc(NUMBER_TABLE) + TEAMS.index(team)*2 + (kit == "away")
            rom[o] = NUMBERS[k[kit][3]]; touched.append(o)
            put(match, 7, shirt[::-1] + shorts + [socks[0], socks[2]])
            put(photo, 0, shirt + shorts + [socks[0], socks[2]])
        l, m, d = shades(k["gk"]); dd = shades(k["gk"])[2] >> 1 & 0x3DEF
        put(gk, 5, [dd, d, m, l]); put(p_gk, 0, [l, m, d, dd])
    return touched

DOX_AT, DOX_HOOK, DOX_OLD = 0x9BF663, 0x80804E, b"\x22\x40\x86\x80"
def dox_intro(rom):
    """Show the flashing DOX screen at power-on (code in dox/dox_intro.asm)."""
    code = (H/"dox"/"dox_intro.bin").read_bytes()
    o, h = pc(DOX_AT), pc(DOX_HOOK)
    if rom[h:h+4] != DOX_OLD or set(rom[o:o+len(code)]) != {0xFF}:
        raise SystemExit("dox_intro: unexpected ROM contents")
    rom[o:o+len(code)] = code
    rom[h:h+4] = b"\x22" + DOX_AT.to_bytes(3, "little")

FLAG_HOOKS = ((0x83B16F, "2298c283", "load"), (0x8B862A, "29ff000a", "block"))
def crowd_flag(rom):
    """Hang a big DOX flag in the crowd before every match (code in flag/crowd_flag.asm)."""
    f = json.loads((H/"flag"/"crowd_flag.json").read_text())
    for a, d in f["data"].items():
        o, d = pc(int(a, 16)), bytes.fromhex(d)
        if set(rom[o:o+len(d)]) != {0xFF}: raise SystemExit("crowd_flag: no free space at $"+a)
        rom[o:o+len(d)] = d
    for a, old, new in FLAG_HOOKS:
        if rom[pc(a):pc(a)+4] != bytes.fromhex(old): raise SystemExit(f"crowd_flag: unexpected code at ${a:06X}")
        rom[pc(a):pc(a)+4] = b"\x22" + f[new].to_bytes(3, "little")

def ad_boards(rom):
    """Repaint every advertising board with DOX (code in boards/, needs numpy and Pillow)."""
    sys.path.insert(0, str(H/"boards"))
    import boards
    return boards.apply(rom)

def scorer_view(rom):
    """After a goal replay, show the shot again through the scorer's eyes (code in scorer_view/)."""
    patch = {pc(int(a, 16)): bytes.fromhex(d) for a, d in json.loads((H/"scorer_view"/"scorer_view.json").read_text()).items()}
    hooks = {pc(0x80B2BD): "22b5a8a4", pc(0x80B2C2): "2242ab8b"}
    for o, d in patch.items():
        old = bytes.fromhex(hooks[o]) if o in hooks else b"\xFF"*len(d)
        if rom[o:o+len(d)] != old: raise SystemExit(f"scorer_view: unexpected contents at {o:06X}")
    for o, d in patch.items(): rom[o:o+len(d)] = d

def ips(a, b, force=()):
    out, i = bytearray(b"PATCH"), 0
    a = bytearray(a)
    for o in force: a[o] = b[o] ^ 0xFF                         # always write these bytes
    while i < len(a):
        if a[i] == b[i]: i += 1; continue
        j = last = i
        while j < len(a) and j-last < 6 and j-i < 0xFFF0:
            if a[j] != b[j]: last = j
            j += 1
        assert i != 0x454F46
        out += i.to_bytes(3, "big") + (last+1-i).to_bytes(2, "big") + b[i:last+1]; i = last+1
    return bytes(out + b"EOF")

def build(base):
    rom = bytearray(base); g = json.loads((H/"gameplay.json").read_text())
    squads(rom, g["stat_bonus"]); halves(rom, g["half_minutes"]); ai_level(rom, g.get("ai_level_boost", 0)); touched = kits(rom)
    if g.get("dox_intro"): dox_intro(rom)
    if g.get("crowd_flag"): crowd_flag(rom)
    if g.get("ad_boards"): touched = set(touched) | ad_boards(rom)
    c = (CHECKSUM + sum(rom) - sum(base)) & 0xFFFF             # keep the header checksum right
    rom[0x7FDC:0x7FE0] = (c ^ 0xFFFF).to_bytes(2, "little") + c.to_bytes(2, "little")
    return bytes(rom), touched
if __name__ == "__main__":
    base = Path(sys.argv[1]).read_bytes()
    if len(base) % 1024 == 512: base = base[512:]
    new, touched = build(base); p = ips(base, new, touched); (H/"issd_mod.ips").write_bytes(p)
    print(f"issd_mod.ips: {len(p)} bytes, {sum(x != y for x, y in zip(base, new))} bytes changed")
    if "-o" in sys.argv: Path(sys.argv[sys.argv.index("-o")+1]).write_bytes(new)
