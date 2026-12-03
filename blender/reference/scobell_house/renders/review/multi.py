"""Review renders for scobell_house (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire scobell_house
    blender -b blender/scobell_house.blend --python blender/reference/scobell_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release scobell_house
Plan coordinates (u, v) are grid G (+28.96 deg, NOTES.md: u along the bar, larger u = ENE; v across, larger v = NNW, the lawn).
Eye-level headings are in grid G (0 = +v toward the N lawn, 90 = +u ENE, 180 = the S court, 270 = the W gable side).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.96); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/scobell_house/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_start = 0.05; cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
CU, CV = 239.43, -597.10
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 20), 35, (1200, 800))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 60 * math.sin(math.radians(h + 180)), cy + 60 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 70), (cx, cy, 30), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("s_court", 239.4, -609.5, 0, 14, 16)      # court (toward Welch), S face square on
eyelvl("s_centre", 239.4, -605.5, 0, 22, 18)     # centre bay close, looking up
eyelvl("s_east", 252.0, -606.0, 0, 10, 20)       # SE pair, the sign over the water table
eyelvl("se", 266.0, -610.0, 305, 10, 18)         # SE corner from the court's E end (pano B)
eyelvl("sw", 213.0, -610.0, 50, 10, 18)          # SW corner from the Skibo Dr path
eyelvl("w_gable", 210.0, -597.1, 90, 12, 18)     # W gable square on, fire escape (pano C)
eyelvl("w_fe", 216.0, -603.0, 60, 8, 18)         # fire escape foot from the SW
eyelvl("nw", 214.0, -582.0, 125, 10, 18)         # NW corner from the lawn
eyelvl("n_lawn", 239.4, -579.0, 180, 12, 16)     # N face from the lawn
eyelvl("n_door", 253.9, -586.0, 180, 6, 18)      # assumed N entrance + hood
eyelvl("ne", 266.0, -584.0, 230, 10, 18)         # NE corner
eyelvl("e_gable", 265.5, -597.1, 270, 18, 16)    # E gable (Boss House would stand behind the eye)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
