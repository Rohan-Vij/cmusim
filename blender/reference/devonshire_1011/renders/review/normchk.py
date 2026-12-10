"""Read-only normals check (never saves): a facade skin face whose normal points INTO a massing volume is flipped.
For every vertical face >= 0.3 m2 in the FACADE / ENTRY collections, test the point 0.15 m along its normal against
every massing object (closest-point sign test; the massing volumes are closed and convex)."""
import bpy, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
deps = bpy.context.evaluated_depsgraph_get()
mass = []
for o in bpy.data.collections["DEVONSHIRE_1011_MASSING"].objects:
    mass.append((o.name, BVHTree.FromObject(o, deps), o.matrix_world, o.matrix_world.inverted()))
def inside(p):
    for n, b, M, Mi in mass:
        q = Mi @ p
        loc, nor, i, d = b.find_nearest(q)
        if loc is not None and (q - loc).dot(nor) < -1e-4: return n
    return None
bad = 0; tot = 0
for c in bpy.data.collections["DEVONSHIRE_1011"].children:
    if "FACADE" not in c.name and "ENTRY" not in c.name: continue
    for o in c.objects:
        M = o.matrix_world; R = M.to_3x3().normalized()
        for p in o.data.polygons:
            if p.area < 0.3: continue
            n = (R @ p.normal).normalized()
            if abs(n.z) > 0.3: continue
            tot += 1
            cw = M @ p.center
            hit = inside(cw + n * 0.15)
            if hit and not inside(cw - n * 0.15):
                bad += 1; u, v = G(cw.x, cw.y)
                print("FLIPPED?", o.name, o.data.materials[p.material_index].name, round(p.area, 2), round(u, 2), round(v, 2), round(cw.z, 2), "into", hit)
print("NORMCHK faces", tot, "suspect", bad)
