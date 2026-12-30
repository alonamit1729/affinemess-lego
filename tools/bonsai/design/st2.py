import sys
sys.path.insert(0,'/home/user/affinemess-lego/tools/bonsai')
src=open('stage.py').read();src=src[:src.index("PROP=[]")]
exec(src)
import plan
def job(k):
    ids=[i for p in plan.pages if (p['t']=='leaves' and any(q['t']=='layer' and q['k']==k for q in plan.pages[plan.pages.index(p):])) or (p['t']!='leaves' and p['k']<=k) for i in p['ids']+p.get('up',[])]
    ids=sorted(set(ids));r=solve(ids,None,());return k,len(ids),r[1]
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job,[56,60,66,72,79,84,90,95,103,114,122,130]):print(r,flush=True)
