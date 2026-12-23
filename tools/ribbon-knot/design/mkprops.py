"""Pick the two prop sets, check them (clear of the model and each other, supported studs, a way out sideways), write props.json"""
import json
from combo import bestc
from cand import *
def r90(x,y,w,h):return X-(y+h),x,h,w
SETS=[(1,20),(0,37)];out=[];occ=np.zeros((X,X,Z),bool)
for (s,k),nm in zip(SETS,'AB'):
    n,k,x,y,w,h,e,c=bestc(s,k);P=[];d=[]
    a=(x,y,w,h);E=[tuple(e[0])]
    for g in range(4):
        P.append(a);d.append(E[-1]);a=r90(*a);E.append((-E[-1][1],E[-1][0]))
    for (x,y,w,h) in P:
        assert not V[x:x+w,y:y+h,:k].any() and not occ[x:x+w,y:y+h,:k].any();occ[x:x+w,y:y+h,:k]=True
        assert sum((a,b,k) in ow for a in range(x,x+w) for b in range(y,y+h))==n
    out.append(dict(name=nm,k=k,at=P,exit=d,contact=n));print(out[-1])
# a way out for each, with the others standing
for S in out:
    for (x,y,w,h),(dx,dy) in zip(S['at'],S['exit']):
        a,b=x,y;hit=0
        O=occ.copy();O[x:x+w,y:y+h,:S['k']]=False
        while -2<a<X and -2<b<X:
            a+=dx;b+=dy;xs=slice(max(a,0),max(a+w,0));ys=slice(max(b,0),max(b+h,0))
            hit|=bool(V[xs,ys,:S['k']].any());hit|=2*bool(O[xs,ys,:S['k']].any())
        assert hit in(0,),hit
json.dump(out,open('props.json','w'))
print(4<=min(v for S in out for a in S['at'] for v in a[:2]),max(a[0]+a[2] for S in out for a in S['at']))
