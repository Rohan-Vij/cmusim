"""Review renders for devonshire_1004 (read-only: never saves the .blend). Adapted from the 1008 Devonshire review.

    node scripts/render-lock.mjs acquire devonshire_1004
    blender -b blender/devonshire_1004.blend --python blender/reference/devonshire_1004/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release devonshire_1004
Grid G (+0.9 deg about O=(122.5,233), NOTES.md): +u E (toward Devonshire Rd; the front faces +u), +v N (toward Fifth Ave).
Eye-level headings are in grid G (0 = +v north, 90 = +u east). Street View matches use the builder's cameras
(renders/_views.txt, world xy) with the eye raised to 2.5 m like the Street View car.
"""
import bpy, math, json, sys, os, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 122.5, 233.0
d = json.load(open(ROOT + "/blender/reference/devonshire_1004/ref.json"))["dem"]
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
CU, CV = 122.8, 232.0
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
def pano(name, ex, ey, hdg, pitch, fpx, dz=2.5, size=(1536, 695)):
    # Street View screenshot match: world heading/pitch from the pano URL, focal length in screenshot px
    ez = gz(ex, ey) + dz; h = math.radians(hdg); p = math.radians(pitch)
    tgt = (ex + 30 * math.sin(h) * math.cos(p), ey + 30 * math.cos(h) * math.cos(p), ez + 30 * math.sin(p))
    V[name] = ((ex, ey, ez), tgt, fpx / size[0] * 36.0, size)
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
sv("sv_A", 141.38, 237.53, 127.5, 233.0, 11.2-0.9, 26)    # builder cam A (pano 40.4471391,-79.9438335)
sv("sv_B", 141.64, 226.97, 128.9, 231.6, 10.4-0.9, 40)    # builder cam B (pano 40.447044,-79.9438304)
sv("sv_C", 141.14, 248.67, 126.5, 235.0, 10.8-0.9, 30)    # builder cam C (pano 40.4472394,-79.9438363)
sv("sv_D", 120.15, 255.2, 121.5, 237.5, 11.8-0.9, 30)     # builder cam D (pano 40.4472982,-79.9440837, Fifth Ave)
sv("sv_E", 141.83, 216.52, 122.0, 228.0, 12.0-0.9, 30)    # builder cam E (pano 40.4469499,-79.9438281)
PH = [float(x) for x in os.environ.get("PANO", "").split(",")] if os.environ.get("PANO") else None
if PH:  # PANO=ex,ey,heading,pitch,fpx  (custom Street View match)
    pano("pano_x", PH[0], PH[1], PH[2], PH[3], PH[4])
eyelvl("e", 140.0, 232.0, 270, 10, 18)
eyelvl("ne", 136.0, 245.0, 225, 8, 18)
eyelvl("n", 122.0, 252.0, 180, 12, 18)
eyelvl("nw", 106.0, 248.0, 135, 10, 18)
eyelvl("w", 104.0, 232.0, 90, 12, 18)
eyelvl("sw", 108.0, 218.0, 45, 10, 18)
eyelvl("s", 122.5, 214.0, 0, 12, 18)
eyelvl("se", 138.0, 218.0, 315, 10, 18)
eyelvl("door", 135.0, 232.0, 270, 8, 26)
eyelvl("garage", 134.0, 236.0, 268, 4, 24)
look("gable_e", 134.0, 228.0, 14.5, 127.0, 229.0, 13.5, 30)
look("entry", 133.5, 230.0, 11.0, 129.0, 232.3, 10.3, 26)
look("chim", 110.0, 229.0, 17.0, 118.0, 231.5, 14.5, 26)
look("valley", 131.0, 236.0, 19.0, 122.0, 233.5, 15.2, 24)
look("garroof", 132.0, 240.0, 15.0, 126.0, 235.5, 12.0, 26)
look("rear", 108.0, 234.0, 12.0, 118.0, 233.0, 11.0, 24)
look("ngable", 121.5, 247.0, 12.0, 121.5, 237.5, 12.0, 26)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
