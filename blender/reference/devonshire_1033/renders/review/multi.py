"""Review renders for devonshire_1033 (read-only: never saves the .blend). Adapted from the 1026 Devonshire review.

    node scripts/render-lock.mjs acquire devonshire_1033
    blender -b blender/devonshire_1033.blend --python blender/reference/devonshire_1033/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release devonshire_1033
Grid G (+0.9 deg about the world origin, NOTES.md): +u E (rear; the street front faces -u), +v N (toward 1021). Eye-level headings
are in grid G (0 = +v north, 90 = +u east). Street View matches use the pano positions (world xy) and compass headings.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
import os
if not os.path.isabs(OUT): OUT = ROOT + "/" + OUT  # Blender resolves bare relative render paths against the drive root
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 0.0, 0.0
d = json.load(open(ROOT + "/blender/reference/devonshire_1033/ref.json"))["dem"]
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
CU, CV = 169.5, 139.0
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
sv("sv2008", 142.7, 140.4, 87.6, 3, 24)       # May 2008 pano 40.4462645,-79.9438174 (yaw +2.6 as in NOTES.md)
sv("sv2023", 143.85, 156.6, 110, 5, 20)      # Sep 2023 pano 40.4464105,-79.9438038
sv("sv2017", 150.7, 111.7, 60, 5, 24)        # Nov 2017 pano 40.4460062,-79.9437228
eyelvl("w", 148.0, 139.5, 90, 10, 18)
eyelvl("nw", 152.0, 155.0, 135, 10, 18)
eyelvl("n", 168.0, 160.0, 180, 12, 18)
eyelvl("ne", 187.0, 156.0, 225, 10, 18)
eyelvl("e", 193.0, 140.0, 270, 10, 18)
eyelvl("se", 187.0, 122.0, 315, 10, 18)
eyelvl("s", 168.0, 118.0, 0, 12, 18)
eyelvl("sw", 152.0, 123.0, 45, 10, 18)
eyelvl("door", 155.0, 139.5, 90, 10, 22)
eyelvl("backdoor", 172.5, 153.0, 185, 5, 22)
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
look("entry", 157.5, 139.5, 11.3, 162.4, 139.5, 11.6, 30)
look("cornice", 157.0, 131.0, 15.0, 162.4, 134.0, 14.4, 30)
look("chim_s", 166.9, 124.0, 20.5, 166.9, 133.0, 17.0, 28)
look("chim_n", 166.8, 155.0, 20.5, 166.8, 145.6, 16.5, 28)
look("xgable", 186.0, 138.5, 19.5, 171.0, 138.5, 15.8, 24)
look("leanto", 182.0, 123.0, 15.0, 172.0, 134.0, 11.0, 24)
look("canopy", 178.0, 152.0, 13.5, 171.6, 143.5, 11.5, 24)
look("dormer", 175.0, 126.0, 16.0, 174.9, 137.5, 13.8, 30)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
