"""Review renders for welch_house (read-only: never saves the .blend). Adapted from the Henderson House review.

    node scripts/render-lock.mjs acquire welch_house
    blender -b blender/welch_house.blend --python blender/reference/welch_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release welch_house
Plan coordinates (u, v) are grid G (+29.0 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW, 90 = +u ENE).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.0); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/welch_house/ref.json"))["dem"]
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
CU, CV = 238.96, -621.77
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 20), 35, (1200, 800))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 70 * math.sin(math.radians(h + 180)), cy + 70 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 70), (cx, cy, 31), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("n_front", 236.6, -604.9, 180, 15, 16)    # N pano spot (Skibo Dr): whole N face
eyelvl("n_entr", 239.0, -609.5, 180, 14, 20)      # entrance close: arch, doors, sign, oval
eyelvl("ne", 263.0, -607.0, 225, 12, 18)          # NE corner
eyelvl("nw", 213.0, -606.0, 135, 12, 18)          # NW corner + yard
eyelvl("w_gable", 206.0, -621.5, 90, 14, 18)      # W gable, fire escape, yard
eyelvl("sw", 213.0, -636.0, 45, 14, 18)           # SW corner, fire escape stair foot
eyelvl("s_face", 239.0, -640.0, 0, 18, 16)        # S face, chimney
eyelvl("se", 265.0, -636.0, 315, 14, 18)          # SE corner
eyelvl("e_gable", 272.0, -621.5, 270, 14, 18)     # E gable
eyelvl("chim", 239.0, -633.0, 0, 35, 22)          # chimney breast, eave notch
eyelvl("yard", 223.0, -605.0, 225, 10, 22)        # yard + NW corner close
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
