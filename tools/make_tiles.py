#!/usr/bin/env python3
"""Turns HollyDelve's tile art into 20 x 20 gray pictures for the Newton.

    python3 tools/make_tiles.py ../HollyDelve [preview.png]

Writes tiles.ns, which build.py joins to NewtonDelve.ns.  Terrain is redrawn
here for a paper-white screen; creatures and items come from gfx/tiles.png.
Each picture has the form that Newton OS 2.1 uses for its own gray icons: 4-bit
'cbits (0 white .. 15 black) after a 16-byte header, and a 1-bit 'mask."""
import re, struct, sys, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SRC = sys.argv[1]; S = 20; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
names = re.findall(r'#HD_T_(\w+) = (\d+)', open(SRC + '/src/tiles.hws').read())
sheet = Image.open(SRC + '/gfx/tiles.png').convert('RGBA')
idx = {n: int(i) for n, i in names}
def cut(n): i = idx[n]; return sheet.crop((i % 16 * 32, i // 16 * 32, i % 16 * 32 + 32, i // 16 * 32 + 32))
BAYER = np.array([[0, 2], [3, 1]]) / 4 - .375

def sprite(n, lift=0.0):
    """gray levels and a mask, with a firm black outline so it stands out on white"""
    a = np.asarray(cut(n)).astype(float); al = a[..., 3] / 255
    y = (a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11) / 255
    im = lambda x: np.asarray(Image.fromarray((x * 255).clip(0, 255).astype(np.uint8)).resize((S, S), Image.LANCZOS)).astype(float) / 255
    A = im(al); Y = im(y * al) / np.maximum(A, .05)
    solid = A > .45
    inner = np.asarray(Image.fromarray((solid * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))) > 0
    v = Y[inner] if inner.sum() > 12 else Y[solid]
    lo, hi = np.percentile(v, 4), np.percentile(v, 96)
    Y = ((Y - lo) / max(hi - lo, .12)).clip(0, 1) * .9 + .1 + lift
    lev = np.round(15 * (1 - Y.clip(0, 1))).astype(int)
    edge = solid & ~inner
    lev[edge] = np.maximum(lev[edge], 12)
    lev[~solid] = 0
    return lev, solid
def blank(v): return np.full((S, S), v, int)
def speck(t, n, v, seed):
    R = random.Random(seed)
    for _ in range(n): t[R.randrange(S), R.randrange(S)] = v
    return t
def lines(t, segs, v, w=1):
    im = Image.fromarray(t.astype(np.uint8)); d = ImageDraw.Draw(im)
    for s in segs: d.line(s, fill=v, width=w)
    return np.asarray(im).astype(int)

T = []                                                  # (name, levels, mask or None)
def add(n, lev, mask=None): T.append((n, np.array(lev), mask))
def over(base, n): lev, m = sprite(n); t = base.copy(); t[m] = lev[m]; return t

def floors(th):
    a, b = blank(0), blank(0)
    if th == 0: return speck(a, 7, 3, 1), speck(b, 9, 4, 2)
    if th == 1:
        g = [((0, 0), (19, 0)), ((0, 10), (19, 10)), ((0, 0), (0, 10)), ((10, 10), (10, 19))]
        return lines(a, g, 3), speck(lines(b, g, 3), 6, 5, 3)
    return lines(speck(a, 5, 3, 4), [((3, 2), (7, 7), (6, 12), (11, 17))], 4), lines(speck(b, 5, 3, 5), [((16, 3), (12, 8), (14, 14))], 4)
def top(th): return speck(speck(blank((11, 12, 13)[th]), 26, (9, 10, 11)[th], 7 + th), 14, 15, 17 + th)
def face(th):
    t = blank((5, 6, 7)[th]); c = 11; t[0:4] = 12; t[4] = 3
    t = lines(t, [((0, 9), (19, 9)), ((0, 14), (19, 14)), ((5, 5), (5, 9)), ((14, 5), (14, 9)), ((9, 10), (9, 14)), ((18, 10), (18, 14)), ((3, 15), (3, 19)), ((13, 15), (13, 19))], c)
    t[19] = 14
    if th == 1: t = lines(t, [((2, 4), (2, 9)), ((8, 4), (8, 12)), ((16, 4), (16, 8))], 9)
    return t
def vein(base, gold):
    t = lines(base, [((0, 15), (5, 11), (9, 13), (15, 7), (19, 5))], 0, 2)
    if gold:
        for x, y in ((5, 11), (10, 12), (15, 7)):
            for r in range(-2, 3): t[max(y + r, 0), max(x - 2 + abs(r), 0):x + 3 - abs(r)] = 1
            t[y, x] = 15
    return t
# order matters: NewtonDelve.ns computes these numbers (see DrawnAs)
TERR = ['FLOORA', 'FLOORB', 'TOP', 'FACE', 'VTOP', 'VFACE', 'GTOP', 'GFACE', 'DOOR', 'OPEN', 'RUBBLE', 'DOWN', 'UP', 'T0', 'T1', 'T2', 'T3', 'T4']
def dim(t): return np.round(np.clip(5 + t * .55, 0, 15)).astype(int)
for d in (0, 1):
    for th in range(3):
        fa, fb = floors(th); to, fc = top(th), face(th)
        got = [fa, fb, to, fc, vein(to, 0), vein(fc, 0), vein(to, 1), vein(fc, 1)]
        for n in ('DOOR', 'DOOROPEN', 'RUBBLE', 'STAIRDN', 'STAIRUP', 'TRAP_PIT', 'TRAP_DART', 'TRAP_GAS', 'TRAP_RUNE', 'TRAP_DOOR'): got.append(over(fa, n))
        for n, t in zip(TERR, got): add('%s%d%s' % (n, th, 'd' * d), dim(t) if d else t)
# the town, always in daylight
R = random.Random(5); g = blank(0)
for _ in range(7): x, y = R.randrange(1, 18), R.randrange(4, 19); g = lines(g, [((x, y), (x - 1, y - 2)), ((x, y), (x + 1, y - 2))], 5)
add('GRASSA', g); f = g.copy()
for x, y in ((5, 5), (14, 12), (7, 15)): f[y - 1:y + 2, x] = 10; f[y, x - 1:x + 2] = 10; f[y, x] = 0
add('GRASSB', f); path = speck(speck(blank(3), 16, 5, 9), 12, 1, 10); add('PATH', path)
t = g.copy(); im = Image.fromarray(t.astype(np.uint8)); d = ImageDraw.Draw(im)
d.rectangle((8, 13, 11, 18), fill=11, outline=15); d.ellipse((2, 1, 17, 14), fill=9, outline=15)
for x, y, v in ((6, 5, 5), (7, 5, 4), (11, 4, 5), (12, 8, 6), (6, 9, 7), (9, 7, 5), (13, 6, 6), (9, 11, 12), (13, 11, 12)): d.rectangle((x, y, x + 1, y + 1), fill=v)
add('TREE', np.asarray(im)); t = blank(5)
add('WATER', lines(t, [((1, 4), (4, 2), (7, 4), (10, 4)), ((11, 9), (14, 7), (17, 9), (19, 9)), ((2, 15), (5, 13), (8, 15), (11, 15))], 11))
t = blank(8)
add('ROOF', lines(t, [((0, 4), (19, 4)), ((0, 9), (19, 9)), ((0, 14), (19, 14)), ((0, 19), (19, 19)), ((5, 0), (5, 4)), ((15, 0), (15, 4)), ((0, 5), (0, 9)), ((10, 5), (10, 9)), ((5, 10), (5, 14)), ((15, 10), (15, 14)), ((0, 15), (0, 19)), ((10, 15), (10, 19))], 13))
wall = speck(blank(1), 8, 3, 11); wall[0:2] = 13; wall[18:] = 9; wall[:, 0] = 12
t = lines(wall, [((5, 5), (14, 5), (14, 13), (5, 13), (5, 5)), ((10, 5), (10, 13)), ((5, 9), (14, 9))], 13); add('HOUSE', t)
for i in range(6):                                      # a door below a round sign
    im = Image.fromarray(wall.astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle((5, 11, 14, 19), fill=9, outline=15); d.point((12, 15), fill=0); d.ellipse((4, 0, 15, 11), fill=0, outline=15)
    if i == 0: d.ellipse((6, 4, 13, 8), fill=6, outline=14)
    if i == 1: d.line((7, 8, 12, 3), fill=14, width=2); d.line((7, 5, 10, 8), fill=14)
    if i == 2: d.polygon((7, 3, 12, 3, 12, 6, 10, 9, 9, 9, 7, 6), fill=8, outline=14)
    if i == 3: d.ellipse((7, 5, 12, 9), fill=10, outline=14); d.rectangle((9, 2, 10, 5), fill=14)
    if i == 4: d.rectangle((7, 3, 12, 8), fill=3, outline=14); d.line((9, 5, 11, 5), fill=14); d.line((9, 7, 10, 7), fill=14)
    if i == 5: d.ellipse((8, 2, 11, 7), fill=8, outline=14); d.rectangle((9, 7, 10, 9), fill=14)
    add('SHOP%d' % i, np.asarray(im))
t = over(path, 'STAIRDN'); add('TOWNDOWN', t)
for n, _ in names:
    if n[:2] in ('I_', 'P_', 'M_'): add(n, *sprite(n))
def burst(n, style):
    yy, xx = np.mgrid[0:S, 0:S] - 9.5; r = np.hypot(xx, yy); m = r < 7
    lev = {0: np.where(r < 3, 0, np.where(r < 5, 6, 12)), 1: np.where(r < 3, 3, np.where((xx + yy) % 3 < 1, 10, 1)), 2: np.where(r < 2.5, 0, np.where(r < 5.5, 1, 14)), 3: np.where(r < 3, 15, np.where(r < 5, 8, 2))}[style]
    add(n, np.where(m, np.round(lev), 0).astype(int), m)
burst('FX_FIRE', 0); burst('FX_COLD', 1); burst('FX_BOLT', 2); burst('FX_MAGIC', 3); add('GRAVE', *sprite('GRAVE'))

HDR = lambda rb: struct.pack('>IHHhhhh', 0, rb, 0, 0, 0, S, S)
def pack4(l): return HDR(12) + b''.join(bytes((r[i] << 4 | r[i + 1]) for i in range(0, S, 2)) + b'\0\0' for r in l.astype(int).tolist())
def pack1(m): return HDR(4) + b''.join(struct.pack('>I', sum(1 << (31 - x) for x in range(S) if r[x])) for r in m)
def hexs(b): h = b.hex().upper(); return '\n'.join('        "%s"' % h[i:i + 96] for i in range(0, len(h), 96))
out = ['// Pictures, made by tools/make_tiles.py from HollyDelve\'s art\n']
out.append("DefConst('kHvBox, {left: 0, top: 0, right: 20, bottom: 20});\n")
for i in range(0, len(T), 1):
    n, l, m = T[i]; assert l.shape == (S, S) and 0 <= l.min() and l.max() <= 15, n
    s = "DefConst('kHvPic%d, {      // %s\n    bounds: kHvBox,\n    colorData: {bitdepth: 4, cbits: MakeBinaryFromHex(\n%s, 'cbits)}" % (i, n, hexs(pack4(l)))
    if m is not None: s += ",\n    mask: {bounds: kHvBox, bits: MakeBinaryFromHex(\n%s, 'bits)}" % hexs(pack1(m))
    out.append(s + '});\n')
out.append("DefConst('kHvPics, [%s]);\n" % ', '.join(('\n    ' if i % 10 == 0 else '') + 'kHvPic%d' % i for i in range(len(T))))
for n in ('GRASSA', 'I_DAGGER', 'P_WARDEN', 'M_RAT', 'FX_FIRE', 'GRAVE', 'I_POTION0'): print(n, [x[0] for x in T].index(n))
open(HERE + '/src/tiles.ns', 'w').write('\n'.join(out) + '\n')
pos = {x[0]: i for i, x in enumerate(T)}
open(HERE + '/tools/tiles.txt', 'w').write('\n'.join('%d %s' % (i, n) for n, i in pos.items()) + '\n')
if len(sys.argv) > 2:
    im = Image.new('L', (18 * 22, (len(T) + 17) // 18 * 22), 128)
    for i, (n, l, m) in enumerate(T):
        a = Image.fromarray((255 - l * 17).astype(np.uint8)); im.paste(a, (i % 18 * 22 + 1, i // 18 * 22 + 1), None)
    im.resize((im.width * 3, im.height * 3), 0).save(sys.argv[2])
print(len(T), 'pictures')
