import json, numpy as np, sys
r=json.load(open('blender/reference/devonshire_1019/ref.json'))
P=np.array(r['points']).reshape(-1,3)
np.save('blender/reference/devonshire_1019/src/_pts.npy',P)
fp=np.array(r['footprint'][0])
print('fp', fp.min(0), fp.max(0))
x0,y0=150,172; x1,y1=182,196
m=(P[:,0]>x0)&(P[:,0]<x1)&(P[:,1]>y0)&(P[:,1]<y1)
Q=P[m]
print(len(Q))
# grid 1m max-z map
for y in np.arange(y1-1,y0-1,-1):
    row=''
    for x in np.arange(x0,x1):
        s=Q[(Q[:,0]>=x)&(Q[:,0]<x+1)&(Q[:,1]>=y)&(Q[:,1]<y+1)]
        row+= '  . ' if len(s)==0 else '%4.0f'%(np.median(s[:,2])*1)
    print('%5.0f'%y,row)
print('     '+''.join('%4d'%x for x in np.arange(x0,x1)))
