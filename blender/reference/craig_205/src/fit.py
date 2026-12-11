"""Plane fits for 205 S Craig St in grid G (rotated 4.957 deg CCW from world)."""
import sys, numpy as np
sys.path.insert(0, 'blender/reference/craig_205/src')
from grid import u, v, z
def box(u0, u1, v0, v1, z0=-99, z1=99):
    return (u >= u0) & (u < u1) & (v >= v0) & (v < v1) & (z >= z0) & (z < z1)
def fit(m, axis, label):
    x = (u if axis == 'u' else v)[m]; zz = z[m]
    for it in range(6):
        A = np.c_[np.ones_like(x), x]; c, *_ = np.linalg.lstsq(A, zz, rcond=None)
        r = zz-A@c; keep = np.abs(r) < max(0.10, 2.5*np.median(np.abs(r)))
        x, zz = x[keep], zz[keep]
    print(f'{label:24s} n={len(x):4d} z = {c[0]:.3f} + {c[1]:.4f}*{axis}  slope={np.degrees(np.arctan(abs(c[1]))):.1f}deg  resid_med={np.median(np.abs(r[keep])):.3f}')
    return c
def fit3(m, label):
    uu, vv, zz = u[m], v[m], z[m]
    for it in range(6):
        A = np.c_[np.ones_like(uu), uu, vv]; c, *_ = np.linalg.lstsq(A, zz, rcond=None)
        r = zz-A@c; keep = np.abs(r) < max(0.10, 2.5*np.median(np.abs(r)))
        uu, vv, zz = uu[keep], vv[keep], zz[keep]
    print(f'{label:24s} n={len(uu):4d} z = {c[0]:.3f} + {c[1]:.4f}u + {c[2]:.4f}v  resid_med={np.median(np.abs(r[keep])):.3f}')
    return c
def inter(c1, c2): s = (c2[0]-c1[0])/(c1[1]-c2[1]); return s, c1[0]+c1[1]*s
if __name__ == '__main__':
    S = fit(box(-257, -255.5, 145.8, 149.2, 14.5, 19), 'v', 'S slope (u -257..-255.5)')
    S2 = fit(box(-251, -248.5, 145.8, 149.2, 14.5, 19), 'v', 'S slope (u -251..-248.5)')
    S3 = fit3(box(-258, -248.5, 145.8, 149.2, 14.5, 19) & ~box(-255.3, -251.3, 140, 160), 'S slope 3d')
    N = fit(box(-261, -255.5, 150.2, 152.3, 14.5, 19), 'v', 'N slope W')
    N2 = fit(box(-251, -247, 150.2, 152.3, 14.5, 19), 'v', 'N slope E')
    N3 = fit3(box(-261, -247, 150.2, 152.3, 14.5, 19) & ~box(-255.3, -251.3, 140, 160), 'N slope 3d')
    print('ridge v=%.2f z=%.2f' % inter(S, N))
    E = fit(box(-248.3, -246.3, 147.5, 151.5, 15, 19), 'u', 'E hip')
    W = fit(box(-260.7, -258.3, 146.3, 148.8, 14.5, 18.5), 'u', 'W hip (S half)')
    W3 = fit3(box(-260.7, -258.3, 146.3, 149.0, 14.5, 18.5), 'W hip 3d')
    XW = fit(box(-254.8, -253.4, 145.8, 153, 16.6, 18), 'u', 'cross W slope')
    XE = fit(box(-253.1, -251.8, 145.8, 153, 16.6, 18), 'u', 'cross E slope')
    print('cross ridge u=%.2f z=%.2f' % inter(XW, XE))
    F = fit3(box(-265.5, -261.5, 146.3, 152.6, 13.8, 14.4), 'front flat roof')
