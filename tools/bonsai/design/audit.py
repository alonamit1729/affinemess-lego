"""independent of the generator's bookkeeping: every tilted leaf (real position) against every other part of the finished tree, studs included"""
import json,numpy as np,re,sys
src=open('model3.py').read();a=src.index("DV=[(1,0)");b=src.index("fineR=set()");exec(src[a:b])
B=json.load(open(sys.argv[1]))['parts'];cell={(*c,p['z']+d):i for i,p in enumerate(B) for c in p['cells'] for d in range(p['H'])};stud={(*c,p['z']+p['H']) for p in B for c in p['top']}
bad=set();fine={};lo=np.full(3,99.);hi=-lo
for i,p in enumerate(B):
    if p['t']!='clip':continue
    f=p['leaf'];q=LP_[f['L'],f['wd'],f['sd']];t=np.radians(f['ang']);U=q[:,0]*np.cos(t)-q[:,2]*np.sin(t);H=q[:,0]*np.sin(t)+q[:,2]*np.cos(t);dx,dy=DV[p['d']]
    P=np.c_[p['x']+.5+dx*(1+U/20)-dy*q[:,1]/20,p['y']+.5+dy*(1+U/20)+dx*q[:,1]/20,p['z']+(6+H)/8];lo=np.minimum(lo,P.min(0));hi=np.maximum(hi,P.max(0))
    for x,y,z in P:
        c=(int(np.floor(x)),int(np.floor(y)),int(np.floor(z)));j=cell.get(c)
        if j is not None and j!=i:bad.add((i,j,B[j]['t']))
        if c in stud and z%1<.5 and np.hypot(x%1-.5,y%1-.5)<.3 and c not in cell:bad.add((i,'stud'))
    for k in set(map(tuple,np.floor(P*[4,4,2]).astype(int).tolist())):
        if k in fine and fine[k]!=i:bad.add((i,fine[k],'leaf'))
        fine[k]=i
C=np.array([c for p in B for c in p['cells']]);lo[:2]=np.minimum(lo[:2],C.min(0));hi[:2]=np.maximum(hi[:2],C.max(0)+1);hi[2]=max(hi[2],max(p['z']+p['H'] for p in B))
print('collisions',len(bad),list(bad)[:8]);print('size cm',(hi-lo)[:2]*.8,'height',hi[2]*.32)
