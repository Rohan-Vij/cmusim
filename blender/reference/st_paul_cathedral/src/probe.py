"""Lidar probe for St Paul Cathedral (plan frame: u along the facade, ~east; v along the nave, ~north)."""
import json, math, sys
import numpy as np
P = np.load('src/_pts.npy')
d = json.load(open('ref.json'))
TH = math.radians(float(sys.argv[1]) if len(sys.argv) > 1 else 5.4)
C, S = math.cos(TH), math.sin(TH)
u = P[:, 0] * C + P[:, 1] * S
v = -P[:, 0] * S + P[:, 1] * C
fp = np.array(d['footprint'][0])
fu = fp[:, 0] * C + fp[:, 1] * S; fv = -fp[:, 0] * S + fp[:, 1] * C
print('footprint uv:'); [print(f'  {a:8.2f} {b:8.2f}') for a, b in zip(fu, fv)]
np.save('src/_uvz.npy', np.c_[u, v, P[:, 2]])
top = np.argsort(-P[:, 2])[:30]
print('highest points uvz:'); [print(f'  {u[i]:8.2f} {v[i]:8.2f} {P[i,2]:6.2f}  xy {P[i,0]:.2f} {P[i,1]:.2f}') for i in top[:15]]
