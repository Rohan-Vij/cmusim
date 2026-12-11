# analysis helper: print max-z grid (raw lidar) in the plan frame: u0 u1 v0 v1 step [stat=max|med|p10]
import numpy as np, sys
U = np.load('src/_uvz.npy')
u0, u1, v0, v1, st = map(float, sys.argv[1:6]); stat = sys.argv[6] if len(sys.argv) > 6 else 'max'
f = {'max': np.max, 'med': np.median, 'p10': lambda a: np.percentile(a, 10), 'min': np.min}[stat]
us = np.arange(u0, u1, st); vs = np.arange(v0, v1, st)
print('       ' + ''.join(f'{u:6.1f}'[-5:].rjust(5) for u in us))
for v in vs[::-1]:
    row = []
    for u in us:
        m = (U[:, 0] >= u) & (U[:, 0] < u + st) & (U[:, 1] >= v) & (U[:, 1] < v + st)
        row.append(f'{f(U[m, 2]):5.1f}' if m.any() else '    .')
    print(f'{v:6.1f} ' + ''.join(row))
