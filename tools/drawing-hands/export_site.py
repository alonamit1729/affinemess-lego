"""Turn model.json (from model.py) into the site's files for the Drawing Hands model:

  drawing-hands/index.html   instructions page (page_template.html with the model's DATA)
  viewer.html                its entry in the 3D viewer's DATA
  build/steps.json           what steps.html needs to render the step pictures (not committed)

Steps: step 1 lays the baseplates and the drawing (black tiles); step L + 2 builds plate layer L of the hands;
the last step puts in the pencils. A plate with nothing under it (over a hollow, or under a fingertip) can't be
placed while its layer is built, so it is pressed onto the underside of the plate above it and goes on in that
plate's step ("from below").

Page coordinates: I runs from the front edge of the baseplates to the back (our y), J from right to left (our -x),
so the instructions' map (front at the bottom) shows the model as the step pictures do.

Usage: python3 export_site.py   (from anywhere; paths are relative to the repo)
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
SLUG = 'drawing-hands'

M = json.load(open(os.path.join(HERE, 'model.json')))
B = M['base']
I0, J0, NI, NJ = B['i0'], B['j0'], B['ni'], B['nj']
origin = M['origin']

# all pieces in our grid coordinates: [i, j, k, a, b, role, tile]
# roles: 0 skin, 1 sleeve, 2 dark support fill, 3 pillar, 4 drawing
P = [[i, j, k, a, b, m - 1, t] for (i, j, k, a, b, m, t) in M['pieces']]
P += [[i, j, 0, a, b, 4, 1] for (i, j, a, b) in M['mosaic']]
assert not M.get('round'), 'round tiles are not handled'

owner = {}
for n, (i, j, k, a, b, c, t) in enumerate(P):
    for q in range(a):
        for r in range(b):
            assert (i + q, j + r, k) not in owner
            owner[(i + q, j + r, k)] = n

def cells(n, dk=0):
    i, j, k, a, b = P[n][:5]
    return [(i + q, j + r, k + dk) for q in range(a) for r in range(b)]

# step of each piece: drawing tiles 0, a plate of layer L L + 1, unless it hangs (nothing below): then it goes on
# with the earliest plate above that holds it
memo = {}
def step(n):
    if n in memo:
        return memo[n]
    i, j, k, a, b, c, t = P[n]
    if c == 4:
        memo[n] = 0; return 0
    below = k == 0 or any(x in owner for x in cells(n, -1))
    if below:
        memo[n] = k + 1; return k + 1
    memo[n] = 1e9   # guard against cycles (there are none: holders are always one layer up)
    holders = {owner[x] for x in cells(n, +1) if x in owner}
    assert holders, f'piece {n} at {P[n][:3]} hangs with nothing above'
    memo[n] = min(step(h) for h in holders)
    return memo[n]

S = [step(n) for n in range(len(P))]
top = max(p[2] for p in P)
NSTEPS = top + 3                     # drawing, top + 1 layers, pencils
PENCIL_STEP = NSTEPS - 1
up = [int(S[n] != P[n][2] + 1 and P[n][5] != 4) for n in range(len(P))]

# page coordinates
def page(p):
    i, j, k, a, b, c, t = p
    return (j - J0, (I0 + NI) - (i + a), k, b, a, c, t)    # I, J, k, w (along I), h (along J), role, tile

Q = [page(p) for p in P]
assert all(0 <= q[0] and q[0] + q[3] <= NJ and 0 <= q[1] and q[1] + q[4] <= NI for q in Q)
types = sorted({(q[3], q[4], q[6]) for q in Q}, key=lambda z: (z[2], -z[0] * z[1], -max(z[0], z[1])))
tix = {z: n for n, z in enumerate(types)}
order = sorted(range(len(P)), key=lambda n: (S[n], Q[n][2], Q[n][0], Q[n][1]))
bricks = []
for n in order:
    I, J, k, w, h, c, t = Q[n]
    bricks.append([I, J, k, tix[(w, h, t)], 0, S[n], up[n], 0, c])
steps = []
for s in range(NSTEPS):
    singles = [x for x, n in enumerate(order) if S[n] == s]
    layer = 0 if s in (0, PENCIL_STEP) else s - 1      # the pencils' step shows the base, where their points go
    steps.append({'step': s, 'layer': layer, 'singles': singles, 'pieces': [], 'pillars': []})

# pencils, in page coordinates: studs along I and J, mm up
pens = []
for pen in M['pencils']:
    x, y, z = pen['tip']; dx, dy, dz = pen['dir']
    fi, fj = (x - origin[0]) / 8.0, (y - origin[1]) / 8.0
    pens.append({'tip': [round(fj - J0, 3), round((I0 + NI) - fi, 3), round(z, 2)],
                 'dir': [round(dy, 5), round(-dx, 5), round(dz, 5)], 'len': pen['len']})

DATA = {'unit': 'stud', 'types': [list(z) for z in types], 'nsteps': NSTEPS, 'cols': NJ, 'rows': NI, 'seam': 32,
        'layerH': 3.2, 'bricks': bricks, 'pencils': pens,
        'plan': {'pillars': [], 'steps': steps}}

# instructions page
tpl = open(os.path.join(HERE, 'page_template.html')).read()
n_parts = len(bricks)
html = tpl.replace('__DATA__', json.dumps(DATA, separators=(',', ':')))
# weight: plates and tiles about 0.185 g per stud (a 2x4 plate is 1.48 g), six 32x32 baseplates about 40 g each,
# the pencils about 90 g
grams = 0.185 * sum(q[3] * q[4] for q in Q) + 6 * 40 + 90
html = html.replace('__NPIECES__', f'{n_parts:,}').replace('__NSTEPS__', str(NSTEPS)).replace('__WEIGHT__', f'≈ {grams / 1000:.1f} kg')
os.makedirs(os.path.join(REPO, SLUG), exist_ok=True)
open(os.path.join(REPO, SLUG, 'index.html'), 'w').write(html)

# 3D viewer entry
vpath = os.path.join(REPO, 'viewer.html')
v = open(vpath).read()
m = re.search(r'^const DATA = (\{.*\});$', v, re.M)
txt = m.group(1)
cut = txt.find(f',"{SLUG}":')         # this model's entry is always the last one: drop the old copy
if cut >= 0:
    txt = txt[:cut] + '}'
VD = json.loads(txt)
flat = []
for b in bricks:
    flat += [b[0], b[1], b[2], b[3], b[8]]
entry = {'bricks': flat, 'types': [list(z) for z in types], 'unit': 'stud', 'layerH': 3.2,
            'plate': [0, 0, NJ, NI, '#f4f4f4'], 'pencils': pens, 'view': [-0.66, 0.64, 0.38]}
assert SLUG not in VD
txt = txt[:-1] + f',"{SLUG}":' + json.dumps(entry, separators=(',', ':')) + '}'
json.loads(txt)
v = v[:m.start(1)] + txt + v[m.end(1):]
open(vpath, 'w').write(v)

# for the step pictures
os.makedirs(os.path.join(HERE, 'build'), exist_ok=True)
json.dump({'bricks': bricks, 'types': [list(z) for z in types], 'nsteps': NSTEPS, 'cols': NJ, 'rows': NI,
           'pencils': pens, 'pencilStep': PENCIL_STEP},
          open(os.path.join(HERE, 'build', 'steps.json'), 'w'), separators=(',', ':'))

from collections import Counter
kinds = Counter((min(q[3], q[4]), max(q[3], q[4]), 'tile' if q[6] else 'plate', q[5]) for q in Q)
print(f'{n_parts} pieces, {NSTEPS} steps, {sum(up)} pressed on from below, {len(types)} types')
for z, c in sorted(kinds.items()):
    print(' ', z, c)
