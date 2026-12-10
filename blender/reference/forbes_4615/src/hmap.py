import numpy as np, sys
P = np.load('_pts.npy'); u, v, z = P.T
stat = sys.argv[1] if len(sys.argv) > 1 else 'max'
u0, u1, v0, v1 = -10, 44, -10, 42
print('     ' + ''.join(f'{i:>4d}' for i in range(u0, u1, 2)))
for j in range(v1 - 1, v0 - 1, -1):
    row = []
    for i in range(u0, u1):
        m = (u >= i) & (u < i + 1) & (v >= j) & (v < j + 1)
        if not m.any(): row.append('   .'); continue
        val = {'max': z[m].max(), 'med': np.median(z[m]), 'min': z[m].min(), 'n': m.sum()}[stat]
        row.append(f'{val:4.0f}' if stat=='n' else f'{val:4.1f}'[-4:] if val<10 else f'{val:4.1f}'[:4])
    print(f'{j:4d} ' + ''.join(r[:2] if False else r for r in row))
