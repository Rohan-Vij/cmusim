# Re-creates verify_against_lidar.py's masks (1 m DSM cells within 6 m of the OSM outline; lidar = dsm-dem > 2.5;
# model = massing top - dem > 2) with the massing outline from massing.py, and classifies every lidar-only cell
# (beyond the 1-cell tolerance) by raw points: inside / within 1.5 m of a neighbour's OSM ring, multi-return tree crown
# (raw z spread > 1.2 m), or smooth. Prints the tolerant IoU with neighbour + tree cells masked out.
import json, sys
import numpy as np
from shapely.geometry import Polygon, Point
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/src")
from frame import G
B = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/oakland_post_office/"
r = json.load(open(B + "ref.json"))
P = np.load(B + "src/_pts.npy")
src = open(B + "src/massing.py").read()
ns = {}
exec(src.split("V = []")[0].replace("import bpy", "").replace("import bmesh", ""), ns)
g = lambda pts: Polygon([G(u, v) for u, v in pts])
Gf = ns["G"]
front = Polygon(ns["rectG"](ns["U_FRONT"], ns["U_STEP"], ns["V_FRONT_SE"], ns["V_NW"]))
MAIN = [(ns["U_STEP"], ns["V_MAIN_SE"]), (ns["U_MAIN_JOG"], ns["V_MAIN_SE"]), (ns["U_MAIN_JOG"], ns["V_MAIN_SE2"]),
        (ns["u_ne"](ns["V_MAIN_SE2"]), ns["V_MAIN_SE2"]), (ns["U_TIP"], ns["V_TIP"]), (ns["U_TIP_NW"], ns["V_NW"]),
        (ns["U_STEP"], ns["V_NW"])]
CAN = [(ns["U_CAN_W"], ns["V_CAN_SE"]), (ns["u_can_ne"](ns["V_CAN_SE"]), ns["V_CAN_SE"]),
       (ns["u_can_ne"](ns["V_MAIN_SE2"]), ns["V_MAIN_SE2"]), (ns["U_MAIN_JOG"], ns["V_MAIN_SE2"]),
       (ns["U_STEP"], ns["V_FRONT_SE"]), (ns["U_CAN_W"], ns["V_FRONT_SE"])]
model = front.union(g(MAIN)).union(g(CAN)).buffer(0)
fp = Polygon(r["footprint"][0])
neigh = [Polygon(n["outer"]).buffer(1.5) for n in r["neighbors"] if len(n["outer"]) >= 3]
dsm, dem = r["dsm"], r["dem"]
nx, ny = dsm["nx"], dsm["ny"]
cov_m, cov_l = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i, dsm["y0"] + j
        p = Point(x, y)
        if not fp.contains(p) and fp.exterior.distance(p) >= 6.0:
            continue
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        if model.contains(p):
            cov_m.add((i, j))
        if zd - zg > 2.5:
            cov_l.add((i, j))
dil = lambda s: {(i + a, j + b) for i, j in s for a in (-1, 0, 1) for b in (-1, 0, 1)}
ol = sorted(cov_l - dil(cov_m)); om = sorted(cov_m - dil(cov_l))
print("cells model", len(cov_m), "lidar", len(cov_l), "lidar-only", len(ol), "model-only", len(om))
print("tolerant IoU (approx, polygon coverage)", round(1 - (len(ol) + len(om)) / len(cov_m | cov_l), 4))
cat = {"neighbour": [], "tree": [], "smooth": [], "dsm_only": []}
for i, j in ol:
    x, y = dsm["x0"] + i, dsm["y0"] + j
    if any(n.contains(Point(x, y)) for n in neigh):
        cat["neighbour"].append((x, y)); continue
    k = (abs(P[:, 0] - x) <= 0.5) & (abs(P[:, 1] - y) <= 0.5)
    if k.sum() < 2:
        cat["dsm_only"].append((x, y)); continue
    zs = P[k, 2]
    (cat["tree"] if np.percentile(zs, 95) - np.percentile(zs, 5) > 1.2 else cat["smooth"]).append((x, y, round(float(zs.max()), 1)))
for k_, v_ in cat.items():
    print(k_, len(v_), v_[:25])
masked = set((i, j) for i, j in ol if (dsm["x0"] + i, dsm["y0"] + j) in set(cat["neighbour"]) |
             set((a, b) for a, b, *_ in cat["tree"]))
cl = cov_l - masked
ol2 = sorted(cl - dil(cov_m)); om2 = sorted(cov_m - dil(cl))
print("tree+neighbour-masked tolerant IoU", round(1 - (len(ol2) + len(om2)) / len(cov_m | cl), 4))

# overlay PNG: lidar top view (src/topview.py colours) + model outline (white) + lidar-only cells by class
from PIL import Image, ImageDraw
im = Image.open(B + "renders/lidar_top_-1_6.png").convert("RGB")
d = ImageDraw.Draw(im)
x0, y1, S = -640, -500, 8
px = lambda x, y: ((x - x0) * S, (y1 - y) * S)
for poly in (getattr(model, "geoms", [model])):
    d.line([px(*q) for q in poly.exterior.coords], fill=(255, 255, 255), width=2)
col = {"neighbour": (255, 0, 255), "tree": (0, 255, 0), "smooth": (255, 255, 0), "dsm_only": (0, 255, 255)}
for k_, v_ in cat.items():
    for c_ in v_:
        a, b = px(c_[0], c_[1])
        d.rectangle([a - 3, b - 3, a + 3, b + 3], outline=col[k_])
im.save(B + "renders/iou_cells.png")
print("saved renders/iou_cells.png")

# where the smooth / DSM-only leftovers sit (grid G): street side of the Bouquet face = overhead wires and poles,
# SE of / beside the dock canopy = parked box trucks and LLVs, NW of the NW face / N of the tip = vegetation on the
# Joncaire slope (Street View Mar 2025)
from frame import to_uv
zone = {"bouquet_wires": 0, "lot_vehicles": 0, "joncaire_slope_veg": 0, "ne_slope_veg": 0, "other": []}
for c_ in cat["smooth"] + cat["dsm_only"]:
    uu, vv = to_uv(c_[0], c_[1])
    if uu < ns["U_FRONT"] - 0.5:
        zone["bouquet_wires"] += 1
    elif vv < ns["V_MAIN_SE"] + 0.5 and uu < -780:
        zone["lot_vehicles"] += 1
    elif vv > ns["V_NW"] + 0.5:
        zone["joncaire_slope_veg"] += 1
    elif uu > ns["u_ne"](vv):
        zone["ne_slope_veg"] += 1
    else:
        zone["other"].append((c_[0], c_[1], round(uu, 1), round(vv, 1)))
print("leftover zones", zone)
