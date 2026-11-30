"""Quantitative check of a hand-built model against lidar. Run inside Blender.

    REF_JSON = r".../blender/reference/tepper/ref.json"
    MODEL_COLLECTION = "TEPPER"          # collection holding the model (children included)
    exec(open(r".../blender/scripts/verify_against_lidar.py").read())

Casts a vertical ray at every 1 m DSM cell centre near the footprint and compares the
model's top surface with the 2024 lidar max-surface (DSM). Sets `result` to a metrics dict:
  roof_residual: model_top - dsm over cells where both see a structure (median / p95 of |r|)
  iou_lidar:     IoU of model coverage vs lidar structure mask (dsm - dem > 2.5 m) near the outline
  iou_osm:       IoU of model coverage vs OSM footprint mask
  worst_cells:   largest disagreements (x, y, model_z, dsm_z) to guide fixes
"""
import json

import bpy
import mathutils
from mathutils.bvhtree import BVHTree

ref = json.load(open(REF_JSON))  # noqa: F821
coll = bpy.data.collections[MODEL_COLLECTION]  # noqa: F821


def all_objects(c):
    objs = list(c.objects)
    for ch in c.children:
        objs += all_objects(ch)
    return objs


deps = bpy.context.evaluated_depsgraph_get()
verts, polys = [], []
for obj in all_objects(coll):
    if obj.type != "MESH" or obj.hide_render:
        continue
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    mw = obj.matrix_world
    base = len(verts)
    verts += [mw @ v.co for v in me.vertices]
    polys += [[base + i for i in p.vertices] for p in me.polygons]
    ev.to_mesh_clear()
if not polys:
    raise RuntimeError(f"no mesh faces in collection {MODEL_COLLECTION}")
bvh = BVHTree.FromPolygons(verts, polys)


def point_in_ring(x, y, ring):
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside


def in_footprint(x, y):
    for ring, holes in zip(ref["footprint"], ref["footprintHoles"]):
        if point_in_ring(x, y, ring) and not any(point_in_ring(x, y, h) for h in holes):
            return True
    return False


def near_footprint(x, y, d):
    for ring in ref["footprint"]:
        n = len(ring)
        for i in range(n):
            a = mathutils.Vector((*ring[i], 0))
            b = mathutils.Vector((*ring[(i + 1) % n], 0))
            p = mathutils.Vector((x, y, 0))
            t = max(0.0, min(1.0, (p - a).dot(b - a) / max((b - a).length_squared, 1e-9)))
            if (a + (b - a) * t - p).length < d:
                return True
    return False


dsm, dem = ref["dsm"], ref["dem"]
nx, ny, c = dsm["nx"], dsm["ny"], dsm["cell"]
residuals, worst = [], []
inter = uni_l = inter_o = uni_o = 0
cov_m, cov_l = set(), set()
down = mathutils.Vector((0, 0, -1))
for j in range(ny):
    for i in range(nx):
        x, y = dsm["x0"] + i * c, dsm["y0"] + j * c
        inside = in_footprint(x, y)
        if not inside and not near_footprint(x, y, 6.0):
            continue
        zd, zg = dsm["z"][j * nx + i], dem["z"][j * nx + i]
        hit = bvh.ray_cast(mathutils.Vector((x, y, 500.0)), down)
        zm = hit[0].z if hit[0] is not None else None
        model_cov = zm is not None and zm - zg > 2.0
        lidar_cov = zd - zg > 2.5
        if model_cov:
            cov_m.add((i, j))
        if lidar_cov:
            cov_l.add((i, j))
        if model_cov or lidar_cov:
            uni_l += 1
            inter += model_cov and lidar_cov
        if model_cov or inside:
            uni_o += 1
            inter_o += model_cov and inside
        # roof residual only on flat-ish DSM cells: a cell straddling an internal height step mixes two levels
        nb = [dsm["z"][jj * nx + ii] for jj in range(max(j - 1, 0), min(j + 2, ny)) for ii in range(max(i - 1, 0), min(i + 2, nx))]
        if model_cov and lidar_cov and inside and max(nb) - min(nb) < 1.0 and near_footprint(x, y, 1.5) is False:
            r = zm - zd
            residuals.append(r)
            worst.append((abs(r), round(x, 1), round(y, 1), round(zm, 2), round(zd, 2)))

residuals.sort(key=abs)
abs_r = sorted(abs(r) for r in residuals)


def pct(a, q):
    return a[min(int(q * len(a)), len(a) - 1)] if a else None


worst.sort(reverse=True)


def dilate(cells, r=1):
    return {(i + di, j + dj) for (i, j) in cells for di in range(-r, r + 1) for dj in range(-r, r + 1)}


# Edge-tolerant comparison: the 1 m max-surface DSM smears every roof edge outward by up to one
# cell, so only count disagreements more than one cell (8-neighbourhood) away from the other mask.
# (Eroding both masks does NOT cancel a one-cell offset - it just moves the ring inward.)
only_lidar = sorted(cov_l - dilate(cov_m))
only_model = sorted(cov_m - dilate(cov_l))
iou_eroded = 1 - (len(only_lidar) + len(only_model)) / max(len(cov_m | cov_l), 1)
result = {
    "cells_compared": len(residuals),
    "roof_residual_median_abs": round(pct(abs_r, 0.5), 3) if abs_r else None,
    "roof_residual_p95_abs": round(pct(abs_r, 0.95), 3) if abs_r else None,
    "roof_bias_median": round(sorted(residuals)[len(residuals) // 2], 3) if residuals else None,
    "iou_lidar": round(inter / max(uni_l, 1), 4),
    "iou_osm": round(inter_o / max(uni_o, 1), 4),
    "iou_lidar_tolerant": round(iou_eroded, 4),
    "cells_lidar_only_beyond_1m": len(only_lidar),
    "cells_model_only_beyond_1m": len(only_model),
    "lidar_only_sample_xy": [(round(dsm["x0"] + i * c, 1), round(dsm["y0"] + j * c, 1)) for i, j in only_lidar[:: max(len(only_lidar) // 12, 1)]][:12],
    "model_only_sample_xy": [(round(dsm["x0"] + i * c, 1), round(dsm["y0"] + j * c, 1)) for i, j in only_model[:: max(len(only_model) // 12, 1)]][:12],
    "model_max_z": round(max(v.z for v in verts), 2),
    "dsm_max_in_footprint": round(max(dsm["z"][j * nx + i] for j in range(ny) for i in range(nx)
                                      if in_footprint(dsm["x0"] + i * c, dsm["y0"] + j * c)), 2),
    "worst_cells": [w[1:] for w in worst[:15]],
    "targets": {"iou": ">= 0.95", "median_abs": "<= 0.3 m", "p95_abs": "<= 1.0 m"},
}
