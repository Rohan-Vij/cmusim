# fit an ellipse to the lidar eave edge on tree-free bearings (seen from apex A); python src/ellipse.py
import numpy as np
P = np.load("src/_pts.npy")
A = np.array([-591.6, -279.7])
d = P[:, :2] - A; r = np.hypot(*d.T); b = (np.degrees(np.arctan2(d[:, 0], d[:, 1])) + 360) % 360
m = (r < 15) & (P[:, 2] > 3.0) & (P[:, 2] < 4.4)
E = []
for b0 in np.arange(0, 360, 4.0):
    if 125 <= b0 < 255: continue
    s = m & (b >= b0) & (b < b0 + 4)
    if s.sum() < 4: continue
    e = np.percentile(r[s], 97); th = np.radians(b0 + 2)
    E.append((A[0] + e * np.sin(th), A[1] + e * np.cos(th)))
E = np.array(E)
x, y = E.T
D = np.c_[x * x, x * y, y * y, x, y, np.ones_like(x)]
_, _, V = np.linalg.svd(D); a, bq, c, dd, ee, f = V[-1]
M = np.array([[2 * a, bq], [bq, 2 * c]]); ctr = np.linalg.solve(M, [-dd, -ee])
f0 = f + 0.5 * (dd * ctr[0] + ee * ctr[1])
w, U = np.linalg.eigh(np.array([[a, bq / 2], [bq / 2, c]]))
ax = np.sqrt(-f0 / w)
ang = np.degrees(np.arctan2(U[1, 0], U[0, 0]))
print("centre", ctr.round(2), "semi-axes", ax.round(2), "axis0 angle (deg from +x)", round(ang, 1))
# residual
Q = np.array([[a, bq / 2], [bq / 2, c]])
res = [np.sqrt(-f0 / (p - ctr) @ Q @ (p - ctr)) for p in E]  # scale factor to put p on the ellipse
print("scale residual (1=on ellipse)", np.round(res, 3))
np.save("src/_ellipse.npy", np.r_[ctr, ax, ang])
