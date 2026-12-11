"""Classify the verify's lidar-only cells (src/_lidar_only.txt from src/lidar_only.py) with the raw points:
  neighbour = inside a neighbouring OSM outline (+1.5 m) or on the flat 6.5-8.0 m roof plateau N of the pair;
  tree      = multi-return column (point z spread > 1.0 m in the cell) or DSM above the W ridge (11.0) off the outline;
  dsm_only  = <= 1 raw return in the cell (DSM edge smear / interpolation, no structure seen);
  yard_veg  = front yard between the sidewalk and the porch fronts (v < 66.5): shrubs, the red maple and the
              Japanese maple (Street View Nov 2024);
  other     = everything else (listed).  Prints the tree+neighbour-masked tolerant IoU."""
import json, math, sys
import numpy as np
sys.path.insert(0, 'blender/reference/filmore_4631_4633/src')
from grid import u, v, z, TH, D
r = json.load(open(D + '/ref.json'))
lines = open(D + '/src/_lidar_only.txt').read().split('\n')
hdr = lines[0].split()
union, model_only = int(hdr[3]), int(hdr[5])
cells = [l.split()[1:] for l in lines[1:] if l.startswith('LO')]


def in_ring(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def near_ring(x, y, ring, d):
    if in_ring(x, y, ring): return True
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
        if math.hypot(ax + dx * t - x, ay + dy * t - y) < d: return True
    return False


out = {'neighbour': [], 'tree': [], 'dsm_only': [], 'yard_veg': [], 'other': []}
for cu, cv, dsmz, hgt, inside in cells:
    cu, cv, dsmz, hgt = float(cu), float(cv), float(dsmz), float(hgt)
    x = cu * math.cos(TH) - cv * math.sin(TH); y = cu * math.sin(TH) + cv * math.cos(TH)
    m = (np.abs(u - cu) <= 0.5) & (np.abs(v - cv) <= 0.5)
    zz = z[m]
    spread = float(zz.max() - zz.min()) if len(zz) else 0.0
    if any(near_ring(x, y, n['outer'], 1.5) for n in r['neighbors']) or (cv > 81.4 and 6.5 <= dsmz <= 8.0 and spread < 1.0):
        k = 'neighbour'
    elif spread > 1.0 or dsmz > 11.0:
        k = 'tree'
    elif len(zz) <= 1:
        k = 'dsm_only'
    elif cv < 66.5:
        k = 'yard_veg'
    else:
        k = 'other'
    out[k].append((cu, cv, dsmz, hgt, round(spread, 2), len(zz)))
for k, l in out.items():
    print(k, len(l))
for c in out['other']:
    print('  other u %.1f v %.1f dsm %.2f +%.2f spread %.2f n %d' % c)
masked = union - sum(len(out[k]) for k in ('neighbour', 'tree', 'dsm_only', 'yard_veg'))
print('union', union, 'masked tolerant IoU %.4f' % (1 - (len(out['other']) + model_only) / masked))
