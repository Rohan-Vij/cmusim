"""Replicate verify's lidar-only cells using the massing plan (_plan.json) and classify them."""
import json, math
import numpy as np
from PIL import Image, ImageDraw
R = "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/posvar_hall/"
d = json.load(open(R + "ref.json")); plan = json.load(open(R + "src/_plan.json"))
dsm, dem = d["dsm"], d["dem"]; nx, ny = dsm["nx"], dsm["ny"]; x0, y0 = dsm["x0"], dsm["y0"]
DS = np.array(dsm["z"]).reshape(ny, nx); DE = np.array(dem["z"]).reshape(ny, nx)
fp = d["footprint"][0]
def raster(poly):
    im = Image.new("L", (nx, ny), 0)
    ImageDraw.Draw(im).polygon([((x - x0), (y - y0)) for x, y in poly], fill=1)
    return np.array(im, bool)
model = np.zeros((ny, nx), bool)
for k, p in plan.items():
    model |= raster(p)
inside = raster(fp)
# near footprint 6 m: dilate inside by 6 cells (approx euclid)
near = inside.copy()
yy, xx = np.mgrid[-6:7, -6:7]; ker = (xx ** 2 + yy ** 2) <= 36
from numpy.lib.stride_tricks import sliding_window_view as swv
pad = np.pad(inside, 6)
near = np.zeros_like(inside)
for dy in range(-6, 7):
    for dx in range(-6, 7):
        if dx * dx + dy * dy <= 36:
            near |= pad[6 + dy:6 + dy + ny, 6 + dx:6 + dx + nx]
lid = (DS - DE > 2.5) & near
mod = model & near
def dil(a):
    p = np.pad(a, 1); o = np.zeros_like(a)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            o |= p[1 + dy:1 + dy + ny, 1 + dx:1 + dx + nx]
    return o
lo = lid & ~dil(mod); mo = mod & ~dil(lid)
print("lidar-only", lo.sum(), "model-only", mo.sum(), "iou~", 1 - (lo.sum() + mo.sum()) / (lid | mod).sum())
th = math.radians(18.6); C, S = math.cos(th), math.sin(th)
js, is_ = np.nonzero(lo)
xs, ys = x0 + is_, y0 + js
us, vs = xs * C + ys * S, -xs * S + ys * C
h = DS[js, is_] - DE[js, is_]
ins = inside[js, is_]
print("lidar-only inside footprint:", ins.sum())
# bucket by region
import collections
b = collections.Counter()
for u, v, hh, i in zip(us, vs, h, ins):
    b[(int(u // 10) * 10, int(v // 10) * 10, "in" if i else "out")] += 1
for k, c in sorted(b.items(), key=lambda t: -t[1])[:30]:
    print(k, c)
np.save(R + "src/_lo.npy", np.stack([us, vs, h, ins], 1))
# picture
img = np.zeros((ny, nx, 3), np.uint8)
img[lid] = (90, 90, 90); img[mod] = (0, 120, 220); img[lid & mod] = (200, 200, 200); img[lo] = (255, 0, 0); img[mo] = (0, 255, 0)
Image.fromarray(img[::-1]).resize((nx * 4, ny * 4), Image.NEAREST).save(R + "renders/_iou.png")
