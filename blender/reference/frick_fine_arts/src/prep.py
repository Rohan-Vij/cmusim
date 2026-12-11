# analysis helper: raw lidar -> plan frame (u along 59.4 deg ~NNE, v along 149.4 deg ~NW) -> src/_uvz.npy
import json, math, numpy as np
TH = math.radians(59.4); C, S = math.cos(TH), math.sin(TH)
d = json.load(open('ref.json'))
P = np.array(d['points']).reshape(-1, 3)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C
np.save('src/_uvz.npy', np.c_[u, v, P[:, 2]])
F = d['footprint'][0]
for x, y in F: print(f'({x * C + y * S:8.2f}, {-x * S + y * C:8.2f})')
print('u', u.min(), u.max(), 'v', v.min(), v.max())
