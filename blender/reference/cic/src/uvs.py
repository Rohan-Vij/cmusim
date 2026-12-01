"""Box-projected UVs (1 unit = 1 m) on every mesh of the CIC collection (fix pass). Run after facades.py:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/cic.blend \
        --python blender/reference/cic/src/uvs.py

Same projection as Tepper's fixes.py: each face is projected along its dominant normal axis in object space
(scaled by the object scale), so shared module meshes (FM_*) get one consistent layout. Saves.
"""
import json

import bpy


def all_objects(c):
    objs = list(c.objects)
    for ch in c.children:
        objs += all_objects(ch)
    return objs


done = set()
for o in all_objects(bpy.data.collections["CIC"]):
    if o.type != "MESH" or o.data.name in done:
        continue
    me = o.data
    done.add(me.name)
    s = o.matrix_world.to_scale()
    uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
    uv = uvl.data
    for p in me.polygons:
        nx, ny, nz = p.normal
        ax = max(range(3), key=lambda k: abs(p.normal[k]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            x, y, z = c.x * s.x, c.y * s.y, c.z * s.z
            if ax == 2:
                uv[li].uv = (x, y if nz > 0 else -y)
            elif ax == 0:
                uv[li].uv = (y if nx > 0 else -y, z)
            else:
                uv[li].uv = (-x if ny > 0 else x, z)
missing = [o.name for o in all_objects(bpy.data.collections["CIC"]) if o.type == "MESH" and not o.data.uv_layers]
print("UVS", json.dumps({"meshes": len(done), "without_uv": missing}))
bpy.ops.wm.save_mainfile()
