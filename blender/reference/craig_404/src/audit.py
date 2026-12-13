"""Run in Blender after massing: classify every lidar-only cell of the verify check (neighbour outlines from ref.json,
the own OSM outline, else open ground = trees / vehicles / wires) and report a masked IoU that ignores cells inside
neighbour outlines or more than 1 m outside our own walls. Writes src/_audit.json.
  blender -b blender/craig_404.blend --python blender/reference/craig_404/src/audit.py"""
import json, math
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "craig_404"
OX, OY, TH = -314.244, 8.835, math.radians(4.875)
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": "CRAIG_404", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
ref = g["ref"]; dsm = ref["dsm"]; dem = ref["dem"]


def pin(x, y, ring):
    ins = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


def G(x, y):
    dx, dy = x - OX, y - OY
    return dx * math.cos(TH) + dy * math.sin(TH), -dx * math.sin(TH) + dy * math.cos(TH)


out = {}
for (i, j) in g["only_lidar"]:
    x, y = dsm["x0"] + i * dsm["cell"], dsm["y0"] + j * dsm["cell"]
    k = j * dsm["nx"] + i
    hgt = dsm["z"][k] - dem["z"][k]
    who = None
    for nb in ref["neighbors"]:
        if pin(x, y, nb["outer"]):
            who = nb["id"] + " " + (nb.get("name") or "")[:30]; break
    if who is None:
        who = "inside own OSM outline" if pin(x, y, ref["footprint"][0]) else "open ground (tree/vehicle/wire)"
    u, v = G(x, y)
    out.setdefault(who, []).append((round(u, 1), round(v, 1), round(hgt, 2)))
for kk, vv in sorted(out.items(), key=lambda kv: -len(kv[1])):
    print("AUDIT", len(vv), kk, vv[:8])
own = out.get("inside own OSM outline", [])
cov_m, cov_l = g["cov_m"], g["cov_l"]
# masked IoU: only cells within 1 m of the model footprint count
near_m = g["dilate"](cov_m)
ml = cov_l & near_m
only_l = ml - g["dilate"](cov_m)
only_m = cov_m - g["dilate"](cov_l)
print("MASKED_IOU", round(1 - (len(only_l) + len(only_m)) / max(len(cov_m | ml), 1), 4), "own-outline lidar-only", len(own))
json.dump(out, open(ROOT + f"/blender/reference/{SLUG}/src/_audit.json", "w"), indent=0)
