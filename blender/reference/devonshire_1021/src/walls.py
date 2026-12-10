# Wall-return histograms: points between z0 and z1 in a strip, histogram across the strip.
import sys, numpy as np
from fit import U, V, Z
def h(name, ax, a0, a1, s0, s1, z0, z1, st=0.1):
    A, S = (U, V) if ax == "u" else (V, U)   # A = along-wall coordinate, S = across
    m = (A > a0) & (A < a1) & (S > s0) & (S < s1) & (Z > z0) & (Z < z1)
    print(name, m.sum())
    for x in np.arange(s0, s1, st):
        k = m & (S >= x) & (S < x + st)
        if k.sum(): print("   %.2f %3d %s  z %.2f-%.2f" % (x, k.sum(), "#" * min(k.sum(), 60), Z[k].min(), Z[k].max()))
h("W wall (across u) v 158-160.3 & 166.3-169.5", "v", 166.4, 169.5, 157.0, 159.5, 11.0, 15.1)
h("W wall S part", "v", 157.5, 160.3, 157.0, 159.5, 11.0, 15.1)
h("E wall (across u), v 166.6-169.6 (N of wing)", "v", 167.3, 169.6, 165.0, 167.5, 10.8, 15.1)
h("S wall (across v), u 158.5-166", "u", 158.5, 166.0, 155.5, 158.5, 11.0, 15.1)
h("N wall (across v), u 158.5-166 excl chimney", "u", 158.5, 166.0, 168.5, 171.0, 11.0, 15.0)
h("pavilion front (across u) v 160.8-166", "v", 160.8, 166.0, 155.5, 158.5, 11.0, 15.1)
