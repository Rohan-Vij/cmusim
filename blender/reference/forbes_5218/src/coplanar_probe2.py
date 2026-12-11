# read-only: which F_Porch face pairs with the NW end boards in the review audit's coplanar test
import bpy
from mathutils import Vector
def faces(on):
    o = bpy.data.objects[on]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data; out = []
    for p in me.polygons:
        if p.area < 0.02: continue
        n = (R @ p.normal).normalized(); pts = [M @ me.vertices[i].co for i in p.vertices]
        out.append((n, n.dot(pts[0]), pts, me.materials[p.material_index].name, p.index))
    return out
def proj(pts, n):
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    t1 = n.cross(a).normalized(); t2 = n.cross(t1)
    return [(p.dot(t1), p.dot(t2)) for p in pts]
def bbox(P): return (min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P))
import sys
PAIRS = [("M_PorchFloor", "F_Porch"), ("M_PorchRoof", "F_Porch"), ("F_Front_detail", "F_Porch_detail")]
for an, bn in PAIRS:
  A_, B_ = faces(an), faces(bn)
  print("==", an, bn)
  for fa in A_:
      for fb in B_:
          pass
          if fa[0].dot(fb[0]) < 0.999 or abs(fa[1] - fb[1]) > 0.005: continue
          A, B = bbox(proj(fa[2], fa[0])), bbox(proj(fb[2], fa[0]))
          ox = min(A[1], B[1]) - max(A[0], B[0]); oy = min(A[3], B[3]) - max(A[2], B[2])
          if ox > 0.02 and oy > 0.02:
              print("PAIR", [tuple(round(c, 2) for c in q) for q in fa[2]], fa[3], fb[3], round(fa[1], 4), round(fb[1], 4), [tuple(round(c, 2) for c in q) for q in fb[2]], round(ox, 2), round(oy, 2))
