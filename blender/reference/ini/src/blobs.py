"""INI rooftop blobs: points > 0.45 m above the two fitted roof planes, flood-filled on a 0.5 m grid (no scipy)."""
import numpy as np, math
from pathlib import Path
P = np.load(Path(__file__).with_name("_pts.npy"))
c, s = math.cos(math.radians(5.5)), math.sin(math.radians(5.5))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
def roof(u): return np.where(u < -203, 13.84 - (-203 - u) * 0.0285, 13.84 - (u + 203) * 0.027)
m = (U > -218.4) & (U < -186.1) & (V > 127.1) & (V < 147.8)
h = Z - roof(U)
r = 0.5; u0, v0 = -218.4, 127.1
nu, nv = int(32.3 / r) + 1, int(20.7 / r) + 1
G = np.full((nv, nu), -9.)
iu = ((U[m] - u0) / r).astype(int); iv = ((V[m] - v0) / r).astype(int)
np.maximum.at(G, (iv, iu), h[m])
B = G > 0.45
lab = np.zeros_like(B, int); n = 0
for j in range(nv):
    for i in range(nu):
        if B[j, i] and not lab[j, i]:
            n += 1; st = [(j, i)]; lab[j, i] = n
            while st:
                a, b = st.pop()
                for da in (-1, 0, 1):
                    for db in (-1, 0, 1):
                        x, y = a + da, b + db
                        if 0 <= x < nv and 0 <= y < nu and B[x, y] and not lab[x, y]:
                            lab[x, y] = n; st.append((x, y))
for k_ in range(1, n + 1):
    jj, ii = np.where(lab == k_)
    if len(jj) < 2: continue
    uu = u0 + ii * r; vv = v0 + jj * r
    k = m & (U >= uu.min()) & (U < uu.max() + r) & (V >= vv.min()) & (V < vv.max() + r) & (h > 0.45)
    print("blob %d cells %d u %.1f..%.1f v %.1f..%.1f  z p50 %.2f p90 %.2f max %.2f" % (k_, len(jj), uu.min(), uu.max() + r, vv.min(), vv.max() + r, np.median(Z[k]), np.percentile(Z[k], 90), Z[k].max()))
print("roof residual (no blobs) median abs", np.median(np.abs(h[m & (h < 0.45)])), "n", (m & (h < 0.45)).sum())
