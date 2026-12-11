# Least-squares planes of the low flat-top roof of 4615 Filmore St (grid G, h above 4.45), chimneys excluded,
# plus the rear deck extent. Prints h = a + b u + c v per region.
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/filmore_4615/src/_pts.npy")
u, v, h = P.T
chim = (((u < 0.6) & (((v > -0.4) & (v < 0.9)) | ((v > 4.8) & (v < 6.3)))) |
        ((u > 6.4) & (((v > 0.3) & (v < 2.1)) | ((v > 5.4) & (v < 6.7)))))
top = (u > -0.3) & (u < 7.1) & (h > 10.6) & (h < 11.6) & ~chim
def fit(name, k):
    A = np.c_[np.ones(k.sum()), u[k], v[k]]
    co, *_ = np.linalg.lstsq(A, h[k], rcond=None)
    r = h[k] - A @ co
    print(name, "n", k.sum(), "h = %.3f + %.4f u + %.4f v" % tuple(co), "med|r| %.3f p90|r| %.3f" % (np.median(abs(r)), np.percentile(abs(r), 90)))
    return co
F = fit("flat all", top & (v > -1.2) & (v < 7.8))
S = fit("front slope", top & (v > -1.2) & (v < 3.0))
N = fit("rear slope", top & (v > 3.6) & (v < 7.8))
vr = (N[0] - S[0] + (N[1] - S[1]) * 3.5) / (S[2] - N[2])
print("ridge v %.2f h %.3f" % (vr, S[0] + S[1] * 3.5 + S[2] * vr))
for vv in (-1.35, 7.95):
    co = S if vv < vr else N
    print("edge v %.2f h %.3f" % (vv, co[0] + co[1] * 3.5 + co[2] * vv))
for b in np.arange(-1.25, 8, 0.5):
    k = top & (v >= b) & (v < b + 0.5)
    print("  v %.2f med h %.3f n %d" % (b + 0.25, np.median(h[k]), k.sum()))
d = (h > 4.4) & (h < 5.0) & (v > 8.3) & (v < 10.4)
print("deck h 4.4-5.0: u %.2f..%.2f (p2 %.2f p98 %.2f) v %.2f..%.2f med h %.2f n %d" % (u[d].min(), u[d].max(), *np.percentile(u[d], [2, 98]), v[d].min(), v[d].max(), np.median(h[d]), d.sum()))
r = (h > 5.3) & (h < 6.0) & (v > 8.3) & (v < 10.4)
print("rail h 5.3-6.0:", sorted(zip(u[r].round(2), v[r].round(2), h[r].round(2))))
