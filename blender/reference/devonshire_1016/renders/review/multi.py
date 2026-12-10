"""Review renders for devonshire_1016 (read-only: never saves the .blend). Adapted from the 1021 Devonshire review.

    node scripts/render-lock.mjs acquire devonshire_1016
    blender -b blender/devonshire_1016.blend --python blender/reference/devonshire_1016/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release devonshire_1016
Grid G (+0.9 deg about O=(125,197), NOTES.md): +u E (toward Devonshire Rd, the front), +v N (toward 1012).
Eye-level headings are in grid G (0 = +v north, 90 = +u east). Street View matches use the builder's fitted pano
positions (NOTES.md "Facades", world xy) with the eye at 2.5 m like the Street View car.
"""
import bpy, math, json, sys, os, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH); OX, OY = 125.0, 197.0
d = json.load(open(ROOT + "/blender/reference/devonshire_1016/ref.json"))["dem"]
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
CU, CV = 125.8, 196.3
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 45), (cx, cy, 10), 35, (1100, 1100))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 26 * math.sin(math.radians(h + 180)), cy + 26 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 12 + 20), (cx, cy, 12), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
def sv(name, ex, ey, hdg, tz, lens, size=(1536, 864)):
    ez = gz(ex, ey) + 2.5
    tx, ty = ex + 20 * math.sin(math.radians(hdg)), ey + 20 * math.cos(math.radians(hdg))
    V[name] = ((ex, ey, ez), (tx, ty, tz), lens, size)
sv("sv_front", 142.7, 195.5, 270, 12.2, 18)     # pano 1wc_m4cRlclaZUnocZJ81w h270
sv("sv_ne", 146.2, 206.2, 237, 12.2, 22)        # pano iXpqAYIyeWvDyfsk4i16Nw h235-240
sv("sv_se", 141.4, 188.3, 300, 12.2, 18)        # pano BFR7Jaqn-nftC1xxLv6EtQ h300
eyelvl("e", 140.0, 196.5, 270, 12, 18)
eyelvl("ne", 139.0, 210.0, 225, 10, 18)
eyelvl("n", 126.5, 213.0, 180, 10, 18)
eyelvl("nw", 112.0, 211.0, 135, 10, 18)
eyelvl("w", 110.0, 196.5, 90, 10, 18)
eyelvl("sw", 112.0, 182.0, 45, 10, 18)
eyelvl("s", 124.5, 181.0, 0, 12, 18)
eyelvl("se", 138.0, 183.0, 315, 10, 18)
eyelvl("door", 126.8, 208.0, 180, 6, 24)
eyelvl("garage", 135.0, 192.8, 270, 6, 22)
eyelvl("sidedoor", 130.0, 190.5, 330, 10, 20)
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
look("dormer", 126.2, 188.5, 17.5, 126.2, 196.5, 15.8, 30)
look("chim", 113.5, 199.4, 18.5, 121.0, 199.4, 16.5, 30)
look("back", 114.0, 192.0, 12.5, 120.5, 195.5, 11.0, 24)
look("overhang", 132.5, 191.0, 10.5, 127.6, 193.5, 11.0, 26)
look("valley", 133.0, 192.5, 19.5, 125.5, 197.0, 15.5, 28)
look("ndoor", 126.8, 207.5, 11.0, 126.8, 203.2, 10.6, 30)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
