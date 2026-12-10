"""Read-only: where the model's top sits >0.3 m above / below the raw lidar returns (clustered in grid G)."""
import json, math, sys
import numpy as np
from collections import Counter
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/scripts")
from kit import common
ref = json.load(open(ROOT + "/blender/reference/devonshire_1019/ref.json"))
P = np.array(ref["points"]).reshape(-1, 3)
verts, polys = common.world_mesh_data(common.model_objects(common.model_collection("DEVONSHIRE_1019"), {"MESH"}))
bvh = BVHTree.FromPolygons(verts, polys)
TH = math.radians(0.9)
G = lambda x, y: (x * math.cos(TH) + y * math.sin(TH), -x * math.sin(TH) + y * math.cos(TH))
hi, lo = Counter(), Counter()
for x, y, z in P:
    h = bvh.ray_cast(Vector((x, y, 500.0)), Vector((0, 0, -1)))
    if h[0] is None or h[0].z < 12.0 or abs(z - h[0].z) > 1.5: continue
    u, v = G(x, y); key = (round(u), round(v))
    if h[0].z - z > 0.3: hi[key] += 1
    if z - h[0].z > 0.3: lo[key] += 1
print("MODEL_ABOVE", sorted(hi.items(), key=lambda t: -t[1])[:25])
print("MODEL_BELOW", sorted(lo.items(), key=lambda t: -t[1])[:25])
