"""no save: min distance from the new export-pass parts (cheeks, frieze) and the whole tower to bellefield_towers.glb"""
import bpy
from mathutils.bvhtree import BVHTree
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim/"
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=ROOT + "public/models/bellefield_towers.glb")
tw = [o for o in bpy.data.objects if o not in before and o.type == "MESH" and not o.name.startswith(("SHADOW", "COLLIDER"))]
dg = bpy.context.evaluated_depsgraph_get()
trees = [(BVHTree.FromObject(o, dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in tw]
def mind(names):
    best = (1e9, None)
    for n in names:
        o = bpy.data.objects[n]
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            for t, mw, mi in trees:
                r = t.find_nearest(mi @ p, 50.0)
                if r[0] is not None:
                    d = ((mw @ r[0]) - p).length
                    if d < best[0]:
                        best = (round(d, 3), tuple(round(c, 2) for c in p))
    return best
print("CLEAR cheeks", mind(["Entrance_S_Cheek_W", "Entrance_S_Cheek_E"]))
print("CLEAR frieze", mind(["Trim_Frieze"]))
coll = bpy.data.collections["BELLEFIELD_CHURCH_TOWER"]
print("CLEAR all", mind([o.name for o in coll.all_objects if o.type == "MESH"]))
