# Review probe 6 (read-only): outward/inward normals of vertical skin faces (ray from face centre along its normal
# must not re-enter the building within 0.5 m; if the face's normal points into a massing volume it is flipped).
import bpy, math, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bmesh
mass = bpy.data.collections["PITTSBURGH_GOLF_CLUB_MASSING"].objects
def inside(p):
    for o in mass:
        mw = o.matrix_world.inverted(); q = mw @ p
        ok, loc, nrm, idx = o.closest_point_on_mesh(q)
        if ok and (loc - q).dot(nrm) > 0 and (loc - q).length < 30:
            # inside if direction to closest point aligns with outward normal
            bb = [Vector(c) for c in o.bound_box]
            if all(min(c[i] for c in bb) - 0.01 <= q[i] <= max(c[i] for c in bb) + 0.01 for i in range(3)): return o.name
    return None
th = math.radians(-13.3)
cnt = collections.Counter(); ex = {}
for n in ("F_S_Wall", "F_N_Wall", "F_E_Wall", "F_W_Wall", "F_NE_Wall", "F_SW_Wall"):
    o = bpy.data.objects[n]; M = o.matrix_world; R = M.to_3x3().normalized()
    for p in o.data.polygons:
        nn = (R @ p.normal).normalized()
        if abs(nn.z) > 0.2 or p.area < 0.5: continue
        c = M @ p.center
        a = inside(c + nn * 0.12); b = inside(c - nn * 0.12)
        mat = o.data.materials[p.material_index].name
        if a and not b:
            cnt[(n, mat)] += 1
            ex.setdefault((n, mat), []).append((round(c.x, 1), round(c.y, 1), round(c.z, 1), round(p.area, 1), a))
for k, v in cnt.most_common(): print("INWARD", k, v, ex[k][:6])
print("done")
