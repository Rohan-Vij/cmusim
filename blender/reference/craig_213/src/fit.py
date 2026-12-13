"""Least-squares plane z = a + b*u + c*v over returns in a G box. args: u0 u1 v0 v1 zlo zhi [quad]"""
import sys, numpy as np
sys.path.insert(0, 'blender/reference/craig_213/src')
from grid import u, v, z
u0, u1, v0, v1, zlo, zhi = [float(a) for a in sys.argv[1:7]]
quad = len(sys.argv) > 7
m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= zlo) & (z < zhi)
U, V, Z = u[m], v[m], z[m]
for it in range(3):
    A = np.c_[np.ones_like(U), U, V] if not quad else np.c_[np.ones_like(U), U, U*U, V]
    c, *_ = np.linalg.lstsq(A, Z, rcond=None)
    r = Z - A @ c
    k = np.abs(r) < max(0.1, 3*np.median(np.abs(r)))
    U, V, Z = U[k], V[k], Z[k]
print('n', len(Z), 'coef', np.round(c, 5), 'med|res|', round(float(np.median(np.abs(r[k]))), 3))
