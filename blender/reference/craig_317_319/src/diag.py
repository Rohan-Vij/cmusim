# Diagnostics for the lidar check: every roof-residual cell and every lidar-only / model-only cell, in grid G.
#   blender -b blender/craig_317_319.blend --python blender/reference/craig_317_319/src/diag.py
import math
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY, TH = -266.26, 5.73, 5.0
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def g(x, y):
    dx, dy = x - OX, y - OY
    return round(dx * c + dy * s, 1), round(-dx * s + dy * c, 1)
G_ = {"REF_JSON": ROOT + "/blender/reference/craig_317_319/ref.json", "MODEL_COLLECTION": "CRAIG_317_319", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), G_)
print("RESIDUALS (u, v, model h, dsm h, r)")
for w in sorted(G_["worst"], key=lambda w: g(w[1], w[2])):
    u, v = g(w[1], w[2])
    print("  RES u %5.1f v %5.1f  model %.2f dsm %.2f r %+.2f" % (u, v, w[3] - 5.8, w[4] - 5.8, w[3] - w[4]))
d = G_["dsm"]
for nm in ("only_lidar", "only_model"):
    pts = sorted(g(d["x0"] + i * d["cell"], d["y0"] + j * d["cell"]) for i, j in G_[nm])
    print(nm.upper(), len(pts))
    print("  ", " ".join("(%g,%g)" % p for p in pts))

# ---- masked IoU: lidar-only cells attributed to known non-model surfaces ----
def why(u, v):
    if v < -0.4: return "407 S Craig roof (S neighbour)"
    if u < 4.4 and 9.4 <= v <= 20.6: return "2024 Lucca patio tent (removed by Sep 2026)"
    if u < 4.4: return "S Craig St tree / front awning / 407 front"
    if v > 20.0: return "Filmore St object at h 3.7 (v 20.8-25)"
    if u > 23.4: return "N passage / way/173059419 / 407 NE"
    return None
from collections import Counter
cnt, left = Counter(), []
for i, j in G_["only_lidar"]:
    u, v = g(d["x0"] + i * d["cell"], d["y0"] + j * d["cell"])
    w = why(u, v)
    (cnt.update([w]) if w else left.append((u, v)))
print("LIDAR_ONLY_BY_CAUSE", dict(cnt), "UNEXPLAINED", left)
mask = {(i, j) for i, j in G_["only_lidar"] if why(*g(d["x0"] + i * d["cell"], d["y0"] + j * d["cell"]))}
U = (G_["cov_m"] | G_["cov_l"]) - mask
nl = len([p for p in G_["only_lidar"] if p not in mask])
print("MASKED_IOU_TOLERANT %.4f" % (1 - (nl + len(G_["only_model"])) / max(len(U), 1)))
print("MASKED_IOU %.4f" % (len(G_["cov_m"] & G_["cov_l"]) / max(len(U), 1)))

# ---- raw-point residuals: every lidar point inside the model outline vs the model top at that xy ----
import json, mathutils, numpy as np
P = np.array(json.load(open(G_["REF_JSON"], encoding="utf-8"))["points"]).reshape(-1, 3)
res = []
for x, y, z in P:
    u, v = g(x, y)
    if not (4.7 <= u <= 23.0 and 0.2 <= v <= 19.2):
        continue
    hit = G_["bvh"].ray_cast(mathutils.Vector((x, y, 500.0)), mathutils.Vector((0, 0, -1)))
    if hit[0] is not None:
        res.append(z - hit[0].z)
r = np.array(res)
a = np.abs(r)
print("POINTS n %d  median |r| %.3f  p95 |r| %.3f  bias %.3f  frac within 0.3 m %.3f" % (len(r), np.median(a), np.percentile(a, 95), np.median(r), (a < 0.3).mean()))
# where the big point residuals are (1 m cells, count of |r| > 1 m with the median signed r)
big = {}
for x, y, z in P:
    u, v = g(x, y)
    if not (4.7 <= u <= 23.0 and 0.2 <= v <= 19.2):
        continue
    hit = G_["bvh"].ray_cast(mathutils.Vector((x, y, 500.0)), mathutils.Vector((0, 0, -1)))
    if hit[0] is not None and abs(z - hit[0].z) > 1.0:
        big.setdefault((int(u), int(v)), []).append(round(z - hit[0].z, 1))
for k in sorted(big, key=lambda k: -len(big[k]))[:25]:
    print("BIG cell u %d v %d  n %d  median r %+.1f" % (k[0], k[1], len(big[k]), float(np.median(big[k]))))
