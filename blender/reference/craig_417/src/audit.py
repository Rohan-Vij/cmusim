# Lidar-only cell audit for craig_417: which lidar structure cells (DSM - DEM > 2.5 m) inside or within 6 m of the OSM
# outline lie outside the model footprint, and whose they are. Cells are classified in grid G (craig_411 grid):
# south of the Starbucks split (v < -32.3) = the same block's Starbucks part; north of the Union Grill wall (v > -16.79)
# = Union Grill / 411; east of our rear wall = Joseph Stern Building; west of the cornice = street trees / poles.
# Writes src/_audit.json. Plain python, no Blender:  python blender/reference/craig_417/src/audit.py
import json, math
from collections import Counter
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/craig_417/ref.json", encoding="utf-8"))
d, e = r["dsm"], r["dem"]
nx = d["nx"]
OX, OY, TH = -266.0, -8.75, 5.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def UV(x, y):
    dx, dy = x - OX, y - OY
    return dx * _c + dy * _s, -dx * _s + dy * _c


# massing.py outline + the cornice strip (u 0.55..1.40)
MODEL_UV = [(0.55, -32.30), (16.05, -32.30), (16.05, -25.60), (16.70, -25.60), (16.70, -24.55), (17.60, -24.55),
            (17.60, -16.79), (0.55, -16.79)]
MODEL = [G(*p) for p in MODEL_UV]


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


cnt, side, in_osm, in_osm_where = Counter(), Counter(), 0, Counter()
for j in range(d["ny"]):
    for i in range(nx):
        x, y = d["x0"] + i, d["y0"] + j
        if not (inside((x, y), fp) or near(x, y)):
            continue
        if d["z"][j * nx + i] - e["z"][j * nx + i] <= 2.5 or inside((x, y), MODEL):
            continue
        u, v = UV(x, y)
        own = [n["id"] for n in r["neighbors"] if inside((x, y), n["outer"])]
        cnt[own[0] if own else "none"] += 1
        s = ("S: Starbucks part of the block (v < -32.3)" if v < -32.3 else
             "N: Union Grill / 411 (v > -16.79)" if v > -16.79 else
             "W: street (u < 0.55), trees / poles" if u < 0.55 else "E: Joseph Stern Building (behind our rear wall)")
        side[s] += 1
        if inside((x, y), fp):
            in_osm += 1
            in_osm_where[s] += 1
out = {"lidar_only_outside_model_by_outline": dict(cnt), "by_side": dict(side), "inside_osm_outline": in_osm,
       "inside_osm_outline_by_side": dict(in_osm_where)}
json.dump(out, open(ROOT + "/blender/reference/craig_417/src/_audit.json", "w"), indent=1)
print(json.dumps(out, indent=1))
