"""Review renders for bramer_house (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire bramer_house
    blender -b blender/bramer_house.blend --python blender/reference/bramer_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release bramer_house
Plan coordinates (u, v) are grid G (-23 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNE along the ridge,
90 = +u ESE, the parking court side).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(-23.0); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/bramer_house/ref.json"))["dem"]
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
CU, CV = 306.5, 246.5
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 70), (cx, cy, 20), 35, (1200, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 45 * math.sin(math.radians(h + 180)), cy + 45 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 30 + 45), (cx, cy, 28), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("w_far", 288.0, 248.0, 90, 12, 20)        # W elevation from the slope above Morewood Pl
eyelvl("w_close", 294.0, 249.0, 90, 18, 16)      # W elevation close
eyelvl("sw", 293.0, 231.0, 45, 12, 18)           # SW: sunroom W + S, S gable + chimney
eyelvl("s", 304.7, 226.0, 0, 16, 18)             # S square on: sunroom S, S gable, chimney
eyelvl("se", 318.0, 231.0, 315, 12, 18)          # SE: sunroom E, main E wall, dormers
eyelvl("court_e", 325.0, 247.0, 270, 12, 18)     # E from the parking court
eyelvl("e_door", 315.5, 248.9, 270, 8, 18)       # entrance close
eyelvl("ne", 323.0, 265.0, 225, 12, 18)          # NE: wing gable + N
eyelvl("n", 306.0, 270.0, 180, 14, 18)           # N gable
eyelvl("nw", 291.0, 267.0, 135, 12, 18)          # NW
# Street View pano on Morewood Pl (local 344.4, 103.7, eye 19.8): world headings 62-85
for nm, hw, p, lens in (("sv_h80", 80, 8, 13.0), ("sv_h76", 76, 12, 30.0)):
    ex, ey, ez = 344.4, 103.7, 19.8
    h, pp = math.radians(hw), math.radians(p)
    V[nm] = ((ex, ey, ez), (ex + 50 * math.sin(h) * math.cos(pp), ey + 50 * math.cos(h) * math.cos(pp), ez + 50 * math.sin(pp)), lens, (1536, 640))
# close-ups from above
x, y = W(304.6, 242.8); V["chim_s"] = ((x - 4, y - 7, 38.5), (x, y, 34.0), 35, (1000, 800))
x, y = W(311.4, 253.6); V["chim_e"] = ((x + 6, y - 5, 38.5), (x, y, 33.0), 35, (1000, 800))
x, y = W(308.0, 248.0); V["dormers"] = ((x + 10, y - 2, 35.0), (x, y, 31.0), 30, (1200, 800))
x, y = W(304.7, 242.0); V["s_gable"] = ((x - 1, y - 12, 32.0), (x, y, 31.0), 30, (1200, 800))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
