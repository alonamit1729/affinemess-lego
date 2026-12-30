import jax,jax.numpy as jnp
jax.config.update("jax_enable_x64",True)
from fit5 import *
from functools import partial
def rot(v):
    a=jnp.sqrt((v*v).sum()+1e-18);k=v/a;K_=jnp.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return jnp.eye(3)+jnp.sin(a)*K_+(1-jnp.cos(a))*K_@K_
def prj(P,c,f):
    Q=P@rot(c[:3]).T+c[3:6];return jnp.stack([756+f*Q[...,0]/Q[...,2],1008+f*Q[...,1]/Q[...,2]],-1)
def unpj(x):return Fc@x[:nc].reshape(-1,3),Fw@x[nc:nc+nw].reshape(-1,3),x[nc+nw:nc+nw+30].reshape(5,6),jnp.exp(x[nc+nw+30:nc+nw+32])
def Dj(a):return (jnp.roll(a,-1,0)-jnp.roll(a,1,0))*N/4/np.pi
def nj(C,W):
    n=jnp.cross(Dj(C),W);return n/jnp.linalg.norm(n,axis=1)[:,None]
def resj(x,I,lam,wsil):
    only=None
    C,W,cam,F=unpj(x);E=jnp.concatenate([C+W,C-W]);r=[]
    f=[F[0]]+[F[1]]*4;p=[prj(E,cam[k],f[k]) for k in range(5)]
    for (k,Q,lo,hi),i in zip(K,I):
        e=(p[k][i%L]-Q)/SCL[k];tg=p[k][(i+1)%L]-p[k][(i-1)%L];tg=jax.lax.stop_gradient(tg/(jnp.linalg.norm(tg,axis=1)[:,None]+1e-6))
        al=(e*tg).sum(1);no=e[:,0]*tg[:,1]-e[:,1]*tg[:,0];r.append(jnp.concatenate([no,.15*al])*(20/len(Q))**.5*.5)
    S3=C[:,None]+W[:,None]*U[None,:,None]+(((Fw[:,:NB]@x[nc+nw+32:])[:,None]*nj(C,W))[:,None]*(1-U*U)[None,:,None] if len(x)>nc+nw+32 else 0);S=[prj(S3,cam[k],f[k]).reshape(-1,2) for k in range(5)]
    for k,a,s,q in SL:
        d=S[k][:,1-a][None]-q[:,1-a][:,None];v=(s*S[k][:,a][None]-d*d/8).max(1)+12;r.append(jnp.clip((v-s*q[:,a])/SCL[k],-1,1)*wsil)
    pc=jnp.concatenate([((cam-CAM0)[:,:3]*.02).ravel(),jnp.array([(jnp.log(F[0])-jnp.log(5500))/.4*.2,(jnp.log(F[1])-jnp.log(1450))/.06*.2])])
    r.append(pc)
    if len(x)>nc+nw+32:r.append(x[nc+nw+32:]*.3)
    if only is None:
        h=2.56;dC=Dj(C);sp=jnp.linalg.norm(dC,axis=1);T=dC/sp[:,None];dt=N**-.5
        We=jnp.concatenate([-W[-1:],W,-W[:1]]);ddC=(jnp.roll(C,-1,0)-2*C+jnp.roll(C,1,0))*(N/2/np.pi)**2;ddW=(We[2:]-2*W+We[:-2])*(N/2/np.pi)**2
        dd3=(jnp.roll(ddC,-1,0)-jnp.roll(ddC,1,0))*N/4/np.pi
        r+=[(jnp.linalg.norm(W,axis=1)/h-1)*dt*WC[0],(W*T).sum(1)/h*dt*WC[1],(sp/sp.mean()-1)*dt*WC[2],(jnp.minimum(S3[:,:,2],0)*dt*10).ravel(),jnp.array([S3[:,:,2].min()*3,(C[:,0].mean())*.3,C[:,1].mean()*.3-.45]),(ddC*dt*lam/12).ravel(),(ddW*dt*lam/12).ravel()]
    return jnp.concatenate(r)

F_=jax.jit(resj);J_=jax.jit(jax.jacfwd(resj))
def solve(x,I,lam,wsil,XS,nfev=6):
    I=tuple(jnp.array(i) for i in I)
    return least_squares(lambda x:np.array(F_(x,I,lam,wsil)),x,jac=lambda x:np.array(J_(x,I,lam,wsil)),max_nfev=nfev,x_scale=XS)
