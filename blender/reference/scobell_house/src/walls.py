"""Wall-face returns under the eaves: histograms of the across-wall coordinate for points with zlo < z < zhi
in a band near each edge. python src/walls.py"""
import math, os
from pathlib import Path
import numpy as np
P = np.load(Path(__file__).with_name("_pts.npy"))
TH = float(os.environ.get("TH", "28.96"))
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c + P[:, 1] * s; V = -P[:, 0] * s + P[:, 1] * c; Z = P[:, 2]
def hist(name, k, X, lo, hi, st=0.1):
    x = X[k]
    print(f"== {name}: n {k.sum()}  p10/50/90 {np.percentile(x,[10,50,90]).round(2) if k.sum() else '-'}")
    for b in np.arange(lo, hi, st):
        n = ((x >= b) & (x < b + st)).sum()
        if n: print("  %7.2f %4d %s" % (b, n, "#" * min(n, 80)))
zl, zh = float(os.environ.get("ZLO", 26.5)), float(os.environ.get("ZHI", 34.6))
hist("N wall (v)", (U > 222) & (U < 257) & (V > -593) & (V < -590.5) & (Z > zl) & (Z < zh) & ~((U > 235) & (U < 248)), V, -593, -590.5)
hist("S wall (v)", (U > 222) & (U < 257) & (V > -603.5) & (V < -601) & (Z > zl) & (Z < zh), V, -603.5, -601)
hist("W wall (u)", (V > -602.5) & (V < -591.5) & (U > 219) & (U < 223) & (Z > zl) & (Z < zh), U, 219, 223)
hist("E wall (u)", (V > -602.5) & (V < -591.5) & (U > 256) & (U < 260) & (Z > zl) & (Z < zh), U, 256, 260)
