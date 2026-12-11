from lidar_util import *
import numpy as np, sys
m = (Z > 40.5) & (Z < 42.5)
def prof(name, axis, lo, hi, step, rng, side):
    out = []
    for a in np.arange(lo, hi, step):
        if axis == 'u':
            s = m & (U >= a) & (U < a + step) & (V > rng[0]) & (V < rng[1]); x = V[s]
        else:
            s = m & (V >= a) & (V < a + step) & (U > rng[0]) & (U < rng[1]); x = U[s]
        out.append('%.0f:%s' % (a, ('%.2f' % (np.percentile(x, 1) if side < 0 else np.percentile(x, 99))) if len(x) >= 5 else '-'))
    print(name.ljust(28), ' '.join(out))

prof('S wall minv', 'u', -322, -262, 4, (568, 576), -1)
prof('N wall maxv', 'u', -322, -296, 4, (617, 626), 1)
prof('W Swing minu', 'v', 573, 586, 3, (-327, -318), -1)
prof('W Nwing minu', 'v', 608, 620, 3, (-327, -318), -1)
prof('N edge Swing W maxv', 'u', -322, -313, 2, (582, 592), 1)
prof('S edge Nwing minv', 'u', -322, -313, 2, (602, 611), -1)
prof('W spine minu', 'v', 588, 606, 3, (-315, -306), -1)
prof('E spine maxu', 'v', 588, 613, 3, (-301, -293), 1)
prof('E Nwing maxu', 'v', 615, 621, 1.5, (-298, -290), 1)
prof('Nwing step minv', 'u', -297, -295, 0.7, (611, 618), -1)
prof('notch bottom maxv', 'u', -297, -293, 1, (579, 588), 1)
prof('notch E minu', 'v', 584, 588, 1, (-296, -288), -1)
prof('N Swing E maxv', 'u', -291, -268, 3, (583, 592), 1)
