"""The game's compressed data format: 1 KB window, see CODE_80BBA6 in the disassembly."""

def pc(a): return (a & 0x7F0000) >> 1 | a & 0x7FFF

def swap(d, back):
    """Tiles can be stored with each bit plane's 8 bytes together."""
    o = bytearray(len(d))
    for i in range(0, len(d), 16):
        for k in range(8):
            if back: o[i+k], o[i+8+k] = d[i+2*k], d[i+2*k+1]
            else: o[i+2*k], o[i+2*k+1] = d[i+k], d[i+8+k]
    return bytes(o)

def unpack(rom, a):
    """-> data, packed size, True if stored by bit plane"""
    o = pc(a); h = rom[o] | rom[o+1] << 8; end = o+(h & 0x7FFF); i = o+2; out = bytearray(1024)
    while i < end:
        c = rom[i]; i += 1
        if c < 0x80:
            p = ((c << 8 | rom[i])-0x3DF) & 1023; i += 1; d = (len(out)-p-1) % 1024+1
            for _ in range((c >> 2)+2): out.append(out[-d])
        elif c < 0xA0: n = c & 31; out += rom[i:i+n]; i += n
        elif c < 0xC0:
            for _ in range((c & 31)+2): out += bytes((0, rom[i])); i += 1
        elif c < 0xE0: out += bytes([rom[i]])*((c & 31)+2); i += 1
        elif c < 0xFF: out += bytes((c & 31)+2)
        else: out += bytes(rom[i]+2); i += 1
    if i != end: raise ValueError(f"bad data at ${a:06X}")
    d = bytes(out[1024:])
    return (swap(d, False) if h & 0x8000 else d), h & 0x7FFF, h >> 15

def pack(d, planes=0):
    """Smallest encoding (dynamic programming over every command)."""
    if planes: d = swap(d, True)
    n = len(d); w = bytes(1024)+d; best = [0]*(n+1); op = [None]*n
    for i in range(n-1, -1, -1):
        p = i+1024; c = []
        for k in range(1, min(31, n-i)+1): c.append((1+k+best[i+k], 0, k, 0))
        z = 0
        while z < min(257, n-i) and d[i+z] == 0: z += 1
        for k in range(2, z+1): c.append(((1 if k <= 32 else 2)+best[i+k], 1, k, 0))
        z = 0
        while z < min(33, n-i) and d[i+z] == d[i]: z += 1
        for k in range(2, z+1): c.append((2+best[i+k], 2, k, 0))
        k = 0
        while k < 33 and i+2*k+1 < n and d[i+2*k] == 0:
            k += 1
            if k > 1: c.append((1+k+best[i+2*k], 3, k, 0))
        k, at = 1, p-1023
        while k < min(33, n-i) and (j := w.find(w[p:p+k+1], at, p+k)) >= 0:
            k += 1; at = j; c.append((2+best[i+k], 4, k, j & 1023))
        best[i], *op[i] = min(c)
    o = bytearray(); i = 0
    while i < n:
        t, k, j = op[i]
        if t == 0: o.append(0x80+k); o += d[i:i+k]
        elif t == 1: o += bytes([0xE0+k-2]) if k <= 32 else bytes([0xFF, k-2])
        elif t == 2: o += bytes([0xC0+k-2, d[i]])
        elif t == 3: o.append(0xA0+k-2); o += d[i+1:i+2*k:2]; i += k
        else: v = (j+0x3DF) & 1023; o += bytes([k-2 << 2 | v >> 8, v & 255])
        i += k
    return (len(o)+2 | planes << 15).to_bytes(2, "little")+bytes(o)
