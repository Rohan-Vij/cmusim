"""Review renders (read-only, never saves). Run inside render-lock:
    blender -b blender/schenley_plaza_pavilion.blend --python .../renders/review/multi.py -- <outdir> [cull] [view ...]
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; cull = "cull" in argv; which = [a for a in argv[1:] if a != "cull"]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/schenley_plaza_pavilion/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
sh.show_backface_culling = cull
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = -591.6, -279.7
V = {}
V["top"] = ((cx, cy + 0.01, 70), (cx, cy, 0), 35, (1000, 1000))
for k in range(8):
    h = k * 45
    ex, ey = cx + 38 * math.sin(math.radians(h + 180)), cy + 38 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 26), (cx, cy, 5), 35, (1280, 900))
def eye(name, x, y, hdg, pitch, lens, dz=1.6):
    ze = gz(x, y) + dz
    tx, ty = x + 30 * math.sin(math.radians(hdg)) * math.cos(math.radians(pitch)), y + 30 * math.cos(math.radians(hdg)) * math.cos(math.radians(pitch))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eye("schenleydr", -555.0, -288.6, 283, 6, 24)
eye("north", -592.0, -252.0, 180, 8, 24)
eye("entry_n", -592.0, -262.0, 180, 10, 20)
eye("east_path", -572.0, -279.0, 270, 8, 22)
eye("west_kiosk", -614.0, -281.0, 90, 8, 22)
eye("south", -592.0, -300.0, 0, 10, 22)
eye("inside_w", -590.36, -279.89, 270, 12, 18)
eye("inside_e", -590.36, -279.89, 90, 12, 18)
eye("inside_up", -590.36, -279.89, 0, 70, 14)
eye("pole_close", -584.0, -270.0, 225, 5, 24)
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
