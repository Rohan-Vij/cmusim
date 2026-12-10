import bpy
o=bpy.data.objects["SIGN_1"]; print("SIGNTEXT", repr(o.get("text")), "tris", sum(len(p.vertices)-2 for p in o.data.polygons), "faces", len(o.data.polygons))
