"""Review renders for clapp_hall (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire clapp_hall
    blender -b blender/clapp_hall.blend --python blender/reference/clapp_hall/renders/review/multi.py -- <outdir> [--cull] [view ...]
    node scripts/render-lock.mjs release clapp_hall
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; flags = {a for a in argv[1:] if a.startswith("--")}; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.2); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/clapp_hall/ref.json"))["dem"]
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
sh.show_backface_culling = "--cull" in flags
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = -647.0, 136.0
V = {}
V["top"] = ((cx, cy - 0.01, 160), (cx, cy, 0), 35, (1200, 1200))
V["topn"] = ((cx, cy + 6 - 0.01, 160), (cx, cy + 6, 0), 60, (1200, 1000))
for k in range(8):
    h = k * 45   # camera heading (looking toward h)
    ex, ey = cx + 95 * math.sin(math.radians(h + 180)), cy + 95 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 80), (cx, cy, 18), 30, (1200, 1000))
def eye(name, x, y, tx, ty, tz, lens, size=(1280, 900)):
    V[name] = ((x, y, gz(x, y) + 1.6), (tx, ty, tz), lens, size)
eye("sv_front", -647.5, 88.0, -647.5, 125.0, 17, 18)
eye("portal_close", -647.7, 100.5, -647.7, 112.0, 11.5, 22)
eye("steps_side", -662.0, 104.0, -648.0, 109.0, 10.0, 22)
eye("sv_fifth_e", -620.0, 96.0, -645.0, 125.0, 18, 18)
eye("sv_fifth_w", -680.0, 100.0, -655.0, 125.0, 18, 18)
eye("sv_ruskin", -600.0, 140.0, -630.0, 140.0, 20, 18)
eye("sv_ruskin_n", -625.0, 170.0, -640.0, 145.0, 20, 18)
eye("sv_tennyson", -697.0, 120.0, -670.0, 132.0, 16, 18)
eye("sv_tennyson_n", -690.0, 150.0, -668.0, 135.0, 16, 18)
eye("drive", -646.2, 169.6, -661.7, 149.6, 13, 18)
eye("nw_back", -672.0, 160.0, -655.0, 150.0, 16, 18)
V["air_court_sw"] = ((-680.0, 95.0, 40.0), (-658.0, 120.0, 14.0), 30, (1280, 900))
V["air_court_se"] = ((-615.0, 95.0, 40.0), (-636.0, 120.0, 14.0), 30, (1280, 900))
V["roof_w"] = ((-690.0, 110.0, 50.0), (-660.0, 138.0, 26.0), 30, (1280, 900))
V["roof_e"] = ((-605.0, 120.0, 45.0), (-632.0, 140.0, 22.0), 30, (1280, 900))
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
