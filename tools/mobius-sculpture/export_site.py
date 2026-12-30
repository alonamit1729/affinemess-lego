"""model.json -> mobius-sculpture/index.html (from page_template.html) and the model's entry in viewer.html:  python3 export_site.py"""
import json, os, re
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, '..', '..')); SLUG = 'mobius-sculpture'
M = json.load(open(os.path.join(HERE, 'model.json'))); B = M['bricks']; N = M['layers']
types = sorted({(b[3], b[4]) for b in B}, key=lambda z: (-z[0] * z[1], -max(z), z)); tix = {z: n for n, z in enumerate(types)}
bricks = [[i, j, k, tix[(w, h)], 0, s, up, 0, 0] for i, j, k, w, h, s, up in B]     # as in the other pages: i, j, layer, type, -, step, from below, -, role
steps = [{'step': s, 'singles': [n for n, b in enumerate(bricks) if b[5] == s], 'pieces': []} for s in range(N)]
DATA = {'unit': 'stud', 'types': types, 'nsteps': N, 'cols': M['cols'], 'rows': M['rows'], 'join': M['join'], 'bricks': bricks, 'props': M['props'], 'plan': {'pillars': [], 'steps': steps}}
page = open(os.path.join(HERE, 'page_template.html'), encoding='utf-8').read().replace('__NB__', f'{len(B):,}').replace('__JOIN__', str(M['join'] + 1)).replace('__KG__', f'{sum(b[3] * b[4] for b in B) * .328e-3:.1f}').replace('__PA__', str(M['props'][0]['in'] + 1)).replace('__PB__', str(M['props'][1]['in'] + 1)).replace('__PROPB__', str(sum(p['k'] - 1 for p in M['props']))).replace('__DATA__', json.dumps(DATA, separators=(',', ':')))
os.makedirs(os.path.join(REPO, SLUG), exist_ok=True); open(os.path.join(REPO, SLUG, 'index.html'), 'w', encoding='utf-8').write(page)

# viewer: the entry goes before "drawing-hands", whose own export expects to be the last one
v = open(os.path.join(REPO, 'viewer.html'), encoding='utf-8').read(); m = re.search(r'^const DATA = (\{.*\});$', v, re.M); txt = m.group(1)
a = txt.find(f'"{SLUG}":'); z = txt.index('"drawing-hands":')
if a >= 0: txt = txt[:a] + txt[z:]
z = txt.index('"drawing-hands":')
entry = {'bricks': [x for b in bricks for x in (b[0], b[1], b[2], b[3], b[8])], 'types': types, 'unit': 'stud', 'view': [-0.42, 0.34, 0.86]}
txt = txt[:z] + f'"{SLUG}":' + json.dumps(entry, separators=(',', ':')) + ',' + txt[z:]
json.loads(txt); open(os.path.join(REPO, 'viewer.html'), 'w', encoding='utf-8').write(v[:m.start(1)] + txt + v[m.end(1):])
c = Counter((f'{min(b[3:5])}×{max(b[3:5])}', 0) for b in B)
print('COUNTS', {s: [c[(s, 0)]] for s in ('2×4', '2×2', '1×6', '1×4', '1×3', '1×2', '1×1')})
