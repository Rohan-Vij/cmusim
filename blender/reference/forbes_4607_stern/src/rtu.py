# Joseph Stern Building (forbes_4607_stern): rooftop-object clusters. Residual over the two roof planes > 0.3 m on a
# 0.25 m grid, 8-connected components; prints bbox (grid G), returns, Z p50 / p90 / max. Run after prof.py.
import numpy as np
from scipy import ndimage
A = np.load(__file__.replace("rtu.py", "_pts.npy")); u, v, z = A.T
def roof(uu, vv):
    return np.where(vv < 16.70, 17.3825 + 0.0025 * uu - 0.0239 * vv, 15.6507 - 0.0194 * uu - 0.0004 * vv)
U0, U1, V0, V1, R = -22.4, -9.3, 0.7, 26.4, 0.25
m = (u > U0) & (u < U1) & (v > V0) & (v < V1)
res = z - roof(u, v)
nu, nv = int((U1 - U0) / R) + 1, int((V1 - V0) / R) + 1
occ = np.zeros((nv, nu), bool)
sel = m & (res > 0.30) & (res < 4)
ii = ((u[sel] - U0) / R).astype(int); jj = ((v[sel] - V0) / R).astype(int)
occ[jj, ii] = True
lab, n = ndimage.label(occ, structure=np.ones((3, 3)))
out = []
for k in range(1, n + 1):
    js, is_ = np.where(lab == k)
    a0, a1 = U0 + is_.min() * R, U0 + (is_.max() + 1) * R
    b0, b1 = V0 + js.min() * R, V0 + (js.max() + 1) * R
    q = sel & (u >= a0) & (u < a1) & (v >= b0) & (v < b1)
    if q.sum() < 4:
        continue
    out.append((a0, a1, b0, b1, q.sum(), *np.percentile(z[q], [50, 90, 100])))
for o in sorted(out, key=lambda o: (o[2], o[0])):
    print("u %6.2f..%6.2f v %5.2f..%5.2f n %3d  Z p50 %.2f p90 %.2f max %.2f" % o)
