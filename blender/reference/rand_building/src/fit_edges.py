"""Edge profiles of the Rand Building roof (plan frame u,v at 5.23 deg). Prints the 1st/99th percentile of the
perpendicular coordinate of points in slices along each wall, for a z band."""
import sys
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/rand_building/src/_pts.npy")
U, V, Z = P.T
ZLO = float(sys.argv[1]) if len(sys.argv) > 1 else 33.2
ZHI = float(sys.argv[2]) if len(sys.argv) > 2 else 34.6
m = (Z > ZLO) & (Z < ZHI)
def prof(name, axis, lo, hi, step, rng, side, mask=m):
    out = []; vals = []
    for a in np.arange(lo, hi, step):
        if axis == 'u':
            s = mask & (U >= a) & (U < a + step) & (V > rng[0]) & (V < rng[1]); x = V[s]
        else:
            s = mask & (V >= a) & (V < a + step) & (U > rng[0]) & (U < rng[1]); x = U[s]
        if len(x) >= 4:
            q = np.percentile(x, 1) if side < 0 else np.percentile(x, 99); vals.append(q)
            out.append('%.1f:%.2f' % (a, q))
        else:
            out.append('%.1f:-' % a)
    print(name.ljust(16), 'med %.2f' % np.median(vals) if vals else '', ' '.join(out))
print('z band', ZLO, ZHI)
prof('S wall', 'u', -328, -286, 3, (178, 190), -1)
prof('N wall', 'u', -321, -290, 2, (220, 232), 1)
prof('N wall W step', 'u', -324, -321, 1, (215, 232), 1)
prof('N wall W2', 'u', -329, -324, 1, (212, 232), 1)
prof('W wall', 'v', 184, 218, 2, (-336, -320), -1)
prof('W step1', 'v', 218, 223, 1, (-336, -316), -1)
prof('W step2', 'v', 223, 227, 1, (-336, -312), -1)
prof('E wall', 'v', 184, 222, 2, (-300, -278), 1)
prof('E top', 'v', 218, 228, 1, (-300, -278), 1)
