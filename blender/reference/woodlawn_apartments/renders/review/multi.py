"""Review renders for woodlawn_apartments (read-only: never saves the .blend). Adapted from the Bramer House review.

    node scripts/render-lock.mjs acquire woodlawn_apartments
    blender -b blender/woodlawn_apartments.blend --python blender/reference/woodlawn_apartments/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release woodlawn_apartments
Plan coordinates (u, v) are grid G (+29.1 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW toward
Margaret Morrison St, 90 = +u ENE toward Forbes Ave, 180 = the rear yard, 270 = WSW toward Spirit House).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.1); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/woodlawn_apartments/ref.json"))["dem"]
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
CU, CV = 438.65, -570.08
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 75), (cx, cy, 20), 35, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 45 * math.sin(math.radians(h + 180)), cy + 45 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 22 + 40), (cx, cy, 22), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("n", 438.65, -546.0, 180, 12, 18)       # N front square on, from across Margaret Morrison St
eyelvl("n_door", 439.2, -555.5, 180, 10, 20)   # entrance bay close
eyelvl("nw", 418.0, -552.0, 135, 10, 18)       # NW corner: W end + front
eyelvl("ne", 462.0, -551.0, 225, 10, 18)       # NE corner: Forbes / Margaret Morrison
eyelvl("e", 468.0, -570.0, 270, 10, 18)        # Forbes storefront square on
eyelvl("e_door", 458.0, -572.5, 270, 8, 20)    # The Frame portal close
eyelvl("se", 462.0, -590.0, 315, 12, 18)       # SE: rear + Forbes end
eyelvl("s", 440.0, -594.0, 0, 16, 18)          # rear yard
eyelvl("sw", 416.0, -590.0, 45, 14, 18)        # SW: S bay, fire escape
eyelvl("w", 412.0, -569.0, 90, 14, 18)         # W face, W bay
# close-ups
x, y = W(425.5, -567.9); V["bay_w"] = ((x - 8 * C, y - 8 * S, 22.5), (x, y, 21.0), 28, (1100, 900))
x, y = W(433.2, -577.8); V["bay_s"] = ((x + 7 * S, y - 7 * C, 22.0), (x, y, 21.0), 28, (1100, 900))
x, y = W(425.9, -574.2); V["fire"] = ((x - 7 * C + 3 * S, y - 7 * S - 3 * C, 21.0), (x, y, 20.5), 28, (1100, 900))
x, y = W(439.3, -575.7); V["notch"] = ((x + 0.0 * C + 9 * S, y - 9 * C, 25.0), (x, y, 20.0), 28, (1000, 1000))
x, y = W(438.0, -570.0); V["roof"] = ((x - 14 * S + 6 * C, y + 14 * C + 6 * S, 36.0), (x + 2 * C, y + 2 * S, 27.0), 24, (1400, 900))
x, y = W(446.0, -575.0); V["flue"] = ((x + 6 * C - 5 * S, y + 6 * S + 5 * C, 31.5), (x, y, 28.0), 30, (1000, 800))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
