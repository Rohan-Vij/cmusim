# Outermost roof-level returns (z 6.4..7.9) per 1 m strip in grid G (TH 4.5).
import json, math
import numpy as np
TH = 4.5
d = json.load(open('blender/reference/winthrop_aux/ref.json'))
p = np.array(d['points'], float).reshape(-1, 3)
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
u = p[:, 0] * c + p[:, 1] * s; v = -p[:, 0] * s + p[:, 1] * c; z = p[:, 2]
roof = (z > 6.4) & (z < 7.9) & (u > -167) & (u < -152.5) & (v > 74) & (v < 91)
U, V, Z = u[roof], v[roof], z[roof]
print('v-strips: u min / max')
for v0 in np.arange(74, 91, 1.0):
    m = (V >= v0) & (V < v0 + 1)
    if m.sum(): print(f'  v {v0:5.1f}  n {m.sum():3d}  u {U[m].min():8.2f} {U[m].max():8.2f}')
print('u-strips: v min / max')
for u0 in np.arange(-167, -152, 1.0):
    m = (U >= u0) & (U < u0 + 1)
    if m.sum(): print(f'  u {u0:6.1f}  n {m.sum():3d}  v {V[m].min():7.2f} {V[m].max():7.2f}')
# diagonal: for each u strip, min v of roof returns, east of u -163
for u0 in np.arange(-163, -153, 0.5):
    m = (U >= u0) & (U < u0 + 0.5)
    if m.sum(): print(f'  diag u {u0+0.25:7.2f} vmin {V[m].min():6.2f}')
# parapet vs roof surface
inner = roof & (u > -164.5) & (u < -155) & (v > 81) & (v < 88.5)
print('inner roof z pcts', np.percentile(z[inner], [5, 25, 50, 75, 95]).round(2), inner.sum())
for name, m in [('W par', roof & (u < -164.8) & (v > 78) & (v < 89)), ('E par', roof & (u > -154.6) & (v > 82) & (v < 89)),
                ('N par', roof & (v > 89.3) & (u > -164.5) & (u < -155))]:
    print(name, np.percentile(z[m], [10, 50, 90]).round(2), m.sum())
# above-roof objects
hi = (z > 7.9) & (u > -165.5) & (u < -153.7) & (v > 78) & (v < 90)
for a, b, zz in sorted(zip(u[hi], v[hi], z[hi]), key=lambda t: -t[2])[:30]:
    print(f'  hi u {a:7.2f} v {b:6.2f} z {zz:5.2f}')
