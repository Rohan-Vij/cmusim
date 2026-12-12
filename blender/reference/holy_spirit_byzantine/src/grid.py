"""lidar analysis helper (not a Blender script): python grid.py [th_deg] [cell]"""
import json, math, sys
import numpy as np
d = json.load(open('../ref.json'))
P = np.array(d['points']).reshape(-1, 3)
np.save('_pts.npy', P)
th = math.radians(float(sys.argv[1]) if len(sys.argv) > 1 else 35.2)
cell = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
C, S = math.cos(th), math.sin(th)
fp = np.array(d['footprint'][0])
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C
fu = fp[:, 0] * C + fp[:, 1] * S; fv = -fp[:, 0] * S + fp[:, 1] * C
print('footprint uv:'); print(np.round(np.c_[fu, fv], 2).tolist())
u0, u1, v0, v1 = fu.min() - 4, fu.max() + 4, fv.min() - 4, fv.max() + 4
nu, nv = int((u1 - u0) / cell) + 1, int((v1 - v0) / cell) + 1
G = np.full((nv, nu), np.nan)
iu = ((u - u0) / cell).astype(int); iv = ((v - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
for a, b, z in zip(iu[m], iv[m], P[m, 2]):
    if np.isnan(G[b, a]) or z > G[b, a]: G[b, a] = z
print('u0', round(u0, 2), 'v0', round(v0, 2), 'cell', cell)
print('     ' + ''.join(f'{int(u0 + i * cell) % 100:<5d}' if i % 5 == 0 else '' for i in range(nu)))
for b in range(nv - 1, -1, -1):
    row = ''.join(' .' if np.isnan(z) else f'{int(round(z)):2d}'[-2:] if z < 99 else '##' for z in G[b])
    print(f'{v0 + b * cell:6.1f} ' + ''.join(('  .' if np.isnan(z) else f'{z:3.0f}') for z in G[b]))
