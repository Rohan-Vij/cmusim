"""0.5 m max-return map in the G frame: python map05.py u0 u1 v0 v1  (column header = |u| integer part)"""
import sys
from lidar_probe import *
u0, u1, v0, v1 = map(float, sys.argv[1:5])
us, vs, g = cellmax(u0, u1, v0, v1, 0.5)
print('       ' + ''.join(f'{int(abs(u)):3d}' if abs(u - round(u)) < 1e-6 else '  .' for u in us))
for k, v in enumerate(vs):
    print(f'{v:7.1f}' + ''.join('  .' if np.isnan(z) else f'{int(round(z)):3d}' for z in g[k]))
