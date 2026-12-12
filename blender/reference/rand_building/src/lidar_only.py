"""Re-create verify's lidar-only / model-only cells from _plan.json (plain numpy), grouped by region."""
import json, math
import numpy as np


class MPath:
    def __init__(self, pts):
        self.p = [tuple(map(float, q)) for q in pts]

    def contains_point(self, q):
        x, y = q; ins = False; n = len(self.p)
        for k in range(n):
            (x1, y1), (x2, y2) = self.p[k], self.p[(k + 1) % n]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                ins = not ins
        return ins
HERE = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/rand_building"
d = json.load(open(HERE + "/ref.json"))
plan = json.load(open(HERE + "/src/_plan.json"))
TH = math.radians(5.23); C, S = math.cos(TH), math.sin(TH)
dsm, dem = d["dsm"], d["dem"]
nx, ny = dsm["nx"], dsm["ny"]
DS = np.array(dsm["z"]).reshape(ny, nx); DE = np.array(dem["z"]).reshape(ny, nx)
fp = MPath(np.array(d["footprint"][0]))
low = MPath(np.array(plan["M_Lower"]))
cov_l, cov_m, near = set(), set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        u, v = x * C + y * S, -x * S + y * C
        if low.contains_point((u, v)):
            cov_m.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5:
            cov_l.add((i, j))
# restrict to within 6 m of footprint
ring = np.array(d["footprint"][0])
def dist_fp(x, y):
    best = 1e9
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        ab = b - a; t = np.clip(np.dot([x - a[0], y - a[1]], ab) / ab.dot(ab), 0, 1)
        best = min(best, np.hypot(*(a + ab * t - [x, y])))
    return best
def keep(c):
    x, y = dsm["x0"] + c[0], dsm["y0"] + c[1]
    return fp.contains_point((x, y)) or dist_fp(x, y) < 6
cov_l = {c for c in cov_l if keep(c)}; cov_m = {c for c in cov_m if keep(c)}
dil = lambda s: {(i + a, j + b) for i, j in s for a in (-1, 0, 1) for b in (-1, 0, 1)}
ol = sorted(cov_l - dil(cov_m)); om = sorted(cov_m - dil(cov_l))
print("lidar-only", len(ol), "model-only", len(om), "union", len(cov_l | cov_m),
      "iou_tol", round(1 - (len(ol) + len(om)) / len(cov_l | cov_m), 4))
for name, lst in (("lidar-only", ol), ("model-only", om)):
    rows = []
    for i, j in lst:
        x, y = dsm["x0"] + i, dsm["y0"] + j
        rows.append((round(float(x * C + y * S), 1), round(float(-x * S + y * C), 1), round(float(DS[j, i] - DE[j, i]), 1)))
    rows.sort()
    print(name, "(u, v, height above ground):")
    for r in rows:
        print("  ", r)
