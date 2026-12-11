"""Reproduce verify's lidar-only cells (DSM-DEM > 2.5 m within 6 m of the OSM outline, > 1 cell from model cover)
from the model plan (src/_plan.json) and classify them by raw points: height above DEM, point count, spread
(p90-p10), echo of a roof (flat, low spread) vs tree (rough). Run from pipeline/."""
import json, math
import numpy as np
from pathlib import Path
from matplotlib.path import Path as MPath
HERE = Path(__file__).resolve().parent.parent
r = json.load(open(HERE / "ref.json"))
plan = json.load(open(HERE / "src/_plan.json"))
TH = math.radians(5.7); C, S = math.cos(TH), math.sin(TH)
dsm, dem = r["dsm"], r["dem"]; nx, ny, x0, y0 = dsm["nx"], dsm["ny"], dsm["x0"], dsm["y0"]
DS = np.array(dsm["z"]).reshape(ny, nx); DE = np.array(dem["z"]).reshape(ny, nx)
ring = r["footprint"][0]
P = np.array(r["points"]).reshape(-1, 3)
polys = [MPath(np.array(p)) for p in plan.values()]
def seg_d(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
osm = MPath(np.array(ring))
cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = x0 + i, y0 + j
        if not osm.contains_point((x, y)) and min(seg_d(x, y, ring[k], ring[(k + 1) % len(ring)]) for k in range(len(ring))) >= 6:
            continue
        if any(p.contains_point((x, y)) for p in polys): cov_m.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5: cov_l.add((i, j))
dil = {(i + a, j + b) for i, j in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cov_l - dil)
print(f"model {len(cov_m)} lidar {len(cov_l)} lidar-only {len(only)}  est. tolerant IoU {1 - len(only) / len(cov_m | cov_l):.4f}")
rows = []
for i, j in only:
    x, y = x0 + i, y0 + j
    m = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[m, 2]
    u, v = x * C + y * S, -x * S + y * C
    sp = np.percentile(z, 90) - np.percentile(z, 10) if len(z) > 2 else float("nan")
    rows.append((u, v, DS[j, i] - DE[j, i], DS[j, i], len(z), sp))
rows = np.array(rows)
side = np.where(rows[:, 1] < 65.15, "S", np.where(rows[:, 1] > 111.15, "N", np.where(rows[:, 0] > -417.2, "E", "W")))
for sd in "SNEW":
    k = side == sd
    if not k.any(): continue
    R = rows[k]
    print(f"{sd}: {k.sum():3d} cells  hgt above DEM med {np.median(R[:,2]):.1f} (min {R[:,2].min():.1f} max {R[:,2].max():.1f})"
          f"  spread med {np.nanmedian(R[:,5]):.2f}  rough(>0.5) {np.sum(R[:,5] > 0.5)}  pts/cell med {np.median(R[:,4]):.0f}")
    for row in R[np.argsort(R[:, 1])][:: max(1, k.sum() // 10)]:
        print("    u %.1f v %.1f  dsm-dem %.1f dsm %.1f  n %d spread %.2f" % tuple(row))
np.save(HERE / "src/_lidar_only.npy", rows)
