"""Residual (max z - main plane) grid. args: cell u0 u1 v0 v1"""
import sys, numpy as np
sys.path.insert(0, 'blender/reference/filmore_4631_4633/src')
from grid import u, v, z
def plane(uu, vv):
    if uu < -149.95:  # W unit
        return min(-13.384 + 0.3259*vv, 35.767 - 0.3316*vv)
    return min(-14.787 + 0.3232*vv, 35.031 - 0.3278*vv)
c = float(sys.argv[1]); u0, u1, v0, v1 = [float(a) for a in sys.argv[2:6]]
for vv in np.arange(v1-c, v0-c/2, -c):
    row = ''
    for uu in np.arange(u0, u1, c):
        m = (u >= uu) & (u < uu+c) & (v >= vv) & (v < vv+c) & (z > 5)
        if m.sum() == 0: row += '     .'; continue
        row += '%6.2f' % (z[m].max() - plane(uu+c/2, vv+c/2))
    print('%6.2f' % vv, row)
print('      '+''.join('%6.1f' % uu for uu in np.arange(u0, u1, c)))
