# Classify verify's lidar-only cells in grid G (read-only; does not save):
#   blender -b blender/pittsburgh_athletic_association.blend --python blender/reference/pittsburgh_athletic_association/src/lidar_only.py
import json, math
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG = "pittsburgh_athletic_association"
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": SLUG.upper(), "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
dsm, dem = g["dsm"], g["dem"]
c, s = math.cos(math.radians(43.45)), math.sin(math.radians(43.45))
cls = {}
rows = []
for i, j in g["only_lidar"]:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    u, v = x * c + y * s, -x * s + y * c
    h = dsm["z"][j * dsm["nx"] + i] - dem["z"][j * dsm["nx"] + i]
    k = ("NW: Oaklander Hotel podium/porte-cochere (v > 543)" if v > 543.0 else
         "SW: Bigelow Blvd curb (u < -594.6): vehicles / bus shelter / areaway rail" if u < -594.6 else
         "NE: Lytton Ave side (u > -533)" if u > -533.0 else
         "SE: Fifth Ave side (v < 509)" if v < 509.0 else "inside")
    cls.setdefault(k, []).append(round(h, 1))
    rows.append((round(u, 1), round(v, 1), round(h, 1)))
for k, hs in cls.items():
    print("CLASS", k, len(hs), "height above ground min/median/max", min(hs), sorted(hs)[len(hs) // 2], max(hs))
for r in rows:
    if r[1] <= 543.0 and r[0] >= -594.6:
        print("OTHER", r)
