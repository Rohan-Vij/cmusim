"""Model renders from the Street View pano positions used in the review (read-only; never saves).
Pano lat/lon -> local tmerc (approx. 111044 m/deg lat, 84834 m/deg lon at 40.445 N) -> grid G.
    blender -b blender/henry_4612.blend --python blender/reference/henry_4612/renders/review/sv_match.py -- <outdir> [view ...]
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/henry_4612/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
def LL(lat, lon): return ((lon + 79.9455) * 84834.0, (lat - 40.4450) * 111044.0)
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_start = 0.05; cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
V = {  # name: (lat, lon, world heading, pitch, hfov)
    "sv_front": (40.4464108, -79.9483174, 185, 5, 90),
    "sv_rear": (40.4460759, -79.948247, 320, 10, 80),
    "sv_rear_close": (40.4461621, -79.9482582, 300, 10, 90),
    "sv_ne": (40.4463359, -79.948275, 230, 8, 90),
    "sv_w": (40.4464042, -79.9484362, 135, 12, 90),
}
for n in (which or list(V)):
    lat, lon, hdg, pitch, fov = V[n]
    x, y = LL(lat, lon); ze = gz(x, y) + 2.5
    dx, dy = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    cp = math.cos(math.radians(pitch)); sp = math.sin(math.radians(pitch))
    eye = mathutils.Vector((x, y, ze)); tgt = eye + mathutils.Vector((dx * cp, dy * cp, sp)) * 30
    cam.location = eye
    cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()
    cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36
    cam.data.lens = 18 / math.tan(math.radians(fov / 2))
    scene.render.resolution_x, scene.render.resolution_y = 1536, 639
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n, round(x, 2), round(y, 2), round(ze, 2))
