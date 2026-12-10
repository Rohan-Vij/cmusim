"""Review renders for spirit_house (read-only: never saves the .blend). Adapted from the Tech House review.

    node scripts/render-lock.mjs acquire spirit_house
    blender -b blender/spirit_house.blend --python blender/reference/spirit_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release spirit_house
Grid G (+29.5 deg, NOTES.md): +u ENE (Woodlawn), +v NNW (Margaret Morrison St). Eye-level headings are in grid G
(0 = +v toward the street, 90 = +u toward Woodlawn). Street View matches use world positions and compass headings.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.5); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/spirit_house/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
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
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 411.6, -576.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 62), (cx, cy, 20), 35, (1000, 1200))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 32 * math.sin(math.radians(h + 180)), cy + 32 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 24 + 30), (cx, cy, 24), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
def sv(name, x, y, hdg, pitch=8, lens=14, size=(1200, 543)):
    ze = gz(x, y) + 2.5
    tx, ty = x + 30 * math.sin(math.radians(hdg)), y + 30 * math.cos(math.radians(hdg))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.tan(math.radians(pitch))), lens, size)
sv("sv_front", 633.9, -278.2, 155, 8, 24, (1280, 720))
sv("sv_e", 643.2, -273.8, 205, 8, 24, (1280, 720))
sv("sv_wnw", 618.5, -290.0, 120, 8, 24, (1280, 720))
eyelvl("n", 411.6, -556.0, 180, 16, 18)
eyelvl("n_close", 411.8, -563.5, 180, 30, 14)
eyelvl("ne", 424.0, -562.0, 225, 14, 18)
eyelvl("e", 422.0, -577.0, 270, 20, 14)
eyelvl("se", 423.0, -592.0, 315, 14, 18)
eyelvl("s", 411.6, -597.0, 0, 14, 18)
eyelvl("sw", 399.0, -592.0, 45, 14, 18)
eyelvl("w", 398.0, -577.0, 90, 16, 16)
eyelvl("nw", 399.0, -562.0, 135, 14, 18)
eyelvl("entry", 416.6, -564.6, 195, 12, 16)     # on the sidewalk at the foot of the entry steps
eyelvl("loggia", 413.0, -571.0, 300, 5, 14, dz=1.6 + 18.95 - 17.3)  # from the E landing into the loggia (approx)
# close-ups from above / at height
x, y = W(415.4, -573.0); ex, ey = W(421.0, -571.0); V["chim"] = ((ex, ey, 31.5), (x, y, 28.8), 30, (1200, 800))
x, y = W(411.6, -570.4); ex, ey = W(411.6, -561.0); V["gable_n"] = ((ex, ey, 28.5), (x, y, 27.0), 30, (1200, 800))
x, y = W(411.6, -569.0); ex, ey = W(405.0, -561.0); V["porch_nw"] = ((ex, ey, 23.0), (x, y, 22.0), 22, (1200, 800))
x, y = W(415.6, -580.0); ex, ey = W(421.5, -585.0); V["fire"] = ((ex, ey, 24.0), (x, y, 22.0), 24, (1200, 800))
x, y = W(411.6, -583.83); ex, ey = W(411.6, -592.0); V["gable_s"] = ((ex, ey, 27.0), (x, y, 26.0), 24, (1200, 800))
x, y = W(407.6, -578.0); ex, ey = W(401.0, -582.0); V["dormer_w"] = ((ex, ey, 31.0), (x, y, 28.0), 26, (1200, 800))
x, y = W(411.6, -569.0); ex, ey = W(418.0, -558.0); V["porch_roof"] = ((ex, ey, 31.0), (x, y, 26.3), 28, (1200, 800))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
