"""Review renders for devonshire_1011 (read-only: never saves the .blend). Adapted from the 1021 Devonshire review.

    node scripts/render-lock.mjs acquire devonshire_1011
    blender -b blender/devonshire_1011.blend --python blender/reference/devonshire_1011/renders/review/multi.py -- <abs outdir> [view ...]
    node scripts/render-lock.mjs release devonshire_1011
Grid G (+0.9 deg about the ORIGIN, NOTES.md): +u E (away from Devonshire Rd; the front faces -u), +v N (toward 4914 Fifth).
Eye-level headings are in grid G (0 = +v north, 90 = +u east). Street View matches use the builder's cameras
(renders/facades/_views.txt, world xy) with the eye raised to 2.5 m over the DEM like the Street View car.
"""
import bpy, math, json, sys, os, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/devonshire_1011/ref.json"))["dem"]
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
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = os.environ.get("NOSHADOW") != "1"; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 167.5, 201.5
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
sv("sv2008_front", 142.54, 208.83, 155.50, 204.97, 11.60, 24)
sv("sv2023_portico", 142.19, 196.43, 155.24, 202.46, 11.80, 30)
sv("sv2023_sw", 142.59, 186.37, 160.87, 200.55, 12.80, 28)
eyelvl("w", 145.0, 201.8, 90, 12, 18)
eyelvl("nw", 148.0, 218.0, 135, 10, 18)
eyelvl("n", 166.0, 221.0, 180, 10, 18)
eyelvl("ne", 189.0, 218.0, 225, 10, 18)
eyelvl("e", 194.0, 200.0, 270, 10, 18)
eyelvl("se", 189.0, 184.0, 315, 10, 18)
eyelvl("s", 167.0, 181.0, 0, 12, 18)
eyelvl("sw", 147.0, 185.0, 45, 10, 18)
eyelvl("door", 151.0, 200.05, 90, 8, 24)
eyelvl("sbay", 168.5, 188.0, 0, 6, 22)
eyelvl("wing_s", 174.5, 188.0, 0, 6, 22)
eyelvl("sun", 152.0, 214.0, 125, 4, 22)
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
look("pediment", 152.0, 200.05, 12.8, 157.8, 200.05, 11.6, 35)
look("chim_n", 162.6, 219.0, 21.0, 162.6, 206.1, 18.5, 30)
look("chim_s", 166.4, 187.0, 21.0, 166.4, 199.4, 18.5, 30)
look("dorm_w", 150.0, 201.8, 18.5, 159.8, 201.8, 16.3, 28)
look("dorm_wing", 173.85, 189.0, 15.5, 173.85, 197.0, 13.8, 30)
look("wing_e", 189.0, 199.4, 15.0, 176.0, 199.4, 12.5, 24)
look("backdoor", 171.55, 191.0, 10.6, 171.55, 196.0, 10.4, 30)
look("sun_se", 168.0, 211.5, 11.0, 163.4, 206.6, 10.6, 28)
look("roof_e", 190.0, 202.0, 24.0, 167.0, 202.0, 15.0, 24)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
