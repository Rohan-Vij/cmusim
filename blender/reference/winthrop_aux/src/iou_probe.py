# Classify the verify "lidar-only" cells (DSM-DEM > 2.5 within 6 m of the OSM outline, > 1 cell from the model):
# inside a neighbouring OSM building, or not (trees). Model plan = massing.py PLAN.
import json, math
import numpy as np
from shapely.geometry import Polygon, Point
TH = 4.5; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
G = lambda u, v: (u * c - v * s, u * s + v * c)
WW, WN, WE = -165.40, 90.00, -153.65
vd = lambda u: 80.90 + 0.59 * (u - WE)
plan = Polygon([G(WW, vd(WW)), G(WE, vd(WE)), G(WE, WN), G(WW, WN)])
d = json.load(open('blender/reference/winthrop_aux/ref.json'))
fp = Polygon(d['footprint'][0])
nbs = [(n['id'], Polygon(n['outer'])) for n in d['neighbors']]
dsm, dem = d['dsm'], d['dem']; nx, ny = dsm['nx'], dsm['ny']
cov_m, cov_l, info = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm['x0'] + i, dsm['y0'] + j
        p = Point(x, y)
        if not fp.contains(p) and fp.exterior.distance(p) >= 6: continue
        h = dsm['z'][j*nx+i] - dem['z'][j*nx+i]
        if plan.contains(p): cov_m.add((i, j))
        if h > 2.5: cov_l.add((i, j)); info[(i, j)] = (x, y, h)
dil = {(i+a, j+b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cov_l - dil)
cnt = {}
for k in only:
    x, y, h = info[k]
    who = next((nid for nid, P in nbs if P.buffer(1.0).contains(Point(x, y))), 'tree/other')
    cnt.setdefault(who, []).append((x, y, round(h, 1)))
U = len(cov_m | cov_l)
print('union', U, 'only_lidar', len(only), 'only_model', len(cov_m - {(i+a, j+b) for i, j in cov_l for a in (-1,0,1) for b in (-1,0,1)}))
for k, v in cnt.items():
    print(k, len(v), v[:12])
print('iou_tol if neighbours excluded:', 1 - len(cnt.get('tree/other', [])) / U)
print('tree/other cells within 2.5 m of the model plan:')
for x, y, h in cnt.get('tree/other', []):
    dd = plan.exterior.distance(Point(x, y))
    if dd < 2.5: print(f'  ({x},{y}) h {h} d {dd:.1f}')
