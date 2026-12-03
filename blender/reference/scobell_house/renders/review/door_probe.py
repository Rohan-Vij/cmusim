"""Read-only probe: horizontal faces inside the assumed N door opening (u 253.35-254.45) near the water table.
blender -b blender/scobell_house.blend --python blender/reference/scobell_house/renders/review/door_probe.py"""
import bpy, math
TH = math.radians(28.96); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
for o in bpy.data.collections["SCOBELL_HOUSE"].all_objects:
    if o.type != "MESH": continue
    M = o.matrix_world; R = M.to_3x3()
    for p in o.data.polygons:
        n = (R @ p.normal).normalized()
        if abs(n.z) < 0.9: continue
        pts = [M @ o.data.vertices[i].co for i in p.vertices]
        g = [G(q.x, q.y) for q in pts]; u0, u1 = min(a for a, b in g), max(a for a, b in g)
        v0, v1 = min(b for a, b in g), max(b for a, b in g); z = pts[0].z
        if u1 > 253.36 and u0 < 254.44 and v1 > -592.2 and v0 < -591.9 and 26.3 < z < 27.1:
            print("HFACE", o.name, o.data.materials[p.material_index].name, "z %.3f n %+.0f u %.2f-%.2f v %.3f..%.3f" % (z, n.z, u0, u1, v0, v1))
