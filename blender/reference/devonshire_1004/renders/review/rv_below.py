"""Read-only: list lidar returns > 1 m below the model's top surface inside the roof plan (never saves)."""
import bpy, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
exec(open("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/devonshire_1004/renders/review/rv_checks.py").read().split("parts = {")[0])
for x, y, z in P:
    u, v = G(x, y)
    if not (117.95 < u < 128.8 and 226.15 < v < 237.55): continue
    h = bvh.ray_cast(Vector((x, y, 40.0)), Vector((0, 0, -1)))
    if h[0] is None: continue
    if z - h[0].z < -1.0: print("BELOW u %.2f v %.2f z %.2f model %.2f %s" % (u, v, z, h[0].z, TM[h[3]] if False else ""))
