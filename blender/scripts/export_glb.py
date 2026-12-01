"""Export one model collection to glTF for the web app. Run inside Blender.

Legacy form (unchanged; running lanes use it):
    MODEL_COLLECTION = "TEPPER"
    OUT_GLB = r".../public/models/tepper.raw.glb"
    exec(open(r".../blender/scripts/export_glb.py").read())

Optional globals (the hero kit sets them; see blender/scripts/hero.py):
    EXPORT_PROXIES = True   also export SHADOW_<SLUG> / COLLIDER_<SLUG> proxy meshes (kit/proxies.py);
                            they are created for the export and deleted again afterwards
    EXPORT_EXTRAS = True    write custom properties as glTF extras (keeps SIGN_* "text")

Exports only the objects in MODEL_COLLECTION (never REF), applies modifiers, keeps
world-space placement (the shared local frame), Y-up. Objects with hide_render are skipped.
Sets `result` = {file, objects, triangles, materials[, proxies]} (objects/triangles/materials count the
model only, never the proxies). Afterwards pack it with
    node scripts/model-pack.mjs public/models/<slug>.raw.glb public/models/<slug>.glb --report
(or the whole chain: node scripts/hero.mjs export|pack <slug>) and delete the .raw.glb (git-ignored).
"""
import sys
from pathlib import Path

import bpy


def _kit_dir():
    """blender/scripts — from __file__ when run as a file, else next to the open .blend (blender/<slug>.blend)."""
    here = globals().get("__file__")
    for d in ([Path(here).resolve().parent] if here else []) + [Path(bpy.data.filepath).resolve().parent / "scripts"]:
        if (d / "kit" / "common.py").exists():
            return d
    raise RuntimeError("cannot find blender/scripts/kit (run this file with --python, or open a .blend in blender/)")


if str(_kit_dir()) not in sys.path:
    sys.path.insert(0, str(_kit_dir()))
from kit import common  # noqa: E402

coll = common.model_collection(MODEL_COLLECTION)  # noqa: F821
all_objects = common.all_objects

bpy.ops.object.select_all(action="DESELECT")
objs = common.model_objects(coll)
proxy_objs, proxy_report = [], None
if globals().get("EXPORT_PROXIES"):
    from kit import proxies

    proxy_objs, proxy_report = proxies.build_all(coll)
for o in objs + proxy_objs:
    o.hide_set(False)
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
try:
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
        export_extras=bool(globals().get("EXPORT_EXTRAS", False)),
    )
finally:
    if proxy_objs:
        from kit import proxies

        proxies.remove(proxy_objs)
tris = common.evaluated_triangles(objs)
mats = common.material_names(objs)
result = {"file": OUT_GLB, "objects": len(objs), "triangles": tris, "materials": len(mats)}  # noqa: F821
if proxy_report is not None:
    result["proxies"] = proxy_report
