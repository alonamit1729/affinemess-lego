"""Lifestyle photos of the Lego models: each model on a pedestal or table in a modern home, with a person.
Usage (Blender's Python module, pip install bpy):
    python3 photo/scene.py <model> [--w 2400 --h 1800 --spp 256 --scheme classic --out photo/out/<model>.png]
                                   [--noperson] [--fast]
Run from the repo root after `python3 photo/extract.py`. See photo/README.md."""
import sys, os, math, argparse, time
import bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lego, room

ap = argparse.ArgumentParser()
ap.add_argument('model'); ap.add_argument('--w', type=int, default=2400); ap.add_argument('--h', type=int, default=1800)
ap.add_argument('--spp', type=int, default=256); ap.add_argument('--scheme', default='classic')
ap.add_argument('--out'); ap.add_argument('--noperson', action='store_true'); ap.add_argument('--fast', action='store_true')
ap.add_argument('--blend')
A = ap.parse_args(sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ------------------------------------------------------------------ shots
# model: where the model's footprint centre stands (x, y), on what (stand), turned by rot (deg) about z.
# cam: position and target (m), lens (mm), f-stop; sun: azimuth from +y (deg, towards +x) and elevation.
# person: pose name, position, heading (deg; 0 = facing +y), what she looks at.
SHOTS = {
    'mobius': dict(   # big and red: low plinth by the glass wall; she stands beyond it, looking at the twist
        stand=dict(kind='plinth', size=(1.05, 0.62, 0.30)), at=(-2.4, 5.4), rot=0,
        cam=dict(pos=(0.9, 2.5, 1.35), look=(-2.1, 5.5, 0.95), lens=35, f=4.0),
        sun=(-60, 38), props=['art_left_wall_far', 'plant_corner', 'rug_mobius'], curtains=((-5.5, -3.2), (1.6, 5.5)),
        person=dict(pose='stand', at=(-1.45, 6.15), heading=128, outfit='camel')),
    'trefoil': dict(  # on a white pedestal, glass on the left, walnut wall behind
        stand=dict(kind='pedestal', size=(0.5, 0.5, 0.95)), at=(3.6, 5.6), rot=0,
        cam=dict(pos=(-1.2, 4.0, 1.45), look=(3.6, 5.7, 1.2), lens=50, f=4.0),
        sun=(50, 40), props=['walnut_right', 'bench_right'],
        person=dict(pose='lean_in', at=(4.1, 4.9), heading=-60)),
    'boy': dict(      # on a long walnut dining table, pendant above, looking towards the back wall
        stand=dict(kind='table', size=(2.6, 1.0, 0.74)), at=(-0.4, 3.0), rot=15,
        cam=dict(pos=(3.4, 6.6, 1.65), look=(-0.4, 3.0, 0.8), lens=35, f=5.6),
        sun=(-20, 40), props=['pendant_dining', 'sideboard_back', 'art_back'],
        person=dict(pose='hands_on_table', at=(-1.9, 3.1), heading=90)),
    'antioloid': dict(  # on a wide low plinth by the back wall, lit straight from the glass wall
        stand=dict(kind='plinth', size=(0.9, 0.62, 0.55)), at=(2.6, 1.4), rot=0,
        cam=dict(pos=(-0.6, 6.4, 1.25), look=(2.6, 1.4, 0.85), lens=45, f=4.0),
        sun=(10, 32), props=['art_back_right', 'plant_back_right'],
        person=dict(pose='arms_crossed', at=(1.6, 2.4), heading=-40)),
    'borromean': dict(  # a gallery corner: pedestal by the left wall, the person in the foreground, out of focus
        stand=dict(kind='pedestal', size=(0.55, 0.55, 0.9)), at=(-4.6, 2.2), rot=40,
        cam=dict(pos=(-0.8, 6.0, 1.5), look=(-4.6, 2.2, 1.1), lens=55, f=2.8),
        sun=(-50, 38), props=['art_left_wall', 'bench_back'],
        person=dict(pose='hand_on_chin', at=(-3.9, 3.1), heading=-140)),
    'penrose': dict(  # on a round travertine coffee table, seen from the magic angle (the Escher illusion)
        stand=dict(kind='coffee', size=(1.1, 1.1, 0.34)), at=(0.6, 3.0), rot=None,
        cam=dict(magic=True, dist=4.4, lens=105, f=8, heading=(0.25, 1)),
        sun=(25, 40), props=['sofa_back', 'rug_penrose', 'plant_left', 'floor_lamp'],
        person=dict(pose='crouch_look', at=(1.3, 2.3), heading=-30)),
}
S = SHOTS[A.model]

M = room.build(sun_azimuth=S['sun'][0], sun_elev=S['sun'][1], curtains=S.get('curtains', ((-5.5, -2.6),)))

# ------------------------------------------------------------------ stand
st = S['stand']; sx, sy, sh = st['size']; ax, ay = S['at']
if st['kind'] in ('plinth', 'pedestal'):
    room.box('stand', (sx, sy, sh), (ax, ay, sh / 2), M['white'], bevel=0.004)
elif st['kind'] == 'table':
    room.box('tabletop', (sx, sy, 0.04), (ax, ay, sh - 0.02), M['walnut'], bevel=0.006, rot=math.radians(S['rot'] * 0 + 0))
    for s in (-1, 1):
        room.box(f'tleg{s}', (0.08, sy * 0.7, sh - 0.04), (ax + s * (sx / 2 - 0.35), ay, (sh - 0.04) / 2), M['walnut'], bevel=0.004)
elif st['kind'] == 'coffee':
    room.cylinder('coffee', sx / 2, sh, (ax, ay, sh / 2), M['travertine'], bevel=0.01, segs=96)
top = sh

# ------------------------------------------------------------------ model
data = os.path.join(HERE, 'data', A.model + '.json')
ob, size, D = lego.build(data, A.scheme, A.model)
view = D['view']                               # three.js axes: x, y up, z = -model y
vdir = Vector((view[0], -view[2], 0)).normalized()  # horizontal direction (model axes) the viewer's camera looks from
C = S['cam']
if C.get('magic'):
    mx, my, mz = D['magic']['dir']
    md = Vector((mx * lego.STUD, my * lego.STUD, mz * lego.LAYER)).normalized()
    # turn the model so its magic direction points at the camera's side of the room (heading: x, y)
    want = Vector((*C['heading'], 0)).normalized()
    hz = Vector((md.x, md.y, 0)).normalized()
    rot = math.atan2(want.y, want.x) - math.atan2(hz.y, hz.x)
    ob.rotation_euler = (0, 0, rot)
    md = Matrix.Rotation(rot, 3, 'Z') @ md
    centre = Vector((ax, ay, top + size[2] * 0.42))
    cpos = centre + md * C['dist']; look = centre
else:
    cpos, look = Vector(C['pos']), Vector(C['look'])
    # face the model's best side towards the camera, then add the shot's own turn
    tocam = Vector((cpos.x - ax, cpos.y - ay, 0)).normalized()
    rot = math.atan2(tocam.y, tocam.x) - math.atan2(vdir.y, vdir.x) + math.radians(S['rot'])
    ob.rotation_euler = (0, 0, rot)
ob.location = (ax, ay, top)

# ------------------------------------------------------------------ props
def props(names):
    X = room.ROOM_X / 2
    PALS = [[(0.8, 0.77, 0.7), (0.06, 0.07, 0.09), (0.55, 0.42, 0.3)], [(0.75, 0.72, 0.66), (0.42, 0.13, 0.08), (0.2, 0.25, 0.3)],
            [(0.86, 0.84, 0.8), (0.62, 0.55, 0.42), (0.1, 0.1, 0.1)]]
    for p in names:
        if p.startswith('sofa'):
            where = {'sofa_low': ((1.0, 6.0), math.radians(200)), 'sofa_back': ((0.6, 0.9), 0.0)}[p]
            room.sofa((where[0][0], where[0][1], 0), where[1], M['boucle'])
        elif p.startswith('rug'):
            c, sz = {'rug_mobius': ((-1.4, 5.2), (3.6, 2.6)), 'rug_penrose': ((0.6, 2.4), (3.4, 2.6))}[p]
            room.box('rug', (sz[0], sz[1], 0.012), (c[0], c[1], 0.006), M['wool_rug'], bevel=0.004)
        elif p.startswith('pendant'):
            room.pendant((ax, ay, 1.55), M['shade'], M['steel'])
        elif p.startswith('plant'):
            loc = {'plant_left': (-1.4, 0.6), 'plant_corner': (-5.0, 7.2), 'plant_back_right': (4.0, 0.6)}[p]
            room.plant(loc, M['ceramic'], M['leaf'], seed=len(p))
        elif p.startswith('art'):
            m = room.canvas_art('art', PALS[len(p) % 3], seed=len(p) * 0.37)
            if p == 'art_back': room.box('art', (2.0, 0.04, 1.4), (-0.6, 0.03, 1.6), m)
            elif p == 'art_back_right': room.box('art', (1.5, 0.04, 1.9), (1.3, 0.03, 1.5), m)
            elif p == 'art_left_wall': room.box('art', (0.04, 1.4, 1.1), (-X + 0.03, 0.9, 1.6), m)
            elif p == 'art_left_wall_far': room.box('art', (0.04, 2.2, 1.5), (-X + 0.03, 3.6, 1.6), m)
        elif p == 'walnut_right':
            for i in range(14):
                room.box(f'slat{i}', (0.03, 0.05, room.CEIL), (X - 0.03, 3.2 + i * 0.11, room.CEIL / 2), M['walnut'])
            room.box('slat_back', (0.02, 1.6, room.CEIL), (X - 0.01, 3.9, room.CEIL / 2), M['steel'])
        elif p.startswith('bench'):
            loc = {'bench_right': (4.8, 2.6, math.radians(90)), 'bench_back': (-3.2, 0.5, 0.0)}[p]
            room.box('bench', (1.8, 0.42, 0.42), (loc[0], loc[1], 0.21), M['travertine'], bevel=0.006, rot=loc[2])
        elif p == 'sideboard_back':
            room.box('sideboard', (2.6, 0.48, 0.7), (-0.6, 0.3, 0.35), M['walnut'], bevel=0.004)
            room.cylinder('vase', 0.11, 0.42, (-1.5, 0.3, 0.91), M['ceramic'], bevel=0.01, r2=0.07)
        elif p == 'floor_lamp':
            room.cylinder('lamp_base', 0.16, 0.03, (-1.0, 1.0, 0.015), M['marble'], bevel=0.005)
            room.cylinder('lamp_pole', 0.012, 1.6, (-1.0, 1.0, 0.8), M['brass'], segs=16)
            room.cylinder('lamp_shade', 0.22, 0.3, (-1.0, 1.0, 1.65), M['shade'], r2=0.18)
props(S.get('props', []))

# ------------------------------------------------------------------ person
if not A.noperson:
    try:
        import person
        P = S['person']
        person.add(P, target=Vector((ax, ay, top + size[2] * 0.5)), M=M)
    except ImportError as e:
        print('no person module:', e)

# ------------------------------------------------------------------ camera and render
cam = bpy.data.cameras.new('cam'); cam.lens = C['lens']; cam.sensor_width = 36
co = room.link(bpy.data.objects.new('cam', cam))
co.location = cpos; co.rotation_euler = (look - cpos).to_track_quat('-Z', 'Y').to_euler()
cam.dof.use_dof = True; cam.dof.focus_distance = (Vector((ax, ay, top + size[2] * 0.5)) - cpos).length
cam.dof.aperture_fstop = C['f']; cam.clip_start = 0.05; cam.clip_end = 200
sc.camera = co
# fill: a big soft light behind the camera, invisible to it (the photographer's bounce)
fl = bpy.data.lights.new('fill', 'AREA'); fl.shape = 'RECTANGLE'; fl.size = 3.0; fl.size_y = 2.0
fl.energy = S.get('fill', 120); fl.color = (1.0, 0.97, 0.93)
fo = room.link(bpy.data.objects.new('fill', fl))
fo.location = cpos + (cpos - look).normalized() * 0.6 + Vector((0, 0, 0.4))
fo.rotation_euler = (look - fo.location).to_track_quat('-Z', 'Y').to_euler()
fo.visible_camera = False; fo.visible_glossy = False

sc.render.engine = 'CYCLES'
cy = sc.cycles; cy.device = 'CPU'; cy.samples = 32 if A.fast else A.spp
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02 if A.fast else 0.01
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.transmission_bounces = 8
cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 10
sc.render.resolution_x = A.w; sc.render.resolution_y = A.h; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'
sc.view_settings.exposure = S.get('exposure', 0.4)
sc.render.image_settings.file_format = 'PNG'
out = A.out or os.path.join(HERE, 'out', f'{A.model}.png')
os.makedirs(os.path.dirname(out), exist_ok=True)
sc.render.filepath = out
if A.blend: bpy.ops.wm.save_as_mainfile(filepath=A.blend)
t = time.time()
bpy.ops.render.render(write_still=True)
print(f'rendered {out} in {time.time() - t:.0f} s')
