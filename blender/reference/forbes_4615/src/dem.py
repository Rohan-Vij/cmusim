# Print the DEM / DSM of ref.json sampled in grid G (u east, v north) for the ground and terrace levels.
import json, math, numpy as np
r = json.load(open('../ref.json'))
OX, OY = -212.136, -45.869
c, s = math.cos(math.radians(1.87)), math.sin(math.radians(1.87))
for key in ('dem', 'dsm'):
    d = r[key]; Z = np.array(d['z']).reshape(d['ny'], d['nx'])
    def at(u, v):
        x = OX + u * c - v * s; y = OY + u * s + v * c
        i = int((x - d['x0']) / d['cell']); j = int((y - d['y0']) / d['cell']); return Z[j, i]
    print(key)
    print('  v / u ' + ' '.join('%5d' % u for u in range(-8, 40, 2)))
    for v in [40, 37, 35, 33, 32, 31, 30, 28, 25, 20, 15, 10, 5, 2, 1, 0, -1, -2, -3, -4, -5, -6, -8, -10, -13, -16]:
        print('%6.1f ' % v + ' '.join('%5.2f' % at(u + 0.5, v + 0.5) for u in range(-8, 40, 2)))
