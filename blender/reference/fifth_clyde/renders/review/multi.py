"""Review renders for fifth_clyde (read-only: never saves the .blend). Adapted from the Henderson House review.

    node scripts/render-lock.mjs acquire fifth_clyde
    blender -b blender/fifth_clyde.blend --python blender/reference/fifth_clyde/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release fifth_clyde
Plan coordinates (u, v) are grid G (+5.55 deg, NOTES.md). Eye-level headings are in grid G (0 = +v N, 90 = +u E).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/fifth_clyde/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 1.0, 288.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 130), (cx, cy, 20), 40, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 85 * math.sin(math.radians(h + 180)), cy + 85 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 75), (cx, cy, 14), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("s_front", -2.45, 242.4, 0, 22, 14)        # Fifth Ave pano spot, square-on to the S face
eyelvl("s_lobby", -14.0, 250.0, 15, 10, 20)       # SW lobby, fascia + SIGN_1
eyelvl("sw", -32.0, 248.0, 45, 18, 16)            # SW corner, W face bays, lobby under the cap
eyelvl("w_court", -40.0, 290.0, 90, 14, 14)       # from the W plaza into the C
eyelvl("court", -12.0, 290.0, 60, 25, 14)         # inside the courtyard, looking NE
eyelvl("court_s", -2.0, 297.0, 180, 22, 14)       # courtyard, looking S at the S bar + low wing
eyelvl("se", 40.0, 245.0, 315, 18, 16)            # Fifth & Clyde corner, SE soffit
eyelvl("e_clyde", 38.0, 290.0, 270, 22, 14)       # Clyde St, square-on to the E face
eyelvl("ne", 38.0, 330.0, 225, 18, 16)            # NE corner
eyelvl("n_lot", 0.0, 340.0, 180, 18, 14)          # N face from the lot
eyelvl("nw", -35.0, 330.0, 135, 18, 16)           # NW corner, W steps
eyelvl("soffit", 18.0, 258.0, 20, 50, 16)         # looking up at the SE cap soffit
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
