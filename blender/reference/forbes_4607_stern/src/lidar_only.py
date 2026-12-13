# Joseph Stern Building (forbes_4607_stern), adapted from forbes_4609/src/lidar_only.py.
# Classifies the IoU misses of `hero.mjs verify` (same masks as blender/scripts/verify_against_lidar.py: DSM cells within
# 6 m of the OSM outline, lidar structure = dsm - dem > 2.5 m, model = the massing footprint, > 2 m tall everywhere).
# Each lidar-only cell is attributed to the neighbour OSM outline (ref.json neighbors, 0.6 m tolerance) or to a
# neighbour hero's lidar outline, else to the street / yard by position, else "other"; the tolerant IoU is then
# recomputed without neighbour cells.
#   python lidar_only.py
import json, math
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/forbes_4607_stern/ref.json"))
OX, OY, TH = -223.20, -49.50, math.radians(2.5)
c, s = math.cos(TH), math.sin(TH)
# keep in step with src/massing.py: outline incl. the west slot filler and the pylon
WEST_F, EAST, FRONT, REAR = -22.64, -8.04, 0.02, 26.90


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


def nb_w(v):
    return -23.06 - 0.0432 * (v + 0.11)


def in_model(u, v):
    if -13.0 <= u <= -12.3 and -0.75 <= v <= FRONT:      # pylon
        return True
    w = nb_w(v) if v < 17.72 else (-23.22 if v < 18.8 else -22.34 - 0.04 * (v - 18.82))
    return w <= u <= EAST and FRONT <= v <= REAR


# neighbour heroes' lidar outlines (world corners from their NOTES), real walls lie outside their OSM outlines
HEROES = {
    "craig_428_starbucks hero (Starbucks block, way/1306720931)": [(-260.88, -51.18), (-246.23, -50.62), (-247.20, -39.54), (-261.79, -40.82)],
    "craig_417 hero (Sushi Fuku, way/172661493)": [(-261.79, -40.81), (-247.20, -39.53), (-247.78, -32.85), (-247.13, -32.80),
                                                   (-247.22, -31.75), (-246.33, -31.67), (-247.00, -23.94), (-263.14, -25.35)],
    "forbes_4609 hero (Pepper Space, way/172658860)": [(-231.23, -50.05), (-223.10, -49.70), (-224.25, -23.37), (-232.38, -23.73)],
}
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
        if in_model(u, v):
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
    u, v = to_g(x, y)
    who = "other"
    for k, ring in HEROES.items():
        if pip(x, y, ring) or seg_d(x, y, ring) < 0.8:
            who = k; break
    if who == "other":
        for n in r["neighbors"]:
            if pip(x, y, n["outer"]) or seg_d(x, y, n["outer"]) < 0.6:
                who = f'{n["id"]} {n["name"]}'; break
    if who == "other":
        if v < -1.0:
            who = "Forbes Ave sidewalk / street: buses at the stop, poles, signal mast, street trees"
        elif v > REAR:
            who = "behind the rear wall: Union Grill (craig_413) roof and yard structures"
    by.setdefault(who, []).append((x, y, *zd_of[(i, j)], *[round(t, 1) for t in to_g(x, y)]))
for k, L in sorted(by.items(), key=lambda kv: -len(kv[1])):
    print(f"{k}: {len(L)}")
    if k == "other":
        for e in L:
            print("   x %.0f y %.0f dsm %.2f dem %.2f  (u %.1f v %.1f)" % e)
nb = {c_ for k, L in by.items() if k != "other" for c_ in [(int(e[0] - dsm["x0"]), int(e[1] - dsm["y0"])) for e in L]}
cl = cov_l - nb
ol = sorted(cl - dil(cov_m))
print("without neighbour cells: lidar-only", len(ol), "tolerant IoU", round(1 - (len(ol) + len(only_m)) / len(cov_m | cl), 4))
