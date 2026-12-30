import json,time,numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
from scipy.sparse import csr_matrix
SH=[(1,1),(1,2),(1,3),(1,4),(1,6),(2,2),(2,4)]   # no 2x3: hardly made in bright light orange
def tile(cells,below,seed,weak=frozenset(),tl=4,noise=.01):
    """cells: list (x,y); below: dict (x,y)->brick id underneath (or absent); None below = baseplate"""
    ix={c:i for i,c in enumerate(cells)};pl=[];cost=[];r=[];q=[]
    rng=np.random.default_rng(seed)
    for (x,y) in cells:
        for (a,b) in SH:
            for (w,h) in {(a,b),(b,a)}:
                cs=[(x+i,y+j) for i in range(w) for j in range(h)]
                if any(c not in ix for c in cs):continue
                if below is None:c0=1.0
                else:
                    u=[below[c] for c in cs if c in below];n=len(cs);us=set(u);wk=us&weak
                    if not u:c0=60
                    else:
                        c0=1.0-.3*min(len(set(u))-1,3)+(1.5 if len(u)==1 and n>2 else 0)+(1.5 if len(u)<n*.34 else 0)+(4 if wk and wk==us else -2 if wk else 0)
                c0+= .35 if (a,b)==(1,1) else .12 if a==1 else 0
                for c in cs:r.append(ix[c]);q.append(len(pl))
                pl.append((x,y,w,h));cost.append(c0+rng.uniform(0,noise))
    A=csr_matrix((np.ones(len(r)),(r,q)),shape=(len(cells),len(pl)))
    s=milp(np.array(cost),constraints=LinearConstraint(A,1,1),integrality=np.ones(len(pl)),bounds=Bounds(0,1),options=dict(time_limit=tl,mip_rel_gap=.02))
    return [pl[i] for i in np.where(s.x>.5)[0]]
