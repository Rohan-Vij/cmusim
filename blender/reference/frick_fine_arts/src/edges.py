# analysis helper: roof-edge positions. For bands along one axis, print the first/last coordinate (along the other)
# where points with z in [zlo, zhi] occur, scanning outward from a seed. args: axis(u|v = band axis) lo hi step  seed  zlo zhi
import numpy as np, sys
U = np.load('src/_uvz.npy')
ax = sys.argv[1]; lo, hi, st, seed, zlo, zhi = map(float, sys.argv[2:8])
k = 0 if ax == 'u' else 1; o = 1 - k
for b in np.arange(lo, hi, st):
    A = U[(U[:, k] >= b) & (U[:, k] < b + st) & (U[:, 2] >= zlo) & (U[:, 2] <= zhi)]
    c = np.sort(A[:, o])
    # walk outward from seed while gaps < 0.8
    i = np.searchsorted(c, seed)
    if len(c) == 0 or i == 0 or i == len(c): print(f'{b:7.1f}: none'); continue
    a = i - 1
    while a > 0 and c[a] - c[a - 1] < 0.8: a -= 1
    z = i
    while z < len(c) - 1 and c[z + 1] - c[z] < 0.8: z += 1
    print(f'{b:7.1f}: {c[a]:8.2f} .. {c[z]:8.2f}')
