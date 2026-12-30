"""build order of trunk and branches: on[i] = layer step at which part i joins; units = pre-assembled groups lowered on in that step"""
import io,contextlib,json
with contextlib.redirect_stdout(io.StringIO()):exec(open('order.py').read())
units=[];prev=set()
for k in range(Z+1):
    new={i for i in main if on[i]==k};L=set(new)
    while L:
        q=[L.pop()];co=[q[0]]
        while q:
            a=q.pop()
            for b in bel[a]+ab[a]:
                if b in L:L.discard(b);q.append(b);co.append(b)
        late=[i for i in co if B[i]['z']<k]
        if late:
            s=set(co);dn=[(b,a) for a in co for b in bel[a] if b in prev];upw=[(a,b) for a in co for b in ab[a] if b in prev]
            colp={}
            for i in prev:
                for c_ in B[i]['cells']:colp[tuple(c_)]=max(colp.get(tuple(c_),-1),B[i]['z']+B[i]['H'])
            blk=sum(colp.get(tuple(c_),-1)>B[i]['z'] for i in co for c_ in B[i]['cells'])
            units.append(dict(k=k,late=len(late),n=len(co),dn=len(dn),up=len(upw),blocked=blk,parts=co,zmin=min(B[i]['z'] for i in co)))
    prev|=new
if __name__=='__main__':
    for u in units:print({a:b for a,b in u.items() if a!='parts'})
