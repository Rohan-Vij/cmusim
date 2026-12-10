# Least-squares roof plane z = a + b*u + c*v on raw points in a G-frame box, with iterative outlier trimming,
# plus parapet-top profiles. usage: python roofplane.py
import json, math, os
import numpy as np
TH = 5.71
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c_ + P[:, 1] * s_; V = -P[:, 0] * s_ + P[:, 1] * c_; Z = P[:, 2]
def fit(u0, u1, v0, v1, excl=()):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1)
    for (a0, a1, b0, b1) in excl: m &= ~((U > a0) & (U < a1) & (V > b0) & (V < b1))
    A = np.c_[np.ones(m.sum()), U[m], V[m]]; z = Z[m]; k = np.ones(len(z), bool)
    for _ in range(5):
        co, *_ = np.linalg.lstsq(A[k], z[k], rcond=None); r = z - A @ co
        k = np.abs(r) < max(3 * np.std(r[k]), 0.08)
    print(f"box u {u0}..{u1} v {v0}..{v1}: z = {co[0]:.3f} + {co[1]:.5f} u + {co[2]:.5f} v  rms {np.std(r[k]):.3f}  n {k.sum()}/{len(z)}")
    return co
co = fit(-123, -101.5, 281.5, 294, excl=[(-111.5, -106, 283, 290.5)])
for u in (-125.45, -123, -119.4, -110, -100.6):
    print(f"  plane at u {u}: v 281 {co[0]+co[1]*u+co[2]*281:.2f}  v 294 {co[0]+co[1]*u+co[2]*294:.2f}")
fit(-126.5, -119.8, 282, 289)   # S-section inner roof
fit(-127.0, -119.8, 290.5, 293.8)  # NW bay inner roof
def prof(name, vlo, vhi, ulo, uhi, st=1.0):
    print("==", name)
    u = ulo
    while u < uhi:
        m = (U >= u) & (U < u + st) & (V >= vlo) & (V <= vhi) & (Z > 12)
        z = np.sort(Z[m])
        print(f"  u {u:7.2f}: " + (f"n {len(z):3d} p90 {np.percentile(z,90):.2f} max {z[-1]:.2f}" if len(z) else "-"))
        u += st
prof("S parapet v 279.8..280.4", 279.8, 280.4, -119, -100)
prof("N parapet v 294.6..295.3", 294.6, 295.3, -119, -100)
m = (U >= -101.2) & (U < -100.5) & (Z > 12)
print("E edge band u -101.2..-100.5: p90/max", np.percentile(Z[m], 90), Z[m].max())
