"""Plays NewtonDelve in the simulated Newton.

    python3 tests/test_game.py [-p] [-n games] [-c calling] [picture folder]

-p tests NewtonDelve.pkg instead of the source.  First the rules are tried one
by one, then a robot delver of every calling plays whole games, and what must
always be true is checked after each move."""
import sys, time, textwrap
import newton
from newton import *
if '-p' in sys.argv: sys.argv.remove('-p'); newton.PKG = os.path.join(HERE, '..', 'NewtonDelve.pkg')
GAMES = 3
if '-n' in sys.argv: i = sys.argv.index('-n'); GAMES = int(sys.argv[i + 1]); del sys.argv[i:i + 2]
ONLY = range(5)
if '-c' in sys.argv: i = sys.argv.index('-c'); ONLY = [int(sys.argv[i + 1])]; del sys.argv[i:i + 2]
PICS = sys.argv[1] if len(sys.argv) > 1 else None
CALL = ['Warden', 'Lamplighter', 'Hedgewitch', 'Sneak', 'Forester']
SOLID = {1, 2, 3, 4, 5, 7, 8, 9, 33, 34, 35, 36}

class G:
    """gS with plain attribute access"""
    def __init__(s, n): s.__dict__['n'] = n
    def __getattr__(s, k): return s.n.v('gS')[sym(k)]
    def __setattr__(s, k, v): s.n.v('gS')[sym(k)] = v
g = lambda f, k: f.get(sym(k))
def const(n, name):
    x = n.ip.g.get(name.lower()); return x if x is not None else n.ip.get(n.base, sym(name))
def start(n, call=0, folk=0, name=None):
    n.click('New')
    if n.confirms: n.answer('yes')
    n.row(folk); n.row(call); n.row(0); n.run(200); sl = n.slips[-1]
    if name: n.field(sl, 'Name', name)
    n.click('Begin', sl); ok(n); return G(n)
def ok(n): e = getattr(n.ip, 'errors', []); assert not e, e
def text(n, key): return n.v('views')[sym(key)].get(sym('text'), '')
def page(n): v = n.v('gPageView'); return v.get(sym('text'), '') if v else ''
def lines(x, w=48): return sum(max(1, len(textwrap.wrap(l, w))) for l in x.rstrip().replace('\r', '\n').split('\n'))
def pages(n):
    """reads the open window through, checking that each page fits"""
    out = []
    while n.v('gTextSlip'):
        out.append(page(n)); assert lines(page(n)) <= 14, page(n)
        sl = n.v('gTextSlip'); n.click(next(b for b in ('Next', 'OK') if any(n.ip.get(k, sym('text')) == b for k in sl[sym('kids')])), sl)
    return out
def do(n, m, *a): return n.ip.send(n.base, m, list(a))
def kind(n, name): return next(i for i, k in enumerate(const(n, 'kHvKinds')) if g(k, 'name') == name)
def beast(n, name): return next(i for i, k in enumerate(const(n, 'kHvMons')) if g(k, 'name') == name)
def what(s, x, y): return s.map[y * 96 + x] & 63

def check(n):
    """what must always be true"""
    ok(n); s = G(n)
    if n.v('gS') is None: return
    who = n.v('gWho'); K = const(n, 'kHvKinds'); assert len(s.map) == 5376
    assert 0 <= s.hp <= s.mhp and 0 <= s.mp <= s.mmp and s.gold >= 0 and s.xp >= 0 and 0 <= s.food <= 15000, (s.hp, s.mhp, s.mp, s.mmp, s.gold, s.food)
    if s.hp <= 0: return
    assert what(s, s.x, s.y) not in SOLID, ('in the rock', what(s, s.x, s.y))
    seen = set()
    for i, m in enumerate(s.mons):
        x, y = g(m, 'x'), g(m, 'y'); assert g(m, 'hp') > 0 and (x, y) not in seen and (x, y) != (s.x, s.y); seen.add((x, y))
        assert who[y * 96 + x] == i + 1, 'creature not where it should be'
        t = const(n, 'kHvMons')[g(m, 't')]
        if not g(t, 'ghost'): assert what(s, x, y) not in SOLID, (g(t, 'name'), what(s, x, y))
    assert sum(1 for b in who if b) == len(s.mons)
    cells = set()
    for it in s.things: c = (g(it, 'x'), g(it, 'y')); assert c not in cells and what(s, *c) not in SOLID | {40, 41, 42, 43, 44, 45} or g(K[g(it, 'k')], 'cat') is None, (c, what(s, *c)); cells.add(c)
    assert len(s.pack) <= 22 and all(g(it, 'n') > 0 for it in s.pack)
    for i, it in enumerate(s.worn): assert it is None or g(K[g(it, 'k')], 'cat') == i
    ks = [g(K[g(it, 'k')], 'cat') * 1000 + g(it, 'k') for it in s.pack]; assert ks == sorted(ks), 'pack out of order'

def reach(s, everything=False):
    """cells that can be walked to, hidden and locked doors and rubble included"""
    q = [(s.x, s.y)]; been = set(q)
    while q:
        x, y = q.pop()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                c = (x + dx, y + dy)
                if c not in been and (what(s, *c) not in SOLID or what(s, *c) in (4, 5, 7, 8)): been.add(c); q.append(c)
    return been

def arena(n, s, w=9, h=7):
    """an empty lit room round the delver"""
    n.base[sym('gs')][sym('depth')] = 1; do(n, 'ClearLevel'); s.x, s.y = 40, 20
    for y in range(20 - h, 21 + h):
        for x in range(40 - w, 41 + w): s.map[y * 96 + x] = 128
    s.rooms.append(F(x=40 - w, y=20 - h, w=2 * w + 1, h=2 * h + 1, kind=0)); do(n, 'LookOut')
def put(n, s, name, x, y, asleep=None):
    assert do(n, 'PlaceOne', beast(n, name), x, y, asleep); return s.mons[-1]

def test_rules():
    n = Newton(seed=3); n.shot('/dev/null') if 0 else None
    for b in n.buttons():
        if b not in ('New', 'X', 'Hall'): n.click(b)
    n.tap if 0 else None; ok(n); n.click('Hall'); pages(n)
    s = start(n, 0, 3, 'Brannoch'); check(n); assert s.name == 'Brannoch' and s.depth == 0
    names = lambda: [do(n, 'ItemName', it) for it in s.pack]
    assert names() == ['2 Pitch Torches (2500 turns)', '2 Potions of Mending', 'Scroll of the Homeward Bell', '3 Travel Loaves'], names()
    # every shop can be reached from the start, buys and sells
    for shop in range(6):
        c = s.map.index(bytes([40 + shop + 192])); x, y = c % 96, c // 96; do(n, 'GoTo', x, y); n.run(9000); ok(n)
        assert n.v('gList') is not None, ('shop', shop, s.x, s.y); assert (s.x, s.y) == (x, y + 1)
        s.gold = 5000; gold = s.gold; have = sum(g(i, 'n') for i in s.pack); n.row(3 if shop == 5 and len(n.v('gList')[sym('rows')]) > 3 else 0); check(n)
        if shop != 5: assert s.gold < gold and sum(g(i, 'n') for i in s.pack) > have, shop
        n.click('Sell', n.slips[-1]); n.row(0); ok(n)
        if len(n.v('gList')[sym('rows')]) > 8: n.click('More', n.slips[-1])
        n.click('Buy', n.slips[-1]); n.close(n.slips[-1]); check(n); assert n.v('gList') is None
    # the pack: wear, take off, drop, not picked up again by exploring
    n.click('Pack'); k = len(n.v('gList')[sym('rows')]); n.click('Worn', n.slips[-1]); n.row(0); assert not n.slips and s.worn[0] is None; check(n)
    i = next(i for i, x in enumerate(names()) if 'Short Sword' in x); n.click('Pack'); n.row(i); n.row(0); assert s.worn[0] is not None; check(n)
    n.click('Pack'); n.row(len(s.pack) - 1); n.row(1); assert len(s.things) == 1 and g(s.things[0], 'left'); check(n)
    # levels: everything joined up, on every depth, with stairs
    for d in list(range(1, 21)) * 2:
        do(n, 'Travel', d, n.rng.randrange(3)); check(n); r = reach(s)
        fl = [(i % 96, i // 96) for i, b in enumerate(s.map) if b & 63 in (0, 6, 10, 11, 12, 13, 14, 15, 16, 22, 23, 24, 25, 26)]; assert len(fl) > 90
        assert all(c in r for c in fl if what(s, *c) in (10, 11)), 'stairs cut off'; assert sum(1 for c in fl if c not in r) < 40
        assert (d == 20) != any(b & 63 == 10 for b in s.map) and any(b & 63 == 11 for b in s.map)
        assert (d == 20) == any(g(m, 't') == beast(n, 'Ummoth, the Unlit') for m in s.mons)
        assert 8 <= len(s.mons) < 90 and len(s.things) > 8
    # sight: symmetrical enough, walls seen, nothing through walls
    arena(n, s); vis = n.v('gVis'); assert all(vis), 'an empty lit room should be seen whole'
    for y in range(13, 28): s.map[y * 96 + 43] = 129
    do(n, 'LookOut'); assert do(n, 'CanSee', 43, 20) and not do(n, 'CanSee', 44, 20) and not do(n, 'CanSee', 46, 15)
    s.map[20 * 96 + 43] = 128; do(n, 'LookOut'); assert do(n, 'CanSee', 46, 20)
    arena(n, s); s.map[:] = bytes(b & 127 for b in s.map); s.light = 2; do(n, 'LookOut'); assert sum(1 for v in n.v('gVis') if v) == 25
    # whatever is in sight can be shot
    for q in range(30):
        do(n, 'Travel', 1 + q % 18, 0)
        for m in s.mons:
            x, y = g(m, 'x'), g(m, 'y')
            if do(n, 'InSight', x, y) and what(s, x, y) not in SOLID: assert do(n, 'Shot', x, y, 14)[-1] == y * 96 + x
    # fighting, and experience
    s.mhp = s.hp = 500; arena(n, s); m = put(n, s, 'Cellar Rat', 41, 20); xp = s.xp; kills = s.kills
    for _ in range(40):
        if s.kills == kills: n.tap(41, 20) if s.mons and g(s.mons[0], 'x') == 41 and g(s.mons[0], 'y') == 20 else n.tap(s.x, s.y); check(n)
    assert s.kills == kills + 1 and s.xp > xp and not s.mons
    # creatures come round corners, open doors only if they can
    arena(n, s); s.map[:] = bytes([1 | 0]) * 5376
    for x in range(30, 41): s.map[20 * 96 + x] = 128
    for y in range(20, 26): s.map[y * 96 + 30] = 128
    s.map[22 * 96 + 30] = 5 | 128; do(n, 'LookOut'); rat = put(n, s, 'Cellar Rat', 30, 25); rat[sym('slp')] = 0
    for _ in range(30): n.tap(s.x, s.y); check(n)
    assert g(rat, 'y') > 22; rat[sym('hp')] = 0; do(n, 'Bury'); kn = put(n, s, 'Iron Knocker', 30, 25); kn[sym('slp')] = 0
    for _ in range(25): n.tap(s.x, s.y); s.hp = 500; check(n)
    assert max(abs(g(kn, 'x') - s.x), abs(g(kn, 'y') - s.y)) == 1, 'the knocker should have arrived'
    # every kind of item can be used
    K = const(n, 'kHvKinds')
    for i, k in enumerate(K):
        cat = g(k, 'cat')
        if cat == 15: continue
        for known in (True, None):
            arena(n, s); s.hp = s.mhp = 900; s.food = 5000; s.pack.clear(); s.known[i] = known; s.conf = s.blind = s.held = s.poison = s.recall = 0; s.depth = 1
            for j in range(10):
                if s.worn[j] is not None: s.worn[j][sym('cur')] = None
            m = put(n, s, 'Basalt Golem', 44, 20); put(n, s, 'Cellar Rat', 45, 22, True)
            do(n, 'Give', do(n, 'NewItem', i, 1)); do(n, 'Give', do(n, 'NewItem', kind(n, 'Oak Shield'), 1)); at = next(j for j, it in enumerate(s.pack) if g(it, 'k') == i)
            s.dev = 500; n.click('Pack'); n.row(at); n.row(0); check(n)
            if n.v('gList') is not None: n.row(0); check(n)
            if n.v('gAim') is not None:
                if g(n.v('gAim'), 'need') == 'side': n.tap(s.x + 1, s.y)
                else: n.click('Cast')
            check(n); assert n.v('gAim') is None and n.v('gList') is None, g(k, 'name')
            if cat in (11, 12): assert not any(g(it, 'k') == i for it in s.pack), (g(k, 'name'), 'not used up')
            if cat < 10: assert g(s.worn[cat], 'k') == i
    # an unknown scroll that asks for something is used up even if you decline
    for name in ('Naming',):
        arena(n, s); s.pack.clear(); i = kind(n, name); s.known[i] = None; do(n, 'Give', do(n, 'NewItem', i, 1)); do(n, 'Give', do(n, 'NewItem', kind(n, 'Oak Shield'), 1)); s.conf = s.blind = 0
        n.click('Pack'); n.row(next(j for j, it in enumerate(s.pack) if g(it, 'k') == i)); n.row(0); assert n.v('gList'); n.click('Cancel', n.slips[-1]); n.run(100); check(n)
        assert s.known[i] and len(s.pack) == 1
        s.pack.clear(); do(n, 'Give', do(n, 'NewItem', i, 1)); do(n, 'Give', do(n, 'NewItem', kind(n, 'Oak Shield'), 1)); n.click('Pack'); n.row(1); n.row(0); n.click('Cancel', n.slips[-1]); n.run(100); assert len(s.pack) == 2
    # every creature gets to do its worst
    for i, t in enumerate(const(n, 'kHvMons')):
        for q in range(3):
            arena(n, s); s.hp = s.mhp = 3000; s.dead[i] = None; s.conf = s.blind = s.held = 0; m = put(n, s, g(t, 'name'), 42, 20 + q)
            for _ in range(14):
                s.hp = 3000
                if s.x == 40: n.tap(s.x, s.y); check(n)
                else: n.tap(s.x, s.y); check(n)
    # digging
    s.conf = s.blind = 0; arena(n, s, 1, 1); s.dig = 0; s.worn[0] = do(n, 'NewItem', kind(n, 'Deepdelver Pick'), 1); do(n, 'Recalc'); n.click('Dig'); n.tap(39, 20); check(n)
    for _ in range(40):
        if what(s, 38, 20) == 1:
            n.click('Dig'); n.tap(s.x - 1, s.y); check(n)
            if s.x > 39: n.tap(39, 20)
    assert what(s, 38, 20) == 0
    # the bell takes you home and back
    do(n, 'Travel', 3, 0); s.recall = 2; s.deep = 3; s.held = 0
    for _ in range(4):
        s.hp = s.mhp
        if s.depth: n.tap(s.x, s.y); check(n)
    assert s.depth == 0; s.recall = 2; n.tap(s.x, s.y); n.tap(s.x, s.y); assert s.depth == 3; check(n)
    # stairs: tapped from afar, from beside and from on top; and by button
    def at_mine(): s.mons.clear(); do(n, 'Travel', 0, 0); s.hp = s.mhp; s.conf = s.blind = s.held = s.recall = s.poison = 0
    for way in range(6):
        at_mine(); y = 8; ok(n)
        if way == 0: n.tap(22, y)
        elif way == 1: s.x = 21; n.tap(22, y)
        elif way == 2: s.x = 22; n.tap(22, y)
        elif way == 3: n.click('Stairs')
        elif way == 4: n.click('Explore')
        else: s.x = 22; n.click('Stairs')
        n.run(9000); check(n); assert s.depth == 1 and what(s, s.x, s.y) == 11, ('way', way, s.depth)
    s.mons.clear(); do(n, 'MarkAll'); n.tap(s.x, s.y); check(n); assert s.depth == 0 and what(s, s.x, s.y) != 10, 'back up'
    do(n, 'Travel', 3, 0)
    # reports, prefs and the map
    n.click('Me'); assert 'Stoneborn Warden' in pages(n)[0]; n.click('Log'); pages(n); n.click('Hall'); pages(n); n.click('Map'); ok(n)
    if PICS: n.shot(PICS + '/map.png')
    n.close(n.slips[-1]); do(n, 'ShowPrefs'); n.click('OK', n.slips[-1]); ok(n)
    info = next(k for k in n.base[sym('kids')] if n.ip.lookup(k, sym('DoInfoHelp'), False)[1])
    n.ip.send(info, 'DoInfoHelp', []); assert len(pages(n)) == 4; n.ip.send(info, 'DoInfoAbout', []); assert '1.0.4' in pages(n)[0]
    # the game comes back after closing, exactly as it was
    want = (s.x, s.y, s.hp, s.turn, bytes(s.map), len(s.mons), names()); p = n.prefs; n.close(n.base); ok(n); n = Newton(480, 274, seed=4, prefs=p); s = G(n); check(n)
    assert (s.x, s.y, s.hp, s.turn, bytes(s.map), len(s.mons), [do(n, 'ItemName', it) for it in s.pack]) == want
    # winning
    s.hp = s.mhp = 5000; arena(n, s); s.depth = 20; m = put(n, s, 'Ummoth, the Unlit', 41, 20); m[sym('hp')] = 1; s.worn[0][sym('th')] = 90; do(n, 'Recalc')
    for _ in range(60):
        if not s.won: n.tap(g(m, 'x'), g(m, 'y')) if max(abs(g(m, 'x') - s.x), abs(g(m, 'y') - s.y)) == 1 else n.tap(s.x, s.y); m[sym('hp')] = min(1, g(m, 'hp')); s.hp = 5000; s.conf = s.blind = 0
    assert s.won and not s.over; n.run(400); assert 'Ummoth comes apart' in pages(n)[0]; check(n)
    # both ways up, nothing overlaps
    for w, h in ((320, 434), (480, 274), (434, 320)):
        n = Newton(w, h, seed=6); start(n); L = do(n, 'Layout'); box = [L[k] for k in L if isinstance(L[k], Frame)] + list(L[sym('btns')]); q = [[b[sym(k)] for k in ('left', 'top', 'right', 'bottom')] for b in box]
        iv = next(k for k in n.base[sym('kids')] if n.ip.lookup(k, sym('DoInfoHelp'), False)[1]); q.append([n.bounds(iv)[sym(k)] for k in ('left', 'top', 'right', 'bottom')])
        for i, a in enumerate(q):
            assert a[0] >= 0 and a[1] >= 0 and a[2] <= w and a[3] <= h, a
            for b in q[:i]: assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], (a, b)

class Robot:
    def __init__(r, n, s): r.n, r.s, r.stuck, r.moves = n, s, 0, 0; r.K = const(n, 'kHvKinds'); r.M = const(n, 'kHvMons')
    def cat(r, it): return g(r.K[g(it, 'k')], 'cat')
    def find(r, f):
        for i, it in enumerate(r.s.pack):
            if f(it, r.K[g(it, 'k')]): return i
        return None
    def use(r, i, what=0):
        r.n.click('Pack')
        while i >= 8: r.n.click('More', r.n.slips[-1]); i -= 8
        r.n.row(i); r.n.row(what); r.settle()
    def settle(r):
        n = r.n
        for _ in range(4):
            if n.v('gList') is not None:
                k = g(n.v('gList'), 'kind')
                if k == 'name': n.row(0)
                else: n.close(n.v('gListSlip'))
            if n.v('gAim') is not None:
                if g(n.v('gAim'), 'need') == 'side': n.tap(r.s.x + 1, r.s.y) if r.s.x < 94 else do(n, 'CancelAim')
                elif len(g(n.v('gAim'), 'list')): n.click('Fire' if g(g(n.v('gAim'), 'act'), 'src') == 'fire' else 'Cast')
                else: do(n, 'CancelAim')
        n.run(100 if n.v('gTask') is None else 30000)
        while n.v('gTask') is not None: n.run(30000)
        check(n)
    def shop(r):
        """sells what is spare and buys what is needed, straight from the shelves"""
        n, s = r.n, r.s; st = lambda name: r.find(lambda it, k: g(k, 'name') == name); cnt = lambda name: sum(g(it, 'n') for it in s.pack if g(r.K[g(it, 'k')], 'name') == name)
        for shop in range(6):
            c = next(i for i, b in enumerate(s.map) if b & 63 == 40 + shop); do(n, 'GoTo', c % 96, c // 96); n.run(20000); check(n)
            if n.v('gList') is None: continue
            n.click('Sell', n.slips[-1])
            for i in range(len(s.pack) - 1, -1, -1):
                c = r.cat(s.pack[i])
                if c <= 8 or c == 16:
                    while i < len(s.pack) and do(n, 'Offer', s.pack[i]) > 0 and r.cat(s.pack[i]) == c: do(n, 'Sell', i); check(n)
            n.click('Buy', n.slips[-1])
            wish = [('Travel Loaf', 4), ('Pitch Torch', 3), ('Mending', 5), ('the Homeward Bell', 2)]
            if s.calling == 4: wish.insert(0, ('Arrow', 60))
            if s.calling == 3: wish.insert(0, ('Sling Stone', 60))
            for name, want in wish:
                for _ in range(8):
                    v = [x for x in s.stock[shop] if g(r.K[g(x, 'k')], 'name') == name]
                    if v and cnt(name) < want and do(n, 'Price', v[0]) <= s.gold: do(n, 'Buy', v[0]); check(n)
            for x in list(s.stock[shop]):                         # better gear
                c = r.cat(x); old = s.worn[c] if c < 10 else None
                if c <= 6 and c != 1 and do(n, 'Price', x) < s.gold * .7:
                    v = lambda it: -1 if it is None else (g(r.K[g(it, 'k')], 'a') * (g(r.K[g(it, 'k')], 'b') + 1) + 2 * g(it, 'td') if c == 0 else g(r.K[g(it, 'k')], 'a') + g(it, 'ac'))
                    if v(x) > v(old) + 1: do(n, 'Buy', x); check(n)
            n.close(n.slips[-1])
            for _ in range(8):
                i = r.find(lambda it, k: g(k, 'cat') <= 6 and g(k, 'cat') != 1 and g(it, 'id') and (s.worn[g(k, 'cat')] is None or g(k, 'cost') > g(r.K[g(s.worn[g(k, 'cat')], 'k')], 'cost')) and not (s.worn[g(k, 'cat')] and g(s.worn[g(k, 'cat')], 'cur')))
                if i is None: break
                r.use(i)
    def play(r, limit=500, shots=None):
        n, s = r.n, r.s; r.shop()
        while not s.over and r.moves < limit and not s.won:
            r.moves += 1; check(n); x = n.rng.random(); turn = s.turn
            if shots and r.moves == shots[0]: n.shot(shots[1]); shots = None
            if x < .012:                                        # poke at everything now and then
                b = n.rng.choice(['Look', 'Search', 'Dig', 'Worn', 'Pack', 'Fire', 'Cast', 'Me', 'Log', 'Map', 'Hall'])
                n.click(b); check(n)
                if n.v('gTextSlip'): pages(n)
                elif n.v('gMapSlip'): n.close(n.v('gMapSlip'))
                elif b == 'Worn': n.row(n.rng.randrange(8)); r.settle()
                elif n.v('gList') is not None: n.row(n.rng.randrange(8)); r.settle()
                elif n.v('gAim') is not None: n.tap(s.x + n.rng.choice([-1, 0, 1]), s.y); r.settle()
                continue
            if s.depth == 0:
                i = r.find(lambda it, k: g(k, 'name') == 'the Homeward Bell')
                if s.deep > 2 and i is not None and not s.recall: r.use(i); continue
                if s.recall: n.tap(s.x, s.y); continue
                n.click('Stairs'); r.settle(); continue
            awake = [m for m in s.mons if do(n, 'MonShown', m) and do(n, 'InSight', g(m, 'x'), g(m, 'y'))]
            near = sorted(awake, key=lambda m: max(abs(g(m, 'x') - s.x), abs(g(m, 'y') - s.y)))
            low = s.hp < s.mhp * .4
            if low and near:
                i = r.find(lambda it, k: g(k, 'eff') in ('heal', 'healall') and g(k, 'cat') == 11 and s.known[g(it, 'k')])
                if i is None: i = r.find(lambda it, k: g(k, 'cat') == 11 and not s.known[g(it, 'k')])
                if i is None: i = r.find(lambda it, k: g(k, 'cat') == 12 and (g(k, 'eff') in ('blink', 'teleport') or not s.known[g(it, 'k')])) if not s.blind and not s.conf else None
                if i is not None: r.use(i); continue
                if n.rng.random() < .3 and what(s, s.x, s.y) in (10, 11): n.click('Stairs'); r.settle(); continue
            if s.food < 1200:
                i = r.find(lambda it, k: g(k, 'cat') == 14)
                if i is not None: r.use(i); continue
            if s.worn[9] is None or (g(s.worn[9], 'ch') < 60 and g(r.K[g(s.worn[9], 'k')], 'b')):
                i = r.find(lambda it, k: g(k, 'cat') == 9 and g(it, 'ch') > 200)
                if i is not None and not near: r.use(i); continue
            if near:
                m = near[0]; d = max(abs(g(m, 'x') - s.x), abs(g(m, 'y') - s.y)); acted = False
                if d > 1 or s.calling in (1, 2):
                    if s.calling in (1, 2, 3) and not s.conf:
                        sp = [(i, p) for i, p in enumerate(const(n, 'kHvSpells')[g(const(n, 'kHvCallings')[s.calling], 'realm')]) if g(p, 'lv') + g(const(n, 'kHvCallings')[s.calling], 'mlag') <= s.lv]
                        bolt = [(i, p) for i, p in sp if g(p, 'eff').startswith(('bolt', 'ball')) and g(p, 'mp') <= s.mp]
                        if bolt: n.click('Cast'); n.row(bolt[-1][0]); r.settle(); acted = True
                    if not acted and s.worn[1] and do(n, 'AmmoSlot') is not None: n.click('Fire'); r.settle(); acted = True
                    w = r.find(lambda it, k: g(k, 'cat') == 13 and g(it, 'ch') > 0)
                    if not acted and w is not None and n.rng.random() < .5: r.use(w); acted = True
                if not acted:
                    if d == 1: n.tap(g(m, 'x'), g(m, 'y')); r.settle()
                    else:
                        dx = (g(m, 'x') > s.x) - (g(m, 'x') < s.x); dy = (g(m, 'y') > s.y) - (g(m, 'y') < s.y)
                        if g(m, 'slp') == 0 and d < 4 and not g(r.M[g(m, 't')], 'still'): n.tap(s.x, s.y)
                        else: n.tap(s.x + dx, s.y + dy)
                        r.settle()
                if s.turn > turn: continue
                if s.turn == turn: n.tap(s.x + n.rng.choice([-1, 0, 1]), s.y + n.rng.choice([-1, 0, 1])); r.settle(); continue
            if s.hp < s.mhp * .7 or (s.calling in (1, 2) and s.mp < s.mmp * .6):
                n.click('Rest'); r.settle()
                if s.turn > turn: continue
            i = r.find(lambda it, k: g(k, 'cat') <= 8 and (s.worn[g(k, 'cat')] is None or (g(k, 'cost') > g(r.K[g(s.worn[g(k, 'cat')], 'k')], 'cost') and not g(s.worn[g(k, 'cat')], 'cur'))) and g(k, 'cat') != 1)
            if i is not None: r.use(i); continue
            i = r.find(lambda it, k: g(k, 'cat') in (11, 12) and not s.known[g(it, 'k')])
            if i is not None and s.hp > s.mhp * .8 and not s.blind and not s.conf: r.use(i); continue
            if s.gold > 400 + 150 * s.deep and not s.recall and n.rng.random() < .2:
                i = r.find(lambda it, k: g(k, 'name') == 'the Homeward Bell')
                if i is not None and not s.blind and not s.conf: r.use(i); continue
            down = any(b & 127 == 74 for b in s.map)
            if down and (s.lv >= s.depth * 1.6 + 2 or r.stuck > 0): n.click('Stairs'); r.settle(); r.stuck = 0; r.lost = 0
            else: n.click('Explore'); r.settle()
            if s.depth == 0 and s.turn > turn: r.shop()
            if s.turn == turn:
                r.stuck += 1
                if r.stuck > 2:
                    n.click('Search') if r.stuck % 7 else n.tap(s.x, s.y); r.settle(); do(n, 'StepBy', n.rng.choice([-1, 0, 1]), n.rng.choice([-1, 0, 1])); do(n, 'After'); check(n)
                if r.stuck > 60:                                # truly lost: a trapdoor for the robot
                    do(n, 'Travel', min(s.depth + 1, 20), 0); r.stuck = 0

if __name__ == '__main__':
    t = time.time(); test_rules(); print('rules ok, %.0f s' % (time.time() - t)); t = time.time()
    for call in ONLY:
        res = []; most = 0
        for q in range(GAMES):
            n = Newton(*((480, 274) if q % 2 else (320, 434)), seed=100 * call + q); s = start(n, call, q % 5); r = Robot(n, s)
            r.play(shots=(40 + q * 9, '%s/%s%d.png' % (PICS, CALL[call], q)) if PICS and q < 3 else None); ok(n)
            res.append('%d/%d%s' % (s.deep, s.lv, '' if s.over else '*' if not s.won else '!'))
            if s.over: n.run(1000); assert 'Killed by' in pages(n)[0]
            n.click('Hall'); pages(n); n.close(n.base); ok(n)
        print('%-12s depth/level reached (* still going): %s' % (CALL[call], ' '.join(res)))
    print('%.0f s' % (time.time() - t))
