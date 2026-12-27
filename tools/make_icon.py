"""Draws the Extras icon and saves it as PNG, PICT and a Mac resource file.

    python3 tools/make_icon.py <another Newton app's icon folder> <its name>

The PICT headers and color tables come from that app's icon files."""
import struct, sys, os
from PIL import Image, ImageDraw
src, name = sys.argv[1:3]; here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/icon/'
S = 8; im = Image.new('L', (32 * S, 32 * S), 255); d = ImageDraw.Draw(im)
P = lambda *a, **k: d.polygon([x * S for x in a], **k)
O = lambda a, b, c, e, f: d.ellipse([a * S, b * S, c * S, e * S], fill=f)
# a lantern in a dark arch
O(1, 1, 31, 31, 0); d.rectangle([1 * S, 15 * S, 31 * S - 1, 31 * S], fill=0)
O(5, 6, 27, 28, 255); d.rectangle([5 * S, 17 * S, 27 * S - 1, 31 * S - 1], fill=255)
d.arc([12 * S, 8 * S, 20 * S, 16 * S], 180, 360, fill=0, width=S); P(10, 15, 22, 15, 19, 12, 13, 12, fill=0)
d.rectangle([11 * S, 15 * S, 21 * S - 1, 27 * S - 1], fill=0); d.rectangle([12 * S, 16 * S, 20 * S - 1, 25 * S - 1], fill=255)
O(14, 17.5, 18, 25, 0); O(15.2, 21, 16.8, 24, 255); d.rectangle([9 * S, 26 * S, 23 * S - 1, 28 * S], fill=0)
im = im.resize((32, 32), Image.BOX).point(lambda v: 255 if v > 127 else 0); im.save(here + 'NewtonDelve-icon.png')
dark = lambda x, y: im.getpixel((x, y)) == 0
# the mask covers everything inside the outline
out = im.copy()
for c in ((0, 0), (31, 0), (0, 31), (31, 31), (16, 1)):
    if out.getpixel(c) == 255: ImageDraw.floodfill(out, c, 128)
inside = lambda x, y: out.getpixel((x, y)) != 128

def split(p):
    """a PICT's bytes before the pixel rows, its rows, and the bytes after"""
    i = p.index(b'\x98\x80\x20'); i = p.index(b'\0\0\0\0\0\x20\0\x20' * 2, i + 11) + 18; j = i; rows = []
    for _ in range(32):
        n = p[j]; q = p[j + 1:j + 1 + n]; j += 1 + n; row = b''; k = 0
        while k < n:
            c = q[k]
            if c < 128: row += q[k + 1:k + 2 + c]; k += 2 + c
            else: row += q[k + 1:k + 2] * (257 - c); k += 2
        assert len(row) == 32; rows.append(row)
    return p[:i], rows, p[j:]
def build(p, on):
    a, rows, _ = split(p); used = sorted(set(b''.join(rows)))
    white, black = (0, 255) if max(used) > 1 else (1, 0)      # the PICT file has its own two colors
    body = b''.join(b'\x21\x1f' + bytes(black if on(x, y) else white for x in range(32)) for y in range(32))
    p = a + body; p += b'\0' * (len(p) % 2) + b'\0\xff'
    return struct.pack('>H', len(p) & 0xffff) + p[2:]
old = open('%s/%s-icon.pict' % (src, name), 'rb').read()
open(here + 'NewtonDelve-icon.pict', 'wb').write(old[:512] + build(old[512:], dark))
r = open('%s/.rsrc/%s Icons' % (src, name), 'rb').read(); o, m, dl, ml = struct.unpack('>IIII', r[:16]); mp = r[m:m + ml]
data = b''; offs = []; at = o
for i in range(2):
    n = struct.unpack('>I', r[at:at + 4])[0]; p = build(r[at + 4:at + 4 + n], (dark, inside)[i]); at += 4 + n
    offs.append(len(data)); data += struct.pack('>I', len(p)) + p
new = mp.replace(name.encode(), b'NewtonDelve')
refs = mp.index(b'PICT') + 8; new = bytearray(new)
for i in range(2): new[refs + 12 * i + 5:refs + 12 * i + 8] = offs[i].to_bytes(3, 'big')
first = b'NewtonDelve icon'; second = first + b'!'
names = bytes([len(first)]) + first + bytes([len(second)]) + second
base = struct.unpack('>H', mp[26:28])[0]; new = new[:base] + names
new[refs + 12 + 2:refs + 12 + 4] = struct.pack('>H', 1 + len(first))
head = struct.pack('>IIII', o, o + len(data), len(data), len(new)); new[:16] = head
for f in ('.rsrc', '.finf'): os.makedirs(here + f, exist_ok=True)
open(here + '.rsrc/NewtonDelve Icons', 'wb').write(head + r[16:o] + data + new)
open(here + '.finf/NewtonDelve Icons', 'wb').write(open('%s/.finf/%s Icons' % (src, name), 'rb').read())
open(here + 'NewtonDelve Icons', 'wb').close()
