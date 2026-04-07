#!/usr/bin/env python3
"""
Create DOX-branded stadium banner .bin files for the ISSD SNES disassembly.

.bin file format (game's compressed graphics):
  Bytes 0-1 : LE16 = total file size in bytes (including these 2 bytes)
  Bytes 2+  : compressed command stream

Compressed command bytes (consumed by CODE_80BBE4 in Routine_Macros_ISSD.asm):
  $E0-$FE : fill N zeros,  N = (cmd & $1F) + 2  (N = 2..32)
  $FF      : fill N zeros,  N = next_byte + 2   (N = 2..257, extended count)
  $C0-$DF : fill N copies of next_byte, N = (cmd & $1F) + 2
  $81-$9F : raw copy N literal bytes,  N = cmd & $1F  (N = 1..31)
  $00-$7F : LZ back-reference (not generated here; safe to ignore for our data)

SNES 4bpp tile layout (32 bytes per 8x8 tile, planar order in ring buffer):
  Byte 2*r+0  : bitplane 0 row r  (r = 0..7)
  Byte 2*r+1  : bitplane 1 row r
  Byte 16+2*r : bitplane 2 row r
  Byte 17+2*r : bitplane 3 row r

For a 2-colour graphic (palette index 0 = black, index 1 = colour):
  bp0 carries pixel bits; bp1 = bp2 = bp3 = 0x00.
"""

import os
import struct
import math
from PIL import Image, ImageDraw, ImageFont

OUTPUT_DIR = "International_Superstar_Soccer_Deluxe/Graphics/Compressed"

# ---------------------------------------------------------------------------
# Compression
# ---------------------------------------------------------------------------

def compress(data: bytes) -> bytes:
    """Compress raw tile data using the game's command format.

    Uses only fill-zero, fill-byte, and raw-copy commands (no LZ).
    Returns the full .bin file bytes including the 2-byte size header.
    """
    out = bytearray()
    i = 0
    n = len(data)

    while i < n:
        # Count consecutive zero bytes starting at i
        j = i
        while j < n and data[j] == 0:
            j += 1
        zero_run = j - i

        if zero_run >= 2:
            # Emit fill-zero commands for the whole zero run
            remaining = zero_run
            while remaining > 0:
                if remaining <= 32:
                    # $E0-$FE: count = (cmd & $1F) + 2  ->  cmd = $E0 + (count - 2)
                    out.append(0xE0 + (remaining - 2))
                    remaining = 0
                elif remaining <= 257:
                    # $FF: count = next_byte + 2  ->  next_byte = count - 2
                    out.append(0xFF)
                    out.append(remaining - 2)
                    remaining = 0
                else:
                    out.append(0xFF)
                    out.append(255)   # 255 + 2 = 257 zeros
                    remaining -= 257
            i = j
            continue

        # Non-zero (or single zero): gather a raw-copy run (up to 31 bytes)
        # Stop the run early if 2+ consecutive zeros appear ahead (better to compress those)
        end = i
        while end < n and (end - i) < 31:
            if data[end] == 0 and end + 1 < n and data[end + 1] == 0:
                break   # upcoming zero-run of ≥2 is better compressed separately
            end += 1

        run_len = end - i
        if run_len == 0:
            run_len = 1   # always take at least one byte to avoid an infinite loop

        # $81-$9F: raw copy, N = cmd & $1F = run_len
        out.append(0x80 + run_len)
        out.extend(data[i: i + run_len])
        i += run_len

    # Prepend the 2-byte LE size header (total file size incl. header)
    total = len(out) + 2
    return struct.pack("<H", total) + bytes(out)


# ---------------------------------------------------------------------------
# 4bpp tile conversion
# ---------------------------------------------------------------------------

def image_to_tiles(img: Image.Image) -> bytes:
    """Convert a 1-bit (or thresholded L-mode) PIL image to SNES 4bpp tile bytes.

    The image width and height must be exact multiples of 8.
    White pixels -> palette index 1 (bp0 bit = 1).
    Black pixels -> palette index 0 (all bits = 0).
    Only bp0 is non-zero; bp1/bp2/bp3 are all 0x00.
    """
    w, h = img.size
    assert w % 8 == 0 and h % 8 == 0, f"Image {w}×{h} not a multiple of 8"
    gray = img.convert("L")

    tiles = bytearray()
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            tile = bytearray(32)   # all zeros
            for row in range(8):
                bits = 0
                for col in range(8):
                    px = gray.getpixel((tx + col, ty + row))
                    if px > 127:
                        bits |= (0x80 >> col)
                tile[row * 2] = bits   # bp0 row; bp1 at row*2+1 stays 0
            tiles.extend(tile)

    return bytes(tiles)


# ---------------------------------------------------------------------------
# DOX banner image generation
# ---------------------------------------------------------------------------

def _best_font(size: int) -> ImageFont.ImageFont:
    """Try common bold monospace fonts; fall back to the default bitmap font."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeMono.ttf",
        "/usr/share/fonts/truetype/ubuntu/UbuntuMono-B.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def make_dox_tile_pattern(pattern_w_tiles: int, pattern_h_tiles: int) -> bytes:
    """Render the DOX logo into a tile grid and return raw 4bpp tile bytes.

    The logo is drawn white-on-black to use palette index 1 for pixels.
    """
    pw = pattern_w_tiles * 8
    ph = pattern_h_tiles * 8

    img = Image.new("L", (pw, ph), color=0)
    draw = ImageDraw.Draw(img)

    # Choose font size: leave a 1-pixel margin top & bottom
    font_size = max(8, ph - 4)
    font = _best_font(font_size)

    text = "DOX"
    # Measure text with the chosen font
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    # If text is wider than the pattern, scale the font down
    while tw > pw - 2 and font_size > 6:
        font_size -= 1
        font = _best_font(font_size)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]

    x = max(0, (pw - tw) // 2 - bbox[0])
    y = max(0, (ph - th) // 2 - bbox[1])
    draw.text((x, y), text, fill=255, font=font)

    # Hard threshold: anything > 64 luminance → white; else black
    img = img.point(lambda p: 255 if p > 64 else 0)

    return image_to_tiles(img)


def make_banner_tiles(num_tiles: int,
                      pattern_w_tiles: int = 16,
                      pattern_h_tiles: int = 2) -> bytes:
    """Generate SNES 4bpp tile data for a DOX banner of *num_tiles* tiles.

    A repeating DOX-logo tile pattern fills all requested tiles.
    """
    if num_tiles <= 0:
        num_tiles = 1

    # For very small banners use a compact pattern
    if num_tiles < pattern_w_tiles * pattern_h_tiles:
        pw = max(1, int(math.sqrt(num_tiles)))
        ph = max(1, (num_tiles + pw - 1) // pw)
        pattern_w_tiles, pattern_h_tiles = pw, ph

    pattern = make_dox_tile_pattern(pattern_w_tiles, pattern_h_tiles)
    tiles_in_pattern = pattern_w_tiles * pattern_h_tiles
    pattern_bytes = tiles_in_pattern * 32   # should equal len(pattern)

    total_bytes = num_tiles * 32
    result = bytearray()
    while len(result) < total_bytes:
        chunk = min(pattern_bytes, total_bytes - len(result))
        result.extend(pattern[:chunk])

    return bytes(result)


# ---------------------------------------------------------------------------
# Banner file catalogue
# ---------------------------------------------------------------------------
# Each entry: (filename, max_compressed_bytes, num_tiles)
#
# num_tiles is derived from the VRAM regions in the tile-loading tables:
#   VRAM address difference (words) / 16 words-per-4bpp-tile = tile count
#
# Banner1 for every stadium: VRAM $2C00 – $36A0 = $0AA0 words / 16 = 170 tiles
# Other sizes are estimated from the VRAM table entries read from the ASM.
# For ambiguous cases we use:  floor(max_compressed_bytes / 9) tiles
# (conservative; the actual compressed DOX data will be far smaller).

BANNERS = [
    # ── Japan ──────────────────────────────────────────────────────────────
    ("GFX_Layer1_JapanStadium_Banner1.bin",      1599, 170),
    ("GFX_Layer1_JapanStadium_Banner2.bin",      2271,  95),   # $4000-$45F0
    ("GFX_Layer1_JapanStadium_Banner3.bin",       320,  11),   # $45F0-$46A0

    # ── USA ────────────────────────────────────────────────────────────────
    ("GFX_Layer1_USAStadium_Banner1.bin",        1552, 170),
    ("GFX_Layer1_USAStadium_Banner2.bin",         677,  32),   # $4200-$4400
    ("GFX_Layer1_USAStadium_Banner3.bin",         741,  32),   # $4400-$4600
    ("GFX_Layer1_USAStadium_Banner4.bin",        1551, 170),

    # ── Spain ──────────────────────────────────────────────────────────────
    ("GFX_Layer1_SpainStadium_Banner1.bin",      1340, 170),
    ("GFX_Layer1_SpainStadium_Banner2.bin",       882,  48),   # $4000-$4300
    ("GFX_Layer1_SpainStadium_Banner3.bin",      2068, 192),   # $4300-end (~estimated)

    # ── Italy ──────────────────────────────────────────────────────────────
    ("GFX_Layer1_ItalyStadium_Banner1.bin",      1518, 170),
    ("GFX_Layer1_ItalyStadium_Banner2.bin",      1093,  48),   # $4000-$4300

    # ── England ────────────────────────────────────────────────────────────
    ("GFX_Layer1_EnglandStadium_Banner1.bin",    1487, 170),
    ("GFX_Layer1_EnglandStadium_Banner2.bin",     826,  32),   # $4000-$4200
    ("GFX_Layer1_EnglandStadium_Banner3.bin",    2559, 230),   # $4200-end (est.)
    ("GFX_Layer1_EnglandStadium_Banners4.bin",    213,  10),

    # ── Germany ────────────────────────────────────────────────────────────
    ("GFX_Layer1_GermanyStadium_Banner1.bin",    1427, 170),
    ("GFX_Layer1_GermanyStadium_Banner2.bin",    1539,  80),   # $4000-$4500
    ("GFX_Layer1_GermanyStadium_Banners3.bin",    110,   4),

    # ── Brazil ─────────────────────────────────────────────────────────────
    ("GFX_Layer1_BrazilStadium_Banner1.bin",     1535, 170),
    ("GFX_Layer1_BrazilStadium_Banner2.bin",     1105,  80),   # est.
    ("GFX_Layer1_BrazilStadium_Banner3.bin",      612,  48),   # est.

    # ── Nigeria ────────────────────────────────────────────────────────────
    ("GFX_Layer1_NigeriaStadium_Banner1.bin",    1508, 170),
    ("GFX_Layer1_NigeriaStadium_Banner2.bin",     376,  24),   # est.
    ("GFX_Layer1_NigeriaStadium_Banner3.bin",    2312, 210),   # est.
    ("GFX_Layer1_NigeriaStadium_Banner4.bin",     416,  24),   # est.
    ("GFX_Layer1_NigeriaStadium_Banner5.bin",    1855, 160),   # est.

    # ── Misc / shared ──────────────────────────────────────────────────────
    ("GFX_Layer1_UnusedBanner.bin",               682,  60),

    # Banner edges (bleachers screen) – small tile sets
    ("GFX_Layer1_BleachersScreen_BannerEdges1.bin", 177, 8),
    ("GFX_Layer1_BleachersScreen_BannerEdges2.bin", 109, 4),

    # In-game shadow overlays – keep these tiny (they are shadow/dirt effects)
    # We create minimal valid 2-tile files so the game doesn't glitch.
    ("GFX_Layer1_InGame_BannerShadowOnDirt.bin",    13,  2),
    ("GFX_Layer1_InGame_BannerShadowOnGrass.bin",   53,  4),
]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    ok = 0
    warn = 0

    for filename, max_bytes, num_tiles in BANNERS:
        path = os.path.join(OUTPUT_DIR, filename)

        # Generate tile data and compress
        raw = make_banner_tiles(num_tiles)
        compressed = compress(raw)

        # If we somehow exceed the ROM allocation, shrink until we fit
        attempts = 0
        while len(compressed) > max_bytes and num_tiles > 1 and attempts < 20:
            num_tiles = max(1, int(num_tiles * 0.8))
            raw = make_banner_tiles(num_tiles)
            compressed = compress(raw)
            attempts += 1

        if len(compressed) > max_bytes:
            print(f"  WARN  {filename}: {len(compressed)} bytes > max {max_bytes}"
                  f" — keeping anyway (decompressed: {len(raw)} bytes)")
            warn += 1
        else:
            print(f"  OK    {filename}: {len(compressed)} / {max_bytes} bytes"
                  f"  ({num_tiles} tiles → {len(raw)} bytes raw)")
            ok += 1

        with open(path, "wb") as f:
            f.write(compressed)

    print(f"\nDone: {ok} OK, {warn} warnings.  Files in '{OUTPUT_DIR}/'")


if __name__ == "__main__":
    main()
