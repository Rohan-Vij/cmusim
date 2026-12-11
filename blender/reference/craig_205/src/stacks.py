"""Returns standing > 0.4 m above the modelled roof envelope inside the eaves (chimneys, vents, dormers)."""
import sys, collections, numpy as np
sys.path.insert(0, 'blender/reference/craig_205/src')
from grid import u, v, z
S = 18.6 - 1.134*(149.5-v); N = 18.6 - 1.157*(v-149.5)
W = 18.6 - 1.0*(-256.8-u)*(3.7/3.7); E = 18.6 - (u+249.4)*(3.7/3.75)
main = np.minimum.reduce([S, N, np.where(u < -256.8, 14.9+(u+260.5)*1.0, 99), np.where(u > -249.4, 18.6-(u+249.4)*0.99, 99)])
fg = np.where((u < -256.5) & (v > 148.14), np.minimum(17.41-1.157*(v-150.53), 14.88+1.06*(v-148.14)), -99)
xg = np.maximum(np.where((v > 145.72) & (v < 149.5), 17.5-np.abs(u+252.15), -99), np.where((v >= 149.5) & (v < 152.85), 17.7-np.abs(u+252.75), -99))
env = np.maximum.reduce([main, fg, xg])
inside = (u > -260.5) & (u < -245.65) & (v > 145.7) & (v < 152.65)
d = z-env
m = inside & (d > 0.4) & (d < 5)
cells = collections.defaultdict(list)
for i in np.where(m)[0]:
    cells[(round(u[i]*2)/2, round(v[i]*2)/2)].append((z[i], d[i]))
for k in sorted(cells, key=lambda k: (k[0], k[1])):
    zz = [a for a, b in cells[k]]; dd = [b for a, b in cells[k]]
    print(f'u {k[0]:6.1f} v {k[1]:6.1f} n {len(zz):3d} z {min(zz):.2f}-{max(zz):.2f} above {min(dd):.2f}-{max(dd):.2f}')
print('below envelope by > 0.4 (inside, z>13):', (inside & (d < -0.4) & (z > 13)).sum(), 'of', (inside & (z > 13)).sum())
mb = inside & (d < -0.4) & (z > 13)
for a, b, c, e in sorted(zip(u[mb], v[mb], z[mb], d[mb])): print(f'below u {a:.2f} v {b:.2f} z {c:.2f} d {e:.2f}')
