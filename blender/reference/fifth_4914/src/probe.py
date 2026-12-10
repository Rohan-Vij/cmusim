"""Dump REF lidar points to _pts.npy and print a 1 m median-z map around 4914 Fifth Ave (world frame)."""
import json, numpy as np
r=json.load(open('blender/reference/fifth_4914/ref.json'))
P=np.array(r['points']).reshape(-1,3)
np.save('blender/reference/fifth_4914/src/_pts.npy',P)
fp=np.array(r['footprint'][0]); print('fp', fp.min(0), fp.max(0))
x0,y0=146,226; x1,y1=186,250
Q=P[(P[:,0]>x0)&(P[:,0]<x1)&(P[:,1]>y0)&(P[:,1]<y1)]
print(len(Q))
for y in np.arange(y1-1,y0-1,-1):
    row=''
    for x in np.arange(x0,x1):
        s=Q[(Q[:,0]>=x)&(Q[:,0]<x+1)&(Q[:,1]>=y)&(Q[:,1]<y+1)]
        row+= '  . ' if len(s)==0 else '%4.0f'%np.median(s[:,2])
    print('%5.0f'%y,row)
print('     '+''.join('%4d'%x for x in np.arange(x0,x1)))
