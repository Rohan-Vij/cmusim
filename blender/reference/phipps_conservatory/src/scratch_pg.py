# one-off analyses for the production range (period/phase of the ridges, west steps, header house) and the TFC arc
import math, json
import numpy as np
from pathlib import Path
D = Path(__file__).resolve().parents[1]
P = np.load(D / "src" / "_pts.npy")
TH = math.radians(43.0); c, s = math.cos(TH), math.sin(TH)
u = P[:, 0] * c + P[:, 1] * s; v = -P[:, 0] * s + P[:, 1] * c; z = P[:, 2]
m = (u > -684) & (u < -648) & (v > -346) & (v < -296) & (z > 17.5)
vv, zz = v[m], z[m]
best = []
for per in np.arange(2.6, 4.2, 0.02):
    ph = (vv / per) % 1.0
    # mean z as function of phase
    b = np.floor(ph * 20).astype(int)
    mz = np.array([zz[b == k].mean() if (b == k).any() else np.nan for k in range(20)])
    best.append((np.nanmax(mz) - np.nanmin(mz), per, mz))
best.sort(key=lambda t: -t[0])
amp, per, mz = best[0]
print("period", round(per, 3), "amp", round(amp, 2))
ph = (vv / per) % 1.0
for k in range(20):
    sel = (ph >= k / 20) & (ph < (k + 1) / 20)
    print(f"  phase {k/20:.2f} v-offset {k/20*per:.2f}  n{sel.sum():5d} p50 {np.median(zz[sel]):.2f} p90 {np.percentile(zz[sel],90):.2f}")
# west edge per v band: lowest u with z > 16 (building), in 2 m bands
for v0 in np.arange(-350, -270, 2.0):
    mm = (v >= v0) & (v < v0 + 2) & (z > 16.5) & (u > -705) & (u < -670)
    if mm.sum() > 5:
        print(f"v {v0:6.1f}: west u p2 {np.percentile(u[mm], 2):.1f}")
# header strip extent along u
mm = (v > -293) & (v < -286) & (z > 20.5)
print("header u range p1/p99", np.percentile(u[mm], [1, 99]).round(1), "v p1/p99", np.percentile(v[(z > 20.5) & (u > -680) & (u < -650) & (v > -300) & (v < -280)], [1, 99]).round(1))
