"""Review renders for mm_house_27591674 (read-only: never saves the .blend). Adapted from the Roselawn review.

    node scripts/render-lock.mjs acquire mm_house_27591674
    blender -b blender/mm_house_27591674.blend --python blender/reference/mm_house_27591674/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release mm_house_27591674
Plan coordinates (u, v) are grid G (+29.0 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW, the courtyard;
90 = +u ENE, the Margaret Morrison Apartments row).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.0); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/mm_house_27591674/ref.json"))["dem"]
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
CU, CV = 323.18, -613.16
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 90), (cx, cy, 20), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 55 * math.sin(math.radians(h + 180)), cy + 55 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 70), (cx, cy, 29), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("court", 323.2, -593.0, 180, 12, 18)        # courtyard, N face square on
eyelvl("w_stoop", 319.4, -599.0, 180, 2, 26)       # W stoop (133/134) close
eyelvl("e_stoop", 326.9, -598.5, 180, 2, 26)       # E stoop (131-132) close
eyelvl("rail_e", 329.8, -601.0, 230, -22, 32, dz=2.4)  # E stoop rail vs cheek wall, raised
eyelvl("sign", 320.5, -600.5, 180, 14, 45)         # SIGN_1 panel under the 2nd-floor windows
eyelvl("ne", 340.0, -596.0, 225, 10, 18)           # NE: N face + E face
eyelvl("e_gap", 333.5, -601.0, 195, 8, 16)         # into the E gap from the N
eyelvl("e_door", 335.0, -617.8, 270, 2, 22)        # E side door, pad and riser
eyelvl("se", 340.0, -630.0, 315, 10, 18)           # SE: S face + E face
eyelvl("s_back", 323.2, -630.0, 0, 12, 16)         # S face square on (assumed windows)
eyelvl("sw", 306.0, -630.0, 45, 10, 18)            # SW
eyelvl("w_side", 310.5, -613.0, 90, 14, 14)        # W face from the Hamerschlag passage
eyelvl("nw", 306.0, -596.0, 135, 10, 18)           # NW
eyelvl("roof_n", 323.2, -592.0, 180, -18, 24, dz=14.0)  # raised: coping cap, duct, roof from the N
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
