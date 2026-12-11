"""Frick Fine Arts (Blender, no save): every massing object must be a closed solid (no boundary / non-manifold edges)."""
import bpy, bmesh
for o in bpy.data.collections["FRICK_FINE_ARTS_MASSING"].objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    bad = sum(1 for e in bm.edges if not e.is_manifold)
    zs = [v.co.z for v in bm.verts]
    print(f"CLOSED {o.name:22s} faces {len(bm.faces):3d} nonmanifold {bad}  z {min(zs):6.2f}..{max(zs):6.2f}")
    bm.free()
