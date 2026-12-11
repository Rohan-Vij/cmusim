# Plots of src/_pts.npy with PIL: top view coloured by h, and side sections.
#   plot.py top u0 u1 v0 v1 [hmin hmax]             -> renders/top.png  (20 px/m, 1 m grid)
#   plot.py sec u|v a b lo hi [hmin hmax] -> renders/sec_<axis>_<a>_<b>.png : points with <axis> in [a,b), x = other axis lo..hi
import sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/forbes_5216"
P = np.load(ROOT + "/src/_pts.npy"); u, v, h = P.T
PX = 40
def col(z, a, b):
    t = min(max((z - a) / (b - a), 0), 1)
    return (int(255 * t), int(255 * (1 - abs(2 * t - 1))), int(255 * (1 - t)))
mode = sys.argv[1]
if mode == "top":
    u0, u1, v0, v1 = map(float, sys.argv[2:6]); a, b = (map(float, sys.argv[6:8]) if len(sys.argv) > 7 else (0, 10))
    W, H = int((u1 - u0) * PX), int((v1 - v0) * PX)
    im = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(im)
    for k in range(int(u0), int(u1) + 1):
        x = (k - u0) * PX; d.line([(x, 0), (x, H)], fill=(200, 200, 200) if k % 5 else (120, 120, 120))
        d.text((x + 2, 2), str(k), fill=(0, 0, 0))
    for k in range(int(v0), int(v1) + 1):
        y = (v1 - k) * PX; d.line([(0, y), (W, y)], fill=(200, 200, 200) if k % 5 else (120, 120, 120))
        d.text((2, y + 2), str(k), fill=(0, 0, 0))
    m = (u >= u0) & (u < u1) & (v >= v0) & (v < v1)
    for uu, vv, hh in zip(u[m], v[m], h[m]):
        x, y = (uu - u0) * PX, (v1 - vv) * PX
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=col(hh, a, b))
    im.save(ROOT + "/renders/top.png")
else:
    ax = sys.argv[2]; a, b, lo, hi = map(float, sys.argv[3:7])
    hmin, hmax = (map(float, sys.argv[7:9]) if len(sys.argv) > 8 else (-1, 10))
    q, o = (u, v) if ax == "u" else (v, u)
    m = (q >= a) & (q < b) & (o >= lo) & (o < hi) & (h >= hmin) & (h < hmax)
    W, H = int((hi - lo) * PX), int((hmax - hmin) * PX)
    im = Image.new("RGB", (W, H), (255, 255, 255)); d = ImageDraw.Draw(im)
    for k in range(int(lo), int(hi) + 1):
        x = (k - lo) * PX; d.line([(x, 0), (x, H)], fill=(210, 210, 210)); d.text((x + 2, 2), str(k), fill=(0, 0, 0))
    for k in range(int(hmin), int(hmax) + 1):
        y = (hmax - k) * PX; d.line([(0, y), (W, y)], fill=(210, 210, 210)); d.text((2, y + 2), str(k), fill=(0, 0, 0))
    for oo, hh, qq in zip(o[m], h[m], q[m]):
        x, y = (oo - lo) * PX, (hmax - hh) * PX
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=col(qq, a, b))
    im.save(ROOT + f"/renders/sec_{ax}_{a:g}_{b:g}.png")
