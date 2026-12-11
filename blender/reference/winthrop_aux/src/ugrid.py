# Max-z grid of the raw lidar points in the building grid G (rotated TH deg CCW). Usage: ugrid.py [cell] [u0 u1 v0 v1]
import json, sys, math
import numpy as np
TH = float(4.5)
d = json.load(open('blender/reference/winthrop_aux/ref.json'))
p = np.array(d['points'], float).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = p[:, 0] * c + p[:, 1] * s; v = -p[:, 0] * s + p[:, 1] * c; z = p[:, 2]
cell = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
u0, u1, v0, v1 = (map(float, sys.argv[2:6]) if len(sys.argv) > 5 else (-176, -154, 58, 82))
fp = np.array(d['footprint'][0])
print('footprint in G:', [(round(x*c+y*s,2), round(-x*s+y*c,2)) for x, y in fp])
nu, nv = int((u1-u0)/cell), int((v1-v0)/cell)
G = np.full((nv, nu), np.nan)
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
iu = ((u[m]-u0)/cell).astype(int); iv = ((v[m]-v0)/cell).astype(int)
for a, b, zz in zip(iv, iu, z[m]):
    if np.isnan(G[a, b]) or zz > G[a, b]: G[a, b] = zz
print('cols u from', u0, 'step', cell)
print('      ' + ''.join(f'{u0+k*cell:6.1f}'[-5:] if k % 4 == 0 else '     ' for k in range(nu)))
for a in range(nv-1, -1, -1):
    print(f'{v0+a*cell:6.1f}' + ''.join('    .' if np.isnan(x) else f'{x:5.1f}' for x in G[a]))
