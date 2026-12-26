#!/usr/bin/env python3
"""Write tables.asm for scorer_view.asm: the ball drawings, the flight path and the keeper's dive.

keeper.json lists the pieces of six keeper poses: x, y on screen and where the game keeps
that 8x8 tile (below 8000 = offset inside the packed pose graphics at $9EBBD8).
Needs numpy.
"""
import json, math
from pathlib import Path
import numpy as np
H = Path(__file__).parent
SIZES = [48, 40, 32, 26, 20, 16, 12, 9, 7]                  # ball diameters in pixels, near to far
FLIGHT, FAR = 34, 7                                         # frames in the air; the goal is 1+FAR times further away
DARK, WHITE, GREY = 1, 2, 3

def ball(d, turn):
    """One ball in a box of whole 16x16 cells. Pentagons sit on a turning sphere."""
    n = 3 if d > 32 else 2 if d > 16 else 1
    c = (n*16-1)/2; r = d/2; im = np.zeros((n*16, n*16), np.uint8)
    g = (1+5**.5)/2; v = np.array([p for a in (-1, 1) for b in (-g, g) for p in ((0, a, b), (a, b, 0), (b, 0, a))])/math.hypot(1, g)
    s, k = math.sin(turn), math.cos(turn); v = v @ np.array([[1, 0, 0], [0, k, -s], [0, s, k]])
    for y in range(n*16):
        for x in range(n*16):
            px, py = (x-c)/r, (y-c)/r; q = px*px+py*py
            if q > 1: continue
            near = (v @ np.array([px, py, math.sqrt(1-q)])).max()
            im[y, x] = DARK if near > .925 else GREY if q > .86 or px+py > .85 else WHITE
    return im
def bits(t): return bytes(int("".join(str(p >> b & 1) for p in row), 2) for row in t for b in (0, 1))

cells, first = [], []
for i, d in enumerate(SIZES):
    im = ball(d, .5+i*.8); n = len(im)//16; first.append((len(cells), n))
    cells += [im[y*16:y*16+16, x*16:x*16+16] for y in range(n) for x in range(n)]
yy, xx = np.mgrid[:16, :16]
shadow = len(cells); cells.append((((xx-7.5)/7)**2+((yy-7.5)/2.4)**2 <= 1).astype(np.uint8))
rows = -(-len(cells)//8); sheet = np.zeros((rows*16, 128), np.uint8)
for i, c in enumerate(cells): sheet[i//8*16:i//8*16+16, i%8*16:i%8*16+16] = c
gfx = b"".join(bits(sheet[y:y+8, x:x+8]) for y in range(0, rows*16, 8) for x in range(0, 128, 8))
tile = lambda c: c%8*2+c//8*32
poses = json.loads((H/"keeper.json").read_text())
out = ["; Made by make_tables.py", f"!BallTiles = {len(gfx)//16}", f"!FlightFrames = {FLIGHT}", f"!Shadow = {tile(shadow)}"]
db = lambda name, b: out.append(name+":\n"+"\n".join("    db "+",".join(f"${x&255:02X}" for x in b[i:i+24]) for i in range(0, len(b), 24)))
db("BallFirst", [f for f, n in first]); db("BallCells", [n for f, n in first]); db("CellTile", [tile(i) for i in range(len(cells))])
size, w, arc = [], [], []
for f in range(FLIGHT):
    t = f/(FLIGHT-1); z = 1/(1+FAR*t); d = SIZES[0]*z
    size.append(min(range(len(SIZES)), key=lambda i: abs(math.log(SIZES[i]/max(d, 7)))))
    w.append(round(255*(1-z)*(1+FAR)/FAR)); arc.append(round(26*math.sin(math.pi*t)*z))
db("FlightSize", size); db("FlightWeight", w); db("FlightArc", arc)
dive = [(1, 6), (2, 5), (3, 11), (4, 8), (5, 1)]            # pose, frames
kp, kx, kr = [], [], []; total = sum(n for p, n in dive)-1; i = 0
for p, n in dive:
    for _ in range(n):
        t = i/total; kp.append(p); kx.append(round(255*min(1, t*1.15)**.8)); kr.append(round(255*math.sin(math.pi*min(1, t*1.05)))); i += 1
db("DivePose", kp); db("DiveReach", kx); db("DiveRise", kr); out.append(f"!DiveFrames = {len(kp)}")
start, n = [], 0
for p in poses: start.append(n); n += len(p)
db("PoseStart", start+[n]); flat = [q for p in poses for q in p]
db("PieceX", [q[0] for q in flat]); db("PieceY", [q[1] for q in flat])
out.append(f"!Pieces = {len(flat)}")
(H/"tables.asm").write_text("\n".join(out)+"\n")
g = ["; Made by make_tables.py: the ball in nine sizes and its shadow, 2 bits per pixel", "BallGfx:"]
g += ["    db "+",".join(f"${x:02X}" for x in gfx[i:i+32]) for i in range(0, len(gfx), 32)]
g.append("PieceSource:                    ; where the game keeps the keeper's tiles")
for q in flat:
    a = int(q[2], 16); g.append(f"    dl ${a if a > 0xFFFF else 0x7F0000+a:06X}")
(H/"ball.asm").write_text("\n".join(g)+"\n")
print("ball", len(gfx), "bytes,", len(cells), "cells; keeper", len(flat), "tiles")
if __name__ == "__main__" and __import__("sys").argv[1:]:
    from PIL import Image
    Image.fromarray(np.array([[60, 160, 60], [30, 30, 40], [250, 250, 250], [170, 170, 185]], np.uint8)[sheet]).resize((512, rows*64), 0).save(__import__("sys").argv[1])
