# Which DSM cells near the outline does the lidar see as structure (dsm - dem > 2.5) that the model does not cover
# (beyond one cell)? Mirrors verify_against_lidar.py's tolerant IoU with the model approximated by its outline, and
# labels each cell with the OSM neighbour that contains it (else '-', i.e. a tree or unmapped).
import json, math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
r = json.load(open(ROOT + "/blender/reference/henry_4612/ref.json", encoding="utf-8"))
OX, OY, TH = -245.064, 131.335, 4.96
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
G = lambda x, y: ((x - OX) * c + (y - OY) * s, -(x - OX) * s + (y - OY) * c)
OUT = [(-0.70, -0.30), (9.75, -0.30), (9.75, 4.45), (9.85, 4.45), (9.85, 15.40), (0.98, 15.40), (0.98, 5.20), (-0.70, 5.20)]
def pin(x, y, ring):
    ins = False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins
def dseg(p, a, b):
    a, b, p = np.array(a), np.array(b), np.array(p)
    t = max(0, min(1, np.dot(p - a, b - a) / max(np.dot(b - a, b - a), 1e-9)))
    return np.linalg.norm(a + (b - a) * t - p)
fp = r["footprint"][0]
dsm, dem = r["dsm"], r["dem"]
nx, ny = dsm["nx"], dsm["ny"]
cm, cl = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        if not pin(x, y, fp) and min(dseg((x, y), fp[k], fp[(k + 1) % len(fp)]) for k in range(len(fp))) >= 6:
            continue
        if pin(*G(x, y), OUT):
            cm.add((i, j))
        if dsm["z"][j * nx + i] - dem["z"][j * nx + i] > 2.5:
            cl.add((i, j))
dil = lambda S: {(i + a, j + b) for i, j in S for a in (-1, 0, 1) for b in (-1, 0, 1)}
ol, om = sorted(cl - dil(cm)), sorted(cm - dil(cl))
print("model", len(cm), "lidar", len(cl), "lidar-only", len(ol), "model-only", len(om), "tol IoU %.3f" % (1 - (len(ol) + len(om)) / len(cm | cl)))
# classify: 'neighbour' = within 1.5 m of an OSM neighbour outline; 'tree' = raw returns in the 3x3 m block around the
# cell spread over > 1.2 m (p90 - p10, canopy) or inside a detected tree crown (public/data/trees.json); else 'other'
P = np.array(r["points"]).reshape(-1, 3)
trees = json.load(open(ROOT + "/public/data/trees.json", encoding="utf-8"))["trees"]
cnt = {}
for i, j in ol:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    near_n = [n["id"] for n in r["neighbors"] if pin(x, y, n["outer"]) or
              min(dseg((x, y), n["outer"][k], n["outer"][(k + 1) % len(n["outer"])]) for k in range(len(n["outer"]))) < 1.5]
    k = (abs(P[:, 0] - x) < 1.5) & (abs(P[:, 1] - y) < 1.5)
    spread = np.percentile(P[k, 2], 90) - np.percentile(P[k, 2], 10) if k.sum() > 3 else 0.0
    in_crown = [t["id"] for t in trees if math.hypot(t["x"] - x, t["y"] - y) < t["r"]]
    lab = "neighbour " + near_n[0] if near_n else ("tree" if spread > 1.2 or in_crown else "other")
    cnt[lab.split()[0]] = cnt.get(lab.split()[0], 0) + 1
    u, v = G(x, y)
    print("lidar-only xy (%.0f, %.0f)  G (%5.1f, %5.1f)  dsm-dem %4.1f  spread %4.1f  %s %s" % (
        x, y, u, v, dsm["z"][j * nx + i] - dem["z"][j * nx + i], spread, lab, ",".join(in_crown)))
print("classified", cnt)
for i, j in om:
    print("model-only", dsm["x0"] + i, dsm["y0"] + j)
