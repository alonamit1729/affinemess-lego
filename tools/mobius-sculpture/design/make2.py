"""bricks without eating the overhanging edges: a layer with floating bricks is tiled again (more time) before any cell is given up"""
from brick import *
from improve import pack
def tl_layer(cs,below,seed,tl,noise):
    return tile(cs,below,seed,frozenset(),tl,noise)
def owner(T):return {(x+i,y+j):n for n,(x,y,w,h) in enumerate(T) for i in range(w) for j in range(h)}
def floats(T,bel):return [t for t in T if not any((t[0]+i,t[1]+j) in bel for i in range(t[2]) for j in range(t[3]))]
def go(s,th,core,add,cut,name,seed,tl0=4):
    x=np.load('shape.npy');C,W,b=fine(x);V,o=vox(C,W,b,s,thick(C,W,th,add),core,cut=cut);V[:,:,0]|=V[:,:,1]
    for z in range(1,V.shape[2]):
        n=ndi.convolve(V[:,:,z].astype(int),S4.astype(int),mode='constant')-V[:,:,z];V[:,:,z]&=~((n<=1)&~V[:,:,z-1])
    lay=[];hang=[];lost=0;t=time.time();bel=None
    for z in range(V.shape[2]):
        best=None
        for k in range(3):
            L,n=ndi.label(V[:,:,z],S4);T=[]
            for i in range(1,n+1):
                cs=[tuple(map(int,c)) for c in np.argwhere(L==i)];T+=tl_layer(cs,None if z==0 else {c:bel[c] for c in cs if c in bel},seed+100*z+k,tl0,.01 if k==0 else .1)
            fl=floats(T,bel) if z else [];a=sum(q[2]*q[3] for q in fl)
            if best is None or a<best[0]:best=(a,T,fl)
            if not fl:break
        a,T,fl=best;ok=owner([q for q in T if q not in fl])
        if hang and hang[-1]:                    # a hanging brick needs a properly standing brick above it, by 2 studs or all of a 1x1
            for q in list(hang[-1]):
                c=sum((q[0]+i,q[1]+j) in ok for i in range(q[2]) for j in range(q[3]))
                if c<min(2,q[2]*q[3]):hang[-1].remove(q);lay[-1].remove(q);lost+=q[2]*q[3]
        lay.append(T);hang.append(fl);bel=ok
    B,ow=pack(lay);P=pieces(B,ow)
    json.dump(dict(hang=[[*q[:2],z,*q[2:]] for z,h in enumerate(hang) for q in h],B=B,s=s,th=th,core=core,add=add,cut=cut,o=list(map(float,o))),open(name+'.json','w'))
    print(name,'done bricks',len(B),'pieces',sorted(map(len,P.values()))[-4:],'lost',lost,'hanging',{z:len(h) for z,h in enumerate(hang) if h},'V',V.shape,'kg %.1f'%(V.sum()*.328e-3),'margin',margin(V)[0],margin(V)[2],int(time.time()-t),flush=True)
if __name__=='__main__':
    J=[(6.7,4,0,1.6,1.8,'s1',0),(6.7,4,0,1.6,1.8,'s2',50000),(6.7,4,.8,1.6,1.8,'s3',60000),(6.7,4.4,0,1.6,1.8,'s4',70000)]
    with ProcessPoolExecutor(4) as ex:
        for f in [ex.submit(go,*j) for j in J]:f.result()
