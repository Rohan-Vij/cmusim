"""Re-create verify's lidar-only cells (outside model, >1 cell from it) and print them in (u, v) with DSM height."""
import json, math
import numpy as np
from lidar_util import *
from matplotlib.path import Path as MP
plan = json.load(open(D / "src/_plan.json"))
paths = [MP(np.array(p)) for k, p in plan.items()]
ds, de = r["dsm"], r["dem"]
nx, ny = ds["nx"], ds["ny"]
DS = np.array(ds["z"]).reshape(ny, nx); DE = np.array(de["z"]).reshape(ny, nx)
fp = MP(np.array(r["footprint"][0]))
def near(x, y, d):
    f = np.array(r["footprint"][0]); best = 1e9
    for i in range(len(f)):
        a = f[i]; b = f[(i + 1) % len(f)]; ab = b - a; p = np.array([x, y])
        t = max(0, min(1, (p - a) @ ab / (ab @ ab))); best = min(best, np.linalg.norm(a + ab * t - p))
    return best < d
cov_m, cov_l = set(), set(); H = {}
for j in range(ny):
    for i in range(nx):
        x, y = ds["x0"] + i, ds["y0"] + j
        if not fp.contains_point((x, y)) and not near(x, y, 6.0): continue
        u, v = x * C + y * S, -x * S + y * C
        if any(p.contains_point((u, v)) for p in paths): cov_m.add((i, j))
        if DS[j, i] - DE[j, i] > 2.5: cov_l.add((i, j)); H[(i, j)] = (round(u, 1), round(v, 1), round(DS[j, i], 1), round(DE[j, i], 1))
dil = {(i + a, j + b) for (i, j) in cov_m for a in (-1, 0, 1) for b in (-1, 0, 1)}
lo = sorted(cov_l - dil)
print("lidar-only", len(lo), "union", len(cov_m | cov_l), "est iou", 1 - len(lo) / len(cov_m | cov_l))
import collections
hist = collections.Counter()
for c in lo:
    u, v, z, g = H[c]
    hist[(int(z // 5) * 5)] += 1
print("dsm z hist", sorted(hist.items()))
for c in lo:
    u, v, z, g = H[c]
    if z > 38: print("high", u, v, z)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(12, 10))
for k, p in plan.items():
    a = np.array(p + [p[0]]); ax.plot(a[:, 0], a[:, 1], "k-", lw=0.7)
uu = [H[c][0] for c in lo]; vv = [H[c][1] for c in lo]; zz = [H[c][2] - H[c][3] for c in lo]
sc = ax.scatter(uu, vv, c=zz, cmap="turbo", s=30, marker="s"); plt.colorbar(sc, label="height above ground")
ax.set_aspect("equal"); ax.grid(alpha=0.3)
out = D / "renders/lidar_only.png"; plt.savefig(out, dpi=70, bbox_inches="tight"); print(out)
# tree test: points in each lidar-only cell; a roof has a tight top (p90 - p10 < 0.6 m), a crown does not
tree = 0; flat = []
for c in lo:
    x, y = ds["x0"] + c[0], ds["y0"] + c[1]
    k = (np.abs(P[:, 0] - x) <= 0.5) & (np.abs(P[:, 1] - y) <= 0.5)
    z = P[k, 2]
    if len(z) >= 4 and np.percentile(z, 90) - np.percentile(z, 10) > 0.6: tree += 1
    else: flat.append((H[c], len(z)))
print("lidar-only cells with crown-like spread", tree, "of", len(lo))
for f in flat: print("  flat/sparse", f)
