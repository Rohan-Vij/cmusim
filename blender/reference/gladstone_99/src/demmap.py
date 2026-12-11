# Bare-earth DEM (Z) sampled in grid G at 1 m. uv run python demmap.py u0 u1 v0 v1 [step]
import sys, os, json, math, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(D, '..', 'ref.json'), encoding='utf-8'))
dem = r['dem']; DZ = np.array(dem['z'], dtype=float).reshape(dem['ny'], dem['nx'])
OX, OY, TH = 654.745, -379.095, 28.87
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def G(u, v): return OX + u * c - v * s, OY + u * s + v * c
def dz(x, y):
    i = min(max(int((x - dem['x0']) / dem['cell']), 0), dem['nx'] - 1); j = min(max(int((y - dem['y0']) / dem['cell']), 0), dem['ny'] - 1)
    return DZ[j, i]
a = list(map(float, sys.argv[1:5])); st = float(sys.argv[5]) if len(sys.argv) > 5 else 1
u0, u1, v0, v1 = a
us = np.arange(u0, u1, st)
print('  v.u ' + ' '.join(f'{u:5.1f}' for u in us))
for v in np.arange(v1 - st, v0 - 1e-6, -st):
    print(f'{v:5.1f} ' + ' '.join(f'{dz(*G(u, v)):5.1f}' for u in us))
