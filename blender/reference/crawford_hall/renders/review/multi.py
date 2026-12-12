"""Review renders for crawford_hall (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire crawford_hall
    blender -b blender/crawford_hall.blend --python blender/reference/crawford_hall/renders/review/multi.py -- <outdir> [--cull] [view ...]
    node scripts/render-lock.mjs release crawford_hall
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; flags = {a for a in argv[1:] if a.startswith("--")}; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.45); C, S = math.cos(TH), math.sin(TH); OX, OY = -738.0, 216.0
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/crawford_hall/ref.json"))["dem"]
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
cx, cy = W(0, -2)
V = {}
V["top"] = ((cx, cy - 0.01, 160), (cx, cy, 0), 35, (1200, 1200))
for k in range(8):
    h = k * 45   # camera heading (looking toward h)
    ex, ey = cx + 95 * math.sin(math.radians(h + 180)), cy + 95 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 80), (cx, cy, 22), 30, (1200, 1000))
def eye(name, u, v, tu, tv, tz, lens, size=(1280, 900)):
    x, y = W(u, v); tx, ty = W(tu, tv)
    V[name] = ((x, y, gz(x, y) + 1.6), (tx, ty, tz), lens, size)
eye("sv_bigelow", 0, 32, 0, 10, 24, 16)
eye("sv_bigelow_sw", -40, 25, -15, 10, 22, 18)
eye("sv_tennyson", -50, -6, -31.5, 0, 22, 18)
eye("sv_court", -22, -34, -18, -9, 20, 18)
eye("stair_foot", -22, -20, -22, -9, 16.5, 22)
eye("doors", -20, -12.6, -23, -9, 17.5, 20)
eye("ramp", 6, -12.0, -15, -10.5, 16, 20)
eye("ramp_low", 8, -16.0, -5, -11, 15.5, 22)
eye("link_sw", 5, -24, 22, -12, 22, 18)
eye("ruskin", 45, 0, 30, -2, 22, 18)
eye("ne_stoop", 36, -1.55, 30, -1.55, 16, 22)
V["air_se"] = ((W(-10, -60)[0], W(-10, -60)[1], 45), (W(-5, -5)[0], W(-5, -5)[1], 20), 28, (1280, 900))
V["air_roof"] = ((W(40, -40)[0], W(40, -40)[1], 55), (W(10, -5)[0], W(10, -5)[1], 32), 28, (1280, 900))
V["air_nw"] = ((W(-5, 60)[0], W(-5, 60)[1], 50), (W(0, 0)[0], W(0, 0)[1], 22), 28, (1280, 900))
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n, [round(a,2) for a in e])
