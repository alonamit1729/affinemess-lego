import sys,json
exec(open('units.py').read().replace("if __name__=='__main__'","if 0"))
sys.argv=['x','h7.json'];src=open('lp3.py').read();src=src[:src.index("c=sum(w*g")]
src=src.replace("def solve(extra=None,upto=999):\n    ids=[i for i,p in enumerate(B) if p['z']<=upto]","def solve(ids,extra=None,prop=()):\n    pass")
src=src.replace("    A=coo_matrix((V,(I,J))","    for i,cells_ in prop:\n        for x,y in cells_:con(None,i,x,y)\n    A=coo_matrix((V,(I,J))")
src=src.replace("time_limit=50","time_limit=40")
E_=E;exec(src)
PROP=[]
for i in main:
    if B[i]['z']==34 and not bel[i]:PROP.append((i,[tuple(c_) for c_ in B[i]['cells'] if 6<=c_[0]<=7]))
def job(a):
    k,pr,push=a;ids=[i for i in main if on[i]<=k];ex=None
    if push:
        t=[i for i in ids if B[i]['z']==k];far=max(t,key=lambda i:cg[i][0]) if push>0 else min(t,key=lambda i:cg[i][0]);ex=(far,abs(push))
    r=solve(ids,ex,PROP if pr else ());return a,r[1],r[2][:2] if r[1] is not None else None
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    J=[(k,0,0) for k in list(range(20,60,2))+list(range(39,58,2))+list(range(60,132,4))]+[(k,1,0) for k in range(39,60,3)]+[(k,1,3) for k in (41,46,54,58)]+[(k,0,3) for k in (41,46,54,58,66)]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(job,J):print(r,flush=True)
