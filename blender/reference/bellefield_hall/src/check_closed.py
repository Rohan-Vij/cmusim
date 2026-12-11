"""Headless check: every massing object is a closed 2-manifold with outward normals (volume > 0). Does not save."""
import bpy, bmesh
for o in bpy.data.collections["BELLEFIELD_HALL_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    nm = [e for e in bm.edges if not e.is_manifold]
    print(f"{o.name:22s} tris {sum(len(f.verts) - 2 for f in bm.faces):4d} non-manifold {len(nm):3d} volume {bm.calc_volume(signed=True):9.1f}")
    bm.free()
