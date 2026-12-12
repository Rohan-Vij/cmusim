"""Review renders for park_mansions (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire park_mansions
    blender -b blender/park_mansions.blend --python blender/reference/park_mansions/renders/review/multi.py -- <outdir> [--nospec] [view ...]
    node scripts/render-lock.mjs release park_mansions
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; flags = {a for a in argv[1:] if a.startswith("--")}; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/park_mansions/ref.json"))["dem"]
TH = math.radians(-19.2); C, S = math.cos(TH), math.sin(TH)
def G(u, v): return (u * C - v * S, u * S + v * C)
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
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = False; sh.show_cavity = True
sh.show_backface_culling = True
if "--nospec" in flags: sh.show_specular_highlight = False
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = G(526.0, -341.0)
V = {}
V["top"] = ((cx, cy - 0.01, 220), (cx, cy, 0), 35, (1000, 1300))
for k in range(8):
    h = k * 45
    ex, ey = cx + 130 * math.sin(math.radians(h + 180)), cy + 130 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 115), (cx, cy, 45), 30, (1200, 1000))
def eye(name, eu, ev, tu, tv, tz, lens, size=(1280, 900), dz=1.6):
    x, y = G(eu, ev); tx, ty = G(tu, tv)
    V[name] = ((x, y, gz(x, y) + dz), (tx, ty, tz), lens, size)
eye("s_front", 526, -392, 526, -366, 52, 14)
eye("s_base", 526, -378, 526, -366, 40, 18)
eye("e_door", 546, -342.05, 535.4, -342.05, 39.5, 20)
eye("e_door_close", 540.5, -342.05, 535.4, -342.05, 37.2, 18)
eye("e_court", 552, -352, 534, -340, 48, 14)
eye("e_face", 565, -341, 535, -341, 50, 12)
eye("n_garage", 523, -303, 523, -316, 36, 16)
eye("n_face", 526, -290, 526, -316, 50, 12)
eye("w_terrace", 503, -337, 516, -337, 37, 16)
eye("w_face", 488, -341, 515, -341, 50, 12)
eye("se_corner", 552, -382, 535, -362, 48, 16)
eye("sw_corner", 500, -382, 517, -362, 48, 16)
eye("ne_corner", 550, -300, 534, -318, 48, 16)
V["roof"] = ((*G(545, -375), 85), (*G(526, -341), 67), 22, (1280, 900))
V["pav_se"] = ((*G(542, -372), 72), (*G(535, -362), 67), 22, (1280, 900))
V["air_w"] = ((*G(470, -341), 75), (*G(516, -337), 40), 24, (1280, 900))
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n, [round(a, 2) for a in e])
