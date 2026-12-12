"""List lidar-only cells as the verify script sees them (dsm-dem > 2.5 within 6 m of the OSM outline, more than one
cell from model coverage).  Model coverage = union of the massing plan rectangles (u, v) below.  python lidar_only.py"""
import json, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
d = json.load(open(HERE.parent / 'ref.json'))
th = math.radians(24); C, S = math.cos(th), math.sin(th)
RECTS = [(-296.6, -283.9, 395.8, 415.4), (-299.15, -296.4, 401.3, 405.9), (-296.3, -284.0, 388.6, 396.0),
         (-296.3, -277.8, 383.7, 390.7), (-296.3, -294.0, 380.3, 383.9), (-294.2, -285.8, 374.4, 384.6),
         (-292.1, -287.9, 373.4, 374.6), (-294.5, -293.0, 374.8, 376.3)]
dsm, dem = d['dsm'], d['dem']; nx, ny = dsm['nx'], dsm['ny']
Z = np.array(dsm['z']).reshape(ny, nx); G = np.array(dem['z']).reshape(ny, nx)
fp = np.array(d['footprint'][0]); 
def pip(x, y):
    n = len(fp); c = False
    for k in range(n):
        (x1, y1), (x2, y2) = fp[k], fp[(k + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c
def segd(p, a, b):
    ab = b - a; t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-9), 0, 1); return np.linalg.norm(a + ab * t - p)
cm, cl = set(), set(); info = {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm['x0'] + i, dsm['y0'] + j; p = np.array([x, y])
        inside = pip(x, y)
        if not inside and min(segd(p, fp[k], fp[(k + 1) % len(fp)]) for k in range(len(fp))) >= 6: continue
        u, v = x * C + y * S, -x * S + y * C
        if any(a <= u <= b and c <= v <= e for a, b, c, e in RECTS): cm.add((i, j))
        if Z[j, i] - G[j, i] > 2.5: cl.add((i, j)); info[(i, j)] = (round(u, 1), round(v, 1), round(Z[j, i], 1), round(Z[j, i] - G[j, i], 1), inside)
dil = {(i + a, j + b) for i, j in cm for a in (-1, 0, 1) for b in (-1, 0, 1)}
lo = sorted(cl - dil, key=lambda k: (info[k][1], info[k][0]))
print(len(lo), 'lidar-only;', len(cm | cl), 'union')
for k in lo: print(info[k])
