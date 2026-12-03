"""Scobell House gable roof: least-squares slope planes + ridge + eave z on raw lidar (frame G, TH from env, 28.96).
Ridge runs along u (the long axis, ENE); N slope is v > ridge, S slope v < ridge.
uv run --project ../../../pipeline python src/roofplanes.py"""
import math, os
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(os.environ.get("TH", "28.96"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
U0, U1 = 220.5, 255.5
clean = (U > U0) & (U < U1) & ~((U > 238.5) & (U < 245) & (V > -592.5))     # tree crown over the N eave
sol3 = {}
for name, va, vb in (("N", -596.9, -591.6), ("S", -602.4, -598.1)):
    k = clean & (V > va) & (V < vb) & (Z > 34.5)
    A = np.c_[U[k], V[k], np.ones(k.sum())]
    p, *_ = np.linalg.lstsq(A, Z[k], rcond=None)
    r = Z[k] - A @ p
    k2 = np.abs(r) < 0.25
    p, *_ = np.linalg.lstsq(A[k2], Z[k][k2], rcond=None); r = Z[k][k2] - A[k2] @ p
    print(name, "3D plane dz/du %.4f dz/dv %.4f (%.1f deg) rms %.3f n %d  gradient azimuth off v-axis %.2f deg"
          % (p[0], p[1], math.degrees(math.atan(abs(p[1]))), r.std(), k2.sum(), math.degrees(math.atan2(p[0], p[1]))))
    A = np.c_[V[k], np.ones(k.sum())]
    q, *_ = np.linalg.lstsq(A, Z[k], rcond=None); r = Z[k] - A @ q
    k2 = np.abs(r) < 0.25
    q, *_ = np.linalg.lstsq(A[k2], Z[k][k2], rcond=None); r = Z[k][k2] - A[k2] @ q
    print(name, "2D slope %.4f (%.1f deg) z0 %.3f rms %.3f n %d" % (q[0], math.degrees(math.atan(abs(q[0]))), q[1], r.std(), k2.sum()))
    sol3[name] = q
N, S = sol3["N"], sol3["S"]
vR = (S[1] - N[1]) / (N[0] - S[0]); zR = N[0] * vR + N[1]
print("ridge v %.3f z %.3f" % (vR, zR))
k = clean & (abs(V - vR) < 0.4)
print("raw ridge pts p50/p95/p99", np.percentile(Z[k], [50, 95, 99]).round(2))
for u in np.arange(U0, U1, 4):
    k = (abs(V - vR) < 0.5) & (U > u) & (U < u + 4)
    if k.sum(): print("ridge u %.0f  p95 %.2f n %d" % (u, np.percentile(Z[k], 95), k.sum()))
