"""lidar analysis helper (not a Blender script): python grid.py th_deg cell [u0 u1 v0 v1] [zmin]
max-z grid in the (u, v) frame rotated th_deg CCW from east."""
import json, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
if not (HERE / '_pts.npy').exists():
    d = json.load(open(HERE.parent / 'ref.json'))
    np.save(HERE / '_pts.npy', np.array(d['points']).reshape(-1, 3))
    json.dump(d['footprint'], open(HERE / '_fp.json', 'w'))
P = np.load(HERE / '_pts.npy')
fp = np.array(json.load(open(HERE / '_fp.json'))[0])
a = sys.argv[1:]
th = math.radians(float(a[0])); cell = float(a[1])
C, S = math.cos(th), math.sin(th)
u = P[:, 0] * C + P[:, 1] * S; v = -P[:, 0] * S + P[:, 1] * C
fu = fp[:, 0] * C + fp[:, 1] * S; fv = -fp[:, 0] * S + fp[:, 1] * C
print('footprint uv:', np.round(np.c_[fu, fv], 2).tolist())
if len(a) >= 6:
    u0, u1, v0, v1 = map(float, a[2:6])
else:
    u0, u1, v0, v1 = fu.min() - 4, fu.max() + 4, fv.min() - 4, fv.max() + 4
zmin = float(a[6]) if len(a) > 6 else -1e9
nu, nv = int((u1 - u0) / cell) + 1, int((v1 - v0) / cell) + 1
G = np.full((nv, nu), np.nan)
iu = np.floor((u - u0) / cell).astype(int); iv = np.floor((v - v0) / cell).astype(int)
m = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv) & (P[:, 2] > zmin)
for p, q, z in zip(iu[m], iv[m], P[m, 2]):
    if np.isnan(G[q, p]) or z > G[q, p]: G[q, p] = z
print('u0', round(u0, 2), 'v0', round(v0, 2), 'cell', cell)
print('       ' + ''.join(f'{u0 + i * cell:<6.1f}' if i % 2 == 0 else '      '[:0] + '' for i in range(nu))[:0])
hdr = ''.join((f'{(u0 + i * cell):.0f}'[-3:]).rjust(3) if i % 4 == 0 else '   ' for i in range(nu))
print('       ' + hdr)
for b in range(nv - 1, -1, -1):
    print(f'{v0 + b * cell:6.1f} ' + ''.join(('  .' if np.isnan(z) else f'{z:3.0f}') for z in G[b]))
