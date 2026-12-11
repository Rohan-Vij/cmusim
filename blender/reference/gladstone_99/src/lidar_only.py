# Classify the verify 'lidar-only' cells (DSM - DEM > 2.5 m, not covered by the model, near the OSM outline) from the
# raw returns: tree canopy (tall + large vertical spread) vs possible missed structure. Mirrors verify_against_lidar.py's
# masks but with the model coverage read from a G-grid description of massing.py (no Blender needed).
#   uv run python lidar_only.py
import os, json, math, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(D, '..', 'ref.json'), encoding='utf-8'))
P = np.load(os.path.join(D, '_pts.npy'))
OX, OY, TH = 654.745, -379.095, 28.87
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def g(x, y):
    dx, dy = x - OX, y - OY
    return dx * c + dy * s, -dx * s + dy * c
# model plan rectangles (G): main roof, wing roof, NW porch roof, rear porch, SW chimney, annex
RECTS = [(-0.98, 14.85, -0.70, 6.01), (-0.98, 4.72, 3.0, 8.35), (0.45, 4.05, 8.05, 9.60), (4.47, 11.25, 5.71, 8.65),
         (-1.12, -0.40, 1.95, 3.45), (16.94, 21.86, 18.60, 23.89)]
def model_cov(u, v):
    return any(a <= u <= b and cc <= v <= d for a, b, cc, d in RECTS)
fp = r['footprint'][0]
def pin(x, y, ring):
    ins = False; n = len(ring)
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: ins = not ins
    return ins
def near(x, y, d):
    n = len(fp)
    for i in range(n):
        a = np.array(fp[i]); b = np.array(fp[(i + 1) % n]); p = np.array([x, y])
        t = max(0, min(1, np.dot(p - a, b - a) / np.dot(b - a, b - a)))
        if np.linalg.norm(a + (b - a) * t - p) < d: return True
    return False
dsm, dem = r['dsm'], r['dem']; nx, ny = dsm['nx'], dsm['ny']
cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm['x0'] + i, dsm['y0'] + j
        if not pin(x, y, fp) and not near(x, y, 6.0): continue
        if model_cov(*g(x, y)): cov_m.add((i, j))
        if dsm['z'][j * nx + i] - dem['z'][j * nx + i] > 2.5: cov_l.add((i, j))
dil = lambda S: {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cov_l - dil(cov_m))
print('model cells', len(cov_m), 'lidar cells', len(cov_l), 'lidar-only beyond 1 cell', len(only),
      'tolerant IoU ~', round(1 - (len(only) + len(cov_m - dil(cov_l))) / len(cov_m | cov_l), 3))
cls = {}
rows = []
for i, j in only:
    x, y = dsm['x0'] + i, dsm['y0'] + j
    k = (P[:, 0] >= x - 0.5) & (P[:, 0] < x + 0.5) & (P[:, 1] >= y - 0.5) & (P[:, 1] < y + 0.5)
    z = P[k, 2]; zg = dem['z'][j * nx + i]
    if len(z) == 0: c_ = 'no returns'; sp = top = 0
    else:
        sp = np.percentile(z, 90) - np.percentile(z, 10); top = z.max() - zg
        c_ = 'canopy' if (sp > 1.5 or top > 9.5) else ('low (<4 m)' if top < 4 else 'CHECK')
    u, v = g(x, y)
    rows.append((c_, round(u, 1), round(v, 1), round(float(sp), 1), round(float(top), 1), len(z)))
    cls[c_] = cls.get(c_, 0) + 1
print(cls)
for row in rows:
    if row[0] != 'canopy': print(row)
