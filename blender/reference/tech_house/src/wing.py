# Fits the low hip roof of the E wing (grid G): z = min(E, N, S planes); prints planes, residuals, edges.
import numpy as np
U, V, Z = np.load('blender/reference/tech_house/src/_uv.npy').T
m = (U > 405.6) & (U < 409.7) & (V > -615.2) & (V < -604.3) & (Z > 27.5) & (Z < 29.1)
u, v, z = U[m], V[m], Z[m]
# exclude main-roof eave points sitting over the wing
def fit(s):
    A = np.c_[np.ones(s.sum()), u[s], v[s]]; zz = z[s]; k = np.ones(len(zz), bool)
    for _ in range(5):
        c, *_ = np.linalg.lstsq(A[k], zz[k], rcond=None); r = zz - A @ c; k = np.abs(r) < max(0.06, 2.5 * np.median(np.abs(r[k])))
    return c, k.sum(), len(zz), np.median(np.abs(r[k]))
for it in range(4):
    if it == 0:
        sE = (u > 406.8) & (v < -607.5) & (v > -612.5); sN = (v > -606.5) & (u < 408); sS = (v < -613.5) & (u < 408)
    else:
        zs = np.c_[pE(u, v), pN(u, v), pS(u, v)]; k = zs.argmin(1); sE, sN, sS = k == 0, k == 1, k == 2
    (cE, *iE), (cN, *iN), (cS, *iS) = fit(sE), fit(sN), fit(sS)
    pE = lambda uu, vv, c=cE: c[0] + c[1] * uu + c[2] * vv
    pN = lambda uu, vv, c=cN: c[0] + c[1] * uu + c[2] * vv
    pS = lambda uu, vv, c=cS: c[0] + c[1] * uu + c[2] * vv
for nm, c, i in (('E', cE, iE), ('N', cN, iN), ('S', cS, iS)):
    print(nm, 'z = %.3f %+.4f u %+.4f v' % tuple(c), i)
mod = np.min(np.c_[pE(u, v), pN(u, v), pS(u, v)], 1); r = z - mod
print('resid med %.3f p95 %.3f n %d' % (np.median(np.abs(r)), np.percentile(np.abs(r), 95), len(r)))
for uu in (405.6, 406.5, 408, 409.6):
    print('u', uu, ' '.join('v%.1f:%.2f' % (vv, min(pE(uu, vv), pN(uu, vv), pS(uu, vv))) for vv in (-604.35, -606, -608, -610, -612, -614, -615.1)))
