# flatten LDraw parts to polygons in studs(x,y) / mm-like units, z up; cached fetch from the GitHub mirror
import subprocess,os,json,sys,numpy as np
R='https://raw.githubusercontent.com/gkjohnson/ldraw-parts-library/master/complete/ldraw/'
def get(n):
    n=n.replace('\\','/').lower();f='ld/'+n.replace('/','_')
    if not os.path.exists(f):
        for d in('parts/','p/'):
            r=subprocess.run(['curl','-sf','-m','30','-o',f,R+d+n])
            if r.returncode==0:break
        else:raise SystemExit('missing '+n)
    return open(f,errors='ignore').read()
def flat(n,M=np.eye(3),t=np.zeros(3)):
    out=[]
    for l in get(n).splitlines():
        w=l.split()
        if not w:continue
        if w[0]=='1':
            v=np.array(list(map(float,w[2:14])));out+=flat(' '.join(w[14:]),M@v[3:].reshape(3,3),M@v[:3]+t)
        elif w[0] in '34':
            k=int(w[0]);P=np.array(list(map(float,w[2:2+3*k]))).reshape(k,3);out.append((P@M.T+t).round(4).tolist())
    return out
if __name__=='__main__':
    D={}
    for n in sys.argv[1:]:
        p=flat(n+'.dat');A=np.concatenate([np.array(q) for q in p]);print(n,len(p),A.min(0),A.max(0));D[n]=p
        studs=[l for l in get(n+'.dat').splitlines() if 'stud' in l];print('\n'.join(studs))
    json.dump(D,open('parts.json','w'))
