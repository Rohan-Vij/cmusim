"""Plane fits for 203 S Craig St in grid G (rotated 4.957 deg CCW from world)."""
import sys, numpy as np
sys.path.insert(0, 'blender/reference/craig_203/src')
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
