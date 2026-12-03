"""Boss House gable roof: least-squares slope planes + ridge + eave z on raw lidar (frame G, TH 29.4).
uv run --project ../../../pipeline python src/roofplanes.py"""
import math
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = 29.4
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
V0, V1 = -604.0, -570.0
clean = (V > V0) & (V < V1) & ~((V > -590) & (V < -583) & (U < 268.5))   # skip chimney
for name, ua, ub in (("W", 265.8, 271.2), ("E", 272.6, 278.0)):
    k = clean & (U > ua) & (U < ub) & (Z > 33)
    if name == "E":
        k &= ~(((V > -585) & (V < -576)) | ((V > -603) & (V < -591))) | (U < 276.5)
    A = np.c_[U[k], np.ones(k.sum())]
    sol, *_ = np.linalg.lstsq(A, Z[k], rcond=None)
    r = Z[k] - A @ sol
    print(name, "slope %.4f (%.1f deg) z0 %.3f rms %.3f n %d" % (sol[0], math.degrees(math.atan(abs(sol[0]))), sol[1], r.std(), k.sum()))
    globals()[name] = sol
# intersection
uR = (E[1] - W[1]) / (W[0] - E[0]); zR = W[0] * uR + W[1]
print("ridge u %.3f z %.3f" % (uR, zR))
k = clean & (abs(U - uR) < 0.4)
print("raw ridge pts p50/p95/max", np.percentile(Z[k], [50, 95, 99]).round(2))
for name, ue in (("W", 265.28), ("E", 278.55)):
    sol = W if name == "W" else E
    print(name, "plane z at eave u %.2f = %.3f" % (ue, sol[0] * ue + sol[1]))
    k = clean & (abs(U - ue) < 0.5) & (Z > 32.5) & (Z < 35)
    if name == "E":
        k &= ~(((V > -585) & (V < -576)) | ((V > -603) & (V < -591)))
    print("   raw pts within 0.5 of eave p5/p50/p95", np.percentile(Z[k], [5, 50, 95]).round(2), k.sum())
# ridge along v (tilt check)
for v in np.arange(-604, -569, 4):
    k = (abs(U - uR) < 0.5) & (V > v) & (V < v + 4)
    print("ridge v %.0f  p95 %.2f" % (v, np.percentile(Z[k], 95)))
