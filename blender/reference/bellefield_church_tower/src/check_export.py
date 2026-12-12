"""export-pass checks (no save): M_Shaft degenerate / winding / volume; cheek walls vs steps, turret, neighbours."""
import bmesh, bpy
from mathutils import Vector

def stats(name):
    o = bpy.data.objects[name]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    zero = sum(1 for f in bm.faces if f.calc_area() < 1e-7)
    nonman = sum(1 for e in bm.edges if not e.is_manifold)
    mixed = sum(1 for e in bm.edges if e.is_manifold and not e.is_contiguous)
    vol = bm.calc_volume(signed=True)
    # inward faces: ray from face centre along the normal must not hit the same mesh immediately at the face
    print(f"{name}: faces {len(bm.faces)} zero-area {zero} non-manifold edges {nonman} mixed-winding {mixed} signed volume {vol:.2f}")
    bm.free()

stats("M_Shaft")
for n in ("Entrance_S_Cheek_W", "Entrance_S_Cheek_E", "Entrance_S_Steps", "Trim_Frieze"):
    o = bpy.data.objects.get(n)
    if o:
        ws = [o.matrix_world @ v.co for v in o.data.vertices]
        print(n, "tris", sum(len(p.vertices) - 2 for p in o.data.polygons),
              "bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (min(v.x for v in ws), max(v.x for v in ws),
              min(v.y for v in ws), max(v.y for v in ws), min(v.z for v in ws), max(v.z for v in ws)),
              "collection", o.users_collection[0].name, "cm_collide", o.get("cm_collide"))
