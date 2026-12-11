import numpy as np, math, sys
TH = math.radians(float(sys.argv[1]) if len(sys.argv)>1 else 43.5)
P = np.load('_pts.npy')
C, S = math.cos(TH), math.sin(TH)
u = P[:,0]*C + P[:,1]*S; v = -P[:,0]*S + P[:,1]*C; z = P[:,2]
np.save('_uvz.npy', np.c_[u,v,z])
print('u', u.min(), u.max(), 'v', v.min(), v.max())
cell=0.5
u0,v0=u.min(),v.min()
nu=int((u.max()-u0)/cell)+1; nv=int((v.max()-v0)/cell)+1
img=np.full((nv,nu),np.nan)
iu=((u-u0)/cell).astype(int); iv=((v-v0)/cell).astype(int)
o=np.argsort(z)
img[iv[o],iu[o]]=z[o]
np.save('_rimg.npy',img); print(u0,v0,nu,nv)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig=plt.figure(figsize=(14,14)); plt.imshow(img,origin='lower',cmap='nipy_spectral',extent=[u0,u0+nu*cell,v0,v0+nv*cell],vmin=0,vmax=170)
plt.colorbar(); plt.grid(alpha=.3); plt.savefig('../renders/rimg.png',dpi=70)
