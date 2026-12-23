"""Search hand placements so that each pencil tip lands on the other hand's STRAIGHT sleeve edge,
without hands, sleeves and pencils colliding. Life mm. Writes placement.json."""
import sys, json, math
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import differential_evolution
sys.argv = [sys.argv[0]]
import model3 as M

rng = np.random.default_rng(0)
def rot2(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s], [s, c]])

class Rigid:
    def __init__(self, h, G, pdir, name):
        self.h = h; self.name = name
        idx = rng.choice(len(h.Vw), min(2500, len(h.Vw)), replace=False)
        keep = h.Vl[idx, 0] > -12          # the hand and wrist, not the forearm inside the sleeve
        self.V = h.Vw[idx][keep]
        self.w = h.t[:2].copy(); self.G = np.array(G, float)
        self.pdir = np.array(pdir, float) / np.linalg.norm(pdir)
        fw = (h.Vl[:, 0] > -12) & (h.Vl[:, 0] < 0)
        self.Htop = float(h.Vw[fw, 2].max()) + 4
        self.heading = h.heading

    def place(self, dx, dy, dth, bend, elev, poff, slen):
        R = rot2(math.radians(dth)); w = self.w + [dx, dy]
        V = self.V.copy(); V[:, :2] = (V[:, :2] - self.w) @ R.T + w
        G = self.G.copy(); G[:2] = (G[:2] - self.w) @ R.T + w
        d = rot2(math.radians(dth + poff)) @ self.pdir
        e = math.radians(elev)
        tip = G[:2] - d * G[2] / math.tan(e)
        u = np.array([d[0] * math.cos(e), d[1] * math.cos(e), math.sin(e)])
        sh = math.radians(self.heading + dth + bend)
        back = -np.array([math.cos(sh), math.sin(sh)])
        cuff = w + back * 12
        return dict(V=V, G=G, tip=tip, u=u, back=back, cuff=cuff, slen=slen, w=w,
                    heading=self.heading + dth, sleeve_heading=self.heading + dth + bend, Htop=self.Htop)

# lower hand re-posed as in the print: the pencil pinched between thumb tip and index fingertip
LOWER_POSE = {'index': (3, 22, 30, 12), 'middle': (0, 12, 22, 10), 'ring': (-3, 14, 22, 10),
              'little': (-6, 16, 24, 10), 'thumb': (10, 18, 'index+', 0)}
lower_h = M.Hand(LOWER_POSE, M.W2, M.head2, 1, 6, True, 95, palm_gap=6, sleeve_heading=8)
U = Rigid(M.upper, M.G1, (280, 500), 'upper')
L = Rigid(lower_h, M.grip(lower_h), (-0.25, -0.97), 'lower')
PLEN = {'upper': 185, 'lower': 200}
R0 = M.R_SLEEVE
FLARE = 10.0

def sleeve_frame(p, P):
    rel = p[..., :2] - P['cuff']
    side = np.array([-P['back'][1], P['back'][0]])
    return rel @ P['back'], rel @ side

def sleeve_height(u, P):
    t = np.clip((u - 32) / (P['slen'] - 32), 0, 1)
    return np.where((u >= -2) & (u <= P['slen']), P['Htop'] * (1 - t * t * (3 - 2 * t)) + 2, -1e9)

def inside_sleeve(pts, P):
    u, v = sleeve_frame(pts, P)
    return (np.abs(v) < R0 + 7) & (pts[:, 2] < sleeve_height(u, P))

def pen_pts(P, name, n=40):
    s = np.linspace(4, PLEN[name], n)
    return np.array([*P['tip'], 0.0])[None] + s[:, None] * P['u'][None]

def seg_dist(a0, a1, b0, b1, n=30):
    A = a0 + np.linspace(0, 1, n)[:, None] * (a1 - a0); B = b0 + np.linspace(0, 1, n)[:, None] * (b1 - b0)
    return np.min(np.linalg.norm(A[:, None] - B[None], axis=2))

def cost(x, detail=False):
    pu = U.place(*x[:7]); pl = L.place(*x[7:])
    c = {}
    # each tip on the other's straight sleeve edge, just where the drawn part begins
    tot = 0
    for P, Q, nm in ((pu, pl, 'T1 on lower'), (pl, pu, 'T2 on upper')):
        u, v = sleeve_frame(P['tip'][None], Q); u, v = u[0], v[0]
        Rr = R0 + 0.05 * Q['slen']
        u0 = Q['slen'] - 20                                   # where the drawn sleeve begins
        c[nm + ' along'] = (max(0, Q['slen'] + 15 - u)) ** 2
        # straight, parallel-sided drawn sleeve: its half-width is set by the tip, a little wider than the cuff
        c[nm + ' width'] = 2 * (max(0, Rr + 4 - abs(v)) ** 2 + max(0, abs(v) - (Rr + 26)) ** 2)
        side_to = np.sign(sleeve_frame(P['w'][None], Q)[1][0])
        c[nm + ' facing'] = 400.0 * (np.sign(v) != side_to)
        # the tip should sit near the end of the drawn sleeve, close to the base's edge (as in the print)
        endp = Q['cuff'] + Q['back'] * u
        c[nm + ' near edge of base'] = 0.005 * max(0, 186 - np.max(np.abs(P['tip'] + 1))) ** 2
    # collisions
    tu, tl = cKDTree(pu['V']), cKDTree(pl['V'])
    d, _ = tl.query(pu['V'], k=1)
    c['hands touch'] = 20 * np.sum(np.clip(9 - d, 0, None) ** 2) / 10
    c['upper in lower sleeve'] = 5.0 * inside_sleeve(pu['V'], pl).sum()
    c['lower in upper sleeve'] = 5.0 * inside_sleeve(pl['V'], pu).sum()
    for P, Q, nm, other in ((pu, pl, 'upper', tl), (pl, pu, 'lower', tu)):
        pp = pen_pts(P, nm)
        d, _ = other.query(pp, k=1)
        c[nm + ' pencil vs other hand'] = 20 * np.sum(np.clip(8 - d, 0, None) ** 2) / 10
        c[nm + ' pencil vs other sleeve'] = 10.0 * inside_sleeve(pp, Q).sum()
    # each pencil clears its own hand except where it is held
    for P, nm, own in ((pu, 'upper', tu), (pl, 'lower', tl)):
        pp = pen_pts(P, nm, 60)
        far_ = np.linalg.norm(pp - P['G'][None], axis=1) > 16
        d, _ = own.query(pp[far_], k=1)
        c[nm + ' pencil vs own hand'] = 20 * np.sum(np.clip(6 - d, 0, None) ** 2) / 10
    a0 = np.array([*pu['tip'], 0]); b0 = np.array([*pl['tip'], 0])
    c['pencils cross'] = 10 * max(0, 12 - seg_dist(a0, a0 + pu['u'] * 185, b0, b0 + pl['u'] * 200)) ** 2
    # composition: sleeves roughly antiparallel, everything on the 384 mm baseplate (centre ~ (-1,-1))
    ang = math.degrees(math.acos(np.clip(-pu['back'] @ pl['back'], -1, 1)))
    c['antiparallel'] = 0.2 * max(0, ang - 20) ** 2
    allV = np.vstack([pu['V'], pl['V']])
    c['on base'] = 2 * np.sum(np.clip(np.abs(allV[:, :2] + 1) - 180, 0, None) ** 2) / 100
    # room for the drawn sleeves: at least 30 mm of drawing beyond each tip before the edge
    for P, nm in ((pu, 'upper'), (pl, 'lower')):
        far = P['cuff'] + P['back'] * (P['slen'] + 40)
        c[nm + ' sleeve room'] = np.sum(np.clip(np.abs(far + 1) - 188, 0, None) ** 2)
    # the drawn sleeves must stay visible: the other hand may not cover the band past the cuff
    for P, Q, nm in ((pu, pl, 'lower covers upper drawing'), (pl, pu, 'upper covers lower drawing')):
        u, v = sleeve_frame(Q['V'], P)
        c[nm] = 0.02 * np.sum((u > P['slen'] - 10) & (u < P['slen'] + 140) & (np.abs(v) < R0 + 3))
    # the edge being drawn (from where the drawing starts to the pencil tip) must stay visible
    for P, Q, nm in ((pu, pl, 'lower edge hidden'), (pl, pu, 'upper edge hidden')):
        u0 = Q['slen'] - 20
        ut, vt = sleeve_frame(P['tip'][None], Q); ut, vt = ut[0], vt[0]
        side = np.array([-Q['back'][1], Q['back'][0]])
        ts = np.linspace(0.05, 0.45, 15)
        E = Q['cuff'][None] + Q['back'][None] * (u0 + (ut - u0) * ts)[:, None] + side[None] * vt
        allV = np.vstack([pu['V'], pl['V']])
        d, _ = cKDTree(allV[:, :2]).query(E, k=1)
        c[nm] = 3.0 * np.sum(d < 6)
    # pencils' upper ends over the baseplate
    for P, nm in ((pu, 'upper'), (pl, 'lower')):
        top = pen_pts(P, nm)[-1]
        c[nm + ' pencil on base'] = np.sum(np.clip(np.abs(top[:2] + 1) - 185, 0, None) ** 2)
    # Escher's pinwheel: sleeves horizontal and antiparallel (upper's runs to +x, lower's to -x),
    # the upper sleeve above the lower one, cuffs a little either side of the centre
    for P, tgt, nm in ((pu, 0.0, 'upper'), (pl, 180.0, 'lower')):
        a_ = math.degrees(math.atan2(P['back'][1], P['back'][0]))
        da = (a_ - tgt + 180) % 360 - 180
        c[nm + ' sleeve horizontal'] = 2 * max(0, abs(da) - 6) ** 2
    c['cuff x'] = 0.5 * (max(0, 0 - pu['cuff'][0]) ** 2 + max(0, pl['cuff'][0] + 0) ** 2)
    c['upper above'] = 0.5 * max(0, pl['cuff'][1] + 40 - pu['cuff'][1]) ** 2
    c['move'] = 0.0005 * (x[0] ** 2 + x[1] ** 2 + x[7] ** 2 + x[8] ** 2)
    c['bend'] = 0.02 * (x[3] ** 2 + max(0, abs(x[10]) - 30) ** 2 * 3)
    tot = sum(c.values())
    return (tot, c, pu, pl) if detail else tot

#            dx      dy      dth      bend     elev     poff     slen
B1 = [(-100, 100), (-150, 50), (-45, 45), (-30, 30), (35, 75), (-60, 60), (40, 70)]
B2 = [(-100, 100), (-50, 150), (-5, 40), (-42, 42), (28, 75), (-120, 120), (40, 70)]
if __name__ == '__main__':
    x0 = [0, 0, 0, 181 - U.heading, 52, 0, 60, 0, 0, 0, 8 - L.heading, 45, 0, 60]
    # map initial bends into bounds
    x0[3] = float(np.clip(((x0[3] + 180) % 360) - 180, -30, 30)); x0[10] = float(np.clip(((x0[10] + 180) % 360) - 180, -42, 42))
    print('initial', round(cost(np.array(x0)), 1))
    r = differential_evolution(cost, B1 + B2, seed=int(sys.argv[1]) if len(sys.argv) > 1 else 1, popsize=25, maxiter=250,
                               tol=1e-7, polish=True, workers=4, updating='deferred', x0=x0)
    tot, c, pu, pl = cost(r.x, True)
    print('best', round(tot, 2)); print({k: round(float(v), 2) for k, v in c.items() if v > 0.01})
    print('x', np.round(r.x, 1).tolist())
    json.dump({'x': r.x.tolist()}, open('placement.json', 'w'))
