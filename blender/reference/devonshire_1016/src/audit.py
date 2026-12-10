# Explains verify.json's lidar-only cells: per 1 m DSM cell inside the verify window (6 m around the OSM outline)
# where DSM - DEM > 2.5 m but the model is > 1 cell away, classify the cell from the raw points:
#   tree      : point z spread > 1.2 m, or p90 > 18.35 (above the model's chimney top 18.05 + 0.3) or
#               a point cloud with no planar fit (residual mad > 0.15)
#   neighbour : inside a neighbour's OSM outline grown by 2.5 m (1020 Devonshire S, 1012 Devonshire N)
#   tree also : the 3x3 m block around a sparse cell has no planar fit (mad > 0.15) or spreads > 1.5 m
#   shrub     : top < 3.5 m above the DEM (hedges, shrubs)
#   other     : none of the above -> must be looked at
import json, math
import numpy as np
from fit import P, G
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/devonshire_1016/ref.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
fp = ref["footprint"][0]
U, V = G(P, 0.9)
# model plan in grid G (massing.py rectangles)
RECTS = [(121.05, 131.45, 195.50, 203.45), (120.20, 128.42, 189.20, 195.61), (119.55, 121.40, 193.55, 197.60),
         (120.75, 121.40, 198.60, 200.18)]
def grid_uv(x, y, th=0.9):
    cc, ss = math.cos(math.radians(th)), math.sin(math.radians(th))
    X, Y = x - 125, y - 197
    return X * cc + Y * ss + 125, -X * ss + Y * cc + 197
def model_cov(x, y):
    u, v = grid_uv(x, y)
    return any(a <= u <= b and cc_ <= v <= d for a, b, cc_, d in RECTS)
def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins
def seg_d(x, y, ring):
    best = 1e9
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-9)))
        best = min(best, math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y))
    return best
def near_neighbour(x, y):
    return any(pip(x, y, n["outer"]) or seg_d(x, y, n["outer"]) < 2.5 for n in ref["neighbors"])
cov_m, cov_l, cells = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        if not (pip(x, y, fp) or seg_d(x, y, fp) < 6.0):
            continue
        if model_cov(x, y):
            cov_m.add((i, j))
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5:
            cov_l.add((i, j))
        cells[(i, j)] = (x, y)
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil)
cls = {"tree": [], "neighbour": [], "shrub": [], "other": []}
for i, j in only_l:
    x, y = cells[(i, j)]
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[m, 2]
    if near_neighbour(x, y):
        k = "neighbour"
    elif len(z) == 0 or z.max() - z.min() > 1.2 or np.percentile(z, 90) > 18.35:
        k = "tree"
    else:
        A = np.c_[np.ones(m.sum()), P[m, 0], P[m, 1]]
        coef, *_ = np.linalg.lstsq(A, z, rcond=None) if len(z) >= 3 else (None,)
        mad = np.median(np.abs(z - A @ coef)) if len(z) >= 3 else 0
        k = "tree" if mad > 0.15 else "other"
        if k == "other":
            # sparse crown tops: judge the 3x3 m block around the cell (a roof is one plane, a crown is not)
            mb = (np.abs(P[:, 0] - x) <= 1.5) & (np.abs(P[:, 1] - y) <= 1.5)
            zb = P[mb, 2]
            if len(zb) >= 6:
                Ab = np.c_[np.ones(mb.sum()), P[mb, 0], P[mb, 1]]
                cb, *_ = np.linalg.lstsq(Ab, zb, rcond=None)
                madb = np.median(np.abs(zb - Ab @ cb))
                if madb > 0.15 or zb.max() - zb.min() > 1.5:
                    k = "tree"
            if k == "other" and z.max() - dem["z"][j * nx + i] < 3.5:
                k = "shrub"         # low, < 3.5 m above the DEM: hedges / shrubs
    cls[k].append((x, y, len(z), round(float(z.max()), 2) if len(z) else None, round(float(z.min()), 2) if len(z) else None))
only_m = sorted(cov_m - {(i + a, j + b) for i, j in cov_l for a in (-1, 0, 1) for b in (-1, 0, 1)})
print("model cells", len(cov_m), "lidar cells", len(cov_l), "lidar-only beyond 1 m", len(only_l), "model-only", len(only_m))
for k, v in cls.items():
    print(k, len(v))
for r in cls["other"]:
    print("  other", r)
excl = {k for k in only_l if cells[k][:2] in {(r[0], r[1]) for r in cls["tree"] + cls["neighbour"] + cls["shrub"]}}
union_b = cov_m | (cov_l - excl)
print("building-only tolerant IoU (trees + neighbours removed): %.4f  (union %d, unexplained %d)"
      % (1 - (len(cls["other"]) + len(only_m)) / len(union_b), len(union_b), len(cls["other"])))
