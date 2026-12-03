"""Read-only probe: faces of the front gable prism (F_Roof_gable_caps) and the roof detail near it, with normals.
    blender -b blender/mm_house_27591588.blend --python blender/reference/mm_house_27591588/renders/review/gable_probe.py
"""
import bpy, math
from mathutils import Vector
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
for name in ("F_Roof_gable_caps", "M_Roof"):
    o = bpy.data.objects[name]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    for p in me.polygons:
        pts = [M @ me.vertices[i].co for i in p.vertices]
        cen = sum(pts, Vector()) / len(pts)
        u, v = G(cen.x, cen.y)
        if name == "F_Roof_gable_caps" and not (-588.5 < v < -582.5 and u > 373): continue
        n = (R @ p.normal).normalized()
        nu, nv = n.x * C + n.y * S, -n.x * S + n.y * C
        # outward test: normal vs vector from prism centre
        print(name, me.materials[p.material_index].name, "c", round(u, 2), round(v, 2), round(cen.z, 2), "n(u,v,z)", round(nu, 2), round(nv, 2), round(n.z, 2), "nv", len(p.vertices), "verts", [(round(G(q.x, q.y)[0], 2), round(G(q.x, q.y)[1], 2), round(q.z, 2)) for q in pts])
