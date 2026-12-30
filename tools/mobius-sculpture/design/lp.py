import json,sys,time,numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from concurrent.futures import ProcessPoolExecutor
G=.328e-3*9.81
def load(n):
    B=json.load(open(n+'.json'))['B'];return B,{(b[0]+i,b[1]+j,b[2]):k for k,b in enumerate(B) for i in range(b[3]) for j in range(b[4])}
def solve(n,u=None,push=None,plate=False,props=(),tl=50):
    """min over force systems of the largest stud pull (N). push=(brick,newton down). plate: layer 1 gripped by a baseplate"""
    t0=time.time();B,ow=load(n);top=max(b[2] for b in B) if u is None else u
    ids=[k for k,b in enumerate(B) if b[2]<=top];m=len(ids);I=[];J=[];W=[];nv=1;cap=[];rhs=np.zeros(3*m)
    def F(b,x,y,v,s):I.extend((3*b,3*b+1,3*b+2));J.extend((v,v,v));W.extend((s,s*x,s*y))
    assert ids==list(range(m))
    pr={}
    for (x,y,z),b in ow.items():
        if z>top:continue
        q=-1 if z==0 else ow.get((x,y,z-1))
        if q is not None:pr.setdefault((b,q),[]).append((x,y))
    for k in ids:
        x,y,z,w,h=B[k];wt=w*h*G;rhs[3*k:3*k+3]=[wt,wt*(x+w/2),wt*(y+h/2)]
    if push:
        k,N=push;x,y,z,w,h=B[k];rhs[3*k:3*k+3]+=[N,N*(x+w/2),N*(y+h/2)]
    ten=[]
    for (b,q),cs in pr.items():
        X=[c[0] for c in cs];Y=[c[1] for c in cs]      # overlap of two rectangles is a rectangle
        for x in(min(X)+.1,max(X)+.9):
            for y in(min(Y)+.1,max(Y)+.9):
                F(b,x,y,nv,1)
                if q>=0:F(q,x,y,nv,-1)
                nv+=1
        if q>=0 or plate:
            for x,y in cs:
                F(b,x+.5,y+.5,nv,-1)
                if q>=0:F(q,x+.5,y+.5,nv,1)
                ten.append(nv);nv+=1
    for cells,k in props:
        if k<=top:
            for x,y in cells:
                if (x,y,k) in ow:F(ow[x,y,k],x+.5,y+.5,nv,1);nv+=1
    A=coo_matrix((W,(I,J)),shape=(3*m,nv)).tocsr()
    r=len(ten);U=coo_matrix((np.r_[np.ones(r),-np.ones(r)],(np.r_[range(r),range(r)],np.r_[ten,np.zeros(r,int)])),shape=(r,nv)).tocsr()
    c=np.zeros(nv);c[0]=1;c[ten]=1e-5
    import highspy
    from scipy.sparse import vstack
    M_=vstack([A,U]).tocsc();h=highspy.Highs();lpm=highspy.HighsLp();lpm.num_col_=nv;lpm.num_row_=M_.shape[0];lpm.col_cost_=c;lpm.col_lower_=np.zeros(nv);lpm.col_upper_=np.full(nv,highspy.kHighsInf)
    lpm.row_lower_=np.r_[rhs,np.full(r,-highspy.kHighsInf)];lpm.row_upper_=np.r_[rhs,np.zeros(r)]
    lpm.a_matrix_.format_=highspy.MatrixFormat.kColwise;lpm.a_matrix_.start_=M_.indptr;lpm.a_matrix_.index_=M_.indices;lpm.a_matrix_.value_=M_.data
    for k_,v_ in dict(output_flag=False,solver="ipm",run_crossover="off",time_limit=float(tl),ipm_optimality_tolerance=1e-4).items():h.setOptionValue(k_,v_)
    h.passModel(lpm);h.run();X_=np.array(h.getSolution().col_value)
    class s:x=X_ if len(X_) else None;message=str(h.getModelStatus())
    if s.x is not None:print('residual N',np.abs(A@s.x-rhs)[::3].max(),s.message,flush=True)
    if s.x is None:return n,u,push,'none: '+s.message[:60],round(time.time()-t0)
    T=s.x[ten];w=ten[int(T.argmax())];lay=[B[i//3][2] for i,j in zip(I,J) if j==w]
    return n,u,push,'max pull %.2f N'%s.x[0],'layers',lay,round(time.time()-t0)
if __name__=='__main__':
    from spr import tip
    n,u,F=sys.argv[1],None if sys.argv[2]=='-' else int(sys.argv[2]),float(sys.argv[3])
    pu=None
    if F:pu=(tip(n,u)[0],F)
    print(*solve(n,u,pu,tl=float(sys.argv[4])))
