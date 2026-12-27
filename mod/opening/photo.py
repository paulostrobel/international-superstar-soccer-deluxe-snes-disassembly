"""Show a photo shaking on a black screen in the opening, after the DOX screen (club version only).

The photo is given when building (build_clubs.py --photo FILE) and is only cropped, resized and
reduced to 255 colours. Keep photos and their data out of the repo.
"""
import io
from math import pi, sin
from pathlib import Path
import numpy as np
from PIL import Image, ImageCms, ImageOps
H = Path(__file__).parent
SCREEN, OFFSET = 0xC28000, 0x210000              # place in the game's memory and in the ROM file
COLS, ROWS = 21, 27                              # size in tiles; black margins leave room for the shaking
LEFT, TOP = 5, 1                                 # its place in the map
MOVE_X, MOVE_Y = -4, 3                           # scroll that centres it
PIXEL = 8/7                                      # a SNES pixel is wider than high
JUMP = bytes.fromhex("5C408680")

def load(path):
    im = Image.open(path); icc = im.info.get("icc_profile"); im = ImageOps.exif_transpose(im).convert("RGB")
    if icc: im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"))
    # crop to the shape seen on a television: the sides evenly, the height from the bottom
    w, h = COLS*8, ROWS*8; shape = w*PIXEL/h; iw, ih = im.size
    cw, ch = (iw, iw/shape) if iw/ih <= shape else (ih*shape, ih); x = (iw-cw)/2
    return im.resize((w, h), Image.LANCZOS, box=(x, 0, x+cw, ch))

def convert(im):
    """Tiles, map and colours. Colour 0 stays black for the empty screen."""
    pal = np.array(im.quantize(255, kmeans=4).getpalette()[:255*3], int).reshape(-1, 3)
    pal = np.unique((pal*31+127)//255, axis=0)
    full = np.zeros((256, 3), int); full[:] = pal[0]; full[1:len(pal)+1] = pal
    # nearest colour, after a faint regular pattern that hides steps in soft areas without leaving stray dots
    grid = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
    want = np.array(im, int)+(np.tile(grid, (ROWS*2, COLS*2))[..., None]-7.5)/2
    px = np.stack([((row[:, None]-full[1:]*255/31)**2).sum(2).argmin(1)+1 for row in want]).astype(np.uint8)
    full[0] = 0
    colours = (full[:, 0] | full[:, 1] << 5 | full[:, 2] << 10).astype("<u2").tobytes()
    tiles = bytearray(64); cells = np.zeros((32, 32), "<u2")
    for r in range(ROWS):
        for c in range(COLS):
            t = px[r*8:r*8+8, c*8:c*8+8]; cells[TOP+r, LEFT+c] = len(tiles)//64
            planes = [np.packbits(t >> b & 1, axis=1)[:, 0] for b in range(8)]
            for b in range(0, 8, 2): tiles += np.stack(planes[b:b+2], 1).tobytes()
    return bytes(tiles), cells.tobytes(), colours

def shake():
    """64 frames of quick, smooth movement: at most 6 pixels sideways and 4 up and down."""
    o = []
    for i in range(64):
        a = 2*pi*i/64
        o += [MOVE_X+round(4.5*sin(7*a)+1.5*sin(11*a+1)), MOVE_Y+round(3*sin(6*a+.5)+sin(13*a))]
    return np.array(o, "<i2").tobytes()

def add(rom, M, path):
    if len(rom) == 0x200000: rom += bytes(0x200000)
    tiles, cells, colours = convert(load(path)); code = bytearray((H/"photo_screen.bin").read_bytes())
    if any(rom[OFFSET:OFFSET+0x10000]): raise SystemExit("opening_photo: the space for the photo is in use")
    # go in between the DOX screen and whatever follows it, or take the DOX screen's place
    h = M.pc(0x80804E); d = M.pc(M.DOX_AT); start = SCREEN.to_bytes(3, "little")
    if rom[h:h+4] == b"\x22"+M.DOX_AT.to_bytes(3, "little"):
        team = b"\x5C"+bytes.fromhex("0080C0"); j = max(rom.find(x, d, d+0x400) for x in (JUMP, team))
        if j < 0: raise SystemExit("opening_photo: unexpected start-up code")
        after = bytes(rom[j+1:j+4]); rom[j:j+4] = b"\x5C"+start
    else:
        after = bytes(rom[h+1:h+4]); rom[h:h+4] = b"\x22"+start
    if code[-4:] != JUMP: raise SystemExit("opening_photo: rebuild photo_screen.bin")
    code[-3:] = after
    for a, data, room in ((0, code, 0x300), (0x300, colours, 0x200), (0x500, cells, 0x800), (0xD00, shake(), 0x100), (0x1000, tiles, 0x9000)):
        if len(data) > room: raise SystemExit("opening_photo: data too large")
        rom[OFFSET+a:OFFSET+a+len(data)] = data
