# Lidar analysis for 404-406 S. Craig St. (same grid G as craig_400). Writes src/_pts.npy (u, v, h) in grid G and prints the footprint and neighbours in G.
# Grid G: origin O = the OSM SE-of-west-stub corner (-314.244, 8.835), rotated TH deg; +u = east (toward S Craig St),
# +v = north (toward Filmore St). h = Z - H0.
import json, math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "craig_404"
r = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
P = np.array(r["points"]).reshape(-1, 3)
OX, OY, TH = -314.244, 8.835, 4.875
H0 = 6.30
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def g(x, y):
    dx, dy = np.asarray(x) - OX, np.asarray(y) - OY
    return dx * c + dy * s, -dx * s + dy * c


u, v = g(P[:, 0], P[:, 1])
h = P[:, 2] - H0
np.save(ROOT + f"/blender/reference/{SLUG}/src/_pts.npy", np.c_[u, v, h])
fp = np.array(r["footprint"][0])
fu, fv = g(fp[:, 0], fp[:, 1])
print("footprint G:", [(round(a, 2), round(b, 2)) for a, b in zip(fu, fv)])
for n in r["neighbors"]:
    o = np.array(n["outer"])
    nu, nv = g(o[:, 0], o[:, 1])
    if nu.max() > -20 and nu.min() < 50 and nv.max() > -25 and nv.min() < 35:
        print(n["id"], n["name"][:30], "G u %.1f..%.1f v %.1f..%.1f top h %.1f bottom %.1f" % (nu.min(), nu.max(), nv.min(), nv.max(), n["top"] - H0, n["bottom"]))
dem = r["dem"]
D = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
print("DEM", dem["x0"], dem["y0"], dem["cell"], D.shape)
