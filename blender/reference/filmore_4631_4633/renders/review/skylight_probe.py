"""Skylight faces: glass vs frame on the same plane? (review, read-only)"""
import bpy, math
TH = math.radians(6.08); C, S = math.cos(TH), math.sin(TH)
o = bpy.data.objects["F_Roofs"]; me = o.data; M = o.matrix_world; R = M.to_3x3().normalized()
rows = []
for p in me.polygons:
    m = me.materials[p.material_index].name
    n = (R @ p.normal).normalized()
    if n.z < 0.9 * 0.95 and n.z < 0.9: pass
    pts = [M @ me.vertices[i].co for i in p.vertices]
    uv = [(q.x * C + q.y * S, -q.x * S + q.y * C, q.z) for q in pts]
    if n.z > 0.8:
        d = n.dot(pts[0])
        rows.append((m, round(d, 3), round(min(a[0] for a in uv), 2), round(max(a[0] for a in uv), 2), round(min(a[1] for a in uv), 2), round(max(a[1] for a in uv), 2), round(p.area, 3)))
for r in sorted(rows, key=lambda r: (r[2] < -150, r[1])): print(*r)
