# Lidar-only cell audit for craig_418: which lidar structure cells (DSM - DEM > 2.5 m) within 6 m of the OSM outline
# lie outside the model footprint, and whose they are (neighbour outline, or none = trees / street furniture).
# Writes src/_audit.json. Plain python, no Blender:  python blender/reference/craig_418/src/audit.py
import json, math
from collections import Counter
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/craig_418/ref.json", encoding="utf-8"))
d, e = r["dsm"], r["dem"]
nx = d["nx"]
MODEL = [(-294.91, -36.07), (-280.86, -35.8), (-281.77, -25.39), (-298.7, -26.79)]   # facades.py outline (N line =
#   craig_414's S wall; massing.py had NE (-281.76, -25.42), NW (-299.13, -25.72)). Cells inside the OSM outline but
#   outside MODEL are the wedge ceded to craig_414 (its roof continues ours).


def inside(pt, ring):
    x, y = pt
    c = False
    for k in range(len(ring)):
        (ax, ay), (bx, by) = ring[k], ring[k - 1]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            c = not c
    return c


fp = r["footprint"][0]


def near(x, y, dd=6.0):
    for k in range(len(fp)):
        (ax, ay), (bx, by) = fp[k], fp[(k + 1) % len(fp)]
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
        if math.hypot(ax + (bx - ax) * t - x, ay + (by - ay) * t - y) < dd:
            return True
    return False


cnt, in_osm = Counter(), 0
for j in range(d["ny"]):
    for i in range(nx):
        x, y = d["x0"] + i, d["y0"] + j
        if not (inside((x, y), fp) or near(x, y)):
            continue
        if d["z"][j * nx + i] - e["z"][j * nx + i] <= 2.5 or inside((x, y), MODEL):
            continue
        own = [n["id"] for n in r["neighbors"] if inside((x, y), n["outer"])]
        cnt[own[0] if own else "none (trees / street)"] += 1
        in_osm += inside((x, y), fp)
out = {"lidar_only_outside_model": dict(cnt), "inside_osm_outline": in_osm}
json.dump(out, open(ROOT + "/blender/reference/craig_418/src/_audit.json", "w"), indent=1)
print(json.dumps(out))
