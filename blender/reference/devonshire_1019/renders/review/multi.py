"""Review renders for devonshire_1019 (read-only: never saves the .blend). Adapted from the Spirit House review.

    node scripts/render-lock.mjs acquire devonshire_1019
    blender -b blender/devonshire_1019.blend --python blender/reference/devonshire_1019/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release devonshire_1019
Grid G (+0.9 deg, NOTES.md): +u E (away from Devonshire Rd), +v N (toward 1011). Eye-level headings are in grid G
(0 = +v north, 90 = +u east). Street View matches use the pano positions (world xy) and compass headings.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(0.9); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/devonshire_1019/ref.json"))["dem"]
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
CU, CV = 169.5, 181.2
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 60), (cx, cy, 12), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 34 * math.sin(math.radians(h + 180)), cy + 34 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 14 + 30), (cx, cy, 14), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
def sv(name, x, y, hdg, pitch=8, lens=14, size=(1200, 543)):
    ze = gz(x, y) + 2.5
    tx, ty = x + 30 * math.sin(math.radians(hdg)), y + 30 * math.cos(math.radians(hdg))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.tan(math.radians(pitch))), lens, size)
sv("sv_front", 142.67, 186.39, 90, 12, 20, (1280, 720))          # pano 40.4466785,-79.9438183
sv("sv_front_t", 142.67, 186.39, 90, 8, 40, (1280, 720))
sv("sv_nw", 142.27, 196.45, 125, 12, 18, (1280, 720))            # pano 40.4467691,-79.943823 (in front of 1011)
sv("sv_sw", 143.11, 176.43, 55, 12, 18, (1280, 720))             # pano 40.4465888,-79.9438131
eyelvl("n_drive", 170.0, 196.0, 180, 12, 18)
eyelvl("n_close", 163.5, 192.5, 180, 22, 16)
eyelvl("ne", 186.0, 195.0, 225, 12, 18)
eyelvl("e", 192.0, 182.5, 270, 10, 18)
eyelvl("se", 186.0, 169.0, 315, 12, 18)
eyelvl("s", 168.0, 166.0, 0, 14, 18)
eyelvl("sw", 150.0, 168.0, 50, 14, 18)
eyelvl("porch", 154.5, 181.1, 90, 12, 22)
eyelvl("patio", 172.0, 174.0, 20, 20, 14)
eyelvl("backdoor", 172.0, 191.0, 240, 8, 18)
# close-ups from above / at height
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
look("chim_n", 158.0, 193.0, 23.5, 163.4, 187.5, 20.8, 30)
look("eyebrow", 154.0, 181.1, 17.5, 159.2, 181.1, 15.9, 30)
look("dormers_w", 152.0, 181.1, 20.0, 160.0, 181.1, 17.6, 18)
look("dormers_e", 176.0, 175.0, 22.0, 166.0, 181.0, 17.6, 20)
look("canopy", 171.0, 192.0, 14.5, 167.6, 187.0, 12.6, 22)
look("ell_e", 188.0, 183.0, 13.0, 179.85, 182.8, 12.5, 22)
look("roof_ne", 186.0, 196.0, 26.0, 170.0, 183.0, 15.0, 24)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
