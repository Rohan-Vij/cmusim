"""Review check (read-only): raw lidar (src/_pts.npy, grid G, h = z - 19.76) against the model's roof planes and wall
lines. Run from blender/reference/forbes_5216: uv run --project ../../../pipeline python -I renders/review/lidar_fit.py"""
import numpy as np
P = np.load("src/_pts.npy"); u, v, h = P[:, 0], P[:, 1], P[:, 2]
ws = lambda u, v: 6.252 + 0.5083 * u - 0.0185 * v
es = lambda u, v: 10.838 - 0.5163 * u + 0.0147 * v
wt = lambda u, v: 6.471 - 0.0035 * u - 0.7283 * np.abs(v - 3.38)
def rep(name, m, model):
    r = h[m] - model[m]; k = np.abs(r) < 1.0
    print(f"{name:12s} n {m.sum():4d} in±1m {k.sum():4d} median {np.median(r[k]):+.3f} p5 {np.percentile(r[k],5):+.3f} p95 {np.percentile(r[k],95):+.3f} out>1m {(~k).sum()}")
main = (u > 0.45) & (u < 8.5) & (v > -1.45) & (v < 6.9) & ~((u > 7.9) & (u < 9.2) & (v > 2.8) & (v < 4.1)) & (h > 5)
rep("main W", main & (u < 4.3), ws(u, v)); rep("main E", main & (u > 4.7), es(u, v))
wing = (u > 8.7) & (u < 13.35) & (v > -0.2) & (v < 6.9) & (h > 3.5) & ~((u < 9.2) & (v > 2.8) & (v < 4.1))
rep("wing", wing, wt(u, v))
pent = (u > -0.15) & (u < 0.35) & (v > -1.2) & (v < 6.7) & (h > 3) & (h < 4.8)
rep("pent W", pent, 3.798 + 0.8036 * u)
hood = (u > 8.2) & (u < 9.7) & (v > -1.5) & (v < -0.1) & (h > 3) & (h < 5)
rep("hood", hood, 7.573 - 0.3846 * u - 0.0204 * v)
ch = (u > 7.9) & (u < 9.2) & (v > 2.8) & (v < 4.1) & (h > 6.9)
print("chimney n", ch.sum(), "h p50 %.2f max %.2f (model top 7.52)" % (np.median(h[ch]), h[ch].max()))
