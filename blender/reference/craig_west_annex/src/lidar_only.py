# Offline replica of verify's lidar-only cells (DSM - DEM > 2.5 within 6 m of the OSM outline, not within one cell of
# the model's roof outline), each classified as neighbour / tree / low / other from the raw points. Writes
# src/_lidar_only.json.  python blender/reference/craig_west_annex/src/lidar_only.py
import json, math
import numpy as np
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/craig_west_annex/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
d, dm = ref["dsm"], ref["dem"]
c5, s5 = math.cos(math.radians(5.3)), math.sin(math.radians(5.3))
def uv(x, y):
    dx, dy = x + 302, y - 101
    return dx * c5 + dy * s5, -dx * s5 + dy * c5
# model roof outlines (grid G, from massing.py): main hip eaves, rear wing eaves (the deck is < 2 m tall)
RECTS = [(-4.55, 6.24, -5.95, 4.52), (-8.35, -4.10, -5.88, 3.98)]
def model(x, y):
    u, v = uv(x, y)
    return any(a <= u <= b and e <= v <= f for a, b, e, f in RECTS)
def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins
def segd(px, py, ring):
    best = 1e9
    for i in range(len(ring)):
        (ax, ay), (bx, by) = ring[i], ring[(i + 1) % len(ring)]
        t = max(0, min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
        best = min(best, math.hypot(ax + t * (bx - ax) - px, ay + t * (by - ay) - py))
    return best
ring = ref["footprint"][0]
covm, covl = set(), set()
for j in range(d["ny"]):
    for i in range(d["nx"]):
        x, y = d["x0"] + i, d["y0"] + j
        if not pip(x, y, ring) and segd(x, y, ring) >= 6:
            continue
        if model(x, y):
            covm.add((i, j))
        if d["z"][j * d["nx"] + i] - dm["z"][j * d["nx"] + i] > 2.5:
            covl.add((i, j))
dil = {(i + a, j + b) for i, j in covm for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(covl - dil)
out, cnt = [], {}
for i, j in only:
    x, y = d["x0"] + i, d["y0"] + j
    k = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    nb = next((n["id"] for n in ref["neighbors"] if pip(x, y, n["outer"] if isinstance(n["outer"][0][0], float) else n["outer"][0])), None)
    zs = P[k, 2] if k.any() else np.array([0.0])
    g = dm["z"][j * d["nx"] + i]
    if nb:
        cls = "neighbour " + nb
    elif zs.max() - g > 10 or zs.max() - zs.min() > 3:
        cls = "tree"
    elif zs.max() - g < 3.5:
        cls = "low (car / rail / shrub)"
    else:
        cls = "other"
    cnt[cls.split(" way")[0] if cls.startswith("neighbour") is False else cls] = cnt.get(cls.split(" way")[0] if cls.startswith("neighbour") is False else cls, 0) + 1
    out.append(dict(x=x, y=y, cls=cls, zmax=round(float(zs.max()), 2), zmin=round(float(zs.min()), 2), ground=g))
json.dump(out, open(ROOT + "/blender/reference/craig_west_annex/src/_lidar_only.json", "w"), indent=1)
print("lidar-only cells", len(only), cnt)
for o in out:
    if o["cls"] == "other" or o["cls"].startswith("low"):
        print(" ", o)
