"""Paint the grey bricks above the pillars into the step pictures: python3 recolour.py [picture ...]; writes build/*.webp."""
import scipy.ndimage as ndi
from stepcam import *
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import binary_dilation
AZ,EL=np.radians(25),np.radians(30);r,d,f=dirs(AZ,EL)
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'build','');os.makedirs(OUT,exist_ok=True)
def allb(pc): return [n for L in pc['layers'] for n in L]+[n for q in pc['subs'] for n in allb(q)]
frames=[];have=[]
for st in P['steps']:
  s=st['step']
  for p in P['pillars']:
    if p['place']==s:
      have=have+[n for L in p['layers'] for n in L];frames.append((f"stand_{p['name']}",list(have),s))
  for pc in st['pieces']:
    have=have+allb(pc);frames.append((f"attach_{pc['name']}",list(have),s))
  have=have+st['singles'];frames.append((f"step_{s+1:02d}",list(have),s))
th=np.linspace(0,2*np.pi,72,endpoint=False);U=np.stack([np.cos(th),np.sin(th)],1)
def poly(dr,pts,c): dr.polygon([tuple(p) for p in pts],fill=c)
SS=3;LW=1.45
# red -> grey per face, sampled from the pictures: front (+j), side (+i), top (+k)
FR={1:(np.array([183,14,18.]),np.array([123,125,127.])),2:(np.array([150,12,15.]),None),3:(np.array([200,20,24.]),None)}
def work(fr,cam=None):
  name,hv,s=fr
  if not S&set(hv): return None
  path=R+f'mobius/steps/{name}.webp';im=Image.open(path).convert('RGB');m=sil(im)
  if cam is None:
   ys,xs=np.where(m);H=(np.stack([xs+.5,ys+.5],1)@U.T).max(0);C=corners(hv);q=np.stack([C@r,C@d],1)
   g=least_squares(lambda p:((q*p[0]+p[1:3])@U.T).max(0)-H,[1.49,800,800],x_scale=[.01,5,5],loss='soft_l1');sc,ox,oy=g.x
  else:
   sc,ox,oy=cam;g=type('G',(),{'cost':0})
  # brick-id picture around each stub, painter's order over unit cells
  cells=[]
  for n in hv:
    i,j,k,o=B[n][:4];w,h=T[o]
    cells+=[(i+a,j+e,k,n) for a in range(w) for e in range(h)]
  cells=np.array(cells);pr=lambda X:np.stack([X@r,X@d],-1)*sc+[ox,oy]
  sel=np.array([c[3] in S for c in cells]);p0=pr(cells[:,:3]+.5);tgt=p0[sel]
  keep=np.zeros(len(cells),bool)
  for t in tgt: keep|=(np.abs(p0-t)<40*sc/1.49).all(1)
  cells=cells[keep];cells=cells[np.argsort(cells[:,:3]@f)]
  # orthographic painter: layer first, then depth within the layer
  dep=cells[:,:3]@(f*[1,1,0]);cells=cells[np.lexsort((dep,cells[:,2]))]
  ID=Image.new('I',(1600*SS//1,1280*SS));dr=ImageDraw.Draw(ID)
  E=np.array
  for x,y,k,n in cells:
    x,y,k,n=int(x),int(y),int(k),int(n)
    F=((1,[(x,y+1,k),(x+1,y+1,k),(x+1,y+1,k+1),(x,y+1,k+1)]),(2,[(x+1,y,k),(x+1,y+1,k),(x+1,y+1,k+1),(x+1,y,k+1)]),(3,[(x,y,k+1),(x+1,y,k+1),(x+1,y+1,k+1),(x,y+1,k+1)]))
    a=np.linspace(0,2*np.pi,14);c=np.stack([x+.5+.3*np.cos(a),y+.5+.3*np.sin(a)],1)
    for z,q4 in F: poly(dr,pr(E(q4,float))*SS,(n+1)*4+z)
    for z in(k+1,k+1.09,k+1.177): poly(dr,pr(np.c_[c,np.full(14,z)])*SS,(n+1)*4+3)
  A=np.asarray(ID);st=np.zeros((1280,1600));ids=set()
  hit=np.isin(A//4-1,list(S))
  st=hit.reshape(1280,SS,1600,SS).mean((1,3))
  mask=st>.5; 
  a=np.asarray(im).astype(float);chroma=a[...,0]-(a[...,1]+a[...,2])/2
  yellow=(a[...,0]-a[...,2]>60)&(a[...,1]-a[...,2]>50)
  face=np.where(hit,A%4,0).reshape(1280,SS,1600,SS).max((1,3))
  # our own flat-shaded brick faces with outlines, like the originals
  syn=np.zeros((1280*SS,1600*SS));Y,X=np.nonzero(hit&((A%4==1)|(A%4==2)))
  n_=A[Y,X]//4-1;z_=A[Y,X]%4;px=(X+.5)/SS;py=(Y+.5)/SS;val=np.empty(len(X))
  for n in np.unique(n_):
    i,j,k,o=B[n][:4];w,h=T[o]
    for z in(1,2):
      q_=(n_==n)&(z_==z)
      if not q_.any(): continue
      if z==1: O0,u,vv,L=(i,j+h,k),r[0]*sc,d[0]*sc,w
      else: O0,u,vv,L=(i+w,j,k),r[1]*sc,d[1]*sc,h
      o0=pr(np.array(O0,float));dk=d[2]*sc
      a_=(px[q_]-o0[0])/u;b_=(py[q_]-o0[1]-a_*vv)/dk
      cs=abs(u)/np.hypot(u,vv)
      e1=np.minimum(a_,L-a_)*abs(u);e2=np.minimum(b_,1-b_)*abs(dk)*cs
      val[q_]=np.where(np.minimum(e1,e2)<LW,56,123.5 if z==1 else 104)
  syn[Y,X]=val;wt=np.zeros_like(syn);wt[Y,X]=1
  dn=lambda M:M.reshape(1280,SS,1600,SS).mean((1,3))
  ws=dn(wt);syn=np.where(ws>0,dn(syn)/np.maximum(ws,1e-9),0)
  return name,im,mask,a,chroma,yellow,face,g.cost,s,ws,syn
ALL=set(S)
LN=np.array([56,58,60.]);GR=np.array([123,125,127.])
def go(fr,cam=None):
  name,hv,s=fr
  if name.startswith('step_'): new={n for n in ALL if n in hv and B[n][5]==s}
  else: new=set()
  globals()['S']=ALL-new
  if not S&set(hv): return None
  w=work(fr,cam)
  if w is None: return None
  _,im,mask,a,ch,ye,face,cost,_,ws,syn=w
  t=np.clip((a[...,0]-56)/(183-56),0,1.05)[...,None];g=LN+t*(GR-LN)
  al=np.clip(ch/30,0,1)*mask*(~ye)
  g2=syn[...,None]+np.array([-.5,1.5,3.5]);side=(ws>0)&(face!=3)
  g=np.where(side[...,None],g2,g)
  isnew=np.zeros(mask.shape,bool)
  pass
  al=np.where(side&~isnew,ws*np.where(ch>-12,1,0),al)
  n=(al>.5).sum()
  if n<30: return name,int(n),0,cost
  o=a*(1-al[...,None])+g*al[...,None]
  rim=ndi.binary_dilation(ws>0,iterations=2)&(al<.5)&(ch>4)&(ch<50)&(a[...,0]<120)&~ye
  if name.startswith('hoverz'):
    big=ndi.binary_dilation(ndi.binary_opening((ch>60)&~(ws>0),np.ones((9,9))),iterations=3)
    rim=ndi.binary_dilation(ws>0,iterations=5)&(ws<.5)&(ch>4)&~big&~ye&(a[...,0]<200)
  o[rim]=o[rim].min(1)[:,None]+[0,1,2]
  p=OUT+name+'.webp';Image.fromarray(o.round().clip(0,255).astype('uint8')).save(p,'WEBP',quality=80,method=4)
  return name,int(n),os.path.getsize(p)-os.path.getsize(R+f'mobius/steps/{name}.webp'),round(float(cost),1),os.path.getsize(p)

CLOSE=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'closeups.json')))   # hoverz_*: scale, ox, oy
def prior(name):
  f=next(x for x in frames if x[0]=='attach_'+name)
  pc=next(p for st in P['steps'] for p in st['pieces'] if p['name']==name);z=set(allb(pc))
  return ('hoverz_'+name,[n for n in f[1] if n not in z],f[2])
if __name__=='__main__':
  want=sys.argv[1:];J=[(x,None) for x in frames if ALL&set(x[1])]+[(prior(k),c) for k,c in CLOSE.items()]
  J=[j for j in J if not want or j[0][0] in want]
  with ProcessPoolExecutor(4) as ex:
    for q in ex.map(go,*zip(*J)):
      if q: print(*q)
