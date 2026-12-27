#!/usr/bin/env python3
"""Converts HollyDelve's src/data.hws into NewtonScript constants, and works out
the line-of-sight tables.     python3 tools/make_data.py ../HollyDelve"""
import re, sys, os
SRC = sys.argv[1]; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t = open(SRC + '/src/data.hws').read()
const = dict(re.findall(r'Const #HD_(\w+) = (\d+)', open(SRC + '/src/const.hws').read()))
pics = {l.split()[1]: int(l.split()[0]) for l in open(HERE + '/tools/tiles.txt')}
q = lambda s: '"%s"' % s
def args(s): return [x.strip() for x in re.findall(r'\s*("[^"]*"|[^,"]+)', s) if x.strip()]
def sy(s): s = s.strip('"'); return "'" + s if s else 'nil'
out = ['// Game data, made by tools/make_data.py from HollyDelve\'s src/data.hws\n']
def const_(n, body): out.append("DefConst('%s, %s);\n" % (n, body))
def strs(n, name):
    m = re.search(r'^%s = \{(.*?)\}\s*$' % name, t, re.M | re.S); const_(n, '[%s]' % ',\n    '.join(q(x) for x in re.findall(r'"([^"]*)"', m.group(1))))
for n, h in (('kHvSlotNames', 'slotname'), ('kHvStatNames', 'statname'), ('kHvPotLooks', 'potcolor'), ('kHvPotKinds', 'pottext'), ('kHvScrWords', 'scrwords'),
             ('kHvWoods', 'wandwood'), ('kHvShopNames', 'shopname'), ('kHvShopTexts', 'shoptext')): strs(n, h)
def frames(name):
    b = t[t.index('\n%s = {' % name):]; b = b[:b.index('\n}')]
    return re.findall(r'^\s+\{(name = .*)\},?\s*$', b, re.M)
def conv(s, keep):
    d = {}
    for k, v in re.findall(r'(\w+) = +(\{[^}]*\}|"[^"]*"|#?\w+|-?\d+)', s): d[k] = v
    o = []
    for k, new in keep:
        v = d[k]
        if v[0] == '{': v = '[' + v[1:-1] + ']'
        elif k == 'eff': v = sy(v)
        elif v.startswith('#HD_T_'): v = str(pics[v[6:]])
        o.append('%s: %s' % (new, v))
    return '    {%s}' % ', '.join(o)
same = lambda s: [(x, x) for x in s.split()]
F = frames('folk'); assert len(F) == 5; const_('kHvFolk', '[\n' + ',\n'.join(conv(x, same('name st hd srch stl xp txt')) for x in F) + '\n]')
C = frames('calling'); assert len(C) == 5; const_('kHvCallings', '[\n' + ',\n'.join(conv(x, same('name st hd mel melg bow bowg dev devg bl realm mlag stl') + [('tile', 'pic'), ('txt', 'txt')]) for x in C) + '\n]')
S = re.findall(r'\{(name = "[^"]*",\s+lv = \d+,\s+mp = .*?)\}', t); assert len(S) == 16
sp = [conv(x, same('name lv mp fail eff pw txt')) for x in S]
const_('kHvSpells', '[\n  [],\n  [\n%s\n  ],\n  [\n%s\n  ]\n]' % (',\n'.join(sp[:8]), ',\n'.join(sp[8:])))
E = re.findall(r'\{name = "([^"]*)", lv = (\d+), cost = (\d+)\}', t); assert len(E) == 9
const_('kHvEgos', '[%s]' % ',\n    '.join('{name: "%s", lv: %s, cost: %s}' % x for x in E))
K = [args(x) for x in re.findall(r'^p_Kind\((.*)\)\s*$', t, re.M)]; KN = [k[0].strip('"') for k in K]
rows = []
for n, cat, tile, lv, cost, wt, a, b, c, eff in K:
    s = 'name: %s, cat: %s, pic: %d, lv: %s, cost: %s, wt: %s, a: %s, b: %s, c: %s' % (n, const[cat[4:]], pics[tile[6:]], lv, cost, wt, a, b, c)
    if eff != '""': s += ', eff: ' + sy(eff)
    rows.append('    {%s}' % s)
const_('kHvKinds', '[\n' + ',\n'.join(rows) + '\n]')
FL = dict(e='erratic', s='still', b='breeds', p='pack', u='undead', g='ghost', d='digs', t='loot', n='unique', o='opens', i='nosleep', f='nofire', c='nocold')
M = [args(x) for x in re.findall(r'^p_Mon\((.*)\)\s*$', t, re.M)]; MN = [m[0].strip('"') for m in M]; rows = []
for n, tile, lv, hn, hs, spd, ac, dn, ds, hits, eff, spell, freq, flags, xp, txt in M:
    s = 'name: %s, pic: %d, lv: %s, hn: %s, hs: %s, spd: %s, ac: %s, dn: %s, ds: %s, hits: %s, freq: %s, xp: %s' % (n, pics[tile[6:]], lv, hn, hs, spd, ac, dn, ds, hits, freq, xp)
    if eff != '""': s += ', eff: ' + sy(eff)
    if spell != '""': s += ', spell: ' + sy(spell)
    s += ''.join(', %s: true' % FL[f] for f in flags.strip('"')) + ', txt: ' + txt
    rows.append('    {%s}' % s)
const_('kHvMons', '[\n' + ',\n'.join(rows) + '\n]')
# numbers of the kinds and creatures the program mentions
u = open(SRC + '/src/ui.hws').read(); st = re.search(r'Local staple = \{(\{.*?\})\}\n', u).group(1)
sh = [re.findall(r'"([^"]*)"', x) for x in re.findall(r'\{([^}]*)\}', st)]; assert len(sh) == 6
const_('kHvStaples', '[%s]' % ', '.join('[%s]' % ', '.join(str(KN.index(x)) for x in y) for y in sh))
for c, n in (('Gold', 'gold'), ('Garnet', 'Cave Garnet'), ('Emerald', 'Deep Emerald'), ('Torch', 'Pitch Torch'), ('Lantern', 'Brass Lantern'), ('Loaf', 'Travel Loaf'), ('Mending', 'Mending'), ('Bell', 'the Homeward Bell'),
             ('Naming', 'Naming'), ('Boots', 'Soft Boots'), ('Sword', 'Short Sword'), ('Jack', 'Leather Jack'), ('Buckler', 'Buckler'), ('Staff', 'Walking Staff'), ('Robe', 'Quilted Robe'), ('Lamplight', 'Lamplight'),
             ('Dagger', 'Paring Dagger'), ('ShortSteps', 'Short Steps'), ('Sling', "Shepherd's Sling"), ('Stone', 'Sling Stone'), ('HuntBow', 'Hunting Bow'), ('Arrow', 'Arrow'), ('Shot', 'Lead Shot')):
    const_('kHvK' + c, str(KN.index(n)))
const_('kHvMBones', str(MN.index('Rattlebones'))); const_('kHvMUmmoth', str(MN.index('Ummoth, the Unlit')))
# experience for each level, in tenths, before the folk's percentage
const_('kHvNeed', '[%s]' % ', '.join(str(int(100 * lv ** 2.2)) for lv in range(0, 31)))
# --- sight.  Cells of the 15 x 13 window, nearest first, as four parallel
# arrays: the cell, and the one or two cells nearer to the middle that light
# must cross to reach it.  An open cell needs the first; a wall either one.
cells = sorted(((max(abs(x), abs(y)), abs(x) + abs(y), y, x) for x in range(-7, 8) for y in range(-6, 7)))[1:]
at = lambda x, y: (y + 6) * 15 + x + 7
o1, o2, o3, o4 = [], [], [], []
for r, _, y, x in cells:
    n = r; fx, fy = x * (n - 1) / n, y * (n - 1) / n
    import math
    rn = lambda v: int(math.copysign(math.floor(abs(v) + .5), v)); lo = lambda v: int(math.copysign(math.floor(abs(v)), v)); hi = lambda v: int(math.copysign(math.ceil(abs(v) - 1e-9), v))
    if abs(x) >= abs(y): p = (rn(fx), rn(fy)); alt = (rn(fx), lo(fy) if rn(fy) != lo(fy) else hi(fy))
    else: p = (rn(fx), rn(fy)); alt = (lo(fx) if rn(fx) != lo(fx) else hi(fx), rn(fy))
    o1.append(at(x, y)); o2.append(at(*p)); o3.append(at(*alt)); o4.append(y * 96 + x)
A = lambda a: '[\n%s\n]' % ',\n'.join('    ' + ', '.join(map(str, a[i:i + 20])) for i in range(0, len(a), 20))
const_('kHvSightCell', A(o1)); const_('kHvSightVia', A(o2)); const_('kHvSightAlt', A(o3)); const_('kHvSightStep', A(o4))
tf = lambda S: '[' + ', '.join('true' if i in S else 'nil' for i in range(64)) + ']'
const_('kHvSolid', tf({1, 2, 3, 4, 5, 7, 8, 9, 33, 34, 35, 36})); const_('kHvOpaque', tf({1, 2, 3, 4, 5, 7, 8, 9, 35, 36})); const_('kHvRock', tf({1, 2, 3, 7, 9}))
po = [0] * 64
for f, n in {4: 'RUBBLE0', 5: 'DOOR0', 8: 'DOOR0', 6: 'OPEN0', 10: 'DOWN0', 11: 'UP0', 12: 'T00', 13: 'T10', 14: 'T20', 15: 'T30', 16: 'T40', 30: 'GRASSA', 31: 'GRASSB', 32: 'PATH', 33: 'TREE', 34: 'WATER', 35: 'ROOF', 36: 'HOUSE'}.items(): po[f] = pics[n]
for i in range(6): po[40 + i] = pics['SHOP%d' % i]
const_('kHvPicOf', str(po))
for c, n in (('TownDown', 'TOWNDOWN'), ('Potion', 'I_POTION0'), ('Fire', 'FX_FIRE'), ('Cold', 'FX_COLD'), ('Bolt', 'FX_BOLT'), ('Magic', 'FX_MAGIC'), ('Stone', 'I_STONE'), ('Lamp', 'I_LANTERN'), ('Grave', 'GRAVE')): const_('kHvPic' + c, str(pics[n]))
const_('kHvCast', str([pics[n] for n in 'M_UMMOTH M_ELDERDRAKE M_HEXER M_KNOCKER M_BONES M_ORB P_WARDEN P_LAMP P_WITCH P_SNEAK P_FOREST I_LANTERN'.split()]))
assert pics['FLOORA1'] == 18 and pics['FLOORA0d'] == 54
n = 96 * 56 * 2
const_('kHvBlank', "MakeBinaryFromHex(\n%s, 'binary)" % '\n'.join('    "%s"' % ('0' * min(96, n - i)) for i in range(0, n, 96)))
open(HERE + '/src/data.ns', 'w').write('\n'.join(out)); print(len(K), 'kinds', len(M), 'creatures')
