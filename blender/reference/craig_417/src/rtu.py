# Edges, roof plane and rooftop-unit components for craig_417 from src/_pts.npy (grid G, h = Z - 5.44).
#   uv run --project pipeline python blender/reference/craig_417/src/rtu.py
import numpy as np
from scipy import ndimage
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
u, v, h = np.load(f"{ROOT}/blender/reference/craig_417/src/_pts.npy").T
SPLIT = -32.30
# ---- north wall: max v of returns h > 11 per 1 m u strip ----
import sys
print("north edge (max v of h>11, u strips):")
for a in np.arange(0, 18, 1.0):
    m = (u >= a) & (u < a + 1) & (v > -18) & (v < -15) & (h > 11)
    print(f"  u {a:4.1f} maxv {np.sort(v[m])[-3:].round(2) if m.any() else '-'}")
# ---- front: min u of returns h > 11.5 per 2 m v strip; parapet band ----
print("front (min u of h>11.5; parapet h>13 u range):")
for b in np.arange(-33, -17, 2.0):
    m = (v >= b) & (v < b + 2) & (u > -1) & (u < 4) & (h > 11.5)
    mp = m & (h > 13.0)
    print(f"  v {b:5.1f} minu {np.sort(u[m])[:3].round(2)}  parapet u {u[mp].min():.2f}..{u[mp].max():.2f} top p50 {np.median(h[mp]):.2f} p90 {np.percentile(h[mp],90):.2f}")
# ---- rear edge: max u of h>11.8 returns (our roof / parapet) per 1 m v strip ----
print("rear:")
for b in np.arange(-34, -17, 1.0):
    m = (v >= b) & (v < b + 1) & (u > 13) & (u < 19.5) & (h > 12.3) & (h < 12.8)
    m2 = (v >= b) & (v < b + 1) & (u > 13) & (u < 20)
    gap = np.sort(u[m2]); d = np.diff(gap); k = d.argmax() if len(d) else 0
    print(f"  v {b:5.1f} parapet-band u p90 {np.percentile(u[m],95) if m.sum()>3 else 0:6.2f}  biggest u-gap {gap[k]:.2f}->{gap[k+1]:.2f}" if len(d) else f"  v {b}")
# ---- roof plane ----
m = (u > 3) & (u < 15) & (v > -32.3) & (v < -18) & (h > 11.7) & (h < 12.6)
A = np.c_[np.ones(m.sum()), u[m], v[m]]
for it in range(3):
    co, *_ = np.linalg.lstsq(A, h[m], rcond=None)
    r = h[m] - A @ co
    keep = np.abs(r) < 0.12
    A, hm = A[keep], h[m][keep]
    m_idx = np.where(m)[0][keep]; m = np.zeros_like(m); m[m_idx] = True
print("roof plane h = %.4f + %.5f u + %.5f v ; n %d med|res| %.3f" % (co[0], co[1], co[2], m.sum(), np.median(np.abs(h[m] - (co[0] + co[1]*u[m] + co[2]*v[m])))))
roof = lambda uu, vv: co[0] + co[1] * uu + co[2] * vv
# ---- rooftop units ----
C = 0.25
U0, U1, V0, V1 = 2.6, 18.0, SPLIT, -17.0
nu, nv = int((U1 - U0) / C), int((V1 - V0) / C)
R = np.full((nv, nu), -9.0)
sel = (u >= U0) & (u < U0 + nu * C - 1e-6) & (v >= V0) & (v < V0 + nv * C - 1e-6)
iu = ((u[sel] - U0) / C).astype(int); iv = ((v[sel] - V0) / C).astype(int)
dh = h[sel] - roof(u[sel], v[sel])
np.maximum.at(R, (iv, iu), dh)
lab, n = ndimage.label(R > 0.45)
for k in range(1, n + 1):
    jj, ii = np.where(lab == k)
    if len(jj) < 3: continue
    vals = R[jj, ii]
    print(f"  unit {k:2d}: u {U0+ii.min()*C:5.2f}..{U0+(ii.max()+1)*C:5.2f} v {V0+jj.min()*C:6.2f}..{V0+(jj.max()+1)*C:6.2f} cells {len(jj):3d} dh p50 {np.median(vals):.2f} p90 {np.percentile(vals,90):.2f} max {vals.max():.2f}")
# ---- cornice / parapet heights at the front ----
for lo, hi in [(0.3, 0.9), (0.9, 1.3), (1.3, 1.8), (1.8, 2.4), (2.4, 3.0)]:
    m = (u >= lo) & (u < hi) & (v > SPLIT) & (v < -17.2) & (h > 11)
    print(f"  front u {lo}..{hi}: n {m.sum()} h p10 {np.percentile(h[m],10):.2f} p50 {np.median(h[m]):.2f} p90 {np.percentile(h[m],90):.2f}")
# ---- rear step ----
for b in np.arange(-27.5, -24.0, 0.25):
    m = (v >= b) & (v < b + 0.25) & (u > 15) & (u < 18.5) & (h > 11.9) & (h < 13)
    print(f"  v {b:6.2f} max u (h 11.9-13) {u[m].max() if m.any() else 0:.2f}")
