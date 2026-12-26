"""Paint DOX over every advertising board of a stadium map. Used by boards.py."""
import math
import numpy as np
from PIL import Image, ImageDraw

S = 8                                       # supersampling
# Straight boards: (left, top, width). Slanted right by 5 pixels over 24 rows.
def rep(xs, y, w): return [(x, y, w) for x in xs]
STRAIGHT = [
    rep([143+640*k+120*i for k in range(3) for i in range(5)], 144, 108) + rep([719+1280*k+120*i for k in range(2) for i in range(5)], 848, 108),
    rep([-385, 223, 831, 1439], 128, 572) + [(767, 864, 468), (2207, 864, 572)],
    [(959, 72, 364), (-65, 96, 364), (319, 96, 108), (447, 96, 364), (1471, 96, 364), (1855, 96, 108), (1983, 96, 364),
     (607, 904, 364), (991, 904, 108), (1119, 904, 364), (2143, 904, 364), (2527, 904, 108), (2655, 904, 364), (1631, 928, 364)],
    rep([127, 671, 1215, 1759], 112, 140) + rep([31+544*k+i for k in range(5) for i in (0, -128, -256) if 31+544*k+i > -100], 144, 108)
    + rep([735+576*k+128*i for k in range(4) for i in range(3)], 856, 108) + rep([1151, 1727, 2303, 2879], 888, 140),
    rep([-137, 375, 887, 1399, 1911], 144, 212) + [(1087, 864, 108), (1495, 864, 148), (1919, 864, 108), (2327, 864, 148)] + rep([855, 1239, 1687, 2071, 2519], 880, 212),
    [(879, 120, 108), (1023, 120, 124), (1167, 120, 108)] + [(199+1216*k+x, 152, w) for k in range(2) for x, w in ((0, 116), (136, 108), (280, 124), (416, 116))] + [(1967, 152, 108)]
    + [(783, 824, 108), (927, 824, 124), (1063, 824, 116), (1199, 824, 108), (2183, 824, 116), (2319, 824, 108), (2463, 824, 124), (2599, 824, 116)],
    [(671, 80, 772), (1407, 912, 772)] + rep([223, 351, 479, 1535, 1663, 1791], 112, 108) + rep([959, 1087, 1215, 2271, 2399, 2527], 880, 108),
    rep([127, 1151, 2175], 112, 108) + rep(range(895, 3072, 128), 888, 108),
]
# Signs on the wall of the stand: 112x24, not slanted.
WALL = {0: [(x, 104) for x in range(120, 2425, 256)],
        3: [(x+544*k, 72) for k in range(-1, 5) for x in (368, 496)],
        4: [(x+512*k, 104) for k in range(-1, 7) for x in (152, 280, 536)],
        7: [(x+512*k, 72) for k in range(-1, 7) for x in (248, 504)]}

def lettering(L, H, centres, h):
    im = Image.new("L", (round(L*S), round(H*S)), 0); d = ImageDraw.Draw(im)
    k = h/63; kx = k*1.12; lw = 191*kx; c = 10
    for m in centres:
        ox, oy = m-lw/2, (H-h)/2
        def P(v, f): d.polygon([((ox+a*kx if i % 2 == 0 else oy+a*k)*S) for i, a in enumerate(v)], fill=f)
        P((0,0,57-c,0,57,c,57,63-c,57-c,63,0,63), 255); P((18,15,38,15,40,18,40,45,38,48,18,48), 0)
        P((66+c,0,125-c,0,125,c,125,63-c,125-c,63,66+c,63,66,63-c,66,c), 255); P((85,15,106,15,106,48,85,48), 0)
        P((130,0,152,0,191,63,169,63), 255); P((169,0,191,0,152,63,130,63), 255)
    for y in (1.6, H-1.6): d.line([(3*S, y*S), ((L-3)*S, y*S)], fill=120, width=round(.9*S))
    return np.array(im)

def face(out, O, u, v, L, H, centres, h, mask):
    """out: level per pixel (-1 none, 0..3 = black..white). u, v: steps in pixels per unit of L, H."""
    art = lettering(L, H, centres, h)
    cs = [(O[0]+a*u[0]*L+b*v[0]*H, O[1]+a*u[1]*L+b*v[1]*H) for a in (0, 1) for b in (0, 1)]
    x0, x1 = int(min(c[0] for c in cs))-1, int(max(c[0] for c in cs))+2
    y0, y1 = int(min(c[1] for c in cs))-1, int(max(c[1] for c in cs))+2
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, out.shape[1]), min(y1, out.shape[0])
    if x1 <= x0: return
    q = (np.arange(6)+.5)/6
    yy, xx = np.meshgrid((np.arange(y0, y1)[:, None]+q).ravel(), (np.arange(x0, x1)[:, None]+q).ravel(), indexing="ij")
    det = u[0]*v[1]-u[1]*v[0]; dx, dy = xx-O[0], yy-O[1]
    a = (dx*v[1]-dy*v[0])/det; b = (dy*u[0]-dx*u[1])/det
    ok = (a >= 0) & (a < L) & (b >= 0) & (b < H); val = np.zeros(a.shape)
    val[ok] = art[np.minimum((b[ok]*S).astype(int), art.shape[0]-1), np.minimum((a[ok]*S).astype(int), art.shape[1]-1)]
    sh = (y1-y0, 6, x1-x0, 6); n = ok.reshape(sh).sum((1, 3)); m = val.reshape(sh).sum((1, 3))/np.maximum(n, 1)
    lv = np.clip((m/64).astype(int), 0, 3); s = np.s_[y0:y1, x0:x1]
    on = (n >= 18) & mask[s]; out[s][on] = lv[on]

def centres(w):
    """Letters sit at the same place inside the 8-pixel grid on every board, so the tiles can be shared."""
    n = max(1, round(w/116)); step = 8*round(w/n/8); first = 54+8*round((w-step*(n-1)-108)/16)
    return [first+step*i for i in range(n)]

R2 = math.sqrt(2)
def quad(tl, tr, bl, inset=0):
    """Corners -> origin, steps, size."""
    u = (tr[0]-tl[0], tr[1]-tl[1]); v = (bl[0]-tl[0], bl[1]-tl[1]); L, H = math.hypot(*u), math.hypot(*v)
    u, v = (u[0]/L, u[1]/L), (v[0]/H, v[1]/H)
    return (tl[0]+inset*(u[0]+v[0]), tl[1]+inset*(u[1]+v[1])), u, v, L-2*inset, H-2*inset
UP, DOWN = ((0, 0), (91.5, -23), (7.5, 24)), ((0, 0), (91.5, 23), (-8, 23.5))
def tilted(p, q): return quad(*[(p[0]+c[0], p[1]+c[1]) for c in q], 1.5)
ANGLED = {2: [tilted((841.5, 94), UP), tilted((1355.5, 71), DOWN), tilted((1515.5, 903), DOWN), tilted((2025.5, 926), UP)],
          5: [tilted((760, 150), UP), tilted((1299.5, 127), DOWN)],
          6: [quad((614.5,113.5), (645,83), (626,134), .5), quad((1466.5,83), (1497,113.5), (1456,104), .5),
              quad((1347,883), (1377.5,913.5), (1336,904), .5), quad((2206,913.5), (2237,883), (2217.5,934), .5)]}
# Boards behind the goal lines, at 45 degrees: left end of the top edge, length along x, letter positions along x
def behind(x, y, n=1, step=96, w=77): return [(x+step*i, y+step*i, w, (w/2+.5,)) for i in range(n)]
def bent(x, y): return [(x, y, 192, (39, 103, 167)), (x+336, y+240, 192, (39, 103, 167)), (x+496, y+496, 206, (39, 103, 167))]
GOAL = {0: behind(2106, 187, 6), 1: bent(2050, 139), 3: [(2378, 179, 153, (39, 103)), (2674, 379, 160, (39, 103)), (2802, 603, 160, (39, 103))], 6: bent(2018, 139),
        2: [(2330, 155, 113, (23, 87))] + behind(2458, 283, 4) + [(2842, 667, 113, (23, 87))],
        4: behind(2170, 155, 2) + behind(2426, 347, 2) + behind(2554, 539, 3),
        5: behind(2170, 187, 2) + [(2458, 411, 109, (23, 87)), (218, 475, 109, (23, 87))] + behind(2554, 571, 2),
        7: [(x, y, 90, (47,)) for x, y in ((2454, 186), (2582, 314), (2902, 634), (3030, 762), (150, 186), (278, 314), (598, 634), (726, 762))]
           + [(2774, 410, 154, (47, 111)), (278, 442, 154, (47, 111))]}
SHALLOW = {1: (2242, 333), 3: (2530, 333), 6: (2210, 333)}
GREY, GREY2 = 74, 77                        # colours of the plain boards behind the goals

def paint(n, l1, l2):
    """l1, l2: colour numbers of both layers in screen coordinates (0 = clear in l1). Returns levels (-1 = untouched) and where the boards behind the goals are."""
    out = np.full(l1.shape, -1); solid = l1 % 16 > 0; plain = (l2 == GREY) | solid
    for x, y, w in STRAIGHT[n]: face(out, (x, y), (1, 0), (5/24, 1), w, 24, centres(w), 14.4, solid)
    for x, y in WALL.get(n, []): face(out, (x, y), (1, 0), (0, 1), 112, 24, (56,), 14.4, solid)
    for q in ANGLED.get(n, []):
        O, u, v, L, H = q; face(out, O, u, v, L, H, (L/2,), 14 if L > 60 else 11, plain)
    if n == 3:                              # the ribbon board has a square corner: trim it to the usual shape
        for x, y in [(447+544*k, 144) for k in range(4)]+[(863+576*k, 856) for k in range(4)]:
            z = out[y:y+24, x+100:x+116]; z[(z < 0) & solid[y:y+24, x+100:x+116]] = -2
    touchline = out.copy(); v = (-10/math.hypot(10, 20), 20/math.hypot(10, 20))
    for x, y, w, c in GOAL[n]: face(out, (x-2, y-2), (1/R2, 1/R2), v, w*R2+4, 24.5, [a*R2 for a in c], 13, plain)
    if n in SHALLOW:
        O, u, w, L, H = quad(SHALLOW[n], (SHALLOW[n][0]+145, SHALLOW[n][1]+48), (SHALLOW[n][0]-9, SHALLOW[n][1]+19))
        face(out, O, u, w, L, H+1.5, (), 13, l2 == GREY2)
    return out, out != touchline
