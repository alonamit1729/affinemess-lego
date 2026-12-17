"""A woman for the lifestyle photos, built with MPFB (MakeHuman for Blender, installed as the extension
bl_ext.user_default.mpfb; see README.md): MPFB's base mesh, macros, skin and default rig, plus our own clothes
(a long column skirt from MPFB's skirt helper, a fitted knit top and flats cut from the body), eyes and strand hair.
Poses are rotations of the rig's bones, written in the armature's rest axes: +x her left, -y her front, +z up."""
import math, random
import numpy as np
import bpy, bmesh, addon_utils
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree

addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.entities.objectproperties import HumanObjectProperties

# ------------------------------------------------------------------ looks
OUTFITS = {   # top, skirt, shoes (linear-ish RGB)
    'black':      ((0.012, 0.012, 0.013), (0.012, 0.012, 0.013), (0.01, 0.01, 0.01)),
    'cream':      ((0.62, 0.56, 0.47), (0.62, 0.56, 0.47), (0.25, 0.15, 0.08)),
    'camel':      ((0.012, 0.012, 0.013), (0.38, 0.22, 0.11), (0.01, 0.01, 0.01)),
    'olive':      ((0.08, 0.08, 0.04), (0.08, 0.08, 0.04), (0.02, 0.015, 0.01)),
    'terracotta': ((0.55, 0.5, 0.42), (0.36, 0.1, 0.04), (0.3, 0.2, 0.12)),
    'navy':       ((0.012, 0.02, 0.05), (0.012, 0.02, 0.05), (0.01, 0.01, 0.01)),
}
HAIR = {'dark': 0.92, 'brown': 0.7, 'auburn': 0.55, 'blonde': 0.25}


def _mat(name, color, rough, **kw):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = list(color) + [1]; b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m


def _knit(name, color):
    m = _mat(name, color, 0.9, **{'Sheen Weight': 0.5, 'Sheen Roughness': 0.35})
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (900, 900, 300)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 0.05
    wv.bands_direction = 'X'; wv.wave_type = 'BANDS'; L.new(mp.outputs['Vector'], wv.inputs['Vector'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25
    L.new(wv.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def _crepe(name, color):
    return _mat(name, color, 0.55, **{'Sheen Weight': 0.8, 'Sheen Roughness': 0.25, 'Sheen Tint': (1, 1, 1, 1)})


def _eye_mat(iris=(0.09, 0.05, 0.025)):
    """eyeball in object coordinates (origin at the eye's centre, looking along -y): sclera, iris, pupil, wet coat"""
    m = bpy.data.materials.new('eye'); nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); nrm = N.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'
    L.new(tc.outputs['Object'], nrm.inputs[0])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(nrm.outputs['Vector'], sep.inputs['Vector'])
    neg = N.new('ShaderNodeMath'); neg.operation = 'MULTIPLY'; neg.inputs[1].default_value = -1
    L.new(sep.outputs['Y'], neg.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); E = ramp.color_ramp.elements
    E[0].position = 0.70; E[0].color = (0.75, 0.72, 0.68, 1)
    E[1].position = 0.73; E[1].color = list(iris) + [1]
    e = E.new(0.86); e.color = [c * 0.6 for c in iris] + [1]
    e = E.new(0.875); e.color = (0.005, 0.005, 0.005, 1); e = E.new(1.0); e.color = (0.005, 0.005, 0.005, 1)
    L.new(neg.outputs[0], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.3; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.02
    return m


def _hair_mat(melanin):
    m = bpy.data.materials.new('hair'); nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = [n for n in N if n.type == 'OUTPUT_MATERIAL'][0]
    h = N.new('ShaderNodeBsdfHairPrincipled')
    try: h.model = 'CHIANG'
    except Exception: pass
    h.parametrization = 'MELANIN'
    h.inputs['Melanin'].default_value = melanin; h.inputs['Melanin Redness'].default_value = 0.35
    h.inputs['Roughness'].default_value = 0.28; h.inputs['Radial Roughness'].default_value = 0.4
    h.inputs['Random Roughness'].default_value = 0.15
    if 'Random Color' in h.inputs: h.inputs['Random Color'].default_value = 0.08
    L.new(h.outputs[0], out.inputs['Surface'])
    return m


# ------------------------------------------------------------------ building blocks
def _split(src, keep, name, mats=None):
    """a copy of src keeping only the vertices where keep[i] is True (weights and armature modifier kept)"""
    ob = src.copy(); ob.data = src.data.copy(); ob.name = name
    src.users_collection[0].objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context='VERTS')
    bm.to_mesh(ob.data); bm.free()
    for md in list(ob.modifiers):
        if md.type == 'MASK': ob.modifiers.remove(md)
    if mats is not None:
        ob.data.materials.clear()
        for m in mats: ob.data.materials.append(m)
        for p in ob.data.polygons: p.material_index = 0
    return ob


def _offset(ob, d, smooth=0):
    me = ob.data; me.update()
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    for _ in range(smooth):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts: v.co += v.normal * d
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True


def rest_co(h):
    """vertex positions with MPFB's shape keys (the macros) applied, rest pose, no modifiers"""
    if h.data.shape_keys:
        kb = h.data.shape_keys.key_blocks; base = np.array([v.co[:] for v in h.data.vertices])
        co = base.copy()
        for k in kb[1:]:
            if k.value == 0 or k.mute: continue
            d = np.empty(len(base) * 3, dtype=np.float32); k.data.foreach_get('co', d)
            co += k.value * (d.reshape(-1, 3) - base)
        return co
    return np.array([v.co[:] for v in h.data.vertices])


def _group_mask(h, names, thr=0.5):
    gi = {g.name: g.index for g in h.vertex_groups}; want = {gi[n] for n in names}
    return np.array([any(g.group in want and g.weight > thr for g in v.groups) for v in h.data.vertices])


def _hair(h, rig, melanin, style='bun', seed=1, n=40000):
    """strand hair combed back over the scalp into a low bun (or a low ponytail), parented to the head bone"""
    rng = random.Random(seed)
    co = rest_co(h)
    body = _group_mask(h, ['body'])
    # head surface for combing: body faces above the neck
    me = h.data
    tris = [p.vertices[:] for p in me.polygons if all(body[i] and co[i][2] > 1.43 for i in p.vertices)]
    vs = [Vector(c) for c in co]
    bvh = BVHTree.FromPolygons(vs, tris)
    scalp = _group_mask(h, ['scalp'])
    sfaces = [p for p in me.polygons if all(scalp[i] for i in p.vertices)]
    areas = np.array([p.area for p in sfaces]); areas /= areas.sum()
    top = co[scalp][:, 2].max()
    back = co[body & (co[:, 2] > 1.5)][:, 1].max()
    G = Vector((0, back + 0.012, 1.505))            # where the hair is gathered (nape, back of the head)
    curves = []
    for s in range(n):
        p = sfaces[np.searchsorted(np.cumsum(areas), rng.random())]
        w = np.random.default_rng(s).dirichlet((1, 1, 1)) if len(p.vertices) == 3 else None
        vv = [Vector(co[i]) for i in p.vertices]
        a, b_ = rng.random(), rng.random()
        if len(vv) == 4:
            q = vv[0].lerp(vv[1], a).lerp(vv[3].lerp(vv[2], a), b_)
        else:
            q = vv[0] * w[0] + vv[1] * w[1] + vv[2] * w[2]
        off = 0.0025 + 0.006 * rng.random() ** 2
        pts = []
        pos = q.copy()
        for it in range(80):
            loc, nrm, _i, _d = bvh.find_nearest(pos)
            if loc is None: break
            pos = loc + nrm * off
            pts.append(pos.copy())
            to = G - pos
            if to.length < 0.03: break
            t = to - nrm * to.dot(nrm)
            if t.length < 1e-6: break
            pos = pos + t.normalized() * 0.006
        # into the gather point, then the bun: a coil around a torus whose axis points backwards (+y)
        if style == 'bun':
            R, r = 0.032, 0.016 + 0.006 * rng.random()
            ph = rng.uniform(0, 2 * math.pi); turns = rng.uniform(0.8, 1.6); mphase = rng.uniform(0, 2 * math.pi)
            C = G + Vector((0, 0.03, -0.012))
            for k in range(24):
                t = k / 23; ang = ph + turns * 2 * math.pi * t; mi = mphase + 5 * t
                ring = Vector((math.cos(ang), 0, math.sin(ang)))
                pt = C + ring * (R + r * math.cos(mi)) + Vector((0, 1, 0)) * r * math.sin(mi)
                pts.append(pts[-1].lerp(pt, min(1, 0.35 + t * 3)) if k < 3 else pt)
        else:   # low ponytail down the back
            d = Vector((rng.gauss(0, 0.012), 0.02 + rng.gauss(0, 0.008), 0))
            for k in range(1, 30):
                t = k / 29
                pts.append(G + Vector((0, 0.015, 0)) + d * t + Vector((0, 0.02 * math.sin(t * 2), -0.32 * t)))
        if len(pts) > 3: curves.append(pts)
    cu = bpy.data.hair_curves.new('hair')
    cu.add_curves([len(c) for c in curves])
    P = np.array([pt[:] for c in curves for pt in c], dtype=np.float32)
    cu.position_data.foreach_set('vector', P.ravel())
    rad = []
    for c in curves:
        L = len(c); rad += [0.00009 * (1 - 0.6 * (k / (L - 1)) ** 2) for k in range(L)]
    if 'radius' not in cu.attributes: cu.attributes.new('radius', 'FLOAT', 'POINT')
    cu.attributes['radius'].data.foreach_set('value', np.array(rad, dtype=np.float32))
    cu.materials.append(_hair_mat(melanin))
    ob = bpy.data.objects.new('hair', cu); h.users_collection[0].objects.link(ob)
    print('hair strands', len(curves))
    return ob


def _eyes(h, eyemat):
    out = []
    for side in ('l', 'r'):
        keep = _group_mask(h, [f'helper-{side}-eye'])
        ob = _split(h, keep, f'eye_{side}', [eyemat])
        c = rest_co(h)[keep]; ctr = Vector(c.mean(0))
        if ob.data.shape_keys:   # bake the macros into the eye, then centre it
            ob.shape_key_clear()
        for v, p in zip(ob.data.vertices, c): v.co = p
        ob.data.transform(Matrix.Translation(-ctr)); ob.location = ctr
        ss = ob.modifiers.new('sub', 'SUBSURF'); ss.levels = 2; ss.render_levels = 2
        # move the subsurf before the armature
        while ob.modifiers[0].name != 'sub': bpy.ops.object.modifier_move_up({'object': ob}, modifier='sub') if False else ob.modifiers.move(ob.modifiers.find('sub'), 0)
        for p in ob.data.polygons: p.use_smooth = True
        out.append(ob)
    return out


# ------------------------------------------------------------------ pose
def _rotate(rig, name, deg):
    """rotate bone `name` by Euler angles (deg) about the armature's rest axes, at its head"""
    pb = rig.pose.bones[name]; R = pb.bone.matrix_local.to_3x3()
    qw = Euler([math.radians(a) for a in deg], 'XYZ').to_quaternion()
    ql = (R.inverted() @ qw.to_matrix() @ R).to_quaternion()
    pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = ql @ pb.rotation_quaternion


# Poses: bone -> (rx, ry, rz) in rest axes. Rest is MPFB's A-pose (arms ~45 degrees out).
# +rx tips forward-up a limb that points down... signs were chosen by looking at test renders.
BASE = {   # arms down at the sides, relaxed
    'upperarm01.L': (0, 38, 0), 'upperarm01.R': (0, -38, 0),
    'lowerarm01.L': (30, 0, 0), 'lowerarm01.R': (30, 0, 0),
}
POSES = {
    'stand': {'upperleg01.L': (5, 0, 3), 'lowerleg01.L': (-9, 0, 0), 'spine05': (0, 3, 0)},
    'stand_hands_behind': {
        'upperarm01.L': (18, 40, 0), 'upperarm01.R': (18, -40, 0),
        'lowerarm01.L': (-25, 0, -55), 'lowerarm01.R': (-25, 0, 55),
        'upperleg01.L': (6, 0, 4), 'lowerleg01.L': (-10, 0, 0), 'spine03': (0, -3, 0)},
    'arms_crossed': {
        'upperarm01.L': (-20, 40, 25), 'upperarm01.R': (-20, -40, -25),
        'lowerarm01.L': (-75, 0, -95), 'lowerarm01.R': (-75, 0, 95),
        'upperleg01.R': (5, 0, -3), 'lowerleg01.R': (-9, 0, 0)},
    'hand_on_chin': {
        'upperarm01.R': (-30, -40, -20), 'lowerarm01.R': (-140, 0, 40),
        'upperarm01.L': (-25, 40, 30), 'lowerarm01.L': (-70, 0, -90),
        'spine03': (6, 0, 0), 'upperleg01.L': (5, 0, 3), 'lowerleg01.L': (-9, 0, 0)},
    'lean_in': {
        'spine05': (14, 0, 0), 'spine03': (8, 0, 0),
        'upperarm01.L': (15, 40, 0), 'upperarm01.R': (15, -40, 0),
        'lowerarm01.L': (-25, 0, -55), 'lowerarm01.R': (-25, 0, 55),
        'upperleg01.L': (-14, 0, 0), 'upperleg01.R': (-14, 0, 0)},
    'hands_on_table': {
        'spine05': (20, 0, 0), 'spine03': (8, 0, 0),
        'upperarm01.L': (-45, 30, 0), 'upperarm01.R': (-45, -30, 0),
        'lowerarm01.L': (-10, 0, 0), 'lowerarm01.R': (-10, 0, 0),
        'upperleg01.L': (-20, 0, 0), 'upperleg01.R': (-20, 0, 0)},
    'crouch_look': {
        'upperleg01.L': (-85, 0, 8), 'upperleg01.R': (-60, 0, -8),
        'lowerleg01.L': (120, 0, 0), 'lowerleg01.R': (130, 0, 0),
        'foot.L': (-30, 0, 0), 'foot.R': (-45, 0, 0),
        'spine05': (25, 0, 0), 'spine03': (10, 0, 0),
        'upperarm01.L': (-40, 40, 10), 'upperarm01.R': (-40, -40, -10),
        'lowerarm01.L': (-40, 0, -30), 'lowerarm01.R': (-40, 0, 30)},
}


def pose(rig, name, look=None):
    for b, d in BASE.items(): _rotate(rig, b, d)
    for b, d in POSES[name].items(): _rotate(rig, b, d)
    # fingers relaxed
    for side in 'LR':
        for f in range(2, 6):
            for k in (1, 2, 3):
                _rotate(rig, f'finger{f}-{k}.{side}', (-12 - 4 * k, 0, 0))
    bpy.context.view_layer.update()
    if look is not None:   # turn neck and head towards a point (world)
        hb = rig.pose.bones['head']
        eye = rig.matrix_world @ (hb.head + Vector((0, -0.06, 0.06)))
        fwd = (rig.matrix_world.to_3x3() @ hb.matrix.to_3x3() @ Vector((0, 0, -1))).normalized()   # bone frame guess
        to = (look - eye).normalized()
        # yaw/pitch of target relative to body's facing, in armature space
        inv = rig.matrix_world.to_3x3().inverted()
        t = inv @ to
        yaw = math.degrees(math.atan2(t.x, -t.y)); pitch = math.degrees(math.atan2(t.z, math.hypot(t.x, t.y)))
        yaw = max(-70, min(70, yaw)); pitch = max(-55, min(30, pitch))
        # spine rotations already pitch the head; measure the current head direction
        cur = inv @ (rig.matrix_world.to_3x3() @ (hb.matrix.to_3x3() @ hb.bone.matrix_local.to_3x3().inverted() @ Vector((0, -1, 0))))
        cyaw = math.degrees(math.atan2(cur.x, -cur.y)); cpitch = math.degrees(math.atan2(cur.z, math.hypot(cur.x, cur.y)))
        dy, dp = yaw - cyaw, pitch - cpitch
        for bn, f in (('neck01', 0.35), ('neck02', 0.3), ('head', 0.35)):
            _rotate(rig, bn, (-dp * f, 0, dy * f))
        bpy.context.view_layer.update()
    # strand hair follows the head bone rigidly (built in the rest pose)
    hair = bpy.data.objects.get('hair')
    if hair is not None:
        hb = rig.pose.bones['head']
        hair.matrix_world = rig.matrix_world @ hb.matrix @ hb.bone.matrix_local.inverted()


# ------------------------------------------------------------------ the woman
def build(outfit='black', hair='dark', style='bun', seed=1, height=0.65, skin=(0.62, 0.45, 0.36)):
    h = HumanService.create_human()
    for k, v in [("gender", 0.0), ("age", 0.45), ("muscle", 0.5), ("weight", 0.4), ("height", height),
                 ("proportions", 1.0), ("african", 0.05), ("asian", 0.1), ("caucasian", 0.85),
                 ("cupsize", 0.5), ("firmness", 0.6)]:
        HumanObjectProperties.set_value(k, v, entity_reference=h)
    TargetService.reapply_macro_details(h)
    HumanService.set_character_skin(None, h, skin_type="LAYERED")
    rig = HumanService.add_builtin_rig(h, "default")
    top_c, skirt_c, shoe_c = OUTFITS[outfit]
    co = rest_co(h)
    body = _group_mask(h, ['body'])
    ax = np.abs(co[:, 0]); z = co[:, 2]
    # top: torso from the waist to a high crew neck, long sleeves to the wrist
    torso = body & (ax < 0.2) & (z > 0.95) & (z < 1.47 + 0.02 * (co[:, 1] > -0.02))
    arms = body & (ax >= 0.2) & (ax < 0.435) & (z > 1.0)
    top = _split(h, torso | arms, 'top', [_knit('knit', top_c)])
    # a clean crew neckline: boundary vertices around the neck brought to one height
    bm = bmesh.new(); bm.from_mesh(top.data)
    for v in bm.verts:
        if v.is_boundary and v.co.z > 1.38 and abs(v.co.x) < 0.13: v.co.z = 1.44 + 0.015 * (v.co.y > -0.03)
    bm.to_mesh(top.data); bm.free()
    _offset(top, 0.004, smooth=2)
    skirt = _split(h, _group_mask(h, ['helper-skirt']), 'skirt', [_crepe('crepe', skirt_c)]); _offset(skirt, 0.002)
    feet = body & (z < 0.075)
    shoes = _split(h, feet, 'shoes', [_mat('leather', shoe_c, 0.35, **{'Coat Weight': 0.4})]); _offset(shoes, 0.0025)
    # the body: hide what the clothes cover (no poke-through)
    under_top = torso & (z > 0.97) & (z < 1.45)
    under_arm = body & (ax >= 0.22) & (ax < 0.42) & (z > 1.0)
    under_skirt = body & (ax < 0.3) & (z > 0.11) & (z < 0.98)
    skin_keep = body & ~(under_top | under_arm | under_skirt)
    skinob = _split(h, skin_keep, 'skin')
    for p in skinob.data.polygons: p.use_smooth = True
    sub = skinob.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    skinob.modifiers.move(skinob.modifiers.find('sub'), 0)
    eyes = _eyes(h, _eye_mat())
    hairob = _hair(h, rig, HAIR[hair], style, seed)
    h.hide_render = True; h.hide_viewport = True
    return rig, [skinob, top, skirt, shoes, hairob] + eyes


def add(P, target, M=None):
    """P: dict(pose, at=(x, y), heading=deg (0 faces +y), outfit, hair, style). target: what she looks at."""
    rig, parts = build(P.get('outfit', 'black'), P.get('hair', 'dark'), P.get('style', 'bun'), P.get('seed', 1))
    # MPFB's woman faces -y; heading 0 means facing +y
    rig.rotation_euler = (0, 0, math.radians(P.get('heading', 0) + 180))
    rig.location = (P['at'][0], P['at'][1], P.get('z', 0.0))
    bpy.context.view_layer.update()
    pose(rig, P['pose'], target)
    return rig, parts
