#!/usr/bin/env python3
"""Linux/macOS/Windows build tool for the ISS Deluxe (USA) disassembly.

  python3 issd.py extract <clean_rom.sfc>       extract assets from your own ROM
  python3 issd.py build [--rom-map ISSD_U]      assemble the ROM
  python3 issd.py patch <clean_rom.sfc> [-o F]  write a .bps patch of the build

Needs asar 1.91 (on PATH, or in the ASAR environment variable) and the "Global"
folder of the SNES ROM Framework placed next to this script.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GAME_DIR = "International_Superstar_Soccer_Deluxe"
GAME = ROOT / GAME_DIR
BUILD = ROOT / "build"
ROM_MD5 = "345ddedcd63412b9373dabb67c11fc05"
ROM_SIZE = 0x200000

# Order matches the main pointer table in AssetPointersAndFiles.asm.
OUTPUT_DIRS = [
    "Graphics", "Graphics/Compressed", "Graphics/DynamicSprites",
    "Tilemaps/Compressed", "Tilemaps/Compressed/Map32", "Palettes",
    "CompressedOAMData", "GarbageData", "SPC700", "SPC700/Music",
    "SPC700/Samples",
]


def die(msg):
    sys.exit(f"error: {msg}")


def asar(*args, cwd):
    exe = os.environ.get("ASAR") or shutil.which("asar")
    if not exe:
        die("asar not found; put it on PATH or set ASAR=/path/to/asar")
    p = subprocess.run([exe, *map(str, args)], cwd=cwd, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode:
        die(f"asar failed:\n{p.stdout[-6000:]}")
    return p.stdout


def pc(addr):
    """LoROM SNES address -> file offset."""
    return ((addr & 0x7F0000) >> 1) | (addr & 0x7FFF)


def load_rom(path, allow_any=False):
    data = Path(path).read_bytes()
    if len(data) == ROM_SIZE + 512:
        print("note: ignoring 512-byte copier header")
        data = data[512:]
    if len(data) != ROM_SIZE:
        die(f"{path}: expected {ROM_SIZE} bytes, got {len(data)}")
    md5 = hashlib.md5(data).hexdigest()
    if md5 != ROM_MD5 and not allow_any:
        die(f"{path}: MD5 is {md5}, expected {ROM_MD5} (clean USA ROM)")
    return data


def asset_list():
    """Yield (folder, filename, kind, segments, end_padding)."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "table.sfc"
        asar("--fix-checksum=off", "--no-title-check", "--define",
             "ROMVer=$0001", "AssetPointersAndFiles.asm", out,
             cwd=GAME / "AsarScripts")
        t = out.read_bytes()

    def r3(snes):
        o = pc(snes)
        return int.from_bytes(t[o:o + 3], "little")

    for n, folder in enumerate(OUTPUT_DIRS, start=1):
        table, count = r3(0x8000 + n * 6), r3(0x8003 + n * 6)
        for i in range(count):
            e = table + i * 12
            start, end = r3(e), r3(e + 3)
            name = t[pc(r3(e + 6)):pc(r3(e + 9))].decode("ascii")
            if start > 0x7FFF:
                yield folder, name, "raw", [(0, start, end)], 0
                continue
            if start > 1:
                die(f"{name}: unsupported extraction type ${start:06X}")
            nseg = t[pc(end)]
            if start == 0:
                segs = [(0, r3(end + 3 + k * 6), r3(end + 6 + k * 6))
                        for k in range(nseg)]
                yield folder, name, "raw", segs, 0
            else:
                pad = int.from_bytes(t[pc(end) + 1:pc(end) + 3], "little")
                segs = [(r3(end + 3 + k * 9), r3(end + 6 + k * 9),
                         r3(end + 9 + k * 9)) for k in range(nseg)]
                yield folder, name, "tpl", segs, pad


def cmd_extract(a):
    rom = load_rom(a.rom, a.allow_any_rom)
    marker = GAME / "AsarScripts" / "AssetsExtracted.txt"
    if marker.exists() and not a.force:
        die("assets already extracted; --force overwrites them AND your edits")
    n = 0
    for folder, name, kind, segs, pad in asset_list():
        if Path(name).name != name:
            die(f"bad asset filename {name!r}")
        blob = bytearray(b"TPL\x02" if kind == "tpl" else b"")
        for skip, s, e in segs:
            s, e = pc(s), pc(e)
            if not 0 <= s <= e <= len(rom):
                die(f"{name}: bad range {s:#x}-{e:#x}")
            blob += bytes(skip) + rom[s:e]
        blob += bytes(pad)
        dest = GAME / folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(blob)
        n += 1
    marker.write_text("extracted\n")
    print(f"extracted {n} assets")


def fix_case():
    """The source says tables/fonts; the folder is Tables/Fonts."""
    want = GAME / "tables" / "fonts" / "TallMenuText.txt"
    if not want.exists():
        (GAME / "tables").mkdir(exist_ok=True)
        (GAME / "tables" / "fonts").symlink_to("../Tables/Fonts")


def cmd_build(a):
    if not (GAME / "AsarScripts" / "AssetsExtracted.txt").exists():
        die("run 'extract' first")
    if not (ROOT / "Global" / "AssembleFile.asm").exists():
        die(f"framework folder missing: {ROOT / 'Global'}")
    if not (GAME / "RomMap" / f"ROM_Map_{a.rom_map}.asm").exists():
        die(f"no RomMap/ROM_Map_{a.rom_map}.asm")
    fix_case()
    BUILD.mkdir(exist_ok=True)
    out = BUILD / f"{a.rom_map}.sfc"
    tmp = BUILD / f"{a.rom_map}.tmp.sfc"
    spc = GAME / "SPC700" / "SPC700DataBlocks_ISSD.bin"
    for f in (tmp, spc):
        f.unlink(missing_ok=True)

    def step(filetype, target, *flags):
        d = []
        for k, v in (("MainFolder", GAME_DIR), ("GameID", "ISSD"),
                     ("ROMID", a.rom_map), ("FileType", filetype)):
            d += ["--define", f"{k}={v}"]
        return asar(*flags, *d, "../Global/AssembleFile.asm", target, cwd=GAME)

    step(0, tmp, "--fix-checksum=on")
    step(4, spc, "--no-title-check")
    step(1, tmp)
    step(2, tmp)
    log = step(3, tmp, "--fix-checksum=off")
    tmp.replace(out)
    data = out.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    if a.verbose:
        print(log)
    print(f"built {out} ({len(data)} bytes, md5 {md5})")
    print("identical to the original USA ROM" if md5 == ROM_MD5
          else "differs from the original USA ROM (expected once you edit)")


def bps(src, dst):
    def num(n):
        o = bytearray()
        while True:
            x = n & 0x7F
            n >>= 7
            if n == 0:
                o.append(0x80 | x)
                return bytes(o)
            o.append(x)
            n -= 1

    out = bytearray(b"BPS1" + num(len(src)) + num(len(dst)) + num(0))
    i, n = 0, len(dst)
    while i < n:
        same = i < len(src) and src[i] == dst[i]
        j = i
        while j < n and (j < len(src) and src[j] == dst[j]) == same:
            j += 1
        out += num(((j - i - 1) << 2) | (0 if same else 1))
        if not same:
            out += dst[i:j]
        i = j
    out += zlib.crc32(src).to_bytes(4, "little")
    out += zlib.crc32(dst).to_bytes(4, "little")
    out += zlib.crc32(out).to_bytes(4, "little")
    return bytes(out)


def cmd_patch(a):
    src = load_rom(a.rom, a.allow_any_rom)
    built = BUILD / f"{a.rom_map}.sfc"
    if not built.exists():
        die("run 'build' first")
    out = Path(a.output or BUILD / f"{a.rom_map}.bps")
    out.write_bytes(bps(src, built.read_bytes()))
    print(f"wrote {out} ({out.stat().st_size} bytes)")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(required=True)
    e = s.add_parser("extract")
    e.add_argument("rom")
    e.add_argument("--force", action="store_true")
    e.set_defaults(f=cmd_extract)
    b = s.add_parser("build")
    b.add_argument("-v", "--verbose", action="store_true")
    b.set_defaults(f=cmd_build)
    d = s.add_parser("patch")
    d.add_argument("rom")
    d.add_argument("-o", "--output")
    d.set_defaults(f=cmd_patch)
    for x in (b, d):
        x.add_argument("--rom-map", default="ISSD_U")
    for x in (e, d):
        x.add_argument("--allow-any-rom", action="store_true",
                       help="skip the MD5 check (testing only)")
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
