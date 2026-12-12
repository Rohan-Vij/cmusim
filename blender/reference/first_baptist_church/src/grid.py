# print max-z grid (raw lidar) in the plan frame: u0 u1 v0 v1 step [zmin]
import numpy as np, sys
U = np.load('src/_uvz.npy')
u0, u1, v0, v1, st = map(float, sys.argv[1:6])
zmin = float(sys.argv[6]) if len(sys.argv) > 6 else -1e9
U = U[U[:, 2] >= zmin]
us = np.arange(u0, u1, st); vs = np.arange(v0, v1, st)
print('       ' + ''.join(f'{u:6.1f}'[-5:].rjust(5) for u in us))
for v in vs[::-1]:
    row = []
    for u in us:
        m = (U[:, 0] >= u) & (U[:, 0] < u + st) & (U[:, 1] >= v) & (U[:, 1] < v + st)
        row.append(f'{U[m, 2].max():5.1f}' if m.any() else '    .')
    print(f'{v:6.1f} ' + ''.join(row))
