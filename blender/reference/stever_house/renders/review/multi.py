"""Review renders for stever_house (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire stever_house
    blender -b blender/stever_house.blend --python blender/reference/stever_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release stever_house
Plan coordinates (u, v) are grid M (+2.2 deg, NOTES.md). Eye-level headings are in grid M (0 = +v north, 90 = +u east).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(2.2); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/stever_house/ref.json"))["dem"]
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
CU, CV = 246.0, 134.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 150), (cx, cy, 20), 35, (900, 1100))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 95 * math.sin(math.radians(h + 180)), cy + 95 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 75), (cx, cy, 22), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("e_court", 272.0, 126.0, 270, 14, 18)     # Morewood Ave: entrance court, canopy, E stair bay
eyelvl("se_corner", 274.0, 96.0, 305, 12, 18)    # Morewood Ave / Morewood Pl corner (SV Nov 2020 position)
eyelvl("gable", 270.0, 115.0, 268, 18, 18)       # gable pavilion head-on
eyelvl("e_north", 272.0, 168.0, 220, 12, 18)     # Morewood Ave north (SV Sep 2023): NE block + E face
eyelvl("n_entry", 246.0, 176.0, 185, 14, 18)     # recessed N entry from the Mudge side
eyelvl("nw", 224.0, 172.0, 145, 12, 18)          # NW corner + W face N half
eyelvl("w_drive", 220.0, 140.0, 95, 14, 18)      # west service drive: W face, step
eyelvl("sw", 222.0, 94.0, 40, 14, 18)            # SW corner: brick stair tower
eyelvl("s_face", 246.0, 96.0, 355, 16, 18)       # S face: tower, dark curtain wall, wing
eyelvl("court_close", 263.0, 118.0, 305, 12, 16) # entrance doors under the canopy
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
