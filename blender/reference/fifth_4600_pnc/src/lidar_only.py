# Classifies the IoU misses of `hero.mjs verify` (same masks as blender/scripts/verify_against_lidar.py: DSM cells within
# 6 m of the OSM outline, lidar structure = dsm - dem > 2.5 m, model = the massing roof footprint). Each lidar-only cell
# is attributed to a neighbour OSM outline (ref.json neighbors, 0.6 m tolerance) or to a named object by position in
# grid G, with the vertical spread of the raw returns in the cell (trees spread over metres; roofs and canopies do not),
# and the tolerant IoU is recomputed without the cells that belong to something else.
#   python lidar_only.py
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/fifth_4600_pnc/ref.json"))
OX, OY, TH = -279.23, 160.42, math.radians(5.5)
c, s = math.cos(TH), math.sin(TH)
WEST, EAST, SOUTH, NORTH = 1.55, 24.85, -1.35, 43.85   # keep in step with src/massing.py
P = np.array(r["points"], float).reshape(-1, 3)


def to_g(x, y):
    dx, dy = x - OX, y - OY
    return dx * c + dy * s, -dx * s + dy * c


def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def seg_d(x, y, ring):
    best = 1e9
    for i in range(len(ring)):
        ax, ay = ring[i]; bx, by = ring[(i + 1) % len(ring)]
        L2 = (bx - ax) ** 2 + (by - ay) ** 2
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max(L2, 1e-9)))
        best = min(best, math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y))
    return best


fp = r["footprint"][0]
dsm, dem = r["dsm"], r["dem"]
nx, ny = dsm["nx"], dsm["ny"]
cov_m, cov_l, zd_of = set(), set(), {}
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        if not pip(x, y, fp) and seg_d(x, y, fp) >= 6.0:
            continue
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        u, v = to_g(x, y)
        if WEST <= u <= EAST and SOUTH <= v <= NORTH:
            cov_m.add((i, j))
        if zd - zg > 2.5:
            cov_l.add((i, j)); zd_of[(i, j)] = (round(zd, 2), round(zg, 2))


def dil(S):
    return {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}


def spread(x, y):
    m = (P[:, 0] >= x) & (P[:, 0] < x + 1) & (P[:, 1] >= y) & (P[:, 1] < y + 1)
    return (round(float(np.ptp(P[m, 2])), 2) if m.sum() > 1 else 0.0), int(m.sum())


only_l = sorted(cov_l - dil(cov_m)); only_m = sorted(cov_m - dil(cov_l))
print("cells: model", len(cov_m), "lidar", len(cov_l), "lidar-only", len(only_l), "model-only", len(only_m),
      "tolerant IoU", round(1 - (len(only_l) + len(only_m)) / len(cov_m | cov_l), 4))
by = {}
for (i, j) in only_l:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    u, v = to_g(x + 0.5, y + 0.5)
    zd, zg = zd_of[(i, j)]
    sp, n = spread(x, y)
    who = "other"
    for nb in r["neighbors"]:
        if pip(x + 0.5, y + 0.5, nb["outer"]) or seg_d(x + 0.5, y + 0.5, nb["outer"]) < 0.6:
            who = f'{nb["id"]} {nb["name"]}'; break
    if who != "other":
        pass
    elif u > EAST and 23.4 <= v <= 27.3 and zd < 12.0:
        who = "east: sloped canopy against the east edge (11.45 -> 10.8), not part of the massing"
    elif u < WEST and 16.5 <= v <= 23.0 and zd < 10.6:
        who = "S Craig St sidewalk: bus shelter roof (flat 10.0-10.1)"
    elif v < SOUTH and zd > 11.9 and zd < 13.4 and sp < 1.0:
        who = "south: overhead wires (sagging line at v -4.1, Z 12.2-13.0)"
    elif sp >= 1.0 or zd > 14.5:
        who = "tree / pole (returns spread >= 1 m or above the roof)"
    elif v > NORTH and 10.5 <= u <= 12.8 and v < 48.5:
        who = "Fifth Ave plaza: PNC sign pylon (Street View Sep 2026, about 3 m tall)"
    elif n <= 3 and (u < WEST - 1.0 or u > EAST + 1.0 or v < SOUTH - 1.0 or v > NORTH + 1.0):
        who = "sparse DSM-only returns off the walls (street-tree crown edges, poles, signals, wires; <= 3 raw returns)"
    by.setdefault(who, []).append((x, y, zd, zg, sp, n, round(u, 1), round(v, 1)))
for k, L in sorted(by.items(), key=lambda t: -len(t[1])):
    print(f"{k}: {len(L)}")
    if k == "other":
        for e in L:
            print("   x %.0f y %.0f dsm %.2f dem %.2f spread %.2f n %d (u %.1f v %.1f)" % e)
nb_ = {(int(e[0] - dsm["x0"]), int(e[1] - dsm["y0"])) for k, L in by.items() if k != "other" for e in L}
cl = cov_l - nb_
ol = sorted(cl - dil(cov_m))
print("without attributed cells: lidar-only", len(ol), "tolerant IoU", round(1 - (len(ol) + len(only_m)) / len(cov_m | cl), 4))
