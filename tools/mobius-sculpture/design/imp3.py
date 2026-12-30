"""as imp2.py, with the temporary props standing from layers 13 and 16 on, and a 4 N press on each end of the band"""
import imp2,sys
src=open('imp2.py').read()
src=src.replace("STATES=[(None,0),(13,4),(18,4),(28,4)]","STATES=[(None,0),(12,(43,53)),(15,(71,49)),(16,(50,53)),(17,(52,54)),(17,(61,53))]\nPR=[(13,([(31+i,52+j) for i in range(4) for j in range(2)],11)),(16,([(40+i,53+j) for i in range(2) for j in range(4)],14))]")
src=src.replace("if F:k,xy=tipb(B,u);pu=(k,F,xy)","""if u is not None:
            if F:k=min((abs(b[0]+b[3]/2-F[0])+abs(b[1]+b[4]/2-F[1]),k) for k,b in enumerate(B) if b[2]==u)[1];xy=(B[k][0]+B[k][3]/2,B[k][1]+B[k][4]/2)
            else:k,xy=tipb(B,u)
            pu=(k,4,xy)""").replace("data=(B,ow))","data=(B,ow),props=[p for t,p in PR if u is not None and u>=t])")
exec(compile(src,'imp3','exec'))
