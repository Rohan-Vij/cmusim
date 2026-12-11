# Plane fits, extents and wall lines for forbes_5222_5224 (grid G, h = z - 20.61). Needs src/_pts.npy from prof.py.
#   cd pipeline && uv run python ../blender/reference/forbes_5222_5224/src/fit.py
import numpy as np
A = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_5222_5224/src/_pts.npy")
u, v, h = A[:, 0], A[:, 1], A[:, 2]


def fit(nm, m):
    X = np.c_[np.ones(m.sum()), u[m], v[m]]
    c, *_ = np.linalg.lstsq(X, h[m], rcond=None)
    k = abs(h[m] - X @ c) < 0.15
    c, *_ = np.linalg.lstsq(X[k], h[m][k], rcond=None)
    r = h[m] - X @ c
    print(nm, m.sum(), k.sum(), "h = %.3f + %.4f u + %.4f v" % tuple(c), "med|res|", round(np.median(abs(r)), 3))
    return c


def q(nm, m, a):
    print(nm, m.sum(), "min/p2/p50/p98/max", np.round([a[m].min(), *np.percentile(a[m], [2, 50, 98]), a[m].max()], 2))


roof = (v > -0.6) & (v < 10.4) & (h > 6.5)
cr = fit("rear", roof & (u > 0.5) & (u < 6.6) & ~((v > 2.0) & (v < 7.6) & (u < 5.5)) & ~((u > 9) & (u < 11.3) & (v < 0.5)))
cf = fit("front", roof & (u > 7.9) & (u < 13.9) & ~((u > 9.3) & (u < 11.3) & (v < 0.6)) & ~((u > 9.3) & (u < 10.7) & (v > 9.2)))
uR = (cf[0] + cf[2] * 5 - cr[0] - cr[2] * 5) / (cr[1] - cf[1])
print("ridge (v 5) u %.3f h %.3f" % (uR, cr[0] + cr[1] * uR + cr[2] * 5))
fit("dormer", (u > 0.3) & (u < 4.5) & (v > 2.6) & (v < 7.0) & (h > 9.0))
fit("porch", (u > 13.9) & (u < 16.6) & (v > -1.2) & (v < 10.5) & (h > 3.6) & (h < 5))
for nm, m, a in [("SE wall v", (h > 1.7) & (h < 6.8) & (v > -0.7) & (v < 0.4) & (u > 1.8) & (u < 13.0), v),
                 ("NW wall v", (h > 1.5) & (h < 6.8) & (v > 9.5) & (v < 10.5) & (u > 1.8) & (u < 13.0), v),
                 ("rear wall u", (h > 1.5) & (h < 6.9) & (u > 0.8) & (u < 2.0) & (v > 0.5) & (v < 9.5), u),
                 ("front wall u", (h > 4.3) & (h < 6.9) & (u > 12.6) & (u < 13.8) & (v > 0.5) & (v < 9.5), u),
                 ("rear eave u", (h > 6.5) & (h < 8) & (u > -1) & (u < 3) & (((v > 0) & (v < 2)) | ((v > 7.6) & (v < 9.8))), u),
                 ("front eave u", (h > 6.5) & (h < 8) & (u > 11) & (u < 15) & (v > 0) & (v < 9.8), u),
                 ("rake v", (h > 6.5) & (h < 10.5) & (u > 0.4) & (u < 14) & (v > -2) & (v < 11.2), v),
                 ("dormer v", (u > 0.4) & (u < 3.0) & (h > 9.0) & (v > -1) & (v < 10.5), v),
                 ("dormer eave u", (h > 9.0) & (u > -1) & (u < 3) & (v > 3) & (v < 6.8), u),
                 ("porch u", (h > 3.5) & (h < 5) & (u > 14) & (u < 18) & (v > 0) & (v < 9.8), u),
                 ("porch v", (h > 3.6) & (h < 5) & (u > 14.2) & (u < 17.5) & (v > -1.5) & (v < 11.2), v)]:
    q(nm, m, a)
pl = cf[0] + cf[1] * u + cf[2] * v
for nm, m in [("SE chimney", (u > 9.6) & (u < 11.4) & (v > -1) & (v < 1.2) & (h > pl + 0.3)),
              ("NW chimney", (u > 9.6) & (u < 11.2) & (v > 8.5) & (v < 11) & (h > pl + 0.25))]:
    print(nm, m.sum(), "u", np.round([u[m].min(), u[m].max()], 2), "v", np.round([v[m].min(), v[m].max()], 2),
          "h", np.round([h[m].min(), h[m].max()], 2))
