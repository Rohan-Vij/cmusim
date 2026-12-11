# Explains verify.json's lidar-only cells: per 1 m DSM cell within 6 m of the OSM outline where DSM - DEM > 2.5 m but
# the model plan (grown 1 m) does not cover it, classify from the raw points in the cell:
#   tree      : point z spread > 1.2 m, or p90 above the chimney top + 0.3 (17.25)
#   neighbour : inside 1008 Devonshire's OSM outline (way/544174649) grown 2.5 m
#   shrub     : p90 < 3.5 m above the DEM (hedges, arborvitae, shrubs)
#   tree also : the 3x3 m block around the cell has no planar fit (< 50 % of its returns within 0.10 m of a robust
#               plane; the S roof scores 99 %), e.g. the evergreen hedge on the terraced bank N of the house
#   other     : none of the above -> listed for inspection
import json, math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/devonshire_1004/ref.json"))
P = np.load(ROOT + "/blender/reference/devonshire_1004/src/_pts.npy")
dsm, dem = ref["dsm"], ref["dem"]
OX, OY, TH = 122.5, 233.0, 0.9
cc, ss = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def uv(x, y):
    return (x - OX) * cc + (y - OY) * ss + OX, -(x - OX) * ss + (y - OY) * cc + OY
RECTS = [(118.30, 127.00, 226.00, 234.42), (117.42, 125.37, 231.15, 237.70), (126.80, 128.95, 230.06, 234.42),
         (125.10, 127.45, 234.00, 237.50)]
def cov(x, y, g=1.0):
    u, v = uv(x, y)
    return any(a - g <= u <= b + g and c - g <= v <= d + g for a, b, c, d in RECTS)
nb = next(n for n in ref["neighbors"] if n["id"] == "way/544174649")["outer"]
def near_nb(x, y, g=2.5):
    xs = [p[0] for p in nb]; ys = [p[1] for p in nb]
    return min(xs) - g <= x <= max(xs) + g and min(ys) - g <= y <= max(ys) + g
def planar(x, y):
    k = (np.abs(P[:, 0] - x) <= 1.5) & (np.abs(P[:, 1] - y) <= 1.5)
    S = P[k]
    if len(S) < 10:
        return False
    keep = np.ones(len(S), bool)
    for _ in range(10):
        A = np.c_[np.ones(keep.sum()), S[keep, 0], S[keep, 1]]
        coef, *_ = np.linalg.lstsq(A, S[keep, 2], rcond=None)
        r = S[:, 2] - (coef[0] + coef[1] * S[:, 0] + coef[2] * S[:, 1])
        keep = np.abs(r) < 0.10
        if keep.sum() < 3:
            return False
    return keep.mean() >= 0.5
fp = ref["footprint"][0]
fx0, fx1 = min(p[0] for p in fp) - 6, max(p[0] for p in fp) + 6
fy0, fy1 = min(p[1] for p in fp) - 6, max(p[1] for p in fp) + 6
counts, other = {}, []
for j in range(dsm["ny"]):
    for i in range(dsm["nx"]):
        x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
        if not (fx0 <= x <= fx1 and fy0 <= y <= fy1):
            continue
        zs = dsm["z"][j * dsm["nx"] + i]
        zg = dem["z"][j * dem["nx"] + i]
        if zs is None or zg is None or zs - zg <= 2.5 or cov(x, y):
            continue
        k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
        z = P[k, 2]
        if near_nb(x, y):
            cls = "neighbour"
        elif len(z) == 0:
            cls = "tree"   # DSM high but no class-1 returns in the cell: canopy edge smear
        elif z.max() - z.min() > 1.2 or np.percentile(z, 90) > 17.25:
            cls = "tree"
        elif np.percentile(z, 90) - zg < 3.5:
            cls = "shrub"
        elif not planar(x, y):
            cls = "tree (non-planar block)"
        else:
            cls = "other"; other.append((x, y, round(float(np.percentile(z, 90)), 2), round(float(z.max() - z.min()), 2), len(z), round(zg, 2)))
        counts[cls] = counts.get(cls, 0) + 1
print("AUDIT", counts)
for o in other:
    u, v = uv(o[0], o[1])
    print("  other x %.0f y %.0f (u %.1f v %.1f) p90 %.2f spread %.2f n %d dem %.2f" % (o[0], o[1], u, v, o[2], o[3], o[4], o[5]))
json.dump({"counts": counts, "other": other}, open(ROOT + "/blender/reference/devonshire_1004/src/_audit.json", "w"))
