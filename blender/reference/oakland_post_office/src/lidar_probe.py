# ASCII roof map of the lidar around the Oakland Post Office footprint (1 m cells, max z) + DEM.
import json, sys
import numpy as np
from shapely.geometry import Polygon, Point
R = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/ref.json"
r = json.load(open(R))
P = np.array(r["points"]).reshape(-1, 3)
fp = np.array(r["footprint"][0])
np.save(R.replace("ref.json", "src/_pts.npy"), P)
print("pts", P.shape, "bbox", P.min(0), P.max(0))
print("footprint bbox", fp.min(0), fp.max(0))
x0, x1 = fp[:, 0].min() - 6, fp[:, 0].max() + 6
y0, y1 = fp[:, 1].min() - 6, fp[:, 1].max() + 6
pth = Polygon(fp)
dem = r["dem"]; D = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
def demz(x, y):
    return D[int((y - dem["y0"]) / dem["cell"]), int((x - dem["x0"]) / dem["cell"])]
for y in np.arange(y1, y0, -1.0):
    row = ""
    for x in np.arange(x0, x1, 1.0):
        m = (P[:, 0] >= x) & (P[:, 0] < x + 1) & (P[:, 1] >= y) & (P[:, 1] < y + 1)
        ins = pth.contains(Point(x + .5, y + .5))
        if m.any():
            z = P[m, 2].max()
            c = "%3d" % round(z)
        else:
            c = "  ."
        row += (c if not ins else c.replace(" ", "|", 1) if c[0] == " " else c)
    print("%7.0f %s" % (y, row))
print("x from", x0)
