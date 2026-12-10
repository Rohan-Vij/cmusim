# Least-squares roof plane over a G-rect: python fit.py u0 u1 v0 v1 zlo zhi
import json, math, sys, os
import numpy as np
TH = 4.96
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c_ + P[:, 1] * s_; V = -P[:, 0] * s_ + P[:, 1] * c_; Z = P[:, 2]
u0, u1, v0, v1, zlo, zhi = map(float, sys.argv[1:7])
k = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > zlo) & (Z < zhi)
uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
A = np.c_[np.ones(k.sum()), U[k] - uc, V[k] - vc]
for it in range(3):
    sol, *_ = np.linalg.lstsq(A, Z[k], rcond=None)
    r = Z[k] - A @ sol
    m = np.abs(r) < max(3 * np.median(np.abs(r)), 0.05)
    if it < 2:
        A2, Z2 = A[m], Z[k][m]
        sol, *_ = np.linalg.lstsq(A2, Z2, rcond=None)
r = Z[k] - A @ sol
print(f"n={k.sum()} z = {sol[0]:.3f} + {sol[1]:.4f}(u-{uc:.2f}) + {sol[2]:.4f}(v-{vc:.2f})  |r| med {np.median(np.abs(r)):.3f} p95 {np.percentile(np.abs(r),95):.3f}")
print("percentiles z", np.percentile(Z[k], [5, 25, 50, 75, 95]).round(2))
