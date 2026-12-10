"""Review renders for devonshire_1008 (read-only: never saves the .blend). Adapted from the 1021 Devonshire review.

    node scripts/render-lock.mjs acquire devonshire_1008
    blender -b blender/devonshire_1008.blend --python blender/reference/devonshire_1008/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release devonshire_1008
Grid G (+0.9 deg about O=(124,215), NOTES.md): +u E (toward Devonshire Rd; the front faces +u), +v N (toward 1004).
Eye-level headings are in grid G (0 = +v north, 90 = +u east). Street View matches use the builder's cameras
(renders/_views.txt, world xy) with the eye raised to 2.5 m like the Street View car.
"""
import bpy, math, json, sys, os, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 124.0, 215.0
d = json.load(open(ROOT + "/blender/reference/devonshire_1008/ref.json"))["dem"]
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
CU, CV = 124.0, 215.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 45), (cx, cy, 10), 35, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 26 * math.sin(math.radians(h + 180)), cy + 26 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 12 + 20), (cx, cy, 12), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
def sv(name, ex, ey, tx, ty, tz, lens, size=(1536, 864)):
    ez = gz(ex, ey) + 2.5
    V[name] = ((ex, ey, ez), (tx, ty, tz + 0.9), lens, size)
sv("sv_front", 141.83, 216.52, 127.84, 216.03, 9.50, 28)   # pano 40.4469499,-79.9438281 h268
sv("sv_ne", 141.64, 226.97, 130.17, 218.94, 9.20, 28)      # pano 40.447044,-79.9438304 h235
sv("sv_se", 141.98, 206.59, 130.51, 214.62, 10.30, 28)     # pano 40.4468604,-79.9438264 h305
def pano(name, ex, ey, hdg, pitch, fpx, dz=2.5, size=(1536, 695)):
    # Street View screenshot match: world heading/pitch from the pano URL, focal length in screenshot px
    ez = gz(ex, ey) + dz; h = math.radians(hdg); p = math.radians(pitch)
    tgt = (ex + 30 * math.sin(h) * math.cos(p), ey + 30 * math.cos(h) * math.cos(p), ez + 30 * math.sin(p))
    V[name] = ((ex, ey, ez), tgt, fpx / size[0] * 36.0, size)
pano("pano_front", 141.83, 216.52, 268, 2, 602)   # pano 40.4469499,-79.9438281 h268 t92 (60y = 60 deg vertical FOV, f = 347.5 / tan 30 = 602 px)
pano("pano_ne", 141.64, 226.97, 235, 2, 602)      # pano 40.447044,-79.9438304 h235 t92
eyelvl("e", 140.0, 215.0, 270, 12, 18)
eyelvl("ne", 136.0, 228.0, 225, 10, 18)
eyelvl("n", 123.0, 232.0, 180, 10, 18)
eyelvl("nw", 108.0, 230.0, 135, 10, 18)
eyelvl("w", 104.0, 215.0, 90, 12, 18)
eyelvl("sw", 108.0, 200.0, 45, 10, 18)
eyelvl("s", 123.0, 197.0, 0, 12, 18)
eyelvl("se", 137.0, 201.0, 315, 10, 18)
eyelvl("door", 134.5, 215.5, 270, 6, 26)
eyelvl("garage", 133.0, 221.5, 245, 2, 24)
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
look("gable_e", 134.0, 212.0, 16.5, 127.5, 213.0, 15.8, 32)
look("clere", 133.0, 220.0, 16.5, 127.4, 219.0, 15.6, 30)
look("chim", 128.0, 202.0, 18.5, 125.5, 209.2, 16.0, 26)
look("valley", 131.0, 216.8, 19.0, 123.0, 216.8, 15.6, 22)
look("vest", 133.5, 212.0, 12.0, 129.0, 215.2, 11.0, 26)
look("rear", 110.0, 214.5, 13.0, 118.4, 214.5, 12.5, 22)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
