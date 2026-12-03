import numpy as np, json, math
A=np.load('blender/reference/mm_house_27591588/src/_uv.npy'); U,V,Z=A.T
d=json.load(open('blender/reference/mm_house_27591588/ref.json')); dem=d['dem']
TH=28.55; c,s=math.cos(math.radians(TH)),math.sin(math.radians(TH))
def G(u,v): return (u*c-v*s, u*s+v*c)
def demat(u,v):
    x,y=G(u,v); i=int((x-dem['x0'])/dem['cell']); j=int((y-dem['y0'])/dem['cell']); return dem['z'][j*dem['nx']+i]
print('v profile u 367-374: bin n p10 p50 p90')
m=(U>367)&(U<374)
for v in np.arange(-595,-563,0.25):
    k=m&(V>=v)&(V<v+0.25)
    if k.sum(): print('%7.2f %4d %6.2f %6.2f %6.2f'%(v,k.sum(),*np.percentile(Z[k],[10,50,90])))
print('ground samples')
for u in [362,364,365,370,376,377.5,380,382]:
    print(u,[round(demat(u,v),2) for v in [-596,-592,-588,-584,-580,-576,-572,-568,-564,-561]])
