"""Review renders for warwick_plaza (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire warwick_plaza
    blender -b blender/warwick_plaza.blend --python blender/reference/warwick_plaza/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release warwick_plaza
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/warwick_plaza/ref.json"))["dem"]
def G(th, u, v):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); return (u * c - v * s, u * s + v * c)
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
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = 475.0, 254.0
V = {}
V["top"] = ((cx, cy - 0.01, 160), (cx, cy, 0), 35, (1100, 1000))
for k in range(8):
    h = k * 45
    ex, ey = cx + 90 * math.sin(math.radians(h + 180)), cy + 90 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 75), (cx, cy, 20), 30, (1200, 1000))
def eye(name, ex, ey, tx, ty, tz, lens, size=(1280, 900), dz=1.6):
    V[name] = ((ex, ey, gz(ex, ey) + dz), (tx, ty, tz), lens, size)
eye("n_front", 470, 292, 474, 262, 21, 13)
eye("n_wbar", 462, 289, 461, 265, 20, 16)
eye("n_ebar", 487, 293, 486, 266, 20, 16)
eye("n_wcorner", 445, 285, 455, 266, 20, 14)
eye("lobby", *G(-6, 428.45, 321.0), *G(-6, 428.45, 313.2), 17.0, 16)
eye("canopy_drive", *G(-6, 433.0, 314.6), *G(17.3, 540.0, 113.5), 17.5, 12)
eye("hood", 473, 280, 474, 266, 18, 16)
eye("e_door", *G(17.3, 546.9, 120.0), *G(17.3, 546.9, 112.2), 17.0, 16)
eye("e_end", 512, 278, 497, 262, 20, 13)
eye("garage", *G(17.3, 562.0, 103.25), *G(17.3, 553.0, 103.25), 17.0, 16)
eye("w_end", 436, 262, 451, 260, 21, 13)
eye("s_rear", 476, 220, 476, 245, 22, 13)
eye("sw_rear", 448, 236, 462, 248, 22, 13)
V["roof"] = ((495, 225, 52), (475, 254, 28), 22, (1280, 900))
V["air_n"] = ((474, 315, 45), (474, 262, 19), 20, (1280, 900))
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n, [round(a, 2) for a in e])
