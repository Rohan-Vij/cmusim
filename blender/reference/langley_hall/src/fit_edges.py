"""Langley Hall edge fits (uv run python from pipeline/). Grid G = world rotated +42.9 deg CCW:
u = x cos + y sin (NE, across the bar), v = -x sin + y cos (NW, along the bar).
  u-profile v0 v1 zlo zhi u0 u1     -> point density per 0.25 m bin of u (find wall lines)
  v-profile u0 u1 zlo zhi v0 v1     -> same along v
"""
import json, math, sys
from pathlib import Path
import numpy as np
TH = 42.9
REF = Path(__file__).resolve().parents[1] / "ref.json"
npy = Path(__file__).with_name("_pts.npy")
if npy.exists():
    P = np.load(npy)
else:
    P = np.array(json.load(open(REF))["points"]).reshape(-1, 3); np.save(npy, P)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
a = sys.argv[1:]
if a[0] in ("u-profile", "v-profile"):
    w0, w1, zlo, zhi, a0, a1 = map(float, a[1:7])
    A, W = (U, V) if a[0] == "u-profile" else (V, U)
    m = (W >= w0) & (W <= w1) & (Z >= zlo) & (Z <= zhi) & (A >= a0) & (A <= a1)
    b = np.arange(a0, a1 + 0.25, 0.25)
    h, _ = np.histogram(A[m], b)
    for i, hh in enumerate(h):
        zz = Z[m][(A[m] >= b[i]) & (A[m] < b[i + 1])]
        print("%8.2f %4d %s" % (b[i], hh, ("z%.2f..%.2f" % (zz.min(), zz.max())) if hh else ""))
if a[0] == "vrun":
    # vrun u0 u1 v0 v1 [step]: p90 z per v slice (runs of equal level along the bar)
    u0, u1, v0, v1 = map(float, a[1:5]); st = float(a[5]) if len(a) > 5 else 0.5
    m0 = (U >= u0) & (U <= u1) & (V >= v0) & (V <= v1)
    for vv in np.arange(v0, v1, st):
        m = m0 & (V >= vv) & (V < vv + st)
        if m.sum() > 2:
            print("v %7.2f n %3d p50 %6.2f p90 %6.2f max %6.2f" % (vv, m.sum(), np.median(Z[m]), np.percentile(Z[m], 90), Z[m].max()))
