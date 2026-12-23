"""Procedural 'drawing hands' at 2x life, cut into Lego plates.

Life-size geometry in mm (paper plane z=0), evaluated as a signed distance field.
Lego grid at 2x: stud 8 mm world = 4 mm life, plate 3.2 mm world = 1.6 mm life.
Output: pieces.json for render.html.
"""
import json, math, sys
import numpy as np

OUT = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'model3.json')
S = 2.0                      # scale (world mm per life mm)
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
lower_pose = {   # left hand, fingers spread, the thumb holding the pencil against the index
    'index':  (3, 10, 26, 10),
    'middle': (0, 10, 20, 8),
    'ring':   (-3, 12, 20, 8),
    'little': (-6, 14, 22, 8),
    'thumb':  (10, 18, None, 0),
}
W1, K1 = img(505, 245), img(255, 292)
W2, K2 = img(548, 718), img(748, 526)
head1 = math.degrees(math.atan2(K1[1] - W1[1], K1[0] - W1[0]))
head2 = math.degrees(math.atan2(K2[1] - W2[1], K2[0] - W2[0]))
upper = Hand(upper_pose, W1, head1, 4, 12, False, 95, palm_gap=14, sleeve_heading=181)
lower = Hand(lower_pose, W2, head2, 1, 6, True, 95, palm_gap=6, sleeve_heading=8)
R_SLEEVE = 40
PAPER_C = np.array(img(497, 481)); PAPER_SIDE = 890 * K; PAPER_ANG = math.radians(-15.3)
# Lego-base variant: white baseplates (3x3 of 32x32 studs, on the brick grid), sleeves drawn in black tiles
BASE_N = 96; BASE_I0 = 8                      # cells i0..i0+95 of the brick grid (lo = -225 life mm, 4 mm studs)
BASE_LO = -225 + 4 * BASE_I0
PAPER_C = np.array([BASE_LO + 2 * BASE_N, BASE_LO + 2 * BASE_N]); PAPER_SIDE = 4 * BASE_N; PAPER_ANG = 0.0

def to_edge(p, d):
    """Distance from p along d to the paper's edge."""
    c, s_ = math.cos(PAPER_ANG), math.sin(PAPER_ANG)
    ax = [np.array([c, s_]), np.array([-s_, c])]
    best = 1e9
    for a_ in ax:
        q = (p - PAPER_C) @ a_; dd = d @ a_
        if abs(dd) > 1e-9:
            for lim in (PAPER_SIDE / 2 - 0.5, -PAPER_SIDE / 2 + 0.5):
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
P1 = pencil_from_grip(G1, (280, 500), 52, 185)
G2 = 0.5 * (lower.marks['thumb'][2] + lower.marks['index'][1]); G2[2] = max(G2[2], 20.0)
P2 = pencil_from_grip(G2, (-0.25, -0.97), 40, 200)
T1, T2 = P1[0][:2], P2[0][:2]

def in_paper(p, margin=0.5):
    c, s_ = math.cos(PAPER_ANG), math.sin(PAPER_ANG)
    q = p - PAPER_C
    return abs(q @ np.array([c, s_])) < PAPER_SIDE / 2 - margin and abs(q @ np.array([-s_, c])) < PAPER_SIDE / 2 - margin

def clip(pts):
    out = []
    for p in pts:
        if not in_paper(p): break
        out.append(p)
    return out

def sleeve_sketch(h, tip, R=None):
    """The drawn part of a sleeve: a band of (nearly) constant width that continues the built sleeve
    to the paper's edge, turning gently so that its edge facing the other hand passes through that
    hand's pencil tip. That edge is still being drawn: it stops at the tip."""
    R = R or R_SLEEVE + 0.05 * h.sleeve_len
    cuff, back = h.sleeve_geom()
    A = cuff + back * (h.sleeve_len - 20)
    side0 = np.array([-back[1], back[0]])
    sg = 1 if (tip - A) @ side0 > 0 else -1
    ang0 = math.atan2(back[1], back[0])
    def centre(theta, n=160, step=3.0, turn=60.0):
        pts, dirs = [A.copy()], []
        p = A.copy()
        for i in range(n):
            a_ = ang0 + (theta - ang0) * min(1, i * step / turn)
            d = np.array([math.cos(a_), math.sin(a_)])
            p = p + d * step; pts.append(p.copy()); dirs.append(d)
        dirs.append(dirs[-1])
        return np.array(pts), np.array(dirs)
    def near_err(theta):
        C, Dd = centre(theta)
        N = np.stack([-Dd[:, 1], Dd[:, 0]], 1)
        E = C + sg * R * N
        i = np.argmin(np.linalg.norm(E - tip, axis=1))
        return np.linalg.norm(E[i] - tip), i
    best = min(np.linspace(ang0 - 0.35, ang0 + 0.35, 71), key=lambda th: near_err(th)[0])
    C, Dd = centre(best)
    N = np.stack([-Dd[:, 1], Dd[:, 0]], 1)
    iT = int(np.argmin(np.abs(np.einsum('ij,ij->i', tip - C, Dd))))
    rT = sg * ((tip - C[iT]) @ N[iT])                  # how wide the drawn sleeve must open to reach the tip
    def rr(i):
        t = min(i / max(iT, 1), 1.0); t = t * t * (3 - 2 * t)
        return R + (rT - R) * t
    near = [C[i] + sg * rr(i) * N[i] for i in range(iT)] + [tip]
    far = clip([C[i] - sg * R * N[i] for i in range(len(C))])
    # the built sleeve's own edges, under the bricks, joining the drawn ones
    P = lambda u, v: cuff + back * u + side0 * v
    lead = [P(u, sg * R) for u in np.linspace(0, h.sleeve_len - 20, 10)]
    leadf = [P(u, -sg * R) for u in np.linspace(0, h.sleeve_len - 20, 10)]
    lines = [(lead + near, 1.0), (leadf + far, 1.0)]
    # the turned-back cuff of the drawn sleeve: its edge runs from the pencil tip across the sleeve,
    # with a cufflink drawn just inside it
    j = min(iT + 12, len(far) - 1)
    a_, b_ = tip, C[j] - sg * R * N[j]
    lines.append(([a_ + (b_ - a_) * t + N[j] * 3 * math.sin(math.pi * t) for t in np.linspace(0, 1, 14)], 0.9))
    m = a_ + (b_ - a_) * 0.28 - Dd[j] * 14
    ring = [m + Dd[j] * 6 * math.cos(t) + N[j] * 4 * math.sin(t) for t in np.linspace(0, 2 * math.pi, 16)]
    lines.append((ring, 0.6))
    # folds: short slanting strokes across the band, and a crease along it
    L = min(iT, len(far))
    for k, frac in enumerate((0.18, 0.42, 0.66, 0.9)):
        i = int(frac * L)
        if i < 2: continue
        vs = np.linspace(-0.55, 0.45, 7) * (1 if k % 2 else -1)
        lines.append(([C[i] + Dd[i] * (-14 * v_) + N[i] * (v_ * R) + N[i] * 2 * math.sin(3 * v_) for v_ in vs], 0.45))
    pass  # crease omitted in the Lego-tile drawing: lines.append(([C[i] - sg * 0.45 * R * N[i] + Dd[i] * 0 for i in range(4, int(0.85 * L), 6)], 0.35))
    return lines

SK1 = sleeve_sketch(upper, T2)    # the lower hand's pencil draws the upper sleeve
SK2 = sleeve_sketch(lower, T1)

def pencil_sdf(pw, P, r=4.0):
    tip, u, L = P
    return cone_capsule(pw, tip, tip + u * L, r + 1.2, r + 1.2)

# ---------------------------------------------------------------- voxelise
def build():
    lo = np.array([-225.0, -225.0]); hi = np.array([225.0, 225.0])   # life mm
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
        m = np.zeros(len(p), np.uint8)
        m[slv < 0] = 2
        m[pen < 0] = 255
        mat[i0:i0 + step] = m
    V = mat.reshape(nx, ny, nz)
    hand = upper.columns(lo, cs, ps, nx, ny, nz) | lower.columns(lo, cs, ps, nx, ny, nz)
    pen = V == 255
    V[hand & (V != 2)] = 1
    V[pen] = 0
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

def mosaic(V, lo):
    """Rasterise the sleeve drawing into 1-stud-wide lines of black tiles on the baseplate grid."""
    cs = STUD / S
    cells = set(); rounds = []
    def cell(p):
        return (int(math.floor((p[0] - lo[0]) / cs)), int(math.floor((p[1] - lo[1]) / cs)))
    marks = [(np.array([T[:2] + d for d in ((-3, 2), (4, -1), (12, 3))]), 0.6) for T in (T1, T2)]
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
    i0, n = BASE_I0, BASE_N
    occ = V[:, :, 0] > 0
    cells = {c for c in cells if i0 <= c[0] < i0 + n and i0 <= c[1] < i0 + n and not occ[c]}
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
    nx, ny, nz = V.shape
    print('grid', V.shape, 'cells', int((V > 0).sum()), file=sys.stderr)
    rng = np.random.default_rng(1)
    pieces = []
    stats = {}
    filled = V > 0
    # distance from outside (for shell / core estimate)
    from scipy import ndimage
    depth = ndimage.distance_transform_cdt(np.pad(filled, 1), metric='taxicab')[1:-1, 1:-1, 1:-1]
    for k in range(nz):
        above = V[:, :, k + 1] > 0 if k + 1 < nz else np.zeros((nx, ny), bool)
        for m in (1, 2, 3):
            layer = V[:, :, k] == m
            if not layer.any():
                continue
            for kind, msk in (('tile', layer & ~above), ('plate', layer & above)):
                for (i, j, a, b) in tile_layer(msk, k, rng):
                    pieces.append([i, j, k, a, b, m, 1 if kind == 'tile' else 0])
                    key = f"{kind} {min(a,b)}x{max(a,b)}"
                    stats[key] = stats.get(key, 0) + 1
    # count estimate for approach B: core (depth>=3 in plate units ~ >1 stud in) as bricks
    core = (depth >= 3) & filled
    shell_cells = int(filled.sum() - core.sum())
    est_core_bricks = int(core.sum() / (3 * 5.5))
    est_shell = int(shell_cells / 4.2)
    # pencils (world mm)
    pens = []
    for P in (P1, P2):
        tip, u, L = P
        pens.append({'tip': (tip * S).tolist(), 'dir': u.tolist(), 'len': L * S})
    lines = [{'pts': (np.array(p) * S).tolist(), 'w': w} for p, w in SK1 + SK2]
    lines += [{'pts': (np.array([T[:2] + d for d in ((-3, 2), (4, -1), (12, 3))]) * S).tolist(), 'w': 0.6} for T in (T1, T2)]
    out = {'stud': STUD, 'plate': PLATE, 'origin': (lo * S).tolist(), 'grid': [nx, ny, nz],
           'pieces': pieces, 'pencils': pens, 'lines': lines,
           'paper': {'center': (np.array(img(497, 481)) * S).tolist(), 'side': 890 * K * S,
                     'angle': -15.3}}
    out['base'] = {'i0': BASE_I0, 'j0': BASE_I0, 'n': BASE_N}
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
