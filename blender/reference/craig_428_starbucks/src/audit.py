# Lidar-only cell audit for craig_428_starbucks: which lidar structure cells (DSM - DEM > 2.5 m) inside or within 6 m of
# the OSM outline lie outside the model footprint (outline + cornices), and whose they are. Classified in grid G
# (craig_411 / 417 grid): north of the split (v > -32.3) = the same block's craig_417 part; east of the rear wall
# (u > 16.05) = Joseph Stern Building; south of the Forbes cornice / west of the Craig cornice = street (trees, poles,
# signals); cells within 1 m of the model outline are DSM edge smear. Also lists the DSM height above ground of each street cell. Writes src/_audit.json.
# Plain python, no Blender:  python blender/reference/craig_428_starbucks/src/audit.py
import json, math
from collections import Counter
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/craig_428_starbucks/ref.json", encoding="utf-8"))
d, e = r["dsm"], r["dem"]
nx = d["nx"]
OX, OY, TH = -266.0, -8.75, 5.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def UV(x, y):
    dx, dy = x - OX, y - OY
    return dx * _c + dy * _s, -dx * _s + dy * _c


def s_face(u, dd=0.0):
    return -42.65 - 0.049 * u + dd


# massing.py outline + the cornice strips (outer faces u 0.55 and 0.85 m south of the Forbes face)
MODEL_UV = [(0.55, s_face(0.55, -0.85)), (16.05, s_face(16.05, -0.85)), (16.05, -32.31), (0.55, -32.31)]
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


def near(x, y, dd=6.0, ring=None):
    ring = ring or fp
    for k in range(len(ring)):
        (ax, ay), (bx, by) = ring[k], ring[(k + 1) % len(ring)]
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
        if math.hypot(ax + (bx - ax) * t - x, ay + (by - ay) * t - y) < dd:
            return True
    return False


cnt, side, in_osm, in_osm_where, street = Counter(), Counter(), 0, Counter(), []
for j in range(d["ny"]):
    for i in range(nx):
        x, y = d["x0"] + i, d["y0"] + j
        if not (inside((x, y), fp) or near(x, y)):
            continue
        dh = d["z"][j * nx + i] - e["z"][j * nx + i]
        if dh <= 2.5 or inside((x, y), MODEL):
            continue
        u, v = UV(x, y)
        own = [n["id"] for n in r["neighbors"] if inside((x, y), n["outer"])]
        cnt[own[0] if own else "none"] += 1
        if near(x, y, 1.0, MODEL) and v < -32.3:
            s = "edge: within 1 m of our cornices (1 m max-surface DSM smear of the cornice edge)"
        elif v > -32.3 and u > 0.55:
            s = "N: craig_417 part of the same block (v > -32.3, roof continues with no step)"
        elif u > 16.05 and v > s_face(u, -0.85):
            s = "E: Joseph Stern Building (behind our rear wall)"
        else:
            s = "S/W: Forbes Ave / S Craig St (street trees, poles, signals)"
            street.append((round(x, 1), round(y, 1), round(dh, 1), own[0] if own else ""))
        side[s] += 1
        if inside((x, y), fp):
            in_osm += 1
            in_osm_where[s] += 1
out = {"model_outline_world": [tuple(round(c, 2) for c in p) for p in MODEL],
       "lidar_only_outside_model_by_outline": dict(cnt), "by_side": dict(side), "inside_osm_outline": in_osm,
       "inside_osm_outline_by_side": dict(in_osm_where), "street_cells_x_y_dh_owner": street}
json.dump(out, open(ROOT + "/blender/reference/craig_428_starbucks/src/_audit.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "street_cells_x_y_dh_owner"}, indent=1))
print("street cells:", street)
