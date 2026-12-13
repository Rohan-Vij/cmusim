# Dumps per-return model-minus-point residuals (model top above the return = positive) to _res.npy (u, v, z, r) for
# mapping where the massing misfits. Run in Blender; then `python resmap.py show`.
import sys, math, json
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
OX, OY, TH = 125.0, 180.0, 0.9
if "show" not in sys.argv:
    import bpy, mathutils
    from mathutils.bvhtree import BVHTree
    P = np.load(ROOT + "/blender/reference/devonshire_1020/src/_pts.npy")
    verts, polys = [], []
    def walk(c):
        for o in c.objects:
            if o.type == "MESH" and not o.hide_render:
                mw = o.matrix_world; b = len(verts)
                verts.extend(mw @ v.co for v in o.data.vertices)
                polys.extend([b + i for i in p.vertices] for p in o.data.polygons)
        for ch in c.children: walk(ch)
    walk(bpy.data.collections["DEVONSHIRE_1020"])
    bvh = BVHTree.FromPolygons(verts, polys)
    out = []
    for x, y, z in P[(P[:, 0] > 112) & (P[:, 0] < 138) & (P[:, 1] > 166) & (P[:, 1] < 191)]:
        h = bvh.ray_cast(mathutils.Vector((x, y, 100.0)), mathutils.Vector((0, 0, -1)))
        if h[0] is None: continue
        c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
        u = (x - OX) * c + (y - OY) * s + OX; v = -(x - OX) * s + (y - OY) * c + OY
        out.append((u, v, z, h[0].z - z))
    np.save(ROOT + "/blender/reference/devonshire_1020/src/_res.npy", np.array(out))
else:
    R = np.load(ROOT + "/blender/reference/devonshire_1020/src/_res.npy")
    cell = 0.5
    u0, u1, v0, v1 = 117.5, 132.0, 169.5, 187.5
    keep = (R[:, 3] > -1.5) & (R[:, 3] < 1.0)
    R = R[keep]
    print("      " + "".join("%6.1f" % (u0 + i * cell) for i in range(int((u1 - u0) / cell))))
    for j in range(int((v1 - v0) / cell) - 1, -1, -1):
        row = []
        for i in range(int((u1 - u0) / cell)):
            k = (R[:, 0] >= u0 + i * cell) & (R[:, 0] < u0 + (i + 1) * cell) & (R[:, 1] >= v0 + j * cell) & (R[:, 1] < v0 + (j + 1) * cell)
            row.append("%6.2f" % np.median(R[k, 3]) if k.any() else "    . ")
        print("%6.1f" % (v0 + j * cell) + "".join(row))
