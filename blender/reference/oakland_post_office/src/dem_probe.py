# DEM (bare earth) around the footprint, 2 m step, plus neighbor list.
import json
import numpy as np
r = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/ref.json"))
dem = r["dem"]; D = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
fp = np.array(r["footprint"][0])
x0, x1 = fp[:, 0].min() - 10, fp[:, 0].max() + 10
y0, y1 = fp[:, 1].min() - 10, fp[:, 1].max() + 10
print("cols x:", " ".join("%5.0f" % x for x in np.arange(x0, x1, 3)))
for y in np.arange(y1, y0, -3):
    j = int((y - dem["y0"]) / dem["cell"])
    print("%6.0f" % y, " ".join("%5.1f" % D[j, int((x - dem["x0"]) / dem["cell"])] for x in np.arange(x0, x1, 3)))
for n in r["neighbors"]:
    o = np.array(n["outer"]); c = o.mean(0)
    if np.hypot(*(c - fp.mean(0))) < 60:
        print(n["id"], n["name"], "c", c.round(1), "bot", n["bottom"], "top", n["top"])
print(r["tags"])
