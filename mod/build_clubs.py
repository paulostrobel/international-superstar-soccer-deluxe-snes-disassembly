"""Build the club version: Série A and Série B 2026 on top of the "Futebol Brasileiro 96" hack.

    python3 mod/build_clubs.py <Futebol Brasileiro 96 ROM> -o out.sfc     # also writes mod/clubs.ips
    add --photo FILE to show a photo shaking in the opening
"""
import hashlib, json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path[:0] = [str(H), str(H/"opening")]
import clubart, clubs, fans, issd_mod as M, looks, photo, team, women
HACK_MD5 = "61178475a7cbea2d257f25c22e66a911"                 # without the 512-byte header
AI_LEVEL = 0x83C439                                             # LDX $1E54: loads the chosen difficulty
HALF_TEXT, HALF_SHIFT = 0x87DE2F, 4                             # the hack keeps the half-length text 4 bytes earlier

def ai_level(rom):
    """One level harder, as in the USA version, but placed in the hack's own free space."""
    pc = M.pc; lo = pc(0x838000); i = rom.find(b"\xFF"*24, lo, lo+0x8000)+4; h = pc(AI_LEVEL)
    if i < lo or rom[h:h+3] != bytes.fromhex("AE541E"): raise SystemExit("ai_level: unexpected ROM contents")
    code = bytes.fromhex("AE541E E00400 B001 E8 60"); a = 0x8000+i-lo
    rom[h:h+3] = bytes([0x20, a & 255, a >> 8]); rom[i:i+len(code)] = code

def build(base, picture=None):
    rom = bytearray(base); g = json.loads((H/"gameplay.json").read_text()); o = M.pc(HALF_TEXT)
    M.halves(rom, g["half_minutes"])
    text = bytes(rom[o:o+13]); rom[o:o+13] = base[o:o+13]; rom[o-HALF_SHIFT:o-HALF_SHIFT+13] = text
    ai_level(rom)
    if g.get("dox_intro"): M.dox_intro(rom)
    if g.get("crowd_flag"): M.crowd_flag(rom)
    if g.get("ad_boards"): M.ad_boards(rom)
    picks = clubs.squads(rom, M, {}); clubart.art(rom, M)
    own = looks.men(rom, M, picks) if g.get("player_looks") else None
    if g.get("womens_teams"): women.add(rom, M, own)
    if g.get("team_picture"): team.add(rom, M)
    if g.get("club_crowds"): fans.add(rom, M)
    if picture: photo.add(rom, M, picture)
    rom[0x7FDC:0x7FE0] = b"\xFF\xFF\0\0"; c = sum(rom) & 0xFFFF   # header checksum
    rom[0x7FDC:0x7FE0] = (c ^ 0xFFFF).to_bytes(2, "little")+c.to_bytes(2, "little")
    return bytes(rom)

if __name__ == "__main__":
    base = Path(sys.argv[1]).read_bytes()
    if len(base) % 1024 == 512: base = base[512:]
    if hashlib.md5(base).hexdigest() != HACK_MD5: raise SystemExit("This is not the Futebol Brasileiro 96 ROM the club data was made for.")
    option = lambda name: sys.argv[sys.argv.index(name)+1] if name in sys.argv else None
    new = build(base, option("--photo")); p = M.ips(base.ljust(len(new), b"\0"), new, [len(new)-1]); (H/"clubs.ips").write_bytes(p)
    print(f"clubs.ips: {len(p)} bytes")
    if option("-o"): Path(option("-o")).write_bytes(new)
