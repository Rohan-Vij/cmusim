"""Review renders for mcgill_house (read-only: never saves the .blend). Mirrored from the Boss House review.

    node scripts/render-lock.mjs acquire mcgill_house
    blender -b blender/mcgill_house.blend --python blender/reference/mcgill_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release mcgill_house
Plan coordinates (u, v) are grid G (+29.4 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW along the bar, 90 = +u ENE, the chimney / plaza side; the courtyard is the W face).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.4); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/mcgill_house/ref.json"))["dem"]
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
CU, CV = 299.85, -587.15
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
eyelvl("n_street", 299.85, -553.0, 180, 12, 18)   # Margaret Morrison St, N gable square on
eyelvl("n_close", 303.75, -562.0, 195, 16, 18)   # N gable close: stone storey, rows, vent
eyelvl("ne", 316.75, -560.0, 220, 10, 18)       # NE: N gable + E (chimney) face (DTD side, neighbours hidden)
eyelvl("e_mid", 319.75, -587.0, 270, 10, 18)    # E face square on: chimney breast (from over the plaza)
eyelvl("e_plaza", 309.0, -593.0, 300, 8, 16, dz=1.6+4.0)  # E face from the raised plaza level (~27.8)
eyelvl("se", 315.75, -612.0, 320, 10, 18)       # SE corner, S gable
eyelvl("s_gap", 299.85, -606.6, 0, 30, 16)       # in the S gap, looking up the S gable
eyelvl("sw", 281.75, -612.0, 45, 10, 18)        # SW corner, courtyard
eyelvl("w_court", 278.85, -587.0, 90, 10, 18)   # W face from the courtyard: stair-hall arch + door
eyelvl("w_door", 287.75, -589.0, 90, 6, 18)     # W door close
eyelvl("nw", 282.75, -560.0, 140, 10, 18)       # NW corner (pano B direction)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
