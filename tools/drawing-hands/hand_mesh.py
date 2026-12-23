"""Blender Studio 'Hand - Realistic' (CC0), rigged by hand here and posed with linear blend skinning.

Local frame (mm): origin at the wrist, x towards the fingers, y towards the thumb, z out of the back of the hand.
The mesh is a right hand."""
import math
import numpy as np

_d = np.load(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'hbm', 'hand.npz'))
_V, F = _d['V'], _d['F']
_O = np.array([1.405, 0.0, 0.335])

def _to_local(p):
    p = np.atleast_2d(p) - _O
    return np.stack([-p[:, 2], p[:, 0], -p[:, 1]], 1) * 1000.0

V0 = _to_local(_V)
V0[:, 2] -= np.median(V0[np.abs(V0[:, 0]) < 15][:, 2])   # wrist centre at z = 0

def _joint(x, z):
    """Mesh (x, z) from the front view -> local point, depth = centre of nearby vertices."""
    q = _to_local(np.array([x, 0.0, z]))[0]
    near = np.hypot(V0[:, 0] - q[0], V0[:, 1] - q[1]) < 7
    q[2] = 0.5 * (V0[near, 2].min() + V0[near, 2].max())
    return q

# joints read off the front view of the mesh: mcp, then tip (pip/dip at 45% / 75%)
_FING = {
    'index':  ((1.453, 0.255), (1.458, 0.170)),
    'middle': ((1.424, 0.258), (1.424, 0.156)),
    'ring':   ((1.395, 0.255), (1.393, 0.166)),
    'little': ((1.373, 0.245), (1.356, 0.194)),
}
J = {}
for n, (m, t) in _FING.items():
    a, b = _joint(*m), _joint(*t)
    J[n] = [a, a + 0.45 * (b - a), a + 0.75 * (b - a), b]
J['thumb'] = [_joint(1.428, 0.318), _joint(1.458, 0.288), _joint(1.476, 0.266), _joint(1.491, 0.249)]
WRIST = np.zeros(3)

# ---- skinning weights: distance to bone segments, softmax
def _segdist(p, a, b):
    ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1)

BONES = [('root', None, None)]
segs = [(WRIST, WRIST + np.array([-60, 0, 0]))]          # forearm
for n in J:
    segs.append((WRIST, J[n][0]))                          # palm rays (root)
roots = len(segs)
for n in J:
    for i in range(3):
        BONES.append((n, i, None))
        segs.append((J[n][i], J[n][i + 1]))
D = np.stack([_segdist(V0, a, b) for a, b in segs], 1)
# collapse the root segments into one bone
Droot = D[:, :roots].min(1)
Dall = np.concatenate([Droot[:, None], D[:, roots:]], 1)
W = np.exp(-(Dall - Dall.min(1, keepdims=True)) / 3.0)
# a finger's bones may only take vertices that are closest to that finger (or the palm)
W /= W.sum(1, keepdims=True)

def _rot(axis, ang):
    axis = axis / np.linalg.norm(axis)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K

def _rot_between(u, v):
    u = u / np.linalg.norm(u); v = v / np.linalg.norm(v)
    c = np.cross(u, v); s = np.linalg.norm(c)
    if s < 1e-9:
        return np.eye(3)
    return _rot(c, math.atan2(s, u @ v))

def pose(p):
    """p: {finger: (spread, f1, f2, f3)} in degrees, relative to the rest pose;
    'thumb': (f_mcp, f_ip, target or None, cmc_extra_axis_angle) ."""
    mats = [(np.eye(3), np.zeros(3))]        # root
    marks = {}
    dorsal = np.array([0, 0, 1.0])
    for n in J:
        j = [q.copy() for q in J[n]]
        Rc, Tc = np.eye(3), np.zeros(3)      # cumulative transform x -> Rc x + Tc
        if n != 'thumb':
            spread, *fl = p[n]
            angs = [(dorsal, spread)] + []
            for i in range(3):
                d = j[i + 1] - j[i]
                axis = np.cross(dorsal, d)
                R = _rot(axis, math.radians(fl[i]))
                if i == 0:
                    R = _rot(dorsal, math.radians(spread)) @ R
                piv = Rc @ j[i] + Tc
                Rc = R @ Rc; Tc = R @ (Tc - piv) + piv
                mats.append((Rc.copy(), Tc.copy()))
            marks[n] = [Rc_apply for Rc_apply in []]
        else:
            fm, fi, target, _ = p['thumb']
            # flex mcp and ip about the axis across the thumb (towards the palm)
            pal = np.array([0, 0, -1.0])
            locs = []
            Rs = [np.eye(3), np.eye(3), np.eye(3)]
            # bone 0 (metacarpal) rigid; bones 1,2 flexed
            R1 = _rot(np.cross(-pal, j[2] - j[1]), math.radians(fm))
            R2 = _rot(np.cross(-pal, j[3] - j[2]), math.radians(fi))
            T = [(np.eye(3), np.zeros(3))]
            Ra, Ta = R1, j[1] - R1 @ j[1]
            T.append((Ra, Ta))
            piv = Ra @ j[2] + Ta
            Rb, Tb = R2 @ Ra, R2 @ (Ta - piv) + piv
            T.append((Rb, Tb))
            tip = Rb @ j[3] + Tb
            if isinstance(target, str):
                R3, t3 = mats[3]
                target = R3 @ J['index'][2] + t3 + np.array([0, 12, -12.0])
            if target is not None:
                Rg = _rot_between(tip - j[0], np.asarray(target) - j[0])
                T = [(Rg @ R, Rg @ (t - j[0]) + j[0]) for R, t in T]
            mats += T
    # marks: transformed joints
    k = 1
    for n in J:
        pts = []
        for i in range(3):
            R, t = mats[k + i]
            pts.append(R @ J[n][i] + t)
        R, t = mats[k + 2]
        pts.append(R @ J[n][3] + t)
        marks[n] = pts
        k += 3
    Vp = np.zeros_like(V0)
    for b, (R, t) in enumerate(mats):
        Vp += W[:, b:b + 1] * (V0 @ R.T + t)
    return Vp, marks
