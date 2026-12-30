from fitj import *
import sys
SCH=eval(sys.argv[3]) if len(sys.argv)>3 else ((1.,'linear',14),(.4,'linear',14),(.2,'linear',12))
x=np.load(sys.argv[1])
if len(x)<nc+nw+32:      # started from a fit with fewer harmonics
    m=(len(x)-32-3)//12;a=(2*m+1)*3;b=2*m*3;x=np.r_[x[:a],np.zeros(nc-a),x[a:a+b],np.zeros(nw-b),x[a+b:]];
if len(x)==nc+nw+32:x=np.r_[x,np.zeros(NB)]
t0=time.time();I=corr(x);n0=nc+nw
XS=np.r_[np.full(n0,1.),np.tile([.05,.05,.05,1,1,1],5),.1,.1,np.full(NB,.3)]
for lam,loss,its in SCH:
    for it in range(its):
        r=solve(x,I,lam,.35,XS);x=r.x;I=corr(x)
    print(lam,'cost',r.cost,time.time()-t0,flush=True);np.save(sys.argv[2]+'.npy',x)
n0=n0;print('bow',np.round(bow(x)[::15],2));report(x,I);np.save(''+sys.argv[2]+'.npy',x)
C,W,cam,F=unp(x);E=np.r_[C+W,C-W];print(E.min(0),E.max(0),2*np.linalg.norm(W,axis=1).min(),2*np.linalg.norm(W,axis=1).max())
from PIL import Image,ImageDraw
B=[(150,580,1300,1420),(270,540,1320,1400),(250,700,1020,1510),(310,660,1070,1500),(370,900,1150,1390)];out=[]
for k in range(5):
    S=C[:,None]+W[:,None]*np.linspace(-1,1,9)[None,:,None]+(bow(x)[:,None]*nrm(C,W))[:,None]*(1-np.linspace(-1,1,9)**2)[None,:,None];S=pr(S,cam[k],F[0] if k==0 else F[1]);im=Image.open('ph.png' if k==0 else f'p{k}.png').convert('RGB');d=ImageDraw.Draw(im);p=[tuple(q) for q in pr(E,cam[k],F[0] if k==0 else F[1])]
    d.line(p+p[:1],fill=(255,0,60),width=3)
    for i in range(0,N,6):d.line([tuple(q) for q in S[i]],fill=(0,160,255),width=1)
    for (kk,Q,_,_),ii in zip(K,I):
        if kk==k:
            for q,j in zip(Q,ii):d.ellipse([q[0]-3,q[1]-3,q[0]+3,q[1]+3],fill=(0,255,0));d.line([tuple(q),p[j%L]],fill=(255,255,0),width=2)
    for kk,a,s_,q in SL:
        if kk==k:
            for u in q:d.ellipse([u[0]-4,u[1]-4,u[0]+4,u[1]+4],fill=(255,0,255))
    c=im.crop(B[k]);c.thumbnail((800,700));out.append(c)
o=Image.new('RGB',(2400,1400))
for i,c in enumerate(out):o.paste(c,(i%3*800,i//3*700))
o.save(sys.argv[2]+'.png')
