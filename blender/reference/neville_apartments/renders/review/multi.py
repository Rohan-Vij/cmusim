"""Review renders for neville_apartments (read-only: never saves the .blend). Adapted from the craig_407 review.

    node scripts/render-lock.mjs acquire neville_apartments
    blender -b blender/neville_apartments.blend --python blender/reference/neville_apartments/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release neville_apartments
Plan coordinates (u, v) are grid G (+5.71 deg, no offset, NOTES.md). Eye-level headings are in grid G
(0 = +v north, 90 = +u east, away from N Neville St).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(5.71); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/neville_apartments/ref.json"))["dem"]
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
cx, cy = W(-113.5, 287.6)
V = {}
V["top"] = ((cx, cy + 0.01, 60), (cx, cy, 8), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 40 * math.sin(math.radians(h + 180)), cy + 40 * math.cos(math.radians(h + 180))
    V[f"obl_{h:03d}"] = ((ex, ey, 38), (cx, cy, 9), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("st_front", -136.8, 295.0, 90, 8, 16)      # W pano (EbdhVLvO) square to the front
eyelvl("st_front_sw", -138.0, 276.0, 55, 8, 18)   # from down N Neville St (S)
eyelvl("st_front_nw", -139.1, 304.6, 126, 6, 18)  # N pano (mPDk5WP5)
eyelvl("st_porch", -131.0, 287.0, 90, 14, 18)     # the entrance close
eyelvl("st_s", -131.8, 275.6, 66, 6, 16)          # S pano (ltHmjlYL)
eyelvl("st_s_mid", -112.0, 272.0, 0, 12, 14)      # S face from the drive
eyelvl("st_n_mid", -112.0, 300.5, 180, 12, 14)    # N face from the driveway
eyelvl("st_rear", -88.0, 287.0, 270, 8, 16)       # E face from the parking lot
eyelvl("st_yard", -99.0, 280.5, 0, 6, 14)         # inside the backyard looking N
V["air_sw"] = ((W(-145, 260)[0], W(-145, 260)[1], 30), (cx, cy, 9), 28, (1280, 900))
V["air_ne"] = ((W(-85, 315)[0], W(-85, 315)[1], 30), (cx, cy, 9), 28, (1280, 900))
V["cu_crown_nw"] = ((W(-135, 302)[0], W(-135, 302)[1], 18), (W(-125, 292)[0], W(-125, 292)[1], 13.5), 24, (1280, 720))
V["cu_roof"] = ((W(-118, 280)[0], W(-118, 280)[1], 19), (W(-106, 289)[0], W(-106, 289)[1], 13.3), 22, (1280, 720))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
