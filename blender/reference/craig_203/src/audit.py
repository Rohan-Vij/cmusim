"""Run in Blender after massing: classify every lidar-only cell of the verify check by what is there (neighbour
outlines from ref.json, trees = high spread, else unexplained). Writes src/_audit.json."""
import json, math
import bpy
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "craig_203"
TH = math.radians(4.957)
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": "CRAIG_203", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
ref = g["ref"]; dsm = ref["dsm"]
def pin(x, y, ring):
    ins = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins
def near(x, y, ring, d):
    return any(pin(x + dx, y + dy, ring) for dx in (-d, 0, d) for dy in (-d, 0, d))
out = {}
for (i, j) in g["only_lidar"]:
    x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
    zd = dsm["z"][j * dsm["nx"] + i]
    who = None
    for nb in ref["neighbors"]:
        if pin(x, y, nb["outer"]):
            who = nb["id"] + " " + (nb.get("name") or ""); break
    if who is None:
        for nb in ref["neighbors"]:
            if near(x, y, nb["outer"], 1.0):
                who = "~" + nb["id"] + " " + (nb.get("name") or ""); break
    if who is None:
        who = "inside own footprint" if pin(x, y, ref["footprint"][0]) else "open ground (tree/wire/fence)"
    u = x * math.cos(TH) + y * math.sin(TH); v = -x * math.sin(TH) + y * math.cos(TH)
    out.setdefault(who, []).append((round(u, 1), round(v, 1), round(zd, 2)))
for k, v in sorted(out.items(), key=lambda kv: -len(kv[1])):
    print("AUDIT", len(v), k, v[:6])
json.dump(out, open(ROOT + f"/blender/reference/{SLUG}/src/_audit.json", "w"), indent=0)

# ---- raw-point roof check: every lidar return over the model (z > 12.5), model top by a vertical ray ----
import mathutils, numpy as np
P = np.array(ref["points"]).reshape(-1, 3)
bvh = g["bvh"]
res = []
for x, y, zp in P:
    if zp < 12.5:
        continue
    hit = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), mathutils.Vector((0, 0, -1)))
    if hit[0] is None or hit[0].z < 12.5:
        continue
    res.append((zp - hit[0].z, x, y))
r = np.array([a[0] for a in res])
tree = r > 1.5
rr = np.abs(r[~tree])
print("RAW returns over model", len(r), "tree-like (>1.5 m above)", int(tree.sum()),
      "| rest: median |res| %.3f p90 %.3f p95 %.3f, bias %.3f" % (np.median(rr), np.percentile(rr, 90), np.percentile(rr, 95), np.median(r[~tree])))
for lim in (0.3, 0.6, 1.0):
    print("RAW |res| >", lim, int((rr > lim).sum()))
import collections
cl = collections.defaultdict(list)
for d, x, y in res:
    if 0.6 < abs(d) <= 1.5:
        uu = x * math.cos(TH) + y * math.sin(TH); vv = -x * math.sin(TH) + y * math.cos(TH)
        cl[(round(uu), round(vv))].append(round(d, 2))
for k in sorted(cl): print("BAD", k, cl[k])
