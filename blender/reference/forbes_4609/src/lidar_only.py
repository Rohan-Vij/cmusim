# Pepper Space (forbes_4609), adapted from forbes_4611_chipotle/src/lidar_only.py.
# Classifies the IoU misses of `hero.mjs verify` (same masks as blender/scripts/verify_against_lidar.py: DSM cells within
# 6 m of the OSM outline, lidar structure = dsm - dem > 2.5 m, model = the massing footprint, which is > 2 m tall
# everywhere). Each lidar-only cell is attributed to the neighbour OSM outline that contains it (ref.json neighbors,
# 0.6 m tolerance), else "other" with its DSM height, and the tolerant IoU is recomputed without neighbour cells.
#   python lidar_only.py
import json, math
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/forbes_4609/ref.json"))
OX, OY, TH = -223.20, -49.50, math.radians(2.5)
c, s = math.cos(TH), math.sin(TH)
WEST, EAST, FRONT, REAR = -8.05, 0.09, -0.20, 26.15   # keep in step with src/massing.py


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
# forbes_4615 hero's lidar-fitted upper box (blender/reference/forbes_4615/NOTES.md, world corners SW SE NE NW)
F4615 = [(-214.58, -46.07), (-181.13, -44.98), (-182.15, -13.75), (-215.60, -14.85)]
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
        if min(WEST, -7.94 - 1.11 * (v - 0.77) / 27.42) <= u <= EAST and FRONT <= v <= REAR:   # incl. the Stern filler
            cov_m.add((i, j))
        if zd - zg > 2.5:
            cov_l.add((i, j)); zd_of[(i, j)] = (round(zd, 2), round(zg, 2))


def dil(S):
    return {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}


only_l = sorted(cov_l - dil(cov_m)); only_m = sorted(cov_m - dil(cov_l))
print("cells: model", len(cov_m), "lidar", len(cov_l), "lidar-only", len(only_l), "model-only", len(only_m),
      "tolerant IoU", round(1 - (len(only_l) + len(only_m)) / len(cov_m | cov_l), 4))
by = {}
for (i, j) in only_l:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    who = "other"
    u, v = to_g(x, y)
    for n in r["neighbors"]:
        if pip(x, y, n["outer"]) or seg_d(x, y, n["outer"]) < 0.6:
            who = f'{n["id"]} {n["name"]}'; break
    if who != "other":
        pass
    elif seg_d(x, y, F4615) < 2.6 or pip(x, y, F4615):
        who = "forbes_4615 hero: lidar box (2.4 m W of its OSM outline) over Zebina Way"
    elif u < WEST and v < 1.5:
        who = "way/172661098 Joseph Stern Building front (its facade stands ~1 m south of its OSM edge)"
    elif u > EAST and v < 29.0:
        who = "way/171843174 Chipotle (the forbes_4611_chipotle hero: real front/east faces outside its OSM outline)"
    elif v < -1.0:
        who = "Forbes Ave sidewalk / street: utility pole, streetlight, street trees, signs"
    elif v > REAR:
        who = "behind the rear wall: trees and the yard structure (roof 9.0) behind Stern / Pepper Space"
    by.setdefault(who, []).append((x, y, *zd_of[(i, j)], *[round(t, 1) for t in to_g(x, y)]))
for k, L in by.items():
    print(f"{k}: {len(L)}")
    if k == "other":
        for e in L:
            print("   x %.0f y %.0f dsm %.2f dem %.2f  (u %.1f v %.1f)" % e)
nb = {c_ for k, L in by.items() if k != "other" for c_ in [(int(e[0] - dsm["x0"]), int(e[1] - dsm["y0"])) for e in L]}
cl = cov_l - nb
ol = sorted(cl - dil(cov_m))
print("without neighbour cells: lidar-only", len(ol), "tolerant IoU", round(1 - (len(ol) + len(only_m)) / len(cov_m | cl), 4))
