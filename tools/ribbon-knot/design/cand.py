import numpy as np
from props import *
def arms(k):
    """cells of leg 0's two arms at layer k, keyed 0/1 by side"""
    c=[(x,y) for (x,y,z),b in ow.items() if z==k and f(b)==leg0]
    L,n=ndi.label(V[:,:,k]);ft=np.array([(b[0]+b[3]/2,b[1]+b[4]/2) for i,b in enumerate(B) if b[2]==0 and f(i)==leg0]).mean(0)
    g={}
    for x,y in c:g.setdefault(L[x,y],[]).append((x,y))
    r=[(ang([*np.mean(v,0),0,1,1],ft),v) for v in g.values()];r.sort();return [v for _,v in r]
def exits(x,y,w,h,k):
    out=[]
    for dx,dy in((1,0),(-1,0),(0,1),(0,-1)):
        a,b=x,y;ok=True
        while -2<a<X and -2<b<X:
            a+=dx;b+=dy
            xs=slice(max(a,0),max(min(a+w,X),0));ys=slice(max(b,0),max(min(b+h,X),0))
            if V[xs,ys,:k].any():ok=False;break
        if ok:out.append((dx,dy))
    return out
if __name__=='__main__':
    for k in (16,20,24,28,32,35,38,41,44):
        for s,A in enumerate(arms(k)):
            S=set(A);cm=np.mean(A,0);best=[]
            for w,h in((4,4),(2,4),(4,2)):
                for x in range(X-w):
                    for y in range(X-h):
                        if V[x:x+w,y:y+h,:k].any():continue
                        n=sum((a,b) in S for a in range(x,x+w) for b in range(y,y+h))
                        if n>=4:
                            e=exits(x,y,w,h,k)
                            if e and 4<=x and x+w<=68 and 4<=y and y+h<=68:best.append((n,-np.hypot(x+w/2-cm[0],y+h/2-cm[1]),x,y,w,h,e))
            best.sort(reverse=True);print(k,s,len(S),'centre',cm.round(1),[ (b[0],*b[2:]) for b in best[:2]])
