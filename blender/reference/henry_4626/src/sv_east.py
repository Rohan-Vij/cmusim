# E wall from pano -NSu1lFE6f9-vtjBwWTVTQ (Nov 2024, Henry St E of the drive), heading 210, pitch 0, "fov 60" view
# (pixel readings typed in by hand from a 0.8x zoom of the viewport: screen x = 490 + 0.8 zx, y = 0.8 zy).
# The camera (xy, heading, f) is fitted on front points whose u came from the DBf head-on fit (svfit.py), then E-wall
# pixel x -> v on the plane u = 6.85 and pixel y -> h.
import math, sys
import numpy as np
from scipy.optimize import least_squares
sys.argv = [sys.argv[0]]
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4626/src/svcal.py").read().split('if __name__')[0])
C0, hd0, f0 = cam(40.4464605, -79.947606, 210, 60)
sx = lambda zx: 490 + 0.8 * zx
sy = lambda zy: 0.8 * zy
anch = [((6.42, 14.45), 297), ((4.38, 14.45), 420), ((2.28, 14.45), 518), ((0.22, 14.45), 597),
        ((6.85, 12.25), 210), ((2.31, 12.25), 435), ((0.43, 12.25), 505), ((6.85, 12.45), 230)]
def res(p):
    C = C0 + p[:2]; hd = hd0 + p[2]; f = f0 * p[3]
    return [(proj(C, hd, f, np.array([*G(*uv), 0]), 0)[0] - sx(zx)) / 3 for uv, zx in anch] + list(p[:2] * 2)
r = least_squares(res, [0, 0, 0, 1])
p = r.x
C = C0 + p[:2]; hd = hd0 + p[2]; f = f0 * p[3]
print("dxy", p[:2].round(2), "dhd", round(math.degrees(p[2]), 2), "fscale", round(p[3], 3), "res px", np.round(np.array(r.fun[:len(anch)]) * 3, 1))
# camera height: fit on the cornice top at the NE corner (h 7.70 at v 12.88, zy 20?) and the pier base (grade)
for zc_h in (2.0, 2.3, 2.6):
    zc = 4.92 + zc_h
    print("-- cam h", zc_h)
    for k, (zx, zy, plane, kind) in {
        "front: upper E win top": (278, 95, 12.25, "v"), "front: upper E win bot": (278, 190, 12.25, "v"),
        "front: gnd E win top": (273, 285, 12.25, "v"), "front: gnd E win bot": (273, 405, 12.25, "v"),
        "front: door top (transom)": (470, 300, 12.25, "v"), "front: door sill": (470, 410, 12.25, "v"),
        "front: E pier base": (297, 510, 14.45, "v"), "front: E pier top": (297, 415, 14.45, "v"),
        "front: porch entabl top": (300, 200, 14.70, "v"), "front: porch entabl bot": (300, 240, 14.70, "v"),
        "E: upper win L": (85, 150, 6.85, "u"), "E: upper win R/bot": (100, 245, 6.85, "u"),
        "E: gnd win L/top": (165, 310, 6.85, "u"), "E: gnd win R/bot": (180, 375, 6.85, "u"),
        "E: pink door L/top": (83, 300, 6.85, "u"), "E: pink door R/bot": (100, 410, 6.85, "u"),
        "E: meter L/top": (105, 365, 6.85, "u"), "E: meter R/bot": (130, 388, 6.85, "u"),
        "E: fire esc top landing": (60, 90, 6.85, "u"), "E: fire esc low landing": (30, 270, 6.85, "u"),
        "E: wall rear end": (10, 300, 6.85, "u"),
    }.items():
        a, z = (on_v if kind == "v" else on_u)(C, hd, f, zc, sx(zx), sy(zy), plane)
        print(f"  {k:28s} {'u' if kind == 'v' else 'v'} {a:6.2f}  h {z - 4.92:6.2f}")
