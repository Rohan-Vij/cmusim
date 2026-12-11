# Points in grid G (origin = OSM S corner (654.745, -379.095), u along the OSM SE wall bearing 28.87 deg,
# v perpendicular toward NW). Prints a 0.5/1 m map of a stat over points with z in [zlo, zhi] (absolute Z).
#   uv run python gmap.py u0 u1 v0 v1 stat zlo zhi [cell]
import sys, os, math, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
P = np.load(os.path.join(D, '_pts.npy'))
OX, OY, TH = 654.745, -379.095, 28.87
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
U = dx * c + dy * s; V = -dx * s + dy * c; Zs = P[:, 2]
a = sys.argv[1:]
u0, u1, v0, v1 = map(float, a[:4]); stat = a[4]; zlo, zhi = float(a[5]), float(a[6])
cell = float(a[7]) if len(a) > 7 else 1.0
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1) & (Zs >= zlo) & (Zs <= zhi)
U, V, Zs = U[m], V[m], Zs[m]
nu = int(round((u1 - u0) / cell))
print('  v.u ' + ' '.join(f'{u0 + i * cell:5.1f}' for i in range(nu)))
for j in range(int(round((v1 - v0) / cell)) - 1, -1, -1):
    vv = v0 + j * cell
    row = []
    for i in range(nu):
        uu = u0 + i * cell
        k = (U >= uu) & (U < uu + cell) & (V >= vv) & (V < vv + cell)
        if not k.any(): row.append('    .'); continue
        z = Zs[k]
        val = {'p90': np.percentile(z, 90), 'p50': np.median(z), 'max': z.max(), 'min': z.min(), 'n': len(z)}[stat]
        row.append(f'{val:5.0f}' if stat == 'n' else f'{val:5.1f}')
    print(f'{vv:6.1f} ' + ' '.join(row))
