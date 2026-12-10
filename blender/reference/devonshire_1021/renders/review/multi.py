"""Review renders for devonshire_1021 (read-only: never saves the .blend). Adapted from the 1026 Devonshire review.

    node scripts/render-lock.mjs acquire devonshire_1021
    blender -b blender/devonshire_1021.blend --python blender/reference/devonshire_1021/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release devonshire_1021
Grid G (+0.9 deg about O=(160,165), NOTES.md): +u E (away from Devonshire Rd; the front faces -u), +v N (toward 1019).
Eye-level headings are in grid G (0 = +v north, 90 = +u east). Street View matches use the builder's cameras
(renders/_views.txt, world xy) with the eye raised to 2.5 m like the Street View car.
"""
import bpy, math, json, sys, os, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 160.0, 165.0
d = json.load(open(ROOT + "/blender/reference/devonshire_1021/ref.json"))["dem"]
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
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = os.environ.get("NOSHADOW") != "1"; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 167.5, 163.5
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 55), (cx, cy, 10), 35, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 32 * math.sin(math.radians(h + 180)), cy + 32 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 12 + 26), (cx, cy, 12), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
def sv(name, ex, ey, tx, ty, tz, lens, size=(1536, 864)):
    ez = gz(ex, ey) + 2.5
    V[name] = ((ex, ey, ez), (tx, ty, tz + 0.9), lens, size)
sv("sv_front", 145.19, 165.32, 159.19, 165.32, 10.84, 19)   # pano 40.4464998,-79.943808 h90
sv("sv_sw", 149.30, 135.60, 165.06, 147.91, 11.70, 23.7)    # pano 40.4462308,-79.9437605 h52
sv("sv_nw", 144.80, 175.50, 162.12, 165.50, 11.33, 18.1)    # pano 40.4465888,-79.9438131 h120
eyelvl("w", 145.0, 163.4, 90, 12, 18)
eyelvl("nw", 148.0, 179.0, 135, 10, 18)
eyelvl("n", 167.0, 182.0, 180, 10, 18)
eyelvl("ne", 188.0, 179.0, 225, 10, 18)
eyelvl("e", 193.0, 163.5, 270, 10, 18)
eyelvl("se", 188.0, 148.0, 315, 10, 18)
eyelvl("s", 166.0, 143.0, 0, 12, 18)
eyelvl("sw", 147.0, 148.0, 45, 10, 18)
eyelvl("door", 151.0, 163.4, 90, 8, 24)
eyelvl("sidedoor", 171.0, 151.5, 325, 8, 22)
eyelvl("garage", 172.5, 151.0, 0, 8, 22)
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
look("pediment", 150.0, 163.4, 16.8, 157.0, 163.4, 15.4, 40)
look("chim_s", 162.3, 148.0, 20.5, 162.3, 157.2, 18.0, 30)
look("chim_n", 162.3, 179.0, 20.5, 162.3, 169.8, 18.2, 30)
look("dorm_s", 173.4, 152.0, 15.5, 173.4, 160.4, 14.0, 30)
look("dorm_n", 169.2, 175.0, 16.5, 169.2, 166.3, 14.4, 30)
look("addition", 187.0, 157.0, 14.5, 177.0, 163.5, 12.0, 24)
look("wing_e", 189.0, 163.5, 15.0, 175.5, 163.5, 13.5, 24)
look("roof_w", 150.0, 163.5, 23.0, 161.0, 163.5, 16.5, 22)
look("hood", 169.5, 155.5, 13.5, 166.3, 159.2, 11.5, 28)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
