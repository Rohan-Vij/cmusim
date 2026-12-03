"""Review renders for mm_house_27591588 (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire mm_house_27591588
    blender -b blender/mm_house_27591588.blend --python blender/reference/mm_house_27591588/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release mm_house_27591588
Plan coordinates (u, v) are grid G (+28.55 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW along the row, 90 = +u ENE, the street front).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/mm_house_27591588/ref.json"))["dem"]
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
CU, CV = 370.65, -579.72
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 20), 35, (1200, 800))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 70 * math.sin(math.radians(h + 180)), cy + 70 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 70), (cx, cy, 28), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("e_street", 393.0, -579.7, 270, 8, 18)     # Roselawn Terrace, E front square on (pano 241 direction)
eyelvl("e_spor", 384.0, -585.5, 265, 8, 18)       # S porch close: steps, doors, gable
eyelvl("e_npor", 384.0, -573.4, 275, 8, 18)       # N porch close
eyelvl("e_gap", 381.5, -579.4, 270, 10, 16)       # between the porches: downspout, porch ends
eyelvl("ne", 389.0, -560.0, 220, 8, 18)           # NE: N end + E front (pano 235 direction)
eyelvl("n_end", 371.0, -556.0, 180, 10, 18)       # N end square on: chimney breast
eyelvl("nw", 356.0, -559.0, 135, 10, 18)          # NW corner
eyelvl("w_back", 357.0, -579.7, 90, 10, 16)       # W back square on (assumed)
eyelvl("sw", 357.0, -600.0, 45, 10, 18)           # SW corner
eyelvl("s_gap", 370.0, -593.1, 20, 40, 10)         # in the S gap, looking up the S end
eyelvl("w_stoop", 359.5, -588.5, 80, -5, 18)        # rear stoops of houses 1-2 vs the grade
eyelvl("e_nstep", 383.0, -571.0, 250, -8, 18)     # N porch steps vs the grade
eyelvl("gable_ne", 384.0, -578.0, 225, -18, 30, dz=10.0)  # raised, the front gable from the NE (valley with the skirt)
eyelvl("se", 389.0, -600.0, 310, 8, 18)           # SE: S end + E front (pano 250 direction)
eyelvl("roof_e", 395.0, -579.7, 270, -12, 24, dz=12.0)  # raised: roof skirt, gable, flues, chimneys
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
