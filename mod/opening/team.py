"""Put the women's team picture behind the DOX screen (club version only).

The 2 MB game is full, so the ROM grows to 4 MB; the picture uses one 32 KB bank of the new half.
The stadium behind the players is the one of the game's own opening, taken from the ROM.
"""
import sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parent/"boards"))
from konami import unpack
SCREEN = 0xC08000
STADIUM_TILES, STADIUM_MAP, STADIUM_PALETTES = 0xAC8A13, 0xAC94A3, 0x89F6FC   # as moved by the hack
JUMP, HOOK, CALL = bytes.fromhex("5C408680"), 0x80804E, bytes.fromhex("22408680")

def add(rom, M):
    if len(rom) != 0x200000: raise SystemExit("team_picture: expected a 2 MB ROM")
    tiles, cells = unpack(rom, STADIUM_TILES)[0], unpack(rom, STADIUM_MAP)[0]; o = M.pc(STADIUM_PALETTES)
    if len(tiles) != 4032 or len(cells) != 2048: raise SystemExit("team_picture: the opening's stadium is not where it should be")
    rom += bytes(0x200000); at = 0x200000; rd = lambda n: (H/n).read_bytes()
    colours = b"".join(bytes(2)+bytes(rom[o+i*32+2:o+i*32+32]) for i in range(3))
    for a, d, room in ((0x000, rd("team_screen.bin"), 0x200), (0x200, rd("team_palettes.bin"), 0x100), (0x300, colours, 0x100), (0x400, rd("team_map.bin"), 0x800),
                       (0xC00, cells, 0x800), (0x1400, tiles, 0x1000), (0x2400, rd("team_tiles.bin"), 0x5C00)):
        if len(d) > room: raise SystemExit("team_picture: data too large")
        rom[at+a:at+a+len(d)] = d
    start = SCREEN.to_bytes(3, "little"); h = M.pc(HOOK)           # after DOX, or in its place when it is switched off
    if rom[h:h+4] == CALL: rom[h:h+4] = b"\x22"+start; return
    d = M.pc(M.DOX_AT); j = rom.find(JUMP, d, d+0x400)
    if rom[h:h+4] != b"\x22"+M.DOX_AT.to_bytes(3, "little") or j < 0: raise SystemExit("team_picture: unexpected start-up code")
    rom[j:j+4] = b"\x5C"+start
