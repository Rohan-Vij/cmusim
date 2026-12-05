# Outline of the lidar returns in a z band: 0.5 m occupancy, closed, polygonised and simplified.
# usage (from pipeline/): uv run python ../blender/reference/sei/src/outline.py zlo zhi x0 x1 y0 y1 [simplify] [close_cells]
import sys
import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union
from scipy import ndimage
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/sei/"
P = np.load(ROOT + "src/_pts.npy")
zlo, zhi, x0, x1, y0, y1 = [float(a) for a in sys.argv[1:7]]
tol = float(sys.argv[7]) if len(sys.argv) > 7 else 0.4
cl = int(sys.argv[8]) if len(sys.argv) > 8 else 2
c = 0.5
m = (P[:, 2] >= zlo) & (P[:, 2] < zhi) & (P[:, 0] >= x0) & (P[:, 0] < x1) & (P[:, 1] >= y0) & (P[:, 1] < y1)
Q = P[m]
nx, ny = int((x1 - x0) / c), int((y1 - y0) / c)
G = np.zeros((ny, nx), bool)
G[((Q[:, 1] - y0) / c).astype(int).clip(0, ny - 1), ((Q[:, 0] - x0) / c).astype(int).clip(0, nx - 1)] = True
if cl:
    G = ndimage.binary_closing(G, np.ones((2 * cl + 1, 2 * cl + 1)), border_value=0)
    G = ndimage.binary_opening(G, np.ones((3, 3)))
lab, n = ndimage.label(G)
for k in range(1, n + 1):
    jj, ii = np.nonzero(lab == k)
    if len(jj) < 40:
        continue
    poly = unary_union([box(x0 + i * c, y0 + j * c, x0 + (i + 1) * c, y0 + (j + 1) * c) for j, i in zip(jj, ii)])
    poly = poly.simplify(tol)
    geoms = getattr(poly, "geoms", [poly])
    for g in geoms:
        zs = Q[(Q[:, 0] > g.bounds[0]) & (Q[:, 0] < g.bounds[2]) & (Q[:, 1] > g.bounds[1]) & (Q[:, 1] < g.bounds[3]), 2]
        print(f"# region {k}: area {g.area:.1f} m2, z p50 {np.median(zs):.2f}, bounds {[round(b, 1) for b in g.bounds]}")
        print("  " + " ".join(f"({x:.1f},{y:.1f})" for x, y in list(g.exterior.coords)[:-1]))
