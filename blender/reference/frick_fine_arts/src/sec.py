# analysis helper: cross-section of raw lidar: axis 'u' or 'v' fixed band c0..c1, max/median/count per bin along the other axis
import numpy as np, sys
U = np.load('src/_uvz.npy')
ax, c0, c1, lo, hi, step = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
k = 0 if ax == 'u' else 1
A = U[(U[:, k] >= c0) & (U[:, k] < c1)]
o = 1 - k
out = []
for s in np.arange(lo, hi, step):
    b = A[(A[:, o] >= s) & (A[:, o] < s + step), 2]
    out.append(f'{s:7.1f}:{b.max():5.1f}/{np.median(b):5.1f}/{len(b):3d}' if len(b) else f'{s:7.1f}:   . ')
for i in range(0, len(out), 6): print('  '.join(out[i:i + 6]))
