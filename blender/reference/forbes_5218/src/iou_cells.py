# Classify the verify stage's "lidar only" cells for 5218 Forbes Ave and compute a neighbour/tree-masked tolerant IoU.
# Same cell rules as blender/scripts/verify_against_lidar.py: DSM cells within 6 m of the OSM outline (or inside it),
# lidar structure = DSM - DEM > 2.5 m, model plan = the massing's plan outline in grid G (massing.py numbers).
# Each lidar-only cell is labelled from its raw points (h above 20.45) and position:
#   nb:<id>   inside (or within 1.2 m of) a neighbouring OSM building ring from ref.json, with a flat point spread
#   tree      raw points spread >= 0.5 m (std) or reaching above 11.6 m (this house tops out at 11.3 with the chimneys)
#   veg-front / veg-rear / nb:way/544174416 (by position, see below)
#   dsm-only  no class-1 point in the cell (the contractor DSM sees something the point set does not)
#   other     the rest (printed for review)
#   python blender/reference/forbes_5218/src/iou_cells.py [-v]
import json, math, sys
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "forbes_5218"
H0 = 20.45
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dsm, dem = ref["dsm"], ref["dem"]
nx, ny, x0, y0, cs = dsm["nx"], dsm["ny"], dsm["x0"], dsm["y0"], dsm["cell"]
OX, OY, TH = 672.438, -317.176, -60.9
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
ring = ref["footprint"][0]
P = np.array(ref["points"]).reshape(-1, 3)


def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def near(x, y, d, r=ring):
    return min(seg_d(x, y, r[i], r[(i + 1) % len(r)]) for i in range(len(r))) < d


def pip(x, y, r=ring):
    ins = False
    for i in range(len(r)):
        (x1, y1), (x2, y2) = r[i], r[(i + 1) % len(r)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def toG(x, y):
    dx, dy = x - OX, y - OY
    return dx * c + dy * s, -dx * s + dy * c


# model plan in G (massing.py): roof shell + porches + chimney
boxes = [(-0.40, 8.05, 0.70, 14.85), (0.20, 5.55, 14.30, 16.70), (1.90, 6.20, -1.05, 1.35), (1.35, 6.25, 0.80, 1.65)]


def in_model(u, v):
    return any(a <= u <= b and lo <= v <= hi for a, b, lo, hi in boxes)


nbs = [(n["id"], n["outer"]) for n in ref["neighbors"]]
cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = x0 + i * cs, y0 + j * cs
        if not (pip(x, y) or near(x, y, 6.0)):
            continue
        u, v = toG(x, y)
        if in_model(u, v):
            cov_m.add((i, j))
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5:
            cov_l.add((i, j))


def dil(cells):
    return {(i + a, j + b) for i, j in cells for a in (-1, 0, 1) for b in (-1, 0, 1)}


only_l = sorted(cov_l - dil(cov_m))
only_m = sorted(cov_m - dil(cov_l))
counts, lab = {}, {}
for i, j in only_l:
    x, y = x0 + i * cs, y0 + j * cs
    u, v = toG(x, y)
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    zz = P[m, 2] - H0
    zstd = float(np.std(zz)) if zz.size else 0.0
    zmax = float(zz.max()) if zz.size else float("nan")
    nb = next((nid for nid, o in nbs if pip(x, y, o) or near(x, y, 1.2, o)), None)
    if zz.size == 0:
        k = "dsm-only"
    elif nb and zstd < 0.5:
        k = "nb:" + nb
    elif zstd >= 0.5 or zmax > 11.6:
        k = "tree"
    elif u < -2.5 and 0.0 < v < 14.5:
        # 5216 Forbes (way/544174416, OSM ring ends at u -4.1): its side roofs run on to u -3.0 (flat h 3.3 over
        # v 8.5..10.5 and h 6.0 over v 7..8.5, map.py -6 0 7 11)
        k = "nb:way/544174416"
    elif v > 14.3 and zmax < 5.5:
        # front yard: the clipped hedges either side of the front steps and the low crown of the yard tree in front of
        # the porch (Street View Nov 2024); the ground falls 2-3 m toward Forbes Ave here
        k = "veg-front"
    elif u < 0.0 and v < -2.0:
        # back yard NW of the rear porch: a 3-7 m shrub / small tree mass (cells h 2.8-7.3 over u -3..-0.5, v -6..-3)
        k = "veg-rear"
    else:
        k = "other"
    lab[(i, j)] = k
    counts[k] = counts.get(k, 0) + 1
    if "-v" in sys.argv or k == "other":
        print("%-22s xy (%.0f, %.0f) G u %6.1f v %6.1f  dsm-dem %5.2f  n %3d zmax %5.2f zstd %4.2f"
              % (k, x, y, u, v, dsm["z"][j * nx + i] - dem["z"][j * nx + i], zz.size, zmax, zstd))
union = cov_m | cov_l
tol = 1 - (len(only_l) + len(only_m)) / max(len(union), 1)
masked = {k for k in only_l if lab[k] != "other"}
tol_m = 1 - (len(only_l) - len(masked) + len(only_m)) / max(len(union - masked), 1)
print("lidar-only", len(only_l), dict(sorted(counts.items())), "model-only", len(only_m))
print("tolerant IoU %.4f ; neighbour+tree-masked tolerant IoU %.4f" % (tol, tol_m))
