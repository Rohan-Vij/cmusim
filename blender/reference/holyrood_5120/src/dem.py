import json, math, sys
import numpy as np
r = json.load(open('../ref.json'))
d = r['dem']; E = np.array(d['z']).reshape(d['ny'], d['nx'])
TH, OX, OY = -13.2, 562.0, 40.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def dem(u, v):
    x, y = OX + u * c - v * s, OY + u * s + v * c
    return E[int(round(y - d['y0'])), int(round(x - d['x0']))]
u0, u1, v0, v1, st = [float(a) for a in sys.argv[1:6]]
print('      ' + ''.join('%6.0f' % a for a in np.arange(u0, u1, st)))
for vv in np.arange(v1, v0 - 1e-9, -st):
    print('%5.1f ' % vv + ''.join('%6.2f' % dem(uu, vv) for uu in np.arange(u0, u1, st)))
