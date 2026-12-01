"""Export one model collection to glTF for the web app. Run inside Blender.

    MODEL_COLLECTION = "TEPPER"
    OUT_GLB = r".../public/models/tepper.raw.glb"
    exec(open(r".../blender/scripts/export_glb.py").read())

Exports only the objects in MODEL_COLLECTION (never REF), applies modifiers, keeps
world-space placement (the shared local frame), Y-up. Objects with hide_render are skipped. Afterwards
join + compress with (palette/instance off so material names survive, attributes kept so the UVs survive):
    npx gltf-transform optimize public/models/tepper.raw.glb public/models/tepper.glb --compress meshopt         --simplify false --texture-compress false --palette false --instance false --prune-attributes false
and delete the .raw.glb (git-ignored).
"""
import bpy

coll = bpy.data.collections[MODEL_COLLECTION]  # noqa: F821


def all_objects(c):
    objs = list(c.objects)
    for ch in c.children:
        objs += all_objects(ch)
    return objs


bpy.ops.object.select_all(action="DESELECT")
objs = [o for o in all_objects(coll) if o.type in {"MESH", "CURVE", "FONT"} and not o.hide_render]
for o in objs:
    o.hide_set(False)
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.export_scene.gltf(
    filepath=OUT_GLB,  # noqa: F821
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_yup=True,
    export_texcoords=True,
    export_normals=True,
    export_materials="EXPORT",
    export_cameras=False,
    export_lights=False,
    export_extras=False,
)
tris = 0
deps = bpy.context.evaluated_depsgraph_get()
for o in objs:
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    ev.to_mesh_clear()
mats = {s.material.name for o in objs if o.type == "MESH" for s in o.material_slots if s.material}
result = {"file": OUT_GLB, "objects": len(objs), "triangles": tris, "materials": len(mats)}  # noqa: F821
