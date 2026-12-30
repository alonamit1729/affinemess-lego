"""Paint the temporary prop into the step pictures: python3 prop.py [picture ...]; writes build/*.webp (look, then copy to mobius/steps/).
Also makes prop_in.webp (from step_31) and prop_out.webp (from step_63, without the prop). Run it on pictures WITHOUT the prop
(git show e01e6a5:mobius/steps/...): it doesn't take an old one out. Where the prop stands: DATA.props in mobius/index.html."""
import recolour as rc
from stepcam import *
from concurrent.futures import ProcessPoolExecutor
r,d,f=rc.r,rc.d,rc.f;SS=3;LW=1.45
PR=D['props'][0];I0,J0,W,H=PR['at'];K=PR['k']      # stands on studs i I0..I0+W, j J0..J0+H; layer K+1 is the first to rest on it (K layers high)
# pieces: (i, j, w, h, z0, z1, studs)
PIECES=[p for z in range(K-1) for p in (((I0,J0,W,2,z,z+1,1),(I0,J0+2,W,2,z,z+1,1)) if z%2==0 else ((I0,J0,2,H,z,z+1,1),(I0+2,J0,2,H,z,z+1,1)))]
# K-1 is even here, so the last bricks run front to back and the plates go across them
Z=K-1;PIECES+=[(I0,J0,W,2,Z,Z+1/3,1),(I0,J0+2,W,2,Z,Z+1/3,1),(I0,J0,W,2,Z+1/3,Z+2/3,0),(I0,J0,W,2,Z+2/3,Z+1,0)]
COL={'white':{1:(236,234,228),2:(203,201,195),3:(248,247,243)},'yellow':{1:(228,190,28),2:(196,160,20),3:(243,206,40)}}
LINE=np.array([56,58,60.])
def fit(name,hv):
  im=Image.open(R+f'mobius/steps/{name}.webp').convert('RGB');ys,xs=np.where(sil(im))
  h=(np.stack([xs+.5,ys+.5],1)@rc.U.T).max(0);C=corners(hv);q=np.stack([C@r,C@d],1)
  g=least_squares(lambda p:((q*p[0]+p[1:3])@rc.U.T).max(0)-h,[1.49,800,800],x_scale=[.01,5,5],loss='soft_l1');return im,tuple(g.x)
def paint(im,cam,hv,colour):
  sc,ox,oy=cam;pr=lambda X:(np.stack([np.asarray(X,float)@r,np.asarray(X,float)@d],-1)*sc+[ox,oy])*SS
  w,h=im.size;img=Image.new('RGB',(w*SS,h*SS));ID=Image.new('L',img.size);a=ImageDraw.Draw(img);b=ImageDraw.Draw(ID)
  cells=[]
  for n in hv:
    i,j,k,o=B[n][:4];tw,th=T[o];cells+=[(k,(i+x,j+y,1)@(f*[1,1,0]),i+x,j+y,k,k+1,1,-1) for x in range(tw) for y in range(th)]
  for q,(i,j,tw,th,z0,z1,s) in enumerate(PIECES):cells+=[(z0,(i+x,j+y,1)@(f*[1,1,0]),i+x,j+y,z0,z1,s,q) for x in range(tw) for y in range(th)]
  cells.sort(key=lambda c:c[:2]);t=np.linspace(0,2*np.pi,20,endpoint=False);cs=np.c_[np.cos(t),np.sin(t)]*.3;lw=round(LW*2*SS)
  C=COL[colour];lc=tuple(int(v) for v in LINE)
  def put(pts,c,on):
    P_=[tuple(p) for p in pr(pts)];b.polygon(P_,fill=255 if on else 0)
    if on:a.polygon(P_,fill=c)
  def line(p,q):a.line([tuple(v) for v in pr([p,q])],fill=lc,width=lw)
  for _,_,x,y,z0,z1,s,q in cells:
    on=q>=0;e=PIECES[q] if on else None
    put([(x,y+1,z0),(x+1,y+1,z0),(x+1,y+1,z1),(x,y+1,z1)],C[1],on);put([(x+1,y,z0),(x+1,y+1,z0),(x+1,y+1,z1),(x+1,y,z1)],C[2],on)
    put([(x,y,z1),(x+1,y,z1),(x+1,y+1,z1),(x,y+1,z1)],C[3],on)
    if on:
      i,j,tw,th=e[:4]
      if y+1==j+th:
        line((x,y+1,z0),(x+1,y+1,z0));line((x,y+1,z1),(x+1,y+1,z1))
        for v in(x,x+1):
          if v in(i,i+tw):line((v,y+1,z0),(v,y+1,z1))
      if x+1==i+tw:
        line((x+1,y,z0),(x+1,y+1,z0));line((x+1,y,z1),(x+1,y+1,z1))
        for v in(y,y+1):
          if v in(j,j+th):line((x+1,v,z0),(x+1,v,z1))
      if y==j:line((x,y,z1),(x+1,y,z1))
      if x==i:line((x,y,z1),(x,y+1,z1))
    if s:
      c=np.c_[cs+[x+.5,y+.5],np.full(20,z1)]
      for dz in(0,.09,.177):put(c+[0,0,dz],lc,on)
      if on:a.polygon([tuple(p) for p in pr(np.c_[cs*.72+[x+.5,y+.5],np.full(20,z1+.177)])],fill=C[3])
  m=np.asarray(ID,float).reshape(h,SS,w,SS).mean((1,3))/255;c=np.asarray(img,float)*(np.asarray(ID)[...,None]>0)
  c=c.reshape(h,SS,w,SS,3).mean((1,3))/np.maximum(m,1e-6)[...,None]
  return Image.fromarray((np.asarray(im,float)*(1-m[...,None])+c*m[...,None]).round().clip(0,255).astype('uint8')),m
def settle(im):   # the last layer's yellow bricks in the red of the bricks already in place
  a=np.asarray(im,float);m=np.clip((a[...,1]-a[...,2]+2)/162,0,1)[...,None]
  return Image.fromarray((a+m*[-44,-181,-13]).round().clip(0,255).astype('uint8'))
def go(job):
  src,dst,hv,colour=job;im,cam=fit(src,hv)
  if dst.startswith('prop_'):im=settle(im)
  low=max((np.array([[I0+W,J0+H,0]])@d)[0]*cam[0]+cam[2],0)
  if colour and low>1240:   # the foot would fall off the page: draw the whole picture a little smaller
    q=1240/low;w,h=im.size;o=Image.new('RGB',(w,h),tuple(int(v) for v in BG));x=round(w*(1-q)/2);o.paste(im.resize((round(w*q),round(h*q)),Image.LANCZOS),(x,0));im=o;cam=(cam[0]*q,cam[1]*q+x,cam[2]*q)
  if colour:im,m=paint(im,cam,hv,colour)
  im.save(rc.OUT+dst+'.webp','WEBP',quality=80,method=4);C=corners([0]);q=np.array([[I0+W,J0+H,0]]);p=(q@r*cam[0]+cam[1],q@d*cam[0]+cam[2])
  return dst,[round(float(v),2) for v in cam],'foot',int(p[0][0]),int(p[1][0])
JOBS=[(n,n,hv,'white') for n,hv,s in rc.frames if PR['k']<=s<PR['out']]
FR={n:hv for n,hv,s in rc.frames};n0=f"step_{PR['k']:02d}";n1=f"step_{PR['out']:02d}"
JOBS+=[(n0,'prop_in',FR[n0],'yellow'),(n1,'prop_out',FR[n1],None)]
if __name__=='__main__':
  w=sys.argv[1:]
  with ProcessPoolExecutor(3) as ex:
    for q in ex.map(go,[j for j in JOBS if not w or j[1] in w]):print(*q)
