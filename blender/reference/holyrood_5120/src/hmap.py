# Print a max-height map (h = z - 47.0, decimetres -> single char scale) of the lidar in grid G.
import numpy as np, sys
P = np.load('_pts.npy')
u0, u1, v0, v1, cs = [float(a) for a in sys.argv[1:6]]
stat = sys.argv[6] if len(sys.argv) > 6 else 'max'
nu, nv = int((u1 - u0) / cs), int((v1 - v0) / cs)
print('      ' + ''.join(('%-3d' % (u0 + i * cs)) if i % 1 == 0 else '' for i in range(nu)))
for j in range(nv - 1, -1, -1):
    va = v0 + j * cs
    row = ''
    for i in range(nu):
        ua = u0 + i * cs
        m = (P[:, 0] >= ua) & (P[:, 0] < ua + cs) & (P[:, 1] >= va) & (P[:, 1] < va + cs)
        if not m.any(): row += '  .'; continue
        h = P[m, 2]
        val = h.max() if stat == 'max' else (np.median(h) if stat == 'med' else h.min())
        row += '%3d' % round(val)
    print('%6.1f' % va + row)
