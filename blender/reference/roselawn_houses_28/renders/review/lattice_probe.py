"""Read-only: +u-facing planes of the porch lattice (F_Porch_detail, MAT_Stucco) vs the recessed panels (F_Porches, MAT_Soffit).
    blender -b blender/roselawn_houses_28.blend --python blender/reference/roselawn_houses_28/renders/review/lattice_probe.py
"""
import bpy, math, collections
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
for nm, mat in (("F_Porch_detail", "MAT_Stucco"), ("F_Porches", "MAT_Soffit"), ("F_Porches", "MAT_BrickRed")):
    o = bpy.data.objects[nm]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    cnt = collections.Counter(); zr = {}
    for p in me.polygons:
        if me.materials[p.material_index].name != mat: continue
        n = (R @ p.normal).normalized()
        if n.x * C + n.y * S < 0.99: continue
        pts = [M @ me.vertices[i].co for i in p.vertices]
        u = round(sum(G(q.x, q.y)[0] for q in pts) / len(pts), 3)
        if u < 378.5 or u > 379.5: continue
        z = [q.z for q in pts]
        if not (23.0 < sum(z) / len(z) < 24.9): continue
        cnt[u] += 1; a = zr.setdefault(u, [99, -99]); a[0] = min(a[0], min(z)); a[1] = max(a[1], max(z))
    for u, n in sorted(cnt.items()): print("PLANE", nm, mat, "u", u, "faces", n, "z", round(zr[u][0], 2), round(zr[u][1], 2))
