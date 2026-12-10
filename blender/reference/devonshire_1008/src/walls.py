# Wall returns: points below the eaves (z band) near each side, histogrammed across the wall line.
from fit import *
def strip(name, axis, lo, hi, a0, a1, z0, z1, step=0.1):
    A, B = (U, V) if axis == "u" else (V, U)
    m = (A > lo) & (A < hi) & (B > a0) & (B < a1) & (Z > z0) & (Z < z1)
    print(name, m.sum())
    for k in np.arange(lo, hi, step):
        mm = m & (A >= k) & (A < k + step)
        if mm.any():
            print(f"  {k:.2f}: n={mm.sum():3d} z {Z[mm].min():.2f}-{Z[mm].max():.2f}  {'' if axis=='v' else 'v'} {B[mm].min():.2f}-{B[mm].max():.2f}")
strip("E front (u)", "u", 126.8, 130.2, 208.0, 221.5, 10.0, 15.5)
strip("W rear (u)", "u", 116.5, 119.0, 208.0, 221.5, 10.0, 15.4)
strip("S (v)", "v", 207.8, 209.8, 118.0, 128.0, 10.0, 15.2)
strip("N (v)", "v", 219.8, 221.5, 118.0, 128.0, 10.0, 16.2)
