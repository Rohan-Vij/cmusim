# Classify the lidar-only cells of the verify IoU (cells with DSM - DEM > 2.5 m within 6 m of the OSM outline that
# are more than one cell from the model's coverage) against OSM neighbours and the raw returns.
#   cd blender/reference/beeler_5111/src && python prof.py && python iou_cells.py
# Model plan coverage = massing.py's roof outlines in grid G (main roof eave-to-eave / hip-to-rake, the wider front
# half's roof, the bay roof), which is what the vertical rays of verify_against_lidar.py hit.
import json
import math

import numpy as np

r = json.load(open('../ref.json'))
dsm, dem = r['dsm'], r['dem']
nx, ny, cs = dsm['nx'], dsm['ny'], dsm['cell']
DS = np.array(dsm['z']).reshape(ny, nx)
DE = np.array(dem['z']).reshape(ny, nx)
P = np.array(r['points']).reshape(-1, 3)
OX, OY, TH = 597.25, -79.822, math.radians(30.5)
c, s = math.cos(TH), math.sin(TH)


def to_g(x, y):
    dx, dy = x - OX, y - OY
    return dx * c + dy * s, -dx * s + dy * c


MODEL = [(-4.05, 4.18, -3.88, 4.45), (-6.15, -4.05, -3.88, 0.82), (-0.10, 4.14, -4.02, -3.84)]


def in_model(x, y):
    u, v = to_g(x, y)
    return any(a <= u <= b and c0 <= v <= d for a, b, c0, d in MODEL)


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def seg_d(x, y, ring):
    best = 1e9
    for i in range(len(ring)):
        ax, ay = ring[i]
        bx, by = ring[(i + 1) % len(ring)]
        vx, vy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / max(vx * vx + vy * vy, 1e-9)))
        best = min(best, math.hypot(ax + vx * t - x, ay + vy * t - y))
    return best


fp = r['footprint'][0]
nb = [(n['id'], n['outer']) for n in r['neighbors']]
cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm['x0'] + i * cs, dsm['y0'] + j * cs
        if not pip(x, y, fp) and seg_d(x, y, fp) >= 6.0:
            continue
        if in_model(x, y):
            cov_m.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5:
            cov_l.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil)
cats = {}
for i, j in only_l:
    x, y = dsm['x0'] + i * cs, dsm['y0'] + j * cs
    u, v = to_g(x, y)
    hit = [nid for nid, ring in nb if pip(x, y, ring) or seg_d(x, y, ring) < 1.0]
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[k, 2]
    g = DE[j, i]
    if hit:
        key = 'neighbour ' + hit[0]
    elif len(z) == 0:
        key = 'DSM-only (no returns in cell)'
    elif np.percentile(z, 90) - np.percentile(z, 10) > 1.0 or z.max() - g > 7.0:
        key = 'tree crown (multi-return spread > 1 m or > 7 m)'
    else:
        key = 'low smooth (shrub / hedge / fence / parked car)'
    side = ('front' if v < -4 else 'rear' if v > 4.5 else 'mid') + '-' + ('SW' if u < -6 else 'NE' if u > 4.2 else 'C')
    cats.setdefault(key, []).append((round(x, 1), round(y, 1), side, round(float(DS[j, i] - g), 1), int(len(z)),
                                     round(float(np.percentile(z, 90) - np.percentile(z, 10)), 1) if len(z) else None))
print('lidar-only cells', len(only_l), '| model cells', len(cov_m), '| lidar cells', len(cov_l))
print('model-only cells', len(cov_m - {(i + a, j + b) for i, j in cov_l for a in (-1, 0, 1) for b in (-1, 0, 1)}))
for k, v in sorted(cats.items(), key=lambda kv: -len(kv[1])):
    sides = {}
    for t in v:
        sides[t[2]] = sides.get(t[2], 0) + 1
    print(f'{len(v):4d}  {k}  {sides}')
    for t in v:
        print('       ', t)
