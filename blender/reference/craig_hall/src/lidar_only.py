"""Classify the verify 'lidar only' cells (DSM structure within 6 m of the outline that the model does not cover)."""
import json, math
import numpy as np


class P:
    def __init__(self, ring): self.r = [tuple(q) for q in ring]
    def contains_point(self, pt):
        x, y = pt; r = self.r; ins = False
        for k in range(len(r)):
            (x1, y1), (x2, y2) = r[k], r[(k + 1) % len(r)]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
        return ins
d = json.load(open('blender/reference/craig_hall/ref.json'))
dsm, dem = d['dsm'], d['dem']
nx, ny = dsm['nx'], dsm['ny']
DS = np.array(dsm['z']).reshape(ny, nx); DE = np.array(dem['z']).reshape(ny, nx)
fp = np.array(d['footprint'][0])
th = math.radians(6.2249); C, S = math.cos(th), math.sin(th)
WALL = (-316.10, -281.65, 144.20, 174.75)
def uv(x, y): return x * C + y * S, -x * S + y * C
fpath = P(fp)
def segd(p, a, b):
    ab = b - a; t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0, 1); return np.linalg.norm(a + ab * t - p)
nbs = [(n['id'], P(np.array(n['outer'])), n['top']) for n in d['neighbors']]
cov_m = set(); cov_l = set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm['x0'] + i, dsm['y0'] + j
        p = np.array([x, y])
        inside = fpath.contains_point(p)
        if not inside and min(segd(p, fp[k], fp[(k + 1) % 4]) for k in range(4)) >= 6: continue
        u, v = uv(x, y)
        if WALL[0] <= u <= WALL[1] and WALL[2] <= v <= WALL[3]: cov_m.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5: cov_l.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cov_l - dil)
A = np.load('blender/reference/craig_hall/src/_pts.npy')
from collections import Counter
cls = Counter(); rows = []
for i, j in only:
    x, y = dsm['x0'] + i, dsm['y0'] + j
    nb = [n for n, pp, t in nbs if pp.contains_point((x, y))]
    u, v = uv(x, y)
    m = (np.abs(A[:, 0] - u) < 0.7) & (np.abs(A[:, 1] - v) < 0.7)
    zs = A[m, 2]
    spread = float(zs.max() - zs.min()) if len(zs) > 1 else 0.0
    side = 'S' if v < WALL[2] else 'N' if v > WALL[3] else 'W' if u < WALL[0] else 'E'
    k = (side, nb[0] if nb else ('tree?' if spread > 1.0 else 'flat-other'))
    cls[k] += 1
    rows.append((round(x), round(y), round(u, 1), round(v, 1), side, nb[0] if nb else '-', round(DS[j, i] - DE[j, i], 1), round(spread, 1), len(zs)))
print('total', len(only), 'union', len(cov_m | cov_l))
for k, c in cls.most_common(): print(k, c)
json.dump(rows, open('blender/reference/craig_hall/src/_lidar_only.json', 'w'))
for r in rows:
    if r[5] == '-' and r[7] <= 1.0: print('flat non-neighbour', r)
