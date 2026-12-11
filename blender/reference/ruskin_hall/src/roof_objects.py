"""Clusters of returns above the roof (z > 42.2) inside the plan: bbox in (u, v) and height percentiles."""
import numpy as np
from lidar_util import *
res = 0.5
m = box(-325, -248, 569, 623, 42.2, 60)
# drop the parapet ring: keep points more than 0.9 m inside the outer walls is hard with a polygon; just report all
u, v, z = U[m], V[m], Z[m]
i = ((u + 325) / res).astype(int); j = ((v - 569) / res).astype(int)
G = {}
for a, b, k in zip(i, j, range(len(u))):
    G.setdefault((a, b), []).append(k)
seen = set(); comps = []
for c in G:
    if c in seen: continue
    st = [c]; seen.add(c); cells = []
    while st:
        p = st.pop(); cells.append(p)
        for da in (-1, 0, 1):
            for db in (-1, 0, 1):
                q = (p[0] + da, p[1] + db)
                if q in G and q not in seen:
                    seen.add(q); st.append(q)
    ks = [k for cc in cells for k in G[cc]]
    comps.append(ks)
for ks in sorted(comps, key=len, reverse=True):
    if len(ks) < 4: continue
    ku = u[ks]; kv = v[ks]; kz = z[ks]
    print(f"n {len(ks):4d} u {ku.min():7.2f}..{ku.max():7.2f} v {kv.min():6.2f}..{kv.max():6.2f}  z p50 {np.median(kz):.2f} p90 {np.percentile(kz,90):.2f} max {kz.max():.2f}")
