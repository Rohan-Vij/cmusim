# print DSM-DEM (height above ground) on a grid-G raster: dsm_grid.py u0 u1 v0 v1 step
import sys, math, json, numpy as np
r = json.load(open('../ref.json')); c, s = math.cos(math.radians(43.43)), math.sin(math.radians(43.43))
def grid(k):
    d = r[k]; return d, np.array(d['z']).reshape(d['ny'], d['nx'])
(E, ez), (D, dz) = grid('dem'), grid('dsm')
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
us = np.arange(u0, u1 + 1e-9, st)
print('v\\u  ' + ' '.join('%5.0f' % u for u in us))
for v in np.arange(v1, v0 - 1e-9, -st):
    row = []
    for u in us:
        x, y = -776 + u*c - v*s, 132 + u*s + v*c
        i, j = int(round((x - E['x0'])/E['cell'])), int(round((y - E['y0'])/E['cell']))
        row.append('%5.1f' % dz[j, i])
    print('%5.1f ' % v + ' '.join(row))
