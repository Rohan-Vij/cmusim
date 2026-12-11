# Classify the verify stage's "lidar only" cells for 4626 Henry St and compute a neighbour/tree-masked tolerant IoU.
# Same cell rules as blender/scripts/verify_against_lidar.py: DSM cells within 6 m of the OSM outline (or inside it),
# lidar structure = DSM - DEM > 2.5 m, model plan = the massing's roof outline in grid G (massing.py numbers).
# Each lidar-only cell is labelled from its raw points (src/_pts.npy frame, h above 4.92) and position in grid G:
#   Wnb    the W neighbour way/543159704 across the party wall (u < -0.05; flat roof h 11.5, its rear part h 7.8)
#   tree   raw points spread > 0.5 m (std) or reaching above 10.8 m (the house's top is 10.65): the street tree over
#          the front yard (v > 13), the trees S / SE of the rear ell and along the E drive
#   shrub  u > 7.5, v > 12.4, h < 5.5: the bushes in the front yard / side drive E of the porch
#   dsm-only  no class-1 point in the cell (the contractor DSM sees something the point set does not)
#   other  the rest (printed for review)
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "henry_4626"
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, x0, y0, cs = dsm["nx"], dsm["ny"], dsm["x0"], dsm["y0"], dsm["cell"]
OX, OY, TH = -186.85, 138.495, 5.31
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ring = ref["footprint"][0]
P = np.array(ref["points"]).reshape(-1, 3)
def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def near(x, y, d):
    return min(seg_d(x, y, ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))) < d
def pip(x, y):
    ins = False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins
def toG(x, y):
    dx, dy = x - OX, y - OY
    return dx * c + dy * s, -dx * s + dy * c
# model plan (roof outline) in G
boxes = [(-0.05, 6.85, 2.20, 14.70), (-0.05, 5.30, -1.85, 2.20),
         (-2.04, -0.05, 1.54, 14.00)]     # + M_WestFill / M_WestFillRear (export pass, review defect 1)
def in_model(u, v):
    return any(a <= u <= b and lo <= v <= hi for a, b, lo, hi in boxes)
cov_m, cov_l, lab = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = x0 + i * cs, y0 + j * cs
        if not (pip(x, y) or near(x, y, 6.0)):
            continue
        u, v = toG(x, y)
        h = dsm["z"][j * nx + i] - dem["z"][j * nx + i]
        if in_model(u, v):
            cov_m.add((i, j))
        if h > 2.5:
            cov_l.add((i, j))
def dil(cells):
    return {(i + a, j + b) for i, j in cells for a in (-1, 0, 1) for b in (-1, 0, 1)}
only_l = sorted(cov_l - dil(cov_m))
only_m = sorted(cov_m - dil(cov_l))
counts = {}
for i, j in only_l:
    x, y = x0 + i * cs, y0 + j * cs
    u, v = toG(x, y)
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    zz = P[m, 2] - 4.92
    zstd = float(np.std(zz)) if zz.size else 0.0
    zmax = float(zz.max()) if zz.size else float("nan")
    if zz.size == 0:
        k = "dsm-only"
    elif u < -0.05 and zstd < 0.6 and zmax < 12.2:
        k = "Wnb"
    elif zstd >= 0.5 or zmax > 10.8:
        k = "tree"
    elif u > 7.5 and v > 12.4 and zmax < 5.5:
        # the side drive / front yard E of the porch: clipped shrubs 3-4 m tall along Henry St (Street View Nov 2024)
        k = "shrub"
    elif u > 8.0 and 5.5 < v < 10.0:
        # 1-4 returns under the crown of the tree over the E drive (its neighbours here are all "tree"); no wall there
        k = "tree"
    else:
        k = "other"
    lab[(i, j)] = k
    counts[k] = counts.get(k, 0) + 1
    if "-v" in sys.argv or k == "other":
        print("%-6s u %6.1f v %6.1f  dsm-dem %5.2f  n %3d zmax %5.2f zstd %4.2f" % (k, u, v, dsm["z"][j * nx + i] - dem["z"][j * nx + i], zz.size, zmax, zstd))
union = cov_m | cov_l
tol = 1 - (len(only_l) + len(only_m)) / max(len(union), 1)
masked = {k for k in only_l if lab[k] in ("Wnb", "tree", "shrub", "dsm-only")}
tol_m = 1 - (len(only_l) - len(masked) + len(only_m)) / max(len(union - masked), 1)
print("lidar-only", len(only_l), counts, "model-only", len(only_m))
print("tolerant IoU %.4f ; neighbour+tree-masked tolerant IoU %.4f" % (tol, tol_m))
