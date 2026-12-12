"""Reproduce verify's lidar-only cells (DSM-DEM > 2.5 m within 6 m of the OSM rings, > 1 cell from model cover)
from the model plan (src/_plan.json, written by massing.py) and classify them by the raw points: tree (rough, spread
p90-p10 > 0.6 m) vs roof-like (smooth). Prints clusters in both plan frames. Run from pipeline/:
  uv run --with matplotlib python ../blender/reference/pittsburgh_golf_club/src/lidar_only.py"""
import json, math
import numpy as np
from pathlib import Path
from matplotlib.path import Path as MPath
HERE = Path(__file__).resolve().parent.parent
r = json.load(open(HERE / "ref.json"))
plan = json.load(open(HERE / "src/_plan.json"))
dsm, dem = r["dsm"], r["dem"]; nx, ny, x0, y0 = dsm["nx"], dsm["ny"], dsm["x0"], dsm["y0"]
DS = np.array(dsm["z"]).reshape(ny, nx); DE = np.array(dem["z"]).reshape(ny, nx)
P = np.array(r["points"]).reshape(-1, 3)
polys = [MPath(np.array(p)) for p in plan.values()]
rings = r["footprint"]; osm = [MPath(np.array(g)) for g in rings]
def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def near(x, y):
    return any(o.contains_point((x, y)) for o in osm) or min(seg_d(x, y, g[k], g[(k + 1) % len(g)]) for g in rings for k in range(len(g))) < 6
cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = x0 + i, y0 + j
        if not near(x, y): continue
        if any(p.contains_point((x, y)) for p in polys): cov_m.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5: cov_l.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cov_l - dil); monly = sorted(cov_m - {(i + a, j + b) for i, j in cov_l for a in (-1, 0, 1) for b in (-1, 0, 1)})
print(f"model {len(cov_m)} lidar {len(cov_l)} lidar-only {len(only)} model-only {len(monly)} est. tolerant IoU {1 - (len(only) + len(monly)) / len(cov_m | cov_l):.4f}")
tree = smooth = 0
rows = []
for i, j in only:
    x, y = x0 + i, y0 + j
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[m, 2]
    sp = np.percentile(z, 90) - np.percentile(z, 10) if len(z) > 2 else 9.9
    rows.append((x, y, DS[j, i] - DE[j, i], DS[j, i], len(z), sp))
R = np.array(rows)
print("rough (tree-like, spread > 0.6):", int((R[:, 5] > 0.6).sum()), " smooth:", int((R[:, 5] <= 0.6).sum()))
th = math.radians(-13.3); C, S = math.cos(th), math.sin(th)
for row in R[R[:, 5] <= 0.6]:
    x, y = row[0], row[1]
    print("  smooth x %.0f y %.0f  uW %.1f vW %.1f  dsm-dem %.1f dsm %.2f n %d sp %.2f" % (x, y, x * C + y * S, -x * S + y * C, row[2], row[3], row[4], row[5]))
for i, j in monly:
    x, y = x0 + i, y0 + j
    print("  model-only x %.0f y %.0f  uW %.1f vW %.1f dsm-dem %.1f" % (x, y, x * C + y * S, -x * S + y * C, DS[j, i] - DE[j, i]))
