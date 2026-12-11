# analysis helper: DEM (bare earth) sampled on a plan-frame grid: u0 u1 v0 v1 step
import numpy as np, json, sys, math
d = json.load(open('ref.json')); dem = d['dem']
TH = math.radians(59.4); C, S = math.cos(TH), math.sin(TH)
Z = np.array(dem['z']).reshape(dem['ny'], dem['nx'])
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
us = np.arange(u0, u1, st); vs = np.arange(v0, v1, st)
print('       ' + ''.join(f'{u:6.1f}'[-5:].rjust(5) for u in us))
for v in vs[::-1]:
    row = []
    for u in us:
        x, y = u * C - v * S, u * S + v * C
        i, j = int(round((x - dem['x0']) / dem['cell'])), int(round((y - dem['y0']) / dem['cell']))
        row.append(f'{Z[j, i]:5.1f}' if 0 <= i < dem['nx'] and 0 <= j < dem['ny'] else '    .')
    print(f'{v:6.1f} ' + ''.join(row))
