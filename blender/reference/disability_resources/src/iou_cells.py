# Classify the lidar-only cells of hero.py verify for disability_resources (approximation of
# blender/scripts/verify_against_lidar.py in numpy: model coverage = the massing plan rectangles in grid G).
#   cd pipeline && uv run python ../blender/reference/disability_resources/src/iou_cells.py [-v]
import json, math, sys
import numpy as np

R = r'C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/disability_resources/'
ref = json.load(open(R + 'ref.json'))
TH = 29.1
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
UV = lambda x, y: (x * c + y * s, -x * s + y * c)
# model plan (grid G): body + coping ring, front strip (band / beam / end pier)
MODEL = [(332.25, 355.30, -581.85, -565.60), (332.50, 358.10, -565.85, -562.85)]
fp = ref['footprint'][0]
dsm, dem = ref['dsm'], ref['dem']
nx, ny, cell = dsm['nx'], dsm['ny'], dsm['cell']
pts = np.load(R + 'src/_uv.npy')


def pin(x, y, ring):
    ins = False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            ins = not ins
    return ins


def dseg(px, py, a, b):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


covm, covl, info = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm['x0'] + i * cell, dsm['y0'] + j * cell
        if not pin(x, y, fp) and min(dseg(x, y, fp[k], fp[(k + 1) % len(fp)]) for k in range(len(fp))) > 6:
            continue
        u, v = UV(x, y)
        zd, zg = dsm['z'][j * nx + i], dem['z'][j * nx + i]
        if any(a <= u <= b and cc <= v <= d for a, b, cc, d in MODEL):
            covm.add((i, j))
        if zd - zg > 2.5:
            covl.add((i, j))
        info[(i, j)] = (u, v, zd, zg)
dil = {(i + a, j + b) for i, j in covm for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(covl - dil)
cls = {}
for k in only:
    u, v, zd, zg = info[k]
    m = (abs(pts[:, 0] - u) < 0.7) & (abs(pts[:, 1] - v) < 0.7)
    zz = pts[m, 2]
    spread = float(np.percentile(zz, 90) - np.percentile(zz, 10)) if len(zz) > 3 else -1
    if u < 327.7 and v > -583:
        c_ = 'NEIGHBOUR_DTD'          # Delta Tau Delta body (roof 31.3), E wall at u 327.5
    elif u < 332.3 and v > -583:
        c_ = 'DTD_LINK'               # Delta Tau Delta's link / stair block (roof 27.0-28.4), u 327.5-332.5
    elif v < -585.6:
        c_ = 'NEIGHBOUR_MMA'          # Margaret Morrison Apartments, N wall at v -586.1
    elif u > 359.3:
        c_ = 'NEIGHBOUR_E'            # way/27591588, roof 28.1-28.8 from u 359.6
    elif spread > 1.5:
        c_ = 'TREE'
    elif v > -562.8:
        c_ = 'STREET'                 # poles / wires / cars over Margaret Morrison St
    else:
        c_ = 'LOW/OTHER'
    cls.setdefault(c_, []).append((round(u, 1), round(v, 1), round(zd, 2), round(zd - zg, 2), round(spread, 2), len(zz)))
print('lidar-only cells', len(only), 'model-only', len(covm - {(i + a, j + b) for i, j in covl for a in (-1, 0, 1) for b in (-1, 0, 1)}))
for k, L in sorted(cls.items()):
    print(f'{k:14s} {len(L)}')
    if '-v' in sys.argv:
        for r in L:
            print('   u v dsm hag spread n', r)
