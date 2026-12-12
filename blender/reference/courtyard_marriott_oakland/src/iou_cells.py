# Classify the verify IoU's lidar-only cells (DSM - DEM > 2.5 m within 6 m of the OSM outline, > 1 cell from the
# model). Model plan coverage is approximated from massing.py's outlines in grid G (union of the volumes' plans).
#   cd blender/reference/courtyard_marriott_oakland/src && python iou_cells.py
import json, math
from pathlib import Path
import numpy as np
r = json.load(open(Path(__file__).resolve().parents[1] / 'ref.json'))
dsm, dem = r['dsm'], r['dem']; nx, ny, cs = dsm['nx'], dsm['ny'], dsm['cell']
DS = np.array(dsm['z']).reshape(ny, nx); DE = np.array(dem['z']).reshape(ny, nx)
P = np.load(Path(__file__).with_name('_pts.npy'))
c, s = math.cos(math.radians(43.43)), math.sin(math.radians(43.43))
def to_g(x, y): dx, dy = x + 776, y - 132; return dx*c + dy*s, -dx*s + dy*c
RECTS = [(-16.85, 2.75, -58.25, 10.95), (2.35, 3.95, -58.25, -0.2), (2.35, 16.65, -57.75, -7.1), (6.8, 16.65, -7.1, -3.3),
         (-29.05, -19.3, -49.35, -9.8), (-34.2, -29.05, -35.0, -11.2), (-13.3, 1.8, 10.95, 18.25), (-14.3, -0.3, 18.2, 25.4),
         (-29.15, 29.35, 18.25, 45.9), (-33.2, 33.4, 13.4, 14.8)]
def in_model(x, y):
    u, v = to_g(x, y); return any(a <= u <= b and c0 <= v <= d for a, b, c0, d in RECTS)
from shapely.geometry import Polygon, Point
fp = Polygon(r['footprint'][0])
U = (P[:,0]+776)*c + (P[:,1]-132)*s; V = -(P[:,0]+776)*s + (P[:,1]-132)*c
cells = []
for j in range(ny):
    for i in range(nx):
        x, y = dsm['x0'] + i*cs, dsm['y0'] + j*cs
        if fp.distance(Point(x, y)) > 6.0: continue
        if DS[j, i] - DE[j, i] <= 2.5: continue
        near = any(in_model(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
        if not near: cells.append((x, y, DS[j, i], DE[j, i]))
print('lidar-only cells', len(cells))
# classify: tree = raw returns in the cell have large z spread (p90 - p10 > 1.5) or crown-like heights
from collections import Counter
cnt = Counter(); rows = []
for x, y, zd, zg in cells:
    m = (np.abs(P[:,0] - x) <= 0.5) & (np.abs(P[:,1] - y) <= 0.5)
    z = P[m, 2]; u, v = to_g(x, y)
    spread = (np.percentile(z, 90) - np.percentile(z, 10)) if len(z) > 3 else 0
    kind = 'tree' if spread > 1.0 or len(z) < 3 else 'flat'
    cnt[kind] += 1; rows.append((kind, round(u, 1), round(v, 1), round(zd, 1), round(zg, 1), len(z), round(spread, 2)))
print(cnt)
for row in rows:
    if row[0] == 'flat': print(row)
