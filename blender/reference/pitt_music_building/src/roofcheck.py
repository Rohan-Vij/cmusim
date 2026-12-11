"""Model top vs raw lidar points per massing part (verify only scores flat DSM cells, so the pitched house roof is
checked here). Run: blender -b blender/pitt_music_building.blend --python blender/reference/pitt_music_building/src/roofcheck.py"""
import math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/pitt_music_building")
TH = math.radians(43.8); C, S = math.cos(TH), math.sin(TH)
U, V, Z = np.load(HERE / "src" / "_pts.npy").T
dg = bpy.context.evaluated_depsgraph_get()
objs = list(bpy.data.collections["PITT_MUSIC_BUILDING_MASSING"].objects)
trees = {o.name: BVHTree.FromObject(o, dg) for o in objs}
allb = list(trees.values())
REG = {  # name: u0, u1, v0, v1 (0.5 m inside the walls so eave smear stays out)
    "house roof": (-289.0, -276.2, 518.7, 537.6), "addition": (-304.2, -289.9, 515.0, 545.0),
    "wing": (-287.8, -276.2, 538.6, 545.1)}
# chimney stacks (u0, u1, v0, v1) from massing.py: points within 0.6 m of a stack hit its sides, reported separately
import importlib.util, re
_src = (HERE / "src" / "massing.py").read_text()
CH = [tuple(map(float, m.groups())) for m in re.finditer(
    r'\("M_Chimney_\w+", ([-\d.]+), ([-\d.]+), ([-\d.]+), ([-\d.]+), [-\d.]+\)', _src)]


def near_chimney(u, v, d=0.6):
    return any(c[0] - d < u < c[1] + d and c[2] - d < v < c[3] + d for c in CH)
for name, (u0, u1, v0, v1) in REG.items():
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1)
    res, res_nc = [], []
    for u, v, z in zip(U[m], V[m], Z[m]):
        x, y = u * C - v * S, u * S + v * C
        top = None
        for t in allb:
            h = t.ray_cast(Vector((x, y, 100.0)), Vector((0, 0, -1)))
            if h[0] is not None and (top is None or h[0].z > top):
                top = h[0].z
        if top is not None:
            res.append(top - z)
            if not near_chimney(u, v):
                res_nc.append(top - z)
    r = np.abs(res)
    print(f"ROOFCHECK {name:11s} n {len(r):5d} median {np.median(r):.3f} p90 {np.percentile(r, 90):.3f} p95 {np.percentile(r, 95):.3f} bias {np.median(res):+.3f}")
    r = np.abs(res_nc)
    print(f"ROOFCHECK {name:11s} no-chimney n {len(r):5d} median {np.median(r):.3f} p90 {np.percentile(r, 90):.3f} p95 {np.percentile(r, 95):.3f}")
