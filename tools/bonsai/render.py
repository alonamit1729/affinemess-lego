import os,sys,json,math,bpy,numpy as np,random
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','photo'));import lego
src,az,el,out,W,H,SPP,TH=sys.argv[1:9];dist=float(sys.argv[9]) if len(sys.argv)>9 else 1.75;az=math.radians(float(az));el=math.radians(float(el))
LD=json.load(open(os.path.join(HERE,'build','parts.json')));PH=.0032;ST=.008
D=json.load(open(src))['parts']
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;mat=lego.material()
SV,SF=lego._stud();covered={(*c,p['z']) for p in D for c in p['cells']};K0=int(__import__('os').environ.get('K0',1))
def ldm(n):
    V=[];F=[]
    for q in LD[n]:
        F.append(list(range(len(V),len(V)+len(q))));V+=[(a/20*ST,-c/20*ST,(8-b)/8*PH) for a,b,c in q]   # LDraw y down; z -> -y
    return np.array(V),F
O,OF=ldm('66857');L,LF=ldm('2423')
lego.LAYER=PH;tm={};O2,OF2=ldm('1126');SL,SLF=ldm('54200');SL=SL-[0,0,PH];RD,RDF=ldm('6141');O4,OF4=ldm('14769');CP,CPF=ldm('61252');DV=[(1,0),(0,1),(-1,0),(0,-1)]
def box(w,h,H):
    if (w,h,H) not in tm:lego.LAYER=PH*H;tm[w,h,H]=lego._template(w,h)
    return tm[w,h,H]
verts=[];faces=[];cols=[];nv=0;rng=random.Random(3)
def put(V,F,c):
    global nv
    verts.append(V);faces.extend([[nv+i for i in f] for f in F]);cols.extend([c]*len(F));nv+=len(V)
for p in D:
    v=1+rng.uniform(-.04,.04);c=[min(1,x*v) for x in lego.srgb(p['c'])]+[1];z=p['z']*PH
    if p['t'] in('box','tile'):
        V,F=box(p['w'],p['h'],p['H']);put(V+np.array([p['x']*ST,p['y']*ST,z]),F,c)
        if p['t']=='box':
            for x,y in p['top']:
                if (x,y,p['z']+p['H']) not in covered:put(SV+np.array([(x+.5)*ST,(y+.5)*ST,z+PH*p['H']]),SF,c)
    elif p['t']=='oval':
        sm=p['w']*p['h']==2;V=(O2 if sm else O4 if p['w']==p['h'] else O).copy()
        if sm:V=np.c_[-V[:,1],V[:,0],V[:,2]]
        if p['w']>p['h']:V=np.c_[-V[:,1],V[:,0],V[:,2]]
        put(V*[.985,.985,1]+np.array([(p['x']+p['w']/2)*ST,(p['y']+p['h']/2)*ST,z]),OF2 if sm else OF4 if p['w']==p['h'] else OF,c)
    elif p['t']=='clip':
        V=CP.copy()
        for _ in range((p['d']+3)%4):V=np.c_[-V[:,1],V[:,0],V[:,2]]
        put(V+np.array([(p['x']+.5)*ST,(p['y']+.5)*ST,z]),CPF,c)
        f=p['leaf'];a=math.radians(f['ang']);dx,dy=DV[p['d']]
        def arm(n,g,col):   # g: LDraw point -> (u outwards, v sideways, h up) in LDU from the bar's axis
            V=[];F=[]
            for q in LD[n]:
                F.append(list(range(len(V),len(V)+len(q))));V+=[g(*k) for k in q]
            u,s_,h=np.array(V).T;U=u*math.cos(a)-h*math.sin(a);Hh=u*math.sin(a)+h*math.cos(a)
            put(np.c_[(p['x']+.5+dx*(1+U/20)-dy*s_/20)*ST,(p['y']+.5+dy*(1+U/20)+dx*s_/20)*ST,z+(6+Hh)/8*PH],F,col)
        arm('60478',lambda x,y,z_:(30-x,z_,2-y),[min(1,k*v) for k in lego.srgb('#184632' if p['c']!='#582A12' else p['c'])]+[1])
        lc=[min(1,k*v) for k in lego.srgb(f['c'])]+[1];off=0 if f['wd']==1 else 10*f['sd'];cu=10+10*f['L']
        if f['wd']==1:arm('1126',lambda x,y,z_:(cu+x*.985,z_*.985,10-y),lc)
        elif f['L']==4:arm('66857',lambda x,y,z_:(cu+z_*.985,off+x*.985,10-y),lc)
        else:arm('14769',lambda x,y,z_:(cu+x*.985,off+z_*.985,10-y),lc)
    elif p['t']=='round':
        V=RD.copy();put(V+np.array([(p['x']+.5)*ST,(p['y']+.5)*ST,z]),RDF,c)
    elif p['t']=='slope':
        V=SL.copy()   # high side towards d
        for _ in range((p['d']+K0)%4):V=np.c_[-V[:,1],V[:,0],V[:,2]]
        put(V*[.98,.98,1]+np.array([(p['x']+.5)*ST,(p['y']+.5)*ST,z]),SLF,c)
    else:
        V=L.copy();V=np.c_[V[:,0],-V[:,1],V[:,2]]*[-1,1,1]   # leaf towards -y for k=0
        for _ in range(p['k']):V=np.c_[-V[:,1],V[:,0],V[:,2]]
        put(V+np.array([(p['x']+.5)*ST,(p['y']+.5)*ST,z]),LF,c)
V=np.concatenate(verts);me=bpy.data.meshes.new('m');me.from_pydata(V.tolist(),[],faces);a=me.attributes.new('col','FLOAT_COLOR','FACE');a.data.foreach_set('color',np.array(cols,dtype=np.float32).ravel());me.materials.append(mat);s.collection.objects.link(bpy.data.objects.new('m',me))
s.render.engine='CYCLES';s.cycles.samples=int(SPP);s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=int(TH)
s.render.resolution_x,s.render.resolution_y=int(W),int(H);s.view_settings.view_transform='Khronos PBR Neutral';s.view_settings.exposure=-.25
w=bpy.data.worlds.new('w');s.world=w;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(1,1,1,1);bg.inputs[1].default_value=.55
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
a=az+math.pi/2
for (x,y,z),e,size in(((-.9,-.9,1.3),30,.6),((1.2,-.4,.8),9,1.),((.2,1.3,1.2),16,.8)):
    l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=size;o=bpy.data.objects.new('l',l);o.location=(x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),z);s.collection.objects.link(o);aim(o,(0,0,.2))
me=bpy.data.meshes.new('f');me.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]);fm=bpy.data.materials.new('f');b=fm.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.74,.72,.69,1);b.inputs['Roughness'].default_value=.6
me.materials.append(fm);s.collection.objects.link(bpy.data.objects.new('f',me))
cam=bpy.data.cameras.new('c');cam.lens=65;o=bpy.data.objects.new('c',cam);s.collection.objects.link(o);t=Vector((0,0,.21))
o.location=t+Vector((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)))*dist*.62;aim(o,t);s.camera=o
s.render.filepath=out;bpy.ops.render.render(write_still=True)
