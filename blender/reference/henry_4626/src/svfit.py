import sys, json, math
import numpy as np
from scipy.optimize import least_squares
sys.argv = [sys.argv[0]]
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4626/src/svcal.py").read().split('if __name__')[0])
C0, hd0, f0 = cam(40.446452, -79.9477247, 160, 75)
anch = [  # (u, v, h, px, py) ; None = not used
    (-0.05, 12.25, None, 930, None),
    (4.7, 12.88, 7.70, 700, 68),
    (1.9, 14.70, 3.88, None, 230),
    (6.60, 14.45, None, 596, None),
    (0.15, 14.45, None, 912, None),
]
def res(p):
    C = C0 + p[:2]; hd = hd0 + p[2]; zc = 4.92 + p[3]; f = f0 * p[4]
    r = []
    for u, v, h, px, py in anch:
        X, Y = proj(C, hd, f, np.array([*G(u, v), 4.92 + (h or 0)]), zc)
        if px is not None: r.append((X - px) / 5)
        if py is not None: r.append((Y - py) / 5)
    return r + [p[0] * 3, p[1] * 3, (p[3] - 2.4) * 0.5]
r = least_squares(res, [0, 0, 0, 2.4, 1.0])
p = r.x
print("dxy", p[:2].round(2), "dhd", round(math.degrees(p[2]), 2), "hc", round(p[3], 2), "fscale", round(p[4], 3), "res", np.round(r.fun, 2))
# --- readings with the fitted camera
C = C0 + p[:2]; hd = hd0 + p[2]; zc = 4.92 + p[3]; f = f0 * p[4]
rows = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4626/src/sv_front.json"))["DBf160"][4]
for k, (kind, px, py, plane) in rows.items():
    a, z = (on_v if kind == "v" else on_u)(C, hd, f, zc, px, py, plane)
    print(f"  {k:34s} {'u' if kind == 'v' else 'v'} {a:6.2f}  h {z - 4.92:6.2f}")
