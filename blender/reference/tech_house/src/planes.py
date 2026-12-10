# Fits the four hip planes of the main block (grid G) by nearest-eave sectors with iterative outlier rejection.
import numpy as np
U, V, Z = np.load('blender/reference/tech_house/src/_uv.npy').T
E = dict(u0=396.0, u1=407.6, v0=-615.25, v1=-604.75)
m = (U > E['u0'] + 0.2) & (U < E['u1'] - 0.2) & (V > E['v0'] + 0.2) & (V < E['v1'] - 0.2) & (Z > 30.5) & (Z < 33.6)
# exclude chimney + W dormer
m &= ~((U > 401.0) & (U < 402.6) & (V > -611.9) & (V < -610.0))
m &= ~((U < 401.2) & (V > -611.3) & (V < -608.9))
u, v, z = U[m], V[m], Z[m]
d = np.c_[u - E['u0'], E['u1'] - u, v - E['v0'], E['v1'] - v]
sec = d.argmin(1)
names = ['W', 'E', 'S', 'N']
P = {}
for k in range(4):
    s = sec == k
    A = np.c_[np.ones(s.sum()), u[s], v[s]]; zz = z[s]
    keep = np.ones(len(zz), bool)
    for it in range(5):
        c, *_ = np.linalg.lstsq(A[keep], zz[keep], rcond=None)
        r = zz - A @ c
        keep = np.abs(r) < max(0.15, 2.5 * np.median(np.abs(r[keep])))
    P[names[k]] = c
    slope = np.hypot(c[1], c[2])
    print(names[k], 'z = %.3f %+.4f u %+.4f v' % tuple(c), 'n %d/%d' % (keep.sum(), len(zz)),
          'pitch %.1f deg' % np.degrees(np.arctan(slope)), 'med|r| %.3f' % np.median(np.abs(r[keep])))
f = lambda c, uu, vv: c[0] + c[1] * uu + c[2] * vv
for nm, (uu, vv) in dict(Weave=(E['u0'], -610), Eeave=(E['u1'], -610), Seave=(401.8, E['v0']), Neave=(401.8, E['v1'])).items():
    print(nm, round(f(P[nm[0]], uu, vv), 3))
# ridge: W/E planes meet N/S planes
cW, cE, cS, cN = P['W'], P['E'], P['S'], P['N']
# W=E line: u where equal at v=-610
for vv in (-609, -610, -611):
    uu = np.linspace(396, 408, 2401)
    i = np.argmin(np.abs(f(cW, uu, vv) - f(cE, uu, vv))); print('W=E at v', vv, 'u %.2f z %.2f' % (uu[i], f(cW, uu[i], vv)))
for uu in (401, 401.8, 402.5):
    vv = np.linspace(-616, -604, 2401)
    i = np.argmin(np.abs(f(cS, uu, vv) - f(cN, uu, vv))); print('S=N at u', uu, 'v %.2f z %.2f' % (vv[i], f(cS, uu, vv[i])))
np.save('blender/reference/tech_house/src/_planes.npy', np.array([P[n] for n in names]))
