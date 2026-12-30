"""design/design.json (from the design scripts) + the props -> model.json. Page coordinates: studs on an 80 x 60 map, i to the right,
j to the back, seen from the front. bricks = [i, j, layer, w, h, step, below]: below = 1 for a brick with nothing under it, pressed
onto the underside of the layer above it, so it belongs to that layer's step."""
import json, os
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(os.path.join(HERE, 'design', 'design.json')))
COLS, ROWS = 80, 60; B = D['B']; H = {tuple(h) for h in D['hang']}
lo = [min(b[a] for b in B) for a in (0, 1)]; hi = [max(b[a] + b[a + 3] for b in B) for a in (0, 1)]
dx, dy = (COLS - lo[0] - hi[0]) // 2, (ROWS - lo[1] - hi[1]) // 2
bricks = sorted(([x + dx, y + dy, z, w, h, z + ((x, y, z, w, h) in H), int((x, y, z, w, h) in H)] for x, y, z, w, h in B), key=lambda b: (b[5], b[6], b[0], b[1]))
props = [{'name': p['name'], 'k': p['k'], 'in': p['in'], 'at': [[a[0] + dx, a[1] + dy, a[2], a[3]] for a in p['at']]} for p in D['props']]
# checks: every brick clips onto something already there when it goes on; nothing overlaps
own = {}
for n, (i, j, k, w, h, s, up) in enumerate(bricks):
    for a in range(w):
        for c in range(h): assert (i + a, j + c, k) not in own; own[i + a, j + c, k] = n
for n, (i, j, k, w, h, s, up) in enumerate(bricks):
    m = {own.get((i + a, j + c, k + (1 if up else -1))) for a in range(w) for c in range(h)} - {None}
    if up: assert any(not bricks[q][6] and bricks[q][5] == s for q in m), (n, 'hangs on nothing')
    elif k: assert any(not bricks[q][6] or bricks[q][5] < s for q in m), (n, 'rests on nothing')
for p in props:      # a prop is k layers high, goes in just before step `in`, touches nothing on its way up and carries bricks of layer k that are on by then
    for i, j, w, h in p['at']:
        c = [(i + a, j + b) for a in range(w) for b in range(h)]
        assert not any((x, y, z) in own for x, y in c for z in range(p['k'])); assert sum(bricks[own[x, y, p['k']]][5] < p['in'] for x, y in c if (x, y, p['k']) in own) >= 4
# the layer that closes the arch: the first whose bricks join, by studs, the two pieces that layer k - 2 is still in
def pieces(k0, k1):
    up = {n: n for n, b in enumerate(bricks) if b[2] >= k0 and b[5] <= k1}
    def f(a):
        while up[a] != a: a = up[a]
        return a
    for (x, y, z), n in own.items():
        m = own.get((x, y, z - 1))
        if n in up and m in up: up[f(n)] = f(m)
    from collections import Counter
    return sum(v > 60 for v in Counter(f(a) for a in up).values())      # big pieces only
join = next(k for k in range(12, 38) if pieces(8, k - 1) == 2 and pieces(8, k) == 1)
json.dump({'bricks': bricks, 'props': props, 'join': join, 'layers': max(b[2] for b in bricks) + 1, 'cols': COLS, 'rows': ROWS}, open(os.path.join(HERE, 'model.json'), 'w'), separators=(',', ':'))
print('arch closes in layer', join + 1); print(len(bricks), 'bricks,', max(b[2] for b in bricks) + 1, 'layers,', [hi[a] - lo[a] for a in (0, 1)], 'studs,', sum(b[6] for b in bricks), 'from below, props', props)
print(sorted(Counter((min(b[3:5]), max(b[3:5])) for b in bricks).items()), 'kg %.1f' % (sum(b[3] * b[4] for b in bricks) * .328e-3))
