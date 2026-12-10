# Cross-section of raw lidar points in frame G: points within a band, binned along the other axis.
# usage: python xsec.py u|v lo hi  a0 a1 step      (band on axis 'u' or 'v' in [lo,hi]; bins along the other axis)
import json, math, os, sys
import numpy as np
TH = 5.71
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c_ + P[:, 1] * s_; V = -P[:, 0] * s_ + P[:, 1] * c_; Z = P[:, 2]
ax = sys.argv[1]; lo, hi, a0, a1, st = map(float, sys.argv[2:7])
B, A = (U, V) if ax == "u" else (V, U)
k = (B >= lo) & (B <= hi)
a = a0
while a < a1:
    m = k & (A >= a) & (A < a + st)
    z = np.sort(Z[m])
    if len(z): print(f"{a:8.2f} n{len(z):4d}  min {z[0]:6.2f} p10 {np.percentile(z,10):6.2f} p50 {np.median(z):6.2f} p90 {np.percentile(z,90):6.2f} max {z[-1]:6.2f}")
    else: print(f"{a:8.2f} -")
    a += st
