"""Review renders for forbes_5216 (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire forbes_5216
    blender -b blender/forbes_5216.blend --python blender/reference/forbes_5216/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release forbes_5216
Plan coordinates (u, v) are grid G (origin (670.333, -313.623), +30.82 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW toward 5210, 90 = +u ENE toward Forbes Ave).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(30.82); C, S = math.cos(TH), math.sin(TH)
OX, OY = 670.333, -313.623
d = json.load(open(ROOT + "/blender/reference/forbes_5216/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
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
CU, CV = 6.5, 2.7
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 70), (cx, cy, 20), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 40 * math.sin(math.radians(h + 180)), cy + 40 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 52), (cx, cy, 23), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("e_street", 29.7, 2.1, 270, 12, 22)   # Forbes Ave pano E30, wing gable square on
eyelvl("e_close", 19.0, 3.0, 268, 14, 18)    # front lawn: wing gable, picture window, plaque
eyelvl("entry", 13.5, -1.0, 280, 8, 16)      # entrance corner under the hood
eyelvl("se", 22.0, -9.0, 300, 10, 18)        # SE: S gable + entrance (pano 8mIF direction)
eyelvl("ne", 25.0, 14.0, 228, 10, 18)        # NE from Forbes N of the house (pano N22 direction)
eyelvl("n_drive", 5.0, 13.0, 180, 12, 18)    # drive: main N gable square on, basement door
eyelvl("nw", -9.0, 13.0, 135, 10, 18)        # NW: rear + N gable
eyelvl("w_rear", -11.0, 2.7, 90, 10, 18)     # rear yard: pent, siding, rear door
eyelvl("sw", -8.0, -8.0, 45, 10, 18)         # SW corner
eyelvl("s_gap", 4.5, -3.9, 10, 25, 14)       # in the gap to 5220, looking up the S gable
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
