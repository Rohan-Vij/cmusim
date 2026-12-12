# robust edge finder in grid G (TH 43.43, origin -776,132): for points in z window, per slice report p0.5/p99.5 extents
import sys, math, numpy as np
P = np.load('_pts.npy'); c, s = math.cos(math.radians(43.43)), math.sin(math.radians(43.43))
U = (P[:,0]+776)*c + (P[:,1]-132)*s; V = -(P[:,0]+776)*s + (P[:,1]-132)*c; Z = P[:,2]
ax, a0, a1, b0, b1, zlo, zhi, st = sys.argv[1], *map(float, sys.argv[2:9])
A, B = (U, V) if ax == 'u' else (V, U)   # 'u' = report u extents per v slice
for b in np.arange(b0, b1, st):
    m = (B >= b) & (B < b+st) & (A >= a0) & (A <= a1) & (Z > zlo) & (Z < zhi)
    if m.sum() > 3:
        print('%s %.1f  n %4d  min %.2f p1 %.2f p99 %.2f max %.2f  zmed %.2f' % ('v' if ax=='u' else 'u', b+st/2, m.sum(), A[m].min(), np.percentile(A[m],1), np.percentile(A[m],99), A[m].max(), np.median(Z[m])))
