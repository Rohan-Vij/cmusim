import numpy as np
exec(open('blender/reference/devonshire_1019/src/fit.py').read().split("W=fit")[0])
W=(-147.821,1.0284);E=(181.261,-0.9887);WS=(-161.292,0.9861);WN=(201.610,-0.9994);RS=(-168.104,1.0105);RN=(202.779,-1.0184)
# roof surface model (max of planes within regions)
def roofz(uu,vv):
    zs=[]
    if 158.9<=uu<=167.5 and 173.9<=vv<=188.3: zs.append(min(W[0]+W[1]*uu,E[0]+E[1]*uu))
    if 163<=uu<=174.4 and 178.9<=vv<=186.6: zs.append(min(WS[0]+WS[1]*vv,WN[0]+WN[1]*vv))
    if 174.4<=uu<=180.1 and 178.9<=vv<=186.7: zs.append(min(RS[0]+RS[1]*vv,RN[0]+RN[1]*vv))
    return max(zs) if zs else None
c=0.5
for vv in np.arange(188.5,173.5,-c):
    row=''
    for uu in np.arange(158.5,180.5,c):
        m=box(uu,uu+c,vv,vv+c); rz=roofz(uu+c/2,vv+c/2)
        if m.sum()==0 or rz is None: row+='  . '; continue
        d=np.median(z[m])-rz
        row+='%4.1f'%d if abs(d)<9.95 else ' ###'
    print('%6.1f'%vv,row)
print('      '+''.join('%4d'%int(x) if x==int(x) else '    ' for x in np.arange(158.5,180.5,c)))
