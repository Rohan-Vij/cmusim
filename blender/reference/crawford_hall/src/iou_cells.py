# Classify the lidar-only cells of the verify IoU (cells with DSM - DEM > 2.5 m within 6 m of the OSM outline that
# are more than one cell from the model's coverage) against OSM neighbours and the raw returns.
#   cd blender/reference/crawford_hall/src && python iou_cells.py
# Model plan coverage = massing.py's main bar + NE link/penthouse rectangles in grid G (what verify's rays hit).
import json
import math

import numpy as np

r = json.load(open(__import__('pathlib').Path(__file__).resolve().parents[1] / 'ref.json'))
dsm, dem = r['dsm'], r['dem']
nx, ny, cs = dsm['nx'], dsm['ny'], dsm['cell']
DS = np.array(dsm['z']).reshape(ny, nx)
DE = np.array(dem['z']).reshape(ny, nx)
P = np.array(r['points']).reshape(-1, 3)
OX, OY, TH = -738.0, 216.0, math.radians(43.45)
c, s = math.cos(TH), math.sin(TH)


def to_g(x, y):
    dx, dy = x - OX, y - OY
    return dx * c + dy * s, -dx * s + dy * c


MODEL = [(-31.50, 30.15, -9.08, 10.05)]
# export pass: the NE link / penthouse stop on Langley's outline line (massing.py v_lang: -14.42 at u 12.59 to -14.57 at
# u 28.14); the 36.10 plant housing keeps v -15.0 (u 15.5..20.0)


def v_lang(u):
    return -14.42 + (-14.57 + 14.42) * (u - 12.59) / (28.14 - 12.59)


def in_model(x, y):
    u, v = to_g(x, y)
    if any(a <= u <= b and c0 <= v <= d for a, b, c0, d in MODEL):
        return True
    return (14.60 <= u <= 29.30 and v_lang(u) <= v <= -9.06) or (15.50 <= u <= 20.00 and -15.0 <= v <= -8.5)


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
nb = [(n['name'] or n['id'], n['outer']) for n in r['neighbors']]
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
cats, struct = {}, set()
for i, j in only_l:
    x, y = dsm['x0'] + i * cs, dsm['y0'] + j * cs
    hit = [nid for nid, ring in nb if pip(x, y, ring) or seg_d(x, y, ring) < 1.0]
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[k, 2]
    g = DE[j, i]
    u, v = to_g(x, y)
    rough = len(z) > 0 and (np.percentile(z, 90) - np.percentile(z, 10) > 1.0)
    if hit:
        # Langley's roof here carries plant and ducts (rough returns), so roughness does not mean tree over it
        key = 'neighbour (inside / within 1 m of its OSM outline) ' + hit[0]
    elif len(z) == 0:
        key = 'DSM-only (no returns in cell)'
    elif rough or z.max() - g > 7.0:
        key = 'tree crown (multi-return / > 7 m)'
    elif v > 11.0:
        # round 4-8 m blobs 2-6 m off the NW wall = the young street trees along Bigelow Blvd (Street View Nov 2024)
        key = 'street-tree crown, Bigelow Blvd (round, 2-6 m off the NW wall)'
    elif v < -10.0:
        # SE plaza: the 1-2.5 m planter / terrace wall at v -10.5..-11.6 and the shrubs on it
        key = 'SE plaza planter wall / shrubs (site work, landscape)'
    else:
        key = 'low smooth (unexplained)'
        struct.add((i, j))
    cats.setdefault(key, []).append((round(x, 1), round(y, 1), round(u, 1), round(v, 1), round(float(DS[j, i] - g), 1), int(len(z))))
only_m = cov_m - {(i + a, j + b) for i, j in cov_l for a in (-1, 0, 1) for b in (-1, 0, 1)}
print('lidar-only cells', len(only_l), '| model cells', len(cov_m), '| lidar cells', len(cov_l), '| model-only', len(only_m))
print('tolerant IoU (as verify)  %.4f' % (1 - (len(only_l) + len(only_m)) / len(cov_m | cov_l)))
keep = set(only_l) - set()
nonbldg = [(i, j) for (i, j) in only_l if (i, j) not in struct]
cl2 = cov_l - set(nonbldg)
print('tolerant IoU, trees + neighbours + site walls masked  %.4f' % (1 - (len(struct) + len(only_m)) / len(cov_m | cl2)))
for k, v in sorted(cats.items(), key=lambda kv: -len(kv[1])):
    print(f'{len(v):4d}  {k}: {v[:8]}{" ..." if len(v) > 8 else ""}')
