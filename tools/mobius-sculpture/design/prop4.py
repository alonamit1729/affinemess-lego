from prop3 import *
def tipL(u):
    b=max((b for b in D['B'] if b[2]==u and tuple(b) not in H and b[0]+b[3]<=(56 if u<18 else 52) and b[1]>=46),key=lambda b:b[0]+b[3]);return (b[0]+b[3]/2,b[1]+b[4]/2)
def f(a):
    nm,ps,u=a;p=[q for c in ps for q in prop((0,)+c)];return nm,u,state(u,tipL(u),5,p)
A=(11,31,52,4,2);A2=(12,34,53,4,2);C1=(13,37,53,4,2);C2=(14,40,53,2,4);C3=(15,41,53,4,2)
if __name__=='__main__':
    J=[('none',(),u) for u in(10,12,14)]+[('A',(A,),u) for u in(13,14,15,16)]+[('A2',(A2,),u) for u in(14,15,16)]+[('C1',(C1,),u) for u in(15,16,17)]+[('A+C2',(A,C2),u) for u in(16,17)]+[('C3',(C3,),u) for u in(17,)]
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(f,J):print(*r,flush=True)
