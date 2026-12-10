"""Review renders for devonshire_1026 (read-only: never saves the .blend). Adapted from the 1019 Devonshire review.

    node scripts/render-lock.mjs acquire devonshire_1026
    blender -b blender/devonshire_1026.blend --python blender/reference/devonshire_1026/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release devonshire_1026
Grid G (+1.1 deg about O=(124,160), NOTES.md): +u E (front, Devonshire Rd), +v N (toward 1020). Eye-level headings
are in grid G (0 = +v north, 90 = +u east). Street View matches use the pano positions (world xy) and compass headings.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(1.1); C, S = math.cos(TH), math.sin(TH); OX, OY = 124.0, 160.0
d = json.load(open(ROOT + "/blender/reference/devonshire_1026/ref.json"))["dem"]
def W(u, v): return ((u - OX) * C - (v - OY) * S + OX, (u - OX) * S + (v - OY) * C + OY)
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
CU, CV = 125.5, 161.5
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 50), (cx, cy, 10), 35, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 30 * math.sin(math.radians(h + 180)), cy + 30 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 12 + 26), (cx, cy, 12), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
def sv(name, x, y, hdg, pitch=5, lens=20, size=(1536, 639)):
    ze = gz(x, y) + 2.5
    tx, ty = x + 30 * math.sin(math.radians(hdg)), y + 30 * math.cos(math.radians(hdg))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.tan(math.radians(pitch))), lens, size)
sv("sv_front", 143.9, 156.6, 270, 5, 20)      # pano 40.4464105,-79.9438038
sv("sv_ne", 143.1, 176.4, 235, 5, 20)         # pano 40.4465888,-79.9438131
sv("sv_se", 144.3, 146.9, 300, 5, 20)         # pano 40.4463232,-79.9437989
eyelvl("e", 140.0, 160.5, 270, 12, 18)
eyelvl("ne", 138.0, 175.0, 225, 10, 18)
eyelvl("n", 127.5, 178.0, 180, 12, 18)
eyelvl("nw", 110.0, 176.0, 135, 10, 18)
eyelvl("w", 106.0, 162.0, 90, 10, 18)
eyelvl("sw", 110.0, 148.0, 45, 10, 18)
eyelvl("s", 126.0, 145.0, 0, 14, 18)
eyelvl("se", 139.0, 147.0, 315, 10, 18)
eyelvl("door", 137.0, 161.0, 270, 8, 24)
eyelvl("backdoor", 114.0, 154.0, 50, 10, 18)
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
look("roof_e", 140.0, 160.5, 22.0, 129.0, 160.5, 15.5, 22)
look("chim_s", 128.0, 148.0, 20.5, 127.5, 155.0, 17.5, 30)
look("chim_n", 128.0, 173.0, 20.5, 127.5, 166.2, 16.5, 28)
look("wallgable", 136.0, 163.5, 16.0, 131.6, 163.5, 14.6, 30)
look("rear_roof", 112.0, 170.0, 20.0, 121.0, 164.5, 13.5, 22)
look("canopy", 116.0, 155.0, 14.0, 122.0, 160.5, 11.5, 22)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
