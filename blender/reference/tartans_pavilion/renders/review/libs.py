import bpy
R = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/"
for b in ("resnik_house", "gesling_stadium"):
    with bpy.data.libraries.load(R + b + ".blend", link=True) as (src, dst):
        print(b, "COLLS", [c for c in src.collections])
print("PAV", [(c.name, len(c.objects)) for c in bpy.data.collections])
print("OBJS", [(o.name, o.type, o.users_collection[0].name, len(o.data.polygons) if o.type=='MESH' else 0, o.get('cm_collide'), [m.name for m in o.data.materials] if o.type=='MESH' else None) for o in bpy.data.objects])
