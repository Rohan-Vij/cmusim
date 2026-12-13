# Lidar-only cell audit for craig_420: which lidar structure cells (DSM - DEM > 2.5 m) within 6 m of the OSM outline
# lie outside the model footprint, and whose they are (neighbour outline, or none = trees / street furniture).
# Writes src/_audit.json. Plain python, no Blender:  python blender/reference/craig_420/src/audit.py
import json, math
from collections import Counter
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/craig_420/ref.json", encoding="utf-8"))
d, e = r["dsm"], r["dem"]
nx = d["nx"]
MODELS = [[(-289.8, -52.29), (-280.46, -49.16), (-285.74, -33.37), (-295.09, -36.5)],   # massing.py MAIN (old house)
          [(-287.79, -58.31), (-278.24, -55.11), (-278.78, -48.6), (-289.8, -52.29)],   # CB (corner block)
          [(-280.46, -49.16), (-279.39, -48.8), (-280.61, -35.8), (-284.91, -35.88)]]   # ADD (front addition)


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


cnt, in_osm, ins = Counter(), 0, []
for j in range(d["ny"]):
    for i in range(nx):
        x, y = d["x0"] + i, d["y0"] + j
        if not (inside((x, y), fp) or near(x, y)):
            continue
        if d["z"][j * nx + i] - e["z"][j * nx + i] <= 2.5 or any(inside((x, y), M) for M in MODELS):
            continue
        own = [n["id"] for n in r["neighbors"] if inside((x, y), n["outer"])]
        cnt[own[0] if own else "none (trees / street)"] += 1
        in_osm += inside((x, y), fp)
        if inside((x, y), fp): ins.append((x, y))
out = {"lidar_only_outside_model": dict(cnt), "inside_osm_outline": in_osm, "inside_osm_cells": ins}
json.dump(out, open(ROOT + "/blender/reference/craig_420/src/_audit.json", "w"), indent=1)
print(json.dumps(out))
