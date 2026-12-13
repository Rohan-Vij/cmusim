"""Plane fits for the craig_201 roof (grid G). Prints z = a + b*u + c*v (3D) and z = a + c*v (2D) per region."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grid import u, v, z

def fit(name, boxes, zlo=-99, zhi=99, axis='v'):
    m = np.zeros(len(z), bool)
    for (u0, u1, v0, v1) in boxes:
        m |= (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    m &= (z >= zlo) & (z < zhi)
    U, V, Z = u[m], v[m], z[m]
    for it in range(3):
        A = np.c_[np.ones(len(Z)), U, V]
        c, *_ = np.linalg.lstsq(A, Z, rcond=None)
        r = Z - A @ c
        k = np.abs(r) < max(3*np.median(np.abs(r)), 0.08)
        U, V, Z = U[k], V[k], Z[k]
    s = V if axis == 'v' else U
    A2 = np.c_[np.ones(len(Z)), s]
    c2, *_ = np.linalg.lstsq(A2, Z, rcond=None)
    print(f'{name}: n={len(Z)} 3D z={c[0]:.3f}{c[1]:+.4f}u{c[2]:+.4f}v | 2D z={c2[0]:.3f}{c2[1]:+.4f}{axis} '
          f'med|res|={np.median(np.abs(Z-A2@c2)):.3f}')
    return c2

if __name__ == '__main__':
    N = fit('main N', [(-252.4, -250.2, 169.0, 172.3), (-243.3, -240.0, 169.0, 172.3), (-237.3, -236.0, 169.0, 172.3)])
    S = fit('main S', [(-258.8, -254.3, 165.0, 168.3), (-246.3, -244.5, 165.0, 168.3), (-250.5, -236.0, 167.0, 168.3)])
    # ridge = intersection
    vr = (N[0]-S[0])/(S[1]-N[1]); print('ridge v', round(vr, 3), 'z', round(S[0]+S[1]*vr, 3))
    for zz in (15.1, 15.15):
        print('eave', zz, 'S v', round((zz-S[0])/S[1], 3), 'N v', round((zz-N[0])/N[1], 3))
    W = fit('Ngable W', [(-249.6, -247.0, 171.0, 173.1)], axis='u')
    E = fit('Ngable E', [(-246.5, -243.8, 171.0, 173.1)], axis='u')
    ur = (E[0]-W[0])/(W[1]-E[1]); print('N gable ridge u', round(ur, 3), 'z', round(W[0]+W[1]*ur, 3))
    W = fit('Sgable W', [(-249.8, -248.8, 164.9, 166.3)], axis='u')
    E = fit('Sgable E', [(-248.4, -246.3, 164.9, 166.3)], axis='u')
    ur = (E[0]-W[0])/(W[1]-E[1]); print('S gable ridge u', round(ur, 3), 'z', round(W[0]+W[1]*ur, 3))
