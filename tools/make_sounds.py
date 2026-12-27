"""Writes the sounds as NewtonScript constants (unsigned 8-bit samples).   python3 tools/make_sounds.py > sounds.ns"""
import math, random
RATE = 11013.215
def const(name, v):
    v = bytes(max(0, min(255, int(128 + x))) for x in v); v += b'\x80' * (-len(v) % 4); h = v.hex().upper()
    return ("DefConst('%s, {\n    sndFrameType: 'simpleSound,\n    samples: MakeBinaryFromHex(\n%s, 'samples),\n"
            "    samplingRate: 11013.215,\n    dataType: 1,\n    compressionType: 0\n});\n\n") % (name, '\n'.join('    "%s"' % h[i:i + 96] for i in range(0, len(h), 96)))
random.seed(3); w = 2 * math.pi / RATE
def thud(n, f, noise, amp):
    lp = 0; o = []
    for i in range(n):
        e = (1 - i / n) ** 2; lp += (random.uniform(-1, 1) - lp) * .35
        o.append(amp * e * (math.sin(i * w * f * (1 - .4 * i / n)) * (1 - noise) + lp * noise * 1.8))
    return o
print('// Sounds, made by tools/make_sounds.py\n')
print(const('kHvHitSnd', thud(900, 190, .7, 80)), end='')
print(const('kHvHurtSnd', thud(1700, 95, .35, 110)), end='')
print(const('kHvGladSnd', [85 * (1 - i / 1100) * math.sin(i * w * f) for f in (392, 523, 659, 784) for i in range(1100)]), end='')
print(const('kHvDoomSnd', [95 * (1 - i / 2600) * (math.sin(i * w * f) + .4 * math.sin(i * w * f * 1.5)) / 1.3 for f in (196, 165, 131) for i in range(2600)]), end='')
