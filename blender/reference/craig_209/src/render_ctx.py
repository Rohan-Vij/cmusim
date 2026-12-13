# Render helper: imports the neighbour heroes' glbs (craig_207, craig_205) for context, then runs
# blender/scripts/render_view.py with the same argv. Never saves the .blend.
#   blender -b blender/craig_209.blend --python blender/reference/craig_209/src/render_ctx.py -- <render_view args>
import os
import bpy

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
for slug in ("craig_207", "craig_205"):
    p = ROOT + f"/public/models/{slug}.glb"
    if os.path.exists(p):
        bpy.ops.import_scene.gltf(filepath=p)
        for o in bpy.context.selected_objects:
            if o.name.startswith(("SHADOW_", "COLLIDER_")):
                o.hide_render = True
exec(open(ROOT + "/blender/scripts/render_view.py").read(), {"__name__": "__main__"})
