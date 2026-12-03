"""Review renders for alumni_house (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire alumni_house
    blender -b blender/alumni_house.blend --python blender/reference/alumni_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release alumni_house
Plan coordinates (u, v) are grid G (-11.76 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW away from Forbes, 90 = +u ENE).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-11.76); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/alumni_house/ref.json"))["dem"]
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
CU, CV = 288.75, 33.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 90), (cx, cy, 20), 50, (1200, 800))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 55 * math.sin(math.radians(h + 180)), cy + 55 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 60), (cx, cy, 24), 45, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("s_street", 288.75, 0.5, 0, 10, 18)       # Forbes Ave sidewalk across the street, S front square on
eyelvl("s_close", 288.75, 13.0, 0, 14, 16)       # front walk: porch, steps, door, dormers
eyelvl("porch", 286.0, 17.2, 15, 4, 20)          # at the foot of the porch steps: door, sign, columns
eyelvl("sw", 268.0, 10.0, 45, 12, 18)            # SW corner: W gambrel end + S front
eyelvl("se", 309.0, 10.0, 315, 12, 18)           # SE corner: E gambrel end + S front
eyelvl("e_side", 301.84, 32.05, 270, 18, 14)     # Morewood Pl pano position (NOTES), E side close
eyelvl("e_far", 318.0, 33.0, 270, 10, 18)        # E side from the Morewood Pl lot
eyelvl("w_side", 266.0, 32.0, 90, 12, 18)        # W lot: W gambrel end + addition
eyelvl("n_lot", 289.0, 62.0, 180, 10, 18)        # back lot: N gable, fire escape, addition
eyelvl("n_close", 292.0, 50.0, 190, 22, 16)      # fire escape close
eyelvl("ne", 308.0, 58.0, 225, 10, 18)           # NE corner
eyelvl("nw", 268.0, 60.0, 135, 10, 18)           # NW corner: addition W face
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
