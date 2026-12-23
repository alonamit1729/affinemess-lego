"""Photo-real render of the finished model (Blender's Python module, pip install bpy; ~4 min each at 2200 x 1760):
python3 render.py <scheme: classic|nougat|orange> <out.png> [width height samples]"""
import sys, os, json, math, tempfile
import bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'photo'))
import lego
from schemes import COLORS
scheme, out = sys.argv[1:3]; W, H, SPP = (int(v) for v in (sys.argv[3:6] or (2200, 1760, 40)))
M = json.load(open(os.path.join(HERE, 'model.json')))
tmp = os.path.join(tempfile.mkdtemp(), 'm.json')
json.dump({'bricks': [b[:5] + [0] for b in M['bricks']], 'schemes': {'x': [COLORS[scheme][b[5]] for b in M['bricks']]}, 'plate': [0, 0, 64, 64, '#E8E6E0']}, open(tmp, 'w'))
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
lego.build(tmp, 'x')
s.render.engine = 'CYCLES'; s.cycles.samples = SPP; s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y = W, H
s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.exposure = -.35
w = bpy.data.worlds.new('w'); s.world = w; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = .5
AZ, EL = math.radians(245), math.radians(17)
def aim(o, t): o.rotation_euler = (Vector(t) - o.location).to_track_quat('-Z', 'Y').to_euler()
for (x, y, z), e, size in (((.9, -.9, 1.3), 30, .7), ((-1.2, -.3, .8), 8, 1.), ((.2, 1.3, 1.2), 14, .8)):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = size; o = bpy.data.objects.new('l', l); a = AZ + math.pi / 2
    o.location = (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z); s.collection.objects.link(o); aim(o, (0, 0, .2))
# floor that curves up into a backdrop, so there is no horizon
prof = [(-3.5, 0), (1.6, 0)] + [(1.6 + 1.2 * math.sin(q * math.pi / 32), 1.2 - 1.2 * math.cos(q * math.pi / 32)) for q in range(1, 17)] + [(2.8, 5)]
c, si = math.cos(AZ + math.pi), math.sin(AZ + math.pi)
V = [(d * c - side * si, d * si + side * c, z) for d, z in prof for side in (-6, 6)]
me = bpy.data.meshes.new('sweep'); me.from_pydata(V, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]); me.shade_smooth()
m = bpy.data.materials.new('f'); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.72, .71, .69, 1); b.inputs['Roughness'].default_value = .7
me.materials.append(m); s.collection.objects.link(bpy.data.objects.new('sweep', me))
cam = bpy.data.cameras.new('c'); cam.lens = 70; o = bpy.data.objects.new('c', cam); s.collection.objects.link(o); t = Vector((0, 0, .235))
o.location = t + Vector((math.cos(AZ) * math.cos(EL), math.sin(AZ) * math.cos(EL), math.sin(EL))) * 1.72; aim(o, t); s.camera = o
s.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
