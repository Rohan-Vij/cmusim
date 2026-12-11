"""Returns well above the main N/S planes on 203's N half (chimneys). Read-only probe."""
import sys
sys.path.insert(0, 'blender/reference/craig_203/src')
from grid import u, v, z
import numpy as np
zN = 203.772 - 1.1715 * v
zS = -163.452 + 1.155 * v
env = np.minimum(zN, zS)
m = (u > -262) & (u < -245.5) & (v > 158.5) & (v < 161.6) & (z > env + 0.9) & ~((u > -254.2) & (u < -252.2) & (z < 18.2))
for uu, vv, zz, e in sorted(zip(u[m], v[m], z[m], env[m])):
    print(f'u {uu:8.2f} v {vv:7.2f} z {zz:6.2f} above {zz - e:5.2f}')
