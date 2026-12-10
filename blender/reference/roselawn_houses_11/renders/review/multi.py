"""Review renders for roselawn_houses_11 (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire roselawn_houses_11
    blender -b blender/roselawn_houses_11.blend --python blender/reference/roselawn_houses_11/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release roselawn_houses_11
Plan coordinates (u, v) are grid G (+28.55 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW along the row, 90 = +u ENE; the street front is W, -u).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/roselawn_houses_11/ref.json"))["dem"]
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
CU, CV = 401.6, -579.1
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
eyelvl("w_street", 386.0, -579.1, 90, 8, 18)      # Roselawn Terrace, W front square on (pano heading 62 direction)
eyelvl("w_spor", 389.5, -585.35, 95, 8, 18)       # S porch close: steps, doors, gable
eyelvl("w_npor", 388.5, -573.3, 85, 8, 18)        # N porch close
eyelvl("w_gap", 391.5, -579.3, 90, 10, 16)        # between the porches: downspout, gap window
eyelvl("w_porch_in", 394.2, -582.5, 180, 5, 14, dz=2.4)   # standing on the S porch deck looking S: beam / post clearance
eyelvl("nw", 386.0, -558.0, 135, 8, 18)           # NW: N end + W front
eyelvl("n_end", 401.6, -552.0, 180, 10, 18)       # N end square on: chimney breast
eyelvl("ne", 418.0, -556.0, 225, 10, 18)          # NE corner
eyelvl("e_back", 418.0, -579.1, 270, 10, 16)      # E back square on (assumed)
eyelvl("se", 416.0, -601.0, 315, 10, 18)          # SE corner
eyelvl("s_gap", 401.6, -593.3, 0, 40, 10)         # in the S strip, looking up the S end
eyelvl("e_stoop", 411.0, -578.0, 270, -5, 18)     # rear stoops vs the grade
eyelvl("w_nstep", 390.0, -571.0, 110, -8, 18)     # N porch steps vs the grade
eyelvl("gable_nw", 389.0, -580.0, 135, -18, 30, dz=10.0)  # raised, the front gable from the NW
eyelvl("sw", 386.0, -600.0, 45, 8, 18)            # SW: S end + W front
eyelvl("roof_w", 382.0, -579.1, 90, -12, 24, dz=12.0)  # raised: roof skirt, gable, flues, chimneys
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
