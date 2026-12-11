"""Pano-matched render (read-only). blender -b ... --python svmatch.py -- <out.png> <u> <v> <world_heading> <pitch> <hfov> [w h]"""
import bpy, math, json, sys, mathutils
a = sys.argv[sys.argv.index("--") + 1:]
out, u, v, hw, pitch, fov = a[0], *map(float, a[1:6])
w, h = (int(a[6]), int(a[7])) if len(a) > 7 else (1536, 639)
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.51); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/university_square/ref.json"))["dem"]
x, y = u * C - v * S, u * S + v * C
i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1); j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
z = d["z"][j * d["nx"] + i] + 2.5
sc = bpy.context.scene
for o in bpy.data.collections["REF"].objects: o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMS", bpy.data.cameras.new("CAMS")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "HORIZONTAL"; cam.data.angle = math.radians(fov); cam.data.clip_end = 2000
hb = math.radians(hw); p = math.radians(pitch)
dirv = mathutils.Vector((math.sin(hb) * math.cos(p), math.cos(hb) * math.cos(p), math.sin(p)))
cam.location = (x, y, z); cam.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
sc.render.filepath = out; bpy.ops.render.render(write_still=True); print("rendered", out)
