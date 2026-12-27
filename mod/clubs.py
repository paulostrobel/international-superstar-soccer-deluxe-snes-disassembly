"""Série A and Série B 2026 squads for the Futebol Brasileiro 96 hack (not for the clean USA ROM)."""
import csv, json
from pathlib import Path
H = Path(__file__).parent
FORMATION = 0x8BEF48                    # 43 pointers to 31-byte line-ups
LINEUPS = {                             # shown name id, then 10 x (depth, side), then 10 marking roles
    "4-4-2": 0x8BEF9E, "4-3-3": 0x8BEFDC, "4-5-1": 0x8BEFFB, "3-4-3": 0x8BEFBD}
TYPE = {"GK": 1, "CB": 2, "RB": 2, "LB": 2, "DM": 4, "CM": 4, "AM": 5, "RW": 6, "LW": 6, "SS": 6, "CF": 6}
NAME_PTR = 0x878138                     # 42 pointers to the 160-byte name blocks

def squads(rom, M, bonus):
    """Names, numbers, ratings and line-ups of the 40 clubs and the two best-of teams."""
    cs, rows, club = M.charset(), list(csv.DictReader(open(H/"clubs.csv", newline=""))), {}
    lineups = json.loads((H/"club_formations.json").read_text())
    lay = {k: bytes(rom[M.pc(a):M.pc(a)+31]) for k, a in LINEUPS.items()}
    for r in rows:
        t, s = int(r["menu_slot"])-1, int(r["slot"])-1
        who = f"{r['club']} slot {s+1} ({r['name']})"
        n = r["name"]
        if not 1 <= len(n) <= 8 or set(n)-set(cs): raise SystemExit(f"{who}: name needs 1-8 plain letters")
        club.setdefault(t, [r["club"], {}])[1][s] = int(r["number"])
        l = (8-len(n))//2
        a = name_block(rom, M, t)+s*8
        rom[a:a+8] = bytes(cs[c] for c in (" "*l+n).ljust(8))
        v = {k: int(r[k]) for k in M.STATS}
        if s not in (0, 11):
            for k, d in bonus.items(): v[k] = max(1, min(9, v[k]+d))
        v["type"] = TYPE[r["pos"]]
        a = M.rec(t, s)
        for k, y in v.items():
            b, hi = M.POS[k]
            rom[a+b] = (rom[a+b] & 15 | y << 4) if hi else (rom[a+b] & 0xF0 | y)
        rom[a+5] = int(r["number"])-1
    for t, (n, d) in club.items():
        if sorted(d) != list(range(20)) or sorted(d.values()) != list(range(1, 21)):
            raise SystemExit(f"{n}: needs 20 players numbered 1-20, once each")
        a = M.pc(FORMATION)+t*2; p = M.pc(0x8B0000 | int.from_bytes(rom[a:a+2], "little"))
        rom[p:p+31] = lay[lineups[n]]
    return best_of(rom, M, rows, lay)

def name_block(rom, M, t):
    a = M.pc(NAME_PTR)+t*2
    return M.pc(0x870000 | int.from_bytes(rom[a:a+2], "little"))

def best_of(rom, M, rows, lay):
    """The last two menu slots: the best players of each division, copied from their clubs. Returns {(slot, player): (club, player)}."""
    picks = {}
    want = ["GK", "RB", "CB", "CB", "LB", "CM", "DM", "AM", "RW", "CF", "LW", "GK", "CB", "LB", "DM", "CM", "AM", "RW", "LW", "CF"]
    numbers = [1, 2, 3, 4, 6, 8, 5, 10, 7, 9, 11]+list(range(12, 21))
    for t, div in ((40, "A"), (41, "B")):
        pool = sorted((r for r in rows if r["division"] == div), key=lambda r: -sum(int(r[k]) for k in M.STATS))
        names = name_block(rom, M, t); seen = set()
        for s, pos in enumerate(want):
            r = next(r for r in pool if r["pos"] == pos and r["name"] not in seen); seen.add(r["name"])
            c, k = int(r["menu_slot"])-1, int(r["slot"])-1
            picks[t, s] = c, k; a = name_block(rom, M, c)+k*8; rom[names+s*8:names+s*8+8] = rom[a:a+8]
            rom[M.rec(t, s):M.rec(t, s)+7] = rom[M.rec(c, k):M.rec(c, k)+7]; rom[M.rec(t, s)+5] = numbers[s]-1
        a = M.pc(FORMATION)+t*2; p = M.pc(0x8B0000 | int.from_bytes(rom[a:a+2], "little")); rom[p:p+31] = lay["4-3-3"]
    return picks

def art(rom, M):
    import clubart
    return clubart.art(rom, M)
