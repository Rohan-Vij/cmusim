"""Fit z = a + b*v planes (slope along v only, ridge along u) to roof points in a box, iteratively trimmed.
args: u0 u1 v0 v1 [zmin]"""
import sys, numpy as np
sys.path.insert(0, 'blender/reference/filmore_4631_4633/src')
from grid import u, v, z
u0, u1, v0, v1 = [float(x) for x in sys.argv[1:5]]
zmin = float(sys.argv[5]) if len(sys.argv) > 5 else 7
m = (u >= u0) & (u <= u1) & (v >= v0) & (v <= v1) & (z > zmin)
U, V, Z = u[m], v[m], z[m]
keep = np.ones(len(Z), bool)
for it in range(6):
    A = np.c_[np.ones(keep.sum()), U[keep], V[keep]]
    c, *_ = np.linalg.lstsq(A, Z[keep], rcond=None)
    r = Z - (c[0] + c[1]*U + c[2]*V)
    keep = np.abs(r) < max(0.15, 2.5*np.median(np.abs(r[keep])))
print('n %d/%d  z = %.3f + %.4f u + %.4f v   med|res| %.3f' % (keep.sum(), len(Z), c[0], c[1], c[2], np.median(np.abs(r[keep]))))
