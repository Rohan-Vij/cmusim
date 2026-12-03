"""Review cameras (read-only; never saves). Same settings as blender/scripts/render_view.py (WORKBENCH, --hide-ref),
several cameras in one session. Args after --: <outdir> <name:ex,ey,ez:tx,ty,tz:lens> ...
"""
import sys

import bpy
import mathutils

argv = sys.argv[sys.argv.index("--") + 1:]
outdir = argv[0]
scene = bpy.context.scene
cam = bpy.data.objects.get("CAM") or bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
if not cam.users_collection:
    scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_end = 3000
if "REF" in bpy.data.collections:
    for o in bpy.data.collections["REF"].objects:
        o.hide_render = o.name != "REF_terrain"
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.show_shadows = True
sh.show_cavity = True
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
terr = bpy.data.objects.get("REF_terrain")


def ground(x, y):
    inv = terr.matrix_world.inverted()
    ok, loc, n, i = terr.ray_cast(inv @ mathutils.Vector((x, y, 500)), inv.to_3x3() @ mathutils.Vector((0, 0, -1)))
    return (terr.matrix_world @ loc).z if ok else 14.0


def parse(s, rel=None):
    p = s.split(",")
    x, y = float(p[0]), float(p[1])
    z = ground(x, y) + float(p[2][1:]) if p[2].startswith("g") else float(p[2])
    return mathutils.Vector((x, y, z))


for spec in argv[1:]:
    name, e, t, lens = spec.split(":")
    eye = parse(e)
    tgt = parse(t)
    print("eye", name, tuple(round(v, 2) for v in eye))
    cam.location = eye
    cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = float(lens)
    scene.render.filepath = f"{outdir}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", name)
