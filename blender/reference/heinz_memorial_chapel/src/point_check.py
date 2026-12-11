"""Heinz Chapel: massing top surface vs RAW lidar points (0.5 m max-z cells), because hero verify only compares
flat DSM cells and every roof here is a steep slate slope.  Run headless (does not save):

    blender -b blender/heinz_memorial_chapel.blend --python blender/reference/heinz_memorial_chapel/src/point_check.py

Skips the 2023-25 restoration scaffold (spire box and the north access tower) and cells next to a model height step
(edge smear).  Prints residual stats per region and the worst cells (u, v, model, lidar).
"""
import math
from pathlib import Path

import bpy
import mathutils
import numpy as np
from mathutils.bvhtree import BVHTree

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/heinz_memorial_chapel")
TH = math.radians(43.26)
C, S = math.cos(TH), math.sin(TH)
P = np.load(ROOT / "src/_pts.npy")
U = P[:, 0] * C + P[:, 1] * S
V = -P[:, 0] * S + P[:, 1] * C
Z = P[:, 2]

coll = bpy.data.collections["HEINZ_MEMORIAL_CHAPEL_MASSING"]
verts, polys = [], []
for o in coll.objects:
    if o.type != "MESH" or o.hide_render:
        continue
    mw = o.matrix_world
    base = len(verts)
    verts += [mw @ v.co for v in o.data.vertices]
    polys += [[base + i for i in p.vertices] for p in o.data.polygons]
bvh = BVHTree.FromPolygons(verts, polys)
down = mathutils.Vector((0, 0, -1))


def top(u, v):
    x, y = u * C - v * S, u * S + v * C
    h = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), down)
    return h[0].z if h[0] is not None else None


st = 0.5
u0, v0 = -398.0, 379.0
nu, nv = int(48 / st), int(30 / st)
iu = ((U - u0) / st).astype(int)
iv = ((V - v0) / st).astype(int)
ok = (iu >= 0) & (iu < nu) & (iv >= 0) & (iv < nv)
G = np.full((nv, nu), np.nan)
order = np.argsort(Z[ok])
G[iv[ok][order], iu[ok][order]] = Z[ok][order]


def scaffold(u, v, z):
    return ((-375.9 < u < -369.9 and 386.5 < v < 396.9 and z > 47.0) or (-378.8 < u < -368.3 and 399.3 < v < 402.2)
            or (-376.3 < u < -371.3 and 383.8 < v < 398.4 and z > 45.5))   # work deck over the crossing roof


REG = {
    "nave roof": lambda u, v: (-392 < u < -381 or -366 < u < -355) and 386.3 < v < 395.4,
    "transept roof": lambda u, v: -378 < u < -368.6 and 383.5 < v < 398.5,
    "transept parapet": lambda u, v: (-380 < u < -378.4 or -368.4 < u < -367.6) and 383.5 < v < 398.5,
    "aisles": lambda u, v: 382.6 < v < 385.2 or 396.9 < v < 399.3,
    "sacristy": lambda u, v: -370 < u < -362.4 and 399.4 < v < 406.4,
    "portal": lambda u, v: u < -394.1,
}
res = {k: [] for k in REG}
res["other"] = []
worst = []
model_only = []
for j in range(nv):
    for i in range(nu):
        u, v = u0 + (i + 0.5) * st, v0 + (j + 0.5) * st
        zm = top(u, v)
        zl = G[j, i]
        if zm is None or zm < 11:
            continue
        if np.isnan(zl):
            model_only.append((u, v, zm))
            continue
        if scaffold(u, v, zl):
            continue
        nb = [top(u + du, v + dv) for du, dv in ((st, 0), (-st, 0), (0, st), (0, -st))]
        if any(n is None or abs(n - zm) > 1.2 for n in nb):
            continue
        r = zm - zl
        for k, f in REG.items():
            if f(u, v):
                res[k].append(r)
                break
        else:
            res["other"].append(r)
        worst.append((abs(r), round(u, 2), round(v, 2), round(zm, 2), round(float(zl), 2)))
allr = np.array([r for k in res for r in res[k]])
print(f"ALL  n {len(allr)}  median {np.median(allr):+.3f}  med|r| {np.median(abs(allr)):.3f}  p95|r| {np.percentile(abs(allr), 95):.3f}")
for k, a in res.items():
    if a:
        a = np.array(a)
        print(f"  {k:17s} n {len(a):4d}  median {np.median(a):+.3f}  med|r| {np.median(abs(a)):.3f}  p95|r| {np.percentile(abs(a), 95):.3f}")
worst.sort(reverse=True)
print("worst:", worst[:25])
print("model cells with no lidar return:", len(model_only), model_only[:10])

# ---- per raw point (exact xy, points within 1.5 m of the model surface, i.e. roof hits, not wall hits)
print("per-point (|r| < 1.5 m):")
for k, f in REG.items():
    rs = []
    for u, v, z in zip(U, V, Z):
        if not f(u, v) or scaffold(u, v, z):
            continue
        zm = top(u, v)
        if zm is None or abs(zm - z) >= 1.5:
            continue
        rs.append(zm - z)
    if rs:
        a = np.array(rs)
        print(f"  {k:17s} n {len(a):5d}  median {np.median(a):+.3f}  med|r| {np.median(abs(a)):.3f}  p95|r| {np.percentile(abs(a), 95):.3f}")
