"""Read-only probe: replicate audit.py's coplanar test for S-skin brick vs S-detail bronze and print both faces."""
import bpy, math
from mathutils import Vector
TH = math.radians(5.71); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (round(x * C + y * S, 3), round(-x * S + y * C, 3))
def faces(on, matname):
    o = bpy.data.objects[on]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data; out = []
    for p in me.polygons:
        if p.area < 0.02 or me.materials[p.material_index].name != matname: continue
        n = (R @ p.normal).normalized(); pts = [M @ me.vertices[i].co for i in p.vertices]
        out.append((n, n.dot(pts[0]), pts))
    return out
A = faces("F_W0_S_skin", "MAT_BrickRed"); B = faces("F_W0_S_detail", "MAT_DarkBronze")
k = 0
for na, da, pa in A:
    for nb, db, pb in B:
        if na.dot(nb) > 0.999 and abs(da - db) < 0.005:
            ca = sum(pa, Vector()) / len(pa); cb = sum(pb, Vector()) / len(pb)
            if (ca - cb).length < 3:
                k += 1
                if k <= 4:
                    print("PAIR n", tuple(round(c, 5) for c in na), tuple(round(c, 5) for c in nb), round(da, 4), round(db, 4), "A", [G(q.x, q.y) + (round(q.z, 2),) for q in pa])
                    print("     B", [G(q.x, q.y) + (round(q.z, 2),) for q in pb])
print("NPAIRS", k)
