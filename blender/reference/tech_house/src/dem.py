# Prints the bare-earth DEM (and optionally the DSM) sampled on grid G at 1 m: python .../dem.py [dem|dsm]
import json, math, sys, numpy as np
d = json.load(open('blender/reference/tech_house/ref.json'))
k = sys.argv[1] if len(sys.argv) > 1 else 'dem'
g = d[k]; Z = np.array(g['z']).reshape(g['ny'], g['nx'])
TH = 28.55; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def at(u, v):
    x, y = u * c - v * s, u * s + v * c
    i, j = int(round((x - g['x0']) / g['cell'])), int(round((y - g['y0']) / g['cell']))
    return Z[j, i] if 0 <= i < g['nx'] and 0 <= j < g['ny'] else np.nan
us = np.arange(388, 426, 1.0)
print('      ' + ''.join('%5d' % u for u in us))
for v in np.arange(-596, -626, -1.0):
    print('%6d' % v + ''.join('%5.1f' % at(u, v) for u in us))
