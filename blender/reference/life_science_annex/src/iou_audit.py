"""Life Science Annex: classify the verify's lidar-only cells (run inside Blender after massing.py, or standalone via
blender -b blender/life_science_annex.blend --python this). Writes renders/review/lidar_only.json"""
import json, math
from pathlib import Path
import bpy, mathutils
from mathutils.bvhtree import BVHTree
ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
ref = json.load(open(ROOT / "blender/reference/life_science_annex/ref.json"))
import numpy as np
P = np.array(ref["points"]).reshape(-1, 3)
objs = [o for o in bpy.data.collections["LIFE_SCIENCE_ANNEX"].all_objects if o.type == "MESH" and not o.hide_render]
verts, polys = [], []
for o in objs:
    off = len(verts)
    verts += [o.matrix_world @ v.co for v in o.data.vertices]
    polys += [[off + i for i in p.vertices] for p in o.data.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
def pip(x, y, ring):
    ins = False
    for i in range(len(ring)):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins
def near(x, y, ring, d):
    for i in range(len(ring)):
        a = mathutils.Vector((*ring[i], 0)); b = mathutils.Vector((*ring[(i + 1) % len(ring)], 0)); p = mathutils.Vector((x, y, 0))
        t = max(0.0, min(1.0, (p - a).dot(b - a) / max((b - a).length_squared, 1e-9)))
        if (a + (b - a) * t - p).length < d: return True
    return False
fp = ref["footprint"][0]
dsm, dem = ref["dsm"], ref["dem"]; nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
cm, cl = set(), set()
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        if not pip(x, y, fp) and not near(x, y, fp, 6.0): continue
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        h = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), mathutils.Vector((0, 0, -1)))
        if h[0] is not None and h[0].z - zg > 2.0: cm.add((i, j))
        if zd - zg > 2.5: cl.add((i, j))
dil = {(i + a, j + b) for (i, j) in cm for a in (-1, 0, 1) for b in (-1, 0, 1)}
only = sorted(cl - dil)
cls = {}
out = []
for i, j in only:
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    k = "other"
    if pip(x, y, fp): k = "inside_annex"
    else:
        for n in ref["neighbors"]:
            if pip(x, y, n["outer"]): k = "neighbour:" + (n["name"] or n["id"]); break
    if k == "other":
        m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
        z = P[m, 2]
        # tree: many returns spread through the column; structure: tight top
        spread = float(np.percentile(z, 90) - np.percentile(z, 10)) if len(z) > 3 else 0.0
        k = "tree_like" if spread > 1.5 or len(z) <= 3 else "flat_structure"
        out.append((x, y, round(dsm["z"][j * nx + i], 2), round(spread, 2), len(z), k))
    cls[k] = cls.get(k, 0) + 1
print("ONLY", len(only), "union", len(cm | cl), cls)
for o in out:
    if o[5] == "flat_structure": print("flat", o)
(ROOT / "blender/reference/life_science_annex/renders/review").mkdir(parents=True, exist_ok=True)
json.dump({"counts": cls, "cells": out}, open(ROOT / "blender/reference/life_science_annex/renders/review/lidar_only.json", "w"), indent=0)
# annex-only tolerant IoU: drop lidar cells inside a neighbour outline (Langley Hall wraps the NW and NE faces) and
# multi-return tree columns, then recompute the verify's edge-tolerant metric
def masked(i, j):
    x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
    if pip(x, y, fp): return False
    if any(pip(x, y, n["outer"]) for n in ref["neighbors"]): return True
    m = (np.abs(P[:, 0] - x) < 0.5) & (np.abs(P[:, 1] - y) < 0.5)
    z = P[m, 2]
    return len(z) <= 3 or float(np.percentile(z, 90) - np.percentile(z, 10)) > 1.5
cl2 = {k for k in cl if not masked(*k)}
dl2 = {(i + a, j + b) for (i, j) in cl2 for a in (-1, 0, 1) for b in (-1, 0, 1)}
ol2, om2 = cl2 - dil, cm - dl2
print("MASKED tolerant IoU %.4f  lidar_only %d model_only %d union %d" % (1 - (len(ol2) + len(om2)) / max(len(cm | cl2), 1), len(ol2), len(om2), len(cm | cl2)))
