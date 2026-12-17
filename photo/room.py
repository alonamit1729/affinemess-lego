"""A modern, high-end living space for the lifestyle photos: a loft with a glass wall onto a garden,
oak floor, plaster walls, a few pieces of furniture. Everything procedural (no downloaded textures).
Units: metres. Floor at z=0. The glass wall is the plane y = ROOM_Y (looking out to +y), x from -ROOM_X/2 to ROOM_X/2."""
import math
import bpy, bmesh
from mathutils import Vector, Matrix

ROOM_X, ROOM_Y, CEIL = 11.0, 8.0, 3.6
coll = None


def link(ob):
    (coll or bpy.context.scene.collection).objects.link(ob); return ob


def mat(name, color, rough=0.5, **kw):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = list(color) + [1]
    b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m


def nodes(m):
    nt = m.node_tree; return nt, nt.nodes, nt.links, nt.nodes['Principled BSDF']


def box(name, size, loc, m, bevel=0.0, rot=0.0, segs=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect='EDGES', profile=0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = bool(bevel)
    me.materials.append(m)
    ob = link(bpy.data.objects.new(name, me))
    ob.location = loc; ob.rotation_euler = (0, 0, rot)
    return ob


def cylinder(name, r, h, loc, m, segs=64, bevel=0.0, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if bevel:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if not e.is_manifold or abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9],
                        offset=bevel, segments=3, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m)
    ob = link(bpy.data.objects.new(name, me)); ob.location = loc
    return ob


# ------------------------------------------------------------------ materials
def oak_floor():
    m = mat('oak_floor', (0.4, 0.27, 0.16), 0.35)
    nt, N, L, b = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    # planks 0.22 m wide, 2.2 m long, staggered: per-plank random value from a brick texture
    br = N.new('ShaderNodeTexBrick'); br.offset = 0.37; br.offset_frequency = 1
    br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.0015
    br.inputs['Brick Width'].default_value = 2.2; br.inputs['Row Height'].default_value = 0.22
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.6, 0.6, 0.6, 1)
    br.inputs['Mortar'].default_value = (0, 0, 0, 1)
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs['Vector'])
    comb = N.new('ShaderNodeCombineXYZ'); L.new(sep.outputs['Y'], comb.inputs['X']); L.new(sep.outputs['X'], comb.inputs['Y'])
    L.new(comb.outputs['Vector'], br.inputs['Vector'])
    # grain along the planks (planks run along y)
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.04, 1.0)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'
    wv.inputs['Scale'].default_value = 5.0; wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 6
    L.new(mp.outputs['Vector'], wv.inputs['Vector'])
    fine = N.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 40; fine.inputs['Detail'].default_value = 8
    L.new(mp.outputs['Vector'], fine.inputs['Vector'])
    g = N.new('ShaderNodeMath'); g.operation = 'MULTIPLY_ADD'
    L.new(wv.outputs['Fac'], g.inputs[0]); g.inputs[1].default_value = 0.5; L.new(fine.outputs['Fac'], g.inputs[2])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.30, 0.19, 0.11, 1); ramp.color_ramp.elements[1].color = (0.42, 0.28, 0.17, 1)
    ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[1].position = 1.0
    L.new(g.outputs[0], ramp.inputs['Fac'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 0.35
    L.new(ramp.outputs['Color'], mul.inputs['A']); L.new(br.outputs['Color'], mul.inputs['B'])
    L.new(mul.outputs['Result'], b.inputs['Base Color'])
    rn = N.new('ShaderNodeMapRange'); rn.inputs['To Min'].default_value = 0.28; rn.inputs['To Max'].default_value = 0.45
    L.new(fine.outputs['Fac'], rn.inputs['Value']); L.new(rn.outputs['Result'], b.inputs['Roughness'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25; bump.inputs['Distance'].default_value = 0.001
    L.new(br.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def plaster(name='plaster', color=(0.82, 0.8, 0.76)):
    m = mat(name, color, 0.92)
    nt, N, L, b = nodes(m)
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 10
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = [c * 0.94 for c in color] + [1]; ramp.color_ramp.elements[1].color = list(color) + [1]
    L.new(nz.outputs['Fac'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    f = N.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value = 300
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.05
    L.new(f.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def stone(name, color, rough=0.45, scale=2.0, veins=0.08):
    """travertine / limestone: soft mottling with faint veins"""
    m = mat(name, color, rough)
    nt, N, L, b = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 5)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 12
    nz.inputs['Distortion'].default_value = 0.6
    L.new(mp.outputs['Vector'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = [c * (1 - veins * 2) for c in color] + [1]; ramp.color_ramp.elements[1].color = list(color) + [1]
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.6
    L.new(nz.outputs['Fac'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m


def fabric(name, color, rough=0.95, scale=900):
    m = mat(name, color, rough, **{'Sheen Weight': 0.6, 'Sheen Roughness': 0.4})
    nt, N, L, b = nodes(m)
    v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = scale
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35
    L.new(v.outputs['Distance'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 25
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = [c * 0.88 for c in color] + [1]; ramp.color_ramp.elements[1].color = list(color) + [1]
    L.new(nz.outputs['Fac'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m


def canvas_art(name, palette, seed=1.0):
    """a large colour-field painting: a ground and two soft-edged bands (object coords of a box centred at 0)"""
    m = mat(name, palette[0], 0.85)
    nt, N, L, b = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs['Vector'])
    wob = N.new('ShaderNodeTexNoise'); wob.inputs['Scale'].default_value = 7; wob.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Generated'], wob.inputs['Vector'])
    zz = N.new('ShaderNodeMath'); zz.operation = 'MULTIPLY_ADD'
    L.new(wob.outputs['Fac'], zz.inputs[0]); zz.inputs[1].default_value = 0.05; L.new(sep.outputs['Z'], zz.inputs[2])
    col = None
    split = 0.38 + 0.2 * (seed % 1.0)
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'EASE'
    E = ramp.color_ramp.elements
    E[0].position = 0.0; E[0].color = list(palette[0]) + [1]; E[1].position = 1.0; E[1].color = list(palette[0]) + [1]
    for pos, c in ((0.1, palette[1]), (split - 0.04, palette[1]), (split + 0.02, palette[2]), (0.92, palette[2]), (0.97, palette[0])):
        e = E.new(pos); e.color = list(c) + [1]
    L.new(zz.outputs[0], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    f = N.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value = 300
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.08
    L.new(f.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def sheer():
    """a translucent linen sheer: mostly light passing through, a little scattered"""
    m = bpy.data.materials.new('sheer'); nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = [n for n in N if n.type == 'OUTPUT_MATERIAL'][0]
    tr = N.new('ShaderNodeBsdfTransparent'); tl = N.new('ShaderNodeBsdfTranslucent'); df = N.new('ShaderNodeBsdfDiffuse')
    tl.inputs['Color'].default_value = (0.9, 0.88, 0.84, 1); df.inputs['Color'].default_value = (0.85, 0.83, 0.79, 1)
    a = N.new('ShaderNodeMixShader'); a.inputs['Fac'].default_value = 0.5
    L.new(tl.outputs[0], a.inputs[1]); L.new(df.outputs[0], a.inputs[2])
    b = N.new('ShaderNodeMixShader'); b.inputs['Fac'].default_value = 0.55
    L.new(tr.outputs[0], b.inputs[1]); L.new(a.outputs[0], b.inputs[2])
    L.new(b.outputs[0], out.inputs['Surface'])
    return m


def glass():
    """window glass: transparent (so sun and sky light pass as direct light) with a faint Fresnel reflection"""
    m = bpy.data.materials.new('glass'); nt = m.node_tree; N = nt.nodes; L = nt.links
    out = [n for n in N if n.type == 'OUTPUT_MATERIAL'][0]
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.93, 0.95, 0.94, 1)
    gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.0
    fr = N.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.5
    # reflect only on the side facing the room (a single sheet: no total internal reflection on a back face)
    geo = N.new('ShaderNodeNewGeometry'); inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0; L.new(geo.outputs['Backfacing'], inv.inputs[1])
    fac = N.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'; L.new(fr.outputs[0], fac.inputs[0]); L.new(inv.outputs[0], fac.inputs[1])
    mx = N.new('ShaderNodeMixShader'); L.new(fac.outputs[0], mx.inputs['Fac'])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface'])
    return m


def concrete(name='concrete'):
    """board-formed concrete: horizontal 15 cm boards, mottled grey"""
    m = mat(name, (0.5, 0.49, 0.47), 0.85)
    nt, N, L, b = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    br = N.new('ShaderNodeTexBrick'); br.offset = 0.5; br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = 2.4; br.inputs['Row Height'].default_value = 0.15
    br.inputs['Mortar Size'].default_value = 0.002
    br.inputs['Color1'].default_value = (0.52, 0.51, 0.49, 1); br.inputs['Color2'].default_value = (0.46, 0.45, 0.43, 1)
    br.inputs['Mortar'].default_value = (0.38, 0.37, 0.35, 1)
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs['Vector'])
    comb = N.new('ShaderNodeCombineXYZ'); L.new(sep.outputs['X'], comb.inputs['X']); L.new(sep.outputs['Z'], comb.inputs['Y'])
    L.new(comb.outputs['Vector'], br.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 12
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'OVERLAY'; mix.inputs['Factor'].default_value = 0.5
    L.new(br.outputs['Color'], mix.inputs['A']); L.new(nz.outputs['Fac'], mix.inputs['B'])
    L.new(mix.outputs['Result'], b.inputs['Base Color'])
    g = N.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value = 25; g.inputs['Detail'].default_value = 8
    L.new(comb.outputs['Vector'], g.inputs['Vector'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15
    hm = N.new('ShaderNodeMath'); hm.operation = 'ADD'
    L.new(br.outputs['Fac'], hm.inputs[0]); L.new(g.outputs['Fac'], hm.inputs[1])
    L.new(hm.outputs[0], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


def foliage():
    m = mat('foliage', (0.06, 0.12, 0.04), 0.6, **{'Subsurface Weight': 0.0})
    nt, N, L, b = nodes(m)
    v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 6
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.4
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.03, 0.07, 0.02, 1); ramp.color_ramp.elements[1].color = (0.14, 0.22, 0.06, 1)
    mx = N.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'
    L.new(v.outputs['Distance'], mx.inputs[0]); L.new(nz.outputs['Fac'], mx.inputs[1])
    L.new(mx.outputs[0], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.8
    L.new(v.outputs['Distance'], bump.inputs['Height']); L.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m


# ------------------------------------------------------------------ furniture
def sofa(loc, rot, m, length=2.6, depth=1.0):
    """a low modular sofa: base, seat cushions, back and arm bolsters"""
    obs = []
    R = Matrix.Rotation(rot, 4, 'Z')
    def part(n, size, off, bevel):
        o = box(n, size, (0, 0, 0), m, bevel=bevel, segs=5)
        o.matrix_world = Matrix.Translation(Vector(loc)) @ R @ Matrix.Translation(Vector(off)); obs.append(o)
    part('sofa_base', (length, depth, 0.2), (0, 0, 0.12), 0.04)
    n = 2; w = (length - 0.3) / n
    for i in range(n):
        part(f'sofa_seat{i}', (w - 0.01, depth - 0.3, 0.17), (-length / 2 + 0.15 + w * (i + 0.5), 0.1, 0.3), 0.07)
        part(f'sofa_back{i}', (w - 0.01, 0.24, 0.42), (-length / 2 + 0.15 + w * (i + 0.5), -depth / 2 + 0.14, 0.43), 0.1)
    for s in (-1, 1):
        part(f'sofa_arm{s}', (0.16, depth, 0.36), (s * (length / 2 - 0.08), 0, 0.34), 0.07)
    return obs


def plant(loc, pot_m, leaf_m, h=1.7, seed=0):
    """a tall potted fiddle-leaf-style plant: stems with large ovate leaves"""
    import random
    rng = random.Random(seed)
    cylinder('pot', 0.24, 0.5, (loc[0], loc[1], 0.25), pot_m, bevel=0.01, r2=0.2)
    leaves = bmesh.new()
    stems = bmesh.new()
    for s in range(3):
        base = Vector((loc[0] + rng.uniform(-0.05, 0.05), loc[1] + rng.uniform(-0.05, 0.05), 0.45))
        top = base + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), h * rng.uniform(0.7, 1.0)))
        bmesh.ops.create_cone(stems, segments=8, radius1=0.012, radius2=0.008, depth=(top - base).length,
                              matrix=Matrix.Translation((base + top) / 2) @ (top - base).to_track_quat('Z', 'Y').to_matrix().to_4x4())
        for i in range(int(14 * (top - base).length)):
            t = rng.uniform(0.35, 1.0); p = base.lerp(top, t)
            az = rng.uniform(0, 2 * math.pi); tilt = rng.uniform(0.2, 0.9); L = rng.uniform(0.2, 0.32) * (1.2 - 0.4 * t)
            # leaf: a curved ovate quad strip
            pts = []
            for k in range(7):
                u = k / 6; wdt = math.sin(math.pi * min(1, u * 1.1)) * L * 0.36
                pts.append((u * L, wdt, -0.25 * L * u * u))
            M = Matrix.Translation(p) @ Matrix.Rotation(az, 4, 'Z') @ Matrix.Rotation(-tilt, 4, 'Y')
            vs = []
            for (x, wdt, z) in pts:
                for sgn in (-1, 0, 1):
                    vs.append(leaves.verts.new(M @ Vector((x, sgn * wdt, z + (0.02 * L if sgn == 0 else 0)))))
            for k in range(6):
                for c in range(2):
                    leaves.faces.new([vs[3 * k + c], vs[3 * k + c + 1], vs[3 * k + 4 + c], vs[3 * k + 3 + c]])
    me = bpy.data.meshes.new('leaves'); leaves.to_mesh(me); leaves.free(); me.materials.append(leaf_m)
    for p in me.polygons: p.use_smooth = True
    link(bpy.data.objects.new('leaves', me))
    me = bpy.data.meshes.new('stems'); stems.to_mesh(me); stems.free(); me.materials.append(leaf_m)
    link(bpy.data.objects.new('stems', me))


def pendant(loc, m_shade, m_cord, r=0.28):
    cylinder('cord', 0.003, CEIL - loc[2], (loc[0], loc[1], (CEIL + loc[2]) / 2), m_cord, segs=8)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=r)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
    me = bpy.data.meshes.new('shade'); bm.to_mesh(me); bm.free(); me.materials.append(m_shade)
    for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new('shade', me)); o.location = loc
    mod = o.modifiers.new('s', 'SOLIDIFY'); mod.thickness = 0.004
    li = bpy.data.lights.new('bulb', 'POINT'); li.energy = 25; li.shadow_soft_size = 0.05; li.color = (1, 0.8, 0.6)
    lo = link(bpy.data.objects.new('bulb', li)); lo.location = (loc[0], loc[1], loc[2] - 0.04)


# ------------------------------------------------------------------ the room
def curtain(x0, x1, M, y, h=CEIL - 0.08, folds=0.11, depth=0.05):
    """a sheer linen curtain hanging from the ceiling between x0 and x1, close to the glass at y"""
    n = int((x1 - x0) / 0.02); bm = bmesh.new(); rows = []
    for r in range(25):
        z = h * r / 24; row = []
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            ph = 2 * math.pi * (x - x0) / folds
            yy = y - 0.12 - depth * (0.5 + 0.5 * math.sin(ph + 0.3 * math.sin(3.1 * x))) * (0.8 + 0.2 * z / h)
            row.append(bm.verts.new((x, yy, z)))
        rows.append(row)
    for r in range(24):
        for i in range(n):
            bm.faces.new([rows[r][i], rows[r][i + 1], rows[r + 1][i + 1], rows[r + 1][i]])
    me = bpy.data.meshes.new('curtain'); bm.to_mesh(me); bm.free(); me.materials.append(M['sheer'])
    for p in me.polygons: p.use_smooth = True
    link(bpy.data.objects.new('curtain', me))


def build(sun_azimuth=200.0, sun_elev=28.0, sky_strength=1.0, curtains=((-5.5, -2.6),)):
    """the shell (floor, walls, ceiling, glass wall with steel frames, garden outside) + sky and sun"""
    M = {}
    M['floor'] = oak_floor()
    M['wall'] = plaster(color=(0.86, 0.84, 0.8))
    M['ceil'] = mat('ceiling', (0.85, 0.84, 0.82), 0.95)
    M['steel'] = mat('steel', (0.02, 0.02, 0.02), 0.45, Metallic=0.6)
    M['glass'] = glass()
    M['grass'] = mat('grass', (0.08, 0.16, 0.04), 0.8)
    M['tree'] = foliage()
    M['white'] = mat('white_lacquer', (0.86, 0.86, 0.85), 0.35)
    M['travertine'] = stone('travertine', (0.72, 0.64, 0.52), 0.55)
    M['marble'] = stone('marble', (0.88, 0.87, 0.85), 0.2, scale=1.4)
    M['boucle'] = fabric('boucle', (0.78, 0.75, 0.7), scale=500)
    M['linen'] = fabric('linen_grey', (0.42, 0.4, 0.38), scale=1400)
    M['wool_rug'] = fabric('rug', (0.42, 0.39, 0.35), scale=300)
    M['walnut'] = mat('walnut', (0.12, 0.065, 0.035), 0.35)
    M['brass'] = mat('brass', (0.8, 0.6, 0.3), 0.25, Metallic=1.0)
    M['leaf'] = mat('leaf', (0.05, 0.14, 0.03), 0.45, **{'Subsurface Weight': 0.0})
    M['ceramic'] = mat('ceramic', (0.15, 0.14, 0.13), 0.6)
    M['sheer'] = sheer()
    M['shade'] = mat('paper_shade', (0.92, 0.9, 0.86), 0.8, **{'Transmission Weight': 0.3})

    X, Y = ROOM_X / 2, ROOM_Y
    box('floor', (ROOM_X + 1, ROOM_Y + 1, 0.1), (0, Y / 2, -0.05), M['floor'])
    box('ceiling', (ROOM_X + 1, ROOM_Y + 1, 0.1), (0, Y / 2, CEIL + 0.05), M['ceil'])
    M['concrete'] = concrete()
    box('wall_back', (ROOM_X + 1, 0.1, CEIL), (0, -0.05, CEIL / 2), M['concrete'])
    box('wall_left', (0.1, ROOM_Y + 1, CEIL), (-X - 0.05, Y / 2, CEIL / 2), M['wall'])
    box('wall_right', (0.1, ROOM_Y + 1, CEIL), (X + 0.05, Y / 2, CEIL / 2), M['wall'])
    # skirting shadow gap: a thin dark line where walls meet the floor
    # glass wall at y = Y: steel frame every 1.8 m, transom at 2.6 m
    box('sill', (ROOM_X + 1, 0.2, 0.04), (0, Y, 0.02), M['steel'])
    box('head', (ROOM_X + 1, 0.2, 0.1), (0, Y, CEIL - 0.05), M['steel'])
    box('transom', (ROOM_X + 1, 0.06, 0.05), (0, Y, 2.7), M['steel'])
    n = int(ROOM_X / 1.8)
    for i in range(n + 1):
        x = -X + i * ROOM_X / n
        box(f'mullion{i}', (0.06, 0.12, CEIL), (x, Y, CEIL / 2), M['steel'])
    bm = bmesh.new()   # one sheet, normal towards the room (-y)
    vs = [bm.verts.new(v) for v in ((-X - 0.5, Y, 0), (-X - 0.5, Y, CEIL), (X + 0.5, Y, CEIL), (X + 0.5, Y, 0))]
    bm.faces.new(vs); bm.normal_update()
    me = bpy.data.meshes.new('glass'); bm.to_mesh(me); bm.free(); me.materials.append(M['glass'])
    if me.polygons[0].normal.y > 0: me.flip_normals()
    link(bpy.data.objects.new('glass', me))
    for (c0, c1) in curtains: curtain(c0, c1, M, Y)
    # outside: lawn, a low wall, trees
    box('lawn', (60, 40, 0.1), (0, Y + 20, -0.25), M['grass'])
    box('terrace', (ROOM_X + 2, 3.0, 0.1), (0, Y + 1.5, -0.05), M['travertine'])
    import random
    rng = random.Random(7)
    # trees: clusters of soft blobs, far enough to be out of focus
    tb = bmesh.new()
    for i in range(18):
        x = rng.uniform(-26, 26); y = Y + rng.uniform(12, 30); R = rng.uniform(2.5, 4.5); hgt = rng.uniform(3.5, 6.5)
        bmesh.ops.create_cone(tb, segments=8, radius1=0.18, radius2=0.12, depth=hgt,
                              matrix=Matrix.Translation((x, y, hgt / 2 - 0.2)))
        for k in range(40):
            d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.8)))
            d = d.normalized() * R * rng.uniform(0.2, 1.0) ** 0.5
            bmesh.ops.create_icosphere(tb, subdivisions=2, radius=rng.uniform(0.5, 1.1) * R / 3,
                                       matrix=Matrix.Translation((x + d.x, y + d.y * 0.8, hgt + R * 0.6 + d.z)))

    me = bpy.data.meshes.new('trees'); tb.to_mesh(me); tb.free(); me.materials.append(M['tree'])
    for p in me.polygons: p.use_smooth = True
    t = link(bpy.data.objects.new('trees', me)); t.visible_shadow = False; t.visible_camera = False
    # a clipped hedge along the garden wall, gently uneven
    hb = bmesh.new()
    bmesh.ops.create_cube(hb, size=1.0, matrix=Matrix.Translation((0, Y + 9, 1.0)) @ Matrix.Diagonal((50, 1.4, 2.2, 1)))
    bmesh.ops.subdivide_edges(hb, edges=hb.edges[:], cuts=40, use_grid_fill=True)
    for v in hb.verts: v.co.z += 0.05 * math.sin(3.1 * v.co.x) * (v.co.z > 1.5)
    me = bpy.data.meshes.new('hedge'); hb.to_mesh(me); hb.free(); me.materials.append(M['tree'])
    link(bpy.data.objects.new('hedge', me))

    sc = bpy.context.scene
    w = bpy.data.worlds.new('sky'); sc.world = w
    nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(sun_elev); sky.sun_rotation = math.radians(sun_azimuth)
    sky.sun_disc = False
    bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 0.25 * sky_strength
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    # the sun as a light, for crisp shadows matching the sky's sun
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.5 * sky_strength; sun.angle = math.radians(1.0)
    sun.color = (1.0, 0.92, 0.82)
    so = link(bpy.data.objects.new('sun', sun))
    # Blender sky: rotation 0 = sun towards -y? direction from (az, el); point the light opposite the sun direction
    az, el = math.radians(sun_azimuth), math.radians(sun_elev)
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    so.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    return M
