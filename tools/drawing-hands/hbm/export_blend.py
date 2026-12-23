import bpy, sys, numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
o = bpy.data.objects['Hand  - Realistic']
for m in o.modifiers:
    print(m.name, m.type, getattr(m,'levels',None), getattr(m,'render_levels',None), getattr(m,'total_levels',None))
dg = bpy.context.evaluated_depsgraph_get()
for m in o.modifiers:
    if m.type=='MULTIRES': m.levels = min(m.total_levels, 2)
dg.update()
ev = o.evaluated_get(dg); me = ev.to_mesh()
me.transform(o.matrix_world)
V = np.array([v.co[:] for v in me.vertices]); 
me.calc_loop_triangles()
F = np.array([t.vertices[:] for t in me.loop_triangles])
print(V.shape, F.shape, V.min(0), V.max(0), o.matrix_world)
np.savez(sys.argv[2], V=V, F=F)
