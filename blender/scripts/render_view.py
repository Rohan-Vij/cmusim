"""Render a view of a building .blend in BACKGROUND Blender to a PNG (for visual checks without the GUI).

    node scripts/render-lock.mjs acquire <label>
    blender -b blender/<slug>.blend --python blender/scripts/render_view.py -- \
        --out <png> --eye x,y,z --target x,y,z [--lens 24] [--size 960x540] [--engine WORKBENCH|EEVEE] [--hide-ref]
    node scripts/render-lock.mjs release <label>

Coordinates are the shared local frame (metres). Use eye height = ground + 1.6 for street views (read ground
from REF_terrain or ref.json). WORKBENCH (default) is fast and shows materials' base colours; EEVEE for lighting.
`--hide-ref` hides the REF collection (lidar points etc.) except REF_terrain. Never saves the .blend.
"""
import sys

import bpy
import mathutils

argv = sys.argv[sys.argv.index("--") + 1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


vec = lambda s: mathutils.Vector(tuple(float(v) for v in s.split(",")))
out = arg("--out")
eye, target = vec(arg("--eye")), vec(arg("--target"))
w, h = (int(v) for v in arg("--size", "960x540").split("x"))
scene = bpy.context.scene
cam = bpy.data.objects.get("CAM") or bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
if cam.name not in scene.collection.objects and not cam.users_collection:
    scene.collection.objects.link(cam)
cam.location = eye
cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = float(arg("--lens", "24"))
cam.data.clip_end = 3000
scene.camera = cam
if "--hide-ref" in argv and "REF" in bpy.data.collections:
    for o in bpy.data.collections["REF"].objects:
        o.hide_render = o.name != "REF_terrain"
engine = arg("--engine", "WORKBENCH").upper()
scene.render.engine = "BLENDER_WORKBENCH" if engine == "WORKBENCH" else "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "EEVEE_NEXT") else "BLENDER_EEVEE"
if engine == "WORKBENCH":
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_shadows = True
    sh.show_cavity = True
scene.render.resolution_x, scene.render.resolution_y = w, h
scene.render.resolution_percentage = 100
scene.render.filepath = out
scene.render.image_settings.file_format = "PNG"
bpy.ops.render.render(write_still=True)
print(f"rendered {out}")
