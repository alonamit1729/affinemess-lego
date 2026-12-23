import sys,numpy as np
from knot import *
from scipy.optimize import differential_evolution as DE
from scipy.spatial import cKDTree,ConvexHull
def quick(P,n=720):
    t,C,T,N,B,w=frame(P,n);b=P['b'];n1=n//b
    ds=np.linalg.norm(np.roll(C,-1,0)-C,axis=1)*w
    idx=np.arange(-n1//2,n1//2)%n
    corner=(np.abs(B[:,2])*w/2+np.abs(N[:,2])*P['th']/2);zlo=(C[:,2]-corner).min()+P['cut']
    a=np.linspace(-.5,.5,9);q=np.linspace(-.5,.5,5)
    X=C[idx][:,None,None]+B[idx][:,None,None]*(w[idx][:,None]*a)[:,:,None,None]+N[idx][:,None,None]*(P['th']*q)[None,None,:,None]
    X=X.reshape(-1,3);m=np.repeat(ds[idx],45)
    f=X[np.abs(X[:,2]-zlo-.6)<.7][:,:2]
    if len(f)<5:return -50,0,0
    H=ConvexHull(f);mm=9e9;area=H.volume
    zt=C[:,2].max()-w.max()/2
    for h in np.linspace(zlo+6,zt,9):
        k=(X[:,2]<h)&(X[:,2]>zlo);c=(X[k,:2]*m[k,None]).sum(0)/m[k].sum()
        mm=min(mm,-(H.equations[:,:2]@c+H.equations[:,2]).max())
    # gap between different U's (same U rotated), only below the merge at the top
    al=2*np.pi*P['p']/b   # next U in t; all rotations are multiples of 2pi/b
    Y=X[X[:,2]<zt-1];tr=cKDTree(Y);gap=99
    for j in range(1,b//2+1):
        g=2*np.pi*j/b;R=np.array([[np.cos(g),-np.sin(g),0],[np.sin(g),np.cos(g),0],[0,0,1]])
        gap=min(gap,tr.query((Y@R.T)[::3])[0].min())
    # self gap: two arms of the same U away from the foot
    return mm,gap,area
KEYS=['R','a','flare','topf','tilt','tw','lean','zp']
def go(base,bounds,seed=1,it=40,gapmin=2.2,mt=1.5):
    def f(x):
        P={**P0,**base,**dict(zip(KEYS,x))}
        m,g,a=quick(P)
        return 3*max(0,gapmin-g)+2*max(0,mt-m)+.12*abs(P['tilt'])*3+.3*abs(P['tw'])+.05*abs(P['flare'])+.03*abs(P['topf']-2)+.05*(P['a']-3)+.03*P['R']+abs(P['lean'])+abs(P['zp'])
    r=DE(f,bounds,seed=seed,maxiter=it,popsize=8,polish=False,tol=1e-3)
    P={**P0,**base,**{k:float(v) for k,v in zip(KEYS,r.x)}};return P,quick(P)
B=lambda R:[R,(2.8,6),(-8,4),(-2,5),(-.5,.5),(-.6,.6),(-.25,.25),(-.2,.2)]
JOB={'tref':(dict(p=2,b=3,H=42,w0=7,w1=4.5),B((11,17))),'818':(dict(p=3,b=4,H=44,w0=6,w1=4),B((14,20))),
 'fig8':(dict(p=3,b=2,H=48,w0=6.5,w1=4.5),B((9,15))),'tref_tall':(dict(p=2,b=3,H=50,w0=7,w1=5),B((11,17)))}
def run(k):
    P,q=go(*JOB[k]);V,_=vox(P);return k,P,q,brief(analyse(V))
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    import json
    out={}
    with ProcessPoolExecutor(4) as ex:
        for k,P,q,r in ex.map(run,JOB):
            out[k]=P;print(k,{a:round(P[a],2) for a in KEYS},np.round(q,2),r,flush=True)
    json.dump(out,open('opt.json','w'))
    from prev import sheet
    sheet([(k,out[k]) for k in out],'b.png')
