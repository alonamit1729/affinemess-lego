"""design/ (bricks.json, props.json, P.json from the design scripts) -> model.json: bricks in page coordinates, with the leg of each.
Page coordinates: studs on the 64 x 64 base, i to the right, j to the back, seen from the front (the side of the photo)."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, 'design'); sys.path.insert(0, D)
from knot import frame, LAY
P = json.load(open(os.path.join(D, 'P.json'))); R = json.load(open(os.path.join(D, 'bricks.json'))); B, X = R['B'], R['X']
OFF = (X - 64) // 2
t, C, T, N, Bn, w = frame(P, 2880)
zlo = (C[:, 2] - (np.abs(Bn[:, 2]) * w / 2 + np.abs(N[:, 2]) * P['th'] / 2)).min() + P['cut']
def leg(b):   # which quarter of the closed curve (foot at its middle) the brick lies on
    d = np.array([b[0] + b[3] / 2 - X / 2, b[1] + b[4] / 2 - X / 2, zlo + (b[2] + .5) * LAY]) - C
    m = np.maximum.reduce([np.abs((d * T).sum(1)), np.abs((d * N).sum(1)) / (P['th'] / 2), np.abs((d * Bn).sum(1)) / (w / 2)])
    return int(np.floor(t[m.argmin()] / (2 * np.pi) * 4 + .5)) % 4
turn = lambda x, y, a, b: [X - x - a - OFF, X - y - b - OFF]     # half a turn, so the photo's side is the front
bricks = [turn(b[0], b[1], b[3], b[4]) + [b[2], b[3], b[4], leg(b)] for b in B]
# identical legs: give the four bricks of each orbit four different legs (a brick right on a joint could round either way)
for n in range(0, len(bricks), 4):
    l0 = bricks[n][5]
    s = [(q[5] - l0) % 4 for q in bricks[n:n + 4]]
    assert sorted(s) == [0, 1, 2, 3], (n, s)
bricks.sort(key=lambda b: (b[2], b[0], b[1]))
props = [dict(name=p['name'], k=p['k'], at=[turn(*a) + [a[2], a[3]] for a in p['at']]) for p in json.load(open(os.path.join(D, 'props.json')))]
assert all(0 <= b[0] and b[0] + b[3] <= 64 and 0 <= b[1] and b[1] + b[4] <= 64 for b in bricks)
json.dump({'bricks': bricks, 'props': props, 'layers': max(b[2] for b in bricks) + 1}, open(os.path.join(HERE, 'model.json'), 'w'), separators=(',', ':'))
from collections import Counter
print(len(bricks), Counter(b[5] for b in bricks), props)
