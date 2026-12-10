"""Review renders for tech_house (read-only: never saves the .blend). Adapted from the Bramer House review.

    node scripts/render-lock.mjs acquire tech_house
    blender -b blender/tech_house.blend --python blender/reference/tech_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release tech_house
Plan coordinates (u, v) are grid G (+28.55 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW toward the
drive, 90 = +u ENE toward the garage).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/tech_house/ref.json"))["dem"]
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
CU, CV = 406.5, -609.5
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 70), (cx, cy, 20), 35, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 40 * math.sin(math.radians(h + 180)), cy + 40 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 26 + 40), (cx, cy, 26), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("w_front", 384.0, -610.0, 90, 12, 18)     # W front square on from the turning area
eyelvl("w_entry", 392.0, -613.5, 90, 14, 16)     # entry hood, steps, door close
eyelvl("pano12", 386.68, -601.17, 128, 10, 20)   # Street View 2007 pano "12 Roselawn Terrace" spot
eyelvl("pano6", 386.62, -592.03, 140, 6, 22)     # pano "6 Roselawn Terrace" spot: NW corner, wing, garage
eyelvl("nw", 390.0, -597.0, 135, 12, 18)
eyelvl("n_drive", 403.0, -594.0, 180, 12, 18)    # N face from the drive
eyelvl("ne_garage", 422.0, -596.0, 225, 10, 18)  # garage doors
eyelvl("e", 426.0, -612.0, 270, 10, 18)          # garage E, wing E beyond
eyelvl("se", 418.0, -623.0, 315, 12, 18)         # SE: wing S, wing E, main S
eyelvl("s", 402.0, -626.0, 0, 14, 18)            # S square on (assumed)
eyelvl("sw", 388.0, -624.0, 45, 12, 18)
# close-ups from above
x, y = W(402.55, -610.65); V["chim"] = ((x - 5, y - 6, 38.0), (x, y, 33.5), 35, (1000, 800))
x, y = W(398.0, -610.1); V["dormer"] = ((x - 9, y - 3, 34.5), (x, y, 31.5), 30, (1200, 800))
x, y = W(405.6, -609.7); V["wing_join"] = ((x + 9, y - 6, 33.0), (x, y, 28.5), 28, (1200, 800))
x, y = W(396.6, -612.9); V["hood"] = ((x - 4, y - 3, 29.5), (x, y, 27.5), 35, (1000, 800))
x, y = W(405.7, -612.0); ex, ey = W(411.5, -617.5); V["ejoin_s"] = ((ex, ey, 30.0), (x, y, 28.6), 35, (1200, 800))
x, y = W(405.7, -607.5); ex, ey = W(411.5, -602.5); V["ejoin_n"] = ((ex, ey, 30.0), (x, y, 28.6), 35, (1200, 800))
x, y = W(413.1, -604.0); ex, ey = W(413.1, -596.0); V["garage_n"] = ((ex, ey, 26.0), (x, y, 24.8), 40, (1200, 800))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
