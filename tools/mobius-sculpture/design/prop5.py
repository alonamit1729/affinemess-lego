from prop4 import *
if __name__=='__main__':
    X=[(14,40,53,2,4),(14,36,56,4,2),(14,38,54,4,2),(13,37,53,4,2),(13,37,53,2,4)]
    J=[(str(c),(A,c),u) for c in X if min(lo.get((c[1]+i,c[2]+j),99) for i in range(c[3]) for j in range(c[4]))==c[0] for u in(16,17)]+[('A,C2 18',(A,C2),18),('A,C2 19',(A,C2),19)]
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(f,J):print(*r,flush=True)
