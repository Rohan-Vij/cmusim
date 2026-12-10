# Writes src/_pts.npy and prints a 1 m median-z grid around the footprint (world frame).
import json, numpy as np, sys
r=json.load(open('blender/reference/devonshire_1033/ref.json'))
P=np.array(r['points']).reshape(-1,3)
np.save('blender/reference/devonshire_1033/src/_pts.npy',P)
fp=np.array(r['footprint'][0])
print('fp', fp.min(0), fp.max(0))
x0,y0=154,130; x1,y1=181,156
m=(P[:,0]>x0)&(P[:,0]<x1)&(P[:,1]>y0)&(P[:,1]<y1)
Q=P[m]
print(len(Q))
stat=sys.argv[1] if len(sys.argv)>1 else 'med'
for y in np.arange(y1-1,y0-1,-1):
    row=''
    for x in np.arange(x0,x1):
        s=Q[(Q[:,0]>=x)&(Q[:,0]<x+1)&(Q[:,1]>=y)&(Q[:,1]<y+1)]
        if len(s)==0: row+='   . '
        else: row+='%5.1f'%({'med':np.median(s[:,2]),'max':s[:,2].max(),'min':s[:,2].min(),'n':len(s)}[stat])
    print('%5.0f'%y,row)
print('     '+''.join('%5d'%x for x in np.arange(x0,x1)))
