"""Raw lidar around the rear and front of filmore_4631_4633 (review). python -I rear_points.py"""
import json, math
import numpy as np
r = json.load(open("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/filmore_4631_4633/ref.json"))
P = np.array(r["points"]).reshape(-1, 3)
TH = math.radians(6.08); c, s = math.cos(TH), math.sin(TH)
u = P[:,0]*c + P[:,1]*s; v = -P[:,0]*s + P[:,1]*c; z = P[:,2]
d = r["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1); j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
g = np.array([gz(x, y) for x, y in P[:, :2]]); h = z - g
def grid(name, u0, u1, v0, v1, du=1.0, dv=0.5, zmin=None, zmax=None):
    print("==", name, "cells: n / zmin-zmax (h above DEM median)")
    for vv in np.arange(v1, v0 - 1e-6, -dv):
        row = []
        for uu in np.arange(u0, u1, du):
            m = (u >= uu) & (u < uu + du) & (v >= vv) & (v < vv + dv) & (h > 0.7)
            if zmin is not None: m &= (z >= zmin)
            if zmax is not None: m &= (z <= zmax)
            row.append(f"{m.sum():2d}:{z[m].min():5.1f}-{z[m].max():5.1f}" if m.sum() else "     .      ")
        print(f"v{vv:5.1f}", " ".join(row))
    print("      " + " ".join(f"u{uu:<11.1f}" for uu in np.arange(u0, u1, du)))
grid("REAR (z < 7.6, below the neighbour roof)", -157, -143, 79.5, 88, zmax=7.6)
grid("FRONT yard (z < 8)", -157, -143, 62.0, 69.5, zmax=8)
# neighbour footprint
for n in r["neighbors"]:
    if n["id"] == "way/543159701":
        ring = n["outer"]; print("neighbour 543159701 in G:", [(round(x*c+y*s,2), round(-x*s+y*c,2)) for x, y in ring])
# W side (lean-to)
grid("W side (z < 9)", -160, -155, 69.5, 80, du=0.5, zmax=9)
