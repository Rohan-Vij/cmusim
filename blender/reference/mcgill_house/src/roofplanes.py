"""McGill House gable roof: least-squares slope planes + ridge + eave z on raw lidar (frame G, TH 29.4).
../../../pipeline/.venv/Scripts/python.exe src/roofplanes.py   (run from blender/reference/mcgill_house)"""
import math, sys
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(sys.argv[1]) if len(sys.argv) > 1 else 29.4
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
V0, V1 = -604.5, -569.8
chim = (V > -590.5) & (V < -583.8) & (U > 303.0)                       # E chimney + stacks
trees = (U < 294.6) & (((V > -604.6) & (V < -592.5)) | ((V > -585.5) & (V < -576.5)))   # W crowns over the eave
clean = (V > V0) & (V < V1) & ~chim & ~trees
res = {}
for name, ua, ub in (("W", 293.6, 299.0), ("E", 300.6, 306.0)):
    k = clean & (U > ua) & (U < ub) & (Z > 33)
    A = np.c_[U[k], np.ones(k.sum())]
    sol, *_ = np.linalg.lstsq(A, Z[k], rcond=None)
    r = Z[k] - A @ sol
    # one robust pass: drop > 3 sigma
    m = np.abs(r) < 3 * r.std()
    sol, *_ = np.linalg.lstsq(A[m], Z[k][m], rcond=None)
    r = Z[k][m] - A[m] @ sol
    print(name, "slope %.4f (%.1f deg) z0 %.3f rms %.3f n %d" % (sol[0], math.degrees(math.atan(abs(sol[0]))), sol[1], r.std(), m.sum()))
    res[name] = sol
W, E = res["W"], res["E"]
uR = (E[1] - W[1]) / (W[0] - E[0]); zR = W[0] * uR + W[1]
print("ridge u %.3f z %.3f" % (uR, zR))
k = clean & (abs(U - uR) < 0.4)
print("raw ridge pts p50/p95/p99", np.percentile(Z[k], [50, 95, 99]).round(2))
for name, ue in (("W", 293.30), ("E", 306.35)):
    sol = res[name]
    print(name, "plane z at eave u %.2f = %.3f" % (ue, sol[0] * ue + sol[1]))
    k = clean & (abs(U - ue) < 0.5) & (Z > 32.5) & (Z < 35)
    print("   raw pts within 0.5 of eave p5/p50/p95", np.percentile(Z[k], [5, 50, 95]).round(2), k.sum())
for v in np.arange(-604, -569, 4):
    k = (abs(U - uR) < 0.5) & (V > v) & (V < v + 4)
    print("ridge v %.0f  p95 %.2f" % (v, np.percentile(Z[k], 95)))
# eave scanline flatness (tilt check of TH): E eave extreme per 4 m
for v in np.arange(-604, -569, 4):
    k = clean & (V > v) & (V < v + 4) & (Z > 32.5) & (U > 303)
    if k.sum() > 3: print("E eave v %.0f  u-max(3rd) %.2f" % (v, np.sort(U[k])[-3]))
