"""For each OSM edge (plan frame), the outer extent of roof/parapet returns (z 40.5-42.5) along its outward normal."""
import numpy as np, math
from lidar_util import *
fp = np.array(r["footprint"][0]); fu = fp[:, 0] * C + fp[:, 1] * S; fv = -fp[:, 0] * S + fp[:, 1] * C
n = len(fp)
# signed area for orientation
A = 0.5 * sum(fu[i] * fv[(i + 1) % n] - fu[(i + 1) % n] * fv[i] for i in range(n))
m = (Z > 40.5) & (Z < 42.5)
pu, pv = U[m], V[m]
for i in range(n):
    a = np.array([fu[i], fv[i]]); b = np.array([fu[(i + 1) % n], fv[(i + 1) % n]])
    t = b - a; L = np.linalg.norm(t); t /= L
    no = np.array([t[1], -t[0]]) if A > 0 else np.array([-t[1], t[0]])   # outward
    q = np.stack([pu - a[0], pv - a[1]], 1)
    s = q @ t; d = q @ no
    sel = (s > 0.15 * L) & (s < 0.85 * L) & (np.abs(d) < 3)
    dd = d[sel]
    if len(dd) < 5:
        print(i, "few", len(dd)); continue
    print(f"{i:2d} ({fu[i]:8.2f},{fv[i]:7.2f})->({fu[(i+1)%n]:8.2f},{fv[(i+1)%n]:7.2f}) L {L:5.1f} ang {math.degrees(math.atan2(t[1],t[0])):6.1f} n {len(dd):4d} d p95 {np.percentile(dd,95):5.2f} p99 {np.percentile(dd,99):5.2f} max {dd.max():5.2f}")
