# Writes src/_pts.npy (world xyz) and src/_uv.npy (grid G u, v, z) from ref.json and prints a 0.5 m max-z map
# ((z-20)*3, two digits). Run from the repo root: python blender/reference/tech_house/src/an.py [stat]
import json, math, sys, numpy as np
B = 'blender/reference/tech_house/'
d = json.load(open(B + 'ref.json'))
P = np.array(d['points']).reshape(-1, 3); np.save(B + 'src/_pts.npy', P)
TH = 28.55; c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
fp = np.array(d['footprint'][0]); fu = fp[:, 0] * c + fp[:, 1] * s; fv = -fp[:, 0] * s + fp[:, 1] * c
print('fp uv', np.round(np.c_[fu, fv], 2).tolist())
np.save(B + 'src/_uv.npy', np.c_[U, V, Z])
stat = sys.argv[1] if len(sys.argv) > 1 else 'max'
u0, u1, v0, v1 = fu.min() - 6, fu.max() + 6, fv.min() - 6, fv.max() + 6
m = (U > u0) & (U < u1) & (V > v0) & (V < v1)
cs = 0.5
nu, nv = int((u1 - u0) / cs) + 1, int((v1 - v0) / cs) + 1
cells = {}
for uu, vv, zz in zip(U[m], V[m], Z[m]):
    cells.setdefault((int((vv - v0) / cs), int((uu - u0) / cs)), []).append(zz)
print('u from %.2f step %.1f, %d cols' % (u0, cs, nu))
print('        ' + ''.join('%2d' % (int(u0 + i * cs) % 100) if i % 4 == 0 else '  ' for i in range(nu)))
for j in range(nv - 1, -1, -1):
    row = []
    for i in range(nu):
        z = cells.get((j, i))
        if not z: row.append(' .'); continue
        g = max(z) if stat == 'max' else (min(z) if stat == 'min' else max(z) - min(z) + 20)
        row.append('%2d' % max(0, min(99, round((g - 20) * 3))))
    print('%7.1f ' % (v0 + j * cs) + ''.join(row))
