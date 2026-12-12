"""Robust plane fits z = a + b*(u-u0) + c*(v-v0) over rectangles in a rotated frame.
cd pipeline && uv run python ../blender/reference/pittsburgh_golf_club/src/fit.py <th> "name:u0,u1,v0,v1" ...
Prints n, plane coefficients (slopes along u and v), z at the 4 corners and the residual spread."""
import json, sys, math
from pathlib import Path
import numpy as np
D = Path(__file__).resolve().parents[1]
r = json.load(open(D / "ref.json"))
th = math.radians(float(sys.argv[1])); C, S = math.cos(th), math.sin(th)
P = np.array(r["points"]).reshape(-1, 3)
U = P[:, 0] * C + P[:, 1] * S; V = -P[:, 0] * S + P[:, 1] * C
for spec in sys.argv[2:]:
    name, b = spec.split(":"); u0, u1, v0, v1 = map(float, b.split(","))
    m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
    u, v, z = U[m] - u0, V[m] - v0, P[m, 2]
    keep = np.ones(len(z), bool)
    for _ in range(6):
        A = np.c_[np.ones(keep.sum()), u[keep], v[keep]]
        co, *_ = np.linalg.lstsq(A, z[keep], rcond=None)
        res = z - (co[0] + co[1] * u + co[2] * v)
        s = max(np.median(np.abs(res[keep])) * 3, 0.08)
        keep = np.abs(res) < s
    a, bu, bv = co
    zc = [a + bu * du + bv * dv for du, dv in ((0, 0), (u1 - u0, 0), (0, v1 - v0), (u1 - u0, v1 - v0))]
    print(f"{name:10s} n{m.sum():5d} kept {keep.mean():.2f}  slope_u {bu:+.3f} slope_v {bv:+.3f}  z(u0v0) {zc[0]:.2f} (u1v0) {zc[1]:.2f} (u0v1) {zc[2]:.2f} (u1v1) {zc[3]:.2f}  mad {np.median(np.abs(res[keep])):.3f}")
