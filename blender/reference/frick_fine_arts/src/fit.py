# analysis helper: robust line fit z = z0 + s * (coord - c0) over a band: axis(u|v band) b0 b1 c0 c1  -> slope, z at c0 and c1
import numpy as np, sys
U = np.load('src/_uvz.npy')
ax = sys.argv[1]; b0, b1, c0, c1 = map(float, sys.argv[2:6])
k = 0 if ax == 'u' else 1; o = 1 - k
A = U[(U[:, k] >= b0) & (U[:, k] < b1) & (U[:, o] >= min(c0, c1)) & (U[:, o] <= max(c0, c1))]
x, z = A[:, o], A[:, 2]
m = np.ones(len(x), bool)
for _ in range(5):
    p = np.polyfit(x[m], z[m], 1); r = z - np.polyval(p, x)
    m = np.abs(r) < max(0.15, 2.5 * np.median(np.abs(r[m])))
print(f'n {m.sum()}/{len(x)} slope {p[0]:+.3f}  z({c0})={np.polyval(p, c0):.2f}  z({c1})={np.polyval(p, c1):.2f}  resid med {np.median(np.abs(r[m])):.3f}')
