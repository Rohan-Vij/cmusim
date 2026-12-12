"""Review renders for courtyard_marriott_oakland (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire courtyard_marriott_oakland
    blender -b blender/courtyard_marriott_oakland.blend --python blender/reference/courtyard_marriott_oakland/renders/review/multi.py -- <outdir> [--cull] [view ...]
    node scripts/render-lock.mjs release courtyard_marriott_oakland
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; flags = {a for a in argv[1:] if a.startswith("--")}; which = [a for a in argv[1:] if not a.startswith("--")]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.43); C, S = math.cos(TH), math.sin(TH); OX, OY = -776.0, 132.0
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
d = json.load(open(ROOT + "/blender/reference/courtyard_marriott_oakland/ref.json"))["dem"]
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
cx, cy = W(-2, -8)
V = {}
V["top"] = ((cx, cy - 0.01, 200), (cx, cy, 0), 35, (1200, 1200))
for k in range(8):
    h = k * 45   # camera heading (looking toward h)
    ex, ey = cx + 115 * math.sin(math.radians(h + 180)), cy + 115 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 80), (cx, cy, 22), 30, (1200, 1000))
def eye(name, u, v, tu, tv, tz, lens, size=(1280, 900)):
    x, y = W(u, v); tx, ty = W(tu, tv)
    V[name] = ((x, y, gz(x, y) + 1.6), (tx, ty, tz), lens, size)
eye("sv_lytton", -42, -23, -16, -23, 24, 16)
eye("sv_lytton_nw", -42, 10, -16, 4, 18, 18)
eye("drive_in", -25, 8, 0, 6.5, 13.5, 18)
eye("lobby", -6, 9.0, -8.5, 2.5, 12.8, 20)
eye("drive_ne", 25, 0, -5, 4, 17, 18)
eye("ne_lot", 25, -55, -2, -42, 18, 16)
eye("ne_door", 11.8, 4.5, 11.8, -3.3, 13.0, 20)
eye("wing_n", 0, 56, 0, 40, 20, 16)
eye("wing_w", -40, 31, -29, 31, 17, 18)
eye("restaurant", -38, -30, -29, -20, 13, 18)
eye("patio_se", -40, -52, -31, -40, 11.5, 18)
eye("medical", -24, 9, -14, 12.5, 13.5, 20)
eye("alley", 8, -66, -2, -58, 11, 18)
eye("upper_strip", 22, 16.5, -20, 16, 16, 18)
V["air_roof"] = ((W(30, -75)[0], W(30, -75)[1], 70), (W(-7, -25)[0], W(-7, -25)[1], 38), 28, (1280, 900))
V["air_well"] = ((W(10, -62)[0], W(10, -62)[1], 52), (W(-7, -45)[0], W(-7, -45)[1], 40), 35, (1280, 900))
V["air_sw"] = ((W(-70, -40)[0], W(-70, -40)[1], 45), (W(-10, -15)[0], W(-10, -15)[1], 20), 26, (1280, 900))
V["air_nw"] = ((W(-40, 80)[0], W(-40, 80)[1], 55), (W(-5, 10)[0], W(-5, 10)[1], 20), 26, (1280, 900))
for n in (which or list(V)):
    e, t, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(e)
    cam.rotation_euler = (mathutils.Vector(t) - mathutils.Vector(e)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n, [round(a,2) for a in e])
