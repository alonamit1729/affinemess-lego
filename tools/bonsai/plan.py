"""The order of building: design.json -> pages. One page per plate layer of pot, trunk and branches; groups that hang below
the layer that holds them are put together on the table first ("units", A, B, ...) unless they are a single plate deep, when
they are pressed on from below; leaf clusters (F1...) go on early only if a branch will cover them, otherwise at the end,
from the bottom up. Coordinates: x right, y away (studs), z up (plates). E = clutches [lower, upper, x, y, z]."""
import json, os
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, 'design.json'))); B, E = D['parts'], D['E']; N = len(B)
GREEN = {'#237841', '#184632'}
bel, ab = defaultdict(list), defaultdict(list)
for a, b, *_ in E: bel[b].append(a); ab[a].append(b)

def groups(ids):
    L, out = set(ids), []
    while L:
        q = [L.pop()]; co = [q[0]]
        while q:
            a = q.pop()
            for b in bel[a] + ab[a]:
                if b in L: L.discard(b); q.append(b); co.append(b)
        out.append(sorted(co, key=lambda i: (B[i]['z'], B[i]['y'], B[i]['x'])))
    return out

green = [i for i in range(N) if B[i]['z'] >= 20 and B[i]['t'] in ('oval', '2423', 'clip', 'box') and B[i]['c'] in GREEN]
R = sorted(groups(green), key=lambda r: (B[r[0]]['z'], B[r[0]]['x'], B[r[0]]['y']))
S = set(green); main = [i for i in range(N) if i not in S]; Z = max(B[i]['z'] for i in main)

def joined(ids):
    ok = set(ids); q = [i for i in ids if B[i]['z'] == 0]; seen = set(q)
    while q:
        a = q.pop()
        for b in bel[a] + ab[a]:
            if b in ok and b not in seen: seen.add(b); q.append(b)
    return seen
on, prev, layer_units = {}, set(), {}
for k in range(Z + 1):
    new = joined([i for i in main if B[i]['z'] <= k]) - prev
    for i in new: on[i] = k
    layer_units[k] = [g for g in groups(new) if B[g[0]]['z'] < k and k > 0]
    prev |= new
assert len(on) == len(main)

cells = lambda ids: {tuple(c) for i in ids for c in B[i]['cells']}
CC = [cells(r) for r in R]; Z0 = [B[r[0]]['z'] for r in R]
sup = [max(on[a] for i in r for a in bel[i] if a not in S) for r in R]
INF = 999; before = []
for n, r in enumerate(R):
    u = [on[i] for i in main if B[i]['z'] > Z0[n] and CC[n] & cells([i])]; before.append(min(u) if u else INF)
under = [(a, b) for a in range(len(R)) for b in range(len(R)) if a != b and Z0[a] < Z0[b] and CC[a] & CC[b]]
for _ in R:
    for a, b in under: before[a] = min(before[a], before[b])     # a cluster goes on before one that sits over it
assert all(sup[n] < before[n] for n in range(len(R))), 'a leaf cluster has no moment to go on'

PROP_IN, PROP_OUT = 39, 66     # temporary prop under the loop: in just before layer z=39, out after z=66
pages, names, nu, nf = [], {}, 0, 0
letters = lambda n: (chr(64 + n // 26) if n >= 26 else '') + chr(65 + n % 26)
def leaf(n):
    global nf
    nf += 1; pages.append(dict(t='leaves', name=f'F{nf}', ids=R[n], k=Z0[n]))
lastz = lambda g: B[g[0]]['z']
for k in range(Z + 1):
    here = [i for i in main if on[i] == k]
    if not here: continue
    for n in range(len(R)):
        if before[n] == k: leaf(n)
    if k == PROP_IN: pages.append(dict(t='propin', k=k, ids=[]))
    up, un, inun = [], [], set()
    for g in sorted(layer_units[k], key=lambda g: B[g[0]]['x']):
        if lastz(g) == k - 1: up += [i for i in g if B[i]['z'] < k]
        else:
            nm = letters(nu); nu += 1; un.append(nm); inun |= set(g); pages.append(dict(t='unit', name=nm, k=k, ids=g))
    pages.append(dict(t='layer', k=k, ids=[i for i in here if i not in inun and i not in set(up)], up=up, units=un, uids=sorted(inun)))
    if k == PROP_OUT: pages.append(dict(t='propout', k=k, ids=[]))
for n in range(len(R)):
    if before[n] == INF: leaf(n)
got = [i for p in pages for i in (p['ids'] + p.get('up', []) if p['t'] != 'unit' else p['ids'])]
assert sorted(got) == list(range(N)), 'every piece exactly once'
if __name__ == '__main__':
    from collections import Counter
    print(len(pages), Counter(p['t'] for p in pages))
    print('units', [(p['name'], p['k'], len(p['ids']), B[p['ids'][0]]['z']) for p in pages if p['t'] == 'unit'])
    print('from below', sum(len(p.get('up', [])) for p in pages))
    # centre of gravity after every page, against the tray it stands on
    w = lambda i: {'box': 1, 'tile': .8, 'slope': .7}.get(B[i]['t'], .8) * B[i]['H'] * len(B[i]['cells']) * (1 if B[i]['H'] == 1 else .75)
    c = lambda i: [sum(q[a] for q in B[i]['cells']) / len(B[i]['cells']) + .5 for a in (0, 1)]
    base = cells([i for i in main if B[i]['z'] == 0]); x0, x1 = min(x for x, y in base), max(x for x, y in base) + 1; y0, y1 = min(y for x, y in base), max(y for x, y in base) + 1
    W = X = Y = ZZ = 0; worst = (1e9,)
    import math
    for n, p in enumerate(pages):
        for i in p['ids'] + p.get('up', []): m = w(i) * (2 if B[i]['t'] == 'clip' else 1) + (3 if B[i]['t'] == 'clip' else 0); a = c(i); W += m; X += m * a[0]; Y += m * a[1]; ZZ += m * B[i]['z'] * .4
        m = min(X / W - x0, x1 - X / W, Y / W - y0, y1 - Y / W); worst = min(worst, (math.degrees(math.atan2(m, max(ZZ / W, .1))), n, p['t'], p['k']))
    print('tray', x0, x1, y0, y1, 'end cog', X / W, Y / W, ZZ / W, 'least tipping angle (deg, page)', worst)
    print('soil under the prop', [(B[i]['t'], B[i]['z'], B[i]['c']) for i in main if B[i]['z'] < 34 and cells([i]) & {(6, -2), (7, -2), (6, -1), (7, -1)} and B[i]['z'] >= 19])
