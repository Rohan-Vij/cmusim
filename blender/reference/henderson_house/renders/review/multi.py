"""Review renders for henderson_house (read-only: never saves the .blend). Adapted from the Stever House review.

    node scripts/render-lock.mjs acquire henderson_house
    blender -b blender/henderson_house.blend --python blender/reference/henderson_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release henderson_house
Plan coordinates (u, v) are grid G (+29.2 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW, 90 = +u ENE).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.2); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/henderson_house/ref.json"))["dem"]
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
CU, CV = 245.85, -647.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 20), 35, (1200, 800))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 70 * math.sin(math.radians(h + 180)), cy + 70 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 70), (cx, cy, 34), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("n_walk", 245.0, -628.0, 180, 14, 18)      # N walk (Welch side): whole N face
eyelvl("n_close", 236.0, -636.0, 160, 18, 18)     # N face close: stone rows, sills, downspout
eyelvl("ne_canopy", 268.0, -628.0, 215, 10, 18)   # NE entrance canopy, steps, NE dormer
eyelvl("canopy_close", 261.0, -632.0, 180, 8, 16) # under the canopy: door, posts, steps
eyelvl("nw_entry", 224.0, -634.0, 145, 12, 18)    # NW dormer bay, door hood
eyelvl("w_end", 208.0, -651.0, 90, 12, 18)       # W end + annex
eyelvl("sw", 214.0, -664.0, 50, 12, 18)          # SW corner
eyelvl("s_walk", 246.0, -664.0, 0, 16, 18)       # S face
eyelvl("se", 270.0, -664.0, 325, 16, 18)         # SE corner: SE box
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
