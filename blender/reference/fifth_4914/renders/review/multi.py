"""Review renders for fifth_4914 (read-only: never saves the .blend). Adapted from the 1026 Devonshire review.

    node scripts/render-lock.mjs acquire fifth_4914
    blender -b blender/fifth_4914.blend --python blender/reference/fifth_4914/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release fifth_4914
Grid G (+0.93 deg about the origin, NOTES.md): +u E (away from Devonshire Rd), +v N (toward Fifth Ave). Eye-level headings
are in grid G (0 = +v north, 90 = +u east). Street View matches use the pano positions (world xy) and compass headings.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(0.93); C, S = math.cos(TH), math.sin(TH); OX, OY = 0.0, 0.0
d = json.load(open(ROOT + "/blender/reference/fifth_4914/ref.json"))["dem"]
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
CU, CV = 168.0, 235.0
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
def svg(name, u, v, hdg, pitch, fov, dz=2.0, size=(1600, 900)):
    """Street View match: pano position in grid G, world compass heading, Google fov (deg, horizontal)"""
    x, y = W(u, v); ze = gz(x, y) + dz
    tx, ty = x + 30 * math.sin(math.radians(hdg)), y + 30 * math.cos(math.radians(hdg))
    lens = 18.0 / math.tan(math.radians(fov / 2))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.tan(math.radians(pitch))), lens, size)
svg("sv_nw", 145.16, 246.35, 118, 12, 35)     # pano 40.4472394,-79.9438363 (Fifth / Devonshire corner)
svg("sv_nw_wide", 145.16, 246.35, 118, 8, 75)
svg("sv_sw", 145.30, 224.64, 50, 10, 75)      # pano 40.447044,-79.9438304 (Devonshire, SW)
svg("sv_sw_s", 145.30, 224.64, 67, 10, 35)
eyelvl("w", 140.0, 234.5, 90, 12, 18)
eyelvl("sw", 146.0, 218.0, 45, 10, 18)
eyelvl("s", 168.5, 214.0, 0, 14, 18)
eyelvl("se", 192.0, 216.0, 315, 10, 18)
eyelvl("e", 197.0, 234.0, 270, 10, 18)
eyelvl("ne", 192.0, 254.0, 225, 8, 18)
eyelvl("n", 168.0, 256.0, 180, 12, 18)
eyelvl("nw", 146.0, 254.0, 135, 8, 18)
eyelvl("door", 167.0, 223.5, 0, 10, 24)
eyelvl("porch", 161.5, 247.5, 180, 8, 22)
def look(name, eu, ev, ez, tu, tv, tz, lens, size=(1200, 800)):
    ex, ey = W(eu, ev); x, y = W(tu, tv); V[name] = ((ex, ey, ez), (x, y, tz), lens, size)
look("chim_w", 150.0, 236.5, 20.5, 159.5, 234.0, 17.0, 30)
look("shoulders", 152.0, 228.0, 10.0, 159.3, 234.0, 10.5, 24)
look("chim_s", 166.0, 222.0, 20.0, 168.6, 230.0, 17.0, 30)
look("dormer", 188.0, 233.7, 18.5, 178.0, 233.7, 15.0, 30)
look("ngables", 168.0, 247.0, 18.0, 167.0, 238.5, 14.0, 22)
look("nwwing", 151.0, 246.0, 13.0, 159.0, 239.5, 10.5, 22)
look("eave_nw", 157.0, 244.5, 15.5, 162.5, 238.3, 13.2, 28)
look("eave_n", 165.0, 243.0, 14.5, 165.5, 238.3, 13.6, 30)
look("porch_top", 163.5, 244.0, 12.5, 160.6, 239.5, 10.2, 28)
look("valley_e", 178.0, 226.0, 19.0, 172.0, 232.0, 15.0, 24)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
