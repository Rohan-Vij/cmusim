"""Review check: raw lidar vs the model roof planes, eaves, rakes and wall faces (grid G, TH 28.96).
Run from blender/reference/scobell_house: uv run --project ../../../pipeline python -I renders/review/lidar_fit.py"""
import numpy as np, math
P = np.load("src/_pts.npy"); th = math.radians(28.96); c, s = math.cos(th), math.sin(th)
x, y, z = P[:, 0], P[:, 1], P[:, 2]; u = x * c + y * s; v = -x * s + y * c
VR, RZ, SN, SS = -597.10, 38.13, 0.5018, 0.4969
def model(v): return np.where(v > VR, RZ - SN * (v - VR), RZ - SS * (VR - v))
# roof: inside the eaves/rakes, off the ridge band, off the N-eave crown (u 235-248, v > -593), z > 34.5
m = (u > 221.2) & (u < 257.7) & (v > -602.8) & (v < -591.4) & (np.abs(v - VR) > 0.4) & (z > 34.5) \
    & ~((u > 234.5) & (u < 248.5) & (v > -593.5)) \
    & ~((u > 229.7) & (u < 236.7) & (v > -598.8) & (v < -597.3)) & ~((u > 238.8) & (u < 239.8) & (v > -598.5) & (v < -597.7))
r = z[m] - model(v[m])
for side, mm in (("N", v[m] > VR), ("S", v[m] < VR)):
    rr = r[mm]; out = int((np.abs(rr) >= 1.0).sum()); rr = rr[np.abs(rr) < 1.0]
    print(side, len(rr), "median %.3f p5 %.3f p95 %.3f" % (np.median(rr), np.percentile(rr, 5), np.percentile(rr, 95)), "outliers>1", out)
for u0 in range(221, 258, 6):
    mm = (u[m] >= u0) & (u[m] < u0 + 6); rr = r[mm]; rr = rr[np.abs(rr) < 1.0]
    if len(rr): print("u", u0, len(rr), "%.3f" % np.median(rr))
mr = (np.abs(v - VR) < 0.4) & (u > 222) & (u < 257) & (z > 37) & ~((u > 234.5) & (u < 248.5))
print("ridge pts", mr.sum(), "p50 %.2f p95 %.2f max %.2f (model 38.13, cap top 38.17)" % (np.percentile(z[mr], 50), np.percentile(z[mr], 95), z[mr].max()))
for nm, cond, a, mv in (
    ("N eave v", (v > -591.8) & (v < -590.5) & (z > 34.3) & (z < 35.6) & ~((u > 234.5) & (u < 258)), v, -591.15),
    ("S eave v", (v < -602.5) & (v > -604) & (z > 34.3) & (z < 35.6), v, -603.06),
    ("W rake u", (u < 221.4) & (u > 220) & (z > 35.3) & (z < 38.3) & (np.abs(v - VR) > 0.5), u, 220.85),
    ("E rake u", (u > 257.5) & (u < 259) & (z > 35.3) & (z < 38.3), u, 258.02)):
    if cond.sum(): print(nm, cond.sum(), "p5/p50/p95", np.round(np.percentile(a[cond], [5, 50, 95]), 2), "model", mv)
for nm, cond, a, mv in (
    ("N wall v", (v > -593) & (v < -591.4) & (z > 27) & (z < 34.5) & (u > 223) & (u < 234), v, -592.15),
    ("S wall v", (v < -601.3) & (v > -603) & (z > 27) & (z < 34.5) & (u > 223) & (u < 256), v, -602.05),
    ("W wall u", (u > 221) & (u < 222.6) & (z > 27) & (z < 35) & (v > -596) & (v < -592.6), u, 221.75),
    ("E wall u", (u > 256.3) & (u < 258) & (z > 27) & (z < 35) & (v > -601.5) & (v < -592.6), u, 257.10)):
    if cond.sum(): print(nm, cond.sum(), "p10/p50/p90", np.round(np.percentile(a[cond], [10, 50, 90]), 2), "massing", mv, "skin +0.06")
# N-wall object at the E end, profile out from the wall
o = (u > 252) & (u < 256) & (v > -592) & (v < -588.5) & (z < 28.5) & (z > 25)
for v0 in np.arange(-592, -588.5, 0.5):
    mm = o & (v >= v0) & (v < v0 + 0.5)
    if mm.sum(): print("Nobj v %.1f n %d z p10/p50/p90" % (v0, mm.sum()), np.round(np.percentile(z[mm], [10, 50, 90]), 2), "u", np.round([u[mm].min(), u[mm].max()], 2))
# W gable fire escape
fe = (u > 219.8) & (u < 221.6) & (z > 25) & (z < 35)
for v0 in np.arange(-601.5, -595.5, 0.5):
    mm = fe & (v >= v0) & (v < v0 + 0.5)
    if mm.sum(): print("FE v %.1f n %d z" % (v0, mm.sum()), np.round(np.sort(z[mm])[::max(1, mm.sum() // 8)], 1))
