import os
"""Drawing Hands in Lego: two hands with pencils, each drawing the other's sleeve, at 1.5x life size.

Hands: Blender Studio's "Hand - Realistic" mesh (CC0, hbm/hand.npz), posed by our own joints (hand_mesh.py).
Life-size geometry in mm (base plane z=0), cut into Lego plates and tiles (stud 8 mm, plate 3.2 mm world),
hollowed (2-stud walls, 3-plate roofs, 2x2 pillars), checked to be one connected piece, on white baseplates
(BASE_W x BASE_H studs) with the drawn sleeves in black tiles. Placement: placement.json (from opt_place.py).
Output: model.json (pieces [i, j, k, w, d, material, tile], mosaic, pencils), read by export_site.py and preview.html.
"""
import json, math, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT', os.path.join(HERE, 'model.json'))
S = float(os.environ.get('SCALE', 1.5))   # scale (world mm per life mm)
STUD, PLATE = 8.0, 3.2       # world mm

# ---------------------------------------------------------------- SDF helpers
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

def cone_capsule(p, a, b, ra, rb):
    """Round cone (capsule with linearly varying radius), approximate."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    ba = b - a; L2 = ba @ ba
    pa = p - a
    t = np.clip((pa @ ba) / L2, 0, 1)
    d = np.linalg.norm(pa - t[:, None] * ba, axis=1)
    return d - (ra + (rb - ra) * t)

def ellipsoid(p, c, r):
    q = (p - np.asarray(c)) / np.asarray(r)
    k0 = np.linalg.norm(q, axis=1)
    k1 = np.linalg.norm(q / np.asarray(r), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)

def rot_z(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def rot_y(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])

def d2v(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p)])

# ---------------------------------------------------------------- hand model
# Local frame of a RIGHT hand: origin at wrist centre, x towards the fingers,
# y towards the thumb, z out of the back of the hand.
FINGERS = {  # mcp position, segment lengths, radii (base of each segment + tip)
    'index':  ((96, 25, -1), (44, 26, 21), (10.5, 9.5, 8.6, 7.6)),
    'middle': ((100, 6, 0),  (48, 29, 22), (10.8, 9.8, 8.8, 7.8)),
    'ring':   ((96, -13, -1), (45, 28, 21), (10.2, 9.2, 8.4, 7.4)),
    'little': ((86, -30, -3), (35, 21, 19), (9.0, 8.2, 7.4, 6.6)),
}

def finger_chain(start, dirs, lens):
    pts = [np.asarray(start, float)]
    for d, L in zip(dirs, lens):
        pts.append(pts[-1] + L * d)
    return pts

def hand_parts(pose):
    """Return list of (kind, params) primitives + named landmarks in local frame."""
    caps, marks = [], {}
    # forearm / wrist (runs back into the sleeve)
    caps.append(('cap', (-14, 0, -3), (0, 0, -1), 30, 26, (1, 1, 0.62)))
    # palm body
    caps.append(('ell', (50, -2, -3), (50, 37, 15)))
    caps.append(('ell', (34, 22, -9), (28, 15, 14)))      # thenar
    caps.append(('ell', (40, -26, -7), (34, 11, 12)))     # hypothenar
    for name, (mcp, lens, radii) in FINGERS.items():
        base = np.array([14, mcp[1] * 0.55, -2])
        caps.append(('cap', base, mcp, 11, radii[0] + 0.5, None))    # metacarpal
        spread, f1, f2, f3 = pose[name]
        a = np.cumsum([f1, f2, f3])
        dirs = [d2v(spread, a[0]), d2v(spread * 0.8, a[1]), d2v(spread * 0.7, a[2])]
        pts = finger_chain(mcp, dirs, lens)
        for i in range(3):
            caps.append(('cap', pts[i], pts[i + 1], radii[i], radii[i + 1], None))
        marks[name] = pts
    # thumb: either three (yaw, pitch) segments, or ('reach', target, bulge) solved by IK
    cmc = np.array([20, 26, -12])
    tl = (44, 33, 27); tr = (13, 11.5, 10, 8.6)
    th = pose['thumb']
    if th[0] == 'reach':
        target = np.asarray(th[1], float) if th[1] is not None else marks['index'][-1] + np.array(th[3])
        bulge = np.asarray(th[2], float)
        d = target - cmc; D = np.linalg.norm(d); d /= D
        m = cmc + d * tl[0]
        m = cmc + tl[0] * (m - cmc + bulge * tl[0]) / np.linalg.norm(m - cmc + bulge * tl[0])
        # two-link from m to target, bending outwards (along bulge)
        e = target - m; E = min(np.linalg.norm(e), tl[1] + tl[2] - 0.1); e /= np.linalg.norm(e)
        a = (tl[1] ** 2 + E ** 2 - tl[2] ** 2) / (2 * tl[1] * E)
        a = math.acos(max(-1, min(1, a)))
        perp = bulge - (bulge @ e) * e; perp /= np.linalg.norm(perp)
        ip = m + tl[1] * (math.cos(a) * e + math.sin(a) * perp)
        tip = ip + tl[2] * (target - ip) / np.linalg.norm(target - ip) if np.linalg.norm(target - ip) > 1e-6 else ip
        pts = [cmc, m, ip, tip]
    else:
        pts = finger_chain(cmc, [d2v(*a) for a in th], tl)
    for i in range(3):
        caps.append(('cap', pts[i], pts[i + 1], tr[i], tr[i + 1], None))
    marks['thumb'] = pts
    return caps, marks

def eval_hand(pl, caps):
    d = None
    for c in caps:
        if c[0] == 'cap':
            _, a, b, ra, rb, sc = c
            q = pl if sc is None else pl / np.asarray(sc)
            di = cone_capsule(q, a, b, ra, rb)
            if sc is not None:
                di = di * min(sc)
        else:
            _, cc, r = c
            di = ellipsoid(pl, cc, r)
        d = di if d is None else smin(d, di, 6.0)
    return d

import hand_mesh as HM

def winding(P, T):
    """Generalised winding number of points P (N,3) w.r.t. triangles T (M,3,3)."""
    out = np.zeros(len(P))
    for i0 in range(0, len(P), 1500):
        p = P[i0:i0 + 1500]
        a = T[None, :, 0, :] - p[:, None, :]; b = T[None, :, 1, :] - p[:, None, :]; c = T[None, :, 2, :] - p[:, None, :]
        la, lb, lc = [np.linalg.norm(x, axis=2) for x in (a, b, c)]
        det = np.einsum('ijk,ijk->ij', a, np.cross(b, c))
        den = la * lb * lc + np.einsum('ijk,ijk->ij', a, b) * lc + np.einsum('ijk,ijk->ij', b, c) * la + np.einsum('ijk,ijk->ij', c, a) * lb
        out[i0:i0 + 1500] = np.arctan2(det, den).sum(1) / (2 * np.pi)
    return out

class Hand:
    def __init__(self, pose, wrist_xy, heading, pitch, roll, mirror, sleeve_len, palm_gap=4.0, sleeve_heading=None):
        self.sleeve_heading = heading if sleeve_heading is None else sleeve_heading
        self.Vl, marks = HM.pose(pose)
        self.mirror = mirror
        self.R = rot_z(math.radians(heading)) @ rot_y(math.radians(pitch)) @ rot_x(math.radians(roll))
        self.t = np.array([wrist_xy[0], wrist_xy[1], 0.0])
        self.heading = heading
        self.sleeve_len = sleeve_len
        self.t[2] = 0.0
        Vw = self.to_world(self.Vl)
        palm = (HM.V0[:, 0] > 20) & (HM.V0[:, 0] < 70) & (np.abs(HM.V0[:, 1]) < 35)
        self.t[2] = palm_gap - Vw[palm, 2].min()
        self.Vw = self.to_world(self.Vl)
        self.T = self.Vw[HM.F]
        self.marks = {k: [self.to_world(np.asarray(P)[None])[0] for P in v] for k, v in marks.items()}
        lo = self.Vw.min(0) - 3; hi = self.Vw.max(0) + 3
        self.box = (lo, hi)

    def columns(self, lo, cs, ps, nx, ny, nz):
        """Occupancy of the grid by ray parity along vertical columns."""
        occ = np.zeros((nx, ny, nz), bool)
        keepv = self.Vl[:, 0] > -22
        hits = {}
        for tri in self.T:
            xy = tri[:, :2]
            i0 = int(math.floor((xy[:, 0].min() - lo[0]) / cs - 0.5)); i1 = int(math.ceil((xy[:, 0].max() - lo[0]) / cs - 0.5))
            j0 = int(math.floor((xy[:, 1].min() - lo[1]) / cs - 0.5)); j1 = int(math.ceil((xy[:, 1].max() - lo[1]) / cs - 0.5))
            if i1 < i0 or j1 < j0: continue
            I, Jj = np.meshgrid(np.arange(max(i0, 0), min(i1, nx - 1) + 1), np.arange(max(j0, 0), min(j1, ny - 1) + 1), indexing='ij')
            if I.size == 0: continue
            px = lo[0] + (I + 0.5) * cs; py = lo[1] + (Jj + 0.5) * cs
            (x0, y0), (x1, y1), (x2, y2) = xy
            d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(d) < 1e-12: continue
            l0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / d
            l1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / d
            l2 = 1 - l0 - l1
            m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
            z = l0 * tri[0, 2] + l1 * tri[1, 2] + l2 * tri[2, 2]
            for ii, jj, zz in zip(I[m], Jj[m], z[m]):
                hits.setdefault((ii, jj), []).append(zz)
        zc = (np.arange(nz) + 0.5) * ps
        for (ii, jj), zs in hits.items():
            zs = np.sort(zs)
            for k in range(0, len(zs) - 1, 2):
                occ[ii, jj] |= (zc > zs[k]) & (zc < zs[k + 1])
        # drop what lies behind the wrist (inside the sleeve)
        X, Y = np.meshgrid(lo[0] + (np.arange(nx) + 0.5) * cs, lo[1] + (np.arange(ny) + 0.5) * cs, indexing='ij')
        pts = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], 1)
        # cut where the sleeve begins (in the sleeve's own frame, so a wrist that is bent
        # relative to the sleeve has no wedge-shaped gap), but never further back than -45 mm
        cuff, bk = self.sleeve_geom()
        u = (pts[:, :2] - cuff) @ bk
        v = (pts[:, :2] - cuff) @ np.array([-bk[1], bk[0]])
        lx = self.to_local(pts)[:, 0]
        # the forearm (behind the wrist) only where the cuff covers it sideways
        back = ((u > 4) | (lx < -45) | ((lx < -12) & (np.abs(v) > 42)) | ((lx < 0) & (u > -16) & (np.abs(v) > 42))).reshape(nx, ny)
        occ[back] = False
        return occ

    def to_world(self, pl):
        pl = pl.copy()
        if self.mirror:
            pl[:, 1] *= -1
        return pl @ self.R.T + self.t

    def to_local(self, pw):
        pl = (pw - self.t) @ self.R
        if self.mirror:
            pl[:, 1] *= -1
        return pl


    # sleeve: elliptic cylinder along the forearm axis, squashed towards the paper
    def sleeve_geom(self):
        h = math.radians(self.sleeve_heading)
        back = -np.array([math.cos(h), math.sin(h)])
        cuff = self.t[:2] + back * 12          # cuff opening, just behind the wrist
        return cuff, back

    def sleeve_sdf(self, pw, R=40):
        """A shirt sleeve lying on the paper: rounded top over straight sides, a turned-back cuff
        at the wrist, diagonal folds, flattening into the drawing further back.
        Returns <0 inside (not a true distance)."""
        cuff, back = self.sleeve_geom()
        rel = pw[:, :2] - cuff
        u = rel @ back
        v = rel @ np.array([-back[1], back[0]])
        z = pw[:, 2]
        fw = (self.Vl[:, 0] > -12) & (self.Vl[:, 0] < 0)
        Htop = float(self.Vw[fw, 2].max()) + 4
        CL = 24                                   # cuff length
        t = np.clip((u - CL - 8) / (self.sleeve_len - CL - 8), 0, 1)
        sc = 1 - t * t * (3 - 2 * t)              # height scale: 1 near the cuff -> 0
        sc = np.maximum(sc, 0.0)
        Rw = R + 0.05 * np.maximum(u - CL, 0)
        H = Htop * sc
        # folds: oblique ridges, fading as the sleeve flattens
        fold = np.sin(2 * np.pi * (u + 0.7 * v) / 46.0)
        H = H * (1 + 0.07 * fold * (u > CL + 4))
        Rw = Rw + 1.5 * fold * (u > CL + 4) * sc
        # cuff band and the groove behind it
        incuff = u < CL
        groove = (u >= CL) & (u < CL + 4)
        Rw = np.where(incuff, R + 5, np.where(groove, R - 1, Rw))
        H = np.where(incuff, Htop + 3, np.where(groove, Htop - 3, H))
        # rounded top over straight sides
        q = np.clip(np.abs(v) / Rw, 0, 1)
        top = H * np.sqrt(1 - q ** 2.6)
        d = np.maximum(z - top, np.abs(v) - Rw)
        d = np.maximum(d, -u)                     # open at the cuff
        d = np.maximum(d, u - self.sleeve_len)
        d = np.where(H < 0.8, 1.0, d)
        # the cuff's opening: hollow just inside the rim, so the wrist comes out of a ring
        hole = (u < 10) & (np.abs(v) < Rw - 5) & (z < top - 5)
        d = np.where(hole, 1.0, d)             # flat part: drawn, not built
        return d

# ---------------------------------------------------------------- the scene
K = 0.45    # life mm per pixel of the reference picture (hand ~420 px = 190 mm)
def img(px, py):
    return ((px - 500) * K, (480 - py) * K)

upper_pose = {   # right hand, writing grip (degrees relative to the mesh's relaxed pose)
    'index':  (2, 14, 30, 12),
    'middle': (-2, 30, 50, 25),
    'ring':   (-4, 42, 60, 28),
    'little': (-6, 48, 62, 28),
    'thumb':  (10, 15, 'index+', 0),
}
lower_pose = {   # left hand, pinching the pencil between thumb tip and index fingertip, as in the print
    'index':  (3, 22, 30, 12),
    'middle': (0, 12, 22, 10),
    'ring':   (-3, 14, 22, 10),
    'little': (-6, 16, 24, 10),
    'thumb':  (10, 18, 'index+', 0),
}
W1, K1 = img(505, 245), img(255, 292)
W2, K2 = img(548, 718), img(748, 526)
head1 = math.degrees(math.atan2(K1[1] - W1[1], K1[0] - W1[0]))
head2 = math.degrees(math.atan2(K2[1] - W2[1], K2[0] - W2[0]))
# placement found by opt_place.py: each pencil tip on the other's straight sleeve edge, no collisions
_X = json.load(open(os.path.join(HERE, 'placement.json')))['x']
def _rot(v, deg):
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([c * v[0] - s_ * v[1], s_ * v[0] + c * v[1]])
_u, _l = list(_X[:7]), list(_X[7:])
# Alon 2026-12-10: pull the hands apart horizontally, slightly longer sleeves
SPREAD = float(os.environ.get('SPREAD', 22)); EXTRA = float(os.environ.get('EXTRA', 12))
_u[0] -= SPREAD; _l[0] += SPREAD; _u[6] += EXTRA; _l[6] += EXTRA
upper = Hand(upper_pose, np.array(W1) + _u[:2], head1 + _u[2], 4, 12, False, _u[6], palm_gap=14, sleeve_heading=head1 + _u[2] + _u[3])
lower = Hand(lower_pose, np.array(W2) + _l[:2], head2 + _l[2], 1, 6, True, _l[6], palm_gap=6, sleeve_heading=head2 + _l[2] + _l[3])
R_SLEEVE = 40
PAPER_C = np.array(img(497, 481)); PAPER_SIDE = 890 * K; PAPER_ANG = math.radians(-15.3)
# Lego-base variant: white baseplates (3x3 of 32x32 studs, on the brick grid), sleeves drawn in black tiles
CS = STUD / S                                 # life mm per stud (4 at 2x)
BASE_N = int(round(384 / CS)); BASE_I0 = int(round((-192 + 225) / CS))   # 96 studs from cell 8 at 2x; 72 from 6 at 1.5x
BASE_LO = -225 + CS * BASE_I0
PAPER_C = np.array([BASE_LO + CS / 2 * BASE_N, BASE_LO + CS / 2 * BASE_N]); PAPER_SIDE = CS * BASE_N; PAPER_ANG = 0.0
# rectangular base of whole 32x32 baseplates (BASE_W x BASE_H studs, centred where the square base was);
# the voxel grid grows by PAD cells on every side (a multiple of 6 keeps the pillar spacing on the same cells)
BASE_W = int(os.environ.get('BASE_W', 96)); BASE_H = int(os.environ.get('BASE_H', 64))
PAD = int(os.environ.get('PAD', 12))
BASE_IX = BASE_I0 + (BASE_N - BASE_W) // 2 + PAD; BASE_JY = BASE_I0 + (BASE_N - BASE_H) // 2 + PAD   # grid cells
PAPER_HALF = np.array([CS * BASE_W / 2, CS * BASE_H / 2])

def to_edge(p, d):
    """Distance from p along d to the paper's edge."""
    c, s_ = math.cos(PAPER_ANG), math.sin(PAPER_ANG)
    ax = [np.array([c, s_]), np.array([-s_, c])]
    best = 1e9
    for a_ in ax:
        q = (p - PAPER_C) @ a_; dd = d @ a_
        if abs(dd) > 1e-9:
            h_ = PAPER_HALF[0] if a_ is ax[0] else PAPER_HALF[1]
            for lim in (h_ - 0.5, -h_ + 0.5):
                t = (lim - q) / dd
                if t > 0: best = min(best, t)
    return best

def grip(hand, wt=0.5):
    th, ix = hand.marks['thumb'][-1], hand.marks['index'][2]
    g = wt * th + (1 - wt) * ix
    g[2] = max(g[2], 16.0)
    return g

def pencil_from_grip(g, plan_dir, elev, length):
    d = np.asarray(plan_dir, float); d /= np.linalg.norm(d)
    e = math.radians(elev)
    tip = np.array([*(g[:2] - d * g[2] / math.tan(e)), 0.0])
    u = np.array([d[0] * math.cos(e), d[1] * math.cos(e), math.sin(e)])
    return tip, u, length

G1, G2 = grip(upper), grip(lower, 0.7)
P1 = pencil_from_grip(G1, _rot(np.array((280, 500)) / np.hypot(280, 500), _u[2] + _u[5]), _u[4], 185)
G2 = grip(lower)
P2 = pencil_from_grip(G2, _rot(np.array((-0.25, -0.97)) / np.hypot(0.25, 0.97), _l[2] + _l[5]), _l[4], 200)
T1, T2 = P1[0][:2], P2[0][:2]

def in_paper(p, margin=0.5):
    c, s_ = math.cos(PAPER_ANG), math.sin(PAPER_ANG)
    q = p - PAPER_C
    return abs(q @ np.array([c, s_])) < PAPER_HALF[0] - margin and abs(q @ np.array([-s_, c])) < PAPER_HALF[1] - margin

def clip(pts):
    out = []
    for p in pts:
        if not in_paper(p): break
        out.append(p)
    return out

def sleeve_sketch(h, tip, R=None):
    """The drawn part of a sleeve: a straight band with parallel sides, a little looser than the cuff,
    continuing the built sleeve to the base's edge. The side facing the other hand runs straight to that
    hand's pencil tip and stops there (it is still being drawn); the far side runs off the base."""
    R = R or R_SLEEVE + 0.05 * h.sleeve_len
    cuff, back = h.sleeve_geom()
    side0 = np.array([-back[1], back[0]])
    P = lambda u, v: cuff + back * u + side0 * v
    u0 = h.sleeve_len - 20
    uT, vT = (tip - cuff) @ back, (tip - cuff) @ side0
    sg = 1 if vT > 0 else -1
    Rd = abs(vT)                                        # the drawn sleeve's half-width
    def blouse(u):                                      # from the cuff's width out to the sleeve's, over 14 mm
        t = np.clip((u - u0) / 14.0, 0, 1); t = t * t * (3 - 2 * t)
        return R + (Rd - R) * t
    lead = [P(u, sg * R) for u in np.linspace(0, u0, 10)]
    leadf = [P(u, -sg * R) for u in np.linspace(0, u0, 10)]
    near = [P(u, sg * blouse(u)) for u in np.arange(u0, uT, 2.0)] + [tip]
    far = clip([P(u, -sg * blouse(u)) for u in np.arange(u0, u0 + 400, 2.0)])
    lines = [(lead + near, 1.0), (leadf + far, 1.0)]
    # a few fold strokes, slanting in from the far side
    for frac in (0.35, 0.6, 0.85):
        u = u0 + 14 + frac * (uT - u0 - 14)
        pts = [P(u + 8 * t, -sg * Rd * (1 - 0.35 * t)) for t in np.linspace(0, 1, 4)]
        lines.append((pts, 0.45))
    return lines

SK1 = sleeve_sketch(upper, T2)    # the lower hand's pencil draws the upper sleeve
SK2 = sleeve_sketch(lower, T1)

PEN_EXACT = os.environ.get('PEN_EXACT', '1') == '1'
PEN_Z0 = 1.7 / S         # the pencil's point rests on a stud top of the baseplate (1.7 mm)
PEN_R = 8.2 / S - 1.2     # life mm, so that r + 1.2 is the pencil's radius (8 mm world) plus 0.2 mm

def pencil_sdf(pw, P, r=4.0):
    tip, u, L = P
    tip = tip + np.array([0, 0, PEN_Z0])
    return cone_capsule(pw, tip, tip + u * L, r + 1.2, r + 1.2)

# ---------------------------------------------------------------- voxelise
def build():
    lo = np.array([-225.0, -225.0]) - PAD * CS; hi = np.array([225.0, 225.0]) + PAD * CS   # life mm
    cs = STUD / S; ps = PLATE / S
    nx = int((hi[0] - lo[0]) / cs); ny = int((hi[1] - lo[1]) / cs); nz = int(95 / ps)
    xs = lo[0] + (np.arange(nx) + 0.5) * cs
    ys = lo[1] + (np.arange(ny) + 0.5) * cs
    zs = (np.arange(nz) + 0.5) * ps
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing='ij')
    pts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    mat = np.zeros(len(pts), np.uint8)     # 0 empty 1 skin 2 sleeve 3 shadow
    step = 400000
    for i0 in range(0, len(pts), step):
        p = pts[i0:i0 + step]
        slv = np.minimum(upper.sleeve_sdf(p), lower.sleeve_sdf(p))
        pen = np.minimum(pencil_sdf(p, P1), pencil_sdf(p, P2))
        if PEN_EXACT:
            # empty every cell that any part of the pencil (a 2x2 round brick, radius 8 mm, + 0.3 mm) touches:
            # test points across the whole cell, not just its centre
            near = pen < 8.0 / S
            q = p[near]; best = np.full(len(q), 1e9)
            G5 = (-0.5, -0.25, 0, 0.25, 0.5)
            for dx in G5:
                for dy in G5:
                    for dz in G5:
                        qq = q + np.array([dx * cs, dy * cs, dz * ps])
                        best = np.minimum(best, np.minimum(pencil_sdf(qq, P1, PEN_R), pencil_sdf(qq, P2, PEN_R)))
            pen = pen.copy(); pen[near] = best
        m = np.zeros(len(p), np.uint8)
        m[slv < 0] = 2
        m[pen < 0] = 255
        mat[i0:i0 + step] = m
    V = mat.reshape(nx, ny, nz)
    hand = upper.columns(lo, cs, ps, nx, ny, nz) | lower.columns(lo, cs, ps, nx, ny, nz)
    pen = V == 255
    V[hand & (V != 2)] = 1
    V[pen] = 0
    global PENM
    PENM = pen.copy()      # the pencils' tunnels: nothing may be put there later (shadow fill, pillars, supports)
    # shadow fill: under the solid, set back one stud from its outline
    solid = V > 0
    any_col = solid.any(2)
    first = np.where(any_col, solid.argmax(2), 0)
    skin_bottom = np.take_along_axis(V, first[:, :, None], 2)[:, :, 0] == 1
    inner = any_col.copy()
    for _ in range(3):
        nxt = inner.copy()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nxt &= np.roll(inner, (dx, dy), (0, 1))
        inner = nxt
    inner &= skin_bottom
    for i, j in zip(*np.nonzero(inner & (first > 0))):
        V[i, j, :first[i, j]] = 3
    V[PENM] = 0
    return V, lo

SIZES = [(2, 4), (2, 3), (2, 2), (1, 4), (1, 3), (1, 2), (1, 1)]

def tile_layer(mask, k, rng):
    """Greedy tiling of a 2D boolean mask, orientation alternating by layer."""
    nx, ny = mask.shape
    left = mask.copy(); out = []
    cells = list(zip(*np.nonzero(mask)))
    order = rng.permutation(len(cells))
    for (w, d) in SIZES:
        shapes = [(w, d), (d, w)] if k % 2 else [(d, w), (w, d)]
        for oi in order:
            i, j = cells[oi]
            if not left[i, j]:
                continue
            for (a, b) in shapes:
                if i + a <= nx and j + b <= ny and left[i:i + a, j:j + b].all():
                    left[i:i + a, j:j + b] = False
                    out.append((int(i), int(j), a, b))
                    break
    return out


def hollow(V, wall=16.0, roof=9.6, pitch=6):
    """Keep a skin about two studs thick at the sides and three plates on top; inside, keep 2x2 pillars
    every `pitch` studs, running from the floor of each cavity to its roof (material 4)."""
    from scipy import ndimage
    solid = V > 0
    # outside = empty space; the baseplate below counts as solid (a cavity may open onto it)
    pad = np.pad(solid, ((1, 1), (1, 1), (1, 0)), constant_values=False)
    pad[:, :, 0] = True
    st_, pl_ = STUD, PLATE * wall / roof
    dist = ndimage.distance_transform_edt(pad, sampling=(st_, st_, pl_))[1:-1, 1:-1, 1:]
    cavity = solid & (dist > wall + 1e-6)
    # no floating cavities: a cavity cell needs cavity (or the baseplate) directly below it
    for k in range(1, cavity.shape[2]):
        cavity[:, :, k] &= cavity[:, :, k - 1] | ~solid[:, :, k - 1]
    nx, ny, nz = V.shape
    I, J = np.meshgrid(np.arange(nx), np.arange(ny), indexing='ij')
    pillar_col = ((I % pitch) < 2) & ((J % pitch) < 2)
    W = V.copy()
    W[cavity] = 0
    W[cavity & pillar_col[:, :, None]] = 4
    print('hollow: removed', int(cavity.sum() - (cavity & pillar_col[:, :, None]).sum()), 'cells, pillars',
          int((W == 4).sum()), 'cells', file=sys.stderr)
    return W

LOOSE = []
def check_structure(pieces, nx, ny, nz):
    """Connectivity of the plate stack: two pieces in adjacent layers are joined by the studs they share.
    Reports pieces not joined to the baseplate, pieces held by a single stud, and the smallest number of
    studs joining each layer to the one below (per connected part)."""
    owner = {}
    for n, (i, j, k, a, b, m, t) in enumerate(pieces):
        for q in range(a):
            for r in range(b):
                owner[(i + q, j + r, k)] = n
    parent = list(range(len(pieces) + 1)); BASE = len(pieces)
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a_, b_):
        ra, rb = find(a_), find(b_)
        if ra != rb: parent[ra] = rb
    contact = [0] * len(pieces); below = [0] * len(pieces)
    for (i, j, k), n in owner.items():
        if k == 0:
            union(n, BASE); contact[n] += 1; below[n] += 1
        m_ = owner.get((i, j, k - 1))
        if m_ is not None:
            union(n, m_); contact[n] += 1; contact[m_] += 1; below[n] += 1
    loose = [n for n in range(len(pieces)) if find(n) != find(BASE)]
    one = [n for n in range(len(pieces)) if contact[n] == 1]
    hanging = [n for n in range(len(pieces)) if below[n] == 0]
    comps = {}
    for n in loose: comps.setdefault(find(n), []).append(n)
    LOOSE.clear(); LOOSE.extend(loose)
    return {'loose_groups': sorted([(len(v), pieces[v[0]][:3], pieces[v[0]][5]) for v in comps.values()], reverse=True)[:12],
            'not_connected_to_base': len(loose), 'single_stud_pieces': len(one),
            'pieces_with_nothing_below': len(hanging)}

def mosaic(V, lo):
    """Rasterise the sleeve drawing into 1-stud-wide lines of black tiles on the baseplate grid."""
    cs = STUD / S
    cells = set(); rounds = []
    def cell(p):
        return (int(math.floor((p[0] - lo[0]) / cs)), int(math.floor((p[1] - lo[1]) / cs)))
    marks = []
    for pts, w in list(SK1) + list(SK2) + marks:
        pts = np.asarray(pts, float)
        if len(pts) > 10 and np.linalg.norm(pts[0] - pts[-1]) < 1e-6 and w == 0.6:   # cufflink ring
            c = cell(pts.mean(0)); rounds.append(list(c)); continue
        prev = None
        for a, b in zip(pts[:-1], pts[1:]):
            n = max(2, int(np.linalg.norm(b - a) / 0.5))
            for t in np.linspace(0, 1, n):
                c = cell(a + (b - a) * t)
                if prev is not None and c != prev and c[0] != prev[0] and c[1] != prev[1]:
                    cells.add((c[0], prev[1]))          # keep the line 4-connected
                cells.add(c); prev = c
    occ = V[:, :, 0] > 0
    cells = {c for c in cells if BASE_IX <= c[0] < BASE_IX + BASE_W and BASE_JY <= c[1] < BASE_JY + BASE_H and not occ[c]}
    cells -= {tuple(r) for r in rounds}
    for T in (T1, T2):                                   # leave the pencil's own cell for its tip
        cells.discard(cell(T))
    left = set(cells); out = []
    for c in sorted(cells):
        if c not in left: continue
        L = 1
        while L < 4 and (c[0] + L, c[1]) in left: L += 1
        if L > 1:
            for q in range(L): left.discard((c[0] + q, c[1]))
            out.append([c[0], c[1], L, 1]); continue
        L = 1
        while L < 4 and (c[0], c[1] + L) in left: L += 1
        for q in range(L): left.discard((c[0], c[1] + q))
        out.append([c[0], c[1], 1, L])
    return out, rounds

def main():
    V, lo = build()
    global SOLID0
    SOLID0 = V > 0
    if os.environ.get('HOLLOW', '1') == '1':
        V = hollow(V)
        V[PENM] = 0
    nx, ny, nz = V.shape
    print('grid', V.shape, 'cells', int((V > 0).sum()), file=sys.stderr)
    rng = np.random.default_rng(1)
    from scipy import ndimage
    def tile_all(V):
        rng = np.random.default_rng(1)
        pieces, stats = [], {}
        for k in range(nz):
            above = V[:, :, k + 1] > 0 if k + 1 < nz else np.zeros((nx, ny), bool)
            for m in (1, 2, 3, 4):
                layer = V[:, :, k] == m
                if not layer.any():
                    continue
                for kind, msk in (('tile', layer & ~above), ('plate', layer & above)):
                    for (i, j, a, b) in tile_layer(msk, k, rng):
                        pieces.append([i, j, k, a, b, m, 1 if kind == 'tile' else 0])
                        key = f"{kind} {min(a,b)}x{max(a,b)}"
                        stats[key] = stats.get(key, 0) + 1
        return pieces, stats
    # roof plates over a cavity that rest on nothing get a support cell under them; repeat until settled
    for it in range(int(os.environ.get('SUPPORT_PASSES', 0)) + 1):
        pieces, stats = tile_all(V)
        added = 0
        if int(os.environ.get('SUPPORT_PASSES', 0)) == 0: break
        for (i, j, k, a, b, m, t) in pieces:
            if k == 0: continue
            blk = V[i:i + a, j:j + b, k - 1]
            if (blk > 0).any(): continue
            # prop it with a column down to whatever lies below in the cavity (or the baseplate)
            for q in range(a):
                for r in range(b):
                    kk = k - 1
                    if not SOLID0[i + q, j + r, kk]: continue
                    while kk >= 0 and V[i + q, j + r, kk] == 0 and SOLID0[i + q, j + r, kk]:
                        V[i + q, j + r, kk] = 4; added += 1; kk -= 1
        print('support pass', it, 'added', added, file=sys.stderr)
        if not added or it == int(os.environ.get('SUPPORT_PASSES', 0)): break
    # anything not joined to the baseplate (fingertip bits cut off by the paper or the pencil slot) gets a
    # dark support column underneath, down to the first piece or the baseplate
    for it in range(4):
        st = check_structure(pieces, nx, ny, nz)
        if not LOOSE: break
        for n in list(LOOSE):
            i, j, k, a, b, m, t = pieces[n]
            for q in range(a):
                for r in range(b):
                    kk = k - 1
                    while kk >= 0 and V[i + q, j + r, kk] == 0 and not PENM[i + q, j + r, kk]:
                        V[i + q, j + r, kk] = 3; kk -= 1
        pieces, stats = tile_all(V)
        print('loose fix', it, st['not_connected_to_base'], file=sys.stderr)
    # whatever is still loose (a sliver cut off by a pencil's tunnel, with the tunnel under it) is left out
    st = check_structure(pieces, nx, ny, nz)
    if LOOSE:
        for n in list(LOOSE):
            i, j, k, a, b, m, t = pieces[n]
            V[i:i + a, j:j + b, k] = 0
        print('dropped loose pieces', len(LOOSE), file=sys.stderr)
        pieces, stats = tile_all(V)
    filled = V > 0
    # realistic count: the visible skin in plates and tiles, the inner part of the walls in bricks
    # (3 plates tall), pillars as 2x2 bricks
    outside = ~ndimage.binary_fill_holes(filled) if False else ~filled
    surf = filled & ndimage.binary_dilation(~filled & ~SOLID0 | np.zeros_like(filled), structure=ndimage.generate_binary_structure(3, 1))
    inner = filled & ~surf & (V != 4)
    surf_pieces = sum(len(tile_layer(surf[:, :, k] & (V[:, :, k] == m), k, np.random.default_rng(2)))
                      for k in range(nz) for m in (1, 2, 3))
    REAL = {'skin_plates_and_tiles': int(surf_pieces), 'inner_bricks': int(inner.sum() / 15),
            'pillar_bricks': int((V == 4).sum() / 12)}
    REAL['total'] = sum(REAL.values())
    print('realistic count', REAL, file=sys.stderr)
    depth = ndimage.distance_transform_cdt(np.pad(filled, 1), metric='taxicab')[1:-1, 1:-1, 1:-1]
    # count estimate for approach B: core (depth>=3 in plate units ~ >1 stud in) as bricks
    core = (depth >= 3) & filled
    shell_cells = int(filled.sum() - core.sum())
    est_core_bricks = int(core.sum() / (3 * 5.5))
    est_shell = int(shell_cells / 4.2)
    # pencils (world mm)
    pens = []
    for P in (P1, P2):
        tip, u, L = P
        pens.append({'tip': (tip * S + np.array([0, 0, 1.7])).tolist(), 'dir': u.tolist(), 'len': L * S})
    lines = [{'pts': (np.array(p) * S).tolist(), 'w': w} for p, w in SK1 + SK2]
    lines += [{'pts': (np.array([T[:2] + d for d in ((-3, 2), (4, -1), (12, 3))]) * S).tolist(), 'w': 0.6} for T in (T1, T2)]
    out = {'stud': STUD, 'plate': PLATE, 'origin': (lo * S).tolist(), 'grid': [nx, ny, nz],
           'pieces': pieces, 'pencils': pens, 'lines': lines,
           'paper': {'center': (np.array(img(497, 481)) * S).tolist(), 'side': 890 * K * S,
                     'angle': -15.3}}
    out['base'] = {'i0': BASE_IX, 'j0': BASE_JY, 'n': BASE_W, 'ni': BASE_W, 'nj': BASE_H}
    out['structure'] = check_structure(pieces, nx, ny, nz)
    print('structure', out['structure'], file=sys.stderr)
    out['mosaic'], out['round'] = mosaic(V, lo)
    json.dump(out, open(OUT, 'w'))
    total = len(pieces)
    for nm, h in (('upper', upper), ('lower', lower)):
        print(nm, 'zmax(front of wrist)', round(float(h.Vw[h.Vl[:, 0] > -22][:, 2].max()), 1), file=sys.stderr)
        print(nm, 'wrist z', round(h.t[2], 1), {k: [round(float(p[2]), 1) for p in v] for k, v in h.marks.items()}, file=sys.stderr)
    print(json.dumps({'render_pieces': total, 'by_kind': stats,
                      'cells': int(filled.sum()), 'shell_cells': shell_cells,
                      'est_core_bricks': est_core_bricks, 'est_shell_pieces': est_shell,
                      'height_mm': float(nz * PLATE), 'top_layer': int(np.nonzero(filled.any((0, 1)))[0].max()),
                      'upper_marks_z': {k: float(v[-1][2]) for k, v in upper.marks.items()},
                      'pencil_tips': [P1[0].tolist(), P2[0].tolist()]}, indent=1))

if __name__ == '__main__':
    main()
