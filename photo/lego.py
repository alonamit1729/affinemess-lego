"""Lego bricks for Blender (Cycles): one mesh per model, built from photo/data/<model>.json.
Units: metres. Studs 8 mm, bricks 9.6 mm tall. Only studs that are not covered by a brick above are built."""
import json, random
import numpy as np
import bpy, bmesh

STUD, LAYER = 0.008, 0.0096


def srgb(h):
    h = int(h.lstrip("#"), 16) if isinstance(h, str) else h
    c = [((h >> s) & 255) / 255 for s in (16, 8, 0)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def _template(a, b, studs_ok=True):
    """vertices and faces of an a x b brick, origin at its bottom-left corner (studs separate)"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    gap = 0.0001
    for v in bm.verts:
        v.co.x = (v.co.x + 0.5) * (a * STUD - 2 * gap) + gap
        v.co.y = (v.co.y + 0.5) * (b * STUD - 2 * gap) + gap
        v.co.z = (v.co.z + 0.5) * (LAYER - 0.00005)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00025, segments=2, affect='EDGES', profile=0.6)
    V = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return V, F


def _stud():
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.0024, radius2=0.0024, depth=0.0017)
    top = [e for e in bm.edges if all(v.co.z > 0 for v in e.verts) and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9]
    bmesh.ops.bevel(bm, geom=top, offset=0.0003, segments=2, affect='EDGES')
    for v in bm.verts: v.co.z += 0.00085
    V = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return V, F


def material(name="abs"):
    """ABS plastic; base colour from the face attribute 'col'"""
    m = bpy.data.materials.new(name)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'col'; at.attribute_type = 'GEOMETRY'
    nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.24
    b.inputs['IOR'].default_value = 1.54
    b.inputs['Subsurface Weight'].default_value = 0.06
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.6, 0.4)
    b.inputs['Subsurface Scale'].default_value = 0.002
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 600
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.015
    nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def build(path, scheme="classic", name="model", mat=None, seed=3):
    """Returns (object, (sx, sy, sz) size in metres). The object's origin is the centre of its footprint, z=0 at
    the bottom of layer 0 (or of the baseplate, if the model has one)."""
    D = json.load(open(path))
    cols = D["schemes"][scheme]
    B = D["bricks"]
    occ = set()
    for (i, j, k, w, h, _r) in B:
        for x in range(i, i + w):
            for y in range(j, j + h):
                occ.add((x, y, k))
    plate = D.get("plate")
    z0 = 0.0016 if plate else 0.0
    rng = random.Random(seed)
    SV, SF = _stud()
    verts, faces, fcol = [], [], []
    nv = 0
    tmpl = {}

    def add(V, F, col):
        nonlocal nv
        verts.append(V); faces.extend([[nv + x for x in f] for f in F]); fcol.extend([col] * len(F)); nv += len(V)

    for t, (i, j, k, w, h, _r) in enumerate(B):
        if (w, h) not in tmpl: tmpl[(w, h)] = _template(w, h)
        V, F = tmpl[(w, h)]
        c = srgb(cols[t]); v = 1 + rng.uniform(-0.03, 0.03)
        col = [min(1, x * v) for x in c] + [1]
        o = np.array([i * STUD, j * STUD, z0 + k * LAYER])
        add(V + o, F, col)
        for x in range(i, i + w):
            for y in range(j, j + h):
                if (x, y, k + 1) not in occ:
                    add(SV + o + np.array([(x - i + 0.5) * STUD, (y - j + 0.5) * STUD, LAYER]), SF, col)
    if plate:
        px, py, pnx, pny, pc = plate
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x = px * STUD + (v.co.x + 0.5) * pnx * STUD; v.co.y = py * STUD + (v.co.y + 0.5) * pny * STUD
            v.co.z = (v.co.z + 0.5) * 0.0016
        V = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
        col = srgb(pc) + [1]
        add(V, F, col)
        for x in range(px, px + pnx):
            for y in range(py, py + pny):
                if (x, y, 0) not in occ:
                    add(SV + np.array([(x + 0.5) * STUD, (y + 0.5) * STUD, 0.0016]), SF, col)
    V = np.concatenate(verts)
    lo, hi = V.min(0), V.max(0)
    V = V - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0])
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], faces)
    at = me.attributes.new('col', 'FLOAT_COLOR', 'FACE')
    at.data.foreach_set('color', np.array(fcol, dtype=np.float32).ravel())
    me.materials.append(mat or material())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    print(f"{name}: {len(B)} bricks, {len(faces)} faces, size {hi - lo}")
    return ob, tuple(hi - lo), D
