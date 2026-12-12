import json, math, sys
import numpy as np
d = json.load(open('blender/reference/craig_hall/ref.json'))
P = np.array(d['points']).reshape(-1, 3)
fp = np.array(d['footprint'][0])
print('fp', fp)
e = fp[1]-fp[0]; th = math.atan2(e[1], e[0]); print('theta deg', math.degrees(th))
C, S = math.cos(th), math.sin(th)
u = P[:,0]*C + P[:,1]*S; v = -P[:,0]*S + P[:,1]*C
fu = fp[:,0]*C+fp[:,1]*S; fv = -fp[:,0]*S+fp[:,1]*C
print('fp u', fu, 'v', fv)
np.save('blender/reference/craig_hall/src/_pts.npy', np.c_[u, v, P[:,2]])
# grid of max z in 1m (u,v)
u0, u1, v0, v1 = fu.min()-6, fu.max()+6, fv.min()-6, fv.max()+6
nu, nv = int(u1-u0)+1, int(v1-v0)+1
G = np.full((nv, nu), np.nan)
iu = ((u-u0)).astype(int); iv = ((v-v0)).astype(int)
m = (iu>=0)&(iu<nu)&(iv>=0)&(iv<nv)
for a,b,z in zip(iv[m], iu[m], P[m,2]):
    if np.isnan(G[a,b]) or z > G[a,b]: G[a,b] = z
print('u0', u0, 'v0', v0)
for r in range(nv-1, -1, -1):
    print('%6.1f '%(v0+r) + ''.join(' .' if np.isnan(x) else '%2d'%min(99,int(round(x))) for x in G[r]))
