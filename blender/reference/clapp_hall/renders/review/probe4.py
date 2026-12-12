# read-only: what sits on the tower penthouse band (27.6-32.57)? Never saves.
import bpy
from collections import Counter
for o in bpy.data.objects:
    if o.type != "MESH" or not o.name.startswith(("F_",)): continue
    c = Counter(); zs = Counter()
    for p in o.data.polygons:
        w = [o.matrix_world @ o.data.vertices[i].co for i in p.vertices]
        zlo = min(v.z for v in w); zhi = max(v.z for v in w)
        if zlo >= 27.5 and zhi <= 32.7 and abs(p.normal.z) < 0.1:
            m = o.material_slots[p.material_index].material.name if o.material_slots else None
            c[m] += 1; zs[(round(zlo, 2), round(zhi, 2))] += 1
    if c: print("PH", o.name, dict(c), zs.most_common(8))
