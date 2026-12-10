"""Review renders for roselawn_houses_28 (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire roselawn_houses_28
    blender -b blender/roselawn_houses_28.blend --python blender/reference/roselawn_houses_28/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release roselawn_houses_28
Plan coordinates (u, v) are grid G (+28.55 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW along the row, 90 = +u ENE; the street front is E, +u).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.55); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/roselawn_houses_28/ref.json"))["dem"]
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
CU, CV = 371.1, -606.4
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
eyelvl("e_street", 391.0, -606.4, 270, 8, 18)     # E front square on from the street
eyelvl("e_spor", 384.5, -612.2, 270, 8, 18)       # S porch close: steps, doors, gable
eyelvl("e_npor", 384.5, -600.45, 270, 8, 18)      # N porch close
eyelvl("e_gap", 381.5, -606.35, 270, 12, 16)      # porch gap: downspout, two-storey wall
eyelvl("e_porch_in", 377.4, -603.0, 0, 5, 14, dz=2.4)   # on the N porch deck looking N along it
eyelvl("ne", 388.0, -586.0, 225, 8, 18)           # NE: N end + E front
eyelvl("n_end", 371.1, -593.3, 180, 40, 10)       # in the 1.6 m N gap looking up the N end
eyelvl("n_far", 371.1, -578.0, 180, 8, 22)        # N end from beyond 10 Roselawn (occluded in reality)
eyelvl("nw", 356.0, -588.0, 135, 8, 18)           # NW: N end + W back
eyelvl("w_back", 358.0, -606.4, 90, 10, 16)       # W back square on (assumed)
eyelvl("w_stoop", 361.5, -600.5, 90, -8, 18)      # back stoops vs grade
eyelvl("sw", 356.0, -626.0, 45, 8, 18)            # SW: S end + W back
eyelvl("s_end", 371.1, -630.0, 0, 8, 18)          # S end square on (bank)
eyelvl("se", 388.0, -628.0, 315, 8, 18)           # SE: S end + E front
eyelvl("e_nstep", 386.5, -597.0, 225, -10, 18)    # N porch bank flight vs the grade
eyelvl("roof_e", 392.0, -606.4, 270, -18, 24, dz=13.0)  # raised: skirt, gables, raised eave, stacks
eyelvl("gable_se", 386.0, -620.0, 315, -18, 30, dz=11.0)  # raised: the front gable from the SE
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
