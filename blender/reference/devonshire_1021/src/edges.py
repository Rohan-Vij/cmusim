# Edge percentiles of plane inliers (fit.py) -> eave / verge lines.
import numpy as np
from fit import fit
def e(name, S, col, lo=True):
    x = S[:, col]
    q = np.percentile(x, [0.5, 2, 5]) if lo else np.percentile(x, [99.5, 98, 95])
    print(f"  {name}: {'min' if lo else 'max'} {'uv'[col]} p0.5/2/5 = {q.round(2)}  extreme {x.min() if lo else x.max():.2f}")
c, S = fit("main W", 157.0, 161.6, 157.5, 169.5, 14.5, 18.2, lambda u, v: ((v < 160.2) | (v > 166.4)) & (u - 158 < v - 157.2) & (u - 158 < 169.5 - v)); e("W eave", S, 0)
c, S = fit("main E", 162.6, 167.5, 157.5, 169.5, 14.5, 18.2, lambda u, v: (166.2 - u < v - 157.2 - .2) & (166.2 - u < 169.5 - v - .2) & ((v < 159.8) | (v > 167.2) | (u < 166.0))); e("E eave", S, 0, False)
c, S = fit("hip S", 158.5, 166.0, 156.0, 161.0, 14.5, 18.2, lambda u, v: (v - 157.0 < u - 158.2 - .2) & (v - 157.0 < 166.2 - u - .2) & ((u < 161.3) | (u > 163.3))); e("S eave", S, 1)
c, S = fit("hip N", 158.5, 166.0, 165.5, 171.0, 14.5, 18.2, lambda u, v: (169.6 - v < u - 158.2 - .2) & (169.6 - v < 166.2 - u - .2) & ((u < 160.8) | (u > 163.2))); e("N eave", S, 1, False)
c, S = fit("ped", 156.0, 159.8, 160.5, 166.2, 15.0, 17.0, lambda u, v: abs(v - 163.3) > 0.4); e("ped front", S, 0); e("ped S", S, 1); e("ped N", S, 1, False)
c, S = fit("wing S", 166.0, 177.5, 159.0, 163.1, 12.8, 16.2, lambda u, v: (u < 172.2) | (u > 174.6)); e("wing S eave", S, 1); e("wing E", S, 0, False)
c, S = fit("wing N", 166.5, 177.5, 163.6, 168.0, 12.8, 16.2, lambda u, v: (u > 171.0)); e("wing N eave", S, 1, False); e("wing E", S, 0, False)
c, S = fit("add E", 175.5, 180.0, 161.0, 167.0, 12.3, 13.3); e("add W", S, 0); e("add E", S, 0, False); e("add S", S, 1); e("add N", S, 1, False)
