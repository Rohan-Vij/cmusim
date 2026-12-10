# Read-only: where is the model's top surface > 0.3 m above raw lidar returns? (grid G, 0.5 m bins)
import math, sys
from collections import Counter
import numpy as np, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import common
ref = json.load(open(ROOT + "/blender/reference/devonshire_1033/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
verts, polys = common.world_mesh_data(common.model_objects(common.model_collection("DEVONSHIRE_1033"), {"MESH"}))
bvh = BVHTree.FromPolygons(verts, polys)
TH = math.radians(0.9)
c = Counter(); ex = {}
for x, y, z in P:
    hit = bvh.ray_cast(Vector((x, y, 500.0)), Vector((0, 0, -1)))
    if hit[0] is None: continue
    zm = hit[0].z
    if zm < 11.0 or abs(z - zm) > 1.5: continue
    if zm - z > 0.3:
        u, v = x * math.cos(TH) + y * math.sin(TH), -x * math.sin(TH) + y * math.cos(TH)
        k = (round(u * 2) / 2, round(v * 2) / 2); c[k] += 1; ex[k] = (round(z, 2), round(zm, 2))
for k, n in sorted(c.items()): print("ABOVE", k, n, ex[k])
