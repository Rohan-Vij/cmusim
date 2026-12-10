# Prints a 0.5 m map of (zmax-20)*10 (3 chars) on grid G: python .../zmap.py u0 u1 v0 v1 [max|min|n]
import sys, numpy as np
U, V, Z = np.load('blender/reference/tech_house/src/_uv.npy').T
u0, u1, v0, v1 = map(float, sys.argv[1:5]); st = sys.argv[5] if len(sys.argv) > 5 else 'max'
cs = 0.5
m = (U >= u0) & (U < u1) & (V >= v0) & (V < v1)
nu, nv = int((u1 - u0) / cs), int((v1 - v0) / cs)
cells = {}
for uu, vv, zz in zip(U[m], V[m], Z[m]):
    cells.setdefault((int((vv - v0) / cs), int((uu - u0) / cs)), []).append(zz)
print('       ' + ''.join('%4.0f' % (u0 + i * cs) if i % 2 == 0 else '    ' for i in range(nu)))
for j in range(nv - 1, -1, -1):
    s = ''
    for i in range(nu):
        z = cells.get((j, i))
        if not z: s += '   .'; continue
        g = {'max': max, 'min': min}.get(st)
        s += '%4d' % (len(z) if st == 'n' else round((g(z) - 20) * 10))
    print('%7.1f' % (v0 + j * cs) + s)
