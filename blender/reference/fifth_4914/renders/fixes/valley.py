"""Close renders of the N-gable / cross-gable valley (read-only; never saves).
    blender -b blender/fifth_4914.blend --python blender/reference/fifth_4914/renders/fixes/valley.py -- <outdir>
"""
import bpy, math, sys, mathutils
OUT = sys.argv[sys.argv.index("--") + 1]
TH = math.radians(0.93); C, S = math.cos(TH), math.sin(TH)
W = lambda u, v: (u * C - v * S, u * S + v * C)
sc = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMV", bpy.data.cameras.new("CAMV")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.05
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
sc.render.image_settings.file_format = "PNG"; sc.render.resolution_x, sc.render.resolution_y = 1200, 800
for n, e, t in (("valley_ne", (172.5, 243.0, 19.5), (168.0, 237.5, 14.5)),
                ("valley_n", (166.5, 245.0, 17.0), (166.5, 237.5, 14.0)),
                ("valley_nw", (161.0, 243.0, 18.0), (167.0, 237.0, 14.5))):
    ex, ey = W(e[0], e[1]); tx, ty = W(t[0], t[1])
    cam.location = mathutils.Vector((ex, ey, e[2]))
    cam.rotation_euler = (mathutils.Vector((tx, ty, t[2])) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 26
    sc.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
