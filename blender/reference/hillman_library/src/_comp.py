import math, numpy as np, sys
from scipy import ndimage
P=np.load('blender/reference/hillman_library/src/_pts.npy')
TH=math.radians(18.95); C,S=math.cos(TH),math.sin(TH)
u=P[:,0]*C+P[:,1]*S; v=-P[:,0]*S+P[:,1]*C; z=P[:,2]
U0,V0,cell=-830.0,-70.0,0.5; nu,nv=int(110/cell),int(100/cell)
iu=np.floor((u-U0)/cell).astype(int); iv=np.floor((v-V0)/cell).astype(int)
m=(iu>=0)&(iu<nu)&(iv>=0)&(iv<nv)
G=np.full((nv,nu),np.nan)
idx=iv[m]*nu+iu[m]; zz=z[m]
o=np.argsort(idx); idx=idx[o]; zz=zz[o]
b=np.r_[0,np.flatnonzero(np.diff(idx))+1,len(idx)]
for a,c in zip(b[:-1],b[1:]): G.flat[idx[a]]=np.median(zz[a:c])
np.save('blender/reference/hillman_library/src/_grid05.npy',G)
def comps(lo,hi,minc=4,label=''):
  M=(G>=lo)&(G<hi)
  L,n=ndimage.label(M)
  for k in range(1,n+1):
    ys,xs=np.nonzero(L==k)
    if len(ys)<minc: continue
    h=G[ys,xs]
    print(f'{label} n{len(ys):4d} u {U0+xs.min()*cell:7.1f}..{U0+(xs.max()+1)*cell:7.1f} v {V0+ys.min()*cell:6.1f}..{V0+(ys.max()+1)*cell:6.1f} z med {np.median(h):5.2f} p90 {np.percentile(h,90):5.2f}')
comps(27.5,29.4,6,'R')
comps(30.6,40,3,'X')
comps(29.4,30.6,20,'#')
comps(20,25.2,6,'L')
comps(7,20,6,'+')
