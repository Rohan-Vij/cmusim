"""Review renders for devon_1094 (read-only: never saves the .blend). Adapted from the 1011 Devonshire review.

    node scripts/render-lock.mjs acquire devon_1094
    blender -b blender/devon_1094.blend --python blender/reference/devon_1094/renders/review/multi.py -- <abs outdir> [view ...]
    node scripts/render-lock.mjs release devon_1094
Grid G (-23.55 deg about (380, 22.7), NOTES.md): +u ESE (front, Devon Rd), +v NNE (garage).
Eye-level headings are in grid G (0 = +v, 90 = +u). Street View matches use the builder's cameras (renders/facades/_views.txt).
"""
import bpy, math, json, sys, os, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
sys.path.insert(0, ROOT + "/blender/reference/devon_1094/renders/review")
from grid import fromG as W, fromGG
d = json.load(open(ROOT + "/blender/reference/devon_1094/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; cam.data.clip_start = 0.05; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = os.environ.get("NOSHADOW") != "1"; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 379.5, 24.5
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 75), (cx, cy, 30), 35, (1200, 1100))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 34 * math.sin(math.radians(h + 180)), cy + 34 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 34 + 24), (cx, cy, 34), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("e", 401.0, 22.0, 270, 8, 18)
eyelvl("ne", 398.0, 40.0, 225, 10, 18)
eyelvl("n", 382.0, 44.0, 180, 10, 18)
eyelvl("nw", 362.0, 42.0, 135, 10, 18)
eyelvl("w", 358.0, 22.0, 90, 10, 18)
eyelvl("sw", 361.0, 3.0, 45, 10, 18)
eyelvl("s", 380.0, 1.0, 0, 12, 18)
eyelvl("se", 399.0, 4.0, 315, 10, 18)
eyelvl("yard", 392.0, 22.0, 270, 10, 18)
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
look("portico", 395.0, 22.0, 32.6, 386.0, 22.0, 32.6, 28)
look("door", 391.0, 22.0, 32.0, 385.7, 22.0, 32.2, 30)
look("sign", 390.6, 22.0, 34.2, 388.27, 22.0, 34.05, 50, (1000, 600))
look("front_up", 394.0, 22.0, 33.0, 385.7, 22.0, 35.3, 24)
look("eave_se", 392.0, 10.0, 33.0, 385.6, 16.0, 35.8, 24)
look("chim_s", 381.0, 4.0, 41.0, 381.0, 16.0, 38.5, 28)
look("chim_n", 379.0, 42.0, 42.0, 379.0, 28.0, 38.5, 28)
look("chimtop", 381.0, 12.0, 45.0, 381.0, 16.0, 39.8, 40)
look("dorm_w", 364.0, 22.2, 40.5, 375.0, 22.2, 37.3, 30)
look("deck", 392.0, 22.0, 46.0, 380.0, 22.0, 38.5, 24)
look("wing_w", 364.0, 23.8, 32.5, 374.0, 23.8, 32.0, 22)
look("backdoor", 366.0, 31.0, 32.2, 374.0, 27.4, 31.8, 26)
look("gap", 386.0, 28.9, 32.0, 372.0, 28.9, 32.0, 24)
gx, gy = fromGG(386.0, 31.8); tx, ty = fromGG(377.4, 31.8)
V["garage"] = ((gx, gy, gz(gx, gy) + 1.6), (tx, ty, 32.3), 26, (1200, 800))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
